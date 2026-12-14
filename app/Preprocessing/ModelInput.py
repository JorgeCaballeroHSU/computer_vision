"""Shared architecture-specific preprocessing for PSD training and inference.

All inputs are RGB float32 [0,1]. Call this once after augmentation or tiling.
EfficientNetB0 handles rescaling internally; custom CNNs use [0,1].
"""
import keras
import tensorflow as tf


def preprocessForModel(images: tf.Tensor, modelName: str) -> tf.Tensor:
    """Transform RGB [0,1] images for the named CNN, identically in both pipelines.

    Args:
        images: Rank-3 or rank-4 RGB float32 image tensor.
        modelName: Registered CNN identifier.
    Returns:
        Architecture-compatible image tensor.
    Raises:
        TypeError: Invalid dtype.
        ValueError: Unsupported model (including U-Net).
    """
    name = modelName.strip().lower()
    images = tf.convert_to_tensor(images)
    if images.dtype != tf.float32:
        raise TypeError('Expected RGB float32 [0,1]')
    tf.debugging.assert_rank_in(images, [3, 4])
    tf.debugging.assert_equal(tf.shape(images)[-1], 3)
    tf.debugging.assert_all_finite(images, 'Non-finite pixels')
    tf.debugging.assert_greater_equal(images, 0.)
    tf.debugging.assert_less_equal(images, 1.)
    preprocessors = {
        'vgg19': keras.applications.vgg19.preprocess_input,
        'resnet50': keras.applications.resnet50.preprocess_input,
        'inceptionv3': keras.applications.inception_v3.preprocess_input,
        'densenet121': keras.applications.densenet.preprocess_input,
        'xception': keras.applications.xception.preprocess_input,
        'nasnet': keras.applications.nasnet.preprocess_input,
        'mobilenetv2': keras.applications.mobilenet_v2.preprocess_input,
    }
    if name in preprocessors:
        return preprocessors[name](images * 255.)
    if name == 'efficientnetb0':
        return images * 255.  # Internal EfficientNet rescaling.
    if name in ('alexnet', 'squeezenet'):
        return images
    raise ValueError(f'Unsupported direct PSD model: {modelName}')
