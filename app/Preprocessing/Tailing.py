# class for forming input images 

# imports required libraries
import tensorflow as tf

# ================================================================
# TODO: REVIEW IMAGE TILING AND PSD DATA REPRESENTATION
# ================================================================
#
# Before finalizing the PSD training pipeline, review:
#
# 1. OVERLAPPING TILES (HIGH PRIORITY)
#    Current configuration:
#    Tile size = 512 pixels
#    Stride    = 206 pixels
#
#    Neighboring tiles overlap substantially.
#
#    Verify how overlapping regions influence training,
#    dataset redundancy, and model evaluation.
#
#    Do not treat overlapping tiles as independent
#    experimental samples.
#
# 2. DATASET SPLITTING (HIGH PRIORITY)
#    Ensure that training, validation, and testing are
#    separated by experimental mixture.
#
#    Tiles originating from the same mixture must remain
#    within the same dataset partition.
#
# 3. TILE-LEVEL PSD REPRESENTATION (HIGH PRIORITY)
#    Reference PSD measurements describe the physical mixture,
#    while individual tiles represent local surface regions.
#
#    Verify whether assigning the same PSD target to every
#    tile is justified by the experimental results.
#
#    Consider how local surface variability influences
#    the relationship between image tiles and reference PSD.
#
# 4. IMAGE BOUNDARIES (MEDIUM PRIORITY)
#    VALID padding extracts only complete tiles.
#
#    Verify whether relevant image regions are excluded
#    near the boundaries.
#
# 5. IMAGE CHANNELS (MEDIUM PRIORITY)
#    The implementation assumes RGB images with 3 channels.
#
#    Verify that all input images satisfy this requirement.
#
# 6. TILING CONFIGURATION (MEDIUM PRIORITY)
#    Record the tile size, stride, and original image dimensions
#    used during dataset preparation.
#
#    Ensure that tiling configurations are reproducible
#    across experimental runs.
#
# IMPORTANT:
#    Tiling preserves the original pixel resolution but does
#    not guarantee that each tile represents the complete
#    particle-size distribution of the physical mixture.
#
#    Model performance should ultimately be evaluated against
#    independent experimental mixtures, not only individual tiles.
#
# These are pending methodological and implementation checks,
# not necessarily confirmed errors in the current workflow.
#
# ================================================================

class Tailing:
    """
    Utility class for extracting image tiles from larger images.

    The class divides an input image into square patches using
    TensorFlow's extract_patches() operation.

    The tiling procedure consists of three main steps:

    1. Patch extraction:
       Extracts square regions of the specified size from
       the original image.

    2. Spatial displacement:
       Uses a configurable stride to determine the distance
       between consecutive patches.

       When the stride is smaller than the patch size,
       neighboring tiles overlap.

    3. Tensor reshaping:
       Converts the extracted patches into a batch of
       individual RGB images.

    In the soil particle-size distribution (PSD) project,
    tiling allows large soil photographs to be divided into
    smaller images suitable for CNN processing.

    Unlike resizing, tiling preserves the original pixel
    resolution within each extracted region.

    This may help retain fine visual details associated
    with particle boundaries, textures, and spatial arrangements.

    Args:
        size (int):
            Height and width of each square tile.
            Defaults to 512 pixels.

        stride (int):
            Number of pixels between consecutive tile positions.
            Defaults to 206 pixels.

    Note:
        The implementation assumes RGB images with three channels.

        VALID padding means that only complete tiles are extracted.

        Regions that cannot be covered by a complete tile
        are excluded.

        When stride < size, neighboring tiles overlap.
    """

    def __init__(
        self,
        size: int = 512,
        stride: int = 206
    ) -> None:
        """
        Initialize the image tiling configuration.

        Args:
            size (int):
                Height and width of each square tile.

            stride (int):
                Horizontal and vertical displacement
                between consecutive tiles.
        """

        # Store the dimensions of the extracted tiles.
        self.size = size

        # Store the displacement between consecutive tiles.
        self.stride = stride

    def tailing(self, image: tf.Tensor) -> tf.Tensor:
        """
        Extract square image tiles from an input image.

        Uses TensorFlow's extract_patches() operation to
        extract square regions from the original image.

        The extracted patches are subsequently reshaped
        into a batch of RGB images.

        Args:
            image (tf.Tensor):
                Input RGB image with shape:
                (height, width, 3).

        Returns:
            tf.Tensor:
                Tensor containing the extracted image tiles.

                Output shape:
                (num_tiles, size, size, 3).

                The number of tiles depends on the original
                image dimensions, tile size, and stride.

        Note:
            The method does not resize the extracted tiles.

            Overlapping tiles may contain repeated image regions.

            Only complete tiles are extracted because
            padding="VALID" is used.
        """

        # ---------------------------------------------------------
        # Step 1: Extract image patches
        # ---------------------------------------------------------

        # Add a batch dimension to the input image.
        #
        # Original shape:
        # (height, width, 3)
        #
        # Expanded shape:
        # (1, height, width, 3)
        #
        # TensorFlow's extract_patches() expects a batch
        # dimension in the input tensor.
        tiles = tf.image.extract_patches(
            images=tf.expand_dims(image, axis=0),

            # Define the dimensions of each extracted patch.
            #
            # [batch, height, width, channels]
            sizes=[1, self.size, self.size, 1],

            # Define the displacement between consecutive patches.
            #
            # A stride smaller than the tile size produces
            # overlapping image regions.
            strides=[1, self.stride, self.stride, 1],

            # Dilation rate between sampled pixels.
            #
            # A rate of 1 extracts consecutive pixels
            # without introducing gaps.
            rates=[1, 1, 1, 1],

            # Extract only complete patches.
            #
            # No additional padding is introduced
            # around the image boundaries.
            padding="VALID"
        )

        # ---------------------------------------------------------
        # Step 2: Remove the batch dimension
        # ---------------------------------------------------------

        # Remove the initial batch dimension introduced
        # before patch extraction.
        #
        # The resulting tensor contains the spatial grid
        # of extracted patches.
        tiles = tf.squeeze(
            tiles,
            axis=0
        )

        # ---------------------------------------------------------
        # Step 3: Reshape patches into individual RGB images
        # ---------------------------------------------------------

        # Convert the extracted patches into a batch
        # of square RGB images.
        #
        # -1 automatically determines the number of tiles.
        #
        # Each tile has dimensions:
        # (size, size, 3).
        tiles = tf.reshape(
            tiles,
            [-1, self.size, self.size, 3]
        )

        # ---------------------------------------------------------
        # Step 4: Return the extracted tiles
        # ---------------------------------------------------------

        # Return the batch of extracted image tiles.
        return tiles
