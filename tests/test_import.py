from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageCms

from core.image_loader import detect_format, load_image


def test_format_detection_recognizes_raw_extensions():
    assert detect_format("photo.NEF") == "raw"
    assert detect_format("photo.HEIC") == "raster"


def test_unsupported_format_is_explicit():
    with pytest.raises(ValueError, match="Unsupported"):
        detect_format("photo.xyz")


def test_loads_raster_as_linear_rgb_with_warning(tmp_path: Path):
    path = tmp_path / "chart.png"
    Image.new("RGB", (4, 3), (128, 128, 128)).save(path)
    loaded = load_image(path)
    assert loaded.pixels.shape == (3, 4, 3)
    assert loaded.pixels.dtype == np.float32
    assert loaded.source_kind == "raster"
    assert "RAW information" in loaded.warning
    assert 0.2 < float(loaded.pixels.mean()) < 0.22


def test_embedded_srgb_profile_and_exif_orientation_are_respected(tmp_path: Path):
    path = tmp_path / "oriented.jpg"
    image = Image.new("RGB", (4, 2), (128, 128, 128))
    exif = Image.Exif()
    exif[274] = 6
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    image.save(path, exif=exif, icc_profile=profile)
    loaded = load_image(path)
    assert loaded.pixels.shape == (4, 2, 3)
    assert loaded.warning.startswith("Processed image")
    assert 0.2 < float(loaded.pixels.mean()) < 0.23
    output_exif = Image.Exif()
    output_exif.load(loaded.metadata["exif"])
    assert output_exif.get(274) == 1


def test_missing_rawpy_returns_actionable_error(monkeypatch, tmp_path):
    from core import image_loader

    raw_path = tmp_path / "camera.dng"
    raw_path.write_bytes(b"not a raw")
    monkeypatch.setattr(image_loader, "_load_raw", lambda path: (_ for _ in ()).throw(RuntimeError("LibRaw could not decode")))
    with pytest.raises(RuntimeError, match="LibRaw could not decode"):
        load_image(raw_path)
