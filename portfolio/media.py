"""Uploaded files: images are checked, resized and saved as WebP; CVs must be real PDFs."""
import secrets
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from .db import uploads_dir

MAX_SIDE = 2000          # px; big enough for full-width images on retina screens
WEBP_QUALITY = 82
Image.MAX_IMAGE_PIXELS = 60_000_000  # refuse absurdly large images (decompression bombs)


class UploadError(ValueError):
    pass


def _new_name(ext: str) -> str:
    return f"{secrets.token_hex(8)}.{ext}"


def save_image(source, max_side: int = MAX_SIDE, folder: Path | None = None) -> str:
    """Save an uploaded image (file object or path) as WebP; return its file name."""
    try:
        with Image.open(source) as im:
            im = ImageOps.exif_transpose(im)
            im.thumbnail((max_side, max_side), Image.LANCZOS)
            has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
            im = im.convert("RGBA" if has_alpha else "RGB")
            name = _new_name("webp")
            im.save((folder or uploads_dir()) / name, "WEBP", quality=WEBP_QUALITY, method=5)
            return name
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise UploadError("That file is not an image I can read (use JPG, PNG, WebP or GIF).") from exc


def save_pdf(file_storage, max_bytes: int = 15 * 1024 * 1024) -> str:
    data = file_storage.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise UploadError("The PDF is larger than 15 MB.")
    if not data.startswith(b"%PDF-"):
        raise UploadError("That file is not a PDF.")
    name = _new_name("pdf")
    (uploads_dir() / name).write_bytes(data)
    return name


def delete_upload(name: str):
    """Remove an uploaded file; ignores names that are not plain files in the uploads folder."""
    if not name or "/" in name or "\\" in name or name.startswith("."):
        return
    path = uploads_dir() / name
    if path.is_file():
        path.unlink()
