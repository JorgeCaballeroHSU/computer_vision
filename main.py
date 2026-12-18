"""FastAPI entry point for the PSD project.

Uses direct parameterized SQL with the new Database/Schema classes.
A Sample represents a photograph; PreparedSample identifies its physical mixture.
Raw TFRecords must be registered before dataset-level preprocessing starts.
Training integration requires the updated trainModel() and frontend request fields.
"""
import asyncio
import json
import logging
import os
import sqlite3
import tempfile
from contextlib import contextmanager
from pathlib import Path as FilePath
from typing import Any, Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.Database.Database import Database, Schema
from app.dataBaseFill import dataBaseFill, PreprocessingImages
from app.trainModel import trainModel
from app.prediction import prediction
from app.Preprocessing.TFRecorder import TFRecorder
from app.Files.Path import Path
from app.Tools.Format import addDataType
from app.camsizer_routes import router as camsizer_router
from app.processing_routes import processing_router
from app.raf_preview_routes import raf_preview_router




logger = logging.getLogger(__name__)
BASE_DIR = FilePath(__file__).resolve().parent
DATABASE_FILE = os.getenv('PSD_DATABASE_PATH', str(BASE_DIR / 'database' / 'database.db'))
FilePath(DATABASE_FILE).parent.mkdir(parents=True, exist_ok=True)
Schema(DATABASE_FILE)
app = FastAPI(title='PSD Computer Vision')
app.include_router(camsizer_router)
app.include_router(processing_router)
app.mount('/static', StaticFiles(directory=str(BASE_DIR / 'static')), name='static')
app.include_router(raf_preview_router)
# Independent morphology endpoints reuse the same SQLite database and photographs.
from app.grain_routes import create_grain_router
app.include_router(create_grain_router(DATABASE_FILE))


# SQL identifiers are never taken from requests. Values are bound with ?.
COLUMNS = {
    'Dataset': ('ProjectName', 'MaterialType', 'Created', 'Description'),
    'CameraInfo': ('Manufacturer', 'CameraModel', 'ISO', 'Focus', 'ExposureTime',
                   'FlashMode', 'FocalLength', 'Objective', 'Extension'),
    'MaterialType': ('PreparedSampleID', 'mm0063', 'mm0125', 'mm0250', 'mm0400', 'mm0500',
                     'mm1000', 'mm2000', 'mm4000', 'mm8000', 'mm1600', 'mm3200'),
}
KEYS = {'Dataset': 'DatasetID', 'CameraInfo': 'CameraInfoID',
        'MaterialType': 'MaterialTypeID'}
SAND_COLUMNS = ('mm0063', 'mm0125', 'mm0250', 'mm0400', 'mm0500', 'mm1000')
SAND_LABELS = ('0.063', '0.125', '0.250', '0.400', '0.500', '1.000')

@contextmanager
def database():
    """Open a connection and guarantee its closure, including on errors."""
    db = Database(DATABASE_FILE)
    db.openConnection()
    try:
        yield db
    finally:
        db.closeConnection()

class TableRequest(BaseModel):
    """Request for an allowlisted table operation."""
    clientDataset: dict[str, Any]
    action: Literal['add', 'modify', 'delete'] = 'add'

def table_operation(table: str, request: TableRequest) -> dict:
    """Perform validated, parameterized CRUD and return updated table rows.

    Primary keys are required for modify/delete. The old table-wrapper
    classes and deleted Dataset()/CameraInfo()/MaterialType() functions
    are not used.
    """
    columns, pk = COLUMNS[table], KEYS[table]
    data = request.clientDataset
    if table == 'MaterialType':
        if request.action != 'add':
            raise HTTPException(405, 'Reference PSDs cannot be modified independently')
        if type(data.get('PreparedSampleID')) is not int or data['PreparedSampleID'] <= 0:
            raise HTTPException(422, 'Select a prepared mixture')
        values = [data.get(key) for key in SAND_COLUMNS]
        if any(type(value) not in (float, int) or not 0 <= value <= 100 for value in values):
            raise HTTPException(422, 'All six PSD fractions must be valid percentages')
        if abs(sum(values)-100) > 0.01:
            raise HTTPException(422, 'Reference PSD must total 100 percent')
    if set(data) - set(columns) - {pk}:
        raise HTTPException(422, 'Unsupported database field')
    try:
        with database() as db:
            with db.transaction():
                if request.action == 'add':
                    selected = [c for c in columns if c in data]
                    if not selected:
                        raise HTTPException(422, 'No fields supplied')
                    placeholders = ', '.join('?' for _ in selected)
                    sql = f"INSERT INTO {table} ({', '.join(selected)}) VALUES ({placeholders})"
                    try:
                        last_id, _ = db.insertItemsTable(sql, tuple(data[c] for c in selected))
                    except sqlite3.IntegrityError as exc:
                        raise HTTPException(409, 'Duplicate record or conflicting PSD') from exc
                else:
                    record_id = data.get(pk)
                    if type(record_id) is not int or record_id <= 0:
                        raise HTTPException(422, f'{pk} must be positive')
                    if request.action == 'modify':
                        selected = [c for c in columns if c in data]
                        if not selected:
                            raise HTTPException(422, 'No update fields')
                        assignments = ', '.join(f'{c}=?' for c in selected)
                        _, changed = db.updateItem(
                            f'UPDATE {table} SET {assignments} WHERE {pk}=?',
                            tuple(data[c] for c in selected) + (record_id,))
                    else:
                        _, changed = db.executeStatement(
                            f'DELETE FROM {table} WHERE {pk}=?', (record_id,))
                    if changed != 1:
                        raise HTTPException(404, 'Record not found')
                    last_id = None
            rows = db.fetchInfo(f'SELECT * FROM {table} ORDER BY {pk}')
            return {'success': True, 'data': rows, 'lastID': last_id}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception('Database operation failed: %s', exc)
        raise HTTPException(500, 'Database operation failed') from exc

def latest(table: str):
    """Return the highest-ID record, rather than the last unordered row."""
    with database() as db:
        rows = db.fetchInfo(f'SELECT * FROM {table} ORDER BY {KEYS[table]} DESC LIMIT 1')
    return rows[0] if rows else None

@app.get('/')
def loadPage():
    """Serve the main page."""
    return FileResponse(BASE_DIR / 'templates' / 'index.html')

@app.get('/annotation')
def annotation():
    """Serve the annotation page."""
    return FileResponse(BASE_DIR / 'templates' / 'annotation.html')

@app.get('/training')
def trainingPage():
    """Serve the training page."""
    return FileResponse(BASE_DIR / 'templates' / 'training.html')

@app.get('/prediction')
def predictionPage():
    """Serve the prediction page."""
    return FileResponse(BASE_DIR / 'templates' / 'prediction.html')

@app.post('/dataset')
def handleDataset(request: TableRequest):
    """Manage a dataset."""
    return table_operation('Dataset', request)

@app.get('/dataset/latest')
def getDataset():
    """Return the most recently registered DatasetID."""
    return latest('Dataset')

class PreparedSampleRequest(BaseModel):
    """Register a physical mixture under an existing project."""
    DatasetID: int = Field(gt=0)
    SampleLabel: str = Field(min_length=1, max_length=255)
    PreparationDate: str | None = None
    Description: str | None = None


@app.get('/annotation/options')
def annotation_options():
    """Load authoritative project, mixture, camera, and PSD choices.

    The browser may remember identifiers, but it must validate them against
    these database records after every page reload.
    """
    with database() as db:
        return {
            'datasets': db.fetchInfo("""SELECT DatasetID, ProjectName, MaterialType,
                Created, Description FROM Dataset ORDER BY DatasetID DESC"""),
            'mixtures': db.fetchInfo("""SELECT PreparedSampleID, DatasetID,
                SampleLabel, PreparationDate, Description FROM PreparedSample
                ORDER BY PreparedSampleID DESC"""),
            'cameras': db.fetchInfo("""SELECT *
                FROM CameraInfo ORDER BY CameraInfoID DESC"""),
            'materials': db.fetchInfo("""SELECT * FROM MaterialType
                ORDER BY MaterialTypeID DESC"""),
        }


@app.get('/annotation/mixtures/{mixture_id}/psd')
def mixture_reference_psd(mixture_id: int):
    """Return the unique nominal PSD belonging to this physical mixture."""
    with database() as db:
        rows = db.fetchInfo('SELECT * FROM MaterialType WHERE PreparedSampleID=?', (mixture_id,))
    return rows[0] if rows else None

@app.get('/annotation/mixtures/{mixture_id}/camsizer')
def mixture_camsizer_list(mixture_id: int):
    """Return already associated CamSizer measurement files for one mixture."""
    with database() as db:
        return db.fetchInfo('SELECT * FROM CamSizerMeasurement WHERE PreparedSampleID=? ORDER BY ReplicateNumber', (mixture_id,))


STORAGE_ROOT = os.environ.get('GRAINLENS_DATA_ROOT', '')

@app.delete('/annotation/projects/{dataset_id}')
def delete_annotation_project(dataset_id: int):
    """Delete a project hierarchy only after explicit UI confirmation."""
    from app.GrainLensDeletion import delete_tree
    try:
        with database() as db:
            return {'deleted': delete_tree(db.conn, 'Dataset', dataset_id, allowed_roots=[STORAGE_ROOT])}
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.delete('/annotation/mixtures/{mixture_id}')
def delete_annotation_mixture(mixture_id: int):
    """Delete one mixture hierarchy without deleting reusable PSD/camera rows."""
    from app.GrainLensDeletion import delete_tree
    try:
        with database() as db:
            return {'deleted': delete_tree(db.conn, 'PreparedSample', mixture_id, allowed_roots=[STORAGE_ROOT])}
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.post('/prepared-samples', status_code=201)
def create_prepared_sample(request: PreparedSampleRequest):
    """Create a physical mixture and return its SQLite-generated identifier.

    A project must already exist. Labels are globally unique under the
    current schema, so duplicate labels are rejected without overwriting data.
    """
    import sqlite3
    label = request.SampleLabel.strip()
    if not label:
        raise HTTPException(422, 'Mixture label cannot be empty')
    try:
        with database() as db:
            with db.transaction():
                exists = db.fetchInfo('SELECT DatasetID FROM Dataset WHERE DatasetID=?',
                                      (request.DatasetID,))
                if not exists:
                    raise HTTPException(404, 'Project not found')
                new_id, _ = db.insertItemsTable("""INSERT INTO PreparedSample
                    (DatasetID, SampleLabel, PreparationDate, Description)
                    VALUES (?, ?, ?, ?)""",
                    (request.DatasetID, label, request.PreparationDate or None,
                     request.Description or None))
        return {'success': True, 'PreparedSampleID': new_id}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, 'Mixture label already exists') from exc


@app.post('/camera-info')
def handleCameraInfo(request: TableRequest):
    """Manage camera information."""
    return table_operation('CameraInfo', request)

@app.get('/camera-info/latest')
def getCameraInfo():
    """Return the most recently registered camera configuration."""
    return latest('CameraInfo')

@app.post('/material-type')
def handleMaterialType(request: TableRequest):
    """Manage nominal PSD fractions."""
    return table_operation('MaterialType', request)

@app.get('/material-type/latest')
def getMaterialType():
    """Return the most recently registered PSD vector."""
    return latest('MaterialType')

async def save_upload(upload: UploadFile, path: str) -> None:
    """Write uploaded bytes in chunks with a 200 MiB safety limit."""
    size = 0
    with open(path, 'wb') as output:
        while chunk := await upload.read(1024 * 1024):
            size += len(chunk)
            if size > 200 * 1024 * 1024:
                raise HTTPException(413, 'Image too large')
            output.write(chunk)
    if size == 0:
        raise HTTPException(422, 'Empty image')

def validate_jpeg(path: str) -> None:
    """Check JPEG contents rather than trusting an uploaded filename."""
    import tensorflow as tf
    try:
        tf.io.decode_jpeg(tf.io.read_file(path), channels=3)
    except Exception as exc:
        raise HTTPException(422, 'Invalid JPEG image') from exc

@app.post('/upload-image')
async def handleImage(file: UploadFile = File(...)):
    """Save an image in a unique temporary path, without registration.

    Use /sample for experimental images requiring database traceability.
    """
    folder = BASE_DIR / 'temp_uploads'
    folder.mkdir(exist_ok=True)
    fd, path = tempfile.mkstemp(suffix='.jpg', dir=folder)
    os.close(fd)
    try:
        await save_upload(file, path)
        validate_jpeg(path)
        return {'message': 'File uploaded successfully', 'path': path}
    except Exception:
        os.unlink(path)
        raise
    finally:
        await file.close()

@app.post('/sample')
async def handleSample(clientDataset: str = Form(...), action: str = Form('add'),
                       file: UploadFile = File(...)):
    """Register a photograph and raw TFRecord, then start preprocessing.

    Explicit IDs are required; never use MAX(ID) to infer relationships.
    A raw TFRecord failure prevents preprocessing. A partial failure may leave
    a registered photograph for later recovery, and is reported as an error.
    """
    try:
        data = json.loads(clientDataset)
        if not isinstance(data, dict):
            raise ValueError('Expected JSON object')
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, 'Invalid sample metadata JSON') from exc
    for field in ('DatasetID', 'PreparedSampleID', 'CameraInfoID', 'MaterialTypeID'):
        if type(data.get(field)) is not int or data[field] <= 0:
            raise HTTPException(422, f'{field} must be positive')
    if not data.get('CaptureTime') or action != 'add':
        raise HTTPException(422, 'CaptureTime and action=add required')
    try:
        # dataBaseFill remains responsible for atomic photograph registration.
        result = await asyncio.to_thread(dataBaseFill, data, action, file, DATABASE_FILE)
        if not result.get('success'):
            raise HTTPException(500, 'Photograph registration failed')
        sample_id, dataset_id = result['SampleID'], data['DatasetID']
        # Idempotent registration: never serialize or recreate a linked raw TFRecord.
        # A repeated upload may request another preprocessing pass if needed.
        if result.get('existing') and result.get('TFRecordingID'):
            with database() as db:
                linked = db.fetchInfo("""SELECT T.TFRecordingID, T.FilePath
                    FROM Sample S JOIN TFRecording T
                      ON T.TFRecordingID=S.TFRecordingID
                    WHERE S.SampleID=? AND S.DatasetID=?""", (sample_id, dataset_id))
            if len(linked) != 1 or not os.path.isfile(linked[0]['FilePath']):
                raise HTTPException(409, 'Registered TFRecord is missing; reset test data explicitly')
            thread = PreprocessingImages({'DatasetID': dataset_id}, DATABASE_FILE)
            return {'success': True, 'existing': True, 'SampleID': sample_id,
                    'label': result['label'], 'TFRecordingID': linked[0]['TFRecordingID'],
                    'preprocessingStatus': 'RUNNING',
                    'ProcessingJobID': thread.processingJobID}
        if result.get('existing'):
            # A previous registration stopped before the raw TFRecord was linked.
            # Avoid overwriting an orphaned file; report a recoverable test-data conflict.
            raw_dir = Path(dbFile=DATABASE_FILE, datasetID=dataset_id).loadPath('tfrecord')
            raw_path = os.path.join(raw_dir, addDataType(result['label'], 'tfrec'))
            if os.path.lexists(raw_path):
                raise HTTPException(409, 'Unlinked raw TFRecord exists; reset test data explicitly')
        with database() as db:
            rows = db.fetchInfo('''SELECT MT.mm0063, MT.mm0125, MT.mm0250,
                MT.mm0400, MT.mm0500, MT.mm1000
                FROM Sample S JOIN MaterialType MT ON MT.MaterialTypeID=S.MaterialTypeID
                WHERE S.SampleID=? AND S.DatasetID=?''', (sample_id, dataset_id))
        if len(rows) != 1 or any(rows[0][c] is None for c in SAND_COLUMNS):
            raise ValueError('Sand reference PSD is incomplete')
        tf_dir = Path(dbFile=DATABASE_FILE, datasetID=dataset_id).loadPath('tfrecord')
        recorder = TFRecorder(tfrecordDir=tf_dir, numFractions=6)
        record = recorder.createTFRecord(result['path'], result['label'],
                                         [rows[0][c] for c in SAND_COLUMNS])
        name = addDataType(result['label'], 'tfrec')
        target = os.path.join(tf_dir, name)
        recorder.saveTFRecord(name, tf_dir, record)
        try:
            with database() as db:
                with db.transaction():
                    tf_id, _ = db.insertItemsTable('''INSERT INTO TFRecording
                        (Label, FilePath, RepresentationVersion) VALUES (?, ?, ?)''',
                        (result['label'], target, 'RGB_FLOAT32_0_1_V2'))
                    _, count = db.updateItem('''UPDATE Sample SET TFRecordingID=?
                        WHERE SampleID=? AND TFRecordingID IS NULL''', (tf_id, sample_id))
                    if count != 1:
                        raise ValueError('TFRecord linkage failed')
        except Exception:
            os.unlink(target)
            raise
        # Starts one dataset-level worker; completion is NOT yet guaranteed.
        thread = PreprocessingImages({'DatasetID': dataset_id}, DATABASE_FILE)
        return {'success': True, 'SampleID': sample_id, 'label': result['label'],
                'TFRecordingID': tf_id, 'preprocessingStatus': 'STARTED',
                'ProcessingJobID': thread.processingJobID}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception('Sample pipeline failed: %s', exc)
        raise HTTPException(500, 'Sample pipeline failed; inspect server logs') from exc
    finally:
        await file.close()

@app.get('/preprocessing/status/{jobID}')
def preprocessingStatus(jobID: str):
    """Return persistent preprocessing status for a specific job identifier."""
    with database() as db:
        rows = db.fetchInfo("""
            SELECT ProcessingJobID, DatasetID, Status, StartedAt,
                   FinishedAt, ErrorMessage FROM ProcessingJob
            WHERE ProcessingJobID=?
        """, (jobID,))
    if not rows:
        raise HTTPException(404, 'Preprocessing job not found')
    return rows[0]


@app.get('/sample/by-capture-time')
def get_sample_by_capture_time(captureTime: str):
    """Look up a sample by capture timestamp with parameterized SQL."""
    with database() as db:
        rows = db.fetchInfo('SELECT * FROM Sample WHERE CaptureTime=? ORDER BY SampleID',
                            (captureTime.replace('T', ' '),))
    return {'exists': bool(rows), 'data': rows[0] if rows else None}

class TrainingRequest(BaseModel):
    """CNN experiment request, including weight initialization and seeds."""
    ModelName: str
    DatasetID: int = Field(gt=0)
    TrainingPercentage: int = Field(default=70, gt=0, lt=100)
    ValidationPercentage: int = Field(default=15, gt=0, lt=100)
    TestPercentage: int = Field(default=15, gt=0, lt=100)
    LearningRate: float = Field(gt=0)
    BatchSize: int = Field(gt=0)
    Epochs: int = Field(gt=0)
    WeightsInitialization: Literal['random', 'imagenet'] = 'random'
    SplitSeed: int = 42
    TrainingSeed: int = 123

@app.post('/train')
def handleTraining(request: TrainingRequest):
    """Train a CNN synchronously using an explicit run configuration.

    TODO: trainModel() must consume these fields and persist them in the new
    ModelVersion/Hyperparameter/DatasetSplit schema. A durable job runner is
    recommended for long experiments; this endpoint is not backgrounded.
    """
    if request.TrainingPercentage + request.ValidationPercentage + request.TestPercentage != 100:
        raise HTTPException(422, 'Training, validation and test must total 100%')
    data = request.model_dump() if hasattr(request, 'model_dump') else request.dict()
    data['WeightsInitialization'] = (None if data['WeightsInitialization'] == 'random'
                                     else 'imagenet')
    try:
        return {'success': True, 'results': trainModel(data, DATABASE_FILE)}
    except Exception as exc:
        logger.exception('Training failed: %s', exc)
        raise HTTPException(500, 'Training failed; inspect server logs') from exc

@app.get('/training/datasets')
def getTrainingDatasets():
    """List registered datasets in descending ID order."""
    with database() as db:
        return db.fetchInfo('SELECT DatasetID, ProjectName, MaterialType, Created FROM Dataset ORDER BY DatasetID DESC')

@app.get('/training/trained-models')
def getTrainedModels():
    """List training runs with available validation metrics."""
    with database() as db:
        return db.fetchInfo('''SELECT M.ModelName, MV.ModelVersionID, MV.ModelVersion,
            MV.TrainingStatus, MV.CreatedAt, MM.MSE, MM.MAE, MM.r2, MM.loss
            FROM ModelVersion MV JOIN Model M ON M.ModelID=MV.ModelID
            LEFT JOIN ModelMetric MM ON MM.ModelVersionID=MV.ModelVersionID
              AND MM.DatasetPartition='VALIDATION' AND MM.EvaluationLevel='TILE'
            ORDER BY MV.CreatedAt DESC''')

@app.get('/prediction/models')
def getPredictionModels():
    """List models with completed versions and checkpoint references."""
    with database() as db:
        return db.fetchInfo('''SELECT DISTINCT M.ModelName FROM Model M
            JOIN ModelVersion MV ON MV.ModelID=M.ModelID
            WHERE MV.TrainingStatus='COMPLETED' AND MV.ModelWeightsID IS NOT NULL
            ORDER BY M.ModelName''')

@app.get('/prediction/versions/{modelName}')
def getPredictionVersions(modelName: str):
    """List completed model versions with available validation metrics."""
    with database() as db:
        return db.fetchInfo('''SELECT MV.ModelVersionID, MV.ModelVersion, MV.CreatedAt,
            MM.MSE, MM.MAE, MM.r2, MM.loss FROM ModelVersion MV
            JOIN Model M ON M.ModelID=MV.ModelID
            LEFT JOIN ModelMetric MM ON MM.ModelVersionID=MV.ModelVersionID
              AND MM.DatasetPartition='VALIDATION' AND MM.EvaluationLevel='TILE'
            WHERE M.ModelName=? AND MV.TrainingStatus='COMPLETED'
            ORDER BY MV.ModelVersion DESC''', (modelName,))

@app.post('/prediction/run')
async def runPrediction(image: UploadFile = File(...), model: str = Form(...),
                        version: int = Form(...)):
    """Predict six-fraction sand PSD using a completed model checkpoint.

    Unique temporary files are removed after inference. Unsupported material
    fraction configurations and U-Net are explicitly rejected.
    """
    if model.lower() == 'unet':
        raise HTTPException(422, 'U-Net direct PSD inference is postponed')
    with database() as db:
        rows = db.fetchInfo('''SELECT MV.ModelVersionID, MW.ModelWeightsPath,
            D.MaterialType, H.Hyperparameters FROM Model M
            JOIN ModelVersion MV ON MV.ModelID=M.ModelID
            JOIN ModelWeights MW ON MW.ModelWeightsID=MV.ModelWeightsID
            JOIN Dataset D ON D.DatasetID=MV.DatasetID
            JOIN Hyperparameter H ON H.HyperparameterID=MV.HyperparameterID
            WHERE M.ModelName=? AND MV.ModelVersion=?
              AND MV.TrainingStatus='COMPLETED' ''', (model, version))
    if len(rows) != 1:
        raise HTTPException(404 if not rows else 409, 'Model version not uniquely available')
    row = rows[0]
    if row['MaterialType'].strip().lower() != 'sand':
        raise HTTPException(422, 'Non-sand fraction ordering is not configured')
    if not os.path.isfile(row['ModelWeightsPath']):
        raise HTTPException(404, 'Checkpoint file not found')
    try:
        config = json.loads(row['Hyperparameters'])
    except (TypeError, ValueError) as exc:
        raise HTTPException(409, 'Invalid saved experiment configuration') from exc
    if (config.get('preprocessingVersion') != 'MODEL_INPUT_V2' or
        config.get('tfrecordRepresentation') != 'RGB_FLOAT32_0_1_V2' or
        config.get('tileSize') != 512 or config.get('tileStride') != 206 or
        config.get('numFractions') != 6 or
        config.get('aggregation') != 'mean_tile_predictions' or
        config.get('ModelName') != model.lower()):
        raise HTTPException(409, 'Unverified checkpoint preprocessing version')
    fd, temp_path = tempfile.mkstemp(suffix='.jpg')
    os.close(fd)
    try:
        await save_upload(image, temp_path)
        validate_jpeg(temp_path)
        fractions = await asyncio.to_thread(
            prediction, imagePath=temp_path, modelName=model,
            modelWeightsPath=row['ModelWeightsPath'], numClasses=6,
            fractionLabels=SAND_LABELS)
        return {'success': True, 'fractions': fractions,
                'ModelVersionID': row['ModelVersionID']}
    finally:
        os.unlink(temp_path)
        await image.close()

@app.get("/grain-morphology")
async def grain_morphology_page():
    """Display the German grain morphology annotation interface."""
    return FileResponse(
        BASE_DIR / "templates" / "grain_morphology_annotation.html"
    )