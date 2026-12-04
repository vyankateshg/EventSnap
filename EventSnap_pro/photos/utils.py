
from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile

from PIL import Image, ImageOps, UnidentifiedImageError


ALLOWED_FORMATS = {
    ".jpg": ("JPEG", "image/jpeg"),
    ".jpeg": ("JPEG", "image/jpeg"),
    ".png": ("PNG", "image/png"),
    ".webp": ("WEBP", "image/webp"),
}


class PhotoProcessingError(Exception):
    pass


def process_uploaded_image(uploaded_file):
    """
    Validate and sanitize an uploaded image.

    Returns:
        ContentFile: Clean image bytes without EXIF metadata.
        str: Final file extension.
        str: Validated MIME type.
    """

    original_name = uploaded_file.name or ""
    extension = Path(original_name).suffix.lower()

    if extension not in ALLOWED_FORMATS:
        raise PhotoProcessingError(
            "Only JPG, JPEG, PNG and WEBP images are allowed."
        )

    expected_format, expected_mime = ALLOWED_FORMATS[extension]

    # Browser-provided MIME type is checked, but not trusted alone.
    if uploaded_file.content_type != expected_mime:
        raise PhotoProcessingError(
            "The uploaded file MIME type does not match its extension."
        )

    try:
        uploaded_file.seek(0)

        # First pass: verify file integrity.
        with Image.open(uploaded_file) as image:
            actual_format = image.format
            image.verify()

        if actual_format != expected_format:
            raise PhotoProcessingError(
                "The file content does not match its extension."
            )

        # Second pass: reopen after verify(), load and orient.
        uploaded_file.seek(0)

        with Image.open(uploaded_file) as image:
            image.load()

            if image.format != expected_format:
                raise PhotoProcessingError(
                    "Invalid image format."
                )

            oriented_image = ImageOps.exif_transpose(image)

            output = BytesIO()

            if expected_format == "JPEG":
                # JPEG does not support transparency.
                if oriented_image.mode not in ("RGB", "L"):
                    oriented_image = oriented_image.convert("RGB")

                oriented_image.save(
                    output,
                    format="JPEG",
                    quality=90,
                    optimize=True
                )

            elif expected_format == "PNG":
                if oriented_image.mode not in (
                    "RGB", "RGBA", "L", "LA", "P"
                ):
                    oriented_image = oriented_image.convert("RGBA")

                oriented_image.save(
                    output,
                    format="PNG",
                    optimize=True
                )

            elif expected_format == "WEBP":
                if oriented_image.mode not in ("RGB", "RGBA"):
                    oriented_image = oriented_image.convert("RGB")

                oriented_image.save(
                    output,
                    format="WEBP",
                    quality=90,
                    method=6
                )

            output.seek(0)

            clean_file = ContentFile(output.read())

        return clean_file, extension.lstrip("."), expected_mime

    except PhotoProcessingError:
        raise

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as error:
        raise PhotoProcessingError(
            "Invalid, corrupt or unsafe image file."
        ) from error
