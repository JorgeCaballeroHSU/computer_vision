# import required libraries
import ast

import keras
from datetime import datetime

from  app.Database.Tables.Tables import *
from app.CNN.Models import ModelFactory
import random


from app.Preprocessing.TFRecorder import TFRecorder
import tensorflow as tf
import os


def buildTrainingDataset(records: list, batchSize: int, shuffle: bool = True) -> tf.data.Dataset:

    """
    Converts sampled TFRecords into a TensorFlow dataset.
    """

    # Extracts file paths from the records
    filePaths = [record["FilePath"] for record in records]

    # Raises an error if no TFRecords are available
    if not filePaths:
        raise ValueError("No TFRecords available")

    tfRecorder = TFRecorder(
        tfrecordDir=os.path.dirname(filePaths[0])
    )

    dataset = tfRecorder.readMultipleTFRecords(
        fileNames=filePaths
    )

    # Keep only image and class label
    dataset = dataset.map(lambda image, label, materialType:(image, materialType))

    if shuffle:
        dataset = dataset.shuffle(
            buffer_size=len(filePaths)
        )

    dataset = dataset.batch(batchSize)

    dataset = dataset.prefetch(
        tf.data.AUTOTUNE
    )

    return dataset

def datasetSampling(clientAnswer: dict, dbFile: str) -> list[list, list]:
    """
    Splits dataset by preprocessing tile.

    Example:

    Training:
        tailing_00
        tailing_00_flippinghorizontal
        tailing_00_flippingvertical
        tailing_00_color

    Validation:
        tailing_01
        tailing_01_flippinghorizontal
        tailing_01_flippingvertical
        tailing_01_color

    This prevents augmentation leakage.
    """
    # Connects and opens the database connection
    db = Database(dbFile)
    db.openConnection()

    try:

        # gets the dataset ID from the client answer
        datasetID = clientAnswer["DatasetID"]

        # All preprocessing tiles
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
            (
                datasetID,
            )
        )

        if not preprocessingRecords:
            raise ValueError(
                f"No preprocessing records found for DatasetID={datasetID}"
            )


        groups = []

        for pre in preprocessingRecords:

            group = []

            # Base tile
            group.append({
                "Label": pre["Label"],
                "FilePath": pre["FilePath"]
            })

            # Associated augmentations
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

            for aug in augmentations:

                group.append({
                    "Method": aug["Method"],
                    "FilePath": aug["FilePath"]
                })

            groups.append({
                "PreprocessingID": pre["PreprocessingID"],
                "Label": pre["Label"],
                "Records": group
            })

        # Shuffle tile groups
        random.shuffle(groups)

        trainPercentage = clientAnswer["TrainingPercentage"]
        validationPercentage = clientAnswer["ValidationPercentage"]

        if trainPercentage + validationPercentage != 100:
            raise ValueError(
                "TrainingPercentage + ValidationPercentage must equal 100"
            )

        trainCount = int(
            len(groups) * trainPercentage / 100
        )

        trainingGroups = groups[:trainCount]
        validationGroups = groups[trainCount:]
        
        trainingSamples = [
            item
            for group in trainingGroups
            for item in group["Records"]
        ]
        
        validationSamples = [
            item
            for group in validationGroups
            for item in group["Records"]
        ]


        return {
            "trainingTiles": trainingGroups,
            "validationTiles": validationGroups,
            "trainingRecords": trainingSamples,
            "validationRecords": validationSamples
            }

    finally:
        db.closeConnection()

# trains the one architecture or version according the requirements of the user.
# by architecture is meant to be the type of model, for example ResNet, VGG, etc. and by version is meant an specific set of hyperparameters or combination
# of training-, testing-, and validation datasets.
# Trains only one architecture or version of an architecture at a time.
def trainModel(clientAnswer: dict, dbFile: str) -> dict | None:
    """Trains a model based on the client's answer and database file.
    args:
        clientAnswer (dict): A dictionary containing the client's answer.
        dbFile (str): The path to the database file.
    returns:
        dict: A dictionary containing the model's ID, version ID, version number, dataset ID, status, number of training tiles, and number of validation tiles.
    """

    # Connects and opens the database connection
    db = Database(dbFile)
    db.openConnection()

    # try block to ensure the database connection is closed after the operation
    try:

        # --------------------------------------------------
        # Check if model exists
        # --------------------------------------------------

        existingModel = db.fetchInfo(
            """
            SELECT ModelID
            FROM Model
            WHERE ModelName = ?
            """,
            (
                clientAnswer["ModelName"],
            )
        )

        if existingModel:

            modelID = existingModel[0]["ModelID"]

        else:

            print(
                "The model was not found in the database. "
                "A new model will be added."
            )

            modelID, _ = db.insertItemsTable(
                query="""
                    INSERT INTO Model
                    (
                        ModelName,
                        TrainingStatus,
                        CreatedAt
                    )
                    VALUES (?, ?, ?)
                """,
                values=(
                    clientAnswer["ModelName"],
                    "Training",
                    datetime.now().isoformat()
                )
            )
        
        # --------------------------------------------------
        # compare the hyperparameters of the last version of the model with the hyperparameters provided by the user
        #---------------------------------------------------        

        # gets the hyperparameters provided by the user      
        currentConfig = {
            "DatasetID": clientAnswer["DatasetID"],
            "LearningRate": clientAnswer["LearningRate"],
            "BatchSize": clientAnswer["BatchSize"],
            "Epochs": clientAnswer["Epochs"],
            "TrainingPercentage": clientAnswer["TrainingPercentage"],
            "ValidationPercentage": clientAnswer["ValidationPercentage"]
        }

        # fetch the hyperparameters of the latest version of the model from the database
        latestVersion = db.fetchInfo(
            """
            SELECT H.Hyperparameters,
                MV.ModelVersion,
                MV.ModelVersionID
            FROM ModelVersion MV
            INNER JOIN Hyperparameter H
                ON H.HyperparameterID = MV.HyperparameterID
            WHERE MV.ModelID = ?
            ORDER BY MV.ModelVersion DESC
            LIMIT 1
            """,
            (modelID,)
)
        sameConfiguration = False
        existingVersionID = None
        existingVersionNumber = None

        if latestVersion:

            existingVersionID = latestVersion[0]["ModelVersionID"]
            existingVersionNumber = latestVersion[0]["ModelVersion"]

            storedConfig = ast.literal_eval(
                latestVersion[0]["Hyperparameters"]
            )

            sameConfiguration = (storedConfig == currentConfig)

        # --------------------------------------------------
        # Determine next version for this model
        # --------------------------------------------------
        if sameConfiguration:

            print(
                "Same training configuration detected. "
                "Replacing existing model version."
            )

            newModelVersion = existingVersionNumber

        else:

            versionInfo = db.fetchInfo(
                """
                SELECT
                    MAX(ModelVersion) AS MaximumVersion
                FROM ModelVersion
                WHERE ModelID = ?
                """,
                (
                    modelID,
                )
            )

            newModelVersion = (
                versionInfo[0]["MaximumVersion"] + 1
                if versionInfo
                and versionInfo[0]["MaximumVersion"] is not None
                else 1
            )
   
        # --------------------------------------------------
        # Create model
        # --------------------------------------------------
        
        # gets MaterialTyp form the database according to the datasetID provided by the user       
        materialInfo = db.fetchInfo("""SELECT MaterialType FROM Dataset WHERE DatasetID = ?""", (clientAnswer["DatasetID"],))

        # gets the number of classes
        numClasses = getNumClasses(materialType=materialInfo[0]["MaterialType"])
        
        modelToBeTrained = ModelFactory.createModel(modelName=clientAnswer["ModelName"], numClasses=numClasses)
        
        # --------------------------------------------------
        # Sample dataset
        # --------------------------------------------------

        sampledDatasets = datasetSampling(
            clientAnswer=clientAnswer,
            dbFile=dbFile
        )

        # --------------------------------------------------
        # Build TensorFlow datasets
        # --------------------------------------------------

        trainDataset = buildTrainingDataset(
            records=sampledDatasets["trainingRecords"],
            batchSize=clientAnswer["BatchSize"]
        )

        validationDataset = buildTrainingDataset(
            records=sampledDatasets["validationRecords"],
            batchSize=clientAnswer["BatchSize"],
            shuffle=False
        )
        
        # --------------------------------------------------
        # Warm-up model
        # --------------------------------------------------

        for x, y in trainDataset.take(1):
            modelToBeTrained(x)
            print("Model initialized")
            break


        # --------------------------------------------------
        # Model checkpoint
        # --------------------------------------------------
        # Creates a directory to store the model weights if it doesn't exist
        modelDirectory = os.path.join(
            "/mnt/d/03. Models"
        )

        # Creates the directory if it doesn't exist
        os.makedirs(
            modelDirectory,
            exist_ok=True
        )
        
        # Creates the file path for the model weights
        filePath = os.path.join(
            modelDirectory,
            f"{clientAnswer['ModelName']}"
            f"_version_{newModelVersion}.weights.h5"
        )
        
        # Creates a ModelCheckpoint callback to save the best model weights based on validation loss
        checkPoint = keras.callbacks.ModelCheckpoint(
            filepath=filePath,
            monitor="val_loss",
            save_best_only=True,            
            save_weights_only=True,
            verbose=1
        )

        # --------------------------------------------------
        # Train model
        # --------------------------------------------------
        
        history = modelToBeTrained.fitModel(
            trainDataset=trainDataset,
            valDataset=validationDataset,
            epochs=clientAnswer["Epochs"],
            checkpoint=checkPoint )
        
        metricID, _ = db.insertItemsTable(
            query=""" INSERT INTO ModelMetric(MSE, r2, loss) VALUES (?, ?, ?)""",
            values=(history.history["mse"][-1],None,history.history["loss"][-1])
        )

        # --------------------------------------------------
        # Store ModelWeights
        # --------------------------------------------------
        modelWeightsID, _ = db.insertItemsTable(
            query="""
                INSERT INTO ModelWeights
                (
                    ModelWeightsPath
                )
                VALUES (?)
            """,
            values=(filePath,)
        )

        # --------------------------------------------------
        # Store Hyperparameters -Reuse existing Hyperparameters if possible
        # --------------------------------------------------
        
        # check if the hyperparameters already exist in the database
        existingHyperparameter = db.fetchInfo(
            """
            SELECT HyperparameterID
            FROM Hyperparameter
            WHERE Hyperparameters = ?
            """,
            (
                str(currentConfig),
            )
        )

        # if the hyperparameters already exist, reuse the existing HyperparameterID, otherwise insert a new record and get the new HyperparameterID
        if existingHyperparameter:

            hyperparameterID = (
                existingHyperparameter[0]
                ["HyperparameterID"]
            )

        else:

            hyperparameterID, _ = db.insertItemsTable(
                query="""
                    INSERT INTO Hyperparameter
                    (
                        Hyperparameters
                    )
                    VALUES (?)
                """,
                values=(
                    str(currentConfig),
                )
            )

        # --------------------------------------------------
        # Store Metrics
        # --------------------------------------------------      
        if sameConfiguration:

            modelVersionID = existingVersionID

            # remove previous dataset split
            db.executeStatement(
                """
                DELETE FROM DatasetSplit
                WHERE ModelVersionID = ?
                """,
                (modelVersionID,)
            )

            # update version metadata
            db.updateItem(
                updateStatement="""
                    UPDATE ModelVersion
                    SET
                        CreatedAt = ?,
                        ModelMetricID = ?,
                        HyperparameterID = ?,
                        ModelWeightsID = ?
                    WHERE ModelVersionID = ?
                """,
                Values=(
                    datetime.now().isoformat(),
                    metricID,
                    hyperparameterID,
                    modelWeightsID,
                    modelVersionID
                )
            )

        else:

            modelVersionID, _ = db.insertItemsTable(
                query="""
                    INSERT INTO ModelVersion
                    (
                        ModelID,
                        ModelVersion,
                        CreatedAt,
                        ModelMetricID,
                        HyperparameterID,
                        ModelWeightsID
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                values=(
                    modelID,
                    newModelVersion,
                    datetime.now().isoformat(),
                    metricID,
                    hyperparameterID,
                    modelWeightsID
                )
            )

        # --------------------------------------------------
        # Update model status
        # --------------------------------------------------

        db.updateItem(
            updateStatement="""
                UPDATE Model
                SET
                    TrainingStatus = ?,
                    CreatedAt = ?
                WHERE ModelID = ?
            """,
            Values=(
                "Finalized",
                datetime.now().isoformat(),
                modelID
            )
        )

        # --------------------------------------------------
        # Store DatasetSplit TRAIN
        # --------------------------------------------------

        for tile in sampledDatasets["trainingTiles"]:

            db.insertItemsTable(
                query="""
                    INSERT INTO DatasetSplit
                    (
                        ModelVersionID,
                        DatasetID,
                        PreprocessingID,
                        SplitType
                    )
                    VALUES (?, ?, ?, ?)
                """,
                values=(
                    modelVersionID,
                    clientAnswer["DatasetID"],
                    tile["PreprocessingID"],
                    "TRAIN"
                )
            )

        # --------------------------------------------------
        # Store DatasetSplit VALIDATION
        # --------------------------------------------------

        for tile in sampledDatasets["validationTiles"]:

            db.insertItemsTable(
                query="""
                    INSERT INTO DatasetSplit
                    (
                        ModelVersionID,
                        DatasetID,
                        PreprocessingID,
                        SplitType
                    )
                    VALUES (?, ?, ?, ?)
                """,
                values=(
                    modelVersionID,
                    clientAnswer["DatasetID"],
                    tile["PreprocessingID"],
                    "VALIDATION"
                )
            )

        # --------------------------------------------------
        # Result
        # --------------------------------------------------

        return {
            "ModelID": modelID,
            "ModelVersionID": modelVersionID,
            "ModelVersion": newModelVersion,
            "DatasetID": clientAnswer["DatasetID"],
            "Status": "Completed",
            "TrainingTiles": len(
                sampledDatasets["trainingTiles"]
            ),
            "ValidationTiles": len(
                sampledDatasets["validationTiles"]
            )
        }

    finally:

        db.closeConnection()


def getNumClasses(materialType: str) -> int:

    mapping = {
        "sand": 6,
        "kies": 5,
        "mix": 11
    }

    return mapping[materialType.lower()]


  
# defines the fuction to train several models
def trainSeveralModels(clientAnswer:list[dict])->list[dict]:

   # loops through the list of dictionaries to train the models in the list
   for answer in clientAnswer:

    # trains a model at the time
    results=trainModel(clientAnswer=answer)

    # returns last results
    return results

# defines the fuction to train all the models
def trainAllModels(clientAnswer:dict, dbFile:str)->None:

    # gets the name of all the available models
    modelNames=ModelTable(dbFile=dbFile).fetchInfo(statement="FROM Model SELECT ModelName")

    # loops through all the models available and execute the function train model
    for name in modelNames[0]:

        # adds the ModelName key to dictionary
        clientAnswer['ModelName']=name.get('ModelName') 

        # executes the function train model and get the results
        results=trainModel(clientAnswer=clientAnswer)
    
    # returns the last results
    return results
