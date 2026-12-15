"""FastAPI routes for prepared mixtures and original CamSizer file registration.

CamSizer source files are preserved unchanged and linked to PreparedSampleID.
UTF-16 tab-delimited CamSizer .xld exports are parsed into the existing
CamSizerDistribution table. Replicate p3 statistics use matching size bins.

Integration in main.py:
    from app.camsizer_routes import router as camsizer_router
    app.include_router(camsizer_router)

The router reads PSD_DATABASE_PATH or the same default used in main.py.
"""
import os
import csv
import io
import math
import statistics
import sqlite3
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
ALLOWED = {'.csv', '.txt', '.xlsx', '.xls', '.xml', '.zip', '.xld'}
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


def parse_xld(path: str) -> list[tuple]:
    """Read the original UTF-16, tab-separated CamSizer size distribution.

    The export uses decimal commas and includes summary rows before the
    'Größenklasse' header. Return the nine numeric database columns in order.
    Reject malformed distributions instead of registering incomplete data.
    """
    raw = Path(path).read_bytes()
    try:
        text = raw.decode('utf-16') if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else raw.decode('utf-8-sig')
    except UnicodeError as exc:
        raise ValueError('Unsupported CamSizer text encoding') from exc
    rows = list(csv.reader(io.StringIO(text), delimiter='\t'))
    header = next((i for i, row in enumerate(rows)
                   if row and row[0].strip().casefold() in ('grössenklasse', 'groessenklasse')), None)
    if header is None:
        raise ValueError('CamSizer Größenklasse table header not found')
    names = [cell.strip().casefold().replace(' ', '') for cell in rows[header]]
    if len(names) < 8 or names[2:4] != ['p3[%]', 'q3[%]']:
        raise ValueError('Unexpected CamSizer distribution column order')
    result = []
    for line in rows[header + 1:]:
        if not line or not any(cell.strip() for cell in line):
            continue
        if len(line) < 8:
            raise ValueError('Incomplete CamSizer distribution row')
        try:
            values = [float(cell.strip().replace(',', '.')) for cell in line[:7]]
            pdn = int(line[7].strip())
        except ValueError as exc:
            raise ValueError('Invalid numeric value in CamSizer distribution') from exc
        lo, hi, p3, q3, spht, symm, bl = values
        if (not all(map(math.isfinite, values)) or lo < 0 or hi <= lo or
                not 0 <= p3 <= 100 or not 0 <= q3 <= 100 or pdn < 0):
            raise ValueError('Invalid CamSizer interval or measurement')
        if result and (lo < result[-1][1] or q3 + 0.02 < result[-1][3]):
            raise ValueError('Overlapping intervals or decreasing cumulative Q3')
        result.append((lo, hi, p3, q3, spht, symm, bl, pdn))
    if not result or abs(sum(row[2] for row in result) - 100) > 0.5:
        raise ValueError('CamSizer p3 percentages do not sum to approximately 100%')
    return result


def refresh_variability(db: Database, prepared_id: int) -> None:
    """Recompute p3 statistics for each exact size interval of a mixture.

    A bin is summarized only when it occurs in every registered replicate.
    Sample standard deviation (ddof=1) is used for two or more replicates;
    for a single replicate the standard deviation is NULL, not zero.
    """
    measurements = db.fetchInfo("""SELECT CamSizerMeasurementID FROM CamSizerMeasurement
        WHERE PreparedSampleID=?""", (prepared_id,))
    bins = db.fetchInfo("""SELECT d.LowerSize, d.UpperSize, d.p3
        FROM CamSizerDistribution d JOIN CamSizerMeasurement m
        ON d.CamSizerMeasurementID=m.CamSizerMeasurementID
        WHERE m.PreparedSampleID=?""", (prepared_id,))
    groups = {}
    for row in bins:
        groups.setdefault((row['LowerSize'], row['UpperSize']), []).append(row['p3'])
    db._execute('DELETE FROM CamSizerVariability WHERE PreparedSampleID=?', (prepared_id,))
    for (lo, hi), values in groups.items():
        if len(values) != len(measurements) or any(v is None for v in values):
            continue  # Never combine unmatched replicate intervals.
        db.insertItemsTable("""INSERT INTO CamSizerVariability
            (PreparedSampleID, LowerSize, UpperSize, MeanFraction,
             StandardDeviation, MinimumFraction, MaximumFraction, NumberOfMeasurements)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (prepared_id, lo, hi, statistics.mean(values),
             statistics.stdev(values) if len(values) > 1 else None,
             min(values), max(values), len(values)))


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
            # Validate and parse before opening the database transaction.
            # Non-XLD formats remain accepted as original-only records.
            distribution = parse_xld(path) if suffix == '.xld' else None
            records.append((PreparedSampleID, number, original, path,
                            MeasurementDate or None, MeasurementType or None, distribution))
        with connection() as db:
            with db.transaction():
                result_ids = []
                for prepared_id, replicate, original, path, date, kind, distribution in records:
                    record_id, _ = db.insertItemsTable('''INSERT INTO CamSizerMeasurement
                        (PreparedSampleID, ReplicateNumber, FileName, FilePath,
                         MeasurementDate, MeasurementType)
                        VALUES (?, ?, ?, ?, ?, ?)''',
                        (prepared_id, replicate, original, path, date, kind))
                    result_ids.append(record_id)
                    if distribution is not None:
                        for lo, hi, p3, q3, spht, symm, bl, pdn in distribution:
                            db.insertItemsTable('''INSERT INTO CamSizerDistribution
                                (CamSizerMeasurementID, LowerSize, UpperSize, p3, Q3,
                                 SPHT3, Symm3, BL3, PDN) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                                (record_id, lo, hi, p3, q3, spht, symm, bl, pdn))
                refresh_variability(db, PreparedSampleID)
        committed = True
        return {'success': True, 'records': result_ids,
                'message': 'Originals preserved; XLD distributions and compatible replicate statistics registered'}
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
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
