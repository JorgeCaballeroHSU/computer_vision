# defines the function prediction that provides a prediction according to the image provided
# app/prediction.py

import os
import numpy as np
import tensorflow as tf

from PIL import Image


from app.Preprocessing.Tailing import Tailing
from app.CNN.Models import loadModel

def preprocessImage(
    imagePath:str
):

    image = tf.io.read_file(
        imagePath
    )

    image = tf.image.decode_jpeg(
        image,
        channels=3
    )

    image = tf.cast(
        image,
        tf.float32
    ) / 255.0

    tailing = Tailing(
        size=512,
        stride=206
    )

    tiles = tailing.tailing(
        image=image
    )

    return tiles


def prediction(
    imagePath: str,
    modelName: str,
    modelWeightsPath: str,
    numClasses: int
):
    """
    Predict PSD fractions from an image.
    """

    model = loadModel(
        modelName=modelName,
        modelWeightsPath=modelWeightsPath,
        numClasses=numClasses
    )

    tiles = preprocessImage(
        imagePath=imagePath
    )

    tilePredictions = model.predict(
        tiles,
        verbose=0
    )

    # Average all tile predictions
    prediction = np.mean(
        tilePredictions,
        axis=0
    )

    # Prevent negative values
    prediction = np.maximum(
        prediction,
        0
    )

    # Normalize to 100 %
    total = prediction.sum()

    if total > 0:

        prediction = (
            prediction / total
        ) * 100

    return {
        "0.063": float(prediction[0]),
        "0.125": float(prediction[1]),
        "0.250": float(prediction[2]),
        "0.400": float(prediction[3]),
        "0.500": float(prediction[4]),
        "1.000": float(prediction[5])
    }
