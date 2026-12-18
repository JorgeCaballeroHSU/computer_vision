"""Register PSD photographs and create traceable derived TFRecords.

This module coordinates three operations:
    dataBaseFill: register a photograph belonging to a PreparedSample.
    PreprocessingImages: tile raw TFRecords and augment their tiles.
    AugmentationImages: augment one registered preprocessing output.

All new image tensors use RGB float32 in [0, 1]; reference PSD values remain
percentages. Historical TFRecords are never rewritten or converted implicitly.
Database IDs, not labels or filenames, establish experimental provenance.

The SQLite transaction manager cannot atomically commit filesystem writes.
New files are therefore written without overwriting existing files, and are
removed if their corresponding database transaction fails. Process crashes
can still leave orphan files, which must be audited before final experiments.

The preprocessing worker is intentionally single-threaded per invocation.
Only one dataset-level worker may run for a given DatasetID in this process.
The returned Thread means STARTED, not COMPLETED. Job status persistence and
cross-process coordination remain TODOs for the application integration.
"""

import hashlib
from app.Preprocessing.PhotoInput import decode as decode_photo
from app.Preprocessing.ProcessingConfig import load as load_processing
import json
import logging
import os
import tempfile
import threading
import uuid
from pathlib import Path as FilePath

import tensorflow as tf

from app.Database.Database import Database
from app.Files.Path import Path
from app.Files.Label import LabelPreprocessing, LabelTFRecording
from app.Tools.Format import addDataType
from app.Preprocessing.TFRecorder import TFRecorder
from app.Preprocessing.Tailing import Tailing
from app.Preprocessing.DataAugmentation import Flipping, ColorDistortion

logger = logging.getLogger(__name__)
TILE_SIZE = 512
TILE_STRIDE = 206
AUGMENTATION_BASE_SEED = 42
REPRESENTATION_VERSION = "RGB_FLOAT32_0_1_V2"
TILING_PARAMETERS = {"size": TILE_SIZE, "stride": TILE_STRIDE, "padding": "VALID"}
COLOR_PARAMETERS = {"brightness": 0.1, "contrast": 0.5,
                    "saturation": 0.25, "hue": 0.1}
METHODS = ("flippinghorizontal", "flippingvertical", "color distortion")
METHOD_LABELS = {"flippinghorizontal": "flippinghorizontal",
                 "flippingvertical": "flippingvertical", "color distortion": "color"}

# In-process guard only. Separate FastAPI workers need persistent job locking.
_worker_guard = threading.Lock()
_active_datasets: set[int] = set()
_pending_datasets: set[int] = set()


def _positive_id(data: dict, name: str) -> int:
    """Return a required positive integer identifier; reject booleans."""
    value = data.get(name)
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _open_database(db_file: str) -> Database:
    """Create and open one connection for the calling thread."""
    db = Database(db_file)
    db.openConnection()
    return db


def _one(db: Database, sql: str, values: tuple) -> dict:
    """Fetch exactly one row or reject missing/ambiguous relationships."""
    rows = db.fetchInfo(statement=sql, values=values)
    if len(rows) != 1:
        raise ValueError(f"Expected one related database record, found {len(rows)}")
    return rows[0]


def _sha256(path: str) -> str:
    """Calculate a content checksum for later experimental-file verification."""
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _seed(source_label: str, method: str, base_seed: int) -> int:
    """Derive a stable seed independent of database row IDs and file ordering."""
    payload = f"{base_seed}|{source_label}|{method}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:4], "big") & 0x7fffffff


def _validate_rgb(image: tf.Tensor) -> tf.Tensor:
    """Reject images that do not match the new TFRecord RGB float32 convention."""
    image = tf.convert_to_tensor(image)
    if image.dtype != tf.float32:
        raise TypeError("Image must be float32")
    tf.debugging.assert_rank(image, 3)
    tf.debugging.assert_equal(tf.shape(image)[-1], 3)
    tf.debugging.assert_positive(tf.shape(image)[:2])
    tf.debugging.assert_all_finite(image, "Image contains non-finite values")
    tf.debugging.assert_greater_equal(image, 0.0)
    tf.debugging.assert_less_equal(image, 1.0)
    return image


def _save_record(recorder: TFRecorder, destination: str, payload: bytes) -> None:
    """Write a new TFRecord without replacing an existing experimental file.

    The temporary file is created in the destination directory and hard-linked
    into place. The link fails if the destination already exists. A hard-link
    capable local filesystem is required; this should be tested on the actual
    Windows/WSL storage volume before production use.
    """
    folder = os.path.dirname(destination)
    os.makedirs(folder, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".pending_tf_", dir=folder)
    os.close(fd)
    try:
        with tf.io.TFRecordWriter(temporary) as writer:
            writer.write(payload)
        os.link(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _source_record(db: Database, preprocessing_id: int) -> dict:
    """Resolve a tile to its original photograph, mixture and dataset.

    JunctionPre.PreprocessingID is unique in the revised schema, so a tile
    must have exactly one source TFRecord. An inconsistent join fails closed.
    """
    return _one(db, """
        SELECT P.PreprocessingID, P.Label, P.FilePath,
               P.RepresentationVersion, S.DatasetID, S.PreparedSampleID
        FROM Preprocessing P
        JOIN JunctionPre JP ON JP.PreprocessingID = P.PreprocessingID
        JOIN Sample S ON S.TFRecordingID = JP.TFRecordingID
        WHERE P.PreprocessingID = ?
    """, (preprocessing_id,))


def dataBaseFill(clientAnswer: dict, action: str, file, dbFile: str) -> dict:
    """Register one uploaded JPEG photograph of a prepared soil mixture.

    Args:
        clientAnswer: Dictionary containing DatasetID, PreparedSampleID,
            CameraInfoID, MaterialTypeID, and CaptureTime.
        action: Only "add" is supported.
        file: FastAPI UploadFile with a readable binary ``file`` stream.
        dbFile: SQLite database path.

    Returns:
        Dictionary with success, SampleID, label, and path on success;
        success=False and a message on failure.

    The photograph receives its database-generated SampleID before its final
    label is constructed. The label is based on PreparedSample.SampleLabel,
    followed by IMG and a six-digit SampleID. Files are not overwritten.
    """
    db = None
    temporary = None
    final_path = None
    created_final = False
    committed = False
    try:
        if action != "add" or file is None or not hasattr(file, "file"):
            raise ValueError("An uploaded file and action='add' are required")
        dataset_id = _positive_id(clientAnswer, "DatasetID")
        mixture_id = _positive_id(clientAnswer, "PreparedSampleID")
        camera_id = _positive_id(clientAnswer, "CameraInfoID")
        material_id = _positive_id(clientAnswer, "MaterialTypeID")
        capture_time = clientAnswer.get("CaptureTime")
        if not isinstance(capture_time, str) or not capture_time.strip():
            raise ValueError("CaptureTime must be a nonempty string")

        db = _open_database(dbFile)
        mixture = _one(db, """SELECT SampleLabel FROM PreparedSample
            WHERE PreparedSampleID=? AND DatasetID=?""", (mixture_id, dataset_id))
        _one(db, "SELECT CameraInfoID FROM CameraInfo WHERE CameraInfoID=?", (camera_id,))
        _one(db, "SELECT MaterialTypeID FROM MaterialType WHERE MaterialTypeID=? AND PreparedSampleID=?",
             (material_id, mixture_id))
        # An exact repeat returns the original SampleID; never insert a duplicate.
        existing = db.fetchInfo("""SELECT SampleID, Label, FilePath, PreparedSampleID,
            MaterialTypeID, TFRecordingID FROM Sample WHERE CaptureTime=?
            AND DatasetID=? AND CameraInfoID=?""", (capture_time, dataset_id, camera_id))
        if existing:
            row = existing[0]
            position = file.file.tell()
            incoming = hashlib.sha256()
            for block in iter(lambda: file.file.read(1024 * 1024), b''):
                incoming.update(block)
            file.file.seek(position)
            if (row['PreparedSampleID'] != mixture_id or row['MaterialTypeID'] != material_id
                or not os.path.isfile(row['FilePath'])
                or incoming.hexdigest() != _sha256(row['FilePath'])):
                raise ValueError('Capture timestamp is already registered to a different photograph or context')
            return {'success': True, 'existing': True, 'SampleID': row['SampleID'],
                    'label': row['Label'], 'path': row['FilePath'],
                    'TFRecordingID': row['TFRecordingID']}
        # Directory selection uses the explicit DatasetID, not the latest row.
        destination_dir = Path(dbFile=dbFile, datasetID=dataset_id).loadPath("image")
        extension = os.path.splitext(file.filename or '')[1].lower()
        if extension not in ('.jpg', '.jpeg', '.raf'):
            raise ValueError('Only JPEG and RAF photographs are supported')
        fd, temporary = tempfile.mkstemp(prefix=".pending_sample_", suffix=extension,
                                          dir=destination_dir)
        with os.fdopen(fd, "wb") as output:
            total = 0
            while chunk := file.file.read(1024 * 1024):
                total += len(chunk)
                if total > 200 * 1024 * 1024:
                    raise ValueError("Uploaded image exceeds 200 MiB")
                output.write(chunk)
        if total == 0:
            raise ValueError("Uploaded image is empty")
        # Verify JPEG bytes, not the client-provided extension.
        decoded = decode_photo(temporary)
        tf.debugging.assert_equal(tf.shape(decoded)[-1], 3)

        with db.transaction():
            temp_label = f"PENDING_{uuid.uuid4().hex}"
            sample_id, count = db.insertItemsTable("""
                INSERT INTO Sample (Label, FilePath, CaptureTime, CameraInfoID,
                    DatasetID, MaterialTypeID, PreparedSampleID)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (temp_label, temporary, capture_time, camera_id,
                  dataset_id, material_id, mixture_id))
            if count != 1 or not sample_id:
                raise RuntimeError("Sample insertion failed")
            # Reject unsafe prepared-sample labels before using them as names.
            prefix = mixture["SampleLabel"]
            if not isinstance(prefix, str) or not prefix.strip() or any(
                c in prefix for c in ("/", "\\", "\x00", ":", "..")
            ):
                raise ValueError("PreparedSample.SampleLabel is not filename-safe")
            label = f"{prefix}_IMG_{sample_id:06d}"
            final_path = os.path.join(destination_dir, addDataType(label, extension.lstrip('.')))
            # Hard-link avoids clobbering an existing photograph.
            os.link(temporary, final_path)
            created_final = True
            _, changed = db.updateItem("""UPDATE Sample SET Label=?, FilePath=?
                WHERE SampleID=?""", (label, final_path, sample_id))
            if changed != 1:
                raise RuntimeError("Sample label update failed")
        committed = True
        return {"success": True, "SampleID": sample_id,
                "label": label, "path": final_path}
    except Exception as error:
        logger.exception("Photograph registration failed: %s", error)
        if created_final and not committed and final_path:
            try:
                os.unlink(final_path)
            except OSError:
                logger.exception("Failed to remove uncommitted photograph")
        return {"success": False, "message": str(error)}
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)
        if db is not None:
            db.closeConnection()


def _augment(db: Database, recorder: TFRecorder, image: tf.Tensor,
             targets: list[float], preprocessing_id: int, source_label: str,
             method: str, output_dir: str, settings: dict | None = None) -> None:
    """Create and register one augmentation synchronously.

    Existing records are reused only when the output file exists and its
    checksum matches the registered checksum. An existing unregistered file
    is treated as an integrity problem, never silently overwritten.
    """
    if method not in METHODS:
        raise ValueError(f"Unsupported augmentation method: {method}")
    label = LabelTFRecording(source_label, METHOD_LABELS[method]).generateTensorFlowRecordLabel()
    destination = os.path.join(output_dir, addDataType(label, "tfrec"))
    existing = db.fetchInfo("""
        SELECT A.AugmentationID, A.FileSHA256 FROM Augmentation A
        JOIN JunctionAugmentation JA ON JA.AugmentationID=A.AugmentationID
        WHERE JA.PreprocessingID=? AND A.Method=? AND A.FilePath=?
    """, (preprocessing_id, method, destination))
    if existing:
        if len(existing) != 1 or not os.path.isfile(destination):
            raise RuntimeError(f"Invalid existing augmentation: {destination}")
        checksum = existing[0]["FileSHA256"]
        if checksum and checksum != _sha256(destination):
            raise RuntimeError(f"Augmentation checksum mismatch: {destination}")
        return
    if os.path.lexists(destination):
        raise FileExistsError(f"Unregistered augmentation already exists: {destination}")

    settings = settings or load_processing(db._filePath, _source_record(db, preprocessing_id)['DatasetID'])
    base_seed = settings['baseSeed']
    colors = {k: settings[k] for k in COLOR_PARAMETERS}
    seed = _seed(source_label, method, base_seed)
    if method == "flippinghorizontal":
        augmented = Flipping(flipType="horizontal").flip(image)
        parameters = {"direction": "horizontal", "baseSeed": base_seed}
    elif method == "flippingvertical":
        augmented = Flipping(flipType="vertical").flip(image)
        parameters = {"direction": "vertical", "baseSeed": base_seed}
    else:
        augmented = ColorDistortion(**colors, seed=base_seed).distortColors(
            image=image, seed=seed)
        parameters = {**colors, "baseSeed": base_seed}
    augmented = _validate_rgb(augmented)
    payload = recorder.createTFRecordFromTensor(augmented, label, targets)
    created = False
    try:
        with db.transaction():
            _save_record(recorder, destination, payload)
            created = True
            aug_id, _ = db.insertItemsTable("""
                INSERT INTO Augmentation
                (Method, FilePath, Seed, Parameters, RepresentationVersion, FileSHA256)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (method, destination, seed, json.dumps(parameters, sort_keys=True),
                  REPRESENTATION_VERSION, _sha256(destination)))
            db.insertItemsTable("""INSERT INTO JunctionAugmentation
                (PreprocessingID, AugmentationID) VALUES (?, ?)""",
                (preprocessing_id, aug_id))
    except Exception:
        if created and os.path.exists(destination):
            os.unlink(destination)
        raise


def _preprocess_dataset(dataset_id: int, db_file: str) -> None:
    """Process raw TFRecords for one dataset and all their derived outputs.

    A source is selected through Sample.TFRecordingID. This avoids recursively
    processing preprocessing or augmentation files. Existing tiles and
    augmentations are checked before reuse. The worker stops on integrity
    failures so that an incomplete run cannot be reported as completed.
    """
    db = _open_database(db_file)
    try:
        output_dir = Path(dbFile=db_file, datasetID=dataset_id).loadPath("tfrecord")
        settings = load_processing(db_file, dataset_id)
        tile_size, tile_stride = settings['tileSize'], settings['tileStride']
        tiler = Tailing(size=tile_size, stride=tile_stride)
        sources = db.fetchInfo("""
            SELECT T.TFRecordingID, T.Label, T.FilePath,
                   T.RepresentationVersion, S.PreparedSampleID
            FROM Sample S JOIN TFRecording T ON T.TFRecordingID=S.TFRecordingID
            WHERE S.DatasetID=? ORDER BY S.SampleID
        """, (dataset_id,))
        if not sources:
            raise ValueError(f"No raw TFRecords registered for DatasetID={dataset_id}")
        for source in sources:
            if source["PreparedSampleID"] is None:
                raise ValueError("Source photograph lacks PreparedSampleID")
            if source["RepresentationVersion"] != REPRESENTATION_VERSION:
                raise ValueError("Historical or unknown TFRecord representation: " + source["FilePath"])
            if not os.path.isfile(source["FilePath"]):
                raise FileNotFoundError(source["FilePath"])
            # The current sand experiment uses six fractions. Other materials
            # require the agreed ordered fraction configuration in this worker.
            recorder = TFRecorder(tfrecordDir=output_dir, numFractions=6)
            for image, _, target_tensor in recorder.readTFRecord(source["FilePath"]):
                image = _validate_rgb(image)
                height, width = int(tf.shape(image)[0]), int(tf.shape(image)[1])
                if height < tile_size or width < tile_size:
                    raise ValueError(f"Source image too small: {source['FilePath']}")
                tiles = tiler.tailing(image)
                targets = target_tensor.numpy().tolist()
                for index, tile in enumerate(tiles):
                    tile = _validate_rgb(tile)
                    tile_label = LabelPreprocessing(
                        sampleLabel=source["Label"], preprocessingType="tailing"
                    ).generatePreprocessingLabel(number=index)
                    tile_path = os.path.join(output_dir, addDataType(tile_label, "tfrec"))
                    existing = db.fetchInfo("""
                        SELECT P.PreprocessingID, P.FileSHA256
                        FROM Preprocessing P
                        JOIN JunctionPre JP ON JP.PreprocessingID=P.PreprocessingID
                        WHERE JP.TFRecordingID=? AND P.PreprocessingType=?
                          AND P.FilePath=?
                    """, (source["TFRecordingID"], "tailing", tile_path))
                    if existing:
                        if len(existing) != 1 or not os.path.isfile(tile_path):
                            raise RuntimeError(f"Incomplete preprocessing: {tile_path}")
                        checksum = existing[0]["FileSHA256"]
                        if checksum and checksum != _sha256(tile_path):
                            raise RuntimeError(f"Preprocessing checksum mismatch: {tile_path}")
                        preprocessing_id = existing[0]["PreprocessingID"]
                    else:
                        if os.path.lexists(tile_path):
                            raise FileExistsError(f"Unregistered tile already exists: {tile_path}")
                        payload = recorder.createTFRecordFromTensor(tile, tile_label, targets)
                        created = False
                        try:
                            with db.transaction():
                                _save_record(recorder, tile_path, payload)
                                created = True
                                preprocessing_id, _ = db.insertItemsTable("""
                                    INSERT INTO Preprocessing
                                    (PreprocessingType, FilePath, Label,
                                     RepresentationVersion, FileSHA256, Parameters)
                                    VALUES (?, ?, ?, ?, ?, ?)
                                """, ("tailing", tile_path, tile_label,
                                      REPRESENTATION_VERSION, _sha256(tile_path),
                                      json.dumps({'size': tile_size, 'stride': tile_stride, 'padding': 'VALID'}, sort_keys=True)))
                                db.insertItemsTable("""INSERT INTO JunctionPre
                                    (TFRecordingID, PreprocessingID) VALUES (?, ?)""",
                                    (source["TFRecordingID"], preprocessing_id))
                        except Exception:
                            if created and os.path.exists(tile_path):
                                os.unlink(tile_path)
                            raise
                    # Complete all augmentations before moving to the next tile.
                    for method in METHODS:
                        _augment(db, recorder, tile, targets, preprocessing_id,
                                 tile_label, method, output_dir, settings)
        logger.info("Preprocessing completed for DatasetID=%s", dataset_id)
    finally:
        db.closeConnection()


def _ensure_job_table(db: Database) -> None:
    """Create durable preprocessing status storage and a per-dataset lock.

    This small integration table belongs in Schema.TableSchemaDerivedArtifacts()
    when the schema is next consolidated. Creating it here permits these three
    files to work together without requiring a fourth edited source file.
    """
    db.executeStatement("""
        CREATE TABLE IF NOT EXISTS ProcessingJob (
            ProcessingJobID TEXT PRIMARY KEY,
            DatasetID INTEGER NOT NULL,
            Status TEXT NOT NULL CHECK(Status IN
                ('RUNNING','COMPLETED','FAILED')),
            StartedAt TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FinishedAt TEXT,
            ErrorMessage TEXT,
            FOREIGN KEY(DatasetID) REFERENCES Dataset(DatasetID)
        )
    """)
    db.executeStatement("""
        CREATE UNIQUE INDEX IF NOT EXISTS ux_processing_active_dataset
        ON ProcessingJob(DatasetID) WHERE Status='RUNNING'
    """)


def PreprocessingImages(clientAnswer: dict, dbFile: str) -> threading.Thread:
    """Start one durable-status dataset preprocessing job.

    The returned Thread exposes ``processingJobID``. Status is stored in
    ProcessingJob and can be queried even after the worker finishes.
    A unique partial SQLite index rejects a second RUNNING job for the same
    dataset, including requests from another FastAPI worker process.

    A crashed process can leave RUNNING status behind; administrative recovery
    must verify files before marking that job FAILED or restarting it.
    """
    dataset_id = _positive_id(clientAnswer, "DatasetID")
    job_id = uuid.uuid4().hex
    db = _open_database(dbFile)
    try:
        _ensure_job_table(db)
        # Reuse the existing dataset job row. Older test databases have a
        # UNIQUE(DatasetID) constraint, so inserting another row is invalid.
        with db.transaction():
            jobs = db.fetchInfo("SELECT ProcessingJobID, Status FROM ProcessingJob WHERE DatasetID=? ORDER BY StartedAt DESC", (dataset_id,))
            running = next((job for job in jobs if job['Status'] == 'RUNNING'), None)
            if running:
                # Request another pass once the active worker finishes its snapshot.
                with _worker_guard:
                    _pending_datasets.add(dataset_id)
                return type('ExistingJob', (), {'processingJobID': running['ProcessingJobID'], 'alreadyRunning': True})()
            if jobs:
                job_id = jobs[0]['ProcessingJobID']
                db.updateItem("""UPDATE ProcessingJob SET Status='RUNNING',
                    StartedAt=CURRENT_TIMESTAMP, FinishedAt=NULL, ErrorMessage=NULL
                    WHERE ProcessingJobID=?""", (job_id,))
            else:
                db.insertItemsTable("""INSERT INTO ProcessingJob
                    (ProcessingJobID, DatasetID, Status) VALUES (?, ?, 'RUNNING')""",
                    (job_id, dataset_id))
    finally:
        db.closeConnection()
    def worker():
        """Process all tiles and record success or failure persistently."""
        status, error_text = "COMPLETED", None
        try:
            while True:
                with _worker_guard:
                    _pending_datasets.discard(dataset_id)
                _preprocess_dataset(dataset_id, dbFile)
                with _worker_guard:
                    if dataset_id not in _pending_datasets:
                        break
        except Exception as error:
            status, error_text = "FAILED", str(error)[:2000]
            logger.exception("Dataset preprocessing FAILED: DatasetID=%s", dataset_id)
        finally:
            worker_db = _open_database(dbFile)
            try:
                worker_db.updateItem("""
                    UPDATE ProcessingJob SET Status=?, ErrorMessage=?,
                        FinishedAt=CURRENT_TIMESTAMP WHERE ProcessingJobID=?
                """, (status, error_text, job_id))
            finally:
                worker_db.closeConnection()
                with _worker_guard:
                    _pending_datasets.discard(dataset_id)

    thread = threading.Thread(target=worker, daemon=False,
                              name=f"PSD-preprocess-{dataset_id}")
    thread.processingJobID = job_id
    try:
        thread.start()
    except Exception as error:
        fail_db = _open_database(dbFile)
        try:
            fail_db.updateItem("""
                UPDATE ProcessingJob SET Status='FAILED', ErrorMessage=?,
                    FinishedAt=CURRENT_TIMESTAMP WHERE ProcessingJobID=?
            """, (str(error), job_id))
        finally:
            fail_db.closeConnection()
        raise
    return thread


def AugmentationImages(clientAnswer: dict, dbFile: str) -> None:
    """Synchronously generate one augmentation from an existing tile.

    Args:
        clientAnswer: PreprocessingID and Method, one of METHODS.
        dbFile: SQLite database path.
    Raises:
        ValueError: For invalid method, ID, or provenance.
        OSError: For missing source files or output errors.

    No background thread is started here. The caller receives exceptions,
    and the SQLite transaction records both augmentation and its junction.
    """
    preprocessing_id = _positive_id(clientAnswer, "PreprocessingID")
    method = str(clientAnswer.get("Method", "")).strip().lower()
    if method not in METHODS:
        raise ValueError(f"Unsupported augmentation method: {method}")
    db = _open_database(dbFile)
    try:
        source = _source_record(db, preprocessing_id)
        if source["RepresentationVersion"] != REPRESENTATION_VERSION:
            raise ValueError("Preprocessing representation is not compatible")
        if not os.path.isfile(source["FilePath"]):
            raise FileNotFoundError(source["FilePath"])
        output_dir = Path(dbFile=dbFile, datasetID=source["DatasetID"]).loadPath("tfrecord")
        recorder = TFRecorder(tfrecordDir=output_dir, numFractions=6)
        iterator = iter(recorder.readTFRecord(source["FilePath"]))
        try:
            image, _, targets = next(iterator)
        except StopIteration as error:
            raise ValueError("Preprocessing TFRecord is empty") from error
        _augment(db, recorder, _validate_rgb(image), targets.numpy().tolist(),
                 preprocessing_id, source["Label"], method, output_dir)
    finally:
        db.closeConnection()
