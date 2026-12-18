"""Stateless, reproducible PSD image flipping and color augmentation.

Color operations accept RGB float32 [0,1] and return clipped [0,1]. The
original brightness, contrast, saturation and hue defaults are preserved.
"""
import math
import tensorflow as tf


def _seed(value: int) -> tf.Tensor:
    """Return a valid TensorFlow stateless random seed."""
    if type(value) is not int or not 0 <= value <= 2**31 - 1:
        raise ValueError('Seed must be an integer in [0, 2^31-1]')
    return tf.constant([value, 0], tf.int32)


class Flipping:
    """Horizontal, vertical or reproducibly random flipping.

    The selected direction does not change between calls.
    """
    def __init__(self, flipType: str | None = None, seed: int = 42):
        """Configure a fixed flip or reproducible random flip mode."""
        if flipType not in (None, 'horizontal', 'vertical'):
            raise ValueError('Invalid flipType')
        _seed(seed)
        self.flipType, self.seed = flipType, seed

    def flip(self, image: tf.Tensor, seed: int | None = None) -> tf.Tensor:
        """Flip an image, using a stateless random direction if unconfigured."""
        if self.flipType == 'horizontal':
            return tf.image.flip_left_right(image)
        if self.flipType == 'vertical':
            return tf.image.flip_up_down(image)
        choice = tf.random.stateless_uniform((), _seed(self.seed if seed is None else seed),
                                             minval=0, maxval=2, dtype=tf.int32)
        return tf.cond(choice == 0, lambda: tf.image.flip_left_right(image),
                       lambda: tf.image.flip_up_down(image))


class ColorDistortion:
    """Brightness, contrast, saturation and hue with independent stateless seeds.

    None disables a transformation. Numeric values indicate maximum deviation.
    """
    def __init__(self, brightness: float | None = .1,
                 contrast: float | None = .5,
                 saturation: float | None = .25,
                 hue: float | None = .1, seed: int = 42):
        """Validate augmentation limits and store their fixed random seed."""
        for name, value, limit, inclusive in (
            ('brightness', brightness, 1., True),
            ('contrast', contrast, 1., False),
            ('saturation', saturation, 1., False),
            ('hue', hue, .5, True)):
            if value is not None and (isinstance(value, bool) or
                not isinstance(value, (int, float)) or not math.isfinite(value) or
                value < 0 or value > limit or (not inclusive and value == limit)):
                raise ValueError(f'Invalid {name}')
        _seed(seed)
        self.brightness, self.contrast = brightness, contrast
        self.saturation, self.hue, self.seed = saturation, hue, seed

    def distortColors(self, image: tf.Tensor, seed: int | None = None) -> tf.Tensor:
        """Apply four reproducible transformations and clip output to [0,1]."""
        image = tf.convert_to_tensor(image)
        if image.dtype != tf.float32:
            raise TypeError('Expected float32 image')
        tf.debugging.assert_rank(image, 3)
        tf.debugging.assert_equal(tf.shape(image)[-1], 3)
        tf.debugging.assert_all_finite(image, 'Non-finite image')
        tf.debugging.assert_greater_equal(image, 0.)
        tf.debugging.assert_less_equal(image, 1.)
        # Force stateless color kernels onto CPU: deterministic AdjustContrastv2
        # is unsupported on some TensorFlow GPU builds. Seeds remain unchanged.
        with tf.device("/CPU:0"):
            seeds = tf.random.experimental.stateless_split(
                _seed(self.seed if seed is None else seed), num=4)
            if self.brightness is not None and self.brightness > 0:
                image = tf.image.stateless_random_brightness(image, self.brightness, seeds[0])
            if self.contrast is not None and self.contrast > 0:
                image = tf.image.stateless_random_contrast(image, 1-self.contrast,
                                                           1+self.contrast, seeds[1])
            # Hue/saturation operate on valid RGB values.
            image = tf.clip_by_value(image, 0., 1.)
            if self.saturation is not None and self.saturation > 0:
                image = tf.image.stateless_random_saturation(image, 1-self.saturation,
                                                             1+self.saturation, seeds[2])
            if self.hue is not None and self.hue > 0:
                image = tf.image.stateless_random_hue(image, self.hue, seeds[3])
            return tf.clip_by_value(image, 0., 1.)
