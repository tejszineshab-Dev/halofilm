import pytest
from PIL import Image
import tifffile

from core.batch_export import export_batch
from core.image_queue import ImageQueue


@pytest.mark.parametrize(
    ("output_format", "extension", "dtype"),
    [
        ("JPEG", ".jpg", None),
        ("PNG", ".png", None),
        ("16-bit TIFF", ".tif", "uint16"),
        ("32-bit float TIFF", ".tif", "float32"),
    ],
)
def test_batch_export_writes_selected_images_in_requested_format(
    tmp_path, output_format, extension, dtype
):
    inputs = tmp_path / "inputs"
    outputs = tmp_path / "outputs"
    inputs.mkdir()
    paths = []
    for name, color in (("warm", (210, 80, 35)), ("cyan", (30, 150, 210))):
        path = inputs / f"{name}.png"
        Image.new("RGB", (12, 10), color).save(path)
        paths.append(path)

    selected = ImageQueue()
    selected.add(paths)
    results = export_batch(
        selected.paths(),
        outputs,
        "liminal_640t",
        {"temperature": 3200, "contrast": 1.0, "grain_intensity": 0, "cpu_threads": 1},
        {
            "camera": False,
            "film": False,
            "grain": False,
            "halation": False,
            "light_trails": False,
            "bloom": False,
            "print": False,
            "scanner": False,
        },
        output_format=output_format,
        cpu_threads=1,
    )

    assert len(results) == 2
    assert all(result.error is None and result.output.is_file() for result in results)
    assert all(result.output.suffix == extension for result in results)
    assert all(path.is_file() for path in paths)
    if dtype:
        rendered = tifffile.imread(results[0].output)
        assert rendered.dtype.name == dtype
        assert rendered.shape == (10, 12, 3)
    else:
        with Image.open(results[0].output) as rendered:
            assert rendered.size == (12, 10)


def test_batch_export_reports_invalid_paths_without_silent_success(tmp_path):
    result = export_batch(
        [tmp_path / "missing.png"],
        tmp_path / "output",
        "liminal_640t",
        {},
        {"film": False},
        output_format="JPEG",
    )[0]
    assert result.output is None
    assert result.error
