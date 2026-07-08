# this files contains the models for the CNN

# imports required libraries
import tensorflow as tf
import keras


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
                epochs=epochs#,
                #callbacks=[checkpoint]
            )
        except Exception as e:
            print(type(e))
            print(f"Error during model training: {e}")
            raise e


        # resturns history of the training process
        return history

class FireModule(keras.layers.Layer):

    def __init__(
        self,
        squeezeFilters: int,
        expandFilters: int
    ):
        super().__init__()

        self.squeeze = keras.layers.Conv2D(
            squeezeFilters,
            kernel_size=1,
            activation="relu",
            padding="same"
        )

        self.expand1x1 = keras.layers.Conv2D(
            expandFilters,
            kernel_size=1,
            activation="relu",
            padding="same"
        )

        self.expand3x3 = keras.layers.Conv2D(
            expandFilters,
            kernel_size=3,
            activation="relu",
            padding="same"
        )

        self.concat = keras.layers.Concatenate()

    def call(self, inputs):

        x = self.squeeze(inputs)

        e1 = self.expand1x1(x)
        e3 = self.expand3x3(x)

        return self.concat([e1, e3])
    
# defines the convolutional neural network AlexNet model
class AlexNet(BaseModel):
    
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(AlexNet, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.conv1 = keras.layers.Conv2D(filters=96, kernel_size=(11, 11), strides=4, activation='relu')
        self.pool1 = keras.layers.MaxPooling2D(pool_size=(3, 3), strides=2)
        self.conv2 = keras.layers.Conv2D(filters=256, kernel_size=(5, 5), strides=1, activation='relu', padding='same')
        self.pool2 = keras.layers.MaxPooling2D(pool_size=(3, 3), strides=2)
        self.conv3 = keras.layers.Conv2D(filters=384, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv4 = keras.layers.Conv2D(filters=384, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv5 = keras.layers.Conv2D(filters=256, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.pool5 = keras.layers.MaxPooling2D(pool_size=(3, 3), strides=2)
        self.flatten = keras.layers.Flatten()
        self.fc6 = keras.layers.Dense(units=4096, activation='relu')
        self.dropout6 = keras.layers.Dropout(rate=0.5)
        self.fc7 = keras.layers.Dense(units=4096, activation='relu')
        self.dropout7 = keras.layers.Dropout(rate=0.5)
        self.fc8 = keras.layers.Dense(units=self.numClasses, activation='softmax')

    # module for getting the configuration of the model    
    def get_config(self):

        # gets the configuration of the model from the base class
        config = super().get_config()

        # updates the configuration with the number of classes for the output layer
        config.update({"numClasses": self.numClasses})

        # returns the configuration of the model
        return config


    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.conv1(inputs)
        x = self.pool1(x)
        x = self.conv2(x)
        x = self.pool2(x)
        x = self.conv3(x)
        x = self.conv4(x)
        x = self.conv5(x)
        x = self.pool5(x)
        x = self.flatten(x)
        x = self.fc6(x)
        x = self.dropout6(x)
        x = self.fc7(x)
        x = self.dropout7(x)
        x = self.fc8(x)
        return x   

# defines the convolutional neural network VGG19 model
class VGG19(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(VGG19, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.conv1_1 = keras.layers.Conv2D(filters=64, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv1_2 = keras.layers.Conv2D(filters=64, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.pool1 = keras.layers.MaxPooling2D(pool_size=(2, 2), strides=2)
        self.conv2_1 = keras.layers.Conv2D(filters=128, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv2_2 = keras.layers.Conv2D(filters=128, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.pool2 = keras.layers.MaxPooling2D(pool_size=(2, 2), strides=2)
        self.conv3_1 = keras.layers.Conv2D(filters=256, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv3_2 = keras.layers.Conv2D(filters=256, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv3_3 = keras.layers.Conv2D(filters=256, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv3_4 = keras.layers.Conv2D(filters=256, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.pool3 = keras.layers.MaxPooling2D(pool_size=(2, 2), strides=2)
        self.conv4_1 = keras.layers.Conv2D(filters=512, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv4_2 = keras.layers.Conv2D(filters=512, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv4_3 = keras.layers.Conv2D(filters=512, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv4_4 = keras.layers.Conv2D(filters=512, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.pool4 = keras.layers.MaxPooling2D(pool_size=(2, 2), strides=2)
        self.conv5_1 = keras.layers.Conv2D(filters=512, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv5_2 = keras.layers.Conv2D(filters=512, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv5_3 = keras.layers.Conv2D(filters=512, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.conv5_4 = keras.layers.Conv2D(filters=512, kernel_size=(3, 3), strides=1, activation='relu', padding='same')
        self.pool5 = keras.layers.MaxPooling2D(pool_size=(2, 2), strides=2)
        self.flatten = keras.layers.Flatten()
        self.fc6 = keras.layers.Dense(units=4096, activation='relu')
        self.dropout6 = keras.layers.Dropout(rate=0.5)
        self.fc7 = keras.layers.Dense(units=4096, activation='relu')
        self.dropout7 = keras.layers.Dropout(rate=0.5)
        self.fc8 = keras.layers.Dense(units=self.numClasses, activation='softmax')  

    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:  
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.conv1_1(inputs)
        x = self.conv1_2(x)
        x = self.pool1(x)
        x = self.conv2_1(x)
        x = self.conv2_2(x)
        x = self.pool2(x)
        x = self.conv3_1(x)
        x = self.conv3_2(x)
        x = self.conv3_3(x)
        x = self.conv3_4(x)
        x = self.pool3(x)
        x = self.conv4_1(x)
        x = self.conv4_2(x)
        x = self.conv4_3(x)
        x = self.conv4_4(x)
        x = self.pool4(x)
        x = self.conv5_1(x)
        x = self.conv5_2(x)
        x = self.conv5_3(x)
        x = self.conv5_4(x)
        x = self.pool5(x)
        x = self.flatten(x)
        x = self.fc6(x)
        x = self.dropout6(x)
        x = self.fc7(x)
        x = self.dropout7(x)
        x = self.fc8(x)
        return x
    
# defines the convolutional neural network InceptionV3 model
class InceptionV3(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(InceptionV3, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.inceptionV3 = keras.applications.InceptionV3(include_top=False, weights='imagenet', input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(units=self.numClasses, activation='softmax')

    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.inceptionV3(inputs)
        x = self.flatten(x)
        x = self.fc(x)
        return x
    
# defines the convolutional neural network DenseNet121 model
class DenseNet121(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(DenseNet121, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.denseNet121 = keras.applications.DenseNet121(include_top=False, weights='imagenet', input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(units=self.numClasses, activation='softmax')

    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.denseNet121(inputs)
        x = self.flatten(x)
        x = self.fc(x)
        return x

# defines the convolutional neural network Xception model  
class Xception(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(Xception, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.xception = keras.applications.Xception(include_top=False, weights='imagenet', input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(units=self.numClasses, activation='softmax')

    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.xception(inputs)
        x = self.flatten(x)
        x = self.fc(x)
        return x

# defines the convolutional neural network NASNEet model
class NASNet(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(NASNet, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.nasNet = keras.applications.NASNetMobile(include_top=False, weights='imagenet', input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(units=self.numClasses, activation='softmax')

    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.nasNet(inputs)
        x = self.flatten(x)
        x = self.fc(x)
        return x
    
# defines the convolutional neural network MobileNetV2 model
class MobileNetV2(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(MobileNetV2, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.mobileNetV2 = keras.applications.MobileNetV2(include_top=False, weights='imagenet', input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(units=self.numClasses, activation='softmax')

      # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.mobileNetV2(inputs)
        x = self.flatten(x)
        x = self.fc(x)
        return x
    
# defines the convolutional neural network EfficientNetB0 model
class EfficientNetB0(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(EfficientNetB0, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.efficientNetB0 = keras.applications.EfficientNetB0(include_top=False, weights='imagenet', input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(units=self.numClasses, activation='softmax')

    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.efficientNetB0(inputs)
        x = self.flatten(x)
        x = self.fc(x)
        return x

# defines the convolutional neural network squeeznet model
class SqueezeNet(BaseModel):

    def __init__(self, numClasses: int):

        super(SqueezeNet, self).__init__()

        self.numClasses = numClasses

        # Conv1
        self.conv1 = keras.layers.Conv2D(
            96,
            kernel_size=7,
            strides=2,
            activation="relu",
            padding="same"
        )

        self.pool1 = keras.layers.MaxPooling2D(
            pool_size=3,
            strides=2,
            padding="same"
        )

        # Fire modules
        self.fire2 = FireModule(16, 64)
        self.fire3 = FireModule(16, 64)
        self.fire4 = FireModule(32, 128)

        self.pool4 = keras.layers.MaxPooling2D(
            pool_size=3,
            strides=2,
            padding="same"
        )

        self.fire5 = FireModule(32, 128)
        self.fire6 = FireModule(48, 192)
        self.fire7 = FireModule(48, 192)
        self.fire8 = FireModule(64, 256)

        self.pool8 = keras.layers.MaxPooling2D(
            pool_size=3,
            strides=2,
            padding="same"
        )

        self.fire9 = FireModule(64, 256)

        self.dropout = keras.layers.Dropout(
            rate=0.5
        )


        self.gap = keras.layers.GlobalAveragePooling2D()

        self.outputLayer = keras.layers.Dense(
            numClasses,
            activation="linear"
        )


    def call(self, inputs):

        x = self.conv1(inputs)
        x = self.pool1(x)

        x = self.fire2(x)
        x = self.fire3(x)
        x = self.fire4(x)

        x = self.pool4(x)

        x = self.fire5(x)
        x = self.fire6(x)
        x = self.fire7(x)
        x = self.fire8(x)

        x = self.pool8(x)

        x = self.fire9(x)

        x = self.dropout(x)

        x = self.gap(x)

        x = self.outputLayer(x)

        return x

############################################################################################################
########################### THESE MODELS DOWN HERE ARE SLOP FROM COPILOT ##################################
############################################################################################################

# defines the convolutional neural network ResNet50 model
class ResNet50(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(ResNet50, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.resNet50 = keras.applications.ResNet50(include_top=False, weights='imagenet', input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(units=self.numClasses, activation='softmax')

    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.resNet50(inputs)
        x = self.flatten(x)
        x = self.fc(x)
        return x

# defines the convolutional neural network YoloV3 model
class YoloV3(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(YoloV3, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.yoloV3 = keras.applications.YOLOV3(include_top=False, weights='imagenet', input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(units=self.numClasses, activation='softmax')

    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.yoloV3(inputs)
        x = self.flatten(x)
        x = self.fc(x)
        return x

# defines the convolutional neural network RetinaNet model
class RetinaNet(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(RetinaNet, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.retinaNet = keras.applications.RetinaNet(include_top=False, weights='imagenet', input_shape=(512, 512, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(units=self.numClasses, activation='softmax')

    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.retinaNet(inputs)
        x = self.flatten(x)
        x = self.fc(x)
        return x

# defines the convolutional neural network Unet model
class Unet(BaseModel):
    # space for the properties of the class

    # module for the initialization of the class
    def __init__(self, numClasses: int):
        super(Unet, self).__init__()

        # initializes the properties of the class
        self.numClasses = numClasses

        # defines the layers of the model
        self.unet = keras.applications.Unet(include_top=False, weights='imagenet', input_shape=(256, 256, 3))
        self.flatten = keras.layers.Flatten()
        self.fc = keras.layers.Dense(units=self.numClasses, activation='softmax')

    # module for the forward pass of the model
    def call(self, inputs: tf.Tensor)-> tf.Tensor:
        '''performs a forward pass through the model and returns the output tensor
        Args:
            inputs: the input tensor to be passed through the model
        Returns:
            the output tensor of the model after performing a forward pass
        '''
        x = self.unet(inputs)
        x = self.flatten(x)
        x = self.fc(x)
        return x

# creates a model factory class to create instances of the different models
class ModelFactory:

    # properties of the class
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
        }

    @staticmethod
    def createModel(modelName: str, numClasses: int)-> keras.Model:
        '''creates an instance of the specified model with the specified number of classes
        Args:
            modelName: the name of the model to be created
            numClasses: the number of classes to be used for the output layer of the model
        Returns:
            an instance of the specified model with the specified number of classes
        '''
        
        # gets the model class from the _models dictionary using the model name as the key
        modelClass = ModelFactory._models.get(modelName.lower())

        # if the model class is not found in the _models dictionary, raises a ValueError
        if modelClass is None:
            raise ValueError(f"Model '{modelName}' is not supported.")

        # creates an instance of the model class with the specified number of classes and returns it
        return modelClass(numClasses)
