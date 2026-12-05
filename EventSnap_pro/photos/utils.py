"""
Image validation and sanitising helpers for the photos app.

The browser-supplied filename and MIME type are only *hints*. The format
that Pillow actually decodes decides what is stored, and every accepted
image is re-encoded so EXIF/GPS metadata never reaches the stored file.
"""

import logging
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile

from PIL import Image, ImageOps, UnidentifiedImageError

logger = logging.getLogger(__name__)


# Pillow format name -> (stored extension, MIME type)
FORMAT_INFO = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
}

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

# Real browsers and operating systems report these for valid images.
MIME_ALIASES = {
    "image/jpg": "image/jpeg",
    "image/pjpeg": "image/jpeg",
    "image/x-png": "image/png",
}

ACCEPTED_MIME_TYPES = {mime for _, mime in FORMAT_INFO.values()}

# Some platforms (older Windows/Android, missing WebP registry entries)
# send no useful MIME type. Pillow remains the source of truth for those.
GENERIC_MIME_TYPES = {"", "application/octet-stream", "binary/octet-stream"}

# Stays below Pillow's own decompression-bomb warning threshold (~89 MP).
MAX_PIXELS = 80_000_000

# Longest edge of the stored image. Keeps slideshow files small and fast.
MAX_DIMENSION = getattr(settings, "PHOTO_MAX_DIMENSION", 2560)


class PhotoProcessingError(Exception):
    """Raised with a user-safe message when an upload cannot be accepted."""


def _normalise_mime(content_type):
    value = (content_type or "").split(";")[0].strip().lower()
    return MIME_ALIASES.get(value, value)


def process_uploaded_image(uploaded_file):
    """
    Validate and sanitise one uploaded image.

    Returns:
        ContentFile: Clean image bytes without EXIF metadata.
        str: Extension (without dot) matching the real image format.
        str: MIME type matching the real image format.

    Raises:
        PhotoProcessingError: with a message that is safe to show the user.
    """

    extension = Path(uploaded_file.name or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise PhotoProcessingError(
            "Only JPG, JPEG, PNG and WEBP images are allowed."
        )

    declared_mime = _normalise_mime(
        getattr(uploaded_file, "content_type", "")
    )

    # Reject clearly wrong declared types (for example text/plain), but
    # tolerate generic ones. The decoded format is verified below anyway.
    if (
        declared_mime not in GENERIC_MIME_TYPES
        and declared_mime not in ACCEPTED_MIME_TYPES
    ):
        raise PhotoProcessingError(
            "Only JPG, JPEG, PNG and WEBP images are allowed."
        )

    try:
        # Pass 1: identify the real format and check integrity.
        uploaded_file.seek(0)

        with Image.open(uploaded_file) as probe:
            detected_format = probe.format
            width, height = probe.size

            if detected_format not in FORMAT_INFO:
                raise PhotoProcessingError(
                    "Only JPG, JPEG, PNG and WEBP images are allowed."
                )

            if width * height > MAX_PIXELS:
                raise PhotoProcessingError(
                    "This image has too many pixels. "
                    "Please upload a smaller image."
                )

            probe.verify()

        # Pass 2: verify() leaves the image unusable, so reopen to decode.
        uploaded_file.seek(0)

        with Image.open(uploaded_file) as image:
            image.load()

            processed = ImageOps.exif_transpose(image)
            processed.thumbnail(
                (MAX_DIMENSION, MAX_DIMENSION),
                Image.Resampling.LANCZOS,
            )

            output = BytesIO()

            # Pillow only writes metadata that is passed explicitly,
            # so re-saving here strips EXIF/GPS data.
            if detected_format == "JPEG":
                if processed.mode not in ("RGB", "L"):
                    processed = processed.convert("RGB")

                processed.save(
                    output,
                    format="JPEG",
                    quality=88,
                    optimize=True,
                )

            elif detected_format == "PNG":
                if processed.mode not in ("RGB", "RGBA", "L", "LA", "P"):
                    processed = processed.convert("RGBA")

                processed.save(output, format="PNG", optimize=True)

            else:  # WEBP
                if processed.mode not in ("RGB", "RGBA"):
                    processed = processed.convert("RGB")

                processed.save(
                    output,
                    format="WEBP",
                    quality=88,
                    method=4,
                )

        stored_extension, stored_mime = FORMAT_INFO[detected_format]

        return ContentFile(output.getvalue()), stored_extension, stored_mime

    except PhotoProcessingError:
        raise

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        SyntaxError,  # Pillow raises this for some corrupt PNG chunks.
        EOFError,
        Image.DecompressionBombError,
    ) as error:
        logger.info(
            "Rejected upload %r: %s", uploaded_file.name, error
        )
        raise PhotoProcessingError(
            "Invalid, corrupt or unsafe image file."
        ) from error