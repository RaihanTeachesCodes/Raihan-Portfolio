"""Uploaded files.

Images are cropped to the shape of the spot they appear in on the site, resized and saved as WebP.
The full original is kept privately (outside the public uploads folder) so a crop can be changed later.
CVs must be real PDFs.
"""
import secrets
from pathlib import Path

from PIL import Image, ImageChops, ImageOps, UnidentifiedImageError

from .db import data_dir, uploads_dir

WEBP_QUALITY = 82
ORIGINAL_MAX = 3000        # px; originals kept for re-cropping
FREE_MAX = 1600            # px; images without a fixed shape (pictures inside posts)
Image.MAX_IMAGE_PIXELS = 60_000_000  # refuse absurdly large images (decompression bombs)

# Every image spot on the site. w/h is the size it is saved at; the admin's crop frame uses w/h as its shape.
SHAPES = {
    "hero":    {"w": 800,  "h": 1200, "label": "tall portrait (2:3)", "where": "on the homepage, next to your name"},
    "about":   {"w": 1000, "h": 1080, "label": "almost square", "where": "on the About page"},
    "avatar":  {"w": 600,  "h": 600,  "label": "square", "where": "in the blog sidebar"},
    "project": {"w": 1200, "h": 800,  "label": "landscape (3:2)", "where": "on the project tiles and at the top of the project page"},
    "gallery": {"w": 1200, "h": 800,  "label": "landscape (3:2)", "where": "in the project's gallery"},
    "blog":    {"w": 1400, "h": 788,  "label": "wide (16:9)", "where": "in the blog list and at the top of the post"},
    "logo":    {"w": 600,  "h": 200,  "label": "any shape", "where": "in the logo strip on the homepage",
                "free": True, "logo": True},
}


class UploadError(ValueError):
    pass


def originals_dir() -> Path:
    path = data_dir() / "originals"
    path.mkdir(exist_ok=True)
    return path


def _new_name(ext: str) -> str:
    return f"{secrets.token_hex(8)}.{ext}"


def _open(source) -> Image.Image:
    try:
        im = Image.open(source)
        im.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise UploadError("That file is not an image I can read (use JPG, PNG, WebP or GIF).") from exc
    im = ImageOps.exif_transpose(im)  # phone photos: apply the rotation the camera recorded
    has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
    return im.convert("RGBA" if has_alpha else "RGB")


def _crop_box(im: Image.Image, crop: dict | None):
    """Turn the admin's crop {x, y, w, h, iw, ih} into a box on this image, or None if unusable.

    iw/ih are the image size the browser saw; coordinates are scaled if the server's copy differs.
    """
    if not isinstance(crop, dict):
        return None
    try:
        x, y, w, h = (float(crop[k]) for k in ("x", "y", "w", "h"))
        sx = im.width / float(crop.get("iw") or im.width)
        sy = im.height / float(crop.get("ih") or im.height)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None
    left, top = max(0, round(x * sx)), max(0, round(y * sy))
    right, bottom = min(im.width, round((x + w) * sx)), min(im.height, round((y + h) * sy))
    if right - left < 10 or bottom - top < 10:
        return None
    return left, top, right, bottom


def _trim(im: Image.Image) -> Image.Image:
    """Cut away empty borders (transparent, or the colour of the corners) around a logo."""
    if im.mode == "RGBA":
        bbox = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    else:
        bg = Image.new("RGB", im.size, im.getpixel((0, 0)))
        bbox = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 24 else 0).getbbox()
    if not bbox:
        return im
    l, t, r, b = bbox
    if (r - l) < max(48, im.width * 0.2) and (b - t) < max(16, im.height * 0.2):
        return im  # almost nothing left: the "border" was really the logo's background; keep it
    pad = max(2, round(min(im.size) * 0.02))
    return im.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad)))


def _render(im: Image.Image, shape: dict | None, crop: dict | None) -> Image.Image:
    box = _crop_box(im, crop)
    if shape is None:
        im = im.crop(box) if box else im
        im.thumbnail((FREE_MAX, FREE_MAX), Image.LANCZOS)
        return im
    if shape.get("logo"):
        im = _trim(im.crop(box) if box else im)
        im.thumbnail((shape["w"], shape["h"]), Image.LANCZOS)
        return im
    size = (shape["w"], shape["h"])
    if box:
        im = im.crop(box)
        # never blow a small crop up beyond its real size
        if im.width < size[0]:
            size = (im.width, round(im.width * shape["h"] / shape["w"]))
        return ImageOps.fit(im, size, Image.LANCZOS)
    # no crop chosen: take the middle (a bit above centre for portraits, where faces usually are)
    centering = (0.5, 0.35) if shape["h"] > shape["w"] else (0.5, 0.5)
    if im.width < size[0] and im.height < size[1]:
        size = (im.width, round(im.width * shape["h"] / shape["w"]))
    return ImageOps.fit(im, size, Image.LANCZOS, centering=centering)


def _save_webp(im: Image.Image, path: Path, quality=WEBP_QUALITY):
    im.save(path, "WEBP", quality=quality, method=5)


def save_image(source, shape: dict | None = None, crop: dict | None = None) -> str:
    """Save an uploaded image (file object or path) for a spot on the site; returns its file name."""
    im = _open(source)
    name = _new_name("webp")
    original = im.copy()
    original.thumbnail((ORIGINAL_MAX, ORIGINAL_MAX), Image.LANCZOS)
    _save_webp(original, originals_dir() / name, quality=90)
    _save_webp(_render(im, shape, crop), uploads_dir() / name)
    return name


def recrop(name: str, shape: dict | None, crop: dict) -> str:
    """Make a new version of an existing image with a different crop; returns the new file name."""
    src = _safe(originals_dir(), name) or _safe(uploads_dir(), name)
    if src is None:
        raise UploadError("The original image is missing; upload it again instead.")
    return save_image(src, shape, crop)


def original_path(name: str) -> Path | None:
    """The full image to show in the crop tool (falls back to the public version)."""
    return _safe(originals_dir(), name) or _safe(uploads_dir(), name)


def logo_needs_tile(name: str) -> bool:
    """Should this logo sit on a white tile to be readable on the dark site?

    Light logos on transparent or dark backgrounds look right as they are; dark logos and logos
    with a white background need the tile.
    """
    path = _safe(uploads_dir(), name)
    if path is None:
        return False
    with Image.open(path) as im:
        im = im.convert("RGBA")
        alpha = im.getchannel("A")
        transparent = sum(alpha.point(lambda a: 1 if a < 128 else 0).getdata()) / (im.width * im.height)
        if transparent > 0.15:
            visible = Image.new("RGBA", im.size)
            visible.paste(im, mask=alpha.point(lambda a: 255 if a >= 128 else 0))
            lum = visible.convert("L")
            mask = alpha.point(lambda a: 255 if a >= 128 else 0)
            hist = lum.histogram(mask=mask)
            count = sum(hist) or 1
            return sum(i * c for i, c in enumerate(hist)) / count < 150
        # opaque: look at the border colour
        rgb = im.convert("L")
        w, h = rgb.size
        border = [rgb.getpixel((x, y)) for x in range(0, w, max(1, w // 20)) for y in (0, h - 1)]
        border += [rgb.getpixel((x, y)) for y in range(0, h, max(1, h // 10)) for x in (0, w - 1)]
        return sum(border) / len(border) > 200


def save_pdf(file_storage, max_bytes: int = 15 * 1024 * 1024) -> str:
    data = file_storage.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise UploadError("The PDF is larger than 15 MB.")
    if not data.startswith(b"%PDF-"):
        raise UploadError("That file is not a PDF.")
    name = _new_name("pdf")
    (uploads_dir() / name).write_bytes(data)
    return name


def _safe(folder: Path, name: str) -> Path | None:
    if not name or "/" in name or "\\" in name or name.startswith("."):
        return None
    path = folder / name
    return path if path.is_file() else None


def delete_upload(name: str):
    """Remove an uploaded file and its kept original."""
    for folder in (uploads_dir(), originals_dir()):
        path = _safe(folder, name)
        if path:
            path.unlink()
