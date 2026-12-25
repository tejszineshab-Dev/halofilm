import numpy as np

from core.camera_model import apply_camera


def test_camera_lens_controls_are_separate_and_finite():
    image = np.zeros((24, 24, 3), dtype=np.float32)
    image[12, 12] = 1.0
    output = apply_camera(image, {"lens_softness": 0.5, "vignetting": 0.5, "chromatic_aberration": 0.2})
    assert np.isfinite(output).all()
    assert output[12, 12].max() < 1.0
    assert output[12, 12].max() > 0.0
