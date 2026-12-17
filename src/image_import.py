import warnings
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

from .frontmatter import SourceError
from .limits import MAX_DEPLOYED_FILE_BYTES
from .parser import IMAGE_EXTENSIONS


CONVERTIBLE_IMAGE_EXTENSIONS = {
    ".avif",
    ".bmp",
    ".tif",
    ".tiff",
    ".heic",
    ".heif",
}
IMAGE_EXTENSIONS_BY_FORMAT = {
    ".avif": {"AVIF", "HEIF"},
    ".bmp": {"BMP"},
    ".gif": {"GIF"},
    ".heic": {"HEIF"},
    ".heif": {"HEIF"},
    ".jpeg": {"JPEG"},
    ".jpg": {"JPEG"},
    ".png": {"PNG"},
    ".tif": {"TIFF"},
    ".tiff": {"TIFF"},
    ".webp": {"WEBP"},
}
SUPPORTED_UPLOAD_EXTENSIONS = IMAGE_EXTENSIONS | CONVERTIBLE_IMAGE_EXTENSIONS

register_heif_opener()


def normalize_image(source: Path, destination_dir: Path) -> Path:
    extension = source.suffix.lower()
    if extension not in SUPPORTED_UPLOAD_EXTENSIONS:
        raise SourceError(f"{source}: unsupported image format '{extension}'")
    if source.stat().st_size > MAX_DEPLOYED_FILE_BYTES:
        raise SourceError(
            f"{source}: file exceeds the {MAX_DEPLOYED_FILE_BYTES}-byte deployment limit"
        )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(source) as image:
                image_format = image.format
                image.verify()
            if image_format not in IMAGE_EXTENSIONS_BY_FORMAT[extension]:
                actual_format = image_format or "unknown format"
                expected_formats = ", ".join(sorted(IMAGE_EXTENSIONS_BY_FORMAT[extension]))
                raise SourceError(
                    f"{source}: file contents are {actual_format}, "
                    f"but the {extension} extension requires {expected_formats}"
                )

            if extension in IMAGE_EXTENSIONS:
                return source

            with Image.open(source) as image:
                if getattr(image, "n_frames", 1) > 1:
                    raise SourceError(
                        f"{source}: multi-frame images are not supported for conversion"
                    )
                converted = ImageOps.exif_transpose(image).copy()
    except SourceError:
        raise
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError, Warning) as exc:
        raise SourceError(f"{source}: unable to read image: {exc}") from exc

    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / f"{source.stem}.webp"
    has_alpha = "A" in converted.getbands() or "transparency" in converted.info
    converted = converted.convert("RGBA" if has_alpha else "RGB")
    converted.save(
        destination,
        format="WEBP",
        quality=88,
        method=6,
        lossless=has_alpha,
    )
    if destination.stat().st_size > MAX_DEPLOYED_FILE_BYTES:
        destination.unlink()
        raise SourceError(
            f"{source}: converted image exceeds the "
            f"{MAX_DEPLOYED_FILE_BYTES}-byte deployment limit"
        )
    return destination
