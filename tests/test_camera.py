import numpy as np
import pytest

from core.camera_model import apply_camera
from core.camera_profiles import CAMERA_PROFILES


def test_camera_lens_controls_are_separate_and_finite():
    image = np.zeros((24, 24, 3), dtype=np.float32)
    image[12, 12] = 1.0
    output = apply_camera(image, {"lens_softness": 0.5, "vignetting": 0.5, "chromatic_aberration": 0.2})
    assert np.isfinite(output).all()
    assert output[12, 12].max() < 1.0
    assert output[12, 12].max() > 0.0


def test_camera_capture_profiles_are_finite_distinct_and_reference_neutral():
    image = np.array([[[1.8, 0.65, 0.22], [0.08, 0.7, 1.4]]], dtype=np.float32)
    neutral = apply_camera(image, {"camera_profile": "neutral_slr"})
    compact = apply_camera(image, {"camera_profile": "compact_ccd"})
    cine = apply_camera(image, {"camera_profile": "cine_digital"})

    np.testing.assert_allclose(neutral, image)
    assert np.isfinite(compact).all() and np.isfinite(cine).all()
    assert not np.allclose(compact, neutral)
    assert not np.allclose(cine, compact)
    assert set(CAMERA_PROFILES) == {"neutral_slr", "compact_ccd", "cine_digital"}


def test_unknown_camera_capture_profile_is_rejected():
    with pytest.raises(ValueError, match="Unknown camera capture profile"):
        apply_camera(np.zeros((2, 2, 3), dtype=np.float32), {"camera_profile": "unknown"})
