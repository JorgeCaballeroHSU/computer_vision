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


# defines the variable app that will be used to call functions. Backend application object
app=FastAPI()

# gets the base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# defines the location of the database
databaseLocation=os.path.join(BASE_DIR,'database/database.db')

# calls index.html
@app.get("/")
def loadPage():
    return FileResponse(os.path.join(BASE_DIR, "templates", "index.html"))

# calls annotation.html
@app.get("/annotation")
def annotation():
    return FileResponse(os.path.join(BASE_DIR, "templates", "annotation.html"))

# calls training.html
@app.get("/training")
def annotation():
    return FileResponse(os.path.join(BASE_DIR, "templates", "training.html"))

app.mount("/static", StaticFiles(directory="static", html=True), name="static")

# calls prediction.html
@app.get("/prediction")
def annotation():
    return FileResponse(os.path.join(BASE_DIR, "templates", "prediction.html"))

app.mount("/static", StaticFiles(directory="static", html=True), name="static")



# windows-formatted address to store the pictures
windowsAddress=r'C:\Users\Admin\OneDrive - Helmut-Schmidt-Universität\Dokumente\Computer Vision Project\01 Pictures'

# object to change the path formatting from windows to linux and viseversa
pathFormat=ChangePath()

# creates the database schema of the application
schemaCreation=Schema(dbFile=databaseLocation) 


####### GETS THE PCITURES FROM CLIENT #######
# gets the pictures from the frontend and saves them in a folder
@app.post("/upload-image")
def handleImage(file: UploadFile = File(...)):

    # opens try block to catch errors
    try:

        # opens the file and saves it in the indicated location
        with open(pathFormat.changePathWindowsToWsl(path=windowsAddress)+"/"+file.filename, "wb") as buffer:
            while contents := file.file.read(1024 * 1024):
                buffer.write(contents)

    # catches exceptions and raises an HTTPException with status code 500 and a detail message
    except Exception:
        raise HTTPException(status_code=500, detail="Error uploading the file")
    
    finally:
        file.file.close()

    # restuns a success message if the file is uploaded successfully
    return {"message": "File uploaded successfully"}


#### DATASET TABLE########
# defines the input format for most of the tables
class TableRequest(BaseModel):
    clientDataset: Optional[dict]
    action: str='add'


# writes, updates, and deletes a item of the Dataset table
@app.post("/dataset")
def handleDataset(request:TableRequest):

    # checks if the client is actually sending data
    if request.clientDataset is None:
        raise HTTPException(status_code=400, detail="clientDataset is required")

    # creates an instance of the table Dataset
    table=DatasetTable(dbFile=databaseLocation)

    # opens connection to table
    table.openConnection()

    # executes the function
    results=Dataset(clientDataset=request.clientDataset, table=table,action=request.action)

    # closes connection
    table.closeConnection()

    # returns results
    return {
        'success': results[0],
        'data': results[1],
        'lastID': results[2]
    }

# gets a list of items in the table dataset
@app.get("/dataset/latest")
def getDataset():

    # creates an instance of the table Dataset
    table=DatasetTable(dbFile=databaseLocation)

    # opens conection to table
    table.openConnection()

    # fetches table Dataset
    results=table.fetchDataset()

    # closes connection to table
    table.closeConnection()

    # returns results. For now, the last result.
    return results[-1] if results else None


################## CAMERA INFO ################
# writes, updates, and deletes an item of the CameraInfo table
@app.post("/camera-info")
def handleCameraInfo(request: TableRequest):

    # checks if the client is actually sending data
    if request.clientDataset is None:
        raise HTTPException(status_code=400, detail="CameraInfo is required")
       
    # creates an instance of the table CameraInfo
    table = CameraInfoTable(dbFile=databaseLocation)

    # opens connection to table
    table.openConnection()

    # executes the function
    results = CameraInfo(clientDataset=request.clientDataset, table=table, action=request.action)
    
    # closes connection
    table.closeConnection()

    # returns results
    return {
        'success': results[0],
        'data': results[1],
        'lastID': results[2]
    }

# gets list of items in the CameraInfo table
@app.get("/camera-info/latest")
def getCameraInfo():

    # creates an instance of the table CameraInfo
    table = CameraInfoTable(dbFile=databaseLocation)

    # opens conection to table
    table.openConnection()

    # fetches table CameraInfo
    results=table.fetchCameraInfo()

    # closes connection to table
    table.closeConnection()

    # returns results. For now, the last result.
    return results[-1] if results else None


############## MATERIAL TYPE#########################
# writes, updates, and deletes an item of the MaterialType table
@app.post("/material-type")
def handleMaterialType(request: TableRequest):

    
    if request.clientDataset is None:
        raise HTTPException(status_code=400, detail="MaterialType is required")

    # creates an instance of the table MaterialType
    table = MaterialTypeTable(dbFile=databaseLocation)

    # opens connection to table
    table.openConnection()

    # gets the results from the table
    results = MaterialType(
        clientDataset=request.clientDataset,
        table=table,
        action=request.action
    )

    # closes connection to the table
    table.closeConnection()

    #returns results
    return {
        'success': results[0],
        'data': results[1],
        'lastID': results[2]
    }


# gets list of items in the MaterialType table
@app.get("/material-type/latest")
def handleMaterialType():

    # creates an instance of the table MaterialType
    table = MaterialTypeTable(dbFile=databaseLocation)

    # opens connection to table
    table.openConnection()

    # gets the database
    results = table.fetchMaterialType()

    # closes connection to the table
    table.closeConnection()

    # returns results
    return results[-1] if results else None


####### SAMPLE #######

# writes, updates, and deletes an item of the Sample table
@app.post("/sample")
def handleSample(
    clientDataset: str = Form(...),   # comes as string
    action: str = Form(...),
    file: UploadFile = File(...)
):
    try:
        # Convert JSON string → dict
        clientAnswer = json.loads(clientDataset)

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid JSON in clientDataset: {e}"
        )

    # Call backend
    result = dataBaseFill(
        clientAnswer=clientAnswer,
        action=action,
        file=file,
        dbFile=databaseLocation
    )

    
    if not result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=result.get("message", "Unknown error")
            )

    sampleID = result.get("SampleID")
    imagePath = result.get("path")
    label = result.get("label")

    
# ----------------------------------------
    # ✅ 3. CREATE RAW TFRecord SNAPSHOT (NEW!)
    # ----------------------------------------

    try:
        tfRecorder = TFRecorder(
            tfrecordDir=Path(dbFile=databaseLocation).loadPath("tfrecord")
        )

        #----------------------------------------
        # Load PSD target from MaterialType table
        # ----------------------------------------

        db = Database(databaseLocation)
        db.openConnection()

        materialInfo = db.fetchInfo(
            """SELECT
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

        db.closeConnection()

        if not materialInfo:
            raise ValueError(f"No MaterialType found for SampleID={sampleID}")
        
        materialType = [ float(materialInfo[0]["mm0063"]), float(materialInfo[0]["mm0125"]),float(materialInfo[0]["mm0250"]), float(materialInfo[0]["mm0400"]),
                        float(materialInfo[0]["mm0500"]), float(materialInfo[0]["mm1000"])]

        # ✅ create TFRecord from RAW image
        record = tfRecorder.createTFRecord(fileName=imagePath, label=label, materialType=materialType)

        tfFileName = addDataType(label, "tfrec")
        tfDir = Path(dbFile=databaseLocation).loadPath("tfrecord")

        tfRecorder.saveTFRecord(fileName=tfFileName, filePath=tfDir, TFRecord=record)

        # ✅ insert RAW TFRecording
        db = Database(databaseLocation)
        db.openConnection()

        # Insert raw TFRecord
        tfRecordingID, _ = db.insertItemsTable(
            query="""
                INSERT INTO TFRecording
                (Label, FilePath)
                VALUES (?, ?)
            """,
            values=(
                label,
                os.path.join(tfDir, tfFileName)
            )
        )

        # Link Sample -> TFRecording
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
        db.closeConnection()


    except Exception as e:
        print(f"[RAW TFRecord ERROR] {e}")

    # ----------------------------------------
    # ✅ 4. TRIGGER PREPROCESSING (BACKGROUND)
    # ----------------------------------------

    PreprocessingImages(
        clientAnswer={"SampleID": sampleID},
        dbFile=databaseLocation
    )

    # ----------------------------------------
    # ✅ 5. RETURN
    # ----------------------------------------
    return result

@app.get("/sample/by-capture-time")
def get_sample_by_capture_time(captureTime: str):
    db = SampleTable(databaseLocation)

    captureTime = captureTime.replace("T", " ")

    db.openConnection()
    result = db.fetchInfo(
        statement=f"SELECT * FROM Sample WHERE CaptureTime = '{captureTime}'")
    db.closeConnection()

    if result:
        return {"exists": True, "data": result[0]}
    
    return {"exists": False}


####################################################
##################### TRAINING #####################
####################################################

class TrainingRequest(BaseModel):
    ModelName: str
    DatasetID: int
    TrainingPercentage: int
    ValidationPercentage: int
    LearningRate: float
    BatchSize: int
    Epochs: int

@app.post("/train")
def handleTraining(request: TrainingRequest):

    try:

        clientAnswer = {
            "ModelName": request.ModelName,
            "DatasetID": request.DatasetID,
            "TrainingPercentage": request.TrainingPercentage,
            "ValidationPercentage": request.ValidationPercentage,
            "LearningRate": request.LearningRate,
            "BatchSize": request.BatchSize,
            "Epochs": request.Epochs
        }

        results = trainModel(
            clientAnswer=clientAnswer,
            dbFile=databaseLocation
        )

        return {
            "success": True,
            "results": results
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
    
@app.get("/training/datasets")
def getTrainingDatasets():

    db = Database(databaseLocation)

    db.openConnection()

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

    db.closeConnection()

    return results
    
@app.get("/training/trained-models")
def getTrainedModels():

    db = Database(databaseLocation)
    db.openConnection()

    try:

        return db.fetchInfo("""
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
        """)

    finally:
        db.closeConnection()

@app.get("/prediction/models")
def getPredictionModels():

    db = Database(databaseLocation)

    db.openConnection()

    try:

        return db.fetchInfo(
            """
            SELECT DISTINCT
                M.ModelName

            FROM Model M

            INNER JOIN ModelVersion MV
                ON MV.ModelID=M.ModelID

            ORDER BY M.ModelName
            """
        )

    finally:

        db.closeConnection()

@app.get("/prediction/versions/{modelName}")
def getPredictionVersions(modelName:str):

    db = Database(databaseLocation)

    db.openConnection()

    try:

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
                ON M.ModelID=MV.ModelID

            INNER JOIN ModelMetric MM
                ON MM.ModelMetricID=MV.ModelMetricID

            WHERE M.ModelName=?

            ORDER BY MV.ModelVersion DESC
            """,
            (modelName,)
        )

    finally:

        db.closeConnection()

@app.post("/prediction/run")
async def runPrediction(

    image: UploadFile = File(...),
    model: str = Form(...),
    version: int = Form(...)

):

    # ----------------------------------
    # SAVE TEMP IMAGE
    # ----------------------------------

    tempDir = os.path.join(
        BASE_DIR,
        "temp_predictions"
    )

    os.makedirs(
        tempDir,
        exist_ok=True
    )

    imagePath = os.path.join(
        tempDir,
        image.filename
    )

    with open(imagePath, "wb") as buffer:

        buffer.write(
            await image.read()
        )

    # ----------------------------------
    # GET MODEL INFO
    # ----------------------------------

    db = Database(databaseLocation)

    db.openConnection()

    try:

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
            AND
                MV.ModelVersion = ?

            LIMIT 1
            """,
            (
                model,
                version
            )
        )

    finally:

        db.closeConnection()

    if not modelInfo:

        raise HTTPException(
            status_code=404,
            detail=(
                f"Model '{model}' "
                f"version {version} not found."
            )
        )

    modelPath = modelInfo[0]["ModelWeightsPath"]

    materialType = modelInfo[0]["MaterialType"]

    numClasses = getNumClasses( materialType=materialType )

    # ----------------------------------
    # RUN PREDICTION
    # ----------------------------------

    results = prediction(imagePath=imagePath, modelName=model, modelWeightsPath=modelPath, numClasses=numClasses )

    return {"success": True, "fractions": results}

