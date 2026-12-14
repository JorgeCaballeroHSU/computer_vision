"""
Database management module for the computer vision project.

This module contains classes responsible for:

1. Database connection management:
   Establishing and closing connections to the SQLite database.

2. Database operations:
   Inserting, retrieving, updating, and deleting records
   using parameterized SQL statements.

3. Transaction management:
   Managing transactions to ensure that related database
   operations are committed or rolled back together.

4. Database schema:
   Creating and initializing the tables used to store
   experimental data, image information, CamSizer measurements,
   and CNN training results.

In the soil particle-size distribution (PSD) project,
this module supports the storage and traceability of
experimental samples, reference measurements, images,
preprocessing operations, and trained neural networks.
"""

# ================================================================
# REQUIRED LIBRARIES
# ================================================================

# SQLite database library.
#
# Provides functionality for:
# - Establishing database connections.
# - Executing SQL statements.
# - Managing database transactions.
# - Handling database-specific exceptions.
import sqlite3

# Import SQLite's base exception class.
#
# Used to catch and handle errors raised during
# database operations and schema creation.
from sqlite3 import Error

# Import the contextmanager decorator.
#
# Allows transaction management through Python's
# 'with' statement.
#
# This is used by the Database.transaction() method
# to commit operations when successful and roll back
# changes when an exception occurs.
from contextlib import contextmanager


class Database:
    """
    Manages SQLite database connections and SQL operations.

    This class provides a centralized interface for database
    operations in the soil particle-size distribution (PSD)
    computer vision project.

    Main responsibilities:

    1. Establish and close database connections.
    2. Execute parameterized SQL queries.
    3. Insert, update, and delete database records.
    4. Retrieve database records as dictionaries.
    5. Manage transactions involving multiple SQL operations.
    6. Propagate database errors to calling functions.

    The implementation supports explicit transactions to
    preserve consistency between related database records.

    Each Database instance manages one SQLite connection.

    Args:
        dbFile (str):
            Path to the SQLite database file.

    Note:
        Database connections are not opened automatically.

        Operations require an active connection.

        Database errors are raised rather than silently
        converted into empty results or failure tuples.

        Individual operations commit automatically when
        executed outside an explicit transaction.

        Inside a transaction, changes are committed only
        when the entire transaction succeeds.
    """

    def __init__(self, dbFile: str) -> None:
        """
        Initialize the database manager.

        Args:
            dbFile (str):
                Path to the SQLite database file.
        """

        # Store the database file location.
        self._filePath = dbFile

        # Initialize the connection reference.
        # No connection is established at this stage.
        self.conn = None

        # Track whether an explicit transaction is active.
        self._inTransaction = False

    # =========================================================
    # CONNECTION MANAGEMENT
    # =========================================================

    def openConnection(self) -> None:
        """
        Establish a connection to the SQLite database.

        The connection is configured to:

        - Enforce foreign key constraints.
        - Return query results as sqlite3.Row objects.
        - Wait up to 30 seconds when the database is locked.

        Raises:
            sqlite3.Error:
                If the database connection cannot be established.
        """

        # Avoid opening another connection when one
        # is already active.
        if self.conn is not None:
            return

        # Establish the SQLite connection.
        self.conn = sqlite3.connect(
            self._filePath,
            timeout=30.0
        )

        try:

            # Enable foreign key constraint enforcement.
            self.conn.execute(
                "PRAGMA foreign_keys = ON;"
            )

            # Configure database queries to return rows
            # that can be accessed using column names.
            self.conn.row_factory = sqlite3.Row

            # Configure SQLite to wait when the database
            # is temporarily locked by another connection.
            self.conn.execute(
                "PRAGMA busy_timeout = 30000;"
            )

        except Exception:

            # Close the connection if configuration fails.
            self.conn.close()
            self.conn = None

            raise

    def closeConnection(self) -> None:
        """
        Close the active database connection.

        An active transaction is rolled back before
        closing the connection.

        Returns:
            None
        """

        if self.conn is not None:

            try:

                # Roll back uncommitted changes.
                if self.conn.in_transaction:
                    self.conn.rollback()

            finally:

                # Release the database connection.
                self.conn.close()

                # Reset connection and transaction state.
                self.conn = None
                self._inTransaction = False

    # =========================================================
    # INTERNAL UTILITIES
    # =========================================================

    def _getConnection(self) -> sqlite3.Connection:
        """
        Retrieve the active database connection.

        Returns:
            sqlite3.Connection:
                Active SQLite connection.

        Raises:
            RuntimeError:
                If no database connection is available.
        """

        if self.conn is None:
            raise RuntimeError(
                "Database connection is not open."
            )

        return self.conn

    def _execute(
        self,
        statement: str,
        values: tuple = ()
    ) -> sqlite3.Cursor:
        """
        Execute a parameterized SQL statement.

        This internal method centralizes SQL execution
        and transaction handling.

        Args:
            statement (str):
                SQL statement to execute.

            values (tuple):
                Values associated with SQL placeholders.

        Returns:
            sqlite3.Cursor:
                Cursor containing the execution result.

        Note:
            Changes are committed automatically when
            no explicit transaction is active.

            Inside an explicit transaction, the commit
            is deferred until the transaction completes.
        """

        conn = self._getConnection()

        try:

            # Execute the SQL statement.
            cursor = conn.execute(
                statement,
                values
            )

            # Commit only when an explicit transaction
            # is not active.
            if not self._inTransaction:
                conn.commit()

            return cursor

        except sqlite3.Error:

            # Roll back standalone operations.
            #
            # When an explicit transaction is active,
            # the transaction manager handles rollback.
            if not self._inTransaction:
                conn.rollback()

            # Propagate the original SQLite exception.
            raise

    # =========================================================
    # TRANSACTION MANAGEMENT
    # =========================================================

    @contextmanager
    def transaction(self):
        """
        Execute multiple database operations atomically.

        All operations inside the transaction are committed
        together if they succeed.

        If an exception occurs, all uncommitted changes
        within the transaction are rolled back.

        Example:
            with db.transaction():

                db.insertItemsTable(
                    "INSERT INTO Dataset (...) VALUES (...)",
                    (...)
                )

                db.insertItemsTable(
                    "INSERT INTO PreparedSample (...) VALUES (...)",
                    (...)
                )

        Raises:
            RuntimeError:
                If a nested transaction is attempted.

            sqlite3.Error:
                If transaction initialization or execution fails.

        Note:
            Nested transactions are not supported.

            The transaction covers SQLite operations only.
            Filesystem operations require separate handling.
        """

        conn = self._getConnection()

        # Prevent accidental nested transactions.
        if self._inTransaction:
            raise RuntimeError(
                "Nested transactions are not supported."
            )

        # Prevent starting a managed transaction while
        # another SQLite transaction is already active.
        if conn.in_transaction:
            raise RuntimeError(
                "A database transaction is already active."
            )

        # Start an explicit transaction.
        #
        # BEGIN IMMEDIATE obtains the write reservation
        # before executing the transaction's statements.
        conn.execute("BEGIN IMMEDIATE;")

        self._inTransaction = True

        try:

            # Execute the operations inside the with block.
            yield self

            # Commit all changes if every operation succeeds.
            conn.commit()

        except Exception:

            # Roll back all uncommitted changes if
            # any operation fails.
            conn.rollback()

            raise

        finally:

            # Reset transaction state.
            self._inTransaction = False

    # =========================================================
    # DATA INSERTION
    # =========================================================

    def insertItemsTable(
        self,
        query: str,
        values: tuple = ()
    ) -> tuple:
        """
        Insert a record into a database table.

        Args:
            query (str):
                Parameterized SQL INSERT statement.

            values (tuple):
                Values associated with the SQL placeholders.

        Returns:
            tuple:
                (lastrowid, rowcount)

        Raises:
            sqlite3.Error:
                If insertion fails.

        Note:
            lastrowid identifies the record inserted
            by this operation on this connection.
        """

        cursor = self._execute(
            statement=query,
            values=values
        )

        return (
            cursor.lastrowid,
            cursor.rowcount
        )

    # =========================================================
    # DATA RETRIEVAL
    # =========================================================

    def fetchInfo(
        self,
        statement: str,
        values: tuple = ()
    ) -> list[dict]:
        """
        Retrieve records from the database.

        Args:
            statement (str):
                Parameterized SQL SELECT statement.

            values (tuple):
                Values associated with the SQL placeholders.

        Returns:
            list[dict]:
                Retrieved records represented as dictionaries.

                Returns an empty list only when the query
                executes successfully but returns no records.

        Raises:
            sqlite3.Error:
                If the SQL query fails.
        """

        conn = self._getConnection()

        # Execute the query.
        cursor = conn.execute(
            statement,
            values
        )

        # Retrieve all matching records.
        records = cursor.fetchall()

        # Convert SQLite rows into dictionaries.
        return [
            dict(record)
            for record in records
        ]

    # =========================================================
    # DATA MODIFICATION
    # =========================================================

    def updateItem(
        self,
        updateStatement: str,
        Values: tuple
    ) -> tuple:
        """
        Update existing database records.

        Args:
            updateStatement (str):
                Parameterized SQL UPDATE statement.

            Values (tuple):
                Values associated with SQL placeholders.

        Returns:
            tuple:
                (-1, rowcount)

        Raises:
            sqlite3.Error:
                If the update fails.
        """

        cursor = self._execute(
            statement=updateStatement,
            values=Values
        )

        return (
            -1,
            cursor.rowcount
        )

    # =========================================================
    # GENERAL SQL EXECUTION
    # =========================================================

    def executeStatement(
        self,
        statement: str,
        values: tuple = ()
    ) -> tuple:
        """
        Execute a general SQL statement.

        Supports operations such as:

        - INSERT.
        - UPDATE.
        - DELETE.
        - Other SQL statements supported by SQLite.

        Args:
            statement (str):
                SQL statement to execute.

            values (tuple):
                Values associated with SQL placeholders.

        Returns:
            tuple:
                (lastrowid, rowcount)

        Raises:
            sqlite3.Error:
                If execution fails.

        Note:
            Unlike the original implementation,
            this method returns the actual lastrowid.
        """

        cursor = self._execute(
            statement=statement,
            values=values
        )

        return (
            cursor.lastrowid,
            cursor.rowcount
        )
    
class Schema(Database):
    """
    Creates and initializes the SQLite database schema used
    in the soil particle-size distribution (PSD) project.

    The database is organized into three groups:

    1. Raw experimental data:
       - Dataset
       - PreparedSample
       - CameraInfo
       - MaterialType
       - TFRecording
       - Sample
       - CamSizerMeasurement
       - CamSizerDistribution
       - CamSizerVariability

    2. Derived image data:
       - Preprocessing
       - JunctionPre
       - Augmentation
       - JunctionAugmentation

    3. CNN experiments:
       - Model
       - ModelVersion
       - ModelMetric
       - Hyperparameter
       - ModelWeights
       - DatasetSplit

    The database supports traceability between:

    - Prepared soil mixtures.
    - Nominal particle-size distributions.
    - CamSizer surface measurements.
    - Experimental photographs.
    - Preprocessed and augmented images.
    - CNN training configurations.
    - Model predictions and evaluation results.

    Args:
        dbFile (str):
            Path to the SQLite database file.

    Note:
        Tables are created using CREATE TABLE IF NOT EXISTS.

        Existing tables are not automatically modified when
        their definitions differ from the current schema.
    """

    def __init__(self, dbFile: str) -> None:
        """
        Initialize the database schema.

        Opens the database connection, creates the required
        tables, and closes the connection.

        Args:
            dbFile (str):
                Path to the SQLite database file.
        """

        # Initialize the parent Database class.
        super().__init__(dbFile)

        # Open the SQLite database connection.
        self.openConnection()

        try:

            # Create tables containing experimental data,
            # prepared samples, and CamSizer measurements.
            self.__createTables(
                self.TableSchemaRawData()
            )

            # Create tables containing preprocessing
            # and augmentation information.
            self.__createTables(
                self.TableSchemaDerivedArtifacts()
            )

            # Create tables containing CNN architectures,
            # training configurations, and results.
            self.__createTables(
                self.TableSchemaModel()
            )

        finally:

            # Ensure that the connection is closed,
            # including when table creation fails.
            self.closeConnection()

    # =========================================================
    # INTERNAL UTILITIES
    # =========================================================

    def __createTables(self, tableStatements: list) -> None:
        """
        Execute SQL statements to create database tables.

        Args:
            tableStatements (list):
                List of SQL CREATE TABLE statements.

        Returns:
            None

        Raises:
            sqlite3.Error:
                If an SQL statement fails.

        Note:
            Changes are committed after all statements
            in the supplied group execute successfully.

            If an error occurs, the transaction is rolled back
            and the exception is propagated to the caller.
        """

        try:

            # Create a database cursor.
            cursor = self.conn.cursor()

            # Execute each SQL statement.
            for statement in tableStatements:
                cursor.execute(statement)

            # Commit the schema changes.
            self.conn.commit()

        except Error as e:

            # Roll back the current transaction.
            self.conn.rollback()

            # Report the error.
            print(f"Error creating tables: {e}")

            # Propagate the error instead of silently
            # continuing with an incomplete schema.
            raise

    # =========================================================
    # RAW EXPERIMENTAL DATA TABLES
    # =========================================================

    @staticmethod
    def TableSchemaRawData() -> list:
        """
        Define tables for experimental data and CamSizer results.

        The tables store:

        - Experimental datasets.
        - Physically prepared soil mixtures.
        - Camera acquisition information.
        - Nominal PSD reference values.
        - Original photographs.
        - Raw TFRecords.
        - CamSizer surface measurements.
        - CamSizer particle-size distributions.
        - Derived surface variability statistics.

        Returns:
            list:
                SQL statements for creating the raw data tables.
        """

        # -----------------------------------------------------
        # 1. DATASET
        # -----------------------------------------------------

        # Stores general information about experimental datasets.
        #
        # DatasetID:
        # Unique identifier of the dataset.
        #
        # ProjectName:
        # Name of the research project.
        #
        # MaterialType:
        # Material category, such as sand, gravel, or mixture.
        #
        # Created:
        # Dataset creation date.
        #
        # Description:
        # Additional information about the dataset.

        dataset = """
            CREATE TABLE IF NOT EXISTS Dataset (
                DatasetID INTEGER PRIMARY KEY,
                ProjectName TEXT NOT NULL,
                MaterialType TEXT NOT NULL,
                Created DATE,
                Description TEXT NOT NULL,

                UNIQUE (
                    ProjectName,
                    MaterialType,
                    Created,
                    Description
                )
            );
        """

        # -----------------------------------------------------
        # 2. PREPARED SAMPLE
        # -----------------------------------------------------

        # Identifies each physically prepared soil mixture.
        #
        # This table distinguishes the physical experimental
        # mixture from its photographs and measurements.
        #
        # One prepared mixture may be associated with:
        #
        # - Multiple photographs.
        # - Four CamSizer surface measurements.
        # - Multiple image tiles.
        # - Multiple augmented images.
        #
        # PreparedSampleID:
        # Unique identifier of the physical mixture.
        #
        # DatasetID:
        # Dataset to which the mixture belongs.
        #
        # SampleLabel:
        # Identifier assigned to the prepared mixture.
        #
        # PreparationDate:
        # Date of mixture preparation.
        #
        # Description:
        # Additional information about preparation.

        preparedSamples = """
            CREATE TABLE IF NOT EXISTS PreparedSample (
                PreparedSampleID INTEGER PRIMARY KEY,
                DatasetID INTEGER NOT NULL,
                SampleLabel TEXT NOT NULL UNIQUE,
                PreparationDate TEXT,
                Description TEXT,

                FOREIGN KEY (DatasetID)
                    REFERENCES Dataset(DatasetID)
            );
        """

        # -----------------------------------------------------
        # 3. CAMERA INFORMATION
        # -----------------------------------------------------

        # Stores camera equipment and acquisition settings.
        #
        # CameraInfoID:
        # Unique identifier of the camera configuration.
        #
        # The remaining columns describe the equipment
        # and settings associated with image acquisition.

        cameraInfo = """
            CREATE TABLE IF NOT EXISTS CameraInfo (
                CameraInfoID INTEGER PRIMARY KEY,
                Manufacturer TEXT NOT NULL,
                CameraModel TEXT NOT NULL,
                ISO TEXT NOT NULL,
                Focus TEXT NOT NULL,
                ExposureTime TEXT NOT NULL,
                FlashMode TEXT NOT NULL,
                FocalLength INTEGER NOT NULL,
                Objective TEXT NOT NULL,
                Extension TEXT NOT NULL,

                UNIQUE (
                    Manufacturer,
                    CameraModel,
                    ISO,
                    Focus,
                    ExposureTime,
                    FlashMode,
                    FocalLength,
                    Objective,
                    Extension
                )
            );
        """

        # -----------------------------------------------------
        # 4. MATERIAL TYPE
        # -----------------------------------------------------

        # Stores reference PSD values associated with
        # the experimental soil samples.
        #
        # The columns represent the grain-size fractions
        # defined in the existing project database.
        #
        # These values should remain distinguishable from
        # the CamSizer surface measurements.
        #
        # In particular, the nominal mixture composition
        # should not be automatically replaced by the
        # mean of the four CamSizer measurements.

        materialType = """
            CREATE TABLE IF NOT EXISTS MaterialType (
                MaterialTypeID INTEGER PRIMARY KEY,
                mm0063 REAL,
                mm0125 REAL,
                mm0250 REAL,
                mm0400 REAL,
                mm0500 REAL,
                mm1000 REAL,
                mm2000 REAL,
                mm4000 REAL,
                mm8000 REAL,
                mm1600 REAL,
                mm3200 REAL,

                UNIQUE (
                    mm0063,
                    mm0125,
                    mm0250,
                    mm0400,
                    mm0500,
                    mm1000,
                    mm2000,
                    mm4000,
                    mm8000,
                    mm1600,
                    mm3200
                )
            );
        """

        # -----------------------------------------------------
        # 5. TFRECORDING
        # -----------------------------------------------------

        # Stores references to serialized image records.
        #
        # TFRecordingID:
        # Unique identifier of the TFRecord.
        #
        # Label:
        # Identifier associated with the image.
        #
        # FilePath:
        # Filesystem location of the TFRecord.

        TFRecording = """
            CREATE TABLE IF NOT EXISTS TFRecording (
                TFRecordingID INTEGER PRIMARY KEY,
                Label TEXT NOT NULL,
                FilePath TEXT NOT NULL,

                UNIQUE (
                    Label,
                    FilePath
                )
            );
        """

        # -----------------------------------------------------
        # 6. SAMPLE
        # -----------------------------------------------------

        # Stores individual photographs and their metadata.
        #
        # SampleID:
        # Unique identifier of the photograph record.
        #
        # PreparedSampleID:
        # Identifies the physical mixture represented
        # by the photograph.
        #
        # Multiple photographs may reference the same
        # PreparedSampleID.
        #
        # MaterialTypeID:
        # References the nominal PSD information.
        #
        # TFRecordingID:
        # References the corresponding serialized image.
        #
        # PreparedSampleID is currently nullable to preserve
        # compatibility with the existing registration workflow.

        sample = """
            CREATE TABLE IF NOT EXISTS Sample (
                SampleID INTEGER PRIMARY KEY,
                Label TEXT NOT NULL,
                FilePath TEXT NOT NULL,
                CaptureTime DATE NOT NULL,
                CameraInfoID INTEGER NOT NULL,
                DatasetID INTEGER NOT NULL,
                MaterialTypeID INTEGER NOT NULL,
                TFRecordingID INTEGER,
                PreparedSampleID INTEGER,

                UNIQUE (
                    CaptureTime,
                    DatasetID,
                    CameraInfoID
                ),

                FOREIGN KEY (CameraInfoID)
                    REFERENCES CameraInfo(CameraInfoID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,

                FOREIGN KEY (DatasetID)
                    REFERENCES Dataset(DatasetID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,

                FOREIGN KEY (MaterialTypeID)
                    REFERENCES MaterialType(MaterialTypeID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,

                FOREIGN KEY (TFRecordingID)
                    REFERENCES TFRecording(TFRecordingID),

                FOREIGN KEY (PreparedSampleID)
                    REFERENCES PreparedSample(PreparedSampleID)
            );
        """

        # -----------------------------------------------------
        # 7. CAMSIZER MEASUREMENT
        # -----------------------------------------------------

        # Stores metadata for each CamSizer measurement.
        #
        # Each prepared mixture is expected to have four
        # surface measurements used to investigate
        # homogenization and surface variability.
        #
        # CamSizerMeasurementID:
        # Unique identifier of the measurement.
        #
        # PreparedSampleID:
        # Identifies the physical mixture from which
        # the surface subsample was collected.
        #
        # ReplicateNumber:
        # Identifies the measurement within the group
        # of four measurements.
        #
        # This number is independent of the counter
        # contained in the original CamSizer filename.
        #
        # FileName:
        # Original CamSizer filename.
        #
        # FilePath:
        # Location of the original measurement file.
        #
        # MeasurementType:
        # Identifier of the CamSizer measurement configuration
        # or distribution basis.
        #
        # UNIQUE:
        # Prevents duplicate replicate numbers for the
        # same prepared sample.

        camSizerMeasurements = """
            CREATE TABLE IF NOT EXISTS CamSizerMeasurement (
                CamSizerMeasurementID INTEGER PRIMARY KEY,
                PreparedSampleID INTEGER NOT NULL,
                ReplicateNumber INTEGER NOT NULL,
                FileName TEXT NOT NULL,
                FilePath TEXT NOT NULL,
                MeasurementDate TEXT,
                MeasurementTime TEXT,
                MeasurementType TEXT,

                FOREIGN KEY (PreparedSampleID)
                    REFERENCES PreparedSample(PreparedSampleID),

                UNIQUE (
                    PreparedSampleID,
                    ReplicateNumber
                ),

                UNIQUE (FilePath)
            );
        """

        # -----------------------------------------------------
        # 8. CAMSIZER DISTRIBUTION
        # -----------------------------------------------------

        # Stores the particle-size distribution measured
        # during each CamSizer analysis.
        #
        # Each row represents one grain-size interval.
        #
        # CamSizerMeasurementID:
        # Identifies the corresponding CamSizer measurement.
        #
        # LowerSize:
        # Lower boundary of the grain-size interval in µm.
        #
        # UpperSize:
        # Upper boundary of the grain-size interval in µm.
        #
        # p3:
        # Interval percentage reported by CamSizer.
        #
        # Q3:
        # Cumulative percentage reported by CamSizer.
        #
        # SPHT3:
        # Particle sphericity descriptor.
        #
        # Symm3:
        # Particle symmetry descriptor.
        #
        # BL3:
        # Breadth-to-length descriptor.
        #
        # PDN:
        # Particle-count-related value reported in the file.
        #
        # The interpretation of p3 and Q3 depends on
        # the selected CamSizer measurement basis.
        #
        # These values must not automatically be treated
        # as equivalent to the nominal mass fractions.

        camSizerDistribution = """
            CREATE TABLE IF NOT EXISTS CamSizerDistribution (
                DistributionID INTEGER PRIMARY KEY,
                CamSizerMeasurementID INTEGER NOT NULL,
                LowerSize REAL NOT NULL,
                UpperSize REAL NOT NULL,
                p3 REAL,
                Q3 REAL,
                SPHT3 REAL,
                Symm3 REAL,
                BL3 REAL,
                PDN INTEGER,

                FOREIGN KEY (CamSizerMeasurementID)
                    REFERENCES CamSizerMeasurement(
                        CamSizerMeasurementID
                    ),

                UNIQUE (
                    CamSizerMeasurementID,
                    LowerSize,
                    UpperSize
                )
            );
        """

        # -----------------------------------------------------
        # 9. CAMSIZER VARIABILITY
        # -----------------------------------------------------

        # Stores derived statistics calculated from the
        # CamSizer measurements of each prepared mixture.
        #
        # These statistics describe the observed variability
        # between surface subsamples.
        #
        # They should not automatically be interpreted
        # as the expected CNN prediction error.
        #
        # PreparedSampleID:
        # Identifies the physical mixture.
        #
        # LowerSize and UpperSize:
        # Grain-size interval boundaries in µm.
        #
        # MeanFraction:
        # Mean measured fraction across the available replicates.
        #
        # StandardDeviation:
        # Standard deviation between measurements.
        #
        # MinimumFraction and MaximumFraction:
        # Minimum and maximum measured values.
        #
        # NumberOfMeasurements:
        # Number of measurements included in the calculation.
        #
        # The original CamSizer measurements remain available
        # so that these statistics can be recalculated.

        camSizerVariability = """
            CREATE TABLE IF NOT EXISTS CamSizerVariability (
                VariabilityID INTEGER PRIMARY KEY,
                PreparedSampleID INTEGER NOT NULL,
                LowerSize REAL NOT NULL,
                UpperSize REAL NOT NULL,
                MeanFraction REAL,
                StandardDeviation REAL,
                MinimumFraction REAL,
                MaximumFraction REAL,
                NumberOfMeasurements INTEGER,

                FOREIGN KEY (PreparedSampleID)
                    REFERENCES PreparedSample(PreparedSampleID),

                UNIQUE (
                    PreparedSampleID,
                    LowerSize,
                    UpperSize
                )
            );
        """

        # -----------------------------------------------------
        # Return raw experimental data table definitions
        # -----------------------------------------------------

        # Tables are ordered so that referenced tables
        # are created before their dependent tables.
        return [
            dataset,
            preparedSamples,
            cameraInfo,
            materialType,
            TFRecording,
            sample,
            camSizerMeasurements,
            camSizerDistribution,
            camSizerVariability
        ]

    # =========================================================
    # DERIVED IMAGE DATA TABLES
    # =========================================================

    @staticmethod
    def TableSchemaDerivedArtifacts() -> list:
        """
        Define tables for preprocessing and augmentation.

        The tables preserve relationships between original
        TFRecords, preprocessed images, and augmented images.

        Returns:
            list:
                SQL statements for creating the derived
                image data tables.
        """

        # -----------------------------------------------------
        # 1. PREPROCESSING
        # -----------------------------------------------------

        # Stores information about preprocessed images.
        #
        # PreprocessingID:
        # Unique identifier of the preprocessing output.
        #
        # PreprocessingType:
        # Name of the preprocessing operation.
        #
        # FilePath:
        # Location of the generated file.
        #
        # Label:
        # Identifier of the preprocessing output.

        Preprocessing = """
            CREATE TABLE IF NOT EXISTS Preprocessing (
                PreprocessingID INTEGER PRIMARY KEY,
                PreprocessingType TEXT NOT NULL,
                FilePath TEXT NOT NULL,
                Label TEXT NOT NULL,

                UNIQUE (
                    PreprocessingType,
                    FilePath,
                    Label
                )
            );
        """

        # -----------------------------------------------------
        # 2. JUNCTION PREPROCESSING
        # -----------------------------------------------------

        # Associates original TFRecords with preprocessing
        # outputs.
        #
        # One source TFRecord may produce multiple tiles.
        #
        # Each relationship is identified using:
        # - TFRecordingID.
        # - PreprocessingID.

        JunctionPre = """
            CREATE TABLE IF NOT EXISTS JunctionPre (
                JunctionPreID INTEGER PRIMARY KEY,
                TFRecordingID INTEGER NOT NULL,
                PreprocessingID INTEGER NOT NULL,

                UNIQUE (
                    TFRecordingID,
                    PreprocessingID
                ),

                FOREIGN KEY (TFRecordingID)
                    REFERENCES TFRecording(TFRecordingID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,

                FOREIGN KEY (PreprocessingID)
                    REFERENCES Preprocessing(PreprocessingID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE
            );
        """

        # -----------------------------------------------------
        # 3. AUGMENTATION
        # -----------------------------------------------------

        # Stores information about generated augmented images.
        #
        # AugmentationID:
        # Unique identifier of the augmentation.
        #
        # Method:
        # Applied augmentation operation.
        #
        # FilePath:
        # Location of the augmented image.

        Augmentation = """
            CREATE TABLE IF NOT EXISTS Augmentation (
                AugmentationID INTEGER PRIMARY KEY,
                Method TEXT NOT NULL,
                FilePath TEXT NOT NULL,

                UNIQUE (
                    Method,
                    FilePath
                )
            );
        """

        # -----------------------------------------------------
        # 4. JUNCTION AUGMENTATION
        # -----------------------------------------------------

        # Associates preprocessing outputs with their
        # corresponding augmented images.
        #
        # One preprocessing tile may have several
        # augmented versions.

        JunctionAugmentation = """
            CREATE TABLE IF NOT EXISTS JunctionAugmentation (
                JunctionAugID INTEGER PRIMARY KEY,
                PreprocessingID INTEGER NOT NULL,
                AugmentationID INTEGER NOT NULL,

                UNIQUE (
                    PreprocessingID,
                    AugmentationID
                ),

                FOREIGN KEY (PreprocessingID)
                    REFERENCES Preprocessing(PreprocessingID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,

                FOREIGN KEY (AugmentationID)
                    REFERENCES Augmentation(AugmentationID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE
            );
        """

        # Return the table definitions in dependency order.
        return [
            Preprocessing,
            JunctionPre,
            Augmentation,
            JunctionAugmentation
        ]

    # =========================================================
    # CNN MODEL AND TRAINING TABLES
    # =========================================================

    @staticmethod
    def TableSchemaModel() -> list:
        """
        Define tables for CNN training and experiment management.

        The tables store:

        - CNN architecture names.
        - Model versions.
        - Training metrics.
        - Hyperparameter configurations.
        - Saved model weights.
        - Training and validation dataset assignments.

        Returns:
            list:
                SQL statements for creating the CNN
                experiment tables.
        """

        # -----------------------------------------------------
        # 1. MODEL METRIC
        # -----------------------------------------------------

        # Stores numerical metrics associated with CNN training.
        #
        # MSE:
        # Mean Squared Error.
        #
        # r2:
        # Coefficient of determination.
        #
        # loss:
        # Loss value recorded during training.
        #
        # The current schema does not distinguish between
        # training, validation, and test metrics.

        modelMetric = """
            CREATE TABLE IF NOT EXISTS ModelMetric (
                ModelMetricID INTEGER PRIMARY KEY,
                MSE REAL,
                r2 REAL,
                loss REAL,

                UNIQUE (
                    MSE,
                    r2,
                    loss
                )
            );
        """

        # -----------------------------------------------------
        # 2. HYPERPARAMETER
        # -----------------------------------------------------

        # Stores training configurations associated
        # with model versions.
        #
        # Hyperparameters:
        # Text representation of the configuration.

        Hyperparameter = """
            CREATE TABLE IF NOT EXISTS Hyperparameter (
                HyperparameterID INTEGER PRIMARY KEY,
                Hyperparameters TEXT,

                UNIQUE (Hyperparameters)
            );
        """

        # -----------------------------------------------------
        # 3. MODEL WEIGHTS
        # -----------------------------------------------------

        # Stores paths to saved CNN model weights.
        #
        # ModelWeightsPath:
        # Filesystem location of the saved checkpoint.

        modelWeights = """
            CREATE TABLE IF NOT EXISTS ModelWeights (
                ModelWeightsID INTEGER PRIMARY KEY,
                ModelWeightsPath TEXT,

                UNIQUE (ModelWeightsPath)
            );
        """

        # -----------------------------------------------------
        # 4. MODEL
        # -----------------------------------------------------

        # Stores registered CNN architectures.
        #
        # ModelID:
        # Unique identifier of the architecture.
        #
        # ModelName:
        # Name registered in ModelFactory.
        #
        # TrainingStatus:
        # Current training status.
        #
        # CreatedAt:
        # Date and time associated with registration.

        model = """
            CREATE TABLE IF NOT EXISTS Model (
                ModelID INTEGER PRIMARY KEY,
                ModelName TEXT NOT NULL UNIQUE,
                TrainingStatus TEXT NOT NULL,
                CreatedAt DATE NOT NULL
            );
        """

        # -----------------------------------------------------
        # 5. MODEL VERSION
        # -----------------------------------------------------

        # Stores individual versions of trained CNN models.
        #
        # ModelID:
        # References the CNN architecture.
        #
        # ModelVersion:
        # Version number assigned to the experiment.
        #
        # ModelMetricID:
        # References stored performance metrics.
        #
        # HyperparameterID:
        # References the training configuration.
        #
        # ModelWeightsID:
        # References the saved model weights.
        #
        # UNIQUE:
        # Prevents duplicate version numbers for
        # the same architecture.

        modelVersion = """
            CREATE TABLE IF NOT EXISTS ModelVersion (
                ModelVersionID INTEGER PRIMARY KEY,
                ModelID INTEGER NOT NULL,
                ModelVersion INTEGER NOT NULL,
                CreatedAt DATE NOT NULL,
                ModelMetricID INTEGER,
                HyperparameterID INTEGER,
                ModelWeightsID INTEGER,

                UNIQUE (
                    ModelID,
                    ModelVersion
                ),

                FOREIGN KEY (ModelID)
                    REFERENCES Model(ModelID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,

                FOREIGN KEY (ModelMetricID)
                    REFERENCES ModelMetric(ModelMetricID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,

                FOREIGN KEY (HyperparameterID)
                    REFERENCES Hyperparameter(HyperparameterID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,

                FOREIGN KEY (ModelWeightsID)
                    REFERENCES ModelWeights(ModelWeightsID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE
            );
        """

        # -----------------------------------------------------
        # 6. DATASET SPLIT
        # -----------------------------------------------------

        # Stores dataset partition assignments associated
        # with individual CNN model versions.
        #
        # ModelVersionID:
        # Identifies the trained model version.
        #
        # DatasetID:
        # Identifies the experimental dataset.
        #
        # PreprocessingID:
        # Identifies the preprocessing tile assigned
        # to the partition.
        #
        # SplitType:
        # Identifies TRAIN or VALIDATION.
        #
        # IMPORTANT:
        # The current schema stores tile-level assignments.
        #
        # Mixture-level separation must be enforced by
        # the dataset splitting procedure.
        #
        # The schema alone does not prevent tiles from
        # the same physical mixture appearing in
        # different dataset partitions.

        DatasetSplit = """
            CREATE TABLE IF NOT EXISTS DatasetSplit (
                DatasetSplitID INTEGER PRIMARY KEY,
                ModelVersionID INTEGER NOT NULL,
                DatasetID INTEGER NOT NULL,
                PreprocessingID INTEGER NOT NULL,
                SplitType TEXT NOT NULL,

                FOREIGN KEY (ModelVersionID)
                    REFERENCES ModelVersion(ModelVersionID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,

                FOREIGN KEY (DatasetID)
                    REFERENCES Dataset(DatasetID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,

                FOREIGN KEY (PreprocessingID)
                    REFERENCES Preprocessing(PreprocessingID)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE
            );
        """

        # Return the table definitions in dependency order.
        return [
            modelMetric,
            Hyperparameter,
            modelWeights,
            model,
            modelVersion,
            DatasetSplit
        ]
    

# # class for the table CameraInfo
# class CameraInfoTable(Database):
    
#     def __init__(self, dbFile: str)->None:
#         super().__init__(dbFile)

#     # inserts the cameraInfo table. It has to be tested if the inf to be added is already there. If that is the case, no change is needed.
#     def insertCameraInfoTable(self, clientAnswer:dict)->int:

#         # inserts the cameraInfo table. It has to be tested if the inf to be added is already there. If that is the case, no change is needed.
#         lastRowID,_=self.insertItemsTable(# correct<<<-------
#             query='''INSERT INTO CameraInfo (Manufacturer, CameraModel, ISO, Focus, ExposureTime, FlashMode, FocalLength, Objective, Extension) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ''',
#             values=(clientAnswer.get('Manufacturer'),       # Manufacturer corresponds to the manufacturer of the camera used to take the picture. It is obtained from the exif data of the picture.
#                     clientAnswer.get('CameraModel'),        # CameraModel corresponds to the model of the camera used to take the picture. It is obtained from the exif data of the picture.
#                     clientAnswer.get('ISO'),                # ISO corresponds to the ISO used to take the picture. It is obtained from the exif data of the picture.
#                     clientAnswer.get('Focus'),              # Focus corresponds to the focus used to take the picture. It is obtained from the exif data of the picture.
#                     clientAnswer.get('ExposureTime'),       # Exposuretime corresponds to the exposure time used to take the picture. It is obtained from the exif data of the picture.
#                     clientAnswer.get('FlashMode'),          # FlashMode corresponds to the flash mode used to take the picture. It is obtained from the exif data of the picture.
#                     clientAnswer.get('FocalLength'),        # FocalLength corresponds to the focal length used to take the picture. It is obtained from the exif data of the picture.
#                     clientAnswer.get('Objective'),          # Objective corresponds to the objective used to take the picture. It is obtained from the exif data of the picture.
#                     clientAnswer.get('Extension'))          # Extension corresponds to the extension used to take the picture. It is obtained fromthe exif data ofthe picture.
#         )

#         # returns the last id of the CameraInfo table.
#         return lastRowID
    
#         # updates the a parameter of the CameraInfo table
#     def updateCameraInfoTable(self, clientAnswer:dict)->None:

#         # defines the statement of the row update
#         statement= "UPDATE CameraInfo SET Manufacturer=?, CameraModel=?, ISO=?, Focus=?, Exposuretime=?," \
#         "FlashMode=?,FocalLength=?,Objective=?,Extension=? WHERE CameraInfoID=?"

#         # executes the statement
#         self.updateItem(updateStatement=statement,Values=(
#             clientAnswer['Manufacturer'],
#             clientAnswer['CameraModel'],
#             clientAnswer['ISO'],
#             clientAnswer['Focus'],
#             clientAnswer['Exposuretime'],
#             clientAnswer['FlashMode'],
#             clientAnswer['FocalLength'],
#             clientAnswer['Objective'],
#             clientAnswer['Extension'],
#             clientAnswer['CameraInfoID']
#         ))

#         # returns None
#         return None
    
#     # deletes the defined CameraInfo row
#     def deleteCameraInfoTable(self, clientAnswer:dict)->None:

#         # defines statement to for the deletion of the raw dataset
#         statementeCameraInfoTable='DELETE FROM CameraInfo WHERE CameraInfoID = ?'

#         # executes statement
#         self.updateItem(updateStatement=statementeCameraInfoTable,Values=(clientAnswer['CameraInfoID'],))

#         return None
    
#     # fetchs the database in the CameraInfo table
#     def fetchCameraInfo(self)-> dict:

#         # fetches the dataset from the database
#         dataset=self.fetchInfo(statement='''SELECT * FROM CameraInfo''')

#         # returns the dataset
#         return dataset

# # class for the table Dataset
# class DatasetTable(Database):

#     def __init__(self, dbFile: str)->None:
#         super().__init__(dbFile)
        

#     # inserts the Dataset table. It has to be tested if the inf to be added is already there. If that is the case, no change is needed.
#     def insertDatasetTable(self, clientAnswer:dict)->int:

#         # inserts the Dataset table. It has to be tested if the inf to be added is already there. If that is the case, no change is needed.
#         lastRowID,_=self.insertItemsTable(
#             query='''INSERT INTO Dataset (ProjectName, MaterialType, Created, Description) VALUES (?, ?, ?, ?) ''',
#             values=(clientAnswer.get('ProjectName'), clientAnswer.get('MaterialType'), clientAnswer.get('Created'), clientAnswer.get('Description'))
#         )

#         # returns the last id of the Dataset table.
#         return lastRowID
    
#     # updates the a parameter of the Dataset table
#     def updateDatasetTable(self, clientAnswer:dict)->None:

#         # defines the statement of the row update
#         statement= "UPDATE Dataset SET ProjectName=?, MaterialType=?, Created=?, Description=? WHERE DatasetID=?"

#         # executes the statement
#         self.updateItem(updateStatement=statement,Values=(
#             clientAnswer['ProjectName'],
#             clientAnswer['MaterialType'],
#             clientAnswer['Created'],
#             clientAnswer['Description'],
#             clientAnswer['DatasetID']
#         ))

#         # returns None
#         return None
    
#     # deletes the defined dataset row
#     def deleteDatasetTable(self, clientAnswer:dict)->None:

#         # defines statement to for the deletion of the raw dataset
#         statementeSampleTable='DELETE FROM Dataset WHERE DatasetID = ?'

#         # executes statement
#         self.updateItem(updateStatement=statementeSampleTable,Values=(clientAnswer['DatasetID'],))

#         return None

#     # fetchs the database in te table Dataset
#     def fetchDataset(self)-> dict:

#         # fetches the dataset from the database
#         dataset=self.fetchInfo(statement='''SELECT * FROM Dataset''')

#         # returns the dataset
#         return dataset
    
# # class for the table MatrialType
# class MaterialTypeTable(Database):

#     def __init__(self, dbFile: str)->None:
#         super().__init__(dbFile)

#     # inserts the MaterialType table. It has to be tested if the inf to be added is already there. If that is the case, no change is needed.
#     def insertMaterialTypeTable(self, clientAnswer:dict)->int:
#         # inserts the MaterialType table. It has to be tested if the inf to be added is already there. If that is the case, no change is needed.
#         lastRowID,_=self.insertItemsTable(
#             query='''INSERT INTO MaterialType (mm0063, mm0125, mm0250, mm0400, mm0500, mm1000, mm2000, mm4000, mm8000, mm1600, mm3200) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ''',
#             values=(
#                 clientAnswer.get('mm0063'),                 # mm0063 corresponds to the value of the material type for the size of 0.063 mm. It is obtained from the exif data of the picture.
#                 clientAnswer.get('mm0125'),                 # mm0125 corresponds to the value of the material type for the size of 0.125 mm. It is obtained from the exif data of the picture.
#                 clientAnswer.get('mm0250'),                 # mm0250 corresponds to the value of the material type for the size of 0.250 mm. It is obtained from the exif data of the picture.
#                 clientAnswer.get('mm0400'),                 # mm0400 corresponds to the value of the material type for the size of 0.400 mm. It is obtained from the exif data of the picture.
#                 clientAnswer.get('mm0500'),                 # mm0500 corresponds to the value of the material type for the size of 0.500 mm. It is obtained from the exif data of the picture.  
#                 clientAnswer.get('mm1000'),                 # mm1000 corresponds to the value of the material type for the size of 1.000 mm. It is obtained from the exif data of the picture.
#                 clientAnswer.get('mm2000'),                 # mm2000 corresponds to the value of the material type for the size of 2.000 mm. It is obtained from the exif data of the picture.
#                 clientAnswer.get('mm4000'),                 # mm4000 corresponds to the value of the material type for the size of 4.000 mm. It is obtained from the exif data of the picture.
#                 clientAnswer.get('mm8000'),                 # mm8000 corresponds to the value of the material type for the size of 8.000 mm. It is obtained from the exif data of the picture.
#                 clientAnswer.get('mm1600'),                 # mm1600 corresponds to the value of the material type for the size of 16.000 mm. It is obtained from the exif data of the picture.
#                 clientAnswer.get('mm3200'))                 # mm3200 corresponds to the value of the material type for the size of 32.000 mm. It is obtained from the exif data of the picture.
#         )

#         # returns the last id of the MaterialType table.
#         return lastRowID
    
#     # updates the a parameter of the MaterialType table
#     def updateMaterialTypeTable(self, clientAnswer:dict)->None:

#         # defines the statement of the row update
#         statement= "UPDATE MaterialType SET mm0063=?, mm0125=?, mm0250=?, mm0400=?, "\
#         "mm0500=?, mm1000=?, mm2000=?, mm4000=?, mm8000=?, mm1600=?, mm3200=? WHERE MaterialTypeID=?"

#         # executes the statement
#         self.updateItem(updateStatement=statement,Values=(
#             clientAnswer['mm0063'],
#             clientAnswer['mm0125'],
#             clientAnswer['mm0250'],
#             clientAnswer['mm0400'],
#             clientAnswer['mm0500'],
#             clientAnswer['mm1000'],
#             clientAnswer['mm2000'],
#             clientAnswer['mm4000'],
#             clientAnswer['mm8000'],
#             clientAnswer['mm1600'],
#             clientAnswer['mm3200'],
#             clientAnswer['MaterialTypeID']
#         ))

#         # returns None
#         return None
    
#     # deletes the defined dataset row
#     def deleteMaterialTypeTable(self, clientAnswer:dict)->None:

#         # defines statement to for the deletion of the raw dataset
#         statementeSampleTable='DELETE FROM MaterialType WHERE MaterialTypeID = ?'

#         # executes statement
#         self.updateItem(updateStatement=statementeSampleTable,Values=(clientAnswer['MaterialTypeID'],))

#         return None
    
#     # fetches the materialType from the database
#     def fetchMaterialType(self)-> dict:

#         # fetches the materialType from the database
#         materialType=self.fetchInfo(statement='''SELECT * FROM MaterialType''')

#         # returns the materialType
#         return materialType
       
# # class for the sample Table manipualtion
# class SampleTable(Database):

    def __init__(self, dbFile: str)->None:
        super().__init__(dbFile)

    # inserts the sample table. It has to be tested if the inf to be added is already there. If that is the case, no change is needed.
    def insertSampleTable(self, clientAnswer:dict)->int:
        # inserts the sample table. It has to be tested if the inf to be added is already there. If that is the case, no change is needed.
        lastRowID, _ =self.insertItemsTable(
            query='''INSERT INTO Sample (Label, FilePath, CaptureTime, CameraInfoID, DatasetID, MaterialTypeID, TFRecordingID) VALUES (?, ?, ?, ?, ?, ?,?) ''',
            values=(clientAnswer.get('Label'), clientAnswer.get('FilePath'), clientAnswer.get('CaptureTime'), 
                    clientAnswer.get('CameraInfoID'), clientAnswer.get('DatasetID'), clientAnswer.get('MaterialTypeID'),None)
        )

        # returns the last id of the sample table.
        return lastRowID
    
        # updates a JunctionAugmentation row
    def updateSampleTable(self, clientAnswer: dict) -> None:
        statement = '''UPDATE Sample SET Label = ?, FilePath = ?, CaptureTime=?, CameraInfoID=?, DatasetID=?, MaterialTypeID=? WHERE SampleID = ?'''

        self.updateItem(
            updateStatement=statement,
            Values=( 
                clientAnswer['Label'],
                clientAnswer['FilePath'],
                clientAnswer['CaptureTime'],
                clientAnswer['CameraInfoID'],
                clientAnswer['DatasetID'],
                clientAnswer['MaterialTypeID'],
                clientAnswer['SampleID'],
            )
        )
        return None

    # deletes a Sample row
    def deleteSampleTable(self, clientAnswer: dict) -> None:
        statement = 'DELETE FROM Sample WHERE SampleID = ?'

        self.updateItem(
            updateStatement=statement,
            Values=(clientAnswer['SampleID'],)
        )
        return None

    # fetches all Sample rows
    def fetchSample(self) -> dict:
        Sample = self.fetchInfo(
            statement='''SELECT * FROM Sample'''
        )
        return Sample