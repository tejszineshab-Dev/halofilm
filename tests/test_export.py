import numpy as np
import tifffile
from PIL import Image

from core.exporter import export_image


def test_exports_srgb_formats_and_tiff_bit_depths(tmp_path):
    image = np.array([[[0.0, 0.18, 1.0], [1.5, 2.0, 3.0]]], dtype=np.float32)
    exif = Image.Exif()
    exif[270] = "HALOFILM metadata test"
    metadata = {"exif": exif.tobytes()}
    jpeg = export_image(image, tmp_path / "out.jpg", metadata=metadata)
    png = export_image(image, tmp_path / "out.png")
    tiff16 = export_image(image, tmp_path / "out16.tif", bit_depth=16)
    tiff32 = export_image(image, tmp_path / "out32.tif", bit_depth=32)

    assert jpeg.is_file() and png.is_file()
    assert tifffile.imread(tiff16).dtype == np.uint16
    with Image.open(jpeg) as exported_jpeg:
        assert exported_jpeg.getexif().get(270) == "HALOFILM metadata test"
    extended = tifffile.imread(tiff32)
    assert extended.dtype == np.float32
    assert extended.max() > 1.0
    with tifffile.TiffFile(tiff16) as tiff:
        assert tiff.pages[0].tags[34675].value
