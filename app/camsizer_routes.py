"""FastAPI routes for prepared mixtures and original CamSizer file registration.

CamSizer source files are parsed in memory; only database values are retained.
UTF-16 tab-delimited CamSizer .xld exports are parsed into the existing
CamSizerDistribution table. Replicate p3 statistics use matching size bins.

Integration in main.py:
    from app.camsizer_routes import router as camsizer_router
    app.include_router(camsizer_router)

The router reads PSD_DATABASE_PATH or the same default used in main.py.
"""
import os
import re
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
                   if row and row[0].strip().casefold() in ('größenklasse', 'grössenklasse', 'groessenklasse')), None)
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


def parse_xld_bytes(raw: bytes) -> list[tuple]:
    """Read the original UTF-16, tab-separated CamSizer size distribution.

    The export uses decimal commas and includes summary rows before the
    'Größenklasse' header. Return the nine numeric database columns in order.
    Reject malformed distributions instead of registering incomplete data.
    """
    try:
        text = raw.decode('utf-16') if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else raw.decode('utf-8-sig')
    except UnicodeError as exc:
        raise ValueError('Unsupported CamSizer text encoding') from exc
    rows = list(csv.reader(io.StringIO(text), delimiter='\t'))
    header = next((i for i, row in enumerate(rows)
                   if row and row[0].strip().casefold() in ('größenklasse', 'grössenklasse', 'groessenklasse')), None)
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


def parse_xld_metadata(raw: bytes) -> dict[str, str | None]:
    """Extract existing measurement fields from a CamSizer XLD header.

    CamSizer's first data row contains the source RDF, AFG configuration,
    measurement basis, date, time and duration. Nothing is written to disk.
    """
    try:
        text = raw.decode('utf-16') if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else raw.decode('utf-8-sig')
    except UnicodeError as exc:
        raise ValueError('Unsupported CamSizer metadata encoding') from exc
    rows = list(csv.reader(io.StringIO(text), delimiter='\t'))
    header = next((i for i, row in enumerate(rows) if row and
                   row[0].strip().casefold() in ('größenklasse', 'grössenklasse', 'groessenklasse')), len(rows))
    preamble = rows[:header]
    source_row = next((row for row in preamble if len(row) >= 4 and
                       any(cell.strip().lower().endswith('.rdf') for cell in row)), None)
    if not source_row:
        raise ValueError('CamSizer source metadata row not found')
    rdf_index = next(i for i, value in enumerate(source_row) if value.strip().lower().endswith('.rdf'))
    cells = [value.strip() for value in source_row[rdf_index:]]
    if len(cells) < 4 or not cells[1].lower().endswith('.afg'):
        raise ValueError('CamSizer configuration (.afg) missing')
    date = next((value for value in cells[2:] if re.fullmatch(r'\d{4}/\d{2}/\d{2}', value)), None)
    if date is None:
        raise ValueError('CamSizer measurement date missing')
    from datetime import date as Date
    try:
        Date.fromisoformat(date.replace('/', '-'))
    except ValueError as exc:
        raise ValueError('Invalid CamSizer measurement date') from exc
    return {'source': cells[0], 'configuration': cells[1],
            'basis': cells[2], 'date': date.replace('/', '-'),
            'time': next((v for v in cells[3:] if re.fullmatch(r'\d{1,2}:\d{2}(?::\d{2})?', v)), None),
            'duration': next((v for v in cells[3:] if re.search(r'\d+\s*min', v)), None)}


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
    replicateNumbers: list[int] = Form(...),
    files: list[UploadFile] = File(...),
):
    """Parse XLD uploads in memory and store only existing CamSizer columns.

    FilePath is an existing required column; it stores a non-filesystem marker
    identifying the upload, not a path to a saved server-side copy.
    """
    if PreparedSampleID <= 0 or not files or len(files) != len(replicateNumbers):
        raise HTTPException(422, 'One replicate number is required per file')
    if len(set(replicateNumbers)) != len(replicateNumbers) or any(n <= 0 for n in replicateNumbers):
        raise HTTPException(422, 'Replicate numbers must be unique and positive')
    prepared = []
    try:
        for file, replicate in zip(files, replicateNumbers):
            original = Path(file.filename or '').name
            if not original.lower().endswith('.xld'):
                raise HTTPException(422, 'Only XLD exports can populate the existing measurement tables')
            content = await file.read(MAX_FILE + 1)
            if not content or len(content) > MAX_FILE:
                raise HTTPException(413, 'XLD must contain 1 to 50 MiB of data')
            distribution = parse_xld_bytes(content)
            metadata = parse_xld_metadata(content)
            prepared.append((replicate, original, distribution, metadata))
        with connection() as db:
            with db.transaction():
                if not db.fetchInfo('SELECT PreparedSampleID FROM PreparedSample WHERE PreparedSampleID=?', (PreparedSampleID,)):
                    raise HTTPException(404, 'Prepared mixture not found')
                ids = []
                for replicate, original, distribution, metadata in prepared:
                    marker = f'camsizer-memory://{PreparedSampleID}/{replicate}/{uuid4().hex}'
                    record_id, _ = db.insertItemsTable('''INSERT INTO CamSizerMeasurement
                        (PreparedSampleID, ReplicateNumber, FileName, FilePath,
                         MeasurementDate, MeasurementType) VALUES (?,?,?,?,?,?)''',
                        (PreparedSampleID, replicate, original, marker,
                         metadata['date'], f"{metadata['configuration']} | {metadata['basis']}"))
                    ids.append(record_id)
                    for lo, hi, p3, q3, spht, symm, bl, pdn in distribution:
                        db.insertItemsTable('''INSERT INTO CamSizerDistribution
                            (CamSizerMeasurementID,LowerSize,UpperSize,p3,Q3,SPHT3,Symm3,BL3,PDN)
                            VALUES (?,?,?,?,?,?,?,?,?)''',
                            (record_id,lo,hi,p3,q3,spht,symm,bl,pdn))
                refresh_variability(db, PreparedSampleID)
        return {'success': True, 'records': ids,
                'measurements': [{'replicate': rep, 'fileName': original,
                                  'metadata': metadata} for rep, original, _, metadata in prepared],
                'message': 'XLD values registered in SQLite; no source file saved'}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, 'Duplicate CamSizer replicate') from exc
    finally:
        for file in files:
            await file.close()
