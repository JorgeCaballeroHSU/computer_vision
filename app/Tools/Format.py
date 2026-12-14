"""
File extension management module for the PSD project.

This module provides a utility function for adding or
replacing filename extensions.

The function supports:

1. Filename and extension validation.
2. Extension normalization.
3. Replacement of existing extensions.
4. Preservation of parent directory paths.
5. Compound extensions used by model checkpoints.

IMPORTANT:
    Changing a filename extension does not convert
    the underlying file format.

    Existing files are not renamed or modified.
"""

# ================================================================
# REQUIRED LIBRARIES
# ================================================================

# Provides utilities for separating filenames and extensions.
import os


# ================================================================
# FILE EXTENSION MANAGEMENT
# ================================================================

def addDataType(fileName: str, dataType: str) -> str:
    """
    Add or replace the extension of a filename.

    The function removes the existing extension and
    appends the requested extension.

    Supported examples:

        addDataType("sample.jpg", "png")
        -> "sample.png"

        addDataType("sample", ".jpg")
        -> "sample.jpg"

        addDataType("sample.tfrecord", "csv")
        -> "sample.csv"

        addDataType("model.keras", "weights.h5")
        -> "model.weights.h5"

        addDataType("model.weights.h5", "keras")
        -> "model.keras"

    Args:
        fileName (str):
            Original filename or filesystem path.

        dataType (str):
            Requested file extension.

            The extension may contain a leading dot.

            Compound extensions such as "weights.h5"
            are supported.

    Returns:
        str:
            Filename or path with the requested extension.

    Raises:
        TypeError:
            If fileName or dataType is not a string.

        ValueError:
            If the filename or extension is empty,
            or if the supplied path ends in a directory
            separator.

    Note:
        The function modifies only the filename string.

        It does not rename files on disk or convert
        their contents into another format.

        The function preserves the parent directory.
    """

    # ---------------------------------------------------------
    # Step 1: Validate input types
    # ---------------------------------------------------------

    if not isinstance(fileName, str):
        raise TypeError(
            "fileName must be a string."
        )

    if not isinstance(dataType, str):
        raise TypeError(
            "dataType must be a string."
        )

    # ---------------------------------------------------------
    # Step 2: Validate the filename
    # ---------------------------------------------------------

    # Reject empty or whitespace-only filenames.
    if not fileName.strip():
        raise ValueError(
            "fileName cannot be empty."
        )

    # Reject paths ending in directory separators.
    #
    # Check both Windows and Linux separators because
    # the PSD application uses Windows and WSL.
    if fileName.endswith(("/", "\\")):
        raise ValueError(
            "fileName must refer to a file, not a directory."
        )

    # ---------------------------------------------------------
    # Step 3: Normalize the requested extension
    # ---------------------------------------------------------

    # Remove surrounding whitespace and leading dots.
    extension = dataType.strip().lstrip(".")

    # Reject empty extensions, including inputs such as "...".
    if not extension:
        raise ValueError(
            "dataType must contain a valid extension."
        )

    # Reject directory separators inside the extension.
    if "/" in extension or "\\" in extension:
        raise ValueError(
            "dataType cannot contain directory separators."
        )

    # ---------------------------------------------------------
    # Step 4: Remove the existing extension
    # ---------------------------------------------------------

    # Recognize the compound extension used by Keras
    # weight-only checkpoints.
    #
    # Example:
    # model.weights.h5 -> model
    if fileName.lower().endswith(".weights.h5"):

        name = fileName[:-len(".weights.h5")]

    else:

        # Remove the final extension.
        #
        # Example:
        # sample.jpg -> sample
        name, _ = os.path.splitext(fileName)

        # If no extension exists, preserve the filename.
        if not name:
            name = fileName

    # ---------------------------------------------------------
    # Step 5: Construct the filename
    # ---------------------------------------------------------

    # Append the requested extension.
    #
    # Example:
    # name = "model"
    # extension = "weights.h5"
    #
    # Result:
    # model.weights.h5
    return f"{name}.{extension}"