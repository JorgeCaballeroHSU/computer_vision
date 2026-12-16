"""Direct PSD inference with identical training/inference preprocessing.

JPEG -> RGB float32 [0,1] -> 512x512 overlapping tiles, stride 206 ->
architecture-specific preprocessing -> tile-level softmax predictions ->
equal-weight arithmetic mean -> percentages. U-Net is excluded.
"""
import numpy as np
import tensorflow as tf
from app.Preprocessing.Tailing import Tailing
from app.Preprocessing.PhotoInput import decode as decode_photo
from app.Preprocessing.ModelInput import preprocessForModel
from app.CNN.Models import loadModel

SAND_LABELS = ('0.063', '0.125', '0.250', '0.400', '0.500', '1.000')


def preprocessImage(imagePath: str, tileStride: int = 206) -> tf.Tensor:
    """Decode a JPEG and extract full-resolution RGB float32 tiles.

    Args:
        imagePath: Path to the experimental photograph.
    Returns:
        Tensor of shape (N,512,512,3) with pixel values in [0,1].
    """
    if not isinstance(imagePath, str) or not imagePath.strip():
        raise ValueError('imagePath is required')
    image = decode_photo(imagePath)
    shape = tf.shape(image)
    if int(shape[0]) < 512 or int(shape[1]) < 512:
        raise ValueError('Image must be at least 512x512')
    tiles = Tailing(size=512, stride=tileStride).tailing(image)
    tf.debugging.assert_rank(tiles, 4)
    tf.debugging.assert_equal(tf.shape(tiles)[1:], [512, 512, 3])
    if int(tf.shape(tiles)[0]) < 1:
        raise ValueError('No valid image tiles')
    return tiles


def prediction(imagePath: str, modelName: str, modelWeightsPath: str,
               numClasses: int, fractionLabels=None, tileStride: int = 206) -> dict[str, float]:
    """Predict a normalized PSD from overlapping image tiles.

    Args:
        imagePath: Source JPEG.
        modelName: Registered direct-regression CNN architecture.
        modelWeightsPath: Saved weight-only checkpoint.
        numClasses: Number of PSD fractions.
        fractionLabels: Ordered target labels; defaults to sand fractions.
    Returns:
        Grain-size percentages indexed by the supplied labels.

    The checkpoint must have been trained using the same ModelInput.py
    preprocessing and a softmax output. No clipping or renormalization is
    silently applied to invalid model predictions.
    """
    if modelName.strip().lower() == 'unet':
        raise ValueError('U-Net produces spatial maps, not PSD vectors')
    if type(numClasses) is not int or numClasses <= 0:
        raise ValueError('Invalid numClasses')
    labels = tuple(SAND_LABELS if fractionLabels is None else fractionLabels)
    if len(labels) != numClasses or len(set(labels)) != len(labels) or any(
        not isinstance(label, str) or not label.strip() for label in labels
    ):
        raise ValueError('Fraction labels must be unique and match numClasses')
    tiles = preprocessImage(imagePath, tileStride=tileStride)
    inputs = preprocessForModel(tiles, modelName)
    model = loadModel(modelName=modelName, modelWeightsPath=modelWeightsPath,
                      numClasses=numClasses)
    outputs = np.asarray(model.predict(inputs, verbose=0))
    if outputs.shape != (int(tf.shape(tiles)[0]), numClasses):
        raise ValueError('Expected one PSD vector per tile')
    if not np.all(np.isfinite(outputs)) or np.any(outputs < -1e-5):
        raise ValueError('Non-finite or negative model output')
    if not np.allclose(outputs.sum(axis=1), 1., atol=1e-5, rtol=1e-5):
        raise ValueError('Model outputs are not softmax distributions')
    mean = outputs.mean(axis=0)
    if not np.isclose(mean.sum(), 1., atol=1e-5):
        raise ValueError('Aggregated PSD does not sum to one')
    return {label: float(value * 100.) for label, value in zip(labels, mean)}
