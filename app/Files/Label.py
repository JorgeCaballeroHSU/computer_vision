"""Stable, filesystem-safe labels for PSD samples and derived image files.

Labels are human-readable only. PreparedSampleID, SampleID and the database
junction tables remain authoritative for experimental provenance.
"""
import re
from app.Database.Database import Database


def _component(value: str) -> str:
    """Validate one filename component without silently rewriting it."""
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+', value) or value in ('.', '..'):
        raise ValueError(f'Invalid label component: {value!r}')
    return value


class LabelSample:
    """Generate a photograph label using an existing SampleID.

    Args:
        dbFile: SQLite database path.
        datasetID: Dataset owning the physical mixture.
        preparedSampleID: Physical mixture identifier.
    """
    def __init__(self, dbFile: str, datasetID: int, preparedSampleID: int):
        """Bind a label generator to one dataset and physical mixture."""
        self.dbFile = dbFile
        if type(datasetID) is not int or datasetID <= 0:
            raise ValueError('Invalid datasetID')
        if type(preparedSampleID) is not int or preparedSampleID <= 0:
            raise ValueError('Invalid preparedSampleID')
        self.datasetID, self.preparedSampleID = datasetID, preparedSampleID

    def generateSampleLabel(self, sampleID: int) -> str:
        """Return <mixture>_IMG_<SampleID> after verifying database ownership."""
        if type(sampleID) is not int or sampleID <= 0:
            raise ValueError('Invalid sampleID')
        db = Database(self.dbFile)
        db.openConnection()
        try:
            rows = db.fetchInfo('''SELECT P.SampleLabel FROM PreparedSample P
                JOIN Sample S ON S.PreparedSampleID=P.PreparedSampleID
                    AND S.DatasetID=P.DatasetID
                WHERE S.SampleID=? AND P.PreparedSampleID=? AND P.DatasetID=?''',
                (sampleID, self.preparedSampleID, self.datasetID))
            if len(rows) != 1:
                raise ValueError('Photograph and physical mixture do not match')
            return f"{_component(rows[0]['SampleLabel'])}_IMG_{sampleID:06d}"
        finally:
            db.closeConnection()


class LabelPreprocessing:
    """Generate unique tile labels from a source photograph and operation."""
    def __init__(self, sampleLabel: str, preprocessingType: str):
        """Normalize the mixture label and preprocessing operation name."""
        self.sampleLabel = _component(sampleLabel)
        self.preprocessingType = _component(preprocessingType)

    def generatePreprocessingLabel(self, number: int) -> str:
        """Return a zero-based tile identifier matching enumerate(tiles)."""
        if type(number) is not int or number < 0:
            raise ValueError('Tile index must be a nonnegative integer')
        return f'{self.sampleLabel}_{self.preprocessingType}_{number:04d}'


class LabelTFRecording:
    """Create a label for an augmentation derived from a preprocessing tile."""
    def __init__(self, preprocessingLabel: str, augmentationType: str):
        """Normalize the source tile and augmentation names."""
        self.preprocessingLabel = _component(preprocessingLabel)
        self.augmentationType = _component(augmentationType)

    def generateTensorFlowRecordLabel(self) -> str:
        """Return a stable label without filename extension."""
        return f'{self.preprocessingLabel}_{self.augmentationType}'
