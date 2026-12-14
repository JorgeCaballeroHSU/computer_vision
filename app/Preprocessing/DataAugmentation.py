"""
Image augmentation module for the PSD computer vision project.

This module provides image transformations used to increase
the visual diversity of the training dataset.

Supported transformations:

1. Flipping:
   - Horizontal flipping.
   - Vertical flipping.
   - Random selection between both directions.

2. Color distortion:
   - Brightness.
   - Contrast.
   - Saturation.
   - Hue.

All color transformations operate on RGB float32 images
with pixel values in [0, 1].

The transformations preserve the nominal particle-size
distribution associated with the original soil mixture.

Random operations use explicit TensorFlow stateless seeds
to support reproducible augmentation.

IMPORTANT:
    Augmentation does not create new independent physical
    samples or new PSD compositions.

    Augmented images must remain in the same dataset partition
    as their original physical mixture.

    The seed used to generate each augmented image should
    be recorded with the experimental configuration.
"""

# ================================================================
# REQUIRED LIBRARIES
# ================================================================

# TensorFlow provides image transformations and stateless
# random-number generation.
import tensorflow as tf


# ================================================================
# IMAGE FLIPPING
# ================================================================

class Flipping:
    """
    Apply horizontal or vertical flipping to an image.

    Supported modes:

        "horizontal":
            Reflect the image along its vertical axis.

        "vertical":
            Reflect the image along its horizontal axis.

        None:
            Randomly select one of the two directions.

    Random selection uses a stateless TensorFlow seed.

    Args:
        flipType (str | None):
            Flipping direction. Defaults to None.

        seed (int):
            Base random seed. Defaults to 42.

    Note:
        The configured flip direction is preserved between
        calls.

        When flipType is None, a supplied per-image seed
        determines the randomly selected direction.

        Flipping preserves image dimensions, pixel values,
        and data type.
    """

    def __init__(
        self,
        flipType: str | None = None,
        seed: int = 42
    ) -> None:
        """
        Initialize the flipping configuration.

        Args:
            flipType (str | None):
                "horizontal", "vertical", or None.

            seed (int):
                Base seed for random flipping.

        Raises:
            ValueError:
                If flipType is unsupported.
        """

        # Validate the requested flipping operation.
        if flipType not in (None, "horizontal", "vertical"):
            raise ValueError(
                "flipType must be 'horizontal', "
                "'vertical', or None."
            )

        # Store the configured direction.
        self.flipType = flipType

        # Store the base random seed.
        self.seed = int(seed)

    def flip(
        self,
        image: tf.Tensor,
        seed: int | None = None
    ) -> tf.Tensor:
        """
        Apply the configured flipping transformation.

        Args:
            image (tf.Tensor):
                Input image with shape
                (height, width, channels).

            seed (int | None):
                Optional seed identifying this operation.

                If None, the configured base seed is used.

        Returns:
            tf.Tensor:
                Flipped image with the same shape and dtype.

        Note:
            Using the same seed with flipType=None produces
            the same selected direction.

            Different per-image seeds should be supplied
            when generating multiple augmented observations.
        """

        # -----------------------------------------------------
        # Step 1: Determine the flipping direction
        # -----------------------------------------------------

        direction = self.flipType

        if direction is None:

            # Select the operation-specific seed.
            operationSeed = (
                self.seed if seed is None else int(seed)
            )

            # Generate a reproducible random integer.
            randomDirection = tf.random.stateless_uniform(
                shape=(),
                seed=[operationSeed, 0],
                minval=0,
                maxval=2,
                dtype=tf.int32
            )

            # Apply one of the two transformations.
            return tf.cond(
                tf.equal(randomDirection, 0),
                lambda: tf.image.flip_left_right(image),
                lambda: tf.image.flip_up_down(image)
            )

        # -----------------------------------------------------
        # Step 2: Apply the selected transformation
        # -----------------------------------------------------

        if direction == "horizontal":
            return tf.image.flip_left_right(image)

        return tf.image.flip_up_down(image)


# ================================================================
# COLOR DISTORTION
# ================================================================

class ColorDistortion:
    """
    Apply reproducible random color transformations.

    Supported transformations:

    1. Brightness:
       Random adjustment within [-brightness, brightness].

    2. Contrast:
       Random multiplication factor between
       1 - contrast and 1 + contrast.

    3. Saturation:
       Random multiplication factor between
       1 - saturation and 1 + saturation.

    4. Hue:
       Random hue shift within [-hue, hue].

    Each transformation can be disabled by setting its
    corresponding parameter to None.

    Args:
        brightness (float | None):
            Maximum brightness variation.
            Defaults to 0.1.

        contrast (float | None):
            Maximum relative contrast variation.
            Defaults to 0.5.

        saturation (float | None):
            Maximum relative saturation variation.
            Defaults to 0.25.

        hue (float | None):
            Maximum hue variation.
            Defaults to 0.1.

        seed (int):
            Base random seed. Defaults to 42.

    Note:
        Input images must be RGB float32 tensors
        with values in [0, 1].

        The output is clipped to [0, 1].

        Stateless random operations allow the same
        transformations to be reproduced using the
        same input image, configuration, and seed.
    """

    def __init__(
        self,
        brightness: float | None = 0.1,
        contrast: float | None = 0.5,
        saturation: float | None = 0.25,
        hue: float | None = 0.1,
        seed: int = 42
    ) -> None:
        """
        Initialize the color augmentation configuration.

        Args:
            brightness (float | None):
                Maximum brightness adjustment.

            contrast (float | None):
                Maximum relative contrast adjustment.

            saturation (float | None):
                Maximum relative saturation adjustment.

            hue (float | None):
                Maximum absolute hue adjustment.

            seed (int):
                Base random seed.

        Raises:
            ValueError:
                If an augmentation parameter is outside
                its supported range.
        """

        # -----------------------------------------------------
        # Step 1: Validate augmentation parameters
        # -----------------------------------------------------

        # Brightness must be nonnegative.
        if brightness is not None and not 0 <= brightness <= 1:
            raise ValueError(
                "brightness must be between 0 and 1."
            )

        # Contrast must produce positive adjustment factors.
        if contrast is not None and not 0 <= contrast < 1:
            raise ValueError(
                "contrast must be between 0 and 1 (exclusive)."
            )

        # Saturation must produce positive adjustment factors.
        if saturation is not None and not 0 <= saturation < 1:
            raise ValueError(
                "saturation must be between 0 and 1 (exclusive)."
            )

        # TensorFlow hue adjustments are limited to [-0.5, 0.5].
        if hue is not None and not 0 <= hue <= 0.5:
            raise ValueError(
                "hue must be between 0 and 0.5."
            )

        # -----------------------------------------------------
        # Step 2: Store augmentation configuration
        # -----------------------------------------------------

        self.brightness = brightness
        self.contrast = contrast
        self.saturation = saturation
        self.hue = hue

        # Store the base seed.
        self.seed = int(seed)

    def distortColors(
        self,
        image: tf.Tensor,
        seed: int | None = None
    ) -> tf.Tensor:
        """
        Apply reproducible random color distortions.

        Args:
            image (tf.Tensor):
                RGB float32 image with values in [0, 1].

            seed (int | None):
                Optional seed identifying the augmentation.

                If None, the configured base seed is used.

        Returns:
            tf.Tensor:
                Augmented RGB float32 image with values
                clipped to [0, 1].

        Raises:
            TypeError:
                If the image is not float32.

        Note:
            The transformations are applied in this order:

            1. Brightness.
            2. Contrast.
            3. Saturation.
            4. Hue.

            Each operation receives an independent seed
            derived from the supplied base seed.
        """

        # -----------------------------------------------------
        # Step 1: Validate the input representation
        # -----------------------------------------------------

        image = tf.convert_to_tensor(image)

        # Require the agreed numerical representation.
        if image.dtype != tf.float32:
            raise TypeError(
                "ColorDistortion expects float32 images "
                "normalized to [0, 1]."
            )

        # Verify RGB channels.
        tf.debugging.assert_equal(
            tf.shape(image)[-1],
            3,
            message="ColorDistortion requires RGB images."
        )

        # Verify that input values are in the expected range.
        tf.debugging.assert_greater_equal(
            image,
            0.0,
            message="Input image contains values below 0."
        )

        tf.debugging.assert_less_equal(
            image,
            1.0,
            message="Input image contains values above 1."
        )

        # -----------------------------------------------------
        # Step 2: Prepare independent random seeds
        # -----------------------------------------------------

        operationSeed = (
            self.seed if seed is None else int(seed)
        )

        # Generate one independent seed for each operation.
        seeds = tf.random.experimental.stateless_split(
            seed=tf.constant(
                [operationSeed, 0],
                dtype=tf.int32
            ),
            num=4
        )

        # -----------------------------------------------------
        # Step 3: Brightness augmentation
        # -----------------------------------------------------

        if self.brightness is not None and self.brightness > 0:

            image = tf.image.stateless_random_brightness(
                image,
                max_delta=self.brightness,
                seed=seeds[0]
            )

        # -----------------------------------------------------
        # Step 4: Contrast augmentation
        # -----------------------------------------------------

        if self.contrast is not None and self.contrast > 0:

            image = tf.image.stateless_random_contrast(
                image,
                lower=1 - self.contrast,
                upper=1 + self.contrast,
                seed=seeds[1]
            )

        # Keep RGB values within the expected range
        # before saturation and hue transformations.
        image = tf.clip_by_value(
            image,
            0.0,
            1.0
        )

        # -----------------------------------------------------
        # Step 5: Saturation augmentation
        # -----------------------------------------------------

        if self.saturation is not None and self.saturation > 0:

            image = tf.image.stateless_random_saturation(
                image,
                lower=1 - self.saturation,
                upper=1 + self.saturation,
                seed=seeds[2]
            )

        # -----------------------------------------------------
        # Step 6: Hue augmentation
        # -----------------------------------------------------

        if self.hue is not None and self.hue > 0:

            image = tf.image.stateless_random_hue(
                image,
                max_delta=self.hue,
                seed=seeds[3]
            )

        # -----------------------------------------------------
        # Step 7: Restore valid pixel-value range
        # -----------------------------------------------------

        # Color transformations may produce values
        # outside [0, 1].
        #
        # Clip the final image to maintain the agreed
        # RGB representation.
        image = tf.clip_by_value(
            image,
            0.0,
            1.0
        )

        return image