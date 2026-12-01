"""Validation helpers for user-uploaded images.

Everything here is pure (no I/O, no framework imports), so it can be unit-tested
without FastAPI and reused by any endpoint that accepts image uploads.
"""

from __future__ import annotations

MIN_IMAGE_BYTES: int = 1024
"""Smallest accepted upload, in bytes (1 KB)."""

MAX_IMAGE_BYTES: int = 5 * 1024 * 1024
"""Largest accepted upload, in bytes (5 MB = 5 242 880 bytes)."""

ALLOWED_EXTENSIONS: frozenset[str] = frozenset({"jpg", "jpeg", "png", "webp"})
"""File-name extensions that may accompany an upload (lower case, no dot)."""

ALLOWED_CONTENT_TYPES: frozenset[str] = frozenset(
    {
        "image/jpeg",
        "image/jpg",  # non-standard, but sent by some Android clients
        "image/png",
        "image/webp",
        "application/octet-stream",  # generic type sent by curl and some HTTP libraries
    }
)
"""Client-declared MIME types that are not rejected outright."""

ERR_NO_DATA = "Зураг илгээгдээгүй байна."
ERR_INVALID_DATA = "Зургийн өгөгдөл буруу байна."
ERR_EMPTY = "Файл хоосон байна."
ERR_TOO_SMALL = "Файлын хэмжээ хэт бага байна (хамгийн багадаа 1 КБ)."
ERR_TOO_LARGE = "Файлын хэмжээ хэт их байна (хамгийн ихдээ 5 МБ)."
ERR_BAD_FORMAT = "Зөвхөн JPEG, PNG эсвэл WEBP форматтай зураг оруулна уу."
ERR_BAD_EXTENSION = "Файлын өргөтгөл зөвшөөрөгдөөгүй байна (.jpg, .jpeg, .png, .webp)."
ERR_BAD_CONTENT_TYPE = "Файлын төрөл (Content-Type) зөвшөөрөгдөөгүй байна."

_JPEG_MAGIC = b"\xff\xd8\xff"
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_PNG_FIRST_CHUNK = b"IHDR"
_WEBP_RIFF = b"RIFF"
_WEBP_TAG = b"WEBP"
_WEBP_CHUNKS = frozenset({b"VP8 ", b"VP8L", b"VP8X"})


def detect_image_format(data: bytes) -> str | None:
    """Identify an image format from its leading bytes (file signature).

    Args:
        data: Raw file content.

    Returns:
        ``"jpeg"``, ``"png"`` or ``"webp"`` when the signature matches,
        otherwise ``None``.
    """
    if data.startswith(_JPEG_MAGIC):
        return "jpeg"
    # PNG: 8-byte signature, 4-byte length, then the mandatory IHDR chunk.
    if data.startswith(_PNG_MAGIC) and data[12:16] == _PNG_FIRST_CHUNK:
        return "png"
    # WEBP: "RIFF" <4-byte size> "WEBP" followed by a VP8/VP8L/VP8X chunk.
    if data[0:4] == _WEBP_RIFF and data[8:12] == _WEBP_TAG and data[12:16] in _WEBP_CHUNKS:
        return "webp"
    return None


def _extension_of(filename: str) -> str:
    """Return the lower-case extension of a client-supplied file name.

    Both ``/`` and ``\\`` are treated as path separators, because browsers on
    Windows may send names such as ``C:\\fakepath\\photo.jpg``.

    Args:
        filename: File name as sent by the client.

    Returns:
        The extension without the dot, or ``""`` when there is none.
    """
    base_name = filename.replace("\\", "/").rsplit("/", 1)[-1]
    if "." not in base_name:
        return ""
    return base_name.rsplit(".", 1)[1].strip().lower()


def _normalise_content_type(content_type: str) -> str:
    """Strip parameters and whitespace from a MIME type and lower-case it.

    Args:
        content_type: Raw ``Content-Type`` value, e.g. ``"image/png; q=1"``.

    Returns:
        The bare MIME type, e.g. ``"image/png"``.
    """
    return content_type.split(";", 1)[0].strip().lower()


def validate_image_upload(
    filename: str | None, content_type: str | None, data: bytes
) -> tuple[bool, str]:
    """Check that an uploaded file is a JPEG, PNG or WEBP image of acceptable size.

    The decision rests on the file content: the real format is detected from
    its magic bytes. ``filename`` and ``content_type`` are client-controlled and
    are never trusted to *accept* a file; when present they can only cause a
    rejection (an extension such as ``.php`` or a type such as ``text/html``).

    The function never raises: any unexpected input yields ``(False, message)``.

    Args:
        filename: File name sent by the client, or ``None``.
        content_type: ``Content-Type`` sent by the client, or ``None``.
        data: Raw file content.

    Returns:
        ``(True, "")`` when the upload is acceptable, otherwise ``(False, msg)``
        where ``msg`` is a user-facing error message in Mongolian.
    """
    error = (
        _data_error(data)
        or _filename_error(filename)
        or _content_type_error(content_type)
    )
    return error == "", error


def _size_error(size: int) -> str:
    """Return an error message for an out-of-range size, or ``""`` if it is fine."""
    if size == 0:
        return ERR_EMPTY
    if size < MIN_IMAGE_BYTES:
        return ERR_TOO_SMALL
    if size > MAX_IMAGE_BYTES:
        return ERR_TOO_LARGE
    return ""


def _data_error(data: object) -> str:
    """Validate presence, type, size and signature of the raw content.

    Args:
        data: Raw file content (expected ``bytes`` or ``bytearray``).

    Returns:
        An error message, or ``""`` when the content is acceptable.
    """
    if data is None:
        return ERR_NO_DATA
    if not isinstance(data, (bytes, bytearray)):
        return ERR_INVALID_DATA
    size_error = _size_error(len(data))
    if size_error:
        return size_error
    if detect_image_format(bytes(data[:16])) is None:
        return ERR_BAD_FORMAT
    return ""


def _filename_error(filename: object) -> str:
    """Reject a client file name whose extension is not on the allowlist.

    A missing name or a name without an extension is not an error, because the
    content signature has already been verified.

    Args:
        filename: File name sent by the client, or ``None``.

    Returns:
        An error message, or ``""`` when the name is acceptable.
    """
    if filename is None:
        return ""
    if not isinstance(filename, str):
        return ERR_BAD_EXTENSION
    extension = _extension_of(filename)
    if extension and extension not in ALLOWED_EXTENSIONS:
        return ERR_BAD_EXTENSION
    return ""


def _content_type_error(content_type: object) -> str:
    """Reject a client ``Content-Type`` that is clearly not an image.

    Args:
        content_type: ``Content-Type`` sent by the client, or ``None``.

    Returns:
        An error message, or ``""`` when the type is missing or acceptable.
    """
    if content_type is None or content_type == "":
        return ""
    if not isinstance(content_type, str):
        return ERR_BAD_CONTENT_TYPE
    if _normalise_content_type(content_type) not in ALLOWED_CONTENT_TYPES:
        return ERR_BAD_CONTENT_TYPE
    return ""
