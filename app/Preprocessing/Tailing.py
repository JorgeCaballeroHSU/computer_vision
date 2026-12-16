"""Overlapping image tiling without interpolation or resizing.

The PSD pipeline uses 512x512 tiles and stride 206. Tile order is row-major.
"""
import tensorflow as tf


class Tailing:
    """Extract square tiles with VALID padding.

    Args:
        size: Positive tile height and width.
        stride: Positive pixel spacing between tile origins.
    """
    def __init__(self, size: int = 512, stride: int = 206):
        """Validate and store the square tile size and row/column stride."""
        if type(size) is not int or size <= 0:
            raise ValueError('size must be positive')
        if type(stride) is not int or stride <= 0:
            raise ValueError('stride must be positive')
        self.size, self.stride = size, stride

    def tailing(self, image: tf.Tensor) -> tf.Tensor:
        """Return tiles (N,size,size,C), preserving dtype and original pixels.

        Input is rank-3 (H,W,C); rejects images smaller than one tile.
        """
        image = tf.convert_to_tensor(image)
        tf.debugging.assert_rank(image, 3)
        shape = tf.shape(image)
        tf.debugging.assert_greater_equal(shape[:2], self.size)
        patches = tf.image.extract_patches(
            images=tf.expand_dims(image, 0),
            sizes=[1, self.size, self.size, 1],
            strides=[1, self.stride, self.stride, 1],
            rates=[1, 1, 1, 1], padding='VALID')
        return tf.reshape(patches, [-1, self.size, self.size, shape[-1]])
