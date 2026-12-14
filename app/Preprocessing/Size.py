"""
Image resizing module for the PSD computer vision project.

This module provides the Size class, which resizes images
to a specified resolution using TensorFlow.

The class supports:

1. Target-size configuration.
2. Input image validation.
3. Aspect-ratio-preserving resizing.
4. Configurable interpolation.
5. Optional resizing to fixed square dimensions.

IMPORTANT:
    The current PSD preprocessing pipeline uses tiling
    rather than resizing original high-resolution photographs.

    Tiling preserves the original pixel resolution within
    each extracted image region.

    Resizing may alter particle boundaries, textures,
    and the relationship between physical grain dimensions
    and their pixel representation.

    This class is retained as an optional utility.

    Its use in PSD experiments must be documented because
    resizing can influence the visual information available
    to the CNN.
"""

# ================================================================
# REQUIRED LIBRARIES
# ================================================================

# TensorFlow provides image resizing operations,
# tensor manipulation, and input validation.
import tensorflow as tf


# ================================================================
# IMAGE RESIZING
# ================================================================

class Size:
    """
    Utility class for resizing images to a specified resolution.

    The class supports two resizing strategies:

    1. Preserve aspect ratio:
       Resizes the image so that its longest dimension
       equals the requested size.

       The other dimension is scaled proportionally.

    2. Fixed square resizing:
       Resizes the image directly to (size, size).

       This may distort the original aspect ratio.

    Interpolation methods supported:

    - bilinear
    - nearest
    - bicubic
    - area
    - lanczos3
    - lanczos5

    Args:
        size (int):
            Target image dimension in pixels.

        preserveAspectRatio (bool):
            Whether to preserve the original aspect ratio.

            Defaults to True.

        interpolation (str):
            Interpolation method used for resizing.

            Defaults to "bilinear".

    Note:
        The class expects RGB float32 images with
        pixel values in [0, 1].

        Resizing does not introduce new physical information.

        Downsampling may remove fine visual details
        relevant to PSD estimation.

        The current experimental pipeline should continue
        using Tailing unless resizing is explicitly required.
    """

    # ---------------------------------------------------------
    # Supported interpolation methods
    # ---------------------------------------------------------

    VALID_INTERPOLATIONS = {
        "bilinear",
        "nearest",
        "bicubic",
        "area",
        "lanczos3",
        "lanczos5"
    }

    def __init__(
        self,
        size: int,
        preserveAspectRatio: bool = True,
        interpolation: str = "bilinear"
    ) -> None:
        """
        Initialize the image resizing configuration.

        Args:
            size (int):
                Target image dimension.

            preserveAspectRatio (bool):
                Whether to preserve the original aspect ratio.

            interpolation (str):
                Interpolation method.

        Raises:
            ValueError:
                If the target size or interpolation
                method is invalid.

            TypeError:
                If preserveAspectRatio is not a boolean.
        """

        # -----------------------------------------------------
        # Step 1: Validate the target size
        # -----------------------------------------------------

        # Require a positive integer.
        #
        # Boolean values are rejected because bool
        # is a subclass of int in Python.
        if type(size) is not int or size <= 0:

            raise ValueError(
                "size must be a positive integer."
            )

        # -----------------------------------------------------
        # Step 2: Validate aspect-ratio configuration
        # -----------------------------------------------------

        if not isinstance(preserveAspectRatio, bool):

            raise TypeError(
                "preserveAspectRatio must be a boolean."
            )

        # -----------------------------------------------------
        # Step 3: Validate interpolation
        # -----------------------------------------------------

        if interpolation not in self.VALID_INTERPOLATIONS:

            raise ValueError(
                f"Unsupported interpolation: {interpolation}"
            )

        # -----------------------------------------------------
        # Step 4: Store configuration
        # -----------------------------------------------------

        self.size = size

        self.preserveAspectRatio = preserveAspectRatio

        self.interpolation = interpolation

    # =========================================================
    # INTERNAL UTILITIES
    # =========================================================

    @staticmethod
    def _validateImage(image: tf.Tensor) -> tf.Tensor:
        """
        Validate an input image before resizing.

        Expected representation:

        - RGB image.
        - Three-dimensional tensor.
        - float32 data type.
        - Pixel values in [0, 1].

        Args:
            image (tf.Tensor):
                Image tensor to validate.

        Returns:
            tf.Tensor:
                Validated image tensor.

        Raises:
            TypeError:
                If the image does not use float32.

            tf.errors.InvalidArgumentError:
                If the image dimensions, channels,
                or numerical values are invalid.

        Note:
            The method does not automatically normalize
            or modify invalid input values.
        """

        # Convert the input into a TensorFlow tensor.
        image = tf.convert_to_tensor(image)

        # -----------------------------------------------------
        # Step 1: Validate data type
        # -----------------------------------------------------

        if image.dtype != tf.float32:

            raise TypeError(
                "Image must use tf.float32."
            )

        # -----------------------------------------------------
        # Step 2: Validate dimensions
        # -----------------------------------------------------

        # Require shape:
        # (height, width, channels)
        tf.debugging.assert_rank(
            image,
            3,
            message="Image must have three dimensions."
        )

        # Require three RGB channels.
        tf.debugging.assert_equal(
            tf.shape(image)[-1],
            3,
            message="Image must contain three RGB channels."
        )

        # Require positive height and width.
        tf.debugging.assert_positive(
            tf.shape(image)[:2],
            message="Image dimensions must be positive."
        )

        # -----------------------------------------------------
        # Step 3: Validate numerical values
        # -----------------------------------------------------

        # Reject NaN and infinite values.
        tf.debugging.assert_all_finite(
            image,
            "Image contains NaN or infinite values."
        )

        # Reject pixel values below zero.
        tf.debugging.assert_greater_equal(
            image,
            0.0
        )

        # Reject pixel values above one.
        tf.debugging.assert_less_equal(
            image,
            1.0
        )

        return image

    # =========================================================
    # PUBLIC API
    # =========================================================

    def resize(self, image: tf.Tensor) -> tf.Tensor:
        """
        Resize an RGB image according to the configuration.

        Args:
            image (tf.Tensor):
                RGB float32 image with shape
                (height, width, 3).

        Returns:
            tf.Tensor:
                Resized RGB image.

                If preserveAspectRatio=True:
                    The longest dimension equals size,
                    and the other dimension is scaled
                    proportionally.

                If preserveAspectRatio=False:
                    The output shape is (size, size, 3).

        Note:
            The method uses the configured interpolation.

            Pixel values are clipped to [0, 1] after resizing.

            Clipping prevents interpolation overshoot,
            particularly with bicubic or Lanczos methods.

            The method does not preserve the original
            physical pixel scale.
        """

        # -----------------------------------------------------
        # Step 1: Validate the input image
        # -----------------------------------------------------

        image = self._validateImage(
            image
        )

        # -----------------------------------------------------
        # Step 2: Retrieve original dimensions
        # -----------------------------------------------------

        originalShape = tf.shape(image)

        originalHeight = originalShape[0]
        originalWidth = originalShape[1]

        # -----------------------------------------------------
        # Step 3: Determine output dimensions
        # -----------------------------------------------------

        if self.preserveAspectRatio:

            # Determine the longest original dimension.
            longestDimension = tf.maximum(
                originalHeight,
                originalWidth
            )

            # Calculate the proportional scaling factor.
            scale = (
                tf.cast(self.size, tf.float32)
                / tf.cast(longestDimension, tf.float32)
            )

            # Calculate the new height.
            newHeight = tf.maximum(
                1,
                tf.cast(
                    tf.round(
                        tf.cast(originalHeight, tf.float32)
                        * scale
                    ),
                    tf.int32
                )
            )

            # Calculate the new width.
            newWidth = tf.maximum(
                1,
                tf.cast(
                    tf.round(
                        tf.cast(originalWidth, tf.float32)
                        * scale
                    ),
                    tf.int32
                )
            )

            targetSize = [
                newHeight,
                newWidth
            ]

        else:

            # Force the image into square dimensions.
            #
            # This reproduces the original Size.resize()
            # behavior.
            targetSize = [
                self.size,
                self.size
            ]

        # -----------------------------------------------------
        # Step 4: Resize the image
        # -----------------------------------------------------

        # Apply the selected interpolation method.
        resizedImage = tf.image.resize(
            image,
            targetSize,
            method=self.interpolation
        )

        # -----------------------------------------------------
        # Step 5: Preserve the agreed pixel-value range
        # -----------------------------------------------------

        # Some interpolation methods can produce values
        # slightly outside the original numerical range.
        resizedImage = tf.clip_by_value(
            resizedImage,
            0.0,
            1.0
        )

        # -----------------------------------------------------
        # Step 6: Return the resized image
        # -----------------------------------------------------

        return resizedImage