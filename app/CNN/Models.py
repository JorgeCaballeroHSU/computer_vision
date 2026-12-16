"""CNN architectures for compositional particle-size distribution (PSD) regression.

Ten direct-regression CNNs predict nonnegative fractions summing to one through
softmax. U-Net remains a separate pixel-map model, not a PSD-vector regressor.

Image normalization is deliberately outside this module: ModelInput.py must
apply the SAME architecture-specific preprocessing during training/inference.
The existing Flatten/GlobalAveragePooling heads and convolutional structures
are preserved. ImageNet initialization is optional for Keras Applications
backbones, and is unavailable for the custom AlexNet, SqueezeNet and U-Net.

Each experiment must record model name, initial weights, input preprocessing,
software versions, training seeds and the checkpoint used for inference.
"""

import os
from pathlib import Path

import keras
import numpy as np
import tensorflow as tf


class BaseModel(keras.Model):
    """Base class for the PSD architectures.

    Compilation, learning rate, callbacks and training are controlled centrally
    by trainModel.py. The former fitModel() was removed to avoid recompiling
    with an optimizer that ignores the requested learning rate.
    """


class FireModule(keras.layers.Layer):
    """SqueezeNet fire block: 1x1 squeeze followed by parallel 1x1/3x3 expand.

    Args:
        squeezeFilters: Number of 1x1 squeeze filters.
        expandFilters: Filters per expansion branch; output has twice as many.
    """

    def __init__(self, squeezeFilters: int, expandFilters: int):
        """Create squeeze and parallel expansion convolution branches."""
        super().__init__()
        self.squeeze = keras.layers.Conv2D(squeezeFilters, 1, activation="relu", padding="same")
        self.expand1x1 = keras.layers.Conv2D(expandFilters, 1, activation="relu", padding="same")
        self.expand3x3 = keras.layers.Conv2D(expandFilters, 3, activation="relu", padding="same")
        self.concat = keras.layers.Concatenate()

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Extract and concatenate the two expansion branches."""
        x = self.squeeze(inputs)
        return self.concat([self.expand1x1(x), self.expand3x3(x)])


class AlexNet(BaseModel):
    """AlexNet-style CNN with five convolutions, two 4096-unit dense layers.

    Dropout is enabled only for training. The softmax head predicts a vector
    of compositional PSD fractions rather than mutually exclusive classes.
    Only random initialization is supported.
    """

    def __init__(self, numClasses: int):
        """Build the original AlexNet-style convolutional and dense layers."""
        super().__init__()
        self.numClasses = numClasses
        self.conv1 = keras.layers.Conv2D(96, 11, strides=4, activation="relu")
        self.pool1 = keras.layers.MaxPooling2D(3, strides=2)
        self.conv2 = keras.layers.Conv2D(256, 5, activation="relu", padding="same")
        self.pool2 = keras.layers.MaxPooling2D(3, strides=2)
        self.conv3 = keras.layers.Conv2D(384, 3, activation="relu", padding="same")
        self.conv4 = keras.layers.Conv2D(384, 3, activation="relu", padding="same")
        self.conv5 = keras.layers.Conv2D(256, 3, activation="relu", padding="same")
        self.pool5 = keras.layers.MaxPooling2D(3, strides=2)
        self.flatten = keras.layers.Flatten()
        self.fc6 = keras.layers.Dense(4096, activation="relu")
        self.dropout6 = keras.layers.Dropout(0.5)
        self.fc7 = keras.layers.Dense(4096, activation="relu")
        self.dropout7 = keras.layers.Dropout(0.5)
        self.fc8 = keras.layers.Dense(numClasses, activation="softmax")

    def get_config(self):
        """Include the output dimension in the serializable configuration."""
        return {**super().get_config(), "numClasses": self.numClasses}

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Produce one normalized PSD vector per input image."""
        x = self.pool1(self.conv1(inputs))
        x = self.pool2(self.conv2(x))
        x = self.pool5(self.conv5(self.conv4(self.conv3(x))))
        x = self.dropout6(self.fc6(self.flatten(x)), training=training)
        x = self.dropout7(self.fc7(x), training=training)
        return self.fc8(x)


class VGG19(BaseModel):
    """VGG19 backbone, global average pooling and a softmax PSD head."""

    def __init__(self, numClasses: int, weights: str | None = None):
        """Initialize VGG19 with random or ImageNet backbone weights."""
        super().__init__()
        self.numClasses = numClasses
        self.weightsInitialization = weights
        self.backbone = keras.applications.VGG19(include_top=False, weights=weights,
                                                  input_shape=(512, 512, 3))
        self.pool = keras.layers.GlobalAveragePooling2D()
        self.outputLayer = keras.layers.Dense(numClasses, activation="softmax")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Propagate training mode into the backbone and predict PSD fractions."""
        return self.outputLayer(self.pool(self.backbone(inputs, training=training)))


class InceptionV3(BaseModel):
    """InceptionV3 backbone with Flatten and a softmax PSD prediction head."""

    def __init__(self, numClasses: int, weights: str | None = None):
        """Initialize the backbone and preserve its original Flatten head."""
        super().__init__()
        self.numClasses = numClasses
        self.weightsInitialization = weights
        self.inceptionV3 = keras.applications.InceptionV3(include_top=False, weights=weights,
                                                          input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(numClasses, activation="softmax")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Return normalized PSD fractions for each tile."""
        return self.fc(self.flatten(self.inceptionV3(inputs, training=training)))


class DenseNet121(BaseModel):
    """DenseNet121 backbone with spatial Flatten and softmax PSD output."""

    def __init__(self, numClasses: int, weights: str | None = None):
        """Initialize DenseNet121; do not alter its original prediction head."""
        super().__init__()
        self.numClasses = numClasses
        self.weightsInitialization = weights
        self.denseNet121 = keras.applications.DenseNet121(include_top=False, weights=weights,
                                                          input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(numClasses, activation="softmax")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Predict a compositional PSD vector from DenseNet features."""
        return self.fc(self.flatten(self.denseNet121(inputs, training=training)))


class Xception(BaseModel):
    """Xception depthwise-separable backbone, Flatten and softmax PSD head."""

    def __init__(self, numClasses: int, weights: str | None = None):
        """Initialize the Xception backbone and its custom regression head."""
        super().__init__()
        self.numClasses = numClasses
        self.weightsInitialization = weights
        self.xception = keras.applications.Xception(include_top=False, weights=weights,
                                                    input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(numClasses, activation="softmax")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Return normalized PSD fractions using Xception features."""
        return self.fc(self.flatten(self.xception(inputs, training=training)))


class NASNet(BaseModel):
    """NASNetMobile backbone, Flatten and softmax PSD head (not NASNetLarge)."""

    def __init__(self, numClasses: int, weights: str | None = None):
        """Initialize NASNetMobile with optional ImageNet weights."""
        super().__init__()
        self.numClasses = numClasses
        self.weightsInitialization = weights
        self.nasNet = keras.applications.NASNetMobile(include_top=False, weights=weights,
                                                     input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(numClasses, activation="softmax")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Return normalized PSD fractions from NASNetMobile features."""
        return self.fc(self.flatten(self.nasNet(inputs, training=training)))


class MobileNetV2(BaseModel):
    """MobileNetV2 backbone with Flatten and softmax PSD head."""

    def __init__(self, numClasses: int, weights: str | None = None):
        """Initialize MobileNetV2 and retain the original feature aggregation."""
        super().__init__()
        self.numClasses = numClasses
        self.weightsInitialization = weights
        self.mobileNetV2 = keras.applications.MobileNetV2(include_top=False, weights=weights,
                                                          input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(numClasses, activation="softmax")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Predict normalized PSD fractions from MobileNetV2 features."""
        return self.fc(self.flatten(self.mobileNetV2(inputs, training=training)))


class EfficientNetB0(BaseModel):
    """EfficientNetB0 backbone with Flatten and softmax PSD head.

    The Keras Applications backbone contains its own input rescaling. The
    shared ModelInput preprocessing must supply the expected [0,255] input,
    not an already EfficientNet-normalized tensor.
    """

    def __init__(self, numClasses: int, weights: str | None = None):
        """Initialize EfficientNetB0 with optional ImageNet weights."""
        super().__init__()
        self.numClasses = numClasses
        self.weightsInitialization = weights
        self.efficientNetB0 = keras.applications.EfficientNetB0(include_top=False, weights=weights,
                                                                input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(numClasses, activation="softmax")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Return normalized PSD fractions from EfficientNetB0 features."""
        return self.fc(self.flatten(self.efficientNetB0(inputs, training=training)))


class SqueezeNet(BaseModel):
    """Custom SqueezeNet with eight Fire modules and softmax PSD regression.

    Preserves the original 96-filter stem, pooling stages, 0.5 dropout and
    global average pooling. Only random initialization is available.
    """

    def __init__(self, numClasses: int):
        """Construct the custom SqueezeNet feature extractor and PSD head."""
        super().__init__()
        self.numClasses = numClasses
        self.conv1 = keras.layers.Conv2D(96, 7, strides=2, activation="relu", padding="same")
        self.pool1 = keras.layers.MaxPooling2D(3, strides=2, padding="same")
        self.fire2 = FireModule(16, 64)
        self.fire3 = FireModule(16, 64)
        self.fire4 = FireModule(32, 128)
        self.pool4 = keras.layers.MaxPooling2D(3, strides=2, padding="same")
        self.fire5 = FireModule(32, 128)
        self.fire6 = FireModule(48, 192)
        self.fire7 = FireModule(48, 192)
        self.fire8 = FireModule(64, 256)
        self.pool8 = keras.layers.MaxPooling2D(3, strides=2, padding="same")
        self.fire9 = FireModule(64, 256)
        self.dropout = keras.layers.Dropout(0.5)
        self.gap = keras.layers.GlobalAveragePooling2D()
        self.outputLayer = keras.layers.Dense(numClasses, activation="softmax")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Extract Fire-module features and predict a normalized PSD vector."""
        x = self.pool1(self.conv1(inputs))
        x = self.pool4(self.fire4(self.fire3(self.fire2(x))))
        x = self.pool8(self.fire8(self.fire7(self.fire6(self.fire5(x)))))
        x = self.fire9(x)
        x = self.dropout(x, training=training)
        return self.outputLayer(self.gap(x))


class ResNet50(BaseModel):
    """ResNet50 backbone, global average pooling, 0.3 dropout, softmax PSD."""

    def __init__(self, numClasses: int, weights: str | None = None):
        """Initialize the ResNet50 backbone and preserve the existing head."""
        super().__init__()
        self.numClasses = numClasses
        self.weightsInitialization = weights
        self.resNet50 = keras.applications.ResNet50(include_top=False, weights=weights,
                                                    input_shape=(512, 512, 3))
        self.pool = keras.layers.GlobalAveragePooling2D()
        self.dropout = keras.layers.Dropout(0.3)
        self.outputLayer = keras.layers.Dense(numClasses, activation="softmax")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Forward training mode to BatchNorm and dropout; return PSD vector."""
        x = self.pool(self.resNet50(inputs, training=training))
        return self.outputLayer(self.dropout(x, training=training))


class ConvBlock(keras.layers.Layer):
    """Two same-padded 3x3 ReLU convolutions for the retained U-Net."""

    def __init__(self, filters: int):
        """Create two convolutions with the specified output channel count."""
        super().__init__()
        self.conv1 = keras.layers.Conv2D(filters, 3, padding="same", activation="relu")
        self.conv2 = keras.layers.Conv2D(filters, 3, padding="same", activation="relu")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Preserve spatial resolution while extracting features."""
        return self.conv2(self.conv1(inputs))


class UNet(BaseModel):
    """Retained U-Net encoder-decoder with pixel-wise sigmoid output.

    This architecture produces spatial maps (B,H,W,numClasses), not a PSD
    vector. It is excluded from direct PSD regression and current training.
    Input height and width should be divisible by 16 for skip connections.
    """

    def __init__(self, numClasses: int):
        """Construct the original four-level U-Net with skip connections."""
        super().__init__()
        self.numClasses = numClasses
        self.enc1, self.pool1 = ConvBlock(64), keras.layers.MaxPooling2D()
        self.enc2, self.pool2 = ConvBlock(128), keras.layers.MaxPooling2D()
        self.enc3, self.pool3 = ConvBlock(256), keras.layers.MaxPooling2D()
        self.enc4, self.pool4 = ConvBlock(512), keras.layers.MaxPooling2D()
        self.bridge = ConvBlock(1024)
        self.up4, self.dec4 = keras.layers.Conv2DTranspose(512, 2, strides=2, padding="same"), ConvBlock(512)
        self.up3, self.dec3 = keras.layers.Conv2DTranspose(256, 2, strides=2, padding="same"), ConvBlock(256)
        self.up2, self.dec2 = keras.layers.Conv2DTranspose(128, 2, strides=2, padding="same"), ConvBlock(128)
        self.up1, self.dec1 = keras.layers.Conv2DTranspose(64, 2, strides=2, padding="same"), ConvBlock(64)
        self.outputLayer = keras.layers.Conv2D(numClasses, 1, activation="sigmoid")

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """Run encoder, bottleneck, and skip-connected decoder in order."""
        e1 = self.enc1(inputs, training=training)
        e2 = self.enc2(self.pool1(e1), training=training)
        e3 = self.enc3(self.pool2(e2), training=training)
        e4 = self.enc4(self.pool3(e3), training=training)
        b = self.bridge(self.pool4(e4), training=training)
        d4 = self.dec4(tf.concat([self.up4(b), e4], axis=-1), training=training)
        d3 = self.dec3(tf.concat([self.up3(d4), e3], axis=-1), training=training)
        d2 = self.dec2(tf.concat([self.up2(d3), e2], axis=-1), training=training)
        d1 = self.dec1(tf.concat([self.up1(d2), e1], axis=-1), training=training)
        return self.outputLayer(d1)


class ModelFactory:
    """Registry for constructing architectures with optional ImageNet weights.

    All direct PSD models expose numClasses softmax outputs. U-Net is retained
    in the registry but must be excluded by the training/inference pipelines.
    """

    _models = {
        "alexnet": AlexNet, "vgg19": VGG19, "inceptionv3": InceptionV3,
        "resnet50": ResNet50, "densenet121": DenseNet121,
        "xception": Xception, "nasnet": NASNet,
        "mobilenetv2": MobileNetV2, "efficientnetb0": EfficientNetB0,
        "squeezenet": SqueezeNet, "unet": UNet,
    }
    _pretrainedModels = {
        "vgg19", "inceptionv3", "resnet50", "densenet121", "xception",
        "nasnet", "mobilenetv2", "efficientnetb0",
    }

    @staticmethod
    def createModel(modelName: str, numClasses: int,
                    weights: str | None = None) -> keras.Model:
        """Instantiate a registered architecture.

        Args:
            modelName: Case-insensitive architecture identifier.
            numClasses: Positive output dimension.
            weights: None for random or 'imagenet' for supported backbones.
        Returns:
            keras.Model: New model instance, not yet trained.
        Raises:
            ValueError: Unknown model, output dimension, or weight strategy.
        """
        if not isinstance(modelName, str):
            raise ValueError("modelName must be a string")
        name = modelName.strip().lower()
        if name not in ModelFactory._models:
            raise ValueError(f"Unsupported model: {modelName}")
        if type(numClasses) is not int or numClasses <= 0:
            raise ValueError("numClasses must be a positive integer")
        if weights not in (None, "imagenet"):
            raise ValueError("weights must be None or 'imagenet'")
        if weights == "imagenet" and name not in ModelFactory._pretrainedModels:
            raise ValueError(f"ImageNet weights unavailable for {name}")
        cls = ModelFactory._models[name]
        if name in ModelFactory._pretrainedModels:
            return cls(numClasses=numClasses, weights=weights)
        return cls(numClasses=numClasses)


def loadModel(modelName: str, modelWeightsPath: str, numClasses: int) -> keras.Model:
    """Reconstruct a model from a weight-only checkpoint for inference.

    Rebuild with random initialization, run a dummy 512x512 RGB input to create
    subclassed variables, then load the trained weights. The dummy input is
    only for building variables, not for model-specific image preprocessing.

    Args:
        modelName: Name registered in ModelFactory.
        modelWeightsPath: Existing weight-only checkpoint path.
        numClasses: Output dimension used when saving the checkpoint.
    Returns:
        keras.Model: Reconstructed model with trained weights loaded.
    Raises:
        FileNotFoundError: Checkpoint does not exist.
        ValueError: Architecture/configuration is invalid or incompatible.
    """
    if not isinstance(modelWeightsPath, (str, os.PathLike)) or not os.path.isfile(modelWeightsPath):
        raise FileNotFoundError(f"Model weights not found: {modelWeightsPath}")
    model = ModelFactory.createModel(modelName, numClasses, weights=None)
    model(tf.zeros((1, 512, 512, 3), dtype=tf.float32), training=False)
    model.load_weights(modelWeightsPath)
    return model


def verifyWeightRestoration(modelName: str, numClasses: int,
                            checkpointPath: str, seed: int = 42,
                            atol: float = 1e-5, rtol: float = 1e-5) -> dict:
    """Check that a saved weight-only model predicts identically after reload.

    This test deliberately uses random initialization, avoiding an ImageNet
    download. The restored model is built using weights=None. Its predictions
    on the SAME deterministic input must match those before serialization.

    Args:
        modelName: Registered architecture to test.
        numClasses: Number of PSD fractions (or U-Net channels).
        checkpointPath: New path ending in '.weights.h5'; never overwrite an
            existing experimental checkpoint.
        seed: Seed for initialization and test input.
        atol: Absolute tolerance for numerical comparison.
        rtol: Relative tolerance for numerical comparison.
    Returns:
        dict: Model name, maximum absolute difference and pass status.
    Raises:
        FileExistsError: Checkpoint path is already occupied.
        AssertionError: Reloaded predictions differ beyond tolerance.
    """
    if os.path.exists(checkpointPath):
        raise FileExistsError(checkpointPath)
    if not str(checkpointPath).endswith(".weights.h5"):
        raise ValueError("Checkpoint path must end with .weights.h5")
    keras.utils.set_random_seed(seed)
    model = ModelFactory.createModel(modelName, numClasses, weights=None)
    # Small deterministic batch; no architecture-specific input scaling is
    # necessary for this purely numerical before/after restoration test.
    inputs = tf.random.stateless_uniform((1, 512, 512, 3), seed=[seed, 0],
                                         dtype=tf.float32)
    before = model(inputs, training=False).numpy()
    model.save_weights(checkpointPath)
    restored = loadModel(modelName, checkpointPath, numClasses)
    after = restored(inputs, training=False).numpy()
    maximum = float(np.max(np.abs(before - after)))
    passed = bool(np.allclose(before, after, atol=atol, rtol=rtol))
    if not passed:
        raise AssertionError(f"Weight restoration mismatch for {modelName}: {maximum}")
    return {"modelName": modelName, "maxAbsoluteDifference": maximum,
            "passed": passed, "checkpointPath": checkpointPath}


# INTEGRATION TODO:
# 1. Run verifyWeightRestoration for each architecture in the actual Keras
#    environment; do not overwrite real experiment checkpoints.
# 2. Check preprocessing parity between ModelInput.py and prediction.py.
# 3. Preserve the output configuration and initialization strategy per run.
# 4. U-Net remains excluded from direct PSD-vector training/evaluation.
