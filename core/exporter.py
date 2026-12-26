"""High-quality sRGB export for JPEG, PNG, and integer/float TIFF."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageCms

from .color_management import linear_to_srgb


def _srgb_profile_bytes() -> bytes:
    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def export_image(
    image: np.ndarray,
    path: str | Path,
    bit_depth: int = 8,
    quality: int = 95,
    metadata: dict | None = None,
) -> Path:
    target = Path(path)
    if target.suffix.lower() not in {".jpg", ".jpeg", ".png", ".tif", ".tiff"}:
        raise ValueError(f"Unsupported export format: {target.suffix}")
    if target.suffix.lower() in {".tif", ".tiff"} and bit_depth == 32:
        encoded = np.maximum(linear_to_srgb(image), 0.0)
    else:
        encoded = np.clip(linear_to_srgb(image), 0.0, 1.0)
    icc = _srgb_profile_bytes()
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.suffix.lower() in {".tif", ".tiff"}:
        import tifffile

        if bit_depth == 32:
            output = encoded.astype(np.float32)
        elif bit_depth == 16:
            output = np.round(encoded * 65535.0).astype(np.uint16)
        else:
            output = np.round(encoded * 255.0).astype(np.uint8)
        tifffile.imwrite(
            target,
            output,
            photometric="rgb",
            extratags=[(34675, "B", len(icc), icc, False)],
        )
        return target

    output = np.round(encoded * 255.0).astype(np.uint8)
    pil_image = Image.fromarray(output, mode="RGB")
    exif = (metadata or {}).get("exif") or b""
    if target.suffix.lower() in {".jpg", ".jpeg"}:
        pil_image.save(target, quality=quality, subsampling=0, optimize=True, icc_profile=icc, exif=exif)
    else:
        pil_image.save(target, optimize=True, icc_profile=icc, exif=exif)
    return target
