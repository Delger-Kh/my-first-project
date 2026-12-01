"""Unit tests for ``src.validation.validate_image_upload`` (Arrange-Act-Assert)."""

from src.validation import (
    ERR_BAD_FORMAT,
    ERR_EMPTY,
    ERR_TOO_LARGE,
    ERR_TOO_SMALL,
    MAX_IMAGE_BYTES,
    MIN_IMAGE_BYTES,
    validate_image_upload,
)

JPEG_HEADER = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00"
PNG_HEADER = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"


def _pad(header: bytes, total_size: int) -> bytes:
    """Return ``header`` followed by zero bytes up to ``total_size`` bytes."""
    return header + b"\x00" * (total_size - len(header))


def test_valid_jpeg_is_accepted() -> None:
    """A JPEG with a real signature and a normal size passes."""
    # Arrange
    data = _pad(JPEG_HEADER, 50_000)

    # Act
    is_valid, error = validate_image_upload("photo.jpg", "image/jpeg", data)

    # Assert
    assert is_valid is True
    assert error == ""


def test_valid_png_is_accepted() -> None:
    """A PNG with a real signature and a normal size passes."""
    # Arrange
    data = _pad(PNG_HEADER, 50_000)

    # Act
    is_valid, error = validate_image_upload("scan.png", "image/png", data)

    # Assert
    assert is_valid is True
    assert error == ""


def test_empty_file_is_rejected() -> None:
    """Zero bytes of content is rejected with the 'empty file' message."""
    # Arrange
    data = b""

    # Act
    is_valid, error = validate_image_upload("photo.jpg", "image/jpeg", data)

    # Assert
    assert is_valid is False
    assert error == ERR_EMPTY


def test_file_one_byte_below_minimum_is_rejected() -> None:
    """1023 bytes is one byte under the 1 KB minimum, even with a valid signature."""
    # Arrange
    data = _pad(JPEG_HEADER, MIN_IMAGE_BYTES - 1)

    # Act
    is_valid, error = validate_image_upload("photo.jpg", "image/jpeg", data)

    # Assert
    assert len(data) == 1023
    assert is_valid is False
    assert error == ERR_TOO_SMALL


def test_file_over_five_megabytes_is_rejected() -> None:
    """One byte over 5 MB is rejected, even with a valid signature."""
    # Arrange
    data = _pad(JPEG_HEADER, MAX_IMAGE_BYTES + 1)

    # Act
    is_valid, error = validate_image_upload("photo.jpg", "image/jpeg", data)

    # Assert
    assert is_valid is False
    assert error == ERR_TOO_LARGE


def test_text_file_named_jpg_is_rejected() -> None:
    """A text file disguised with a .jpg name and image/jpeg type is rejected by signature."""
    # Arrange
    data = b"This is not an image, just plain text.\n" * 100  # ~3.9 KB, passes size checks

    # Act
    is_valid, error = validate_image_upload("cat.jpg", "image/jpeg", data)

    # Assert
    assert is_valid is False
    assert error == ERR_BAD_FORMAT
