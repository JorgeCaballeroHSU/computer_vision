"""
Filesystem path management module for the PSD project.

This module provides the Path class, which generates and manages
directories used to store experimental images and TFRecord files.

The directory structure follows:

    baseDirectory / projectName / materialType

The project name and material type are retrieved from the SQLite
database using an explicitly selected DatasetID.

Main responsibilities:

1. Retrieve project information from the database.
2. Validate the selected experimental dataset.
3. Generate standardized filesystem paths.
4. Create directories when necessary.
5. Support configurable storage locations.
6. Propagate errors to calling functions.

The class supports Windows and Linux filesystem conventions.

IMPORTANT:
    Directory names are organizational information.

    Database primary and foreign keys remain responsible
    for maintaining relationships between experimental
    datasets, prepared samples, photographs, and TFRecords.
"""


# ================================================================
# REQUIRED LIBRARIES
# ================================================================

# Standard library for filesystem operations,
# environment variables, and directory creation.
import os

# Regular expressions used to validate and sanitize
# directory names.
import re

# Database utility for retrieving project information.
from app.Database.Database import Database


# ================================================================
# PATH MANAGEMENT
# ================================================================

class Path:
    """
    Manage filesystem directories for experimental images
    and TensorFlow Record files.

    The class retrieves project information from the Dataset
    table and constructs directory paths using:

    - ProjectName.
    - MaterialType.
    - Configured base directory.

    Supported file types:

        image:
            Original experimental photographs.

        tfrecord:
            Serialized TensorFlow Record files.

    Example:
        pathManager = Path(
            dbFile="database/database.db",
            datasetID=1
        )

        imagePath = pathManager.loadPath("image")

        tfrecordPath = pathManager.loadPath("tfrecord")

    Args:
        dbFile (str):
            Path to the SQLite database.

        datasetID (int):
            Identifier of the selected experimental dataset.

    Note:
        The class does not select datasets automatically.

        DatasetID must be provided explicitly to prevent
        files from being associated with the wrong project.

        Project information is retrieved when loadPath()
        is called, avoiding stale cached metadata.

        Directories are created automatically when needed.

        The default base directories can be overridden
        through environment variables.
    """

    # ---------------------------------------------------------
    # Supported file types
    # ---------------------------------------------------------

    # Only these file categories are accepted.
    VALID_TYPES = {
        "image",
        "tfrecord"
    }

    # ---------------------------------------------------------
    # Filesystem restrictions
    # ---------------------------------------------------------

    # Characters that are not permitted in Windows
    # directory names.
    #
    # Using these restrictions also helps maintain
    # compatibility when files are accessed through WSL.
    INVALID_CHARACTERS = r'[<>:"/\\|?*\x00-\x1f]'

    # Reserved Windows device names.
    #
    # These names should not be used as directory
    # components, even when accessed through WSL.
    RESERVED_NAMES = {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        "COM1",
        "COM2",
        "COM3",
        "COM4",
        "COM5",
        "COM6",
        "COM7",
        "COM8",
        "COM9",
        "LPT1",
        "LPT2",
        "LPT3",
        "LPT4",
        "LPT5",
        "LPT6",
        "LPT7",
        "LPT8",
        "LPT9"
    }

    def __init__(
        self,
        dbFile: str,
        datasetID: int
    ) -> None:
        """
        Initialize the filesystem path manager.

        Args:
            dbFile (str):
                Path to the SQLite database.

            datasetID (int):
                Identifier of the selected dataset.

        Raises:
            ValueError:
                If dbFile is empty or datasetID is invalid.
        """

        # -----------------------------------------------------
        # Step 1: Validate the database path
        # -----------------------------------------------------

        if not isinstance(dbFile, str) or not dbFile.strip():

            raise ValueError(
                "dbFile must be a nonempty string."
            )

        # Store the database file location.
        self.dbFile = dbFile

        # -----------------------------------------------------
        # Step 2: Validate the dataset identifier
        # -----------------------------------------------------

        # Require a positive integer.
        #
        # Boolean values are rejected because bool
        # is a subclass of int in Python.
        if type(datasetID) is not int or datasetID <= 0:

            raise ValueError(
                "datasetID must be a positive integer."
            )

        # Store the selected dataset identifier.
        self.datasetID = datasetID

        # -----------------------------------------------------
        # Step 3: Configure base directories
        # -----------------------------------------------------

        # Base directory for experimental photographs.
        #
        # The environment variable CV_PICTURES_PATH
        # overrides the default location.
        self.windowsAddressPictures = os.getenv(
            "CV_PICTURES_PATH",
            "/mnt/d/01 Picture"
        )

        # Base directory for serialized TFRecords.
        #
        # The environment variable CV_TFRECORDS_PATH
        # overrides the default location.
        self.windowsAddressTFRecords = os.getenv(
            "CV_TFRECORDS_PATH",
            "/mnt/d/02. TCRecords"
        )

    # =========================================================
    # INTERNAL UTILITIES
    # =========================================================

    @classmethod
    def _sanitize(cls, text: str) -> str:
        """
        Standardize a directory name.

        The method performs the following operations:

        1. Verifies that the input is a nonempty string.
        2. Removes leading and trailing whitespace.
        3. Replaces spaces with underscores.
        4. Replaces invalid filesystem characters.
        5. Removes trailing periods and spaces.
        6. Rejects reserved Windows device names.

        Args:
            text (str):
                Directory name to sanitize.

        Returns:
            str:
                Sanitized directory name.

        Raises:
            ValueError:
                If the directory name is empty or invalid.

        Note:
            Sanitization is intended to improve portability
            between Windows and Linux.

            Different original names can produce the same
            sanitized directory name.

            DatasetID remains the authoritative database
            identifier.
        """

        # -----------------------------------------------------
        # Step 1: Validate the input
        # -----------------------------------------------------

        if not isinstance(text, str) or not text.strip():

            raise ValueError(
                "Directory name must be a nonempty string."
            )

        # -----------------------------------------------------
        # Step 2: Normalize whitespace
        # -----------------------------------------------------

        # Remove surrounding whitespace.
        sanitized = text.strip()

        # Replace one or more whitespace characters
        # with an underscore.
        sanitized = re.sub(
            r"\s+",
            "_",
            sanitized
        )

        # -----------------------------------------------------
        # Step 3: Replace invalid characters
        # -----------------------------------------------------

        # Replace characters that are not suitable
        # for portable filesystem directory names.
        sanitized = re.sub(
            cls.INVALID_CHARACTERS,
            "-",
            sanitized
        )

        # Remove trailing periods and spaces.
        sanitized = sanitized.rstrip(". ")

        # -----------------------------------------------------
        # Step 4: Validate the result
        # -----------------------------------------------------

        # Reject empty names and directory-navigation
        # components.
        if sanitized in ("", ".", ".."):

            raise ValueError(
                "Invalid directory name after sanitization."
            )

        # Windows reserves device names even when
        # they contain filename extensions.
        baseName = sanitized.split(".")[0].upper()

        if baseName in cls.RESERVED_NAMES:

            raise ValueError(
                f"Reserved directory name: {sanitized}"
            )

        # Return the validated directory component.
        return sanitized

    def _fetchProjectMaterial(self) -> dict:
        """
        Retrieve project information for the selected dataset.

        The method queries the Dataset table using DatasetID.

        Retrieved information:

        - ProjectName.
        - MaterialType.

        Returns:
            dict:
                Dictionary containing the project name
                and material type.

        Raises:
            ValueError:
                If the selected dataset does not exist.

            sqlite3.Error:
                If the database query fails.

        Note:
            A new database connection is created for
            this operation.

            The connection is always closed using
            a finally block.

            Dataset information is not cached.
        """

        # -----------------------------------------------------
        # Step 1: Initialize database access
        # -----------------------------------------------------

        # Create a Database instance.
        db = Database(
            dbFile=self.dbFile
        )

        try:

            # Open the database connection.
            db.openConnection()

            # -------------------------------------------------
            # Step 2: Retrieve the selected dataset
            # -------------------------------------------------

            # Use a parameterized query to retrieve
            # the explicitly selected dataset.
            results = db.fetchInfo(
                statement="""
                    SELECT
                        ProjectName,
                        MaterialType

                    FROM Dataset

                    WHERE DatasetID = ?
                """,
                values=(
                    self.datasetID,
                )
            )

            # -------------------------------------------------
            # Step 3: Validate the result
            # -------------------------------------------------

            # Reject an unknown DatasetID.
            if not results:

                raise ValueError(
                    f"DatasetID {self.datasetID} "
                    "was not found in the database."
                )

            # Retrieve the selected record.
            dataset = results[0]

            # Verify that the required fields exist.
            if (
                not dataset.get("ProjectName")
                or not dataset.get("MaterialType")
            ):

                raise ValueError(
                    "The selected dataset contains "
                    "incomplete project information."
                )

            # -------------------------------------------------
            # Step 4: Return project information
            # -------------------------------------------------

            return {
                "ProjectName": dataset["ProjectName"],
                "MaterialType": dataset["MaterialType"]
            }

        finally:

            # Ensure that the connection is closed,
            # even if the query raises an exception.
            db.closeConnection()

    def _getBasePath(self, fileType: str) -> str:
        """
        Retrieve the configured base directory.

        Args:
            fileType (str):
                Type of file to store.

                Supported values:
                - "image"
                - "tfrecord"

        Returns:
            str:
                Base directory for the selected file type.

        Raises:
            ValueError:
                If fileType is unsupported or the configured
                base directory is empty.
        """

        # -----------------------------------------------------
        # Step 1: Validate the file type
        # -----------------------------------------------------

        if fileType not in self.VALID_TYPES:

            raise ValueError(
                f"Invalid fileType: {fileType}"
            )

        # -----------------------------------------------------
        # Step 2: Select the base directory
        # -----------------------------------------------------

        if fileType == "image":

            basePath = self.windowsAddressPictures

        else:

            basePath = self.windowsAddressTFRecords

        # -----------------------------------------------------
        # Step 3: Validate the configured directory
        # -----------------------------------------------------

        if not basePath or not basePath.strip():

            raise ValueError(
                f"Base directory for '{fileType}' is empty."
            )

        # Normalize and return the configured directory.
        return os.path.normpath(
            os.path.expanduser(basePath)
        )

    # =========================================================
    # PUBLIC API
    # =========================================================

    def loadPath(self, fileType: str) -> str:
        """
        Generate and retrieve a directory for the selected dataset.

        The generated directory follows:

            baseDirectory / projectName / materialType

        Procedure:

        1. Validate the requested file type.
        2. Retrieve the selected dataset information.
        3. Sanitize the project and material names.
        4. Determine the configured base directory.
        5. Construct the complete directory path.
        6. Create the directory if necessary.
        7. Return the generated path.

        Args:
            fileType (str):
                Type of directory to generate.

                Supported values:
                - "image"
                - "tfrecord"

        Returns:
            str:
                Complete directory path.

        Raises:
            ValueError:
                If the file type, dataset, or directory
                information is invalid.

            OSError:
                If the directory cannot be created.

            sqlite3.Error:
                If database retrieval fails.

        Example:
            pathManager = Path(
                dbFile="database/database.db",
                datasetID=1
            )

            imagePath = pathManager.loadPath("image")

            tfrecordPath = pathManager.loadPath("tfrecord")

        Note:
            The method does not silently return None.

            Errors are propagated to the calling function
            so that file operations cannot continue with
            an invalid destination path.

            Project information is retrieved on every call
            to avoid using outdated cached metadata.
        """

        # -----------------------------------------------------
        # Step 1: Validate the requested file type
        # -----------------------------------------------------

        if fileType not in self.VALID_TYPES:

            raise ValueError(
                f"Invalid fileType: {fileType}"
            )

        # -----------------------------------------------------
        # Step 2: Retrieve project information
        # -----------------------------------------------------

        # Retrieve the project name and material category
        # associated with the selected DatasetID.
        projectInfo = self._fetchProjectMaterial()

        # -----------------------------------------------------
        # Step 3: Sanitize directory components
        # -----------------------------------------------------

        # Standardize the project name.
        projectName = self._sanitize(
            projectInfo["ProjectName"]
        )

        # Standardize the material category.
        materialType = self._sanitize(
            projectInfo["MaterialType"]
        )

        # -----------------------------------------------------
        # Step 4: Retrieve the base directory
        # -----------------------------------------------------

        basePath = self._getBasePath(
            fileType
        )

        # -----------------------------------------------------
        # Step 5: Construct the destination path
        # -----------------------------------------------------

        # Combine the base directory with the
        # project and material identifiers.
        fullPath = os.path.normpath(
            os.path.join(
                basePath,
                projectName,
                materialType
            )
        )

        # -----------------------------------------------------
        # Step 6: Create the directory
        # -----------------------------------------------------

        # Create the directory and missing parent directories.
        #
        # If creation fails, os.makedirs() raises an
        # exception instead of returning an invalid path.
        os.makedirs(
            fullPath,
            exist_ok=True
        )

        # -----------------------------------------------------
        # Step 7: Return the destination directory
        # -----------------------------------------------------

        return fullPath