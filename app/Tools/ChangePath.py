"""
Windows and WSL filesystem path conversion module.

This module provides the ChangePath class for converting
filesystem paths between Windows and Windows Subsystem
for Linux (WSL).

The PSD computer vision application uses both environments:

- Windows:
  Image acquisition and filesystem access.

- WSL:
  Python, TensorFlow, image processing, and CNN training.

The class supports:

1. Windows-to-WSL path conversion.
2. WSL-to-Windows path conversion.
3. Filesystem path format detection.
4. Execution environment detection.
5. Input validation.
6. Subprocess timeout and error handling.

IMPORTANT:
    Path conversion changes only the representation
    of a filesystem path.

    It does not move, copy, modify, or verify the
    contents of the referenced file.

    Converted paths should be stored consistently
    in the database to preserve experimental traceability.
"""

# ================================================================
# REQUIRED LIBRARIES
# ================================================================

# Provides information about the operating system.
import os

# Provides access to platform information.
import platform

# Provides regular expressions for path detection.
import re

# Executes the WSL path conversion utility.
import subprocess


# ================================================================
# WINDOWS AND WSL PATH CONVERSION
# ================================================================

class ChangePath:
    """
    Convert filesystem paths between Windows and WSL.

    The class uses the wslpath utility to convert paths.

    Supported examples:

        Windows:
            D:\\01 Picture\\image.jpg

        WSL:
            /mnt/d/01 Picture/image.jpg

        Linux paths:
            /home/user/project/image.jpg

        Windows UNC paths:
            \\\\server\\share\\image.jpg

    Conversion is performed using:

        Windows environment:
            wsl.exe wslpath

        WSL environment:
            wslpath

    Args:
        timeout (float):
            Maximum time allowed for a conversion command.

            Defaults to 10 seconds.

    Note:
        The class does not assume that all Linux paths
        begin with /mnt/.

        Paths under /home/, /tmp/, and other absolute
        Linux locations are also recognized.

        Windows UNC paths are recognized as Windows paths.

        Conversion requires WSL and wslpath to be available.

        The class does not automatically check whether
        the converted file exists.
    """

    def __init__(
        self,
        timeout: float = 10.0
    ) -> None:
        """
        Initialize the path conversion utility.

        Args:
            timeout (float):
                Maximum subprocess execution time in seconds.

        Raises:
            ValueError:
                If timeout is not a positive number.
        """

        # Validate the subprocess timeout.
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or timeout <= 0
        ):
            raise ValueError(
                "timeout must be a positive number."
            )

        # Store the configured timeout.
        self.timeout = float(timeout)

    # =========================================================
    # INTERNAL UTILITIES
    # =========================================================

    @staticmethod
    def _validatePath(path: str) -> str:
        """
        Validate a filesystem path.

        Args:
            path (str):
                Filesystem path to validate.

        Returns:
            str:
                Validated path.

        Raises:
            TypeError:
                If path is not a string.

            ValueError:
                If path is empty or contains null characters.

        Note:
            Surrounding whitespace is preserved because
            whitespace can be part of a valid filename.
        """

        # Verify that the supplied value is a string.
        if not isinstance(path, str):
            raise TypeError(
                "path must be a string."
            )

        # Reject empty or whitespace-only paths.
        if not path.strip():
            raise ValueError(
                "path cannot be empty."
            )

        # Null characters are invalid in filesystem paths.
        if "\x00" in path:
            raise ValueError(
                "path contains an invalid null character."
            )

        return path

    @staticmethod
    def _isWSL() -> bool:
        """
        Determine whether Python is running inside WSL.

        Returns:
            bool:
                True when the current environment appears
                to be Windows Subsystem for Linux.

                False otherwise.

        Note:
            Detection uses WSL environment variables
            and Linux kernel information.
        """

        # WSL commonly provides these environment variables.
        if (
            "WSL_DISTRO_NAME" in os.environ
            or "WSL_INTEROP" in os.environ
        ):
            return True

        # Check the Linux kernel release information.
        release = platform.release().lower()

        return (
            platform.system() == "Linux"
            and (
                "microsoft" in release
                or "wsl" in release
            )
        )

    @classmethod
    def _getConversionCommand(
        cls,
        option: str,
        path: str
    ) -> list[str]:
        """
        Construct the command used for path conversion.

        Args:
            option (str):
                Conversion direction.

                "-u":
                    Convert to WSL/Linux format.

                "-w":
                    Convert to Windows format.

            path (str):
                Path to convert.

        Returns:
            list[str]:
                Subprocess command and arguments.

        Raises:
            ValueError:
                If the conversion option is unsupported.

            RuntimeError:
                If the current execution environment
                does not support WSL path conversion.
        """

        # Validate the conversion option.
        if option not in ("-u", "-w"):
            raise ValueError(
                "Conversion option must be '-u' or '-w'."
            )

        # Inside WSL, execute wslpath directly.
        if cls._isWSL():
            return [
                "wslpath",
                option,
                path
            ]

        # From Windows, execute wslpath through wsl.exe.
        if platform.system() == "Windows":
            return [
                "wsl.exe",
                "wslpath",
                option,
                path
            ]

        # Other Linux environments are not supported.
        raise RuntimeError(
            "Path conversion requires Windows with WSL "
            "or a WSL environment."
        )

    def _convertPath(
        self,
        path: str,
        option: str
    ) -> str:
        """
        Execute a Windows/WSL path conversion.

        Args:
            path (str):
                Original filesystem path.

            option (str):
                Conversion direction.

                "-u":
                    Windows to WSL.

                "-w":
                    WSL to Windows.

        Returns:
            str:
                Converted filesystem path.

        Raises:
            FileNotFoundError:
                If the conversion executable is unavailable.

            subprocess.TimeoutExpired:
                If conversion exceeds the configured timeout.

            RuntimeError:
                If the conversion command fails or returns
                an empty result.
        """

        # -----------------------------------------------------
        # Step 1: Validate the input
        # -----------------------------------------------------

        path = self._validatePath(path)

        # -----------------------------------------------------
        # Step 2: Construct the conversion command
        # -----------------------------------------------------

        command = self._getConversionCommand(
            option=option,
            path=path
        )

        # -----------------------------------------------------
        # Step 3: Execute the conversion
        # -----------------------------------------------------

        try:

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=True,
                timeout=self.timeout
            )

        except subprocess.CalledProcessError as error:

            # Report the original subprocess error.
            raise RuntimeError(
                f"Path conversion failed: "
                f"{error.stderr.strip()}"
            ) from error

        # -----------------------------------------------------
        # Step 4: Validate the conversion result
        # -----------------------------------------------------

        # Remove only line endings produced by the command.
        # Preserve meaningful spaces in filesystem paths.
        convertedPath = result.stdout.rstrip("\r\n")

        if not convertedPath:
            raise RuntimeError(
                "Path conversion returned an empty result."
            )

        # -----------------------------------------------------
        # Step 5: Return the converted path
        # -----------------------------------------------------

        return convertedPath

    # =========================================================
    # PATH FORMAT DETECTION
    # =========================================================

    def checkPathFormat(self, path: str) -> str:
        """
        Identify whether a path uses Windows or WSL syntax.

        Args:
            path (str):
                Filesystem path to classify.

        Returns:
            str:
                "windows":
                    Windows drive path or UNC path.

                "wsl":
                    Absolute Linux/WSL path.

                "relative":
                    Relative path without an identifiable
                    operating-system-specific format.

        Raises:
            TypeError:
                If path is not a string.

            ValueError:
                If path is empty or invalid.

        Note:
            This method identifies path syntax.

            It does not verify that the path exists
            or that it is accessible from WSL.
        """

        # -----------------------------------------------------
        # Step 1: Validate the path
        # -----------------------------------------------------

        path = self._validatePath(path)

        # -----------------------------------------------------
        # Step 2: Detect Windows drive paths
        # -----------------------------------------------------

        # Examples:
        # D:\Pictures\image.jpg
        # C:/Users/user/image.jpg
        if re.match(
            r"^[A-Za-z]:[\\/]",
            path
        ):
            return "windows"

        # -----------------------------------------------------
        # Step 3: Detect Windows UNC paths
        # -----------------------------------------------------

        # Example:
        # \\server\share\image.jpg
        if path.startswith("\\\\"):
            return "windows"

        # -----------------------------------------------------
        # Step 4: Detect absolute Linux/WSL paths
        # -----------------------------------------------------

        # Examples:
        # /mnt/d/Pictures/image.jpg
        # /home/user/image.jpg
        # /tmp/image.jpg
        if path.startswith("/"):
            return "wsl"

        # -----------------------------------------------------
        # Step 5: Handle relative paths
        # -----------------------------------------------------

        # Relative paths cannot reliably be classified
        # without knowing their execution environment.
        return "relative"

    # =========================================================
    # WINDOWS TO WSL
    # =========================================================

    def changePathWindowsToWsl(
        self,
        path: str
    ) -> str:
        """
        Convert a Windows path into WSL format.

        Args:
            path (str):
                Absolute Windows filesystem path.

        Returns:
            str:
                Converted WSL path.

        Example:
            Input:
                D:\\01 Picture\\image.jpg

            Output:
                /mnt/d/01 Picture/image.jpg

        Raises:
            ValueError:
                If the supplied path is not a Windows path.

            RuntimeError:
                If conversion fails.

        Note:
            The converted path is not checked for existence.
        """

        # Validate the original path format.
        if self.checkPathFormat(path) != "windows":
            raise ValueError(
                "Expected an absolute Windows path."
            )

        # Convert to Unix-style path syntax.
        return self._convertPath(
            path=path,
            option="-u"
        )

    # =========================================================
    # WSL TO WINDOWS
    # =========================================================

    def changePathWslToWindows(
        self,
        path: str
    ) -> str:
        """
        Convert a WSL path into Windows format.

        Args:
            path (str):
                Absolute WSL/Linux filesystem path.

        Returns:
            str:
                Converted Windows path.

        Example:
            Input:
                /mnt/d/01 Picture/image.jpg

            Output:
                D:\\01 Picture\\image.jpg

        Raises:
            ValueError:
                If the supplied path is not an absolute
                Linux/WSL path.

            RuntimeError:
                If conversion fails.

        Note:
            Linux paths outside /mnt/ may be converted
            into Windows-accessible WSL network paths.

            The resulting representation depends on
            the WSL distribution and environment.
        """

        # Validate the original path format.
        if self.checkPathFormat(path) != "wsl":
            raise ValueError(
                "Expected an absolute WSL/Linux path."
            )

        # Convert to Windows-style path syntax.
        return self._convertPath(
            path=path,
            option="-w"
        )