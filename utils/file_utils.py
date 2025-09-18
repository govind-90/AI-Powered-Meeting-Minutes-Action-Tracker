"""
File utility functions for the AI Meeting Minutes Tracker.
Handles file operations, validation, and processing.
"""

import os
import mimetypes
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple, BinaryIO

from config.settings import get_settings

settings = get_settings()


def is_audio_file(filename: str) -> bool:
    """
    Check if a file is an audio file.

    Args:
        filename: Path or name of the file

    Returns:
        True if the file is an audio file, False otherwise
    """
    ext = get_file_extension(filename).lower()
    return ext in settings.allowed_audio_extensions


def is_video_file(filename: str) -> bool:
    """
    Check if a file is a video file.

    Args:
        filename: Path or name of the file

    Returns:
        True if the file is a video file, False otherwise
    """
    ext = get_file_extension(filename).lower()
    return ext in settings.allowed_video_extensions


def is_text_file(filename: str) -> bool:
    """
    Check if a file is a text file.

    Args:
        filename: Path or name of the file

    Returns:
        True if the file is a text file, False otherwise
    """
    ext = get_file_extension(filename).lower()
    return ext in settings.allowed_text_extensions


def get_file_extension(filename: str) -> str:
    """
    Get the extension of a file.

    Args:
        filename: Path or name of the file

    Returns:
        File extension without the dot
    """
    return Path(filename).suffix.lstrip(".")


def get_mime_type(filename: str) -> str:
    """
    Get the MIME type of a file.

    Args:
        filename: Path or name of the file

    Returns:
        MIME type of the file
    """
    mime_type, _ = mimetypes.guess_type(filename)
    return mime_type or "application/octet-stream"


def save_uploaded_file(uploaded_file: BinaryIO, filename: str) -> str:
    """
    Save an uploaded file to the uploads directory.

    Args:
        uploaded_file: File object
        filename: Original filename

    Returns:
        Path to the saved file
    """
    # Generate a unique filename
    ext = get_file_extension(filename)
    unique_filename = f"{os.urandom(8).hex()}.{ext}"

    # Create full path
    file_path = os.path.join(settings.Paths.UPLOADS_DIR, unique_filename)

    # Save file
    with open(file_path, "wb") as f:
        f.write(uploaded_file.read())

    return file_path


def create_temp_file(content: bytes, suffix: Optional[str] = None) -> str:
    """
    Create a temporary file with content.

    Args:
        content: Binary content
        suffix: File suffix (extension)

    Returns:
        Path to the temporary file
    """
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    return tmp_path


def cleanup_file(file_path: str) -> bool:
    """
    Delete a file.

    Args:
        file_path: Path to file

    Returns:
        True if successful, False otherwise
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
        return True
    except Exception:
        return False


def get_allowed_file_types() -> List[str]:
    """Get a list of all allowed file types."""
    return (
        settings.allowed_audio_extensions
        + settings.allowed_video_extensions
        + settings.allowed_text_extensions
    )


def get_file_size_mb(file_path: str) -> float:
    """
    Get size of a file in MB.

    Args:
        file_path: Path to file

    Returns:
        Size in megabytes
    """
    return os.path.getsize(file_path) / (1024 * 1024)
