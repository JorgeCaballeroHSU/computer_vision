"""FastAPI routes for prepared mixtures and original CamSizer file registration.

CamSizer source files are preserved unchanged and linked to PreparedSampleID.
The actual p3/Q3 file format is not yet known, so this module does not parse
CamSizerDistribution or calculate CamSizerVariability. Those require a sample
export and an agreed measurement basis.

Integration in main.py:
    from app.camsizer_routes import router as camsizer_router
    app.include_router(camsizer_router)

The router reads PSD_DATABASE_PATH or the same default used in main.py.
"""
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from app.Database.Database import Database

router = APIRouter()
DB_FILE = os.getenv('PSD_DATABASE_PATH', str(Path(__file__).resolve().parent.parent / 'database' / 'database.db'))
CAM_DIR = Path(os.getenv('PSD_CAMSIZER_DIR', str(Path(DB_FILE).parent / 'camsizer')))
ALLOWED = {'.csv', '.txt', '.xlsx', '.xls', '.xml', '.zip'}
MAX_FILE = 50 * 1024 * 1024


@contextmanager
def connection():
    """Open and always close one SQLite connection."""
    db = Database(DB_FILE)
    db.openConnection()
    try:
        yield db
    finally:
        db.closeConnection()


class PreparedSampleRequest(BaseModel):
    """Metadata for one physically prepared soil mixture."""
    DatasetID: int = Field(gt=0)
    SampleLabel: str = Field(min_length=1, max_length=150, pattern=r'^[A-Za-z0-9_.-]+$')
    PreparationDate: str = ''
    Description: str = ''


@router.post('/prepared-samples')
def create_prepared_sample(request: PreparedSampleRequest):
    """Register a physical mixture under the selected dataset."""
    try:
        with connection() as db:
            mixture_id, _ = db.insertItemsTable('''INSERT INTO PreparedSample
                (DatasetID, SampleLabel, PreparationDate, Description)
                VALUES (?, ?, ?, ?)''',
                (request.DatasetID, request.SampleLabel,
                 request.PreparationDate or None, request.Description or None))
        return {'success': True, 'PreparedSampleID': mixture_id}
    except Exception as error:
        raise HTTPException(409, 'Prepared mixture could not be registered') from error


@router.post('/camsizer/measurements')
async def register_camsizer_measurements(
    PreparedSampleID: int = Form(...),
    MeasurementType: str = Form(''),
    MeasurementDate: str = Form(''),
    replicateNumbers: list[int] = Form(...),
    files: list[UploadFile] = File(...),
):
    """Store original CamSizer files and register each replicate.

    Every file is given a unique server-side name; its original filename is
    preserved in CamSizerMeasurement.FileName. The database transaction covers
    all replicate records. Newly created files are removed on SQL failure.
    """
    if PreparedSampleID <= 0 or not files or len(files) != len(replicateNumbers):
        raise HTTPException(422, 'Provide one positive replicate number per file')
    if len(set(replicateNumbers)) != len(replicateNumbers) or any(n <= 0 for n in replicateNumbers):
        raise HTTPException(422, 'Replicate numbers must be unique and positive')
    with connection() as db:
        rows = db.fetchInfo('SELECT PreparedSampleID FROM PreparedSample WHERE PreparedSampleID=?',
                            (PreparedSampleID,))
    if len(rows) != 1:
        raise HTTPException(404, 'Prepared mixture not found')
    directory = CAM_DIR / str(PreparedSampleID)
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    records = []
    committed = False
    try:
        for file, number in zip(files, replicateNumbers):
            original = Path(file.filename or '').name
            suffix = Path(original).suffix.lower()
            if not original or suffix not in ALLOWED:
                raise HTTPException(422, 'Unsupported CamSizer file extension')
            fd, path = tempfile.mkstemp(prefix=f'rep{number}_{uuid4().hex}_',
                                        suffix=suffix, dir=directory)
            written.append(path)
            with os.fdopen(fd, 'wb') as output:
                size = 0
                while chunk := await file.read(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_FILE:
                        raise HTTPException(413, 'CamSizer file exceeds 50 MiB')
                    output.write(chunk)
            if size == 0:
                raise HTTPException(422, 'CamSizer file is empty')
            records.append((PreparedSampleID, number, original, path,
                            MeasurementDate or None, MeasurementType or None))
        with connection() as db:
            with db.transaction():
                result_ids = []
                for prepared_id, replicate, original, path, date, kind in records:
                    record_id, _ = db.insertItemsTable('''INSERT INTO CamSizerMeasurement
                        (PreparedSampleID, ReplicateNumber, FileName, FilePath,
                         MeasurementDate, MeasurementType)
                        VALUES (?, ?, ?, ?, ?, ?)''',
                        (prepared_id, replicate, original, path, date, kind))
                    result_ids.append(record_id)
        committed = True
        return {'success': True, 'records': result_ids,
                'message': 'Original files registered; distribution parsing pending'}
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(409, 'CamSizer registration failed') from error
    finally:
        # Preserve files only when the database registration committed.
        if not committed:
            for path in written:
                try:
                    os.unlink(path)
                except OSError:
                    pass
        for file in files:
            await file.close()
