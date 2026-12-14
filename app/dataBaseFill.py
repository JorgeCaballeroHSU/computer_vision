# ================================================================
# Required libraries and project components
# ================================================================

from app.Tools.ChangePath import ChangePath
from app.Tools.Format import addDataType
from app.Files.Path import Path
from app.Files.Label import LabelPreprocessing, LabelSample
from app.Database.Tables.Tables import *
from app.Preprocessing.TFRecorder import TFRecorder
from app.Preprocessing.Tailing import Tailing
from app.Preprocessing.DataAugmentation import Flipping, ColorDistortion
from app.Files.Label import LabelTFRecording

import os
from threading import Thread
# ================================================================
# TODO: REVIEW DATABASE, PREPROCESSING, AND AUGMENTATION PIPELINE
# ================================================================
#
# Before finalizing the PSD training dataset, review:
#
# 1. DATABASE AND FILE CONSISTENCY (CRITICAL)
#    Database operations and file writing are not atomic.
#
#    Verify that failures cannot leave incomplete files,
#    orphaned database records, or broken relationships.
#
#    Review rollback behavior in dataBaseFill() and the
#    preprocessing and augmentation functions.
#
# 2. DATABASE IDENTIFIER CONSISTENCY (HIGH PRIORITY)
#    dataBaseFill() retrieves the latest CameraInfoID,
#    DatasetID, and MaterialTypeID independently.
#
#    Verify that these identifiers correspond to the
#    intended experimental sample and dataset.
#
#    Also initialize lastId before attempting insertion
#    to avoid referencing an undefined variable.
#
# 3. DUPLICATE PREPROCESSING (HIGH PRIORITY)
#    PreprocessingImages() currently retrieves all records
#    from TFRecording without checking whether they have
#    already been processed.
#
#    Verify that repeated execution does not generate
#    duplicate tiles, files, or database records.
#
# 4. BACKGROUND THREAD MANAGEMENT (HIGH PRIORITY)
#    Each extracted tile starts three augmentation threads.
#
#    Large images may therefore initiate many simultaneous
#    database and filesystem operations.
#
#    Consider limiting concurrency or using a task queue.
#
# 5. COLOR DISTORTION AND NORMALIZATION (HIGH PRIORITY)
#    TFRecorder normalizes images to [-0.5, 0.5].
#
#    ColorDistortion applies TensorFlow hue and saturation
#    transformations directly to these tensors.
#
#    Verify that images are converted to the correct
#    numerical range before color augmentation.
#
#    Ensure that the expected representation is restored
#    before storing or passing images to the CNN.
#
# 6. AUGMENTATION DUPLICATE DETECTION (MEDIUM PRIORITY)
#    Duplicate detection currently uses Method and
#    FilePath LIKE.
#
#    Verify that this identifies the intended preprocessing
#    record and does not produce false matches.
#
#    Consider database uniqueness constraints to prevent
#    concurrent duplicate insertion.
#
# 7. PROCESSING COMPLETION (MEDIUM PRIORITY)
#    PreprocessingImages() starts augmentation threads
#    without waiting for their completion.
#
#    The message "Preprocessing complete" therefore does
#    not guarantee that all augmentations have finished.
#
#    Verify that downstream operations do not begin before
#    the required files and database records are available.
#
# 8. BACKGROUND ERROR REPORTING (MEDIUM PRIORITY)
#    Exceptions in background threads are currently printed.
#
#    Verify that the application can identify failed
#    preprocessing and augmentation operations.
#
#    Consider recording processing status in the database.
#
# 9. DATASET TRACEABILITY
#    Verify that each generated tile and augmented image
#    remains associated with:
#    - Its original experimental mixture.
#    - Its source photograph.
#    - Its preprocessing configuration.
#    - Its augmentation method.
#    - Its reference PSD values.
#
#    Confirm that the existing mixture-level dataset
#    separation is preserved throughout the pipeline.
#
# IMPORTANT:
#    Errors in this pipeline may affect the association
#    between experimental images and reference PSD values.
#
#    Before final model comparisons, verify the integrity
#    of the complete dataset generation process.
#
# These are implementation concerns identified from the
# current code, not evidence that the experimental dataset
# has already been corrupted.
#
# ================================================================

# Utility object for converting filesystem paths between
# Windows and Windows Subsystem for Linux (WSL).
pathFormat = ChangePath()


def dataBaseFill(
    clientAnswer: dict,
    action: str,
    file,
    dbFile: str
) -> dict:
    """
    Register a new experimental sample and save its image.

    This function coordinates the registration of sample
    information in the database with the storage of the
    corresponding image file.

    The procedure consists of five main steps:

    1. Input validation:
       Verifies the requested action and the presence
       of an uploaded image file.

    2. Sample identification:
       Generates a sample label using the LabelSample class.

    3. File path generation:
       Determines the destination directory and constructs
       the complete image filename.

    4. Database registration:
       Retrieves the relevant database identifiers and
       inserts a new sample record.

    5. Image storage:
       Writes the uploaded image to the specified location.

    If image storage fails, the function attempts to remove
    the previously inserted database record.

    In the soil particle-size distribution (PSD) project,
    this function associates experimental soil samples
    with their corresponding photographs and metadata.

    Args:
        clientAnswer (dict):
            Dictionary containing sample metadata,
            including the image capture time.

        action (str):
            Requested database operation.
            Currently, only "add" is supported.

        file:
            Uploaded image file object containing
            a readable binary stream.

        dbFile (str):
            Path to the project database.

    Returns:
        dict:
            Dictionary containing the operation status.

            On success:
            - success: True
            - label: Generated sample label
            - path: Stored image location
            - SampleID: Database identifier

            On failure:
            - success: False
            - message: Error description, when available

    Note:
        The implementation assumes that database insertion
        is committed inside insertSampleTable().

        If image storage fails, database rollback is
        attempted by deleting the inserted sample record.

        This is a compensating operation rather than
        a single atomic transaction.
    """

    try:
        # Initialize sample labeling and path management.
        label = LabelSample(dbFile=dbFile)
        pathManager = Path(dbFile=dbFile)

        # -----------------------------------------------------
        # Step 1: Validate the requested operation
        # -----------------------------------------------------

        # Only sample insertion is currently supported.
        if action != "add":
            return {"success": False}

        # Verify that an image file was provided.
        if file is None:
            return {
                "success": False,
                "message": "File missing"
            }

        # -----------------------------------------------------
        # Step 2: Generate the sample label
        # -----------------------------------------------------

        # Generate a label using the project information
        # and existing sample records.
        labelFile = label.generateSampleLabel()

        if not labelFile:
            return {
                "success": False,
                "message": "Label generation failed"
            }

        # -----------------------------------------------------
        # Step 3: Determine the image storage location
        # -----------------------------------------------------

        # Retrieve the image directory associated with
        # the project and material.
        basePath = pathManager.loadPath("image")

        # Construct the complete filename with JPG extension.
        filePath = os.path.join(
            basePath,
            addDataType(labelFile, "jpg")
        )

        # -----------------------------------------------------
        # Step 4: Retrieve database identifiers
        # -----------------------------------------------------

        # Initialize database access.
        db = Database(dbFile=dbFile)

        # Retrieve the latest identifiers associated with
        # camera information, dataset, and material type.
        cameraInfoID = db.fetchLastID(
            "CameraInfo",
            "CameraInfoID"
        )

        datasetID = db.fetchLastID(
            "Dataset",
            "datasetID"
        )

        materialTypeID = db.fetchLastID(
            "MaterialType",
            "MaterialTypeID"
        )

        # -----------------------------------------------------
        # Step 5: Prepare the database record
        # -----------------------------------------------------

        # Construct the sample information to be inserted.
        #
        # FilePath contains the complete destination path,
        # including the image filename.
        clientDataset = {
            "Label": labelFile,
            "FilePath": filePath,
            "CaptureTime": clientAnswer.get("CaptureTime"),
            "CameraInfoID": cameraInfoID,
            "DatasetID": datasetID,
            "MaterialTypeID": materialTypeID
        }

        # Initialize access to the Sample table.
        table = SampleTable(dbFile=dbFile)

        try:
            # -------------------------------------------------
            # Step 6: Insert the sample into the database
            # -------------------------------------------------

            # Open the database connection.
            table.openConnection()

            # Insert the sample information.
            lastId = table.insertSampleTable(
                clientAnswer=clientDataset
            )

            # Verify that insertion succeeded.
            if lastId == -1:
                raise Exception("Database insert failed")

            # -------------------------------------------------
            # Step 7: Save the uploaded image
            # -------------------------------------------------

            # Open the destination file in binary write mode.
            with open(filePath, "wb") as buffer:

                # Read and write the image in 1 MB chunks.
                #
                # This avoids loading the entire uploaded
                # file into memory at once.
                while True:
                    chunk = file.file.read(1024 * 1024)

                    # Stop when no additional data is available.
                    if not chunk:
                        break

                    # Write the current chunk to disk.
                    buffer.write(chunk)

            # -------------------------------------------------
            # Step 8: Return successful registration
            # -------------------------------------------------

            return {
                "success": True,
                "label": labelFile,
                "path": filePath,
                "SampleID": lastId
            }

        except Exception as e:

            # Report errors during database insertion
            # or image storage.
            print(f"[dataBaseFill] ERROR: {e}")

            # Attempt to remove the inserted database record
            # if a subsequent operation fails.
            try:
                table.deleteSampleTable({
                    "SampleID": lastId
                })

            except:
                pass

            return {
                "success": False,
                "message": str(e)
            }

        finally:

            # Close the Sample table database connection.
            table.closeConnection()

    except Exception as e:

        # Report unexpected errors occurring outside
        # the inner database operation.
        print(f"[dataBaseFill] Fatal Error: {e}")

        return {
            "success": False,
            "message": str(e)
        }


def PreprocessingImages(
    clientAnswer: dict,
    dbFile: str
):
    """
    Perform image tiling and initiate automatic augmentation.

    The function starts a background thread that processes
    images stored in TFRecord format.

    The preprocessing procedure consists of:

    1. Loading source TFRecords from the database.

    2. Reading the stored images and reference PSD vectors.

    3. Extracting overlapping 512x512 image tiles.

    4. Saving each tile as a new TFRecord.

    5. Registering preprocessing information in the database.

    6. Linking each preprocessing output to its source
       TFRecord through the JunctionPre table.

    7. Initiating three augmentation operations:
       - Horizontal flipping.
       - Vertical flipping.
       - Random color distortion.

    In the PSD project, this procedure creates multiple
    image representations from experimental soil photographs
    while retaining their associated reference PSD values.

    Args:
        clientAnswer (dict):
            Dictionary supplied by the calling application.

            This parameter is currently not used directly
            within the function.

        dbFile (str):
            Path to the project database.

    Returns:
        None:
            Starts a background processing thread.

    Note:
        The function returns without waiting for the
        background processing operation to finish.

        Processing errors are printed inside the worker
        rather than returned to the caller.
    """

    def worker():
        """
        Execute image preprocessing in a background thread.

        Reads source TFRecords, extracts tiles, stores the
        resulting files, and registers their relationships
        in the database.
        """

        db = None

        try:
            # -------------------------------------------------
            # Step 1: Initialize preprocessing utilities
            # -------------------------------------------------

            # Configure overlapping image tiling.
            #
            # Tile dimensions: 512x512 pixels.
            # Stride: 206 pixels.
            tailing = Tailing(
                size=512,
                stride=206
            )

            # Initialize filesystem path management.
            pathManager = Path(dbFile=dbFile)

            # Retrieve the directory for TFRecord storage.
            fotosPath = pathManager.loadPath("tfrecord")

            # Initialize TFRecord reading and writing.
            tfRecorder = TFRecorder(
                tfrecordDir=fotosPath
            )

            # -------------------------------------------------
            # Step 2: Retrieve source TFRecords
            # -------------------------------------------------

            # Open the database connection.
            db = Database(dbFile)
            db.openConnection()

            # Retrieve the labels, file paths, and identifiers
            # of all registered TFRecords.
            rawRecords = db.fetchInfo(
                """
                SELECT Label,
                       FilePath,
                       TFRecordingID
                FROM TFRecording
                """
            )

            # -------------------------------------------------
            # Step 3: Process each source TFRecord
            # -------------------------------------------------

            for recordInfo in rawRecords:

                # Retrieve the complete source file path.
                fullPath = recordInfo["FilePath"]

                # Read the TFRecord as a TensorFlow dataset.
                dataset = tfRecorder.readTFRecord(fullPath)

                # Process every serialized example.
                for image, label, materialType in dataset:

                    # Display the source label and image shape.
                    print(
                        f"Preprocessing {recordInfo['Label']} "
                        f"shape={image.shape}"
                    )

                    # -----------------------------------------
                    # Step 4: Validate image dimensions
                    # -----------------------------------------

                    # Skip images smaller than the tile size.
                    if image.shape[0] < 512 or image.shape[1] < 512:

                        print(
                            f"⚠️ Skipping image because "
                            f"shape is {image.shape}"
                        )

                        continue

                    # -----------------------------------------
                    # Step 5: Extract image tiles
                    # -----------------------------------------

                    # Extract overlapping tiles without
                    # resizing the original image.
                    tailedImages = tailing.tailing(
                        image=image
                    )

                    # -----------------------------------------
                    # Step 6: Process individual tiles
                    # -----------------------------------------

                    for i in range(tailedImages.shape[0]):

                        # Generate an identifier for the tile.
                        labelGen = LabelPreprocessing(
                            sampleLabel=recordInfo["Label"],
                            preprocessingType="tailing"
                        )

                        labelOut = labelGen.generatePreprocessingLabel(
                            number=i
                        )

                        # Construct the TFRecord filename.
                        tfFileName = addDataType(
                            labelOut,
                            "tfrec"
                        )

                        # -------------------------------------
                        # Step 7: Serialize the tile
                        # -------------------------------------

                        # Store the image tile together with
                        # its label and reference PSD vector.
                        record = tfRecorder.createTFRecordFromTensor(
                            image=tailedImages[i],
                            label=labelOut,
                            materialType=materialType.numpy().tolist()
                        )

                        # Save the serialized tile to disk.
                        tfRecorder.saveTFRecord(
                            fileName=tfFileName,
                            filePath=fotosPath,
                            TFRecord=record
                        )

                        # Construct the complete output path.
                        tfPath = os.path.join(
                            fotosPath,
                            tfFileName
                        )

                        # -------------------------------------
                        # Step 8: Register preprocessing
                        # -------------------------------------

                        # Insert the preprocessing information
                        # into the database.
                        preprocessingID, _ = db.insertItemsTable(
                            query="""
                                INSERT INTO Preprocessing
                                (PreprocessingType, FilePath, Label)
                                VALUES (?, ?, ?)
                            """,
                            values=(
                                "tailing",
                                tfPath,
                                labelOut
                            )
                        )

                        # -------------------------------------
                        # Step 9: Retrieve source identifier
                        # -------------------------------------

                        # Decode the label stored in the
                        # source TFRecord.
                        sourceLabel = label.numpy().decode("utf-8")

                        # Retrieve the corresponding
                        # TFRecordingID from the database.
                        tfRecord = db.fetchInfo(
                            """
                            SELECT TFRecordingID
                            FROM TFRecording
                            WHERE Label = ?
                            """,
                            (sourceLabel,)
                        )

                        # Skip relationship creation if
                        # the source record cannot be found.
                        if not tfRecord:

                            print(
                                f"❌ TFRecording not found "
                                f"for {sourceLabel}"
                            )

                            continue

                        # Retrieve the source TFRecord identifier.
                        tfRecordID = tfRecord[0]["TFRecordingID"]

                        # -------------------------------------
                        # Step 10: Register source relationship
                        # -------------------------------------

                        # Associate the preprocessing output
                        # with its original TFRecord.
                        db.insertItemsTable(
                            query="""
                                INSERT INTO JunctionPre
                                (TFRecordingID, PreprocessingID)
                                VALUES (?, ?)
                            """,
                            values=(
                                tfRecordID,
                                preprocessingID
                            )
                        )

                        # -------------------------------------
                        # Step 11: Initiate augmentations
                        # -------------------------------------

                        # Generate a horizontally flipped version.
                        AugmentationImages(
                            clientAnswer={
                                "PreprocessingID": preprocessingID,
                                "Method": "flippinghorizontal"
                            },
                            dbFile=dbFile
                        )

                        # Generate a vertically flipped version.
                        AugmentationImages(
                            clientAnswer={
                                "PreprocessingID": preprocessingID,
                                "Method": "flippingvertical"
                            },
                            dbFile=dbFile
                        )

                        # Generate a color-distorted version.
                        AugmentationImages(
                            clientAnswer={
                                "PreprocessingID": preprocessingID,
                                "Method": "color distortion"
                            },
                            dbFile=dbFile
                        )

            # Report completion of the preprocessing loop.
            #
            # Augmentation threads may still be running.
            print("✅ Preprocessing complete")

        except Exception as e:

            # Report preprocessing errors.
            print(f"[Preprocessing ERROR] {e}")

        finally:

            # Close the database connection if initialized.
            if db:
                db.closeConnection()

    # ---------------------------------------------------------
    # Start background preprocessing
    # ---------------------------------------------------------

    # Execute preprocessing in a daemon thread.
    #
    # The calling function does not wait for completion.
    Thread(
        target=worker,
        daemon=True
    ).start()


def AugmentationImages(
    clientAnswer: dict,
    dbFile: str
):
    """
    Generate an augmented image from a preprocessing output.

    The function starts a background thread that retrieves
    a preprocessed image from a TFRecord, applies the requested
    augmentation, and stores the resulting image.

    Supported augmentation methods:

    1. Horizontal flipping:
       Reflects the image along its vertical axis.

    2. Vertical flipping:
       Reflects the image along its horizontal axis.

    3. Color distortion:
       Randomly modifies brightness, contrast,
       saturation, and hue.

    The augmented image retains the reference PSD vector
    associated with the source image.

    The function also registers the augmentation in the
    database and associates it with the corresponding
    preprocessing record.

    Args:
        clientAnswer (dict):
            Dictionary containing:

            - PreprocessingID:
              Identifier of the source preprocessing record.

            - Method:
              Name of the augmentation operation.

        dbFile (str):
            Path to the project database.

    Returns:
        None:
            Starts a background augmentation thread.

    Note:
        The function checks for existing augmentation
        records before creating new outputs.

        The current duplicate check is based on the
        augmentation method and file path pattern.

        Random color distortion does not use an explicitly
        configured random seed.
    """

    def worker():
        """
        Execute the augmentation procedure in a background thread.

        Retrieves a preprocessed image, applies the requested
        transformation, saves the resulting TFRecord, and
        registers its database relationships.
        """

        db = None

        try:
            # -------------------------------------------------
            # Step 1: Initialize database access
            # -------------------------------------------------

            db = Database(dbFile)
            db.openConnection()

            # -------------------------------------------------
            # Step 2: Retrieve preprocessing information
            # -------------------------------------------------

            # Retrieve the source TFRecord path and label
            # using the preprocessing identifier.
            result = db.fetchInfo(
                """
                SELECT FilePath, Label
                FROM Preprocessing
                WHERE PreprocessingID = ?
                """,
                (clientAnswer["PreprocessingID"],)
            )

            # Stop if the requested preprocessing record
            # does not exist.
            if not result:

                print("❌ Preprocessing not found")
                return

            # Extract the source file path and label.
            tfPath = result[0]["FilePath"]
            preLabel = result[0]["Label"]

            # Initialize TFRecord access using the
            # directory containing the source file.
            tfRecorder = TFRecorder(
                tfrecordDir=os.path.dirname(tfPath)
            )

            # Read the source TFRecord.
            dataset = tfRecorder.readTFRecord(tfPath)

            # Normalize the requested method name.
            method = clientAnswer["Method"].lower()

            # -------------------------------------------------
            # Step 3: Check for existing augmentation
            # -------------------------------------------------

            # Search for an existing augmentation with
            # the requested method and a matching path.
            existing = db.fetchInfo(
                """
                SELECT *
                FROM Augmentation
                WHERE Method = ?
                AND FilePath LIKE ?
                """,
                (
                    clientAnswer["Method"],
                    f"%{preLabel}%"
                )
            )

            # Avoid creating an additional augmentation
            # when a matching record already exists.
            if existing:

                print("✅ Already augmented")
                return

            # -------------------------------------------------
            # Step 4: Read the source image
            # -------------------------------------------------

            # Read the source TFRecord again.
            dataset = tfRecorder.readTFRecord(tfPath)

            try:
                # Retrieve the first serialized example.
                image, label, materialType = next(
                    iter(dataset)
                )

            except StopIteration:

                # Stop if the TFRecord contains no examples.
                print(f"❌ Empty TFRecord: {tfPath}")
                return

            # Display the source image information.
            print(
                f"Loaded augmentation image: "
                f"{preLabel} "
                f"shape={image.shape}"
            )

            # -------------------------------------------------
            # Step 5: Apply the selected augmentation
            # -------------------------------------------------

            if method == "flippinghorizontal":

                # Initialize horizontal flipping.
                augmenter = Flipping(
                    flipType="horizontal"
                )

                # Apply the transformation.
                augmented = augmenter.flip(
                    image=image
                )

                # Define the augmentation identifier.
                augType = "flippinghorizontal"

            elif method == "flippingvertical":

                # Initialize vertical flipping.
                augmenter = Flipping(
                    flipType="vertical"
                )

                # Apply the transformation.
                augmented = augmenter.flip(
                    image=image
                )

                augType = "flippingvertical"

            elif method == "color distortion":

                # Initialize the color distortion utility
                # using its default parameters.
                augmenter = ColorDistortion()

                # Apply random color transformations.
                augmented = augmenter.distortColors(
                    image=image
                )

                augType = "color"

            else:

                # Reject unsupported augmentation methods.
                print("❌ Invalid method")
                return

            # -------------------------------------------------
            # Step 6: Generate the augmentation label
            # -------------------------------------------------

            # Create an identifier combining the source
            # preprocessing label and augmentation type.
            labelGen = LabelTFRecording(
                preprocessingLabel=preLabel,
                augmentationType=augType
            )

            tfLabel = labelGen.generateTensorFlowRecordLabel()

            # -------------------------------------------------
            # Step 7: Determine the output location
            # -------------------------------------------------

            # Retrieve the project TFRecord directory.
            basePath = Path(dbFile).loadPath("tfrecord")

            # Construct the output filename.
            tfFile = addDataType(
                tfLabel,
                "tfrec"
            )

            # Construct the complete output path.
            tfPath = os.path.join(
                basePath,
                tfFile
            )

            # -------------------------------------------------
            # Step 8: Serialize and save the augmented image
            # -------------------------------------------------

            # Create a serialized TFRecord containing
            # the augmented image and original PSD target.
            record = tfRecorder.createTFRecordFromTensor(
                image=augmented,
                label=tfLabel,
                materialType=materialType.numpy().tolist()
            )

            # Save the augmented image to disk.
            tfRecorder.saveTFRecord(
                fileName=tfFile,
                filePath=basePath,
                TFRecord=record
            )

            # -------------------------------------------------
            # Step 9: Register the augmentation
            # -------------------------------------------------

            # Insert the augmentation method and file path
            # into the database.
            augID, _ = db.insertItemsTable(
                query="""
                    INSERT INTO Augmentation
                    (Method, FilePath)
                    VALUES (?, ?)
                """,
                values=(
                    clientAnswer["Method"],
                    tfPath
                )
            )

            # -------------------------------------------------
            # Step 10: Register preprocessing relationship
            # -------------------------------------------------

            # Associate the augmentation with the
            # preprocessing record from which it originated.
            db.insertItemsTable(
                query="""
                    INSERT INTO JunctionAugmentation
                    (PreprocessingID, AugmentationID)
                    VALUES (?, ?)
                """,
                values=(
                    clientAnswer["PreprocessingID"],
                    augID
                )
            )

            # Report successful augmentation.
            print(
                f"✅ Augmentation completed: {tfLabel}"
            )

        except Exception as e:

            # Report augmentation errors.
            print(f"[Augmentation ERROR] {e}")

        finally:

            # Close the database connection if initialized.
            if db:
                db.closeConnection()

    # ---------------------------------------------------------
    # Start background augmentation
    # ---------------------------------------------------------

    # Execute augmentation in a daemon thread.
    #
    # The calling function does not wait for completion.
    Thread(
        target=worker,
        daemon=True
    ).start()