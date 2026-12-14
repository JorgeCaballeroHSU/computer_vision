import ast
import keras
import random
import tensorflow as tf
import os

from datetime import datetime

from app.Database.Tables.Tables import *
from app.CNN.Models import ModelFactory
from app.Preprocessing.TFRecorder import TFRecorder

# ================================================================
# TODO: REVIEW CNN TRAINING AND EXPERIMENTAL REPRODUCIBILITY
# ================================================================
#
# Before interpreting or publishing final PSD results, review:
#
# 1. DATASET SPLITTING (CRITICAL)
#    datasetSampling() currently separates data by
#    preprocessing tile rather than experimental mixture.
#
#    Different tiles originating from the same physical
#    mixture may appear in both training and validation.
#
#    Implement mixture-level grouping before splitting.
#    Ensure all photographs, tiles, and augmentations from
#    the same mixture remain in the same partition.
#
# 2. TRAINING AND INFERENCE NORMALIZATION (CRITICAL)
#    TFRecorder normalizes images to [-0.5, 0.5].
#    prediction.py currently normalizes images to [0, 1].
#
#    Verify that training and inference use identical
#    preprocessing for each CNN architecture.
#
# 3. LEARNING RATE CONFIGURATION (HIGH PRIORITY)
#    LearningRate is stored in currentConfig but is not
#    explicitly passed to fitModel().
#
#    Verify that the optimizer uses the requested value.
#
# 4. MODEL VERSIONING (HIGH PRIORITY)
#    Identical hyperparameters currently cause the latest
#    model version to be replaced.
#
#    Different random seeds, dataset splits, or initial
#    weights can produce different experimental results.
#
#    Decide whether every training run should receive
#    a unique identifier, even with identical hyperparameters.
#
#    Avoid overwriting results needed for reproducibility.
#
# 5. CHECKPOINT AND METRIC CONSISTENCY (HIGH PRIORITY)
#    ModelCheckpoint saves weights based on best val_loss.
#
#    ModelMetric currently stores the final epoch's
#    training MSE and loss.
#
#    Verify that reported metrics correspond to the
#    actual saved checkpoint.
#
#    Consider storing validation metrics and the
#    epoch associated with the best checkpoint.
#
# 6. REPRODUCIBLE DATASET SPLITTING (HIGH PRIORITY)
#    datasetSampling() uses random.shuffle() without
#    an explicitly configured random seed.
#
#    Record the seed and preserve the dataset split.
#
#    Ensure architectures intended for direct comparison
#    are evaluated using the same experimental partitions.
#
# 7. MULTIPLE MODEL TRAINING (HIGH PRIORITY)
#    trainSeveralModels() and trainAllModels() do not
#    pass the required dbFile argument to trainModel().
#
#    trainAllModels() also contains a malformed SQL query
#    and potentially incorrect iteration over model records.
#
#    Review these functions before using them.
#
# 8. OUTPUT AND LOSS COMPATIBILITY
#    Registered CNN architectures use different output
#    activations and prediction formats.
#
#    Verify that the selected loss function is appropriate
#    for the target PSD representation.
#
#    U-Net requires special handling because it produces
#    spatial prediction maps rather than PSD vectors.
#
# 9. EXPERIMENT CONFIGURATION
#    currentConfig currently stores only a subset of the
#    information affecting training.
#
#    Consider preserving:
#    - Random seeds.
#    - Dataset split identifiers.
#    - Optimizer and loss configuration.
#    - Pretrained weight configuration.
#    - Image preprocessing.
#    - Model architecture and output configuration.
#    - Software versions.
#
# 10. MODEL EVALUATION
#     The current function stores training metrics but
#     does not implement an independent test evaluation.
#
#     Ensure that final model performance is evaluated
#     using experimental mixtures not used during training
#     or model selection.
#
# IMPORTANT:
#     Performance differences between CNN architectures
#     cannot be attributed reliably to architecture alone
#     when dataset partitions, initialization, preprocessing,
#     or training configurations differ.
#
#     Dataset leakage and inconsistent preprocessing should
#     be resolved before interpreting experimental results.
#
# These concerns are based on the implementation reviewed.
# Some are confirmed issues in the code, while others require
# verification of BaseModel.fitModel() and the database schema.
#
# ================================================================

def buildTrainingDataset(
    records: list,
    batchSize: int,
    shuffle: bool = True
) -> tf.data.Dataset:
    """
    Construct a TensorFlow dataset from selected TFRecord files.

    The function retrieves the file paths associated with the
    selected records and loads their serialized image data.

    The dataset preparation procedure consists of:

    1. Extracting TFRecord file paths.
    2. Loading the serialized examples.
    3. Selecting images and reference PSD vectors.
    4. Optionally shuffling the examples.
    5. Grouping examples into batches.
    6. Enabling asynchronous prefetching.

    In the soil particle-size distribution (PSD) project,
    this function prepares image tiles and their corresponding
    reference PSD values for CNN training and validation.

    Args:
        records (list):
            Collection of database records containing
            the FilePath field.

        batchSize (int):
            Number of examples per training batch.

        shuffle (bool):
            Whether to shuffle the dataset.
            Defaults to True.

    Returns:
        tf.data.Dataset:
            Dataset containing tuples of:

            - Image tensor.
            - Reference PSD vector.

    Raises:
        ValueError:
            If the supplied record collection contains
            no TFRecord file paths.

    Note:
        The function removes the string label from the
        training dataset but retains the PSD target vector.

        It does not apply additional image normalization
        or architecture-specific preprocessing.

        The shuffle buffer size is based on the number
        of file paths rather than the number of examples.
    """

    # ---------------------------------------------------------
    # Step 1: Retrieve TFRecord file paths
    # ---------------------------------------------------------

    # Extract the file path associated with each record.
    filePaths = [
        record["FilePath"]
        for record in records
    ]

    # Verify that TFRecord files were provided.
    if not filePaths:
        raise ValueError("No TFRecords available")

    # ---------------------------------------------------------
    # Step 2: Initialize TFRecord reader
    # ---------------------------------------------------------

    # Initialize the TFRecorder using the directory
    # containing the first selected file.
    tfRecorder = TFRecorder(
        tfrecordDir=os.path.dirname(filePaths[0])
    )

    # Read the selected TFRecord files.
    dataset = tfRecorder.readMultipleTFRecords(
        fileNames=filePaths
    )

    # ---------------------------------------------------------
    # Step 3: Prepare model inputs and targets
    # ---------------------------------------------------------

    # TFRecorder returns:
    # (image, label, materialType)
    #
    # Remove the string label and retain:
    # (image, reference PSD).
    # Convert reference PSD percentages into normalized fractions.
    # The original values are stored in the database as percentages.
    # Softmax produces fractions between 0 and 1 that sum to 1.
    #
    # Dividing by 100 ensures that training targets use
    # the same numerical scale as the model predictions.
    dataset = dataset.map(
        lambda image, label, materialType: (
            image,
            materialType / 100.0
        )
    )

    # ---------------------------------------------------------
    # Step 4: Shuffle training examples
    # ---------------------------------------------------------

    # Shuffle the dataset when requested.
    #
    # The buffer size is determined by the number
    # of TFRecord file paths.
    if shuffle:
        dataset = dataset.shuffle(
            buffer_size=len(filePaths)
        )

    # ---------------------------------------------------------
    # Step 5: Create batches
    # ---------------------------------------------------------

    # Group examples into batches of the requested size.
    dataset = dataset.batch(batchSize)

    # ---------------------------------------------------------
    # Step 6: Enable prefetching
    # ---------------------------------------------------------

    # Allow TensorFlow to prepare subsequent batches
    # while the model processes the current batch.
    dataset = dataset.prefetch(
        tf.data.AUTOTUNE
    )

    return dataset


def datasetSampling(
    clientAnswer: dict,
    dbFile: str
) -> list[list, list]:
    """
    Divide preprocessing tiles and their augmentations into
    training and validation datasets.

    The function retrieves preprocessing records associated
    with a selected dataset and groups each tile together
    with its corresponding augmented versions.

    Each group contains:

    - Original preprocessing tile.
    - Horizontal flip, if available.
    - Vertical flip, if available.
    - Color-distorted image, if available.

    Groups are shuffled before being assigned to the
    training or validation partition.

    This prevents augmented versions of the same tile
    from being assigned to different partitions.

    Args:
        clientAnswer (dict):
            Dictionary containing:

            - DatasetID.
            - TrainingPercentage.
            - ValidationPercentage.

        dbFile (str):
            Path to the project database.

    Returns:
        dict:
            Dictionary containing:

            - trainingTiles:
              Groups assigned to training.

            - validationTiles:
              Groups assigned to validation.

            - trainingRecords:
              Individual TFRecord entries for training.

            - validationRecords:
              Individual TFRecord entries for validation.

    Raises:
        ValueError:
            If no preprocessing records are found or
            the requested percentages do not sum to 100.

    Note:
        The current implementation separates data by
        preprocessing tile, not by experimental mixture.

        Therefore, different tiles originating from the
        same physical sample may appear in both partitions.

        The random split is not explicitly seeded.
    """

    # ---------------------------------------------------------
    # Step 1: Open database connection
    # ---------------------------------------------------------

    db = Database(dbFile)
    db.openConnection()

    try:

        # Retrieve the requested dataset identifier.
        datasetID = clientAnswer["DatasetID"]

        # -----------------------------------------------------
        # Step 2: Retrieve preprocessing records
        # -----------------------------------------------------

        # Retrieve preprocessing tiles associated with
        # samples belonging to the selected dataset.
        preprocessingRecords = db.fetchInfo(
            """
            SELECT DISTINCT
                P.PreprocessingID,
                P.Label,
                P.FilePath

            FROM Sample S

            INNER JOIN JunctionPre JP
                ON JP.TFRecordingID = S.TFRecordingID

            INNER JOIN Preprocessing P
                ON P.PreprocessingID = JP.PreprocessingID

            WHERE S.DatasetID = ?
            """,
            (datasetID,)
        )

        # Stop if no preprocessing records are available.
        if not preprocessingRecords:
            raise ValueError(
                f"No preprocessing records found "
                f"for DatasetID={datasetID}"
            )

        # Initialize the collection of tile groups.
        groups = []

        # -----------------------------------------------------
        # Step 3: Group tiles and augmentations
        # -----------------------------------------------------

        for pre in preprocessingRecords:

            # Initialize the group for the current tile.
            group = []

            # Add the original preprocessing tile.
            group.append({
                "Label": pre["Label"],
                "FilePath": pre["FilePath"]
            })

            # Retrieve augmentations associated with
            # the current preprocessing identifier.
            augmentations = db.fetchInfo(
                """
                SELECT
                    Augmentation.Method,
                    Augmentation.FilePath

                FROM Augmentation

                INNER JOIN JunctionAugmentation
                    ON JunctionAugmentation.AugmentationID =
                       Augmentation.AugmentationID

                WHERE JunctionAugmentation.PreprocessingID = ?
                """,
                (pre["PreprocessingID"],)
            )

            # Add all associated augmented images.
            for aug in augmentations:

                group.append({
                    "Method": aug["Method"],
                    "FilePath": aug["FilePath"]
                })

            # Store the preprocessing identifier,
            # label, and associated records.
            groups.append({
                "PreprocessingID": pre["PreprocessingID"],
                "Label": pre["Label"],
                "Records": group
            })

        # -----------------------------------------------------
        # Step 4: Shuffle tile groups
        # -----------------------------------------------------

        # Randomize the ordering of preprocessing groups.
        #
        # All augmentations belonging to the same tile
        # remain within the same group.
        random.shuffle(groups)

        # -----------------------------------------------------
        # Step 5: Retrieve splitting percentages
        # -----------------------------------------------------

        trainPercentage = clientAnswer[
            "TrainingPercentage"
        ]

        validationPercentage = clientAnswer[
            "ValidationPercentage"
        ]

        # Verify that the percentages sum to 100.
        if trainPercentage + validationPercentage != 100:
            raise ValueError(
                "TrainingPercentage + "
                "ValidationPercentage must equal 100"
            )

        # -----------------------------------------------------
        # Step 6: Calculate training group count
        # -----------------------------------------------------

        trainCount = int(
            len(groups) * trainPercentage / 100
        )

        # -----------------------------------------------------
        # Step 7: Separate training and validation groups
        # -----------------------------------------------------

        trainingGroups = groups[:trainCount]
        validationGroups = groups[trainCount:]

        # -----------------------------------------------------
        # Step 8: Flatten grouped records
        # -----------------------------------------------------

        # Convert training groups into a list of
        # individual TFRecord entries.
        trainingSamples = [
            item
            for group in trainingGroups
            for item in group["Records"]
        ]

        # Convert validation groups into a list of
        # individual TFRecord entries.
        validationSamples = [
            item
            for group in validationGroups
            for item in group["Records"]
        ]

        # -----------------------------------------------------
        # Step 9: Return dataset partitions
        # -----------------------------------------------------

        return {
            "trainingTiles": trainingGroups,
            "validationTiles": validationGroups,
            "trainingRecords": trainingSamples,
            "validationRecords": validationSamples
        }

    finally:

        # Close the database connection regardless
        # of whether the operation succeeds.
        db.closeConnection()