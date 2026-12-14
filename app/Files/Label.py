"""
Label generation module for the PSD computer vision project.

This module provides utilities for generating standardized labels
for experimental samples and their derived image data.

The labeling system distinguishes four levels:

1. PreparedSample:
   A physically prepared soil mixture with a nominal PSD.

2. Sample:
   An individual photograph of a prepared mixture.

3. Preprocessing:
   A tile or other preprocessing output derived from a photograph.

4. TFRecording:
   A serialized image record associated with a preprocessing
   or augmentation operation.

A prepared mixture may be photographed several times after
remixing the material to obtain different surface arrangements.

These photographs share the nominal PSD of the prepared mixture,
but represent different visual observations.

Database primary and foreign keys establish the relationships
between records. Labels provide human-readable identification
and should not replace those relationships.
"""

# ================================================================
# REQUIRED LIBRARIES
# ================================================================

# Standard library for handling filenames and extensions.
import os

# Database utility for retrieving experimental records.
from app.Database.Database import Database


# ================================================================
# SAMPLE LABELING
# ================================================================

class LabelSample(Database):
    """
    Generate labels for photographs of prepared soil mixtures.

    The class retrieves the selected dataset and prepared
    mixture from the database.

    Each photograph label contains:

    1. Prepared sample label:
       Identifies the physical soil mixture.

    2. Image identifier:
       Distinguishes photographs of the same mixture.

    3. SampleID:
       Uses the database-generated identifier to ensure
       that different photograph records receive different
       labels.

    Example:
        Prepared sample:
            HSU-HH_S_001

        First photograph:
            HSU-HH_S_001_IMG_000001

        Second photograph:
            HSU-HH_S_001_IMG_000002

    The numerical component corresponds to SampleID,
    not necessarily to the order of photographs within
    an individual prepared mixture.

    Args:
        dbFile (str):
            Path to the SQLite database.

        datasetID (int):
            Identifier of the selected experimental dataset.

        preparedSampleID (int):
            Identifier of the physical soil mixture.

    Note:
        The Sample record must already exist in the database
        before its final label can be generated.

        The method does not create or modify Sample records.

        Label uniqueness is based on the database-generated
        SampleID rather than the number of existing samples.

        Existing experimental labels are not modified.
    """

    def __init__(
        self,
        dbFile: str,
        datasetID: int,
        preparedSampleID: int
    ) -> None:
        """
        Initialize the sample label generator.

        Args:
            dbFile (str):
                Path to the SQLite database.

            datasetID (int):
                Identifier of the experimental dataset.

            preparedSampleID (int):
                Identifier of the physical mixture.

        Raises:
            ValueError:
                If an identifier is not a positive integer.
        """

        # Initialize the database utility.
        super().__init__(dbFile=dbFile)

        # Validate the supplied identifiers.
        if (
            type(datasetID) is not int
            or datasetID <= 0
        ):
            raise ValueError(
                "datasetID must be a positive integer."
            )

        if (
            type(preparedSampleID) is not int
            or preparedSampleID <= 0
        ):
            raise ValueError(
                "preparedSampleID must be a positive integer."
            )

        # Store the selected dataset identifier.
        self._datasetID = datasetID

        # Store the physical mixture identifier.
        self._preparedSampleID = preparedSampleID

    # ============================================================
    # INTERNAL UTILITIES
    # ============================================================

    @staticmethod
    def _sanitize(text: str) -> str:
        """
        Standardize a label component.

        Removes surrounding whitespace and replaces
        spaces and selected filesystem separators
        with hyphens.

        Args:
            text (str):
                Label component to standardize.

        Returns:
            str:
                Standardized label component.

        Raises:
            ValueError:
                If the resulting component is empty.
        """

        # Convert the supplied value into a string.
        result = str(text).strip()

        # Replace characters unsuitable for filenames.
        for character in (" ", "/", "\\", ":"):
            result = result.replace(character, "-")

        # Reject empty components.
        if not result:
            raise ValueError(
                "Label component cannot be empty."
            )

        return result

    def _loadPreparedSample(self) -> dict:
        """
        Retrieve the selected physical mixture.

        The query verifies that PreparedSample belongs
        to the selected Dataset.

        Returns:
            dict:
                Record containing:
                - PreparedSampleID
                - DatasetID
                - SampleLabel

        Raises:
            ValueError:
                If the prepared mixture does not exist
                in the selected dataset.

            sqlite3.Error:
                If the database query fails.
        """

        # Open the database connection.
        self.openConnection()

        try:

            # Retrieve the selected prepared mixture.
            #
            # Both identifiers are checked to prevent
            # associating a photograph with the wrong dataset.
            results = self.fetchInfo(
                statement="""
                    SELECT
                        PreparedSampleID,
                        DatasetID,
                        SampleLabel

                    FROM PreparedSample

                    WHERE PreparedSampleID = ?
                      AND DatasetID = ?
                """,
                values=(
                    self._preparedSampleID,
                    self._datasetID
                )
            )

            # Verify that the requested mixture exists.
            if not results:
                raise ValueError(
                    "Prepared sample not found in "
                    "the selected dataset."
                )

            # Return the prepared mixture information.
            return results[0]

        finally:

            # Close the database connection.
            self.closeConnection()

    def _validateSample(self, sampleID: int) -> None:
        """
        Verify that a photograph belongs to the selected
        physical mixture and experimental dataset.

        Args:
            sampleID (int):
                Database identifier of the photograph.

        Raises:
            ValueError:
                If the photograph does not exist or
                its database relationships do not match.
        """

        # Open the database connection.
        self.openConnection()

        try:

            # Verify the relationship between:
            #
            # - SampleID
            # - PreparedSampleID
            # - DatasetID
            results = self.fetchInfo(
                statement="""
                    SELECT SampleID

                    FROM Sample

                    WHERE SampleID = ?
                      AND PreparedSampleID = ?
                      AND DatasetID = ?
                """,
                values=(
                    sampleID,
                    self._preparedSampleID,
                    self._datasetID
                )
            )

            if not results:
                raise ValueError(
                    "Sample does not belong to the "
                    "selected prepared mixture and dataset."
                )

        finally:

            # Close the database connection.
            self.closeConnection()

    # ============================================================
    # PUBLIC API
    # ============================================================

    def generateSampleLabel(
        self,
        sampleID: int
    ) -> str:
        """
        Generate the final label for an existing photograph.

        The label combines the prepared mixture identifier
        with the database-generated SampleID.

        Args:
            sampleID (int):
                Identifier of the photograph in the Sample table.

        Returns:
            str:
                Standardized photograph label.

        Example:
            PreparedSample.SampleLabel:
                HSU-HH_S_001

            Sample.SampleID:
                25

            Generated label:
                HSU-HH_S_001_IMG_000025

        Raises:
            ValueError:
                If the SampleID is invalid or the photograph
                is not associated with the selected mixture.

        Note:
            The method generates a label but does not
            update the Sample table.

            The calling function is responsible for
            registering the generated label.
        """

        # --------------------------------------------------------
        # Step 1: Validate the photograph identifier
        # --------------------------------------------------------

        if (
            type(sampleID) is not int
            or sampleID <= 0
        ):
            raise ValueError(
                "sampleID must be a positive integer."
            )

        # --------------------------------------------------------
        # Step 2: Retrieve the physical mixture
        # --------------------------------------------------------

        preparedSample = self._loadPreparedSample()

        # --------------------------------------------------------
        # Step 3: Validate the photograph relationship
        # --------------------------------------------------------

        self._validateSample(sampleID)

        # --------------------------------------------------------
        # Step 4: Prepare the mixture label
        # --------------------------------------------------------

        preparedLabel = self._sanitize(
            preparedSample["SampleLabel"]
        )

        # --------------------------------------------------------
        # Step 5: Generate the photograph label
        # --------------------------------------------------------

        # The number corresponds to the database SampleID.
        #
        # Leading zeros improve readability.
        #
        # Numbers exceeding six digits are not truncated.
        imageNumber = str(sampleID).zfill(6)

        # Combine the physical mixture and photograph IDs.
        label = f"{preparedLabel}_IMG_{imageNumber}"

        return label


# ================================================================
# PREPROCESSING LABELING
# ================================================================

class LabelPreprocessing:
    """
    Generate standardized labels for preprocessing outputs.

    Each preprocessing label contains:

    1. Source photograph label.
    2. Preprocessing operation identifier.
    3. Sequential output number.

    Example:
        Source photograph:
            HSU-HH_S_001_IMG_000025

        Preprocessing type:
            F

        Output number:
            1

        Generated label:
            HSU-HH_S_001_IMG_000025_F_01

    Args:
        sampleLabel (str):
            Label of the source photograph.

        preprocessingType (str):
            Identifier of the preprocessing operation.
            Defaults to "RAW".

    Note:
        This class does not access the database.

        The generated labels do not replace the foreign-key
        relationships between Sample, TFRecording,
        JunctionPre, and Preprocessing.

        Output numbers must be managed consistently
        by the preprocessing pipeline.
    """

    def __init__(
        self,
        sampleLabel: str,
        preprocessingType: str = "RAW"
    ) -> None:
        """
        Initialize the preprocessing label generator.

        Args:
            sampleLabel (str):
                Identifier of the source photograph.

            preprocessingType (str):
                Identifier of the preprocessing operation.
        """

        # Store the source photograph label.
        self._sampleLabel = self._validateText(
            sampleLabel,
            "sampleLabel"
        )

        # Store the preprocessing operation identifier.
        self._preprocessingType = self._validateText(
            preprocessingType,
            "preprocessingType"
        )

    # ============================================================
    # INTERNAL UTILITIES
    # ============================================================

    @staticmethod
    def _validateText(
        value: str,
        fieldName: str
    ) -> str:
        """
        Validate a text component used in a label.

        Args:
            value (str):
                Text to validate.

            fieldName (str):
                Name of the corresponding parameter.

        Returns:
            str:
                Validated text without surrounding whitespace.

        Raises:
            ValueError:
                If the supplied value is empty.
        """

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"{fieldName} must be a nonempty string."
            )

        return value.strip()

    # ============================================================
    # PROPERTY MANAGEMENT
    # ============================================================

    def setProperties(
        self,
        sampleLabel: str,
        preprocessingType: str | None = None
    ) -> None:
        """
        Update the properties used for label generation.

        Args:
            sampleLabel (str):
                New source photograph label.

            preprocessingType (str | None):
                New preprocessing operation identifier.

                If None, the previous operation identifier
                is preserved.

        Returns:
            None
        """

        # Update the source photograph label.
        self._sampleLabel = self._validateText(
            sampleLabel,
            "sampleLabel"
        )

        # Update the preprocessing type when provided.
        if preprocessingType is not None:

            self._preprocessingType = self._validateText(
                preprocessingType,
                "preprocessingType"
            )

    # ============================================================
    # LABEL GENERATION
    # ============================================================

    def generatePreprocessingLabel(
        self,
        number: int
    ) -> str:
        """
        Generate a label for a preprocessing output.

        Args:
            number (int):
                Positive sequential number identifying
                the preprocessing output.

        Returns:
            str:
                Generated preprocessing label.

        Example:
            HSU-HH_S_001_IMG_000025_F_01

        Raises:
            ValueError:
                If number is not a positive integer.

        Note:
            Numbers greater than 99 are not truncated.

            The method does not register the output
            in the database.
        """

        # --------------------------------------------------------
        # Step 1: Validate the output number
        # --------------------------------------------------------

        if (
            type(number) is not int
            or number <= 0
        ):
            raise ValueError(
                "number must be a positive integer."
            )

        # --------------------------------------------------------
        # Step 2: Remove any filename extension
        # --------------------------------------------------------

        # Example:
        # HSU-HH_S_001_IMG_000025.jpg
        #
        # becomes:
        # HSU-HH_S_001_IMG_000025
        sampleLabel = os.path.splitext(
            self._sampleLabel
        )[0]

        # --------------------------------------------------------
        # Step 3: Generate the preprocessing label
        # --------------------------------------------------------

        return "_".join([
            sampleLabel,
            self._preprocessingType,
            str(number).zfill(2)
        ])


# ================================================================
# TFRECORD LABELING
# ================================================================

class LabelTFRecording:
    """
    Generate standardized labels for TensorFlow Record files.

    The label combines:

    1. Preprocessing label:
       Identifies the source photograph and preprocessing output.

    2. Augmentation type:
       Identifies the augmentation operation.

    Example:
        Preprocessing label:
            HSU-HH_S_001_IMG_000025_F_01

        Augmentation type:
            ROT

        Generated label:
            HSU-HH_S_001_IMG_000025_F_01_ROT

    Args:
        preprocessingLabel (str):
            Identifier of the preprocessing output.

        augmentationType (str):
            Identifier of the augmentation operation.

    Note:
        This class generates labels only.

        It does not create TFRecord files, perform augmentation,
        or register database records.

        The label does not include a file extension.

        Multiple outputs generated with the same preprocessing
        label and augmentation type would receive identical
        labels. The calling pipeline must provide an additional
        identifier if multiple such outputs are possible.
    """

    def __init__(
        self,
        preprocessingLabel: str,
        augmentationType: str
    ) -> None:
        """
        Initialize the TFRecord label generator.

        Args:
            preprocessingLabel (str):
                Identifier of the preprocessing output.

            augmentationType (str):
                Identifier of the augmentation operation.
        """

        # Store the preprocessing identifier.
        self._preprocessingLabel = self._validateText(
            preprocessingLabel,
            "preprocessingLabel"
        )

        # Store the augmentation identifier.
        self._augmentationType = self._validateText(
            augmentationType,
            "augmentationType"
        )

    # ============================================================
    # INTERNAL UTILITIES
    # ============================================================

    @staticmethod
    def _validateText(
        value: str,
        fieldName: str
    ) -> str:
        """
        Validate a label component.

        Args:
            value (str):
                Text to validate.

            fieldName (str):
                Name of the corresponding parameter.

        Returns:
            str:
                Validated text without surrounding whitespace.

        Raises:
            ValueError:
                If the supplied value is empty.
        """

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"{fieldName} must be a nonempty string."
            )

        return value.strip()

    # ============================================================
    # PROPERTY MANAGEMENT
    # ============================================================

    def setProperties(
        self,
        preprocessingLabel: str,
        augmentationType: str
    ) -> None:
        """
        Update the properties used for TFRecord labeling.

        Args:
            preprocessingLabel (str):
                New preprocessing identifier.

            augmentationType (str):
                New augmentation identifier.

        Returns:
            None
        """

        # Update the preprocessing identifier.
        self._preprocessingLabel = self._validateText(
            preprocessingLabel,
            "preprocessingLabel"
        )

        # Update the augmentation identifier.
        self._augmentationType = self._validateText(
            augmentationType,
            "augmentationType"
        )

    # ============================================================
    # LABEL GENERATION
    # ============================================================

    def generateTensorFlowRecordLabel(self) -> str:
        """
        Generate a standardized TFRecord label.

        Returns:
            str:
                Label combining the preprocessing identifier
                and augmentation operation.

        Example:
            HSU-HH_S_001_IMG_000025_F_01_ROT

        Note:
            The returned label does not contain a file extension.

            Database registration and filename uniqueness
            must be handled by the calling application.
        """

        # --------------------------------------------------------
        # Step 1: Prepare the preprocessing label
        # --------------------------------------------------------

        # Remove an existing filename extension, if present.
        preprocessingLabel = os.path.splitext(
            self._preprocessingLabel
        )[0]

        # --------------------------------------------------------
        # Step 2: Generate the TFRecord label
        # --------------------------------------------------------

        return "_".join([
            preprocessingLabel,
            self._augmentationType
        ])