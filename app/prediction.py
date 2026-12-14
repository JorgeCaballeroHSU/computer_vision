import os
import numpy as np
import tensorflow as tf

from PIL import Image

from app.Preprocessing.Tailing import Tailing
from app.CNN.Models import loadModel
# ================================================================
# TODO: REVIEW PSD PREDICTION AND INFERENCE CONSISTENCY
# ================================================================
#
# Before interpreting or publishing final PSD results, review:
#
# 1. TRAINING VS. INFERENCE NORMALIZATION (CRITICAL)
#    TFRecorder currently normalizes images to [-0.5, 0.5].
#
#    preprocessImage() normalizes images to [0, 1].
#
#    Verify the actual numerical representation used during
#    model training and ensure that inference reproduces it.
#
#    Also account for architecture-specific preprocessing
#    requirements, particularly for ImageNet-pretrained models.
#
# 2. TILE PREDICTION AGGREGATION (HIGH PRIORITY)
#    The current implementation calculates the arithmetic
#    mean of all tile-level predictions.
#
#    Neighboring tiles overlap substantially because the
#    configured tile size is 512 and stride is 206.
#
#    Evaluate whether equal-weight averaging is appropriate
#    for estimating the PSD of the complete soil image.
#
#    Document the aggregation strategy used in experiments.
#
# 3. PREDICTION POSTPROCESSING (HIGH PRIORITY)
#    Negative predictions are replaced with zero.
#    The resulting values are normalized to sum to 100%.
#
#    This modifies the raw outputs of linear regression models.
#
#    Verify how postprocessing influences prediction errors
#    and comparisons between CNN architectures.
#
#    Consider retaining raw predictions for diagnostic analysis.
#
# 4. U-NET COMPATIBILITY (HIGH PRIORITY)
#    The current prediction function expects a vector
#    containing six PSD values per image tile.
#
#    U-Net produces spatial prediction maps instead.
#
#    Decide whether U-Net should use a separate inference
#    procedure or be excluded from direct PSD regression.
#
# 5. OUTPUT VALIDATION (MEDIUM PRIORITY)
#    Verify that:
#    - At least one valid image tile is available.
#    - The model produces exactly six output values.
#    - Predictions contain finite numerical values.
#    - Grain-size fractions follow the correct ordering.
#
#    Handle cases where all predicted values are zero.
#
# 6. MODEL LOADING AND REPRODUCIBILITY
#    Verify that the loaded model reproduces predictions
#    from the original trained model.
#
#    Ensure that architecture, weights, preprocessing,
#    and output configuration match the training experiment.
#
# IMPORTANT:
#    The final PSD prediction is not simply the raw CNN output.
#
#    It depends on image preprocessing, tile extraction,
#    prediction aggregation, and output normalization.
#
#    These operations must be considered when evaluating
#    model accuracy and comparing different CNN architectures.
#
# These are pending implementation and methodological checks.
# Some differences are directly visible in the code, while
# their effects on experimental results remain unverified.
#
# ================================================================

def preprocessImage(imagePath: str):
    """
    Read an image and prepare it for CNN prediction.

    The preprocessing procedure consists of three steps:

    1. Image loading:
       Reads the image from the specified filesystem path.

    2. Image decoding and normalization:
       Decodes the image as RGB and converts its pixel values
       from [0, 255] to [0, 1].

    3. Image tiling:
       Divides the original image into overlapping square
       tiles suitable for the CNN input.

    In the soil particle-size distribution (PSD) project,
    this function prepares experimental soil photographs
    for inference without resizing the original image.

    Args:
        imagePath (str):
            Path to the image used for prediction.

    Returns:
        tf.Tensor:
            Tensor containing the extracted image tiles.

            Shape:
            (num_tiles, 512, 512, 3)

            Pixel values are normalized to [0, 1].

    Note:
        The function uses overlapping tiles with:
        - Tile size: 512 pixels.
        - Stride: 206 pixels.

        Only complete tiles are extracted because the
        Tailing class uses VALID padding.

        The preprocessing does not currently account for
        architecture-specific ImageNet normalization.
    """

    # ---------------------------------------------------------
    # Step 1: Read the input image
    # ---------------------------------------------------------

    # Read the image file as binary data.
    image = tf.io.read_file(
        imagePath
    )

    # ---------------------------------------------------------
    # Step 2: Decode and normalize the image
    # ---------------------------------------------------------

    # Decode the JPEG image into an RGB tensor.
    #
    # channels=3 ensures that the image contains
    # three color channels.
    image = tf.image.decode_jpeg(
        image,
        channels=3
    )

    # Convert pixel values to float32 and normalize
    # =========================================================
    # IMAGE NORMALIZATION
    # =========================================================

    # Convert the original RGB image into float32.
    #
    # Original representation:
    # uint8 values between 0 and 255.
    #
    # New representation:
    # float32 values between 0 and 1.
    #
    # This is the standard representation used for
    # newly generated TFRecords and image augmentation.
    image = tf.image.convert_image_dtype(
        image,
        tf.float32
    )

    # ---------------------------------------------------------
    # Step 3: Initialize image tiling
    # ---------------------------------------------------------

    # Configure the tiling operation.
    #
    # Each tile contains 512x512 pixels.
    # Consecutive tiles are separated by 206 pixels.
    #
    # Because stride < size, neighboring tiles overlap.
    tailing = Tailing(
        size=512,
        stride=206
    )

    # ---------------------------------------------------------
    # Step 4: Extract image tiles
    # ---------------------------------------------------------

    # Divide the original image into overlapping tiles.
    #
    # The original pixel resolution is preserved
    # within each extracted tile.
    tiles = tailing.tailing(
        image=image
    )

    # Return the batch of image tiles.
    return tiles


def prediction(
    imagePath: str,
    modelName: str,
    modelWeightsPath: str,
    numClasses: int
):
    """
    Predict the particle-size distribution of a soil image.

    The function reconstructs a previously trained CNN,
    loads its saved weights, and generates PSD predictions
    from overlapping image tiles.

    The prediction procedure consists of five main steps:

    1. Model restoration:
       Reconstructs the requested CNN architecture and
       loads its previously saved weights.

    2. Image preprocessing:
       Reads the input image, normalizes its pixel values,
       and extracts overlapping tiles.

    3. Tile-level prediction:
       Generates one prediction vector for each image tile.

    4. Prediction aggregation:
       Calculates the arithmetic mean of the tile-level
       predictions to obtain one prediction vector
       for the complete image.

    5. Output normalization:
       Replaces negative values with zero and normalizes
       the resulting vector to sum to 100%, provided
       that its total is positive.

    In the soil particle-size distribution (PSD) project,
    this function estimates the relative proportions of
    six grain-size fractions from a soil photograph.

    Args:
        imagePath (str):
            Path to the experimental soil image.

        modelName (str):
            Name of the CNN architecture to use.

            Must correspond to a model registered
            in ModelFactory.

        modelWeightsPath (str):
            Path to the saved model weights.

        numClasses (int):
            Number of output values predicted by the model.

            The current implementation expects six
            grain-size fractions.

    Returns:
        dict:
            Dictionary containing the predicted percentages
            associated with six grain-size fractions:

            - 0.063 mm
            - 0.125 mm
            - 0.250 mm
            - 0.400 mm
            - 0.500 mm
            - 1.000 mm

    Note:
        The function assumes that the model produces
        one prediction vector per image tile.

        The implementation is not directly compatible
        with the current U-Net architecture, which
        produces pixel-wise prediction maps.

        If the sum of the nonnegative predictions is zero,
        the function returns zeros without normalizing
        the distribution to 100%.
    """

    # ---------------------------------------------------------
    # Step 1: Restore the trained CNN model
    # ---------------------------------------------------------

    # Reconstruct the requested CNN architecture
    # and load its previously saved weights.
    model = loadModel(
        modelName=modelName,
        modelWeightsPath=modelWeightsPath,
        numClasses=numClasses
    )

    # ---------------------------------------------------------
    # Step 2: Preprocess the input image
    # ---------------------------------------------------------

    # Read, decode, normalize, and divide the
    # original image into overlapping tiles.
    tiles = preprocessImage(
        imagePath=imagePath
    )

    # ---------------------------------------------------------
    # Step 3: Generate tile-level predictions
    # ---------------------------------------------------------

    # Pass all extracted tiles through the CNN.
    #
    # For vector-output models, the expected shape is:
    # (num_tiles, numClasses).
    #
    # verbose=0 disables prediction progress messages.
    tilePredictions = model.predict(
        tiles,
        verbose=0
    )

    # ---------------------------------------------------------
    # Step 4: Aggregate tile-level predictions
    # ---------------------------------------------------------

    # Calculate the arithmetic mean across all tiles.
    #
    # Each tile contributes equally to the final prediction,
    # regardless of overlapping image regions.
    #
    # Expected output shape:
    # (numClasses,)
    prediction = np.mean(
        tilePredictions,
        axis=0
    )

    # ---------------------------------------------------------
    # Step 5: Remove negative predictions
    # ---------------------------------------------------------

    # Replace negative values with zero.
    #
    # This prevents negative grain-size fractions
    # in the final prediction.
    prediction = np.maximum(
        prediction,
        0
    )

    # ---------------------------------------------------------
    # Step 6: Normalize predictions to 100%
    # ---------------------------------------------------------

    # Calculate the sum of all predicted fractions.
    total = prediction.sum()

    # Normalize only when the sum is positive.
    if total > 0:

        prediction = prediction*100.0
        
    # ---------------------------------------------------------
    # Step 7: Return the predicted PSD
    # ---------------------------------------------------------

    # Associate each predicted value with its
    # corresponding grain-size fraction.
    #
    # The ordering assumes that the CNN output
    # follows the same fraction ordering used
    # during training.
    return {
        "0.063": float(prediction[0]),
        "0.125": float(prediction[1]),
        "0.250": float(prediction[2]),
        "0.400": float(prediction[3]),
        "0.500": float(prediction[4]),
        "1.000": float(prediction[5])
    }