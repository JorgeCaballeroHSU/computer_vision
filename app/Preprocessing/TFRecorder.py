# this class is used to record and read images in and from tfrecord format

# import required libraries
from email.mime import image

import tensorflow as tf
import os

# define the TFRecorder class
class TFRecorder:
    def __init__(self, tfrecordDir: str):
        self.tfrecordDir = tfrecordDir

    def __floatFeature(self,value):
        return tf.train.Feature(float_list=tf.train.FloatList(value=value))
    
    def __int64Feature(self,value):
        return tf.train.Feature(int64_list=tf.train.Int64List(value=value))
    
    def __stringFeature(self,value):
        return tf.train.Feature(bytes_list=tf.train.BytesList(value=[value.encode('utf-8')]))

    # module for the creation of TFrecord files
    def createTFRecord(self, fileName: str, label: str, materialType: list[float])-> bytes:
        ''''creates a TFRecord file from an image file name, label, and materialType and returns the serialized TFRecord
        Args:
            fileName: the file name of the image to be recorded
            label: the label of the image to be recorded
            materialType: the material type of the image to be recorded 
            PSD target vector, e.g. [mm0063, mm0125, mm0250, mm0400, mm0500, mm1000]

        Returns:
            the serialized TFRecord of the image, label, and materialType
        '''

        # calls the module read and decode for the reading and decoding of the images and labels
        image=self.readAndDecode(fileName  = fileName)
            
        # gets the dimensions of the image
        imageShape = image.shape

        # flatten the image to 1D array
        image_flat = tf.reshape(image, [-1]).numpy().tolist()

        example = tf.train.Example(
            features=tf.train.Features(
                feature={
                    'image': self.__floatFeature(image_flat),
                    'shape': self.__int64Feature([
                        int(imageShape[0]),
                        int(imageShape[1]),
                        int(imageShape[2])
                    ]),
                    'label': self.__stringFeature(label),
                    'material_type': self.__floatFeature(materialType)
                }
            )
        )

        return example.SerializeToString()


    
    #creates the module for for reading and decoding the images and labels
    def readAndDecode(self, fileName: str)-> tf.Tensor:
        '''reads and decodes an image from a file name and returns a tensor
        Args:
            fileName: the file name of the image to be read and decoded
        Returns:
            the decoded image tensor
        '''
        # reads the image file and decodes it into a tensor
        image = tf.io.read_file(fileName)
        image = tf.image.decode_jpeg(image, channels=3)

        # Normalizes the pixel values to be between -0.5 and 0.5
        
        image = tf.cast(image, tf.float32) / 255.0 - 0.5

        return image

    
    # module for the reading of TensorFlow records and obtaining the image, label, and materialType from the record
    def readTFRecord(self, fileName: str)-> tf.data.Dataset:
        '''reads a TFRecord file and returns a dataset of images, labels, and materialType
        Args:
            fileName: the file name of the TFRecord to be read
        Returns:
            a dataset of images, labels, and materialType
        '''

        # creates a dataset from the TFRecord file
        dataset = tf.data.TFRecordDataset(fileName)

        # defines the feature description for parsing the TFRecord
        featureDescription = {
            "image": tf.io.VarLenFeature(tf.float32),
            "shape": tf.io.FixedLenFeature([3], tf.int64),
            "label": tf.io.FixedLenFeature([], tf.string),
            "material_type": tf.io.FixedLenFeature([6], tf.float32)
        }

        # defines the parsing function for the TFRecord
        def parseFunction(example):
            rec = tf.io.parse_single_example(example, featureDescription)

            tf.print("stored shape =", rec["shape"])

            image = tf.reshape(tf.sparse.to_dense(rec['image']), rec['shape'])
            label = rec['label']
            materialType = rec['material_type']

            return image, label, materialType

        # maps the parsing function to the dataset and returns the dataset
        dataset = dataset.map(parseFunction, num_parallel_calls=tf.data.AUTOTUNE)

        # returns the dataset
        return dataset
    
    # reads multiple TFRecord files and returns a dataset of images, labels, and materialType
    def readMultipleTFRecords(self, fileNames: list)-> tf.data.Dataset:
        '''reads multiple TFRecord files and returns a dataset of images, labels, and materialType
        Args:
            fileNames: a list of file names of the TFRecords to be read
        Returns:
            a dataset of images, labels, and materialType
        '''

        # creates a dataset from the TFRecord files
        filesDataset = tf.data.Dataset.from_tensor_slices(fileNames)

        # reads multiple files in parallel
        dataset = filesDataset.interleave(lambda file: tf.data.TFRecordDataset(file),
                                          cycle_length=tf.data.AUTOTUNE,
                                          num_parallel_calls=tf.data.AUTOTUNE)

        # defines the feature description for parsing the TFRecord
        featureDescription = {
            "image": tf.io.VarLenFeature(tf.float32),
            "shape": tf.io.FixedLenFeature([3], tf.int64),
            "label": tf.io.FixedLenFeature([], tf.string),
            "material_type": tf.io.FixedLenFeature([6], tf.float32)
        }

        # defines the parsing function for the TFRecord
        def parseFunction(example):
            rec = tf.io.parse_single_example(example, featureDescription)
            image = tf.reshape(tf.sparse.to_dense(rec['image']), rec['shape'])
    
            label = rec['label']
            materialType = rec['material_type']

            return image, label, materialType

        # maps the parsing function to the dataset and returns the dataset
        dataset = dataset.map(parseFunction, num_parallel_calls=tf.data.AUTOTUNE)

        # returns the dataset
        return dataset
    
    # saves the TFRecord in the indicated location
    def saveTFRecord(self,fileName:str,filePath:str, TFRecord:bytes)->None:

        # creates the file location where the TF record is to be saved
        storeLocation='/'.join([filePath,fileName])

        # saves file in the indicated location
        with tf.io.TFRecordWriter(path=storeLocation) as file:
            
            # creates and writes the file in the indicated location
            file.write(TFRecord)

            # closes the file 
            file.close()

        # returns None
        return None
    
    def createTFRecordFromTensor(self, image: tf.Tensor, label: str, materialType: list) -> bytes:

        imageShape = image.shape

        image_flat = tf.reshape(image, [-1]).numpy().tolist()

        example = tf.train.Example(
            features=tf.train.Features(
                feature={
                    'image': self.__floatFeature(image_flat),
                    'shape': self.__int64Feature([
                        int(imageShape[0]),
                        int(imageShape[1]),
                        int(imageShape[2])
                    ]),
                    'label': self.__stringFeature(label),
                    'material_type': self.__floatFeature(materialType)
                }
            )
        )

        return example.SerializeToString()