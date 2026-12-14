# main.py

# imports required libraries for endpoint creation
from fastapi import FastAPI, File, HTTPException, UploadFile,Form
from pydantic import BaseModel
from typing import Optional
import os

from fastapi.responses import HTMLResponse, FileResponse
from fastapi.requests import Request
from fastapi.staticfiles import StaticFiles
import json


from app.Tools.ChangePath import ChangePath
from app.dataBaseFill import dataBaseFill, PreprocessingImages, AugmentationImages
from app.trainModel import trainModel
from app.prediction import prediction

# imports libraries for the creation of the squema and the managament of the tables
from app.Database.Database import Schema
from app.Database.Tables.Tables import *

# imports libraries related to image pre-processing
from app.Preprocessing.TFRecorder import TFRecorder
from app.Files.Path import Path
from app.Tools.Format import addDataType
from app.trainModel import getNumClasses

# ================================================================
# TODO: REVIEW FASTAPI APPLICATION AND PIPELINE INTEGRATION
# ================================================================
#
# Before finalizing the PSD application and evaluating CNN
# predictions, review the following:
#
# 1. RAW TFRECORD ERROR HANDLING (CRITICAL)
#    The /sample endpoint continues processing even when
#    raw TFRecord creation or database registration fails.
#
#    Verify that preprocessing is triggered only after
#    successful TFRecord creation and registration.
#
#    Ensure that the application does not report complete
#    success when only part of the operation succeeded.
#
# 2. PREPROCESSING SCOPE (HIGH PRIORITY)
#    PreprocessingImages() receives a SampleID, but the
#    current implementation processes all TFRecording records.
#
#    Verify that preprocessing is restricted to the
#    intended sample or explicitly selected dataset.
#
#    Prevent unnecessary reprocessing of existing images.
#
# 3. SQL QUERY SECURITY (HIGH PRIORITY)
#    /sample/by-capture-time currently constructs SQL
#    statements using string interpolation.
#
#    Replace this with parameterized SQL queries.
#
#    Never insert user-provided values directly into SQL.
#
# 4. UPLOADED FILE HANDLING (HIGH PRIORITY)
#    Uploaded filenames are currently used directly when
#    constructing destination paths.
#
#    Validate filenames and prevent path traversal.
#
#    Verify that uploaded files have the expected format.
#    Consider how duplicate filenames should be handled.
#
# 5. TRAINING AND INFERENCE CONSISTENCY (HIGH PRIORITY)
#    The prediction endpoint relies on prediction.py.
#
#    Verify that inference uses the same image preprocessing
#    as the corresponding training experiment.
#
#    Account for architecture-specific normalization and
#    output configurations.
#
# 6. PSD OUTPUT REPRESENTATION (HIGH PRIORITY)
#    getNumClasses() supports different material categories,
#    but prediction.py currently returns six fixed fractions.
#
#    Verify that the number, order, and interpretation
#    of predicted PSD values match the selected material.
#
#    U-Net requires separate handling because its output
#    consists of spatial prediction maps.
#
# 7. DATABASE CONNECTION MANAGEMENT (MEDIUM PRIORITY)
#    Several endpoints open database connections without
#    guaranteeing closure when exceptions occur.
#
#    Consider using try/finally or context managers
#    consistently across database operations.
#
# 8. LONG-RUNNING TRAINING (MEDIUM PRIORITY)
#    The /train endpoint executes CNN training directly
#    within the HTTP request.
#
#    Review whether training should be handled through
#    a background worker or job-management system.
#
#    Consider tracking training progress, failures,
#    and completion status.
#
# 9. TEMPORARY PREDICTION FILES (MEDIUM PRIORITY)
#    /prediction/run saves uploaded images to
#    temp_predictions without removing them afterward.
#
#    Implement temporary-file cleanup.
#
#    Prevent concurrent uploads with identical filenames
#    from overwriting one another.
#
# 10. MODEL VERSION AND DATASET ASSOCIATION (MEDIUM PRIORITY)
#     Prediction retrieves model weights and material type
#     through ModelVersion and DatasetSplit.
#
#     Verify that the selected model version is associated
#     with the correct training dataset and PSD representation.
#
#     Avoid relying on LIMIT 1 when multiple matching
#     database records may exist.
#
# 11. APPLICATION CONFIGURATION (LOW PRIORITY)
#     Review hardcoded filesystem paths and database locations.
#
#     Consider centralizing application configuration
#     using environment variables.
#
#     Remove duplicate /static mounting and unused imports.
#
# 12. EXPERIMENTAL TRACEABILITY
#     Verify that the complete application preserves the
#     relationships between:
#
#     - Experimental mixture.
#     - Original photograph.
#     - Raw TFRecord.
#     - Preprocessed image tiles.
#     - Augmented images.
#     - Reference PSD measurements.
#     - Training and validation partitions.
#     - Model version and saved weights.
#     - Final PSD predictions.
#
# IMPORTANT:
#     The application coordinates several components that
#     may succeed or fail independently.
#
#     A successful HTTP response does not necessarily
#     guarantee that all database records, files, and
#     preprocessing operations were completed correctly.
#
#     Verify the integrity of the complete workflow before
#     interpreting experimental CNN performance.
#
# These are implementation concerns identified from the
# current code. Some are confirmed issues, while others
# require verification of the database schema and frontend.
#
# ================================================================

## ================================================================
# Required libraries
# ================================================================

# FastAPI components for creating HTTP endpoints,
# handling uploaded files, processing form data,
# and returning HTTP errors.
from fastapi import FastAPI, File, HTTPException, UploadFile, Form

# Pydantic BaseModel for defining and validating
# the structure of incoming API requests.
from pydantic import BaseModel

# Optional allows request properties to accept None.
from typing import Optional

# Standard library for filesystem operations.
import os

# FastAPI response types and static file handling.
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.requests import Request
from fastapi.staticfiles import StaticFiles

# Standard library for JSON serialization and deserialization.
import json


# ================================================================
# Project utilities and application components
# ================================================================

# Utility for converting filesystem paths between
# Windows and Windows Subsystem for Linux (WSL).
from app.Tools.ChangePath import ChangePath

# Functions for registering samples, preprocessing images,
# and generating augmented image data.
from app.dataBaseFill import (
    dataBaseFill,
    PreprocessingImages,
    AugmentationImages
)

# Function responsible for training CNN architectures.
from app.trainModel import trainModel

# Function responsible for generating PSD predictions
# from experimental soil images.
from app.prediction import prediction


# ================================================================
# Database components
# ================================================================

# Database schema management.
from app.Database.Database import Schema

# Database tables and associated operations.
from app.Database.Tables.Tables import *


# ================================================================
# Image preprocessing and file management
# ================================================================

# Utility for creating, saving, and reading TFRecord files.
from app.Preprocessing.TFRecorder import TFRecorder

# Utility for managing image and TFRecord storage directories.
from app.Files.Path import Path

# Utility for adding or replacing file extensions.
from app.Tools.Format import addDataType

# Utility for determining the number of CNN output values
# according to the selected material type.
from app.trainModel import getNumClasses


# ================================================================
# FASTAPI APPLICATION INITIALIZATION
# ================================================================

# Create the FastAPI application instance.
#
# This object registers HTTP endpoints and connects
# incoming requests to the corresponding backend functions.
app = FastAPI()


# Determine the absolute directory containing this file.
#
# __file__ refers to the current Python file.
# os.path.abspath() converts it to an absolute path.
# os.path.dirname() extracts its containing directory.
BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)


# Construct the path to the application's SQLite database.
#
# The database is expected to be located in:
# BASE_DIR/database/database.db
databaseLocation = os.path.join(
    BASE_DIR,
    "database/database.db"
)


# ================================================================
# FRONTEND PAGE ENDPOINTS
# ================================================================

@app.get("/")
def loadPage():
    """
    Return the application's main HTML page.

    HTTP Method:
        GET

    Endpoint:
        /

    Returns:
        FileResponse:
            HTML document containing the application's
            main user interface.
    """

    # Return the index.html file from the templates directory.
    return FileResponse(
        os.path.join(
            BASE_DIR,
            "templates",
            "index.html"
        )
    )


@app.get("/annotation")
def annotation():
    """
    Return the image annotation interface.

    HTTP Method:
        GET

    Endpoint:
        /annotation

    Returns:
        FileResponse:
            HTML document containing the annotation interface.
    """

    # Return the annotation.html file.
    return FileResponse(
        os.path.join(
            BASE_DIR,
            "templates",
            "annotation.html"
        )
    )


@app.get("/training")
def annotation():
    """
    Return the CNN training interface.

    HTTP Method:
        GET

    Endpoint:
        /training

    Returns:
        FileResponse:
            HTML document containing the training interface.
    """

    # Return the training.html file.
    return FileResponse(
        os.path.join(
            BASE_DIR,
            "templates",
            "training.html"
        )
    )


# Mount the directory containing static application resources.
#
# Static resources may include:
# - CSS stylesheets.
# - JavaScript files.
# - Images.
# - Other frontend assets.
#
# These files become accessible through the /static URL path.
app.mount(
    "/static",
    StaticFiles(
        directory="static",
        html=True
    ),
    name="static"
)


@app.get("/prediction")
def annotation():
    """
    Return the PSD prediction interface.

    HTTP Method:
        GET

    Endpoint:
        /prediction

    Returns:
        FileResponse:
            HTML document containing the prediction interface.
    """

    # Return the prediction.html file.
    return FileResponse(
        os.path.join(
            BASE_DIR,
            "templates",
            "prediction.html"
        )
    )


# Register the static file directory.
#
# NOTE:
# This duplicates the previous /static mount.
# The original implementation is preserved.
app.mount(
    "/static",
    StaticFiles(
        directory="static",
        html=True
    ),
    name="static"
)


# ================================================================
# FILESYSTEM CONFIGURATION
# ================================================================

# Windows directory used for storing uploaded photographs
# of experimental soil samples.
windowsAddress = (
    r"C:\Users\Admin\OneDrive - Helmut-Schmidt-Universität"
    r"\Dokumente\Computer Vision Project\01 Pictures"
)


# Initialize the path conversion utility.
#
# This object supports conversion between Windows
# and WSL filesystem path representations.
pathFormat = ChangePath()


# ================================================================
# DATABASE SCHEMA INITIALIZATION
# ================================================================

# Create an instance of the database schema manager.
#
# The behavior of schema initialization depends on
# the implementation of the Schema class.
schemaCreation = Schema(
    dbFile=databaseLocation
)


# ================================================================
# IMAGE UPLOAD ENDPOINT
# ================================================================

@app.post("/upload-image")
def handleImage(file: UploadFile = File(...)):
    """
    Receive an image from the frontend and save it to disk.

    HTTP Method:
        POST

    Endpoint:
        /upload-image

    Args:
        file (UploadFile):
            Image uploaded by the client.

    Returns:
        dict:
            Confirmation message indicating successful
            file storage.

    Raises:
        HTTPException:
            Status code 500 if an error occurs while
            saving the uploaded file.

    Note:
        The destination directory is configured using
        a Windows filesystem path.

        The path is converted into WSL format before
        the file is written.
    """

    try:

        # Convert the configured Windows directory
        # into a WSL-compatible filesystem path.
        #
        # Append the uploaded filename to determine
        # the complete destination path.
        filePath = (
            pathFormat.changePathWindowsToWsl(
                path=windowsAddress
            )
            + "/"
            + file.filename
        )

        # Open the destination file in binary write mode.
        with open(filePath, "wb") as buffer:

            # Read and write the uploaded image in
            # chunks of 1 MB.
            #
            # This avoids loading the entire file
            # into memory at once.
            while contents := file.file.read(1024 * 1024):

                buffer.write(contents)

    except Exception:

        # Return an HTTP 500 error if file storage fails.
        raise HTTPException(
            status_code=500,
            detail="Error uploading the file"
        )

    finally:

        # Close the uploaded file stream.
        file.file.close()

    # Confirm successful file storage.
    return {
        "message": "File uploaded successfully"
    }


# ================================================================
# DATASET MANAGEMENT
# ================================================================

class TableRequest(BaseModel):
    """
    Pydantic model defining the structure of requests
    used to manage database records.

    Attributes:
        clientDataset (Optional[dict]):
            Dictionary containing the information
            to be inserted, updated, or deleted.

        action (str):
            Requested database operation.
            Defaults to "add".
    """

    clientDataset: Optional[dict]
    action: str = "add"


@app.post("/dataset")
def handleDataset(request: TableRequest):
    """
    Insert, update, or delete a dataset record.

    HTTP Method:
        POST

    Endpoint:
        /dataset

    Args:
        request (TableRequest):
            Request containing dataset information
            and the requested database operation.

    Returns:
        dict:
            Dictionary containing:
            - success: Operation status.
            - data: Data returned by the database operation.
            - lastID: Identifier returned by the operation.

    Raises:
        HTTPException:
            Status code 400 if clientDataset is missing.
    """

    # Verify that the client provided dataset information.
    if request.clientDataset is None:

        raise HTTPException(
            status_code=400,
            detail="clientDataset is required"
        )

    # Initialize access to the Dataset table.
    table = DatasetTable(
        dbFile=databaseLocation
    )

    # Open the database connection.
    table.openConnection()

    # Execute the requested database operation.
    results = Dataset(
        clientDataset=request.clientDataset,
        table=table,
        action=request.action
    )

    # Close the database connection.
    table.closeConnection()

    # Return the database operation results.
    return {
        "success": results[0],
        "data": results[1],
        "lastID": results[2]
    }


@app.get("/dataset/latest")
def getDataset():
    """
    Retrieve the last dataset record returned by the database.

    HTTP Method:
        GET

    Endpoint:
        /dataset/latest

    Returns:
        dict | None:
            Last dataset record in the returned collection.

            Returns None if no dataset records exist.

    Note:
        The method assumes that the final returned record
        corresponds to the latest dataset.
    """

    # Initialize access to the Dataset table.
    table = DatasetTable(
        dbFile=databaseLocation
    )

    # Open the database connection.
    table.openConnection()

    # Retrieve the available dataset records.
    results = table.fetchDataset()

    # Close the database connection.
    table.closeConnection()

    # Return the final record if available.
    return results[-1] if results else None


# ================================================================
# CAMERA INFORMATION MANAGEMENT
# ================================================================

@app.post("/camera-info")
def handleCameraInfo(request: TableRequest):
    """
    Insert, update, or delete camera information.

    HTTP Method:
        POST

    Endpoint:
        /camera-info

    Args:
        request (TableRequest):
            Request containing camera information
            and the requested database operation.

    Returns:
        dict:
            Dictionary containing the operation status,
            returned data, and record identifier.

    Raises:
        HTTPException:
            Status code 400 if camera information is missing.
    """

    # Verify that camera information was provided.
    if request.clientDataset is None:

        raise HTTPException(
            status_code=400,
            detail="CameraInfo is required"
        )

    # Initialize access to the CameraInfo table.
    table = CameraInfoTable(
        dbFile=databaseLocation
    )

    # Open the database connection.
    table.openConnection()

    # Execute the requested database operation.
    results = CameraInfo(
        clientDataset=request.clientDataset,
        table=table,
        action=request.action
    )

    # Close the database connection.
    table.closeConnection()

    # Return the operation results.
    return {
        "success": results[0],
        "data": results[1],
        "lastID": results[2]
    }


@app.get("/camera-info/latest")
def getCameraInfo():
    """
    Retrieve the last camera information record.

    HTTP Method:
        GET

    Endpoint:
        /camera-info/latest

    Returns:
        dict | None:
            Last camera information record returned
            by the database.

            Returns None if no records exist.
    """

    # Initialize access to the CameraInfo table.
    table = CameraInfoTable(
        dbFile=databaseLocation
    )

    # Open the database connection.
    table.openConnection()

    # Retrieve camera information records.
    results = table.fetchCameraInfo()

    # Close the database connection.
    table.closeConnection()

    # Return the final record if available.
    return results[-1] if results else None


# ================================================================
# MATERIAL TYPE MANAGEMENT
# ================================================================

@app.post("/material-type")
def handleMaterialType(request: TableRequest):
    """
    Insert, update, or delete material information.

    HTTP Method:
        POST

    Endpoint:
        /material-type

    Args:
        request (TableRequest):
            Request containing material information
            and the requested database operation.

    Returns:
        dict:
            Dictionary containing the operation status,
            returned data, and record identifier.

    Raises:
        HTTPException:
            Status code 400 if material information is missing.

    Note:
        Material information may contain the reference
        grain-size fractions used as PSD targets.
    """

    # Verify that material information was provided.
    if request.clientDataset is None:

        raise HTTPException(
            status_code=400,
            detail="MaterialType is required"
        )

    # Initialize access to the MaterialType table.
    table = MaterialTypeTable(
        dbFile=databaseLocation
    )

    # Open the database connection.
    table.openConnection()

    # Execute the requested database operation.
    results = MaterialType(
        clientDataset=request.clientDataset,
        table=table,
        action=request.action
    )

    # Close the database connection.
    table.closeConnection()

    # Return the operation results.
    return {
        "success": results[0],
        "data": results[1],
        "lastID": results[2]
    }


@app.get("/material-type/latest")
def handleMaterialType():
    """
    Retrieve the last material information record.

    HTTP Method:
        GET

    Endpoint:
        /material-type/latest

    Returns:
        dict | None:
            Last material information record returned
            by the database.

            Returns None if no records exist.
    """

    # Initialize access to the MaterialType table.
    table = MaterialTypeTable(
        dbFile=databaseLocation
    )

    # Open the database connection.
    table.openConnection()

    # Retrieve the available material records.
    results = table.fetchMaterialType()

    # Close the database connection.
    table.closeConnection()

    # Return the final record if available.
    return results[-1] if results else None


# ================================================================
# EXPERIMENTAL SAMPLE REGISTRATION
# ================================================================

@app.post("/sample")
def handleSample(
    clientDataset: str = Form(...),
    action: str = Form(...),
    file: UploadFile = File(...)
):
    """
    Register an experimental sample and prepare its image data.

    HTTP Method:
        POST

    Endpoint:
        /sample

    The procedure consists of five main stages:

    1. Request validation:
       Converts the received JSON string into a dictionary.

    2. Sample registration:
       Registers the sample and stores its photograph
       using dataBaseFill().

    3. Raw TFRecord creation:
       Retrieves the reference PSD values and creates
       a serialized record containing the image and targets.

    4. Preprocessing:
       Initiates background image tiling and augmentation.

    5. Response:
       Returns the sample registration information.

    Args:
        clientDataset (str):
            JSON string containing sample information.

        action (str):
            Requested database operation.

        file (UploadFile):
            Experimental soil photograph.

    Returns:
        dict:
            Result of the sample registration operation.

    Raises:
        HTTPException:
            Status code 400 if the JSON is invalid.

            Status code 500 if sample registration fails.

    Note:
        Raw TFRecord creation errors are currently printed,
        but they do not prevent subsequent preprocessing
        from being initiated.

        Preprocessing is executed asynchronously through
        a background thread.
    """

    # ---------------------------------------------------------
    # Step 1: Parse the incoming sample information
    # ---------------------------------------------------------

    try:

        # Convert the JSON string received through
        # the form into a Python dictionary.
        clientAnswer = json.loads(
            clientDataset
        )

    except Exception as e:

        # Reject requests containing invalid JSON.
        raise HTTPException(
            status_code=400,
            detail=f"Invalid JSON in clientDataset: {e}"
        )

    # ---------------------------------------------------------
    # Step 2: Register the sample and save its photograph
    # ---------------------------------------------------------

    # Call the backend function responsible for:
    # - Generating the sample label.
    # - Registering the sample in the database.
    # - Saving the uploaded image.
    result = dataBaseFill(
        clientAnswer=clientAnswer,
        action=action,
        file=file,
        dbFile=databaseLocation
    )

    # Verify that sample registration succeeded.
    if not result.get("success"):

        raise HTTPException(
            status_code=500,
            detail=result.get(
                "message",
                "Unknown error"
            )
        )

    # Retrieve the registered sample identifier.
    sampleID = result.get("SampleID")

    # Retrieve the stored image location.
    imagePath = result.get("path")

    # Retrieve the generated sample label.
    label = result.get("label")

    # ---------------------------------------------------------
    # Step 3: Create a raw TFRecord snapshot
    # ---------------------------------------------------------

    try:

        # Initialize the TFRecord utility using the
        # project's configured TFRecord directory.
        tfRecorder = TFRecorder(
            tfrecordDir=Path(
                dbFile=databaseLocation
            ).loadPath("tfrecord")
        )

        # -----------------------------------------------------
        # Step 3.1: Retrieve the reference PSD
        # -----------------------------------------------------

        # Initialize database access.
        db = Database(databaseLocation)

        # Open the database connection.
        db.openConnection()

        # Retrieve the six reference grain-size fractions
        # associated with the registered sample.
        #
        # The query links the Sample table to MaterialType
        # using the MaterialTypeID foreign key.
        materialInfo = db.fetchInfo(
            """
            SELECT
                MT.mm0063,
                MT.mm0125,
                MT.mm0250,
                MT.mm0400,
                MT.mm0500,
                MT.mm1000

            FROM Sample S

            INNER JOIN MaterialType MT
                ON MT.MaterialTypeID = S.MaterialTypeID

            WHERE S.SampleID = ?
            """,
            (sampleID,)
        )

        # Close the database connection.
        db.closeConnection()

        # Verify that reference material information exists.
        if not materialInfo:

            raise ValueError(
                f"No MaterialType found for SampleID={sampleID}"
            )

        # Construct the reference PSD vector.
        #
        # The values follow the grain-size ordering:
        #
        # 0.063 mm
        # 0.125 mm
        # 0.250 mm
        # 0.400 mm
        # 0.500 mm
        # 1.000 mm
        materialType = [
            float(materialInfo[0]["mm0063"]),
            float(materialInfo[0]["mm0125"]),
            float(materialInfo[0]["mm0250"]),
            float(materialInfo[0]["mm0400"]),
            float(materialInfo[0]["mm0500"]),
            float(materialInfo[0]["mm1000"])
        ]

        # -----------------------------------------------------
        # Step 3.2: Serialize the original photograph
        # -----------------------------------------------------

        # Create a serialized TFRecord containing:
        #
        # - The original image.
        # - The sample label.
        # - The reference PSD vector.
        #
        # TFRecorder.createTFRecord() reads and normalizes
        # the image before serialization.
        record = tfRecorder.createTFRecord(
            fileName=imagePath,
            label=label,
            materialType=materialType
        )

        # -----------------------------------------------------
        # Step 3.3: Determine the TFRecord destination
        # -----------------------------------------------------

        # Generate the TFRecord filename.
        tfFileName = addDataType(
            label,
            "tfrec"
        )

        # Retrieve the TFRecord storage directory.
        tfDir = Path(
            dbFile=databaseLocation
        ).loadPath("tfrecord")

        # -----------------------------------------------------
        # Step 3.4: Save the raw TFRecord
        # -----------------------------------------------------

        # Write the serialized image and reference PSD
        # to the specified TFRecord file.
        tfRecorder.saveTFRecord(
            fileName=tfFileName,
            filePath=tfDir,
            TFRecord=record
        )

        # -----------------------------------------------------
        # Step 3.5: Register the TFRecord in the database
        # -----------------------------------------------------

        # Initialize database access.
        db = Database(databaseLocation)

        # Open the database connection.
        db.openConnection()

        # Insert the raw TFRecord information.
        #
        # The record contains its label and
        # complete filesystem path.
        tfRecordingID, _ = db.insertItemsTable(
            query="""
                INSERT INTO TFRecording
                (Label, FilePath)
                VALUES (?, ?)
            """,
            values=(
                label,
                os.path.join(
                    tfDir,
                    tfFileName
                )
            )
        )

        # -----------------------------------------------------
        # Step 3.6: Link the sample and TFRecord
        # -----------------------------------------------------

        # Update the Sample table with the identifier
        # of the newly created raw TFRecord.
        #
        # This establishes the relationship between
        # the experimental sample and its serialized image.
        db.updateItem(
            updateStatement="""
                UPDATE Sample
                SET TFRecordingID = ?
                WHERE SampleID = ?
            """,
            Values=(
                tfRecordingID,
                sampleID
            )
        )

        # Close the database connection.
        db.closeConnection()

    except Exception as e:

        # Report errors encountered during raw TFRecord
        # creation or database registration.
        #
        # NOTE:
        # The current implementation continues execution
        # after reporting this error.
        print(
            f"[RAW TFRecord ERROR] {e}"
        )

    # ---------------------------------------------------------
    # Step 4: Initiate background preprocessing
    # ---------------------------------------------------------

    # Start the image preprocessing pipeline.
    #
    # This includes tiling and subsequent augmentation
    # according to the PreprocessingImages implementation.
    #
    # The function starts a background thread and
    # returns without waiting for processing to finish.
    PreprocessingImages(
        clientAnswer={
            "SampleID": sampleID
        },
        dbFile=databaseLocation
    )

    # ---------------------------------------------------------
    # Step 5: Return the sample registration result
    # ---------------------------------------------------------

    # Return the original registration result.
    return result


# ================================================================
# SAMPLE LOOKUP BY CAPTURE TIME
# ================================================================

@app.get("/sample/by-capture-time")
def get_sample_by_capture_time(captureTime: str):
    """
    Check whether a sample exists with the specified capture time.

    HTTP Method:
        GET

    Endpoint:
        /sample/by-capture-time

    Args:
        captureTime (str):
            Date and time associated with image acquisition.

    Returns:
        dict:
            If a matching sample exists:
            - exists: True
            - data: First matching sample record.

            Otherwise:
            - exists: False

    Note:
        The current SQL query uses string interpolation
        rather than parameterized query arguments.

        This should be reviewed because captureTime
        originates from an HTTP request.
    """

    # Initialize access to the Sample table.
    db = SampleTable(
        databaseLocation
    )

    # Replace the separator used in ISO-style timestamps
    # with a space.
    #
    # Example:
    # 2026-12-10T10:30:00
    # becomes:
    # 2026-12-10 10:30:00
    captureTime = captureTime.replace(
        "T",
        " "
    )

    # Open the database connection.
    db.openConnection()

    # Search for samples with the specified capture time.
    #
    # NOTE:
    # The original implementation directly interpolates
    # captureTime into the SQL statement.
    result = db.fetchInfo(
        statement=(
            f"SELECT * FROM Sample "
            f"WHERE CaptureTime = '{captureTime}'"
        )
    )

    # Close the database connection.
    db.closeConnection()

    # Return the first matching sample if one exists.
    if result:

        return {
            "exists": True,
            "data": result[0]
        }

    # Indicate that no matching sample was found.
    return {
        "exists": False
    }


# ================================================================
# CNN TRAINING
# ================================================================

class TrainingRequest(BaseModel):
    """
    Pydantic model defining the CNN training configuration.

    Attributes:
        ModelName (str):
            Name of the CNN architecture to train.

        DatasetID (int):
            Identifier of the selected experimental dataset.

        TrainingPercentage (int):
            Percentage of data assigned to training.

        ValidationPercentage (int):
            Percentage of data assigned to validation.

        LearningRate (float):
            Requested optimizer learning rate.

        BatchSize (int):
            Number of training examples per batch.

        Epochs (int):
            Maximum number of training epochs.
    """

    ModelName: str
    DatasetID: int
    TrainingPercentage: int
    ValidationPercentage: int
    LearningRate: float
    BatchSize: int
    Epochs: int


@app.post("/train")
def handleTraining(request: TrainingRequest):
    """
    Initiate training of a selected CNN architecture.

    HTTP Method:
        POST

    Endpoint:
        /train

    The endpoint receives a training configuration,
    converts it into the dictionary expected by trainModel(),
    and starts the training procedure.

    Args:
        request (TrainingRequest):
            Validated CNN training configuration.

    Returns:
        dict:
            Dictionary containing:
            - success: Training operation status.
            - results: Information returned by trainModel().

    Raises:
        HTTPException:
            Status code 500 if training raises an exception.

    Note:
        The training procedure is executed directly
        within the request handler.

        Dataset preparation, checkpointing, and experiment
        registration are handled by trainModel().
    """

    try:

        # -----------------------------------------------------
        # Step 1: Prepare the training configuration
        # -----------------------------------------------------

        # Convert the validated request into the dictionary
        # expected by the model training function.
        clientAnswer = {
            "ModelName": request.ModelName,
            "DatasetID": request.DatasetID,
            "TrainingPercentage": request.TrainingPercentage,
            "ValidationPercentage": request.ValidationPercentage,
            "LearningRate": request.LearningRate,
            "BatchSize": request.BatchSize,
            "Epochs": request.Epochs
        }

        # -----------------------------------------------------
        # Step 2: Train the selected CNN
        # -----------------------------------------------------

        # Execute the training pipeline.
        #
        # The training function is responsible for:
        # - Creating the selected architecture.
        # - Preparing the training and validation datasets.
        # - Compiling and training the model.
        # - Saving model checkpoints.
        # - Registering experiment information.
        results = trainModel(
            clientAnswer=clientAnswer,
            dbFile=databaseLocation
        )

        # -----------------------------------------------------
        # Step 3: Return the training result
        # -----------------------------------------------------

        return {
            "success": True,
            "results": results
        }

    except Exception as e:

        # Report training errors through an HTTP response.
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# ================================================================
# TRAINING DATASET INFORMATION
# ================================================================

@app.get("/training/datasets")
def getTrainingDatasets():
    """
    Retrieve datasets available for CNN training.

    HTTP Method:
        GET

    Endpoint:
        /training/datasets

    Returns:
        list:
            Collection of dataset records containing:
            - DatasetID.
            - ProjectName.
            - MaterialType.
            - Created.

    Note:
        Results are ordered by creation date,
        with the most recent records first.
    """

    # Initialize database access.
    db = Database(
        databaseLocation
    )

    # Open the database connection.
    db.openConnection()

    # Retrieve available experimental datasets.
    results = db.fetchInfo(
        """
        SELECT
            DatasetID,
            ProjectName,
            MaterialType,
            Created

        FROM Dataset

        ORDER BY Created DESC
        """
    )

    # Close the database connection.
    db.closeConnection()

    # Return the available datasets.
    return results


# ================================================================
# TRAINED MODEL INFORMATION
# ================================================================

@app.get("/training/trained-models")
def getTrainedModels():
    """
    Retrieve registered CNN model versions and training metrics.

    HTTP Method:
        GET

    Endpoint:
        /training/trained-models

    Returns:
        list:
            Collection of model records containing:
            - ModelName.
            - ModelVersion.
            - TrainingStatus.
            - MSE.
            - r2.
            - loss.
            - CreatedAt.

    Note:
        The metrics returned are those stored in ModelMetric.

        Their interpretation depends on how the training
        pipeline calculates and registers them.
    """

    # Initialize database access.
    db = Database(
        databaseLocation
    )

    # Open the database connection.
    db.openConnection()

    try:

        # Retrieve model versions and their associated metrics.
        #
        # Join ModelVersion with:
        # - Model, for architecture information.
        # - ModelMetric, for stored training metrics.
        #
        # Order the results from newest to oldest.
        return db.fetchInfo(
            """
            SELECT
                M.ModelName,
                MV.ModelVersion,
                M.TrainingStatus,
                MM.MSE,
                MM.r2,
                MM.loss,
                MV.CreatedAt

            FROM ModelVersion MV

            INNER JOIN Model M
                ON M.ModelID = MV.ModelID

            INNER JOIN ModelMetric MM
                ON MM.ModelMetricID = MV.ModelMetricID

            ORDER BY MV.CreatedAt DESC
            """
        )

    finally:

        # Ensure the database connection is closed.
        db.closeConnection()


# ================================================================
# AVAILABLE MODELS FOR PREDICTION
# ================================================================

@app.get("/prediction/models")
def getPredictionModels():
    """
    Retrieve CNN architectures with registered model versions.

    HTTP Method:
        GET

    Endpoint:
        /prediction/models

    Returns:
        list:
            Collection of distinct model names available
            in the ModelVersion table.

    Note:
        The query verifies that a model version exists
        in the database.

        It does not independently verify whether the
        corresponding saved weights file is accessible.
    """

    # Initialize database access.
    db = Database(
        databaseLocation
    )

    # Open the database connection.
    db.openConnection()

    try:

        # Retrieve distinct model names associated
        # with at least one registered model version.
        return db.fetchInfo(
            """
            SELECT DISTINCT
                M.ModelName

            FROM Model M

            INNER JOIN ModelVersion MV
                ON MV.ModelID = M.ModelID

            ORDER BY M.ModelName
            """
        )

    finally:

        # Close the database connection.
        db.closeConnection()


# ================================================================
# AVAILABLE VERSIONS OF A SELECTED MODEL
# ================================================================

@app.get("/prediction/versions/{modelName}")
def getPredictionVersions(modelName: str):
    """
    Retrieve registered versions of a selected CNN architecture.

    HTTP Method:
        GET

    Endpoint:
        /prediction/versions/{modelName}

    Args:
        modelName (str):
            Name of the CNN architecture.

    Returns:
        list:
            Collection of registered model versions containing:
            - ModelVersion.
            - CreatedAt.
            - MSE.
            - r2.
            - loss.

    Note:
        Results are ordered by model version,
        from highest to lowest.
    """

    # Initialize database access.
    db = Database(
        databaseLocation
    )

    # Open the database connection.
    db.openConnection()

    try:

        # Retrieve versions associated with the
        # requested CNN architecture.
        #
        # The query joins:
        # - ModelVersion.
        # - Model.
        # - ModelMetric.
        return db.fetchInfo(
            """
            SELECT
                MV.ModelVersion,
                MV.CreatedAt,
                MM.MSE,
                MM.r2,
                MM.loss

            FROM ModelVersion MV

            INNER JOIN Model M
                ON M.ModelID = MV.ModelID

            INNER JOIN ModelMetric MM
                ON MM.ModelMetricID = MV.ModelMetricID

            WHERE M.ModelName = ?

            ORDER BY MV.ModelVersion DESC
            """,
            (modelName,)
        )

    finally:

        # Close the database connection.
        db.closeConnection()


# ================================================================
# PSD PREDICTION ENDPOINT
# ================================================================

@app.post("/prediction/run")
async def runPrediction(
    image: UploadFile = File(...),
    model: str = Form(...),
    version: int = Form(...)
):
    """
    Generate a PSD prediction using a previously trained CNN.

    HTTP Method:
        POST

    Endpoint:
        /prediction/run

    The prediction procedure consists of four main stages:

    1. Image storage:
       Saves the uploaded image to a temporary directory.

    2. Model identification:
       Retrieves the saved model weights and associated
       material type from the database.

    3. Model configuration:
       Determines the number of output values according
       to the material category.

    4. PSD prediction:
       Loads the trained CNN, preprocesses the image,
       and generates the predicted grain-size fractions.

    Args:
        image (UploadFile):
            Soil photograph submitted for prediction.

        model (str):
            Name of the CNN architecture to use.

        version (int):
            Version number of the trained model.

    Returns:
        dict:
            Dictionary containing:
            - success: Prediction operation status.
            - fractions: Predicted PSD values.

    Raises:
        HTTPException:
            Status code 404 if the requested model
            version cannot be found.

    Note:
        The prediction function currently assumes
        six output grain-size fractions.

        The endpoint does not remove temporary image
        files after prediction.

        Model preprocessing and tile aggregation are
        performed inside prediction().
    """

    # ---------------------------------------------------------
    # Step 1: Prepare temporary image storage
    # ---------------------------------------------------------

    # Construct the directory used for storing images
    # uploaded for prediction.
    tempDir = os.path.join(
        BASE_DIR,
        "temp_predictions"
    )

    # Create the directory if it does not exist.
    os.makedirs(
        tempDir,
        exist_ok=True
    )

    # Construct the complete path for the uploaded image.
    imagePath = os.path.join(
        tempDir,
        image.filename
    )

    # ---------------------------------------------------------
    # Step 2: Save the uploaded image
    # ---------------------------------------------------------

    # Open the destination file in binary write mode.
    with open(imagePath, "wb") as buffer:

        # Read the uploaded image asynchronously
        # and write its contents to disk.
        buffer.write(
            await image.read()
        )

    # ---------------------------------------------------------
    # Step 3: Retrieve model information
    # ---------------------------------------------------------

    # Initialize database access.
    db = Database(
        databaseLocation
    )

    # Open the database connection.
    db.openConnection()

    try:

        # Retrieve the saved model weights path and
        # material type associated with the requested
        # model architecture and version.
        #
        # Database relationships:
        #
        # Model:
        # Identifies the CNN architecture.
        #
        # ModelVersion:
        # Identifies the selected trained version.
        #
        # ModelWeights:
        # Stores the location of the saved weights.
        #
        # DatasetSplit:
        # Associates the model version with its dataset.
        #
        # Dataset:
        # Provides the material category.
        modelInfo = db.fetchInfo(
            """
            SELECT
                MW.ModelWeightsPath,
                D.MaterialType

            FROM Model M

            INNER JOIN ModelVersion MV
                ON MV.ModelID = M.ModelID

            INNER JOIN ModelWeights MW
                ON MW.ModelWeightsID = MV.ModelWeightsID

            INNER JOIN DatasetSplit DS
                ON DS.ModelVersionID = MV.ModelVersionID

            INNER JOIN Dataset D
                ON D.DatasetID = DS.DatasetID

            WHERE
                M.ModelName = ?
                AND MV.ModelVersion = ?

            LIMIT 1
            """,
            (model, version)
        )

    finally:

        # Close the database connection.
        db.closeConnection()

    # ---------------------------------------------------------
    # Step 4: Validate the selected model version
    # ---------------------------------------------------------

    # Verify that the requested model version
    # was found in the database.
    if not modelInfo:

        raise HTTPException(
            status_code=404,
            detail=(
                f"Model '{model}' "
                f"version {version} not found."
            )
        )

    # ---------------------------------------------------------
    # Step 5: Retrieve model configuration
    # ---------------------------------------------------------

    # Retrieve the filesystem path containing
    # the trained model weights.
    modelPath = modelInfo[0][
        "ModelWeightsPath"
    ]

    # Retrieve the material category associated
    # with the selected model version.
    materialType = modelInfo[0][
        "MaterialType"
    ]

    # Determine the number of CNN output neurons
    # according to the selected material category.
    #
    # The getNumClasses() function currently defines:
    #
    # sand -> 6 output values
    # kies -> 5 output values
    # mix  -> 11 output values
    #
    # This configuration must match the architecture
    # used when the model weights were saved.
    numClasses = getNumClasses(
        materialType=materialType
    )

    # ---------------------------------------------------------
    # Step 6: Generate the PSD prediction
    # ---------------------------------------------------------

    # Call the prediction pipeline.
    #
    # The function:
    # - Reconstructs the selected CNN architecture.
    # - Loads its saved weights.
    # - Reads and preprocesses the uploaded image.
    # - Extracts overlapping image tiles.
    # - Generates tile-level predictions.
    # - Aggregates the predictions.
    # - Returns the estimated grain-size fractions.
    results = prediction(
        imagePath=imagePath,
        modelName=model,
        modelWeightsPath=modelPath,
        numClasses=numClasses
    )

    # ---------------------------------------------------------
    # Step 7: Return the predicted PSD
    # ---------------------------------------------------------

    # Return the prediction results to the frontend.
    return {
        "success": True,
        "fractions": results
    }