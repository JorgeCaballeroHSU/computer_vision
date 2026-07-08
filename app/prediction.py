# defines the function prediction that provides a prediction according to the image provided
# app/prediction.py

import os
import numpy as np
import tensorflow as tf

from PIL import Image

from app.Database.Database import Database
from app.


def prediction(
    imagePath: str,
    modelName: str,
    modelVersion: int,
    dbFile: str
):
    """
    Predict PSD fractions from image.
    """

    model = loadModel(
        modelName=modelName,
        modelVersion=modelVersion,
        dbFile=dbFile
    )

    image = preprocessImage(
        imagePath=imagePath
    )

    result = model.predict(
        image,
        verbose=0
    )

    result = result.squeeze()

    result = np.maximum(
        result,
        0
    )

    result = (
        result /
        result.sum()
    ) * 100

    fractions = {

        "0.063": float(result[0]),
        "0.125": float(result[1]),
        "0.250": float(result[2]),
        "0.400": float(result[3]),
        "0.500": float(result[4]),
        "1.000": float(result[5])

    }

    return fractions