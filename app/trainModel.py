"""CNN training and reproducible experiment registration for the PSD project.

This module trains direct PSD regression CNNs, with each run represented by a
unique ModelVersion row. Physical mixtures, not tiles, are assigned to
TRAIN/VALIDATION/TEST. All derived images inherit their mixture's partition.

New TFRecords must contain RGB float32 images in [0,1] and reference PSD
percentages. The same preprocessForModel() function is used for training and
inference; targets are divided by 100 for softmax regression.

Every run records seeds, initialization, split assignments, selected TFRecord
files, checkpoint path, best epoch, and validation metrics. U-Net is excluded.
The current supported fraction configuration is six-fraction sand only.

TEST mixtures are reserved and never evaluated during training or checkpoint
selection. Final independent testing must be invoked separately after model selection.
"""

import hashlib
import json
import logging
import math
import os
import random
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import tensorflow as tf
import keras

from app.Database.Database import Database
from app.Preprocessing.ProcessingConfig import load as load_processing
from app.CNN.Models import ModelFactory, loadModel
from app.Preprocessing.TFRecorder import TFRecorder
from app.Preprocessing.ModelInput import preprocessForModel

logger = logging.getLogger(__name__)
SAND_FRACTIONS = ("mm0063", "mm0125", "mm0250", "mm0400", "mm0500", "mm1000")
IMAGE_VERSION = "RGB_FLOAT32_0_1_V2"
PREPROCESSING_VERSION = "MODEL_INPUT_V2"
SUPPORTED_MODELS = ("alexnet", "vgg19", "inceptionv3", "resnet50",
                    "densenet121", "xception", "nasnet", "mobilenetv2",
                    "efficientnetb0", "squeezenet")
PRETRAINED_MODELS = ("vgg19", "inceptionv3", "resnet50", "densenet121",
                     "xception", "nasnet", "mobilenetv2", "efficientnetb0")


def getNumClasses(materialType: str) -> int:
    """Return the number of PSD fractions for a material category.

    The historical interface reports sand=6, kies=5, mix=11. Only sand has a
    verified ordered fraction configuration in this training module; other
    materials are rejected by trainModel() until their mappings are agreed.
    """
    mapping = {"sand": 6, "kies": 5, "mix": 11}
    key = str(materialType).strip().lower()
    if key not in mapping:
        raise ValueError(f"Unknown material category: {materialType}")
    return mapping[key]


def _positive(config: dict, name: str) -> int:
    """Validate a required positive integer configuration field."""
    value = config.get(name)
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _sha256(path: str) -> str:
    """Calculate the SHA-256 checksum of an existing experiment file."""
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _open(db_file: str) -> Database:
    """Open an SQLite connection owned by the current training thread."""
    db = Database(db_file)
    db.openConnection()
    return db


def _validate_config(config: dict) -> dict:
    """Validate training parameters and normalize the initialization choice.

    Returns a new dictionary so the caller's request is never modified.
    """
    if not isinstance(config, dict):
        raise TypeError("clientAnswer must be a dictionary")
    c = dict(config)
    c["DatasetID"] = _positive(c, "DatasetID")
    c["BatchSize"] = _positive(c, "BatchSize")
    c["Epochs"] = _positive(c, "Epochs")
    name = str(c.get("ModelName", "")).strip().lower()
    if name not in SUPPORTED_MODELS:
        raise ValueError(f"Unsupported direct PSD model: {name}")
    c["ModelName"] = name
    lr = c.get("LearningRate")
    if isinstance(lr, bool) or not isinstance(lr, (int, float)) or not math.isfinite(lr) or lr <= 0:
        raise ValueError("LearningRate must be a finite positive number")
    c["LearningRate"] = float(lr)
    train = c.get("TrainingPercentage", 70)
    validation = c.get("ValidationPercentage", 15)
    test = c.get("TestPercentage", 15)
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or
           not math.isfinite(x) or not 0 < x < 100 for x in (train, validation, test)):
        raise ValueError("Training and validation percentages must lie between 0 and 100")
    if not math.isclose(train + validation + test, 100.0, abs_tol=1e-6):
        raise ValueError("Training, validation and test percentages must sum to 100")
    c["TrainingPercentage"], c["ValidationPercentage"], c["TestPercentage"] = train, validation, test
    for field, default in (("SplitSeed", 42), ("TrainingSeed", 123)):
        value = c.get(field, default)
        if type(value) is not int or not 0 <= value <= 2**31 - 1:
            raise ValueError(f"{field} must be an integer between 0 and 2^31-1")
        c[field] = value
    weights = c.get("WeightsInitialization")
    if weights == "random":
        weights = None
    if weights not in (None, "imagenet"):
        raise ValueError("WeightsInitialization must be None, 'random', or 'imagenet'")
    if weights == "imagenet" and name not in PRETRAINED_MODELS:
        raise ValueError(f"ImageNet weights are unavailable for {name}")
    c["WeightsInitialization"] = weights
    c["numFractions"] = 6
    c["preprocessingVersion"] = PREPROCESSING_VERSION
    c["tfrecordRepresentation"] = IMAGE_VERSION
    c["tileSize"] = 512
    c["tileStride"] = 206
    c["optimizer"] = "Adam"
    c["loss"] = "mse"
    c["aggregation"] = "mean_tile_predictions"
    return c


def datasetSampling(clientAnswer: dict, dbFile: str) -> dict:
    """Create or reuse a fixed mixture-level TRAIN/VALIDATION/TEST split.

    The first run reserves 70/15/15 (unless explicitly configured otherwise).
    Later runs for the same DatasetID reuse the saved assignments from
    DatasetSplit, rather than re-shuffling when the available files change.
    A changed set of physical mixtures is rejected until a new dataset is
    registered. This prevents accidental drift between CNN comparisons.

    Augmentations are included in TRAIN only. TEST files are reserved but are
    never passed to fit() or checkpoint selection.
    """
    dataset_id = _positive(clientAnswer, "DatasetID")
    percentages = [clientAnswer.get(k, default) for k, default in
                   (("TrainingPercentage", 70), ("ValidationPercentage", 15),
                    ("TestPercentage", 15))]
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or
           not math.isfinite(x) or not 0 < x < 100 for x in percentages):
        raise ValueError("Each partition percentage must be between 0 and 100")
    if not math.isclose(sum(percentages), 100.0, abs_tol=1e-6):
        raise ValueError("TRAIN/VALIDATION/TEST percentages must sum to 100")
    seed = clientAnswer.get("SplitSeed", 42)
    if type(seed) is not int or not 0 <= seed <= 2**31 - 1:
        raise ValueError("Invalid SplitSeed")
    db = _open(dbFile)
    try:
        rows = db.fetchInfo("""
            SELECT P.PreprocessingID, P.FilePath, P.RepresentationVersion,
                   S.PreparedSampleID
            FROM Sample S JOIN JunctionPre JP ON JP.TFRecordingID=S.TFRecordingID
            JOIN Preprocessing P ON P.PreprocessingID=JP.PreprocessingID
            WHERE S.DatasetID=? ORDER BY S.PreparedSampleID, P.PreprocessingID
        """, (dataset_id,))
        if not rows:
            raise ValueError("No preprocessing tiles for selected dataset")
        groups = defaultdict(list)
        origins = set()
        for row in rows:
            pre_id, mixture_id = row["PreprocessingID"], row["PreparedSampleID"]
            if mixture_id is None or pre_id in origins:
                raise ValueError("Missing or ambiguous preprocessing provenance")
            origins.add(pre_id)
            if row["RepresentationVersion"] != IMAGE_VERSION:
                raise ValueError("Unrecognized preprocessing representation")
            original = {"FilePath": row["FilePath"], "PreprocessingID": pre_id,
                        "PreparedSampleID": mixture_id, "IsAugmented": False}
            records = [original]
            for aug in db.fetchInfo("""
                SELECT A.AugmentationID, A.FilePath, A.RepresentationVersion,
                       A.Seed, A.Parameters
                FROM JunctionAugmentation JA
                JOIN Augmentation A ON A.AugmentationID=JA.AugmentationID
                WHERE JA.PreprocessingID=? ORDER BY A.AugmentationID
            """, (pre_id,)):
                if aug["RepresentationVersion"] != IMAGE_VERSION:
                    raise ValueError("Unrecognized augmentation representation")
                records.append({"FilePath": aug["FilePath"], "PreprocessingID": pre_id,
                                "PreparedSampleID": mixture_id, "IsAugmented": True,
                                "AugmentationID": aug["AugmentationID"],
                                "Seed": aug["Seed"], "Parameters": aug["Parameters"]})
            groups[mixture_id].append({"PreprocessingID": pre_id, "Records": records})
        ids = sorted(groups)
        if len(ids) < 3:
            raise ValueError("At least three physical mixtures are needed")
        # Reuse the first recorded split for this dataset. Never infer it from
        # the seed when the actual saved assignments are already available.
        prior = db.fetchInfo("""
            SELECT DS.PreparedSampleID, DS.SplitType FROM DatasetSplit DS
            WHERE DS.DatasetID=? AND DS.ModelVersionID=(
                SELECT MIN(ModelVersionID) FROM DatasetSplit WHERE DatasetID=?)
        """, (dataset_id, dataset_id))
        if prior:
            assignment = {row["PreparedSampleID"]: row["SplitType"] for row in prior}
            if set(assignment) != set(ids) or len(prior) != len(ids):
                raise ValueError("Mixture inventory changed since split was frozen; create a new dataset")
            # Require the caller's split configuration to match the original.
            original_run = db.fetchInfo("""
                SELECT H.Hyperparameters FROM DatasetSplit DS
                JOIN ModelVersion MV ON MV.ModelVersionID=DS.ModelVersionID
                JOIN Hyperparameter H ON H.HyperparameterID=MV.HyperparameterID
                WHERE DS.DatasetID=? ORDER BY DS.ModelVersionID LIMIT 1
            """, (dataset_id,))
            previous = json.loads(original_run[0]["Hyperparameters"])
            if (previous.get("SplitSeed") != seed or
                any(not math.isclose(previous.get(k, -1), value, abs_tol=1e-6)
                    for k, value in zip(("TrainingPercentage", "ValidationPercentage",
                                           "TestPercentage"), percentages))):
                raise ValueError("Requested split differs from frozen experiment split")
            split_ids = {kind: sorted(mid for mid, part in assignment.items()
                                      if part == kind)
                         for kind in ("TRAIN", "VALIDATION", "TEST")}
        else:
            random.Random(seed).shuffle(ids)
            n = len(ids)
            n_train = max(1, int(n * percentages[0] / 100))
            n_val = max(1, int(n * percentages[1] / 100))
            if n_train + n_val >= n:
                n_val = n - n_train - 1
            split_ids = {"TRAIN": ids[:n_train],
                         "VALIDATION": ids[n_train:n_train+n_val],
                         "TEST": ids[n_train+n_val:]}
        if any(not split_ids[k] for k in split_ids):
            raise ValueError("All three partitions must contain mixtures")
        selected = {k: [tile for mid in split_ids[k] for tile in groups[mid]]
                    for k in split_ids}
        records = {k: [record for tile in selected[k] for record in tile["Records"]
                       if k == "TRAIN" or not record["IsAugmented"]]
                   for k in split_ids}
        paths = [r["FilePath"] for collection in records.values() for r in collection]
        if len(paths) != len(set(paths)):
            raise ValueError("Duplicate selected TFRecord paths")
        if any(not os.path.isfile(path) for path in paths):
            raise FileNotFoundError("A selected TFRecord is missing")
        return {"trainingTiles": selected["TRAIN"],
                "validationTiles": selected["VALIDATION"],
                "testTiles": selected["TEST"],
                "trainingRecords": records["TRAIN"],
                "validationRecords": records["VALIDATION"],
                "testRecords": records["TEST"],
                "trainingPreparedSampleIDs": split_ids["TRAIN"],
                "validationPreparedSampleIDs": split_ids["VALIDATION"],
                "testPreparedSampleIDs": split_ids["TEST"], "splitSeed": seed}
    finally:
        db.closeConnection()


def buildTrainingDataset(records: list[dict], batchSize: int, modelName: str,
                         numFractions: int = 6, shuffle: bool = True,
                         seed: int = 42) -> tf.data.Dataset:
    """Read versioned TFRecords and prepare CNN inputs and normalized PSDs.

    The reader preserves stored pixels. The shared preprocessForModel() is
    applied exactly once after loading; it must also be used in prediction.py.
    Each input file is expected to contain one serialized image example.
    """
    if type(batchSize) is not int or batchSize <= 0:
        raise ValueError("batchSize must be a positive integer")
    if type(numFractions) is not int or numFractions <= 0:
        raise ValueError("numFractions must be a positive integer")
    if type(seed) is not int or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    if modelName.lower() not in SUPPORTED_MODELS:
        raise ValueError("Unsupported direct PSD architecture")
    paths = sorted(r["FilePath"] for r in records)
    if not paths or len(paths) != len(set(paths)):
        raise ValueError("No TFRecords or duplicate paths")
    if any(not os.path.isfile(path) for path in paths):
        raise FileNotFoundError("One or more TFRecords are missing")
    recorder = TFRecorder(tfrecordDir=os.path.dirname(paths[0]), numFractions=numFractions)
    dataset = recorder.readMultipleTFRecords(paths)
    options = tf.data.Options()
    options.experimental_deterministic = True
    dataset = dataset.with_options(options)

    def prepare(image, label, material_type):
        """Validate a sample, normalize its PSD and preprocess the RGB image."""
        tf.debugging.assert_type(image, tf.float32)
        tf.debugging.assert_rank(image, 3)
        tf.debugging.assert_equal(tf.shape(image)[-1], 3)
        tf.debugging.assert_all_finite(material_type, "PSD must be finite")
        tf.debugging.assert_greater_equal(material_type, 0.0)
        tf.debugging.assert_less_equal(material_type, 100.0)
        tf.debugging.assert_near(tf.reduce_sum(material_type), 100.0,
                                 atol=0.1, rtol=0.0)
        return preprocessForModel(image, modelName), material_type / 100.0

    dataset = dataset.map(prepare, num_parallel_calls=tf.data.AUTOTUNE)
    if shuffle:
        dataset = dataset.shuffle(buffer_size=max(len(paths), 1), seed=seed,
                                  reshuffle_each_iteration=True)
    return dataset.batch(batchSize).prefetch(tf.data.AUTOTUNE)


def _reserve_run(db: Database, config: dict, split: dict,
                 output_directory: str) -> tuple[int, int, str]:
    """Atomically create a unique run and persist its immutable split manifest.

    ModelVersion numbers are allocated under BEGIN IMMEDIATE, preventing
    simultaneous requests from receiving the same architecture version.
    """
    name, dataset_id = config["ModelName"], config["DatasetID"]
    with db.transaction():
        found = db.fetchInfo("SELECT ModelID FROM Model WHERE ModelName=?", (name,))
        if found:
            model_id = found[0]["ModelID"]
        else:
            model_id, _ = db.insertItemsTable("""
                INSERT INTO Model (ModelName, CreatedAt) VALUES (?, ?)
            """, (name, datetime.now(timezone.utc).isoformat()))
        # JSON is canonicalized to allow equivalent configurations to share a
        # Hyperparameter row; ModelVersion is always unique per training run.
        config_json = json.dumps(config, sort_keys=True, separators=(",", ":"))
        found = db.fetchInfo("SELECT HyperparameterID FROM Hyperparameter WHERE Hyperparameters=?",
                             (config_json,))
        if found:
            hyper_id = found[0]["HyperparameterID"]
        else:
            hyper_id, _ = db.insertItemsTable("""
                INSERT INTO Hyperparameter (Hyperparameters) VALUES (?)
            """, (config_json,))
        rows = db.fetchInfo("SELECT COALESCE(MAX(ModelVersion), 0) + 1 AS next FROM ModelVersion WHERE ModelID=?",
                            (model_id,))
        version = rows[0]["next"]
        run_id, _ = db.insertItemsTable("""
            INSERT INTO ModelVersion (ModelID, DatasetID, ModelVersion, CreatedAt,
                TrainingStatus, HyperparameterID)
            VALUES (?, ?, ?, ?, 'PENDING', ?)
        """, (model_id, dataset_id, version, datetime.now(timezone.utc).isoformat(), hyper_id))
        # Persist the actual mixture assignments, not only the split seed.
        for kind, key in (("TRAIN", "trainingPreparedSampleIDs"),
                          ("VALIDATION", "validationPreparedSampleIDs"),
                          ("TEST", "testPreparedSampleIDs")):
            for mixture_id in split[key]:
                db.insertItemsTable("""
                    INSERT INTO DatasetSplit (ModelVersionID, DatasetID,
                        PreparedSampleID, SplitType) VALUES (?, ?, ?, ?)
                """, (run_id, dataset_id, mixture_id, kind))
        # Persist exact TFRecord files and their checksums. The manifest is
        # specific to this run even if Hyperparameter is shared by other runs.
        for kind, key in (("TRAIN", "trainingRecords"),
                          ("VALIDATION", "validationRecords"),
                          ("TEST", "testRecords")):
            for record in split[key]:
                db.insertItemsTable("""
                    INSERT INTO ExperimentFile
                        (ModelVersionID, FilePath, DatasetPartition, FileSHA256)
                    VALUES (?, ?, ?, ?)
                """, (run_id, record["FilePath"], kind, _sha256(record["FilePath"])))
    checkpoint = os.path.join(output_directory, f"{name}_run{run_id}_v{version}.weights.h5")
    return run_id, version, checkpoint


def _update_status(db: Database, run_id: int, status: str,
                   error: str | None = None) -> None:
    """Record the state of one run independently of other model versions."""
    db.updateItem("""UPDATE ModelVersion SET TrainingStatus=?, ErrorMessage=?
        WHERE ModelVersionID=?""", (status, error, run_id))


def trainModel(clientAnswer: dict, dbFile: str) -> dict:
    """Train one CNN and register the best checkpoint and validation metrics.

    Args:
        clientAnswer: ModelName, DatasetID, TrainingPercentage,
            ValidationPercentage, LearningRate, BatchSize, Epochs,
            WeightsInitialization, SplitSeed, TrainingSeed, and optional
            AugmentationBaseSeed.
        dbFile: SQLite database path.
    Returns:
        Dictionary containing ModelVersionID, model version, best epoch,
        checkpoint path and validation metrics.

    A run is reserved before training; failed runs remain visible as FAILED.
    No old checkpoints or model-version records are overwritten. The returned
    validation metrics are measured after reloading the best saved weights.
    """
    config = _validate_config(clientAnswer)
    config['preprocessingSettings'] = load_processing(dbFile, config['DatasetID'])
    config['tileStride'] = config['preprocessingSettings']['tileStride']
    config['preprocessingSettings'] = load_processing(dbFile, config['DatasetID'])
    config['tileStride'] = config['preprocessingSettings']['tileStride']
    # Set all random states before constructing datasets or CNN variables.
    keras.utils.set_random_seed(config["TrainingSeed"])
    tf.config.experimental.enable_op_determinism()
    db = _open(dbFile)
    run_id = None
    checkpoint = None
    try:
        dataset_info = db.fetchInfo("SELECT MaterialType FROM Dataset WHERE DatasetID=?",
                                    (config["DatasetID"],))
        if len(dataset_info) != 1:
            raise ValueError("Selected dataset does not exist")
        if dataset_info[0]["MaterialType"].strip().lower() != "sand":
            raise ValueError("Only six-fraction sand is configured; gravel/mix ordering is unresolved")
        split = datasetSampling(config, dbFile)
        # Record the ACTUAL augmentation settings already attached to selected
        # files. The training request cannot change pre-generated images.
        augmentation_records = [r for r in split["trainingRecords"] if r.get("IsAugmented")]
        config["augmentationManifest"] = sorted(
            [{"path": r["FilePath"], "seed": r.get("Seed"),
              "parameters": r.get("Parameters")} for r in augmentation_records],
            key=lambda r: r["path"])
        config["tensorflowVersion"] = tf.__version__
        config["kerasVersion"] = keras.__version__
        # Freeze the file inventory as well as the mixture assignments. Adding
        # tiles/augmentations after the first run changes the effective training
        # data even if the physical-mixture split remains identical.
        previous_files = db.fetchInfo("""
            SELECT FilePath, DatasetPartition FROM ExperimentFile
            WHERE ModelVersionID=(
                SELECT MIN(DS.ModelVersionID) FROM DatasetSplit DS
                WHERE DS.DatasetID=?)
        """, (config["DatasetID"],))
        if previous_files:
            old_manifest = {(r["FilePath"], r["DatasetPartition"])
                            for r in previous_files}
            current_manifest = {(r["FilePath"], part)
                                for part, key in (("TRAIN", "trainingRecords"),
                                                  ("VALIDATION", "validationRecords"),
                                                  ("TEST", "testRecords"))
                                for r in split[key]}
            if old_manifest != current_manifest:
                raise ValueError("TFRecord inventory differs from frozen experiment manifest")
        # Model-specific preprocessing is performed by buildTrainingDataset().
        train_data = buildTrainingDataset(split["trainingRecords"], config["BatchSize"],
                                          config["ModelName"], seed=config["TrainingSeed"])
        validation_data = buildTrainingDataset(split["validationRecords"], config["BatchSize"],
                                               config["ModelName"], shuffle=False,
                                               seed=config["TrainingSeed"])
        output_directory = os.getenv("PSD_MODEL_PATH", os.path.join(os.path.dirname(dbFile), "model_weights"))
        os.makedirs(output_directory, exist_ok=True)
        run_id, version, checkpoint = _reserve_run(db, config, split, output_directory)
        _update_status(db, run_id, "RUNNING")
        model = ModelFactory.createModel(config["ModelName"], numClasses=6,
                                         weights=config["WeightsInitialization"])
        model.compile(optimizer=keras.optimizers.Adam(learning_rate=config["LearningRate"]),
                      loss="mse", metrics=["mae", "mse"])
        callback = keras.callbacks.ModelCheckpoint(
            filepath=checkpoint, monitor="val_loss", mode="min",
            save_best_only=True, save_weights_only=True, verbose=0)
        history = model.fit(train_data, validation_data=validation_data,
                            epochs=config["Epochs"], callbacks=[callback], verbose=1)
        best_index = int(np.argmin(history.history["val_loss"]))
        best_epoch = best_index + 1
        if not os.path.isfile(checkpoint):
            raise FileNotFoundError("Best-checkpoint file was not created")
        # Evaluate the actual checkpoint, not the final epoch's model weights.
        restored = loadModel(config["ModelName"], checkpoint, 6)
        restored.compile(optimizer=keras.optimizers.Adam(learning_rate=config["LearningRate"]),
                         loss="mse", metrics=["mae", "mse"])
        val_metrics = restored.evaluate(validation_data, verbose=0, return_dict=True)
        train_metrics = restored.evaluate(train_data, verbose=0, return_dict=True)
        with db.transaction():
            weights_id, _ = db.insertItemsTable("""
                INSERT INTO ModelWeights (ModelWeightsPath, FileSHA256) VALUES (?, ?)
            """, (checkpoint, _sha256(checkpoint)))
            db.updateItem("""UPDATE ModelVersion SET ModelWeightsID=?, BestEpoch=?,
                TrainingStatus='COMPLETED' WHERE ModelVersionID=?""",
                (weights_id, best_epoch, run_id))
            for partition, metrics in (("TRAIN", train_metrics),
                                       ("VALIDATION", val_metrics)):
                db.insertItemsTable("""
                    INSERT INTO ModelMetric
                        (ModelVersionID, DatasetPartition, EvaluationLevel,
                         Epoch, MSE, MAE, loss)
                    VALUES (?, ?, 'TILE', ?, ?, ?, ?)
                """, (run_id, partition, best_epoch,
                      float(metrics["mse"]), float(metrics["mae"]),
                      float(metrics["loss"])))
        return {"ModelVersionID": run_id, "ModelVersion": version,
                "ModelName": config["ModelName"], "BestEpoch": best_epoch,
                "ModelWeightsPath": checkpoint, "ValidationMetrics": val_metrics,
                "TrainingPreparedSampleIDs": split["trainingPreparedSampleIDs"],
                "ValidationPreparedSampleIDs": split["validationPreparedSampleIDs"],
                "TestPreparedSampleIDs": split["testPreparedSampleIDs"]}
    except Exception as error:
        logger.exception("CNN training failed: %s", error)
        if run_id is not None:
            try:
                _update_status(db, run_id, "FAILED", str(error)[:1000])
            except Exception:
                logger.exception("Could not persist FAILED status for run %s", run_id)
        # Keep a failed run's partial checkpoint for diagnosis; never reuse it
        # as a completed checkpoint until the run has passed verification.
        raise
    finally:
        db.closeConnection()


def trainSeveralModels(modelNames: list[str], clientAnswer: dict, dbFile: str) -> list[dict]:
    """Train selected architectures sequentially with the same split seed.

    Each model gets a distinct ModelVersion. This does not parallelize GPU
    training, which avoids resource contention on a single workstation.
    """
    if not modelNames:
        raise ValueError("modelNames must not be empty")
    results = []
    for name in modelNames:
        config = dict(clientAnswer)
        config["ModelName"] = name
        results.append(trainModel(config, dbFile))
    return results


def trainAllModels(clientAnswer: dict, dbFile: str) -> list[dict]:
    """Train all direct PSD architectures with random initialization.

    ImageNet initialization is unavailable for AlexNet and SqueezeNet; to
    compare pretrained backbones, use trainSeveralModels with those names.
    U-Net is intentionally excluded from direct PSD regression.
    """
    config = dict(clientAnswer)
    config["WeightsInitialization"] = None
    return trainSeveralModels(list(SUPPORTED_MODELS), config, dbFile)
