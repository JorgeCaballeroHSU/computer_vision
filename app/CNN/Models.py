# this files contains the models for the CNN
# ================================================================
# CNN MODELS: METHODOLOGICAL DECISIONS AND PENDING TASKS
# ================================================================
#
# RESEARCH OBJECTIVE
#
# Evaluate whether convolutional neural networks can reliably
# estimate particle-size distributions (PSD) from photographs
# of unconsolidated sandy soils.
#
# The project uses controlled experimental mixtures with known
# nominal grain-size compositions.
#
# The CNNs predict the proportions of the grain-size fractions
# represented in the reference PSD vectors.
#
# ================================================================
# 1. OUTPUT REPRESENTATION
# STATUS: RESOLVED IN MODELS.PY
# ================================================================
#
# DECISION:
# All CNN architectures used for direct PSD regression produce
# normalized grain-size fractions using softmax activation.
#
# The output satisfies:
#
#     predicted_fraction >= 0
#     sum(predicted_fractions) = 1
#
# Softmax is used for compositional regression, not for
# classification of the soil samples.
#
# IMPORTANT:
# The experimental PSD values are entered as percentages.
#
# TODO IN TRAINMODEL.PY:
# Convert reference percentages to fractions by dividing
# by 100 before training.
#
# Validate that the reference fractions are nonnegative
# and sum to approximately 100% before normalization.
#
# TODO IN PREDICTION.PY:
# Convert predicted fractions back to percentages.
#
# Existing checkpoints trained with previous output
# configurations must remain distinguishable from
# checkpoints produced by the updated models.
#
# ================================================================
# 2. PRETRAINED WEIGHTS
# STATUS: RESOLVED IN MODELS.PY
# ================================================================
#
# DECISION:
# CNN architectures with Keras Applications backbones support
# two initialization strategies:
#
#     weights=None
#         Random initialization.
#
#     weights="imagenet"
#         ImageNet-pretrained backbone initialization.
#
# Supported architectures:
#
# - VGG19
# - InceptionV3
# - DenseNet121
# - Xception
# - NASNetMobile
# - MobileNetV2
# - EfficientNetB0
# - ResNet50
#
# AlexNet and SqueezeNet currently support random
# initialization only.
#
# U-Net is excluded from the current PSD regression comparison.
#
# The pretrained backbone and randomly initialized backbone
# must use the same architecture and prediction head when
# investigating the effect of pretraining.
#
# TODO IN TRAINING.HTML:
# Add a frontend control allowing the user to select
# random or ImageNet initialization.
#
# TODO IN MAIN.PY:
# Include the selected initialization strategy in
# the training request.
#
# TODO IN TRAINMODEL.PY:
# Pass the selected strategy to ModelFactory.
#
# Record the initialization strategy in the experiment
# configuration and database.
#
# Ensure that repeated experiments do not unintentionally
# overwrite previous results.
#
# ================================================================
# 3. FEATURE AGGREGATION
# STATUS: RESOLVED - NO MODIFICATION REQUIRED
# ================================================================
#
# DECISION:
# Preserve the existing feature aggregation methods.
#
# Some models use Flatten.
# Others use GlobalAveragePooling2D.
#
# These differences are accepted as part of the selected
# model implementations.
#
# IMPORTANT:
# Comparisons concern the complete CNN implementations,
# including their convolutional backbones and prediction heads.
#
# Differences in predictive performance cannot automatically
# be attributed exclusively to the convolutional backbone.
#
# No additional architectural modifications are planned.
#
# ================================================================
# 4. INPUT PREPROCESSING
# STATUS: DECIDED - IMPLEMENTATION PENDING
# ================================================================
#
# DECISION:
# Image preprocessing will be implemented outside Models.py.
#
# Training and inference must reproduce the same preprocessing.
#
# Each architecture must receive the appropriate input
# representation.
#
# Randomly initialized and ImageNet-pretrained versions
# of the same architecture must use identical preprocessing
# for paired comparisons.
#
# TODO IN TFRECORDER.PY:
# Review the stored image representation and normalization.
#
# TODO IN TRAINMODEL.PY:
# Implement the agreed architecture-specific preprocessing.
#
# TODO IN PREDICTION.PY:
# Apply the same preprocessing used during training.
#
# IMPORTANT:
# Avoid applying normalization twice.
#
# EfficientNetB0 requires particular attention because
# its Keras Applications implementation includes
# preprocessing internally.
#
# ================================================================
# 5. U-NET
# STATUS: POSTPONED - UNRESOLVED
# ================================================================
#
# DECISION:
# Retain the U-Net implementation without redesigning it.
#
# The current U-Net produces spatial prediction maps rather
# than direct PSD vectors.
#
# U-Net will not participate in the current direct
# PSD regression comparison.
#
# Future work may investigate:
#
# - Particle segmentation.
# - Appropriate segmentation targets.
# - Pixel-wise model evaluation.
# - Conversion of spatial predictions into PSD estimates.
# - Additional frontend and database requirements.
#
# No further implementation is planned at this stage.
#
# ================================================================
# 6. MODEL RECONSTRUCTION AND REPRODUCIBILITY
# STATUS: IMPLEMENTATION AND VERIFICATION PENDING
# ================================================================
#
# DECISIONS:
#
# 1. ModelFactory reconstructs the selected architecture.
#
# 2. Trained models are restored from weight-only checkpoints.
#
# 3. Reconstruction uses weights=None before loading
#    the saved trained weights.
#
# 4. Model subclasses propagate the training argument
#    to layers with training-dependent behavior.
#
# 5. Weight restoration must be tested using identical inputs.
#
# TODO IN MODELS.PY:
# Ensure that call() methods correctly handle:
#
#     training=True
#     training=False
#     training=None
#
# Ensure that Dropout and Batch Normalization operate
# correctly during training and inference.
#
# TODO: MODEL RESTORATION TEST
#
# For each architecture:
#
# - Create and initialize the model.
# - Save its weights.
# - Reconstruct the architecture.
# - Load the saved weights.
# - Compare predictions using identical input tensors.
#
# Confirm numerical equivalence within an appropriate
# floating-point tolerance.
#
# TODO IN TRAINMODEL.PY:
# Preserve:
#
# - Model architecture and configuration.
# - Initialization strategy.
# - Random seeds.
# - Dataset partition identifiers.
# - Training hyperparameters.
# - Checkpoint information.
# - Relevant software versions.
#
# TODO IN PREDICTION.PY:
# Restore the correct model version and reproduce
# the preprocessing used during training.
#
# ================================================================
# 7. EXPERIMENTAL COMPARISON
# STATUS: METHODOLOGICAL DECISIONS ESTABLISHED
# ================================================================
#
# The project will compare:
#
# A. CNN implementations under random initialization.
#
# B. CNN implementations using ImageNet initialization
#    where pretrained weights are available.
#
# C. Random versus ImageNet initialization within
#    the same CNN architecture.
#
# The current planning estimate is approximately
# 14,400 final 512x512 image tiles, including augmentation.
#
# These images originate from 126 physically prepared
# experimental mixtures.
#
# Multiple photographs may represent different surface
# arrangements of the same prepared mixture.
#
# Digital augmentation does not create an independent
# experimental mixture.
#
# IMPORTANT:
# The primary training and validation separation must
# be performed at the physical-mixture level.
#
# Different photographs, tiles, and augmentations originating
# from the same mixture must remain in the same partition
# for evaluation of generalization to unseen mixtures.
#
# The same dataset partitions should be used when comparing
# different CNN configurations.
#
# ================================================================
# GENERAL RESEARCH LIMITATION
# ================================================================
#
# CNN performance depends on several factors, including:
#
# - Architecture.
# - Weight initialization.
# - Prediction head.
# - Input preprocessing.
# - Training configuration.
# - Dataset composition.
# - Random initialization and training variability.
#
# Differences in performance must therefore be interpreted
# in relation to the complete experimental configuration.
#
# Successfully training a CNN does not establish that
# image texture contains sufficient information for
# reliable PSD estimation.
#
# Establishing that relationship remains a central
# objective of the research.
#
# ================================================================


# imports required libraries
import tensorflow as tf
import keras
import os


# defines the base model class that will be inherited by all the other models. It contains the common properties and methods for all the models, such as the training method.
class BaseModel(keras.Model):

    # space for the properties of the class
    def fitModel(self, trainDataset: tf.data.Dataset, valDataset: tf.data.Dataset, epochs: int, checkpoint: keras.callbacks.ModelCheckpoint)-> tf.keras.callbacks.History:
        '''trains the model on the training dataset and validates it on the validation dataset for a specified number of epochs and saves the best model using the specified checkpoint
        Args:
            trainDataset: the training dataset to be used for training the model
            valDataset: the validation dataset to be used for validating the model during training
            epochs: the number of epochs to train the model for
            checkpoint: the checkpoint to be used for saving the best model during training
        Returns:
            history: the history of the training process
        '''

        # compiles the model with the Adam optimizer, categorical cross-entropy loss, and accuracy metric
        self.compile(
            optimizer="adam",
            loss="mse",#"categorical_crossentropy",
            metrics=["mae","mse"]
        )

        # trains the model on the training dataset and validates it on the validation dataset for the specified number of epochs and saves the best model using the specified checkpoint
        try:
            history = self.fit(
                trainDataset,
                validation_data=valDataset,
                epochs=epochs,
                callbacks=[checkpoint]
            )
        except Exception as e:
            print(type(e))
            print(f"Error during model training: {e}")
            raise e


        # resturns history of the training process
        return history

class FireModule(keras.layers.Layer):

    """
    Fire module based on the SqueezeNet architecture.

    The module extracts image features through two stages:

    1. Squeeze:
       A 1x1 convolution reduces the number of feature channels,
       limiting the computational cost of subsequent operations.

    2. Expand:
       Two parallel convolutional branches extract features:
       - 1x1 convolution: combines information across channels.
       - 3x3 convolution: captures local spatial patterns.

    The outputs of both branches are concatenated along the
    channel dimension.

    In the soil particle-size distribution (PSD) project, this
    module can help extract visual features related to particle
    boundaries, textures, and spatial arrangements.

    Note:
        The module does not directly estimate grain sizes or PSD.
        It produces feature maps that subsequent network layers
        can use for regression.

    Args:
        squeezeFilters (int):
            Number of convolutional filters in the squeeze layer.

        expandFilters (int):
            Number of filters in each expand branch.
            The concatenated output contains 2 * expandFilters channels.
    """

    def __init__(self, squeezeFilters: int, expandFilters: int):
        """
        Initialize the convolutional layers of the Fire module.

        Args:
            squeezeFilters (int):
                Number of filters used to reduce the channel dimension.

            expandFilters (int):
                Number of filters used in each expansion branch.
        """
        
        super().__init__()

        # Squeeze stage:
        # Reduce the number of feature channels using a 1x1 convolution.
        self.squeeze = keras.layers.Conv2D(
            squeezeFilters,
            kernel_size=1,
            activation="relu",
            padding="same"
        )

        # Expand stage, branch 1:
        # Use a 1x1 convolution to learn combinations of features
        # without increasing the spatial receptive field.
        self.expand1x1 = keras.layers.Conv2D(
            expandFilters,
            kernel_size=1,
            activation="relu",
            padding="same"
        )

        # Expand stage, branch 2:
        # Use a 3x3 convolution to capture local spatial patterns,
        # such as edges, textures, and particle boundaries.
        self.expand3x3 = keras.layers.Conv2D(
            expandFilters,
            kernel_size=3,
            activation="relu",
            padding="same"
        )

        # Combine the feature maps from both expansion branches
        # along the channel dimension.
        self.concat = keras.layers.Concatenate()

    def call(
        self,
        inputs: tf.Tensor,
        training: bool | None = None
    ) -> tf.Tensor:
        """
        Perform the forward pass through the Fire module.

        Args:
            inputs (tf.Tensor):
                Input feature maps with shape:
                (batch_size, height, width, channels).

        Returns:
            tf.Tensor:
                Concatenated feature maps with shape:
                (batch_size, height, width, 2 * expandFilters).

                Spatial dimensions are preserved because all
                convolutions use padding="same" and stride=1.
        """
        
        # Step 1: Reduce the number of feature channels.
        x = self.squeeze(inputs)

        # Step 2: Extract features through two parallel branches.
        e1 = self.expand1x1(x)
        e3 = self.expand3x3(x)

        # Step 3: Concatenate both outputs into one feature tensor.
        return self.concat([e1, e3])
    
class AlexNet(BaseModel):
    """
    Convolutional Neural Network based on the AlexNet architecture.

    The network consists of three main stages:

    1. Convolutional feature extraction:
       Five convolutional layers extract hierarchical visual features.
       Max-pooling layers progressively reduce the spatial dimensions
       of the feature maps.

    2. Fully connected layers:
       Two dense layers combine the extracted features to learn
       relationships relevant to the prediction task.
       Dropout is applied to reduce overfitting during training.

    3. Output layer:
       A final dense layer with softmax activation produces a
       probability distribution over the specified output classes.

    In the soil particle-size distribution (PSD) project, the
    convolutional layers can learn visual characteristics such as
    particle boundaries, textures, and spatial arrangements.

    However, the ability to extract these features does not
    necessarily imply that the model can reliably estimate PSD.

    Args:
        numClasses (int):
            Number of output classes in the classification task.

    Note:
        This implementation uses softmax activation and is therefore
        configured for classification.

        If the objective is to estimate continuous PSD values,
        the output layer and potentially the loss function must
        be adapted to the regression task.
    """

    def __init__(self, numClasses: int):
        """
        Initialize the AlexNet architecture.

        Args:
            numClasses (int):
                Number of output neurons in the final classification layer.
        """
        super(AlexNet, self).__init__()

        # Store the number of output classes.
        self.numClasses = numClasses

        # ---------------------------------------------------------
        # Convolutional feature extraction
        # ---------------------------------------------------------

        # First convolutional layer:
        # Applies 96 filters of size 11x11 with stride 4.
        # Extracts initial visual features while reducing
        # the spatial resolution of the input image.
        self.conv1 = keras.layers.Conv2D(
            filters=96,
            kernel_size=(11, 11),
            strides=4,
            activation="relu"
        )

        # First max-pooling layer:
        # Reduces spatial dimensions by selecting the maximum
        # activation within each 3x3 pooling window.
        self.pool1 = keras.layers.MaxPooling2D(
            pool_size=(3, 3),
            strides=2
        )

        # Second convolutional layer:
        # Uses 256 filters of size 5x5 to learn more complex
        # combinations of the previously extracted features.
        self.conv2 = keras.layers.Conv2D(
            filters=256,
            kernel_size=(5, 5),
            strides=1,
            activation="relu",
            padding="same"
        )

        # Second max-pooling layer:
        # Further reduces the spatial resolution of feature maps.
        self.pool2 = keras.layers.MaxPooling2D(
            pool_size=(3, 3),
            strides=2
        )

        # Third convolutional layer:
        # Uses 384 filters of size 3x3 to extract increasingly
        # complex spatial patterns.
        self.conv3 = keras.layers.Conv2D(
            filters=384,
            kernel_size=(3, 3),
            strides=1,
            activation="relu",
            padding="same"
        )

        # Fourth convolutional layer:
        # Further processes the extracted feature representations.
        self.conv4 = keras.layers.Conv2D(
            filters=384,
            kernel_size=(3, 3),
            strides=1,
            activation="relu",
            padding="same"
        )

        # Fifth convolutional layer:
        # Produces the final convolutional feature maps before
        # the fully connected layers.
        self.conv5 = keras.layers.Conv2D(
            filters=256,
            kernel_size=(3, 3),
            strides=1,
            activation="relu",
            padding="same"
        )

        # Final max-pooling layer:
        # Reduces the spatial dimensions of the feature maps.
        self.pool5 = keras.layers.MaxPooling2D(
            pool_size=(3, 3),
            strides=2
        )

        # ---------------------------------------------------------
        # Fully connected layers
        # ---------------------------------------------------------

        # Convert the multidimensional feature maps into
        # a one-dimensional feature vector for each image.
        self.flatten = keras.layers.Flatten()

        # First fully connected layer:
        # Combines the extracted visual features using 4096 neurons.
        self.fc6 = keras.layers.Dense(
            units=4096,
            activation="relu"
        )

        # Dropout layer:
        # Randomly sets 50% of the input units to zero during
        # training to reduce overfitting.
        self.dropout6 = keras.layers.Dropout(rate=0.5)

        # Second fully connected layer:
        # Learns additional combinations of the extracted features.
        self.fc7 = keras.layers.Dense(
            units=4096,
            activation="relu"
        )

        # Apply dropout again to reduce overfitting.
        self.dropout7 = keras.layers.Dropout(rate=0.5)

        # ---------------------------------------------------------
        # Output layer
        # ---------------------------------------------------------

        # Classification layer:
        # Produces one probability per class using softmax.
        # The probabilities sum to 1 for each input image.
        self.fc8 = keras.layers.Dense(
            units=self.numClasses,
            activation="softmax"
        )

    def get_config(self):
        """
        Return the configuration of the model.

        Extends the configuration inherited from BaseModel
        by including the number of output classes.

        Returns:
            dict:
                Dictionary containing the model configuration,
                including the numClasses parameter.
        """

        # Retrieve the configuration from the parent class.
        config = super().get_config()

        # Include the number of output classes.
        config.update({"numClasses": self.numClasses})

        return config

    def call(
        self,
        inputs: tf.Tensor,
        training: bool | None = None
    ) -> tf.Tensor:
        """
        Perform a forward pass through AlexNet.

        Args:
            inputs (tf.Tensor):
                Batch of RGB input images.

            training (bool | None):
                Controls the behavior of dropout layers.

        Returns:
            tf.Tensor:
                Normalized PSD fractions with shape
                (batch_size, numClasses).
        """

        # Extract convolutional features.
        x = self.conv1(inputs)
        x = self.pool1(x)

        x = self.conv2(x)
        x = self.pool2(x)

        x = self.conv3(x)
        x = self.conv4(x)
        x = self.conv5(x)

        x = self.pool5(x)

        # Flatten the extracted feature maps.
        x = self.flatten(x)

        # First fully connected layer.
        x = self.fc6(x)

        # Apply dropout only during training.
        x = self.dropout6(
            x,
            training=training
        )

        # Second fully connected layer.
        x = self.fc7(x)

        # Apply the second dropout operation.
        x = self.dropout7(
            x,
            training=training
        )

        # Predict normalized PSD fractions.
        return self.fc8(x)

# defines the convolutional neural network VGG19 model
class VGG19(BaseModel):
    """
    Convolutional Neural Network based on the VGG19 architecture.

    The model consists of three main components:

    1. Convolutional backbone:
       Uses the VGG19 architecture to extract hierarchical
       visual features from input images.

       The backbone contains 16 convolutional layers organized
       into five blocks, followed by max-pooling operations.

    2. Global Average Pooling:
       Reduces each feature map to a single value by averaging
       its spatial dimensions.

       This produces a compact feature representation without
       requiring the original fully connected layers of VGG19.

    3. Regression output layer:
       A fully connected layer with linear activation produces
       the final predictions.

    In the soil particle-size distribution (PSD) project, the
    convolutional backbone can learn visual characteristics
    potentially associated with particle sizes, boundaries,
    textures, and spatial arrangements.

    The model is configured for regression, allowing it to
    predict continuous values representing the PSD.

    Args:
        numClasses (int):
            Number of output values predicted by the model.
            For PSD regression, this corresponds to the number
            of target values used to represent the distribution.

    Note:
        The backbone is initialized with random weights
        (weights=None), meaning that the model is trained
        from scratch rather than using pretrained ImageNet weights.

        The linear output activation does not constrain predictions
        to physically valid PSD values.
    """

    def __init__(
        self,
        numClasses: int,
        weights: str | None = None
    ):
        """
        Initialize the VGG19 architecture.

        Args:
            numClasses (int):
                Number of predicted PSD fractions.

            weights (str | None):
                Backbone initialization strategy.

                - "imagenet": Use pretrained ImageNet weights.
                - None: Initialize weights randomly.

                Defaults to None to preserve the original behavior.
        """

        super().__init__()

        self.numClasses = numClasses
        self.weightsInitialization = weights

        # ---------------------------------------------------------
        # Convolutional feature extraction
        # ---------------------------------------------------------

        # Initialize the VGG19 convolutional backbone.
        #
        # include_top=False:
        # Excludes the original fully connected classification
        # layers of VGG19.
        #
        # weights=None:
        # Initializes the network with random weights instead
        # of using pretrained weights.
        #
        # input_shape=(512, 512, 3):
        # Specifies RGB input images with a resolution of 512x512.
        self.backbone = keras.applications.VGG19(
            include_top=False,
            weights=weights,
            input_shape=(512, 512, 3)
        )

        # ---------------------------------------------------------
        # Feature aggregation
        # ---------------------------------------------------------

        # Global Average Pooling:
        # Computes the average value of each feature map across
        # its spatial dimensions.
        #
        # For a 512x512 input image, the VGG19 backbone produces
        # feature maps with shape (16, 16, 512).
        #
        # This layer transforms them into a vector of 512 features,
        # reducing the number of parameters required by the
        # subsequent output layer.
        self.pool = keras.layers.GlobalAveragePooling2D()

        # ---------------------------------------------------------
        # Regression output layer
        # ---------------------------------------------------------

        # Fully connected regression layer:
        # Maps the extracted feature vector to the desired
        # number of continuous output values.
        #
        # Predict normalized grain-size fractions.
        # Softmax ensures nonnegative outputs that sum to 1.
        self.outputLayer = keras.layers.Dense(
            numClasses,
            activation="softmax" 
        )

    def call(
        self,
        inputs: tf.Tensor,
        training: bool | None = None
    ) -> tf.Tensor:
        """
        Perform a forward pass through the VGG19 model.

        Args:
            inputs (tf.Tensor):
                Batch of RGB input images with shape:
                (batch_size, 512, 512, 3).
            
            training (bool | None): 
                Controls training-dependent behavior within the
                convolutional backbone.

        Returns:
            tf.Tensor:
                Predicted continuous values with shape:
                (batch_size, numClasses).

                For PSD regression, these values represent
                the predicted grain-size distribution targets.
        """

        # Step 1: Extract hierarchical visual features
        # using the VGG19 convolutional backbone.
        x = self.backbone(inputs, training=training)

        # Step 2: Average each feature map across its spatial
        # dimensions to obtain a compact feature vector.
        x = self.pool(x)

        # Step 3: Map the extracted features to the
        # continuous regression outputs.
        x = self.outputLayer(x)

        return x

    
class InceptionV3(BaseModel):
    """
    Convolutional Neural Network based on the InceptionV3 architecture.

    The model consists of three main components:

    1. Convolutional backbone:
       Uses the pretrained InceptionV3 architecture to extract
       hierarchical visual features from input images.

       InceptionV3 employs convolutional branches with different
       receptive fields, allowing the network to learn visual
       patterns at multiple spatial scales.

    2. Feature flattening:
       Converts the multidimensional feature maps produced by
       the backbone into a one-dimensional feature vector.

    3. Output layer:
       A fully connected layer with softmax activation produces
       a probability distribution over the specified outputs.

    In the soil particle-size distribution (PSD) project, the
    convolutional backbone may extract visual characteristics
    associated with particle boundaries, textures, and spatial
    arrangements at different scales.

    However, extracting these features does not necessarily
    imply that the model can reliably estimate the PSD.

    Args:
        numClasses (int):
            Number of output neurons in the final layer.

            For classification, this corresponds to the number
            of classes.

            For PSD estimation, it may correspond to the number
            of grain-size fractions represented in the output.

    Note:
        The backbone uses pretrained ImageNet weights.

        The softmax activation constrains the output values
        to be nonnegative and sum to 1.

        This may be suitable for predicting normalized grain-size
        fractions, but not directly for unconstrained regression
        or cumulative passing percentages.
    """

    def __init__(
        self,
        numClasses: int,
        weights: str | None = "imagenet"
    ):
        """
        Initialize the InceptionV3 model.

        Args:
            numClasses (int):
                Number of output neurons in the final layer.
        """
        super(InceptionV3, self).__init__()

        # Store the number of output values.
        self.numClasses = numClasses
        self.weightsInitialization = weights

        # ---------------------------------------------------------
        # Convolutional feature extraction
        # ---------------------------------------------------------

        # Initialize the InceptionV3 convolutional backbone.
        #
        # include_top=False:
        # Excludes the original fully connected classification
        # layers of InceptionV3.
        #
        # weights="imagenet":
        # Loads weights pretrained on the ImageNet dataset.
        # These weights provide an initial feature representation
        # that can be adapted to the soil image dataset.
        #
        # input_shape=(512, 512, 3):
        # Specifies RGB input images with a resolution of 512x512.
        self.inceptionV3 = keras.applications.InceptionV3(
            include_top=False,
            weights=weights,
            input_shape=(512, 512, 3)
        )

        # ---------------------------------------------------------
        # Feature transformation
        # ---------------------------------------------------------

        # Flatten layer:
        # Converts the multidimensional feature maps generated
        # by InceptionV3 into a one-dimensional feature vector.
        #
        # Unlike Global Average Pooling, flattening preserves
        # the spatial positions of the extracted features.
        #
        # However, this produces a considerably larger feature
        # vector and increases the number of parameters in
        # the subsequent fully connected layer.
        self.flatten = keras.layers.Flatten()

        # ---------------------------------------------------------
        # Output layer
        # ---------------------------------------------------------

        # Fully connected output layer:
        # Maps the extracted feature vector to the specified
        # number of output values.
        #
        # Softmax converts the outputs into normalized values
        # between 0 and 1, with their sum equal to 1.
        self.fc = keras.layers.Dense(
            units=self.numClasses,
            activation="softmax"
        )

    def call(
        self,
        inputs: tf.Tensor,
        training: bool | None = None
    ) -> tf.Tensor:
        """
        Perform a forward pass through InceptionV3.

        Args:
            inputs (tf.Tensor):
                Batch of RGB images.

            training (bool | None):
                Controls training-dependent behavior
                within the convolutional backbone.

        Returns:
            tf.Tensor:
                Normalized PSD fractions.
        """

        # Extract multiscale convolutional features.
        x = self.inceptionV3(
            inputs,
            training=training
        )

        # Preserve the existing feature aggregation method.
        x = self.flatten(x)

        # Predict normalized PSD fractions.
        return self.fc(x)
    
class DenseNet121(BaseModel):
    """
    Convolutional Neural Network based on the DenseNet121 architecture.

    The model consists of three main components:

    1. Convolutional backbone:
       Uses the pretrained DenseNet121 architecture to extract
       hierarchical visual features from input images.

       DenseNet121 employs dense connections, where each layer
       receives feature maps from all preceding layers within
       the same dense block.

       These connections encourage feature reuse and facilitate
       gradient propagation during training.

    2. Feature flattening:
       Converts the multidimensional feature maps produced by
       the backbone into a one-dimensional feature vector.

       Unlike Global Average Pooling, flattening preserves
       the spatial organization of the extracted features
       in the resulting vector.

    3. Output layer:
       A fully connected layer with softmax activation produces
       normalized predictions across the specified outputs.

    In the soil particle-size distribution (PSD) project, the
    convolutional backbone may learn visual characteristics
    associated with particle boundaries, textures, grain sizes,
    and spatial arrangements.

    However, extracting these features does not necessarily
    imply that the model can reliably estimate the PSD.

    Args:
        numClasses (int):
            Number of output neurons in the final layer.

            For classification, this corresponds to the number
            of classes.

            For PSD estimation, it may correspond to the number
            of grain-size fractions represented in the output.

    Note:
        The backbone uses weights pretrained on ImageNet.

        The softmax activation constrains the predictions to
        nonnegative values that sum to 1.

        This may be suitable for predicting normalized grain-size
        fractions, but not directly for cumulative passing
        percentages.
    """

    def __init__(
        self,
        numClasses: int,
        weights: str | None = "imagenet"
    ):
        """
        Initialize the DenseNet121 model.

        Args:
            numClasses (int):
                Number of output neurons in the final layer.
        """
        super(DenseNet121, self).__init__()

        # Store the number of output values.
        self.numClasses = numClasses
        self.weightsInitialization = weights

        # ---------------------------------------------------------
        # Convolutional feature extraction
        # ---------------------------------------------------------

        # Initialize the DenseNet121 convolutional backbone.
        #
        # include_top=False:
        # Excludes the original classification layers.
        #
        # weights="imagenet":
        # Loads weights pretrained on the ImageNet dataset.
        # These weights provide an initial feature representation
        # that can be adapted to the soil image dataset.
        #
        # input_shape=(512, 512, 3):
        # Specifies RGB input images with a resolution of 512x512.
        self.denseNet121 = keras.applications.DenseNet121(
            include_top=False,
            weights=weights,
            input_shape=(512, 512, 3)
        )

        # ---------------------------------------------------------
        # Feature transformation
        # ---------------------------------------------------------

        # Flatten layer:
        # Converts the multidimensional feature maps generated
        # by DenseNet121 into a one-dimensional feature vector.
        #
        # For a 512x512 input image, the backbone produces
        # feature maps with shape (16, 16, 1024).
        #
        # Flattening transforms these into a vector containing
        # 262,144 features per image.
        #
        # This preserves the individual spatial feature values,
        # but increases the number of parameters required by
        # the subsequent fully connected layer.
        self.flatten = keras.layers.Flatten()

        # ---------------------------------------------------------
        # Output layer
        # ---------------------------------------------------------

        # Fully connected output layer:
        # Maps the extracted feature vector to the specified
        # number of output values.
        #
        # Softmax produces normalized predictions between
        # 0 and 1, with their sum equal to 1.
        self.fc = keras.layers.Dense(
            units=self.numClasses,
            activation="softmax"
        )

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """
        Perform a forward pass through the DenseNet121 model.

        Args:
            inputs (tf.Tensor):
                Batch of RGB input images with shape:
                (batch_size, 512, 512, 3).

        Returns:
            tf.Tensor:
                Output tensor with shape:
                (batch_size, numClasses).

                Each output value is between 0 and 1, and
                the values sum to 1 for each input image.
        """

        # Step 1: Extract hierarchical visual features
        # using the pretrained DenseNet121 backbone.
        x = self.denseNet121(inputs, training=training)

        # Step 2: Convert the extracted feature maps into
        # a one-dimensional feature vector.
        x = self.flatten(x)

        # Step 3: Generate normalized output predictions.
        x = self.fc(x)

        return x

class Xception(BaseModel):
    """
    Convolutional Neural Network based on the Xception architecture.

    The model consists of three main components:

    1. Convolutional backbone:
       Uses the pretrained Xception architecture to extract
       hierarchical visual features from input images.

       Xception is based on depthwise separable convolutions,
       which separate spatial feature extraction from the
       combination of information across feature channels.

       The architecture also employs residual connections
       to facilitate gradient propagation during training.

    2. Feature flattening:
       Converts the multidimensional feature maps produced by
       the backbone into a one-dimensional feature vector.

       This retains the individual spatial feature values
       but increases the number of parameters required by
       the subsequent fully connected layer.

    3. Output layer:
       A fully connected layer with softmax activation produces
       normalized predictions across the specified outputs.

    In the soil particle-size distribution (PSD) project, the
    convolutional backbone may learn visual characteristics
    associated with particle boundaries, textures, grain sizes,
    and spatial arrangements.

    However, extracting these features does not necessarily
    imply that the model can reliably estimate the PSD.

    Args:
        numClasses (int):
            Number of output neurons in the final layer.

            For classification, this corresponds to the number
            of classes.

            For PSD estimation, it may correspond to the number
            of grain-size fractions represented in the output.

    Note:
        The backbone uses weights pretrained on ImageNet.

        The softmax activation constrains the predictions to
        nonnegative values that sum to 1.

        This may be suitable for predicting normalized grain-size
        fractions, but not directly for cumulative passing
        percentages.
    """

    def __init__(
        self,
        numClasses: int,
        weights: str | None = "imagenet"
    ):
        """
        Initialize the Xception model.

        Args:
            numClasses (int):
                Number of output neurons in the final layer.
            weights (str | None):
                Path to the pretrained weights or 'imagenet'.
        """
        super(Xception, self).__init__()

        # Store the number of output values.
        self.numClasses = numClasses
        self.weightsInitialization = weights

        # ---------------------------------------------------------
        # Convolutional feature extraction
        # ---------------------------------------------------------

        # Initialize the Xception convolutional backbone.
        #
        # include_top=False:
        # Excludes the original classification layers.
        #
        # weights="imagenet":
        # Loads weights pretrained on the ImageNet dataset.
        # These weights provide an initial feature representation
        # that can be adapted to the soil image dataset.
        #
        # input_shape=(512, 512, 3):
        # Specifies RGB input images with a resolution of 512x512.
        self.xception = keras.applications.Xception(
            include_top=False,
            weights=weights,
            input_shape=(512, 512, 3)
        )

        # ---------------------------------------------------------
        # Feature transformation
        # ---------------------------------------------------------

        # Flatten layer:
        # Converts the multidimensional feature maps generated
        # by Xception into a one-dimensional feature vector.
        #
        # For a 512x512 input image, the backbone produces
        # feature maps with shape (16, 16, 2048).
        #
        # Flattening transforms these into a vector containing
        # 524,288 features per image.
        #
        # This retains the individual spatial feature values,
        # but increases the number of parameters required by
        # the subsequent fully connected layer.
        self.flatten = keras.layers.Flatten()

        # ---------------------------------------------------------
        # Output layer
        # ---------------------------------------------------------

        # Fully connected output layer:
        # Maps the extracted feature vector to the specified
        # number of output values.
        #
        # Softmax produces normalized predictions between
        # 0 and 1, with their sum equal to 1.
        self.fc = keras.layers.Dense(
            units=self.numClasses,
            activation="softmax"
        )

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """
        Perform a forward pass through the Xception model.

        Args:
            inputs (tf.Tensor):
                Batch of RGB input images with shape:
                (batch_size, 512, 512, 3).
            training (bool | None):
                Controls training-dependent behavior
                within the convolutional backbone.

        Returns:
            tf.Tensor:
                Output tensor with shape:
                (batch_size, numClasses).

                Each output value is between 0 and 1, and
                the values sum to 1 for each input image.
        """

        # Step 1: Extract hierarchical visual features
        # using the pretrained Xception backbone.
        x = self.xception(inputs, training=training)

        # Step 2: Convert the extracted feature maps into
        # a one-dimensional feature vector.
        x = self.flatten(x)

        # Step 3: Generate normalized output predictions.
        x = self.fc(x)

        return x

class NASNet(BaseModel):
    """
    Convolutional Neural Network based on the NASNetMobile architecture.

    The model consists of three main components:

    1. Convolutional backbone:
       Uses the pretrained NASNetMobile architecture to extract
       hierarchical visual features from input images.

       NASNet (Neural Architecture Search Network) is an architecture
       developed using automated neural architecture search.

       NASNetMobile uses repeated convolutional cells whose
       structures were identified through architecture search.

       These cells are organized into two main types:
       - Normal cells: Extract features while maintaining
         the spatial resolution.
       - Reduction cells: Reduce spatial dimensions while
         increasing the complexity of feature representations.

    2. Feature flattening:
       Converts the multidimensional feature maps produced by
       the backbone into a one-dimensional feature vector.

       This retains the individual spatial feature values
       but increases the number of parameters required by
       the subsequent fully connected layer.

    3. Output layer:
       A fully connected layer with softmax activation produces
       normalized predictions across the specified outputs.

    In the soil particle-size distribution (PSD) project, the
    convolutional backbone may learn visual characteristics
    associated with particle boundaries, textures, grain sizes,
    and spatial arrangements.

    However, extracting these features does not necessarily
    imply that the model can reliably estimate the PSD.

    Args:
        numClasses (int):
            Number of output neurons in the final layer.

            For classification, this corresponds to the number
            of classes.

            For PSD estimation, it may correspond to the number
            of grain-size fractions represented in the output.

    Note:
        This implementation uses NASNetMobile, not NASNetLarge.

        The backbone uses weights pretrained on ImageNet.

        The softmax activation constrains the predictions to
        nonnegative values that sum to 1.

        This may be suitable for predicting normalized grain-size
        fractions, but not directly for cumulative passing
        percentages.
    """

    def __init__(
        self,
        numClasses: int,
        weights: str | None = "imagenet"
    ):
        """
        Initialize the NASNetMobile model.

        Args:
            numClasses (int):
                Number of output neurons in the final layer.
        """
        super(NASNet, self).__init__()

        # Store the number of output values.
        self.numClasses = numClasses
        self.weightsInitialization = weights

        # ---------------------------------------------------------
        # Convolutional feature extraction
        # ---------------------------------------------------------

        # Initialize the NASNetMobile convolutional backbone.
        #
        # include_top=False:
        # Excludes the original classification layers.
        #
        # weights="imagenet":
        # Loads weights pretrained on the ImageNet dataset.
        # These weights provide an initial feature representation
        # that can be adapted to the soil image dataset.
        #
        # input_shape=(512, 512, 3):
        # Specifies RGB input images with a resolution of 512x512.
        self.nasNet = keras.applications.NASNetMobile(
            include_top=False,
            weights=weights,
            input_shape=(512, 512, 3)
        )

        # ---------------------------------------------------------
        # Feature transformation
        # ---------------------------------------------------------

        # Flatten layer:
        # Converts the multidimensional feature maps generated
        # by NASNetMobile into a one-dimensional feature vector.
        #
        # This retains the individual spatial feature values
        # but increases the number of parameters required by
        # the subsequent fully connected layer.
        #
        # Unlike Global Average Pooling, flattening does not
        # average the spatial dimensions of the feature maps.
        self.flatten = keras.layers.Flatten()

        # ---------------------------------------------------------
        # Output layer
        # ---------------------------------------------------------

        # Fully connected output layer:
        # Maps the extracted feature vector to the specified
        # number of output values.
        #
        # Softmax produces normalized predictions between
        # 0 and 1, with their sum equal to 1.
        self.fc = keras.layers.Dense(
            units=self.numClasses,
            activation="softmax"
        )

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """
        Perform a forward pass through the NASNetMobile model.

        Args:
            inputs (tf.Tensor):
                Batch of RGB input images with shape:
                (batch_size, 512, 512, 3).
            training (bool | None):
                Controls training-dependent behavior
                within the convolutional backbone.

        Returns:
            tf.Tensor:
                Output tensor with shape:
                (batch_size, numClasses).

                Each output value is between 0 and 1, and
                the values sum to 1 for each input image.
        """

        # Step 1: Extract hierarchical visual features
        # using the pretrained NASNetMobile backbone.
        x = self.nasNet(inputs, training=training)

        # Step 2: Convert the extracted feature maps into
        # a one-dimensional feature vector.
        x = self.flatten(x)

        # Step 3: Generate normalized output predictions.
        x = self.fc(x)

        return x
    
class MobileNetV2(BaseModel):
    """
    Convolutional Neural Network based on the MobileNetV2 architecture.

    The model consists of three main components:

    1. Convolutional backbone:
       Uses the pretrained MobileNetV2 architecture to extract
       hierarchical visual features from input images.

       MobileNetV2 is designed for computational efficiency
       and uses depthwise separable convolutions and inverted
       residual blocks with linear bottlenecks.

       These operations reduce computational requirements
       while allowing the network to learn complex visual
       representations.

    2. Feature flattening:
       Converts the multidimensional feature maps produced by
       the backbone into a one-dimensional feature vector.

       This retains the individual spatial feature values
       but increases the number of parameters required by
       the subsequent fully connected layer.

    3. Output layer:
       A fully connected layer with softmax activation produces
       normalized predictions across the specified outputs.

    In the soil particle-size distribution (PSD) project, the
    convolutional backbone may learn visual characteristics
    associated with particle boundaries, textures, grain sizes,
    and spatial arrangements.

    However, extracting these features does not necessarily
    imply that the model can reliably estimate the PSD.

    Args:
        numClasses (int):
            Number of output neurons in the final layer.

            For classification, this corresponds to the number
            of classes.

            For PSD estimation, it may correspond to the number
            of grain-size fractions represented in the output.

    Note:
        The backbone uses weights pretrained on ImageNet.

        The softmax activation constrains the predictions to
        nonnegative values that sum to 1.

        This may be suitable for predicting normalized grain-size
        fractions, but not directly for cumulative passing
        percentages.
    """

    def __init__(
        self,
        numClasses: int,
        weights: str | None = "imagenet"
    ):

        """
        Initialize the MobileNetV2 model.

        Args:
            numClasses (int):
                Number of output neurons in the final layer.
            weights (str | None):
                Path to the pretrained weights or 'imagenet'.
        """
        super(MobileNetV2, self).__init__()

        # Store the number of output values.
        self.numClasses = numClasses
        self.weightsInitialization = weights

        # ---------------------------------------------------------
        # Convolutional feature extraction
        # ---------------------------------------------------------

        # Initialize the MobileNetV2 convolutional backbone.
        #
        # include_top=False:
        # Excludes the original classification layers.
        #
        # weights="imagenet":
        # Loads weights pretrained on the ImageNet dataset.
        # These weights provide an initial feature representation
        # that can be adapted to the soil image dataset.
        #
        # input_shape=(512, 512, 3):
        # Specifies RGB input images with a resolution of 512x512.
        self.mobileNetV2 = keras.applications.MobileNetV2(
            include_top=False,
            weights=weights,
            input_shape=(512, 512, 3)
        )

        # ---------------------------------------------------------
        # Feature transformation
        # ---------------------------------------------------------

        # Flatten layer:
        # Converts the multidimensional feature maps generated
        # by MobileNetV2 into a one-dimensional feature vector.
        #
        # For a 512x512 input image, the backbone produces
        # feature maps with shape (16, 16, 1280).
        #
        # Flattening transforms these into a vector containing
        # 327,680 features per image.
        #
        # This retains the individual spatial feature values,
        # but increases the number of parameters required by
        # the subsequent fully connected layer.
        self.flatten = keras.layers.Flatten()

        # ---------------------------------------------------------
        # Output layer
        # ---------------------------------------------------------

        # Fully connected output layer:
        # Maps the extracted feature vector to the specified
        # number of output values.
        #
        # Softmax produces normalized predictions between
        # 0 and 1, with their sum equal to 1.
        self.fc = keras.layers.Dense(
            units=self.numClasses,
            activation="softmax"
        )

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """
        Perform a forward pass through the MobileNetV2 model.

        Args:
            inputs (tf.Tensor):
                Batch of RGB input images with shape:
                (batch_size, 512, 512, 3).
            training (bool | None):
                Controls training-dependent behavior
                within the convolutional backbone.

        Returns:
            tf.Tensor:
                Output tensor with shape:
                (batch_size, numClasses).

                Each output value is between 0 and 1, and
                the values sum to 1 for each input image.
        """

        # Step 1: Extract hierarchical visual features
        # using the pretrained MobileNetV2 backbone.
        x = self.mobileNetV2(inputs, training=training)

        # Step 2: Convert the extracted feature maps into
        # a one-dimensional feature vector.
        x = self.flatten(x)

        # Step 3: Generate normalized output predictions.
        x = self.fc(x)

        return x
    
class EfficientNetB0(BaseModel):
    """
    Convolutional Neural Network based on the EfficientNetB0 architecture.

    The model consists of three main components:

    1. Convolutional backbone:
       Uses the pretrained EfficientNetB0 architecture to extract
       hierarchical visual features from input images.

       EfficientNet uses compound scaling to balance network
       depth, width, and input resolution.

       The architecture employs Mobile Inverted Bottleneck
       Convolution (MBConv) blocks, depthwise separable
       convolutions, and squeeze-and-excitation mechanisms
       to extract features efficiently.

    2. Feature flattening:
       Converts the multidimensional feature maps produced by
       the backbone into a one-dimensional feature vector.

       This retains the individual spatial feature values
       but increases the number of parameters required by
       the subsequent fully connected layer.

    3. Output layer:
       A fully connected layer with softmax activation produces
       normalized predictions across the specified outputs.

    In the soil particle-size distribution (PSD) project, the
    convolutional backbone may learn visual characteristics
    associated with particle boundaries, textures, grain sizes,
    and spatial arrangements.

    However, extracting these features does not necessarily
    imply that the model can reliably estimate the PSD.

    Args:
        numClasses (int):
            Number of output neurons in the final layer.

            For classification, this corresponds to the number
            of classes.

            For PSD estimation, it may correspond to the number
            of grain-size fractions represented in the output.

    Note:
        The backbone uses weights pretrained on ImageNet.

        The softmax activation constrains the predictions to
        nonnegative values that sum to 1.

        This may be suitable for predicting normalized grain-size
        fractions, but not directly for cumulative passing
        percentages.
    """

    def __init__(
            self, 
            numClasses: int, 
            weights: str | None = "imagenet"):
        """
        Initialize the EfficientNetB0 model.

        Args:
            numClasses (int):
                Number of output neurons in the final layer.
            weights (str | None):
                Path to the pretrained weights or 'imagenet'.
        """
        super(EfficientNetB0, self).__init__()

        # Store the number of output values.
        self.numClasses = numClasses
        self.weightsInitialization = weights

        # ---------------------------------------------------------
        # Convolutional feature extraction
        # ---------------------------------------------------------

        # Initialize the EfficientNetB0 convolutional backbone.
        #
        # include_top=False:
        # Excludes the original classification layers.
        #
        # weights="imagenet":
        # Loads weights pretrained on the ImageNet dataset.
        # These weights provide an initial feature representation
        # that can be adapted to the soil image dataset.
        #
        # input_shape=(512, 512, 3):
        # Specifies RGB input images with a resolution of 512x512.
        self.efficientNetB0 = keras.applications.EfficientNetB0(
            include_top=False,
            weights=weights,
            input_shape=(512, 512, 3)
        )

        # ---------------------------------------------------------
        # Feature transformation
        # ---------------------------------------------------------

        # Flatten layer:
        # Converts the multidimensional feature maps generated
        # by EfficientNetB0 into a one-dimensional feature vector.
        #
        # For a 512x512 input image, the backbone produces
        # feature maps with shape (16, 16, 1280).
        #
        # Flattening transforms these into a vector containing
        # 327,680 features per image.
        #
        # This retains the individual spatial feature values,
        # but increases the number of parameters required by
        # the subsequent fully connected layer.
        self.flatten = keras.layers.Flatten()

        # ---------------------------------------------------------
        # Output layer
        # ---------------------------------------------------------

        # Fully connected output layer:
        # Maps the extracted feature vector to the specified
        # number of output values.
        #
        # Softmax produces normalized predictions between
        # 0 and 1, with their sum equal to 1.
        self.fc = keras.layers.Dense(
            units=self.numClasses,
            activation="softmax"
        )

    def call(self, inputs: tf.Tensor, training: bool | None = None) -> tf.Tensor:
        """
        Perform a forward pass through the EfficientNetB0 model.

        Args:
            inputs (tf.Tensor):
                Batch of RGB input images with shape:
                (batch_size, 512, 512, 3).
            training (bool | None):
                Controls training-dependent behavior
                within the convolutional backbone.

        Returns:
            tf.Tensor:
                Output tensor with shape:
                (batch_size, numClasses).

                Each output value is between 0 and 1, and
                the values sum to 1 for each input image.
        """

        # Step 1: Extract hierarchical visual features
        # using the pretrained EfficientNetB0 backbone.
        x = self.efficientNetB0(inputs, training=training)

        # Step 2: Convert the extracted feature maps into
        # a one-dimensional feature vector.
        x = self.flatten(x)

        # Step 3: Generate normalized output predictions.
        x = self.fc(x)

        return x

class SqueezeNet(BaseModel):
    """
    Convolutional Neural Network based on the SqueezeNet architecture.

    The model consists of five main components:

    1. Initial convolution and pooling:
       A convolutional layer extracts initial visual features,
       followed by max pooling to reduce spatial dimensions.

    2. Fire modules:
       Eight Fire modules progressively extract hierarchical
       visual features.

       Each Fire module consists of:
       - Squeeze stage: A 1x1 convolution reduces feature channels.
       - Expand stage: Parallel 1x1 and 3x3 convolutions extract
         complementary feature representations.
       - Concatenation: Combines the outputs of both branches.

       This architecture reduces the number of parameters
       compared with conventional convolutional networks.

    3. Spatial downsampling:
       Max-pooling layers progressively reduce the spatial
       dimensions of the feature maps.

    4. Regularization and feature aggregation:
       Dropout is applied to reduce overfitting, followed by
       Global Average Pooling to produce a compact feature vector.

    5. Regression output:
       A fully connected layer with linear activation produces
       continuous predictions.

    In the soil particle-size distribution (PSD) project, the
    network may learn visual characteristics associated with
    particle boundaries, textures, grain sizes, and spatial
    arrangements.

    However, the ability to extract visual features does not
    necessarily imply that the model can reliably estimate PSD.

    Args:
        numClasses (int):
            Number of output neurons in the final layer.

            For PSD regression, this corresponds to the number
            of target values representing the grain-size
            distribution.

    Note:
        This implementation uses randomly initialized layers
        rather than pretrained weights.

        The linear output activation does not constrain predictions
        to physically valid PSD values.

        The model requires the FireModule class to be defined
        before initialization.
    """

    def __init__(self, numClasses: int):
        """
        Initialize the SqueezeNet architecture.

        Args:
            numClasses (int):
                Number of continuous output values predicted
                by the regression layer.
        """
        super(SqueezeNet, self).__init__()

        # Store the number of output values.
        self.numClasses = numClasses

        # ---------------------------------------------------------
        # Initial convolutional feature extraction
        # ---------------------------------------------------------

        # First convolutional layer:
        # Applies 96 filters of size 7x7 with stride 2.
        #
        # Extracts initial visual features while reducing
        # the spatial resolution of the input image.
        #
        # ReLU introduces nonlinearity, while "same" padding
        # preserves the expected output dimensions for stride 2.
        self.conv1 = keras.layers.Conv2D(
            96,
            kernel_size=7,
            strides=2,
            activation="relu",
            padding="same"
        )

        # First max-pooling layer:
        # Reduces spatial dimensions by selecting the maximum
        # activation within each 3x3 pooling window.
        self.pool1 = keras.layers.MaxPooling2D(
            pool_size=3,
            strides=2,
            padding="same"
        )

        # ---------------------------------------------------------
        # Fire modules 2-4
        # ---------------------------------------------------------

        # Fire module 2:
        # Squeeze: 16 filters.
        # Expand: 64 filters in each branch.
        # Output: 128 feature channels.
        self.fire2 = FireModule(16, 64)

        # Fire module 3:
        # Maintains 128 output channels while learning
        # additional feature representations.
        self.fire3 = FireModule(16, 64)

        # Fire module 4:
        # Increases the number of output channels to 256.
        self.fire4 = FireModule(32, 128)

        # Second max-pooling layer:
        # Reduces spatial dimensions after Fire module 4.
        self.pool4 = keras.layers.MaxPooling2D(
            pool_size=3,
            strides=2,
            padding="same"
        )

        # ---------------------------------------------------------
        # Fire modules 5-8
        # ---------------------------------------------------------

        # Fire module 5:
        # Produces 256 output feature channels.
        self.fire5 = FireModule(32, 128)

        # Fire module 6:
        # Increases the number of output channels to 384.
        self.fire6 = FireModule(48, 192)

        # Fire module 7:
        # Maintains 384 output channels.
        self.fire7 = FireModule(48, 192)

        # Fire module 8:
        # Increases the number of output channels to 512.
        self.fire8 = FireModule(64, 256)

        # Third max-pooling layer:
        # Further reduces spatial dimensions after Fire module 8.
        self.pool8 = keras.layers.MaxPooling2D(
            pool_size=3,
            strides=2,
            padding="same"
        )

        # ---------------------------------------------------------
        # Final Fire module
        # ---------------------------------------------------------

        # Fire module 9:
        # Extracts the final convolutional feature representations.
        #
        # Squeeze: 64 filters.
        # Expand: 256 filters in each branch.
        # Output: 512 feature channels.
        self.fire9 = FireModule(64, 256)

        # ---------------------------------------------------------
        # Regularization
        # ---------------------------------------------------------

        # Dropout layer:
        # Randomly sets 50% of the feature activations to zero
        # during training to reduce overfitting.
        #
        # During inference, dropout is disabled.
        self.dropout = keras.layers.Dropout(
            rate=0.5
        )

        # ---------------------------------------------------------
        # Feature aggregation
        # ---------------------------------------------------------

        # Global Average Pooling:
        # Computes the spatial average of each feature map.
        #
        # For a 512x512 input image, the final Fire module
        # produces feature maps with shape (32, 32, 512).
        #
        # Global Average Pooling transforms these into
        # a vector containing 512 features per image.
        #
        # This substantially reduces the number of parameters
        # compared with flattening the feature maps.
        self.gap = keras.layers.GlobalAveragePooling2D()

        # ---------------------------------------------------------
        # Regression output layer
        # ---------------------------------------------------------

        # Fully connected regression layer:
        # Maps the 512 extracted features to the specified
        # number of continuous output values.
        #
        # Predict normalized grain-size fractions.
        # Softmax enforces the compositional constraints of PSD.
        self.outputLayer = keras.layers.Dense(
            numClasses,
            activation="softmax"
            )

    def call(
        self,
        inputs: tf.Tensor,
        training: bool | None = None
    ) -> tf.Tensor:
        """
        Perform a forward pass through the SqueezeNet model.

        Args:
            inputs (tf.Tensor):
                Batch of RGB input images with shape:
                (batch_size, height, width, 3).

        Returns:
            tf.Tensor:
                Predicted continuous values with shape:
                (batch_size, numClasses).

                For PSD regression, these values represent
                the predicted grain-size distribution targets.
        """

        # Step 1: Extract initial visual features.
        x = self.conv1(inputs)
        x = self.pool1(x)

        # Step 2: Extract hierarchical features using
        # the first three Fire modules.
        x = self.fire2(x)
        x = self.fire3(x)
        x = self.fire4(x)

        # Step 3: Reduce spatial dimensions.
        x = self.pool4(x)

        # Step 4: Extract additional feature representations
        # through four consecutive Fire modules.
        x = self.fire5(x)
        x = self.fire6(x)
        x = self.fire7(x)
        x = self.fire8(x)

        # Step 5: Further reduce spatial dimensions.
        x = self.pool8(x)

        # Step 6: Extract the final convolutional features.
        x = self.fire9(x)

        # Step 7: Apply dropout regularization.
        x = self.dropout(x, training=training)

        # Step 8: Aggregate spatial information into
        # a compact feature vector.
        x = self.gap(x)

        # Step 9: Generate continuous PSD predictions.
        x = self.outputLayer(x)

        return x

class ResNet50(BaseModel):
    """
    Convolutional Neural Network based on the ResNet50 architecture.

    The model consists of four main components:

    1. Convolutional backbone:
       Uses the pretrained ResNet50 architecture to extract
       hierarchical visual features from input images.

       ResNet50 employs residual connections (skip connections)
       that allow information to bypass certain convolutional
       layers.

       These connections facilitate gradient propagation
       during training and help mitigate degradation problems
       associated with training deep neural networks.

    2. Global Average Pooling:
       Reduces each feature map to a single value by averaging
       its spatial dimensions.

       This produces a compact feature representation without
       requiring the original fully connected classification layers.

    3. Regularization:
       Applies dropout to reduce overfitting by randomly
       deactivating a fraction of feature activations during training.

    4. Regression output:
       A fully connected layer with linear activation produces
       continuous predictions.

    In the soil particle-size distribution (PSD) project, the
    convolutional backbone may learn visual characteristics
    associated with particle boundaries, textures, grain sizes,
    and spatial arrangements.

    However, extracting these features does not necessarily
    imply that the model can reliably estimate the PSD.

    Args:
        numClasses (int):
            Number of output neurons in the final layer.

            For PSD regression, this corresponds to the number
            of target values representing the grain-size
            distribution.

    Note:
        The backbone uses weights pretrained on ImageNet.

        The linear output activation does not constrain predictions
        to physically valid PSD values.

        The pretrained backbone remains trainable by default.
    """

    def __init__(
        self,
        numClasses: int,
        weights: str | None = "imagenet"
    ):
        """
        Initialize the ResNet50 model.

        Args:
            numClasses (int):
                Number of continuous output values predicted
                by the regression layer.
            weights (str | None):
                Path to the pretrained weights or 'imagenet'.
        """
        super(ResNet50, self).__init__()

        # Store the number of output values.
        self.numClasses = numClasses
        self.weightsInitialization = weights

        # ---------------------------------------------------------
        # Convolutional feature extraction
        # ---------------------------------------------------------

        # Initialize the ResNet50 convolutional backbone.
        #
        # include_top=False:
        # Excludes the original fully connected classification
        # layer of ResNet50.
        #
        # weights="imagenet":
        # Loads weights pretrained on the ImageNet dataset.
        # These weights provide an initial feature representation
        # that can be adapted to the soil image dataset.
        #
        # input_shape=(512, 512, 3):
        # Specifies RGB input images with a resolution of 512x512.
        self.resNet50 = keras.applications.ResNet50(
            include_top=False,
            weights=weights,
            input_shape=(512, 512, 3)
        )

        # ---------------------------------------------------------
        # Feature aggregation
        # ---------------------------------------------------------

        # Global Average Pooling:
        # Computes the average value of each feature map across
        # its spatial dimensions.
        #
        # For a 512x512 input image, the ResNet50 backbone produces
        # feature maps with shape (16, 16, 2048).
        #
        # This layer transforms them into a vector containing
        # 2048 features per image.
        #
        # Global Average Pooling substantially reduces the number
        # of parameters compared with flattening the feature maps.
        self.pool = keras.layers.GlobalAveragePooling2D()

        # ---------------------------------------------------------
        # Regularization
        # ---------------------------------------------------------

        # Dropout layer:
        # Randomly sets 30% of the feature activations to zero
        # during training to reduce overfitting.
        #
        # During inference, dropout is disabled.
        self.dropout = keras.layers.Dropout(
            0.3
        )

        # ---------------------------------------------------------
        # Regression output layer
        # ---------------------------------------------------------

        # Fully connected regression layer:
        # Maps the 2048 extracted features to the specified
        # number of continuous output values.
        #
        # Predict normalized grain-size fractions.
        # All predicted fractions are nonnegative and sum to 1.
        self.outputLayer = keras.layers.Dense(
            numClasses,
            activation="softmax"
        )

    def call(
        self,
        inputs: tf.Tensor,
        training: bool | None = None
    ) -> tf.Tensor:
        """
        Perform a forward pass through ResNet50.

        Args:
            inputs (tf.Tensor):
                Batch of RGB images with shape
                (batch_size, 512, 512, 3).

            training (bool | None):
                Controls training-dependent behavior.

                True:
                    Enables training behavior.

                False:
                    Enables inference behavior.

                None:
                    Uses the current Keras execution context.

        Returns:
            tf.Tensor:
                Normalized PSD predictions with shape
                (batch_size, numClasses).
        """

        # Extract features using the ResNet50 backbone.
        #
        # Propagate the training argument to ensure that
        # Batch Normalization behaves appropriately.
        x = self.resNet50(
            inputs,
            training=training
        )

        # Aggregate spatial features.
        x = self.pool(x)

        # Apply dropout during training only.
        x = self.dropout(
            x,
            training=training
        )

        # Predict normalized grain-size fractions.
        x = self.outputLayer(x)

        return x
    
class ConvBlock(keras.layers.Layer):
    """
    Convolutional block consisting of two consecutive 3x3 convolutions.

    The block extracts visual features through two convolutional
    layers, each followed by a ReLU activation function.

    Both convolutions use "same" padding and a default stride
    of 1, preserving the spatial dimensions of the input.

    The block consists of:

    1. First convolution:
       Extracts local spatial features from the input feature maps.

    2. Second convolution:
       Processes the previously extracted features to learn
       more complex spatial representations.

    In the soil particle-size distribution (PSD) project, this
    block may help extract visual characteristics associated
    with particle boundaries, textures, and spatial arrangements.

    However, these learned features do not necessarily correspond
    directly to physical grain sizes.

    Args:
        filters (int):
            Number of convolutional filters used in each layer.
            This also determines the number of output channels.

    Note:
        The block does not perform spatial downsampling.

        It contains no pooling, normalization, dropout,
        or residual connections.
    """

    def __init__(self, filters):
        """
        Initialize the convolutional block.

        Args:
            filters (int):
                Number of filters in each convolutional layer.
        """
        super().__init__()

        # ---------------------------------------------------------
        # First convolutional layer
        # ---------------------------------------------------------

        # Apply a 3x3 convolution to extract local visual features.
        #
        # padding="same":
        # Preserves the spatial dimensions of the input.
        #
        # activation="relu":
        # Introduces nonlinearity by setting negative
        # activation values to zero.
        self.conv1 = keras.layers.Conv2D(
            filters,
            3,
            padding="same",
            activation="relu"
        )

        # ---------------------------------------------------------
        # Second convolutional layer
        # ---------------------------------------------------------

        # Apply another 3x3 convolution to learn more complex
        # combinations of the features extracted by conv1.
        #
        # The spatial dimensions remain unchanged, while the
        # number of output channels is determined by filters.
        self.conv2 = keras.layers.Conv2D(
            filters,
            3,
            padding="same",
            activation="relu"
        )

    def call(self, x, training: bool | None = None) -> tf.Tensor:
        """
        Perform a forward pass through the convolutional block.

        Args:
            x (tf.Tensor):
                Input feature maps with shape:
                (batch_size, height, width, input_channels).
            training (bool | None):
                Whether the model is in training mode.

        Returns:
            tf.Tensor:
                Output feature maps with shape:
                (batch_size, height, width, filters).

                The spatial dimensions are preserved, while
                the number of channels is determined by filters.
        """

        # Step 1: Extract local spatial features.
        x = self.conv1(x)

        # Step 2: Learn more complex feature representations
        # from the output of the first convolution.
        x = self.conv2(x)

        return x

class UNet(BaseModel):
    """
    Convolutional Neural Network based on the U-Net architecture.

    The model follows an encoder-decoder architecture with
    skip connections between corresponding encoder and decoder
    stages.

    It consists of four main components:

    1. Encoder (contracting path):
       Four convolutional blocks progressively extract
       hierarchical visual features.

       Each block contains two 3x3 convolutions with ReLU
       activation, followed by max pooling.

       Max pooling reduces the spatial resolution while
       the number of feature channels increases.

    2. Bridge (bottleneck):
       Connects the encoder and decoder at the lowest
       spatial resolution.

       It extracts deeper feature representations using
       1024 convolutional filters.

    3. Decoder (expanding path):
       Four transposed convolutional layers progressively
       restore the spatial resolution.

       Skip connections concatenate encoder features with
       the corresponding decoder features.

       This allows the network to combine high-level contextual
       information with spatial details from earlier layers.

    4. Output layer:
       A 1x1 convolution with sigmoid activation produces
       pixel-wise predictions for the specified number
       of output channels.

    In the soil particle-size distribution (PSD) project,
    U-Net may be useful for identifying spatial features
    associated with individual particles, particle boundaries,
    and local image textures.

    However, the current architecture produces spatial
    prediction maps rather than a grain-size distribution
    directly.

    Args:
        numClasses (int):
            Number of output channels produced by the model.

            For binary segmentation, this can be 1.

            For multilabel segmentation, this corresponds
            to the number of independently predicted masks.

    Note:
        The model uses the previously defined ConvBlock class.

        Input image dimensions should be divisible by 16
        to ensure compatibility between encoder and decoder
        feature maps during concatenation.

        Sigmoid activation produces independent values
        between 0 and 1 for each output channel.
    """

    def __init__(self, numClasses):
        """
        Initialize the U-Net architecture.

        Args:
            numClasses (int):
                Number of output channels in the final
                pixel-wise prediction layer.
        """
        super().__init__()

        # Store the number of output channels.
        self.numClasses = numClasses

        # ---------------------------------------------------------
        # Encoder: Contracting path
        # ---------------------------------------------------------

        # Encoder block 1:
        # Extracts initial visual features using 64 filters.
        # Spatial resolution is preserved within ConvBlock.
        self.enc1 = ConvBlock(64)

        # Reduce spatial dimensions by a factor of 2.
        self.pool1 = keras.layers.MaxPooling2D()

        # Encoder block 2:
        # Extracts more complex features using 128 filters.
        self.enc2 = ConvBlock(128)

        # Further reduce spatial dimensions.
        self.pool2 = keras.layers.MaxPooling2D()

        # Encoder block 3:
        # Extracts deeper visual representations using 256 filters.
        self.enc3 = ConvBlock(256)

        # Further reduce spatial dimensions.
        self.pool3 = keras.layers.MaxPooling2D()

        # Encoder block 4:
        # Extracts high-level features using 512 filters.
        self.enc4 = ConvBlock(512)

        # Final encoder downsampling operation.
        self.pool4 = keras.layers.MaxPooling2D()

        # ---------------------------------------------------------
        # Bridge: Bottleneck
        # ---------------------------------------------------------

        # Bottleneck convolutional block:
        # Processes the feature maps at the lowest spatial
        # resolution using 1024 filters.
        #
        # This stage captures contextual information before
        # the decoder reconstructs the spatial resolution.
        self.bridge = ConvBlock(1024)

        # ---------------------------------------------------------
        # Decoder: Expanding path
        # ---------------------------------------------------------

        # Decoder stage 4:
        # Upsample the bottleneck feature maps by a factor of 2.
        #
        # The output is concatenated with encoder block 4
        # to recover spatial information.
        self.up4 = keras.layers.Conv2DTranspose(
            512,
            2,
            strides=2,
            padding="same"
        )

        # Process the concatenated feature maps.
        self.dec4 = ConvBlock(512)

        # Decoder stage 3:
        # Upsample feature maps and combine them with
        # the corresponding encoder features.
        self.up3 = keras.layers.Conv2DTranspose(
            256,
            2,
            strides=2,
            padding="same"
        )

        self.dec3 = ConvBlock(256)

        # Decoder stage 2:
        # Continue restoring spatial resolution.
        self.up2 = keras.layers.Conv2DTranspose(
            128,
            2,
            strides=2,
            padding="same"
        )

        self.dec2 = ConvBlock(128)

        # Decoder stage 1:
        # Restore the original spatial resolution.
        self.up1 = keras.layers.Conv2DTranspose(
            64,
            2,
            strides=2,
            padding="same"
        )

        self.dec1 = ConvBlock(64)

        # ---------------------------------------------------------
        # Output layer
        # ---------------------------------------------------------

        # Final 1x1 convolution:
        # Maps the decoder feature maps to the specified
        # number of output channels.
        #
        # Sigmoid activation produces values between 0 and 1
        # independently for each pixel and output channel.
        self.outputLayer = keras.layers.Conv2D(
            numClasses,
            1,
            activation="sigmoid"
        )

    def call(
        self,
        inputs: tf.Tensor,
        training: bool | None = None
    ) -> tf.Tensor:
        """
        Perform a forward pass through the U-Net model.

        The input image passes through the encoder, bottleneck,
        and decoder.

        Skip connections transfer feature maps from the encoder
        to the corresponding decoder stages.

        Args:
            inputs (tf.Tensor):
                Batch of input images with shape:
                (batch_size, height, width, channels).
            
            training (bool | None):
                Controls training-dependent behavior
                within the convolutional backbone.

        Returns:
            tf.Tensor:
                Pixel-wise predictions with shape:
                (batch_size, height, width, numClasses).

                Each output value lies between 0 and 1.
        """

        # ---------------------------------------------------------
        # Step 1: Encoder
        # ---------------------------------------------------------

        # Extract features at the original spatial resolution.
        e1 = self.enc1(inputs, training=training)
        p1 = self.pool1(e1)

        # Extract features at half the original resolution.
        e2 = self.enc2(p1, training=training)
        p2 = self.pool2(e2)

        # Extract features at one-quarter resolution.
        e3 = self.enc3(p2, training=training)
        p3 = self.pool3(e3)

        # Extract features at one-eighth resolution.
        e4 = self.enc4(p3, training=training)
        p4 = self.pool4(e4)

        # ---------------------------------------------------------
        # Step 2: Bottleneck
        # ---------------------------------------------------------

        # Extract deeper features at one-sixteenth
        # of the original spatial resolution.
        b = self.bridge(p4, training=training)

        # ---------------------------------------------------------
        # Step 3: Decoder
        # ---------------------------------------------------------

        # Upsample bottleneck features.
        d4 = self.up4(b, training=training)

        # Concatenate with encoder features from level 4.
        # This skip connection restores spatial information.
        d4 = tf.concat([d4, e4], axis=-1)

        # Process the combined feature maps.
        d4 = self.dec4(d4)

        # Upsample and concatenate with encoder level 3.
        d3 = self.up3(d4, training=training)
        d3 = tf.concat([d3, e3], axis=-1)
        d3 = self.dec3(d3)

        # Upsample and concatenate with encoder level 2.
        d2 = self.up2(d3, training=training)
        d2 = tf.concat([d2, e2], axis=-1)
        d2 = self.dec2(d2)

        # Upsample and concatenate with encoder level 1.
        d1 = self.up1(d2, training=training)
        d1 = tf.concat([d1, e1], axis=-1)
        d1 = self.dec1(d1)

        # ---------------------------------------------------------
        # Step 4: Pixel-wise prediction
        # ---------------------------------------------------------

        # Generate the final spatial prediction maps.
        return self.outputLayer(d1)

class ModelFactory:
    """
    Factory for creating CNN architectures used in PSD estimation.

    The factory supports configurable weight initialization
    for architectures with ImageNet-pretrained backbones.

    Supported initialization strategies:

    - "imagenet": Initialize the backbone with ImageNet weights.
    - None: Initialize the backbone with random weights.

    Custom architectures without pretrained weight support
    are initialized randomly.

    Note:
        The initialization strategy must be recorded as part
        of the experimental configuration.

        Pretrained backbone weights do not include the
        project's custom PSD prediction head.
    """

    # ---------------------------------------------------------
    # Model registry
    # ---------------------------------------------------------

    _models = {
        "alexnet": AlexNet,
        "vgg19": VGG19,
        "inceptionv3": InceptionV3,
        "resnet50": ResNet50,
        "densenet121": DenseNet121,
        "xception": Xception,
        "nasnet": NASNet,
        "mobilenetv2": MobileNetV2,
        "efficientnetb0": EfficientNetB0,
        "squeezenet": SqueezeNet,
        "unet": UNet
    }

    # ---------------------------------------------------------
    # Architectures supporting ImageNet initialization
    # ---------------------------------------------------------

    _pretrainedModels = {
        "vgg19",
        "inceptionv3",
        "resnet50",
        "densenet121",
        "xception",
        "nasnet",
        "mobilenetv2",
        "efficientnetb0"
    }

    @staticmethod
    def createModel(
        modelName: str,
        numClasses: int,
        weights: str | None = None
    ) -> keras.Model:
        """
        Create a CNN with the requested initialization strategy.

        Args:
            modelName (str):
                Registered CNN architecture name.

            numClasses (int):
                Number of predicted PSD fractions.

            weights (str | None):
                Initialization strategy.

                - "imagenet": Pretrained backbone.
                - None: Random initialization.

                Defaults to None.

        Returns:
            keras.Model:
                Initialized CNN architecture.

        Raises:
            ValueError:
                If the architecture or initialization
                strategy is unsupported.
        """

        # -----------------------------------------------------
        # Step 1: Normalize the model name
        # -----------------------------------------------------

        modelName = modelName.lower()

        # -----------------------------------------------------
        # Step 2: Retrieve the architecture
        # -----------------------------------------------------

        modelClass = ModelFactory._models.get(
            modelName
        )

        if modelClass is None:
            raise ValueError(
                f"Model '{modelName}' is not supported."
            )

        # -----------------------------------------------------
        # Step 3: Validate initialization strategy
        # -----------------------------------------------------

        if weights not in (None, "imagenet"):
            raise ValueError(
                "Weights must be None or 'imagenet'."
            )

        # -----------------------------------------------------
        # Step 4: Initialize pretrained-compatible models
        # -----------------------------------------------------

        if modelName in ModelFactory._pretrainedModels:

            return modelClass(
                numClasses=numClasses,
                weights=weights
            )

        # -----------------------------------------------------
        # Step 5: Handle custom architectures
        # -----------------------------------------------------

        # AlexNet, SqueezeNet, and U-Net do not currently
        # support ImageNet initialization.
        if weights == "imagenet":
            raise ValueError(
                f"ImageNet weights are not available "
                f"for '{modelName}'."
            )

        # Initialize the custom architecture randomly.
        return modelClass(
            numClasses=numClasses
        )

#  

def loadModel(
    modelName: str,
    modelWeightsPath: str,
    numClasses: int
):
    """
    Reconstruct a neural network architecture and load its saved weights.

    The function restores a previously trained model by creating
    a new instance of the corresponding architecture and loading
    its stored weights.

    The loading procedure consists of four main steps:

    1. File validation:
       Verifies that the specified model weights file exists.

    2. Model initialization:
       Creates an instance of the requested neural network
       architecture using the ModelFactory class.

    3. Model building:
       Performs a forward pass using a dummy input tensor
       to initialize the model's layers and variables.

    4. Weight loading:
       Loads the previously saved weights into the
       reconstructed model.

    In the soil particle-size distribution (PSD) project,
    this function allows previously trained CNN models to
    be restored for inference, evaluation, and comparison
    without repeating the training process.

    Args:
        modelName (str):
            Name of the neural network architecture to restore.

            Must correspond to a model registered in ModelFactory.

        modelWeightsPath (str):
            Path to the file containing the saved model weights.

        numClasses (int):
            Number of output values or channels produced
            by the model.

            This must match the configuration used when
            the original model weights were saved.

    Returns:
        keras.Model:
            Reconstructed neural network model with the
            previously saved weights loaded.

    Raises:
        FileNotFoundError:
            If the specified model weights file does not exist.

        ValueError:
            If the requested model architecture is not
            supported by ModelFactory.

    Note:
        The function assumes an input image resolution
        of 512x512 pixels with three color channels.

        The model architecture and output configuration
        must be compatible with the saved weights.

        This function restores model weights but does not
        restore the optimizer state, training history,
        or other training configurations.
    """

    # ---------------------------------------------------------
    # Step 1: Validate the model weights path
    # ---------------------------------------------------------

    # Check whether the specified weights file exists.
    #
    # If the file cannot be found, raise an exception
    # to prevent attempting to load nonexistent weights.
    if not os.path.exists(modelWeightsPath):

        raise FileNotFoundError(
            f"Model weights not found: {modelWeightsPath}"
        )

    # ---------------------------------------------------------
    # Step 2: Reconstruct the model architecture
    # ---------------------------------------------------------

    # Create a new instance of the requested CNN architecture.
    #
    # ModelFactory selects the corresponding model class
    # and initializes it with the specified number of outputs.
    #
    # At this stage, the model does not yet contain
    # the previously trained weights.
    # Reconstruct the architecture using random initialization.
    #
    # The initial weights are subsequently replaced by the
    # trained weights stored in the checkpoint.
    #
    # This avoids unnecessarily loading ImageNet weights
    # before restoring the trained model.
    model = ModelFactory.createModel(
        modelName=modelName,
        numClasses=numClasses,
        weights=None
    )

    # ---------------------------------------------------------
    # Step 3: Build the model
    # ---------------------------------------------------------

    # Create a dummy input tensor containing zeros.
    #
    # Shape:
    # (batch_size, height, width, channels)
    #
    # The tensor represents one RGB image with
    # a resolution of 512x512 pixels.
    dummyInput = tf.zeros(
        (1, 512, 512, 3),
        dtype=tf.float32
    )

    # Perform a forward pass to initialize the model's
    # layers and their associated variables.
    #
    # This is necessary because subclassed Keras models
    # may create their weights only when they receive
    # input data for the first time.
    # Initialize the model in inference mode.
    #
    # This avoids training-mode behavior in layers such as
    # Dropout and Batch Normalization during reconstruction.
    model(dummyInput, training=False)

    # ---------------------------------------------------------
    # Step 4: Load the saved model weights
    # ---------------------------------------------------------

    # Replace the model's initialized weights with
    # the previously saved weights.
    #
    # The saved weights must be compatible with
    # the reconstructed architecture.
    model.load_weights(
        modelWeightsPath
    )

    # ---------------------------------------------------------
    # Step 5: Return the restored model
    # ---------------------------------------------------------

    # Return the reconstructed model containing
    # the previously trained weights.
    return model