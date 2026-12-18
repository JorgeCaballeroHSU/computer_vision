"""Database connection, SQL operations, and schema for the PSD project.

The database distinguishes physical mixtures (PreparedSample), photographs
(Sample), raw TFRecords (TFRecording), derived tiles (Preprocessing), and
augmented outputs (Augmentation). Junction tables preserve provenance.

CNN experiments are represented by Model (architecture), ModelVersion (one
training run), Hyperparameter (JSON configuration and seeds), ModelWeights,
ModelMetric (partition and evaluation level), DatasetSplit (physical-mixture
assignments), and ExperimentFile (the exact files selected for a run).

Design rules:
    * Use parameterized SQL for all user-provided values.
    * Use transaction() for multi-statement database mutations.
    * A filesystem write is NOT part of an SQLite transaction.
    * All images of one PreparedSample must share a dataset partition.
    * Preserve historical TFRecords and document image representation.
    * PSD percentages are stored in their original units; training converts
      targets to normalized fractions outside this module.

This schema is intended for a NEW database. CREATE TABLE IF NOT EXISTS does
not migrate existing tables. The file does not create experimental records.
"""

import sqlite3
from contextlib import contextmanager


# ================================================================
# INTEGRATION TODO (OTHER MODULES)
# ================================================================
# - main.py: replace removed table-wrapper calls with parameterized SQL.
# - dataBaseFill.py: require explicit DatasetID and PreparedSampleID;
#   insert representation versions, augmentation seeds, and parameters.
# - trainModel.py: persist ModelVersion, mixture-level DatasetSplit,
#   ExperimentFile manifest, checkpoint metadata, and partition metrics.
# - prediction.py: retrieve the correct run and its PSD fraction ordering.
# - Frontend: decide whether the 6 mm fraction belongs in MaterialType.
# - Historical TFRecords: preserve and version them if later introduced.
# ================================================================

class Database:
    """Manage one SQLite connection with parameterized SQL and transactions.

    Open with openConnection(), close with closeConnection(). Writes outside
    transaction() commit immediately; writes inside it commit together.
    """

    def __init__(self, dbFile: str) -> None:
        """Store the SQLite path and initialize the connection state."""
        if not isinstance(dbFile, str) or not dbFile.strip():
            raise ValueError("dbFile must be a nonempty string")
        # Retain the database location; do not open a connection in __init__.
        self._filePath = dbFile
        self.conn = None
        self._inTransaction = False

    def openConnection(self) -> None:
        """Open one SQLite connection, enabling foreign keys and named rows.
        
        The connection waits up to 30 seconds for locks. Calling this method on
        an already-open instance is a no-op. Call closeConnection() when finished.
        Raises:
            sqlite3.Error: If opening or configuring SQLite fails."""
        if self.conn is not None:
            return
        # One connection per Database instance. SQLite serializes writers.
        self.conn = sqlite3.connect(self._filePath, timeout=30.0)
        try:
            self.conn.row_factory = sqlite3.Row
            # Foreign keys are connection-local in SQLite.
            self.conn.execute("PRAGMA foreign_keys = ON")
            self.conn.execute("PRAGMA busy_timeout = 30000")
        except Exception:
            self.conn.close()
            self.conn = None
            raise

    def closeConnection(self) -> None:
        """Close the connection and discard any uncommitted work.
        
        If a transaction remains open, roll it back. Closing is idempotent.
        This method never commits pending changes."""
        if self.conn is not None:
            try:
                if self.conn.in_transaction:
                    self.conn.rollback()
            finally:
                self.conn.close()
                self.conn = None
                self._inTransaction = False

    def _getConnection(self) -> sqlite3.Connection:
        """Return the active connection or reject an unopened database."""
        if self.conn is None:
            raise RuntimeError("Database connection is not open")
        return self.conn

    def _execute(self, statement: str, values: tuple = ()) -> sqlite3.Cursor:
        """Execute SQL, committing only when no managed transaction is active."""
        conn = self._getConnection()
        try:
            cursor = conn.execute(statement, values)
            # Defer commit while a managed transaction is active.
            if not self._inTransaction:
                conn.commit()
            return cursor
        except sqlite3.Error:
            if not self._inTransaction:
                conn.rollback()
            raise

    @contextmanager
    def transaction(self):
        """Group related SQL statements into an atomic transaction.
        
        Uses BEGIN IMMEDIATE to reserve the write transaction early. Commits when
        the context exits normally and rolls back if an exception escapes.
        
        Example:
            with db.transaction():
                db.insertItemsTable("INSERT INTO Dataset (...) VALUES (...)", values)
        
        Raises:
            RuntimeError: If a transaction is already active.
            sqlite3.Error: If BEGIN, COMMIT, or ROLLBACK fails.
        
        This covers database operations only; files require separate cleanup."""
        conn = self._getConnection()
        if self._inTransaction or conn.in_transaction:
            raise RuntimeError("A transaction is already active")
        # Reserve the write transaction before the first mutation.
        conn.execute("BEGIN IMMEDIATE")
        self._inTransaction = True
        try:
            yield self
            # Commit only after all statements in the block succeed.
            conn.commit()
        except BaseException:
            # Roll back the whole group on any exception.
            conn.rollback()
            raise
        finally:
            self._inTransaction = False

    def insertItemsTable(self, query: str, values: tuple = ()) -> tuple:
        """Insert a row using a parameterized SQL INSERT statement.
        
        Args:
            query: INSERT statement with ? placeholders.
            values: Values bound to the placeholders.
        Returns:
            tuple: (lastrowid, rowcount). The identifier belongs to this insert."""
        cursor = self._execute(query, values)
        return cursor.lastrowid, cursor.rowcount

    def fetchInfo(self, statement: str, values: tuple = ()) -> list[dict]:
        """Fetch matching rows as dictionaries using parameterized SQL.
        
        Args:
            statement: SELECT statement with ? placeholders.
            values: Bound query parameters.
        Returns:
            list[dict]: Matching rows, or an empty list if none match.
        Raises:
            sqlite3.Error: If query execution fails."""
        return [dict(row) for row in self._getConnection().execute(statement, values)]

    def updateItem(self, updateStatement: str, Values: tuple) -> tuple:
        """Execute a parameterized UPDATE statement.
        
        Args:
            updateStatement: UPDATE SQL with ? placeholders.
            Values: Bound parameters (capitalized for existing caller compatibility).
        Returns:
            tuple: (-1, rowcount), preserving the prior public interface."""
        cursor = self._execute(updateStatement, Values)
        return -1, cursor.rowcount

    def executeStatement(self, statement: str, values: tuple = ()) -> tuple:
        """Execute a general parameterized SQL statement.
        
        Args:
            statement: SQL command with ? placeholders.
            values: Bound SQL parameters.
        Returns:
            tuple: (lastrowid, rowcount).
        
        Prefer transaction() when several statements must succeed together."""
        cursor = self._execute(statement, values)
        return cursor.lastrowid, cursor.rowcount


class Schema(Database):
    """Create the fresh PSD schema in one transaction.

    Design decisions:
    * PreparedSample is the physical-mixture unit.
    * Sample is one photograph; its mixture and dataset must agree.
    * Raw, tiled, and augmented TFRecords carry representation metadata.
    * Every model run is a distinct ModelVersion with its own configuration.
    * DatasetSplit records mixture-level assignments, not tile-level splits.
    * ModelMetric stores partition-specific metrics for each model version.

    IMPORTANT: CREATE TABLE IF NOT EXISTS does not migrate existing databases.
    """

    def __init__(self, dbFile: str) -> None:
        """Open the database and create any missing tables in dependency order."""
        super().__init__(dbFile)
        self.openConnection()
        try:
            # Create all schema groups atomically in dependency order.
            with self.transaction():
                for statement in (
                    self.TableSchemaRawData()
                    + self.TableSchemaDerivedArtifacts()
                    + self.TableSchemaModel()
                    + self.TableSchemaGrainMorphology()
                ):
                    self.executeStatement(statement)
        finally:
            self.closeConnection()

    @staticmethod
    def TableSchemaRawData() -> list[str]:
        """Return CREATE TABLE statements for raw experimental data.
        
        Tables:
            Dataset: Research project and material category.
            PreparedSample: One physically prepared mixture and its dataset.
            CameraInfo: Acquisition equipment and settings.
            MaterialType: Nominal PSD fractions in percentage units.
            TFRecording: Raw image TFRecord and representation metadata.
            Sample: One photograph linked to a mixture and reference PSD.
            CamSizerMeasurement: Replicate measurements of one mixture.
            CamSizerDistribution: Measured size intervals and descriptors.
            CamSizerVariability: Summary variability between replicates.
        
        Returns:
            list[str]: Ordered SQL definitions with parent tables first."""
        return [
            # Stores project name and material category. Created is a textual date.
            """CREATE TABLE IF NOT EXISTS Dataset (
                DatasetID INTEGER PRIMARY KEY,
                ProjectName TEXT NOT NULL,
                MaterialType TEXT NOT NULL,
                Created TEXT,
                Description TEXT NOT NULL DEFAULT '',
                UNIQUE(ProjectName, MaterialType, Created, Description)
            )""",
            # One independent physical mixture; composite key supports dataset-safe photo links.
            """CREATE TABLE IF NOT EXISTS PreparedSample (
                PreparedSampleID INTEGER PRIMARY KEY,
                DatasetID INTEGER NOT NULL,
                SampleLabel TEXT NOT NULL UNIQUE,
                PreparationDate TEXT,
                Description TEXT,
                UNIQUE(PreparedSampleID, DatasetID),
                FOREIGN KEY(DatasetID) REFERENCES Dataset(DatasetID)
            )""",
            # Stores a reusable acquisition configuration. FocalLength is a REAL value.
            """CREATE TABLE IF NOT EXISTS CameraInfo (
                CameraInfoID INTEGER PRIMARY KEY,
                Manufacturer TEXT NOT NULL,
                CameraModel TEXT NOT NULL,
                ISO TEXT NOT NULL,
                Focus TEXT NOT NULL,
                ExposureTime TEXT NOT NULL,
                FlashMode TEXT NOT NULL,
                FocalLength REAL NOT NULL,
                Objective TEXT NOT NULL,
                Extension TEXT NOT NULL,
                UNIQUE(Manufacturer, CameraModel, ISO, Focus, ExposureTime,
                       FlashMode, FocalLength, Objective, Extension)
            )""",
            # Preserve the existing 11 columns. The 6-mm frontend field is
            # intentionally NOT added until the fraction definition is agreed.
            # Stores nominal percentages, not CamSizer measurements. The 11 columns are provisional; 6 mm is unresolved.
            """CREATE TABLE IF NOT EXISTS MaterialType (
                MaterialTypeID INTEGER PRIMARY KEY,
                mm0063 REAL, mm0125 REAL, mm0250 REAL, mm0400 REAL,
                mm0500 REAL, mm1000 REAL, mm2000 REAL, mm4000 REAL,
                mm8000 REAL, mm1600 REAL, mm3200 REAL,
                PreparedSampleID INTEGER NOT NULL UNIQUE,
                FOREIGN KEY(PreparedSampleID) REFERENCES PreparedSample(PreparedSampleID) ON DELETE CASCADE,
                UNIQUE(mm0063, mm0125, mm0250, mm0400, mm0500,
                       mm1000, mm2000, mm4000, mm8000, mm1600, mm3200)
            )""",
            # Treat NULL and zero as equivalent for uniqueness across mixtures.
            """CREATE UNIQUE INDEX IF NOT EXISTS uq_reference_psd_values ON MaterialType (
                COALESCE(mm0063,0), COALESCE(mm0125,0), COALESCE(mm0250,0),
                COALESCE(mm0400,0), COALESCE(mm0500,0), COALESCE(mm1000,0),
                COALESCE(mm2000,0), COALESCE(mm4000,0), COALESCE(mm8000,0),
                COALESCE(mm1600,0), COALESCE(mm3200,0))""",
            # Raw TFRecord path, label, pixel representation version, and optional SHA-256 checksum.
            """CREATE TABLE IF NOT EXISTS TFRecording (
                TFRecordingID INTEGER PRIMARY KEY,
                Label TEXT NOT NULL,
                FilePath TEXT NOT NULL UNIQUE,
                RepresentationVersion TEXT,
                FileSHA256 TEXT,
                UNIQUE(Label, FilePath)
            )""",
            # One photograph. PreparedSampleID is mandatory and must belong to the same DatasetID.
            """CREATE TABLE IF NOT EXISTS Sample (
                SampleID INTEGER PRIMARY KEY,
                Label TEXT NOT NULL UNIQUE,
                FilePath TEXT NOT NULL UNIQUE,
                CaptureTime TEXT NOT NULL,
                CameraInfoID INTEGER NOT NULL,
                DatasetID INTEGER NOT NULL,
                MaterialTypeID INTEGER NOT NULL,
                TFRecordingID INTEGER UNIQUE,
                PreparedSampleID INTEGER NOT NULL,
                UNIQUE(CaptureTime, DatasetID, CameraInfoID),
                FOREIGN KEY(CameraInfoID) REFERENCES CameraInfo(CameraInfoID),
                FOREIGN KEY(DatasetID) REFERENCES Dataset(DatasetID),
                FOREIGN KEY(MaterialTypeID) REFERENCES MaterialType(MaterialTypeID),
                FOREIGN KEY(TFRecordingID) REFERENCES TFRecording(TFRecordingID),
                FOREIGN KEY(PreparedSampleID, DatasetID)
                    REFERENCES PreparedSample(PreparedSampleID, DatasetID)
            )""",
            # One surface replicate; the replicate number is unique within its physical mixture.
            """CREATE TABLE IF NOT EXISTS CamSizerMeasurement (
                CamSizerMeasurementID INTEGER PRIMARY KEY,
                PreparedSampleID INTEGER NOT NULL,
                ReplicateNumber INTEGER NOT NULL CHECK(ReplicateNumber > 0),
                FileName TEXT NOT NULL,
                FilePath TEXT NOT NULL UNIQUE,
                MeasurementDate TEXT,
                MeasurementTime TEXT,
                MeasurementType TEXT,
                UNIQUE(PreparedSampleID, ReplicateNumber),
                FOREIGN KEY(PreparedSampleID) REFERENCES PreparedSample(PreparedSampleID)
            )""",
            # One CamSizer size interval; p3 and Q3 retain the original measurement basis.
            """CREATE TABLE IF NOT EXISTS CamSizerDistribution (
                DistributionID INTEGER PRIMARY KEY,
                CamSizerMeasurementID INTEGER NOT NULL,
                LowerSize REAL NOT NULL,
                UpperSize REAL NOT NULL CHECK(UpperSize > LowerSize),
                p3 REAL, Q3 REAL, SPHT3 REAL, Symm3 REAL, BL3 REAL, PDN INTEGER,
                UNIQUE(CamSizerMeasurementID, LowerSize, UpperSize),
                FOREIGN KEY(CamSizerMeasurementID)
                    REFERENCES CamSizerMeasurement(CamSizerMeasurementID)
            )""",
            # Derived statistics across replicates; not a CNN prediction-error estimate.
            """CREATE TABLE IF NOT EXISTS CamSizerVariability (
                VariabilityID INTEGER PRIMARY KEY,
                PreparedSampleID INTEGER NOT NULL,
                LowerSize REAL NOT NULL,
                UpperSize REAL NOT NULL CHECK(UpperSize > LowerSize),
                MeanFraction REAL, StandardDeviation REAL,
                MinimumFraction REAL, MaximumFraction REAL,
                NumberOfMeasurements INTEGER CHECK(NumberOfMeasurements >= 0),
                UNIQUE(PreparedSampleID, LowerSize, UpperSize),
                FOREIGN KEY(PreparedSampleID) REFERENCES PreparedSample(PreparedSampleID)
            )""",
        ]

    @staticmethod
    def TableSchemaDerivedArtifacts() -> list[str]:
        """Return CREATE TABLE statements for derived image artifacts.
        
        Preprocessing stores image tiles and processing parameters. JunctionPre
        links each tile to its raw TFRecord. Augmentation stores transformed outputs,
        random seeds, parameters and representation versions. JunctionAugmentation
        links an augmented output to its source tile.
        
        Returns:
            list[str]: Ordered SQL definitions."""
        return [
            # One derived tile or processing output with parameters and representation metadata.
            """CREATE TABLE IF NOT EXISTS Preprocessing (
                PreprocessingID INTEGER PRIMARY KEY,
                PreprocessingType TEXT NOT NULL,
                FilePath TEXT NOT NULL UNIQUE,
                Label TEXT NOT NULL,
                RepresentationVersion TEXT,
                FileSHA256 TEXT,
                Parameters TEXT,
                UNIQUE(PreprocessingType, FilePath, Label)
            )""",
            # Links a derived preprocessing output to exactly one source raw TFRecord.
            """CREATE TABLE IF NOT EXISTS JunctionPre (
                JunctionPreID INTEGER PRIMARY KEY,
                TFRecordingID INTEGER NOT NULL,
                PreprocessingID INTEGER NOT NULL UNIQUE,
                UNIQUE(TFRecordingID, PreprocessingID),
                FOREIGN KEY(TFRecordingID) REFERENCES TFRecording(TFRecordingID),
                FOREIGN KEY(PreprocessingID) REFERENCES Preprocessing(PreprocessingID)
            )""",
            # One augmented file, its transformation method, parameters, seed, and checksum.
            """CREATE TABLE IF NOT EXISTS Augmentation (
                AugmentationID INTEGER PRIMARY KEY,
                Method TEXT NOT NULL,
                FilePath TEXT NOT NULL UNIQUE,
                Seed INTEGER,
                Parameters TEXT,
                RepresentationVersion TEXT,
                FileSHA256 TEXT,
                UNIQUE(Method, FilePath)
            )""",
            # Links an augmentation output to exactly one preprocessing output.
            """CREATE TABLE IF NOT EXISTS JunctionAugmentation (
                JunctionAugID INTEGER PRIMARY KEY,
                PreprocessingID INTEGER NOT NULL,
                AugmentationID INTEGER NOT NULL UNIQUE,
                UNIQUE(PreprocessingID, AugmentationID),
                FOREIGN KEY(PreprocessingID) REFERENCES Preprocessing(PreprocessingID),
                FOREIGN KEY(AugmentationID) REFERENCES Augmentation(AugmentationID)
            )""",
        ]

    @staticmethod
    def TableSchemaGrainMorphology() -> list[str]:
        """Additive grain-instance schema; never modify existing PSD tables.

        GrainInstance keeps immutable polygon revisions. One current revision
        exists per grain key, while old revisions remain for audit/recovery.
        An annotation set exists even when zero grains are annotated.
        """
        return [
            """CREATE TABLE IF NOT EXISTS GrainAnnotationSet (
                AnnotationSetID INTEGER PRIMARY KEY,
                SampleID INTEGER NOT NULL UNIQUE,
                Status TEXT NOT NULL DEFAULT 'IN_PROGRESS'
                    CHECK(Status IN ('IN_PROGRESS','COMPLETED')),
                Revision INTEGER NOT NULL DEFAULT 0,
                CreatedAt TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UpdatedAt TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(SampleID) REFERENCES Sample(SampleID) ON DELETE CASCADE
            )""",
            """CREATE TABLE IF NOT EXISTS GrainInstance (
                GrainInstanceRevisionID INTEGER PRIMARY KEY,
                AnnotationSetID INTEGER NOT NULL,
                GrainKey TEXT NOT NULL,
                Revision INTEGER NOT NULL CHECK(Revision > 0),
                PolygonJSON TEXT NOT NULL CHECK(json_valid(PolygonJSON)),
                Visibility TEXT NOT NULL DEFAULT 'COMPLETE'
                    CHECK(Visibility IN ('COMPLETE','PARTIAL','UNCERTAIN')),
                Source TEXT NOT NULL DEFAULT 'MANUAL'
                    CHECK(Source IN ('MANUAL','MODEL','CORRECTED')),
                ModelVersionID INTEGER,
                IsDeleted INTEGER NOT NULL DEFAULT 0 CHECK(IsDeleted IN (0,1)),
                IsCurrent INTEGER NOT NULL DEFAULT 1 CHECK(IsCurrent IN (0,1)),
                CreatedAt TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(AnnotationSetID, GrainKey, Revision),
                FOREIGN KEY(AnnotationSetID) REFERENCES GrainAnnotationSet(AnnotationSetID)
                    ON DELETE CASCADE,
                FOREIGN KEY(ModelVersionID) REFERENCES ModelVersion(ModelVersionID)
            )""",
            """CREATE UNIQUE INDEX IF NOT EXISTS ux_grain_current
                ON GrainInstance(AnnotationSetID, GrainKey) WHERE IsCurrent=1""",
            """CREATE INDEX IF NOT EXISTS ix_grain_annotation_history
                ON GrainInstance(AnnotationSetID, GrainKey, Revision)""",
        ]

    @staticmethod
    def TableSchemaModel() -> list[str]:
        """Return CREATE TABLE statements for CNN experiments.
        
        Model stores architecture names. Hyperparameter stores JSON settings such as
        splitSeed, trainingSeed, weight initialization and preprocessing version.
        ModelVersion identifies each run, its dataset, status, and checkpoint.
        ModelMetric records metrics per partition and evaluation level.
        DatasetSplit assigns physical mixtures, not tiles, to TRAIN/VALIDATION/TEST.
        ExperimentFile records the exact TFRecords used in each run.
        
        Returns:
            list[str]: Ordered SQL definitions."""
        return [
            # Architecture registry only. Training status belongs to ModelVersion.
            """CREATE TABLE IF NOT EXISTS Model (
                ModelID INTEGER PRIMARY KEY,
                ModelName TEXT NOT NULL UNIQUE,
                CreatedAt TEXT NOT NULL
            )""",
            # JSON experiment configuration, including split/training seeds and initialization.
            """CREATE TABLE IF NOT EXISTS Hyperparameter (
                HyperparameterID INTEGER PRIMARY KEY,
                Hyperparameters TEXT NOT NULL CHECK(json_valid(Hyperparameters)),
                UNIQUE(Hyperparameters)
            )""",
            # Saved checkpoint location and optional SHA-256 checksum.
            """CREATE TABLE IF NOT EXISTS ModelWeights (
                ModelWeightsID INTEGER PRIMARY KEY,
                ModelWeightsPath TEXT NOT NULL UNIQUE,
                FileSHA256 TEXT
            )""",
            # Unique training run for a model and dataset; includes status and best epoch.
            """CREATE TABLE IF NOT EXISTS ModelVersion (
                ModelVersionID INTEGER PRIMARY KEY,
                ModelID INTEGER NOT NULL,
                DatasetID INTEGER NOT NULL,
                ModelVersion INTEGER NOT NULL,
                CreatedAt TEXT NOT NULL,
                TrainingStatus TEXT NOT NULL DEFAULT 'PENDING'
                    CHECK(TrainingStatus IN ('PENDING','RUNNING','COMPLETED','FAILED')),
                HyperparameterID INTEGER NOT NULL,
                ModelWeightsID INTEGER UNIQUE,
                BestEpoch INTEGER,
                ErrorMessage TEXT,
                UNIQUE(ModelID, ModelVersion),
                UNIQUE(ModelVersionID, DatasetID),
                FOREIGN KEY(ModelID) REFERENCES Model(ModelID),
                FOREIGN KEY(DatasetID) REFERENCES Dataset(DatasetID),
                FOREIGN KEY(HyperparameterID) REFERENCES Hyperparameter(HyperparameterID),
                FOREIGN KEY(ModelWeightsID) REFERENCES ModelWeights(ModelWeightsID)
            )""",
            # Partition-specific metrics; separate TILE, PHOTO, and MIXTURE evaluations.
            """CREATE TABLE IF NOT EXISTS ModelMetric (
                ModelMetricID INTEGER PRIMARY KEY,
                ModelVersionID INTEGER NOT NULL,
                DatasetPartition TEXT NOT NULL
                    CHECK(DatasetPartition IN ('TRAIN','VALIDATION','TEST')),
                EvaluationLevel TEXT NOT NULL DEFAULT 'TILE'
                    CHECK(EvaluationLevel IN ('TILE','PHOTO','MIXTURE')),
                Epoch INTEGER,
                MSE REAL, MAE REAL, r2 REAL, loss REAL,
                FOREIGN KEY(ModelVersionID) REFERENCES ModelVersion(ModelVersionID),
                UNIQUE(ModelVersionID, DatasetPartition, EvaluationLevel, Epoch)
            )""",
            # Mixture-level assignment: all photos/tiles/augmentations of a
            # mixture inherit its split. The actual file manifest is separate.
            # Mixture-level assignment; all derived images inherit their mixture partition.
            """CREATE TABLE IF NOT EXISTS DatasetSplit (
                DatasetSplitID INTEGER PRIMARY KEY,
                ModelVersionID INTEGER NOT NULL,
                DatasetID INTEGER NOT NULL,
                PreparedSampleID INTEGER NOT NULL,
                SplitType TEXT NOT NULL
                    CHECK(SplitType IN ('TRAIN','VALIDATION','TEST')),
                UNIQUE(ModelVersionID, PreparedSampleID),
                FOREIGN KEY(ModelVersionID, DatasetID)
                    REFERENCES ModelVersion(ModelVersionID, DatasetID),
                FOREIGN KEY(PreparedSampleID, DatasetID)
                    REFERENCES PreparedSample(PreparedSampleID, DatasetID)
            )""",
            # Immutable intended run manifest of TFRecord paths and optional checksums.
            """CREATE TABLE IF NOT EXISTS ExperimentFile (
                ExperimentFileID INTEGER PRIMARY KEY,
                ModelVersionID INTEGER NOT NULL,
                FilePath TEXT NOT NULL,
                DatasetPartition TEXT NOT NULL
                    CHECK(DatasetPartition IN ('TRAIN','VALIDATION','TEST')),
                FileSHA256 TEXT,
                UNIQUE(ModelVersionID, FilePath),
                FOREIGN KEY(ModelVersionID) REFERENCES ModelVersion(ModelVersionID)
            )""",
        ]
