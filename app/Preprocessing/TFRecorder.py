"""TFRecord creation and reading for the PSD computer-vision experiment.

New records store RGB float32 [0,1] and nominal PSD percentages. The schema
preserves four original features: image, shape, label and material_type.
The number of PSD fractions is configurable (six for the current sand study).

Historical records may contain different pixel ranges: readers never convert
stored values silently. RepresentationVersion is registered in SQLite by the
calling pipeline. Existing TFRecords must not be overwritten.
"""
import os
import math
import tensorflow as tf


class TFRecorder:
    """Serialize and deserialize RGB images and nominal PSD vectors.

    Args:
        tfrecordDir: Default directory associated with the records.
        numFractions: Expected number of PSD output values, default six.
    """
    def __init__(self, tfrecordDir: str, numFractions: int = 6):
        """Configure the record directory and expected PSD vector length."""
        if not isinstance(tfrecordDir, str) or not tfrecordDir.strip():
            raise ValueError('tfrecordDir must be a nonempty string')
        if type(numFractions) is not int or numFractions <= 0:
            raise ValueError('numFractions must be a positive integer')
        self.tfrecordDir, self.numFractions = tfrecordDir, numFractions

    @staticmethod
    def __floatFeature(values):
        """Serialize numeric values as a TensorFlow FloatList."""
        return tf.train.Feature(float_list=tf.train.FloatList(value=values))

    @staticmethod
    def __int64Feature(values):
        """Serialize integer values as a TensorFlow Int64List."""
        return tf.train.Feature(int64_list=tf.train.Int64List(value=values))

    @staticmethod
    def __stringFeature(value: str):
        """Serialize a UTF-8 label as a TensorFlow BytesList."""
        return tf.train.Feature(bytes_list=tf.train.BytesList(value=[value.encode('utf-8')]))

    @staticmethod
    def _validateImage(image: tf.Tensor) -> tf.Tensor:
        """Reject images outside RGB float32 [0,1] without silently clipping."""
        image = tf.convert_to_tensor(image)
        if image.dtype != tf.float32:
            raise TypeError('New TFRecords require RGB float32')
        tf.debugging.assert_rank(image, 3)
        tf.debugging.assert_equal(tf.shape(image)[-1], 3)
        tf.debugging.assert_positive(tf.shape(image)[:2])
        tf.debugging.assert_all_finite(image, 'Non-finite image')
        tf.debugging.assert_greater_equal(image, 0.)
        tf.debugging.assert_less_equal(image, 1.)
        return image

    def _validateMaterialType(self, materialType) -> list[float]:
        """Require finite, nonnegative percentages summing to 100 (+/-0.1)."""
        try:
            values = [float(x) for x in materialType]
        except (TypeError, ValueError) as exc:
            raise ValueError('PSD must be a numerical sequence') from exc
        if len(values) != self.numFractions:
            raise ValueError(f'Expected {self.numFractions} PSD fractions')
        if not all(math.isfinite(x) and 0 <= x <= 100 for x in values):
            raise ValueError('PSD contains invalid percentages')
        if not math.isclose(sum(values), 100., rel_tol=0., abs_tol=.1):
            raise ValueError('PSD percentages must sum to approximately 100')
        return values

    def _serializeExample(self, image: tf.Tensor, label: str, materialType) -> bytes:
        """Validate and serialize one RGB image and PSD vector."""
        image = self._validateImage(image)
        values = self._validateMaterialType(materialType)
        if not isinstance(label, str) or not label.strip():
            raise ValueError('label must be a nonempty string')
        shape = tf.shape(image).numpy().tolist()
        flattened = tf.reshape(image, [-1]).numpy().tolist()
        example = tf.train.Example(features=tf.train.Features(feature={
            'image': self.__floatFeature(flattened),
            'shape': self.__int64Feature(shape),
            'label': self.__stringFeature(label),
            'material_type': self.__floatFeature(values),
        }))
        return example.SerializeToString()

    def readAndDecode(self, fileName: str) -> tf.Tensor:
        """Read a JPEG as RGB float32 normalized from uint8 to [0,1]."""
        image = tf.image.decode_jpeg(tf.io.read_file(fileName), channels=3)
        return tf.image.convert_image_dtype(image, tf.float32)

    def createTFRecord(self, fileName: str, label: str, materialType) -> bytes:
        """Create a serialized Example from an original JPEG without writing it."""
        return self._serializeExample(self.readAndDecode(fileName), label, materialType)

    def createTFRecordFromTensor(self, image: tf.Tensor, label: str, materialType) -> bytes:
        """Serialize a previously normalized or augmented RGB float32 tensor."""
        return self._serializeExample(image, label, materialType)

    def _parseExample(self, example: tf.Tensor):
        """Reconstruct stored image, UTF-8 label bytes, and PSD percentages.

        Does not alter the stored numerical range. The caller must check the
        representation version before using historical files.
        """
        features = {
            'image': tf.io.VarLenFeature(tf.float32),
            'shape': tf.io.FixedLenFeature([3], tf.int64),
            'label': tf.io.FixedLenFeature([], tf.string),
            'material_type': tf.io.FixedLenFeature([self.numFractions], tf.float32),
        }
        rec = tf.io.parse_single_example(example, features)
        shape = rec['shape']
        tf.debugging.assert_positive(shape)
        tf.debugging.assert_equal(shape[-1], tf.constant(3, dtype=shape.dtype))
        image = tf.sparse.to_dense(rec['image'])
        tf.debugging.assert_equal(tf.size(image, out_type=tf.int64), tf.reduce_prod(shape))
        return tf.reshape(image, shape), rec['label'], rec['material_type']

    def readTFRecord(self, fileName: str) -> tf.data.Dataset:
        """Read one TFRecord file, returning (image, label, materialType)."""
        return tf.data.TFRecordDataset(fileName).map(
            self._parseExample, num_parallel_calls=tf.data.AUTOTUNE)

    def readMultipleTFRecords(self, fileNames: list[str]) -> tf.data.Dataset:
        """Read several files deterministically, with parallel interleaving."""
        files = tf.data.Dataset.from_tensor_slices(fileNames)
        records = files.interleave(lambda path: tf.data.TFRecordDataset(path),
                                   cycle_length=tf.data.AUTOTUNE,
                                   num_parallel_calls=tf.data.AUTOTUNE,
                                   deterministic=True)
        return records.map(self._parseExample, num_parallel_calls=tf.data.AUTOTUNE)

    def saveTFRecord(self, fileName: str, filePath: str, TFRecord: bytes) -> None:
        """Write one TFRecord, refusing ordinary overwrites.

        The caller owns database registration and rollback. This function
        creates a file exclusively and removes an incomplete output on error.
        """
        destination = os.path.join(filePath, fileName)
        if os.path.lexists(destination):
            raise FileExistsError(destination)
        # Use exclusive creation to prevent a race between the existence check
        # and opening the file. TensorFlow writes to the unique temporary path.
        import tempfile
        fd, temp = tempfile.mkstemp(prefix='.pending_record_', dir=filePath)
        os.close(fd)
        try:
            with tf.io.TFRecordWriter(temp) as writer:
                writer.write(TFRecord)
            os.link(temp, destination)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
