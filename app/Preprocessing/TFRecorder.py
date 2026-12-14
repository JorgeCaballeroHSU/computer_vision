"""
TFRecord serialization module for the PSD computer vision project.

This module provides the TFRecorder class, which manages the
serialization, storage, and retrieval of experimental image
data and corresponding particle-size distributions (PSD).

Each serialized TensorFlow Example contains four features:

1. image:
   RGB image stored as a flattened float32 array.

2. shape:
   Original image dimensions (height, width, channels).

3. label:
   String identifier associated with the image.

4. material_type:
   Reference PSD vector containing six grain-size fractions.

IMAGE REPRESENTATION
--------------------

New TFRecords use:

    Image dtype:
        tf.float32

    Color representation:
        RGB

    Pixel-value range:
        [0, 1]

Original JPEG images are decoded as uint8 and converted
to normalized float32 values before serialization.

Images received directly as tensors must already use
the agreed representation.

PSD REPRESENTATION
------------------

Reference PSD values are stored as percentages.

Each PSD vector contains six values corresponding to
the grain-size fractions used in the current experiment.

The fractions must:

- Contain exactly six values.
- Be finite.
- Be nonnegative.
- Sum to approximately 100%.

Normalization of PSD targets to [0, 1] is performed
later in the CNN training pipeline.

EXPERIMENTAL TRACEABILITY
-------------------------

TFRecords preserve image data and reference PSD values.

Additional information, including:

- PreparedSampleID.
- SampleID.
- Preprocessing configuration.
- Augmentation method and random seed.
- TFRecord representation version.

must be maintained through the project database
and associated experimental records.

IMPORTANT
---------
The current reader preserves stored numerical values
without automatically changing their representation.

Architecture-specific CNN preprocessing is handled
outside this module.
"""

# ================================================================
# PSD TARGET REPRESENTATION
# STATUS: CONFIGURABLE NUMBER OF FRACTIONS
# ================================================================
#
# TFRecorder supports a configurable number of PSD fractions.
#
# Current project configurations:
#
# - Sand: 6 fractions.
# - Gravel: 5 fractions.
# - Mixed material: 11 fractions.
#
# The expected number of fractions is configured through
# the numFractions constructor parameter.
#
# Reference PSD values remain stored as percentages.
#
# Validation checks:
# - Correct number of fractions.
# - Finite numerical values.
# - Nonnegative percentages.
# - Total approximately 100%.
#
# TODO IN MAIN.PY:
# Retrieve the appropriate PSD columns for the selected
# material category.
#
# TODO IN TRAINMODEL.PY:
# Configure TFRecorder using the correct number of fractions.
#
# Normalize PSD targets to [0,1] before CNN training.
#
# TODO IN PREDICTION.PY:
# Return the correct grain-size fractions for the
# selected material category.
#
# IMPORTANT:
# The number of fractions alone does not identify
# their grain-size intervals or ordering.
#
# Preserve this information in the dataset configuration
# to ensure correct interpretation of CNN predictions.
#
# ================================================================

# ================================================================
# REQUIRED LIBRARIES
# ================================================================

# TensorFlow provides image decoding, tensor operations,
# TFRecord serialization, and dataset reading.
import tensorflow as tf

# Standard library for filesystem path management.
import os

# Standard library for validating numerical values.
import math


# ================================================================
# TFRECORD MANAGEMENT
# ================================================================

class TFRecorder:
    """
    Create, save, and read TensorFlow Record files.

    The class supports:

    1. Reading and decoding JPEG images.
    2. Normalizing new images to RGB float32 in [0, 1].
    3. Validating image tensors.
    4. Validating reference PSD vectors.
    5. Creating serialized TensorFlow Examples.
    6. Saving TFRecords without overwriting existing files.
    7. Reading individual TFRecord files.
    8. Reading multiple TFRecord files in parallel.

    Args:
        tfrecordDir (str):
            Directory associated with TFRecord storage.

    Note:
        The current implementation stores images as
        flattened floating-point arrays.

        The TFRecord structure remains compatible with
        the existing four-feature serialization format.

        Historical TFRecords are not automatically
        converted to the new image representation.
    """

    def __init__(
        self,
        tfrecordDir: str,
        numFractions: int = 6
    ) -> None:
        """
        Initialize the TFRecord utility.

        Args:
            tfrecordDir (str):
                Directory associated with TFRecord storage.

            numFractions (int):
                Expected number of reference PSD fractions.

                Current project configurations:
                - Sand: 6
                - Gravel: 5
                - Mixed material: 11

                Defaults to 6 for the existing sand dataset.

        Raises:
            ValueError:
                If the directory is empty or numFractions
                is not a positive integer.

        Note:
            The number of fractions must match the reference
            PSD representation used by the selected dataset.

            PSD values remain stored as percentages.
        """

        # ---------------------------------------------------------
        # Step 1: Validate the storage directory
        # ---------------------------------------------------------

        if not isinstance(tfrecordDir, str) or not tfrecordDir.strip():
            raise ValueError(
                "tfrecordDir must be a nonempty string."
            )

        # Store the configured TFRecord directory.
        self.tfrecordDir = tfrecordDir

        # ---------------------------------------------------------
        # Step 2: Validate the number of PSD fractions
        # ---------------------------------------------------------

        if type(numFractions) is not int or numFractions <= 0:
            raise ValueError(
                "numFractions must be a positive integer."
            )

        # Store the expected number of PSD fractions.
        self.numFractions = numFractions

    # =========================================================
    # INTERNAL UTILITIES: FEATURE SERIALIZATION
    # =========================================================

    @staticmethod
    def __floatFeature(value) -> tf.train.Feature:
        """
        Convert numerical values into a TensorFlow FloatList.

        Args:
            value:
                Sequence of numerical values.

        Returns:
            tf.train.Feature:
                Feature containing floating-point values.
        """

        return tf.train.Feature(
            float_list=tf.train.FloatList(
                value=value
            )
        )

    @staticmethod
    def __int64Feature(value) -> tf.train.Feature:
        """
        Convert integer values into a TensorFlow Int64List.

        Args:
            value:
                Sequence of integer values.

        Returns:
            tf.train.Feature:
                Feature containing 64-bit integers.
        """

        return tf.train.Feature(
            int64_list=tf.train.Int64List(
                value=value
            )
        )

    @staticmethod
    def __stringFeature(value: str) -> tf.train.Feature:
        """
        Convert a string into a TensorFlow BytesList.

        The supplied string is encoded using UTF-8.

        Args:
            value (str):
                String to serialize.

        Returns:
            tf.train.Feature:
                Feature containing the encoded string.
        """

        return tf.train.Feature(
            bytes_list=tf.train.BytesList(
                value=[
                    value.encode("utf-8")
                ]
            )
        )

    # =========================================================
    # INTERNAL UTILITIES: IMAGE VALIDATION
    # =========================================================

    @staticmethod
    def _validateImage(image: tf.Tensor) -> tf.Tensor:
        """
        Validate the numerical representation of an image.

        New TFRecords must contain RGB float32 images
        with pixel values in [0, 1].

        Args:
            image (tf.Tensor):
                Image tensor to validate.

        Returns:
            tf.Tensor:
                Validated image tensor.

        Raises:
            TypeError:
                If the image does not use float32.

            tf.errors.InvalidArgumentError:
                If the image has invalid dimensions,
                channels, or numerical values.

        Note:
            This method does not normalize or clip images.

            Invalid inputs produce errors rather than
            being silently modified.
        """

        # -----------------------------------------------------
        # Step 1: Convert input into a TensorFlow tensor
        # -----------------------------------------------------

        image = tf.convert_to_tensor(image)

        # -----------------------------------------------------
        # Step 2: Validate the numerical data type
        # -----------------------------------------------------

        # Require float32 to preserve the agreed
        # representation for newly generated TFRecords.
        if image.dtype != tf.float32:

            raise TypeError(
                "Image must use tf.float32."
            )

        # -----------------------------------------------------
        # Step 3: Validate image dimensions
        # -----------------------------------------------------

        # Require the image shape:
        #
        # (height, width, channels)
        tf.debugging.assert_rank(
            image,
            3,
            message="Image must have three dimensions."
        )

        # Require three RGB channels.
        tf.debugging.assert_equal(
            tf.shape(image)[-1],
            3,
            message="Image must contain three RGB channels."
        )

        # Require positive image dimensions.
        tf.debugging.assert_positive(
            tf.shape(image)[:2],
            message="Image dimensions must be positive."
        )

        # -----------------------------------------------------
        # Step 4: Validate numerical values
        # -----------------------------------------------------

        # Reject NaN and infinite pixel values.
        tf.debugging.assert_all_finite(
            image,
            "Image contains NaN or infinite values."
        )

        # Reject values below zero.
        tf.debugging.assert_greater_equal(
            image,
            0.0,
            message="Image contains pixel values below 0."
        )

        # Reject values above one.
        tf.debugging.assert_less_equal(
            image,
            1.0,
            message="Image contains pixel values above 1."
        )

        # Return the validated image.
        return image

    # =========================================================
    # INTERNAL UTILITIES: PSD VALIDATION
    # =========================================================

    @staticmethod
    def _validateMaterialType(
        self,
        materialType: list[float]
    ) -> list[float]:
        """
        Validate the reference particle-size distribution.

        The number of fractions is determined by the
        numFractions attribute configured during initialization.

        All fractions must be represented as percentages.

        Args:
            materialType (list[float]):
                Reference PSD vector.

        Returns:
            list[float]:
                Validated PSD values in percentage units.

        Raises:
            TypeError:
                If the input is not a numerical sequence.

            ValueError:
                If:
                - The number of fractions is incorrect.
                - Values are non-finite.
                - Negative fractions are present.
                - The total differs from approximately 100%.

        Note:
            This method validates the numerical representation.

            It does not verify the grain-size interval ordering
            or association with the physical experimental mixture.

            Those relationships must be maintained through
            the database and dataset configuration.
        """

        # ---------------------------------------------------------
        # Step 1: Validate the number of fractions
        # ---------------------------------------------------------

        if len(materialType) != self.numFractions:
            raise ValueError(
                f"Expected {self.numFractions} PSD fractions, "
                f"but received {len(materialType)}."
            )

        # ---------------------------------------------------------
        # Step 2: Convert values to floating point
        # ---------------------------------------------------------

        try:
            values = [
                float(value)
                for value in materialType
            ]

        except (TypeError, ValueError) as e:
            raise TypeError(
                "PSD fractions must contain numerical values."
            ) from e

        # ---------------------------------------------------------
        # Step 3: Validate numerical values
        # ---------------------------------------------------------

        # Reject NaN and infinite values.
        if not all(
            math.isfinite(value)
            for value in values
        ):
            raise ValueError(
                "Reference PSD contains non-finite values."
            )

        # Reject negative percentages.
        if any(value < 0 for value in values):
            raise ValueError(
                "Reference PSD contains negative fractions."
            )

        # ---------------------------------------------------------
        # Step 4: Validate the total percentage
        # ---------------------------------------------------------

        # The tolerance accounts for small rounding differences
        # in experimentally entered PSD percentages.
        if not math.isclose(
            sum(values),
            100.0,
            rel_tol=0.0,
            abs_tol=0.1
        ):
            raise ValueError(
                "Reference PSD fractions must sum "
                "to approximately 100%."
            )

        # ---------------------------------------------------------
        # Step 5: Return the validated vector
        # ---------------------------------------------------------

        return values

    # =========================================================
    # INTERNAL UTILITIES: EXAMPLE SERIALIZATION
    # =========================================================

    def _serializeExample(
        self,
        image: tf.Tensor,
        label: str,
        materialType: list[float]
    ) -> bytes:
        """
        Serialize a validated image and reference PSD.

        This method is shared by:

        - createTFRecord()
        - createTFRecordFromTensor()

        Args:
            image (tf.Tensor):
                RGB float32 image in [0, 1].

            label (str):
                Identifier associated with the image.

            materialType (list[float]):
                Reference PSD percentages.

        Returns:
            bytes:
                Serialized TensorFlow Example.

        Note:
            The serialized feature structure remains
            unchanged from the original implementation.
        """

        # -----------------------------------------------------
        # Step 1: Validate the image
        # -----------------------------------------------------

        image = self._validateImage(image)

        # -----------------------------------------------------
        # Step 2: Validate the reference PSD
        # -----------------------------------------------------

        materialType = self._validateMaterialType(
            materialType
        )

        # -----------------------------------------------------
        # Step 3: Validate the label
        # -----------------------------------------------------

        if not isinstance(label, str) or not label.strip():

            raise ValueError(
                "Image label must be a nonempty string."
            )

        # -----------------------------------------------------
        # Step 4: Retrieve image dimensions
        # -----------------------------------------------------

        # Retrieve the dimensions as Python integers.
        imageShape = tf.shape(image).numpy().tolist()

        # -----------------------------------------------------
        # Step 5: Flatten the image
        # -----------------------------------------------------

        # Convert the RGB image into a one-dimensional
        # sequence of float32 values.
        imageFlat = tf.reshape(
            image,
            [-1]
        ).numpy().tolist()

        # -----------------------------------------------------
        # Step 6: Construct the TensorFlow Example
        # -----------------------------------------------------

        example = tf.train.Example(
            features=tf.train.Features(
                feature={

                    # Flattened image pixel values.
                    "image": self.__floatFeature(
                        imageFlat
                    ),

                    # Original image dimensions.
                    "shape": self.__int64Feature(
                        imageShape
                    ),

                    # Image identifier.
                    "label": self.__stringFeature(
                        label
                    ),

                    # Reference PSD percentages.
                    "material_type": self.__floatFeature(
                        materialType
                    )
                }
            )
        )

        # -----------------------------------------------------
        # Step 7: Serialize the example
        # -----------------------------------------------------

        return example.SerializeToString()

    # =========================================================
    # IMAGE READING AND DECODING
    # =========================================================

    def readAndDecode(
        self,
        fileName: str
    ) -> tf.Tensor:
        """
        Read and normalize a JPEG image.

        Processing steps:

        1. Read the JPEG file.
        2. Decode the image into RGB.
        3. Convert uint8 values to float32 in [0, 1].

        Args:
            fileName (str):
                Path to the JPEG image.

        Returns:
            tf.Tensor:
                RGB float32 image with shape
                (height, width, 3).

                Pixel values are in [0, 1].

        Note:
            This method does not apply architecture-specific
            CNN preprocessing.
        """

        # -----------------------------------------------------
        # Step 1: Read the image
        # -----------------------------------------------------

        image = tf.io.read_file(
            fileName
        )

        # -----------------------------------------------------
        # Step 2: Decode the JPEG
        # -----------------------------------------------------

        # Decode into RGB uint8.
        image = tf.image.decode_jpeg(
            image,
            channels=3
        )

        # -----------------------------------------------------
        # Step 3: Normalize pixel values
        # -----------------------------------------------------

        # Convert uint8 [0, 255] into float32 [0, 1].
        image = tf.image.convert_image_dtype(
            image,
            tf.float32
        )

        return image

    # =========================================================
    # TFRECORD CREATION FROM IMAGE FILES
    # =========================================================

    def createTFRecord(
        self,
        fileName: str,
        label: str,
        materialType: list[float]
    ) -> bytes:
        """
        Create a serialized TFRecord example from a JPEG.

        The image is decoded and normalized before
        serialization.

        Args:
            fileName (str):
                Path to the JPEG image.

            label (str):
                Identifier associated with the image.

            materialType (list[float]):
                Six reference PSD percentages.

        Returns:
            bytes:
                Serialized TensorFlow Example.

        Note:
            This method does not write the example to disk.

            The image is stored as RGB float32 in [0, 1].

            Reference PSD values remain in percentage units.
        """

        # -----------------------------------------------------
        # Step 1: Read and normalize the image
        # -----------------------------------------------------

        image = self.readAndDecode(
            fileName=fileName
        )

        # -----------------------------------------------------
        # Step 2: Serialize the example
        # -----------------------------------------------------

        return self._serializeExample(
            image=image,
            label=label,
            materialType=materialType
        )

    # =========================================================
    # TFRECORD CREATION FROM IMAGE TENSORS
    # =========================================================

    def createTFRecordFromTensor(
        self,
        image: tf.Tensor,
        label: str,
        materialType: list[float]
    ) -> bytes:
        """
        Create a serialized TFRecord example from a tensor.

        The supplied image must already use the agreed
        RGB float32 representation in [0, 1].

        Args:
            image (tf.Tensor):
                RGB float32 image.

            label (str):
                Identifier associated with the image.

            materialType (list[float]):
                Six reference PSD percentages.

        Returns:
            bytes:
                Serialized TensorFlow Example.

        Raises:
            TypeError:
                If the image has an unsupported data type.

            ValueError:
                If the PSD or label is invalid.

        Note:
            The method does not normalize or clip the image.

            Invalid numerical representations produce errors
            rather than being silently corrected.
        """

        # Use the shared serialization method.
        #
        # This ensures that images created from files
        # and tensors follow the same validation rules.
        return self._serializeExample(
            image=image,
            label=label,
            materialType=materialType
        )

    # =========================================================
    # INTERNAL UTILITIES: TFRECORD PARSING
    # =========================================================

    @staticmethod
    def _parseExample(
        self,
        example: tf.Tensor
    ) -> tuple:
        """
        Deserialize a TensorFlow Example.

        The parser reconstructs:

        1. Image tensor.
        2. Image label.
        3. Reference PSD vector.

        The number of PSD fractions is determined by
        the numFractions attribute.

        Args:
            example (tf.Tensor):
                Serialized TensorFlow Example.

        Returns:
            tuple:
                (image, label, materialType)

                image:
                    Reconstructed RGB image tensor.

                label:
                    String identifier associated with the image.

                materialType:
                    Reference PSD vector containing
                    numFractions values.

        Raises:
            tf.errors.InvalidArgumentError:
                If the serialized data does not match
                the expected feature structure.

        Note:
            The parser preserves the numerical values
            stored in the TFRecord.

            It does not automatically normalize historical
            TFRecords or apply architecture-specific preprocessing.
        """

        # ---------------------------------------------------------
        # Step 1: Define the serialized feature structure
        # ---------------------------------------------------------

        featureDescription = {

            # Flattened image pixel values.
            "image": tf.io.VarLenFeature(
                tf.float32
            ),

            # Original image dimensions.
            "shape": tf.io.FixedLenFeature(
                [3],
                tf.int64
            ),

            # Image identifier.
            "label": tf.io.FixedLenFeature(
                [],
                tf.string
            ),

            # Reference PSD vector.
            #
            # The number of fractions is configured
            # when the TFRecorder instance is created.
            "material_type": tf.io.FixedLenFeature(
                [self.numFractions],
                tf.float32
            )
        }

        # ---------------------------------------------------------
        # Step 2: Parse the serialized example
        # ---------------------------------------------------------

        record = tf.io.parse_single_example(
            example,
            featureDescription
        )

        # ---------------------------------------------------------
        # Step 3: Reconstruct the image
        # ---------------------------------------------------------

        # Convert the sparse image representation
        # into a dense tensor.
        image = tf.sparse.to_dense(
            record["image"]
        )

        # Restore the original image dimensions.
        image = tf.reshape(
            image,
            record["shape"]
        )

        # ---------------------------------------------------------
        # Step 4: Retrieve the remaining features
        # ---------------------------------------------------------

        # Retrieve the image identifier.
        label = record["label"]

        # Retrieve the reference PSD vector.
        materialType = record["material_type"]

        # ---------------------------------------------------------
        # Step 5: Return the reconstructed example
        # ---------------------------------------------------------

        return (
            image,
            label,
            materialType
        )

    # =========================================================
    # READING INDIVIDUAL TFRECORD FILES
    # =========================================================

    def readTFRecord(
        self,
        fileName: str
    ) -> tf.data.Dataset:
        """
        Read and deserialize a TFRecord file.

        Args:
            fileName (str):
                Path to the TFRecord file.

        Returns:
            tf.data.Dataset:
                Dataset containing tuples of:

                - image
                - label
                - materialType

        Note:
            Stored image values are preserved.

            The method does not distinguish historical
            normalization conventions automatically.
        """

        # -----------------------------------------------------
        # Step 1: Open the TFRecord dataset
        # -----------------------------------------------------

        dataset = tf.data.TFRecordDataset(
            fileName
        )

        # -----------------------------------------------------
        # Step 2: Parse the serialized examples
        # -----------------------------------------------------

        dataset = dataset.map(
            self._parseExample,
            num_parallel_calls=tf.data.AUTOTUNE
        )

        return dataset

    # =========================================================
    # READING MULTIPLE TFRECORD FILES
    # =========================================================

    def readMultipleTFRecords(
        self,
        fileNames: list[str]
    ) -> tf.data.Dataset:
        """
        Read and deserialize multiple TFRecord files.

        The method uses parallel interleaving to read
        serialized examples from multiple files.

        Args:
            fileNames (list[str]):
                Paths to TFRecord files.

        Returns:
            tf.data.Dataset:
                Dataset containing tuples of:

                - image
                - label
                - materialType

        Note:
            Parallel interleaving may change the order
            in which examples are returned.

            Dataset ordering and random seeds should
            be controlled when reproducibility is required.
        """

        # -----------------------------------------------------
        # Step 1: Create a dataset of filenames
        # -----------------------------------------------------

        filesDataset = tf.data.Dataset.from_tensor_slices(
            fileNames
        )

        # -----------------------------------------------------
        # Step 2: Read files using parallel interleaving
        # -----------------------------------------------------

        dataset = filesDataset.interleave(
            lambda file: tf.data.TFRecordDataset(file),
            cycle_length=tf.data.AUTOTUNE,
            num_parallel_calls=tf.data.AUTOTUNE
        )

        # -----------------------------------------------------
        # Step 3: Parse the serialized examples
        # -----------------------------------------------------

        dataset = dataset.map(
            self._parseExample,
            num_parallel_calls=tf.data.AUTOTUNE
        )

        return dataset

    # =========================================================
    # SAVING TFRECORD FILES
    # =========================================================

    def saveTFRecord(
        self,
        fileName: str,
        filePath: str,
        TFRecord: bytes
    ) -> None:
        """
        Save a serialized TensorFlow Example to disk.

        The method creates a TFRecord file containing
        the supplied serialized example.

        Args:
            fileName (str):
                Name of the TFRecord file.

            filePath (str):
                Destination directory.

            TFRecord (low Example.

        Returns:
            None

        Raises:
            FileExistsError:
                If the destination file already exists.

            OSError:
                If the file cannot be written.

        Note:
            Existing TFRecord files are not intentionally
            overwritten.

            The destination directory must already exist.

            The writer is automatically closed when
            leaving the context manager.

            The existence check does not provide an atomic
            guarantee against concurrent writers.
        """

        # -----------------------------------------------------
        # Step 1: Construct the destination path
        # -----------------------------------------------------

        storeLocation = os.path.join(
            filePath,
            fileName
        )

        # -----------------------------------------------------
        # Step 2: Protect existing experimental records
        # -----------------------------------------------------

        # Prevent accidental overwriting of historical
        # or previously generated TFRecords.
        if os.path.exists(storeLocation):

            raise FileExistsError(
                f"TFRecord already exists: {storeLocation}"
            )

        # -----------------------------------------------------
        # Step 3: Write the serialized example
        # -----------------------------------------------------

        # The context manager automatically closes
        # the TFRecord writer after writing.
        with tf.io.TFRecordWriter(
            storeLocation
        ) as writer:

            writer.write(
                TFRecord
            )

        return None