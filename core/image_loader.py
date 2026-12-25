"""Image discovery and conversion into a linear float32 RGB working space."""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image, ImageOps

from .color_management import srgb_to_linear

RAW_EXTENSIONS = {
    ".3fr", ".ari", ".arw", ".bay", ".cap", ".cr2", ".cr3", ".dcs",
    ".dcr", ".dng", ".drf", ".eip", ".erf", ".fff", ".gpr", ".iiq",
    ".k25", ".kdc", ".mdc", ".mef", ".mos", ".mrw", ".nef", ".nrw",
    ".obm", ".orf", ".pef", ".ptx", ".pxn", ".r3d", ".raf", ".raw",
    ".rwl", ".rw2", ".rwz", ".sr2", ".srf", ".srw", ".sti", ".x3f",
}
RASTER_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".heic", ".heif", ".tif", ".tiff",
    ".bmp", ".webp",
}


class LoadedImage(NamedTuple):
    pixels: np.ndarray
    source_path: Path
    source_kind: str
    warning: str | None = None
    metadata: dict | None = None


def detect_format(path: str | Path) -> str:
    """Return 'raw' or 'raster', rejecting unknown extensions explicitly."""
    suffix = Path(path).suffix.lower()
    if suffix in RAW_EXTENSIONS:
        return "raw"
    if suffix in RASTER_EXTENSIONS:
        return "raster"
    raise ValueError(f"Unsupported image format: {suffix or '(no extension)'}")


def _register_heif() -> None:
    try:
        from pillow_heif import register_heif_opener
    except ImportError:
        return
    register_heif_opener()


def _load_raster(path: Path) -> tuple[np.ndarray, str | None, dict]:
    _register_heif()
    with Image.open(path) as opened:
        image = ImageOps.exif_transpose(opened)
        exif = opened.getexif()
        if 274 in exif:
            exif[274] = 1
        metadata = {"exif": exif.tobytes()} if exif else {}
        icc = opened.info.get("icc_profile")
        warning = None
        if icc:
            try:
                from io import BytesIO
                from PIL import ImageCms

                source_profile = ImageCms.ImageCmsProfile(BytesIO(icc))
                srgb_profile = ImageCms.createProfile("sRGB")
                image = ImageCms.profileToProfile(
                    image, source_profile, srgb_profile, outputMode="RGB"
                )
            except (OSError, TypeError, ValueError):
                warning = "Embedded ICC profile could not be applied; interpreted as sRGB."
                image = image.convert("RGB")
        else:
            image = image.convert("RGB")
        encoded = np.asarray(image, dtype=np.float32) / 255.0
    return srgb_to_linear(encoded), warning, metadata


def _load_raw(path: Path) -> np.ndarray:
    try:
        import rawpy
    except ImportError as exc:
        raise RuntimeError(
            "RAW decoding requires rawpy / LibRaw. Install requirements.txt."
        ) from exc
    try:
        with rawpy.imread(str(path)) as raw:
            image = raw.postprocess(
                use_camera_wb=True,
                no_auto_bright=True,
                output_bps=16,
                gamma=(1.0, 1.0),
                output_color=rawpy.ColorSpace.sRGB,
            )
    except Exception as exc:
        raise RuntimeError(f"LibRaw could not decode '{path.name}': {exc}") from exc
    # gamma=(1, 1) requests linear output; do not decode an sRGB transfer curve.
    return image.astype(np.float32) / 65535.0


def load_image(path: str | Path) -> LoadedImage:
    path = Path(path)
    kind = detect_format(path)
    if not path.is_file():
        raise FileNotFoundError(f"Image file does not exist: {path}")
    if kind == "raw":
        pixels = _load_raw(path)
        warning = "RAW decoded with camera white balance and linear output."
        metadata = {}
    else:
        pixels, warning, metadata = _load_raster(path)
        if path.suffix.lower() not in {".tif", ".tiff"}:
            message = "Processed image: original sensor RAW information is not available."
            warning = f"{message} {warning}" if warning else message
    if pixels.ndim != 3 or pixels.shape[2] != 3 or not np.isfinite(pixels).all():
        raise ValueError(f"Decoded image has invalid RGB data: {path}")
    return LoadedImage(np.ascontiguousarray(pixels, dtype=np.float32), path, kind, warning, metadata)
