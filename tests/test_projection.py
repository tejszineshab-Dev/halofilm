import numpy as np

from core.projection import project_image


def test_projected_preview_responds_to_exposure_and_has_rgb_shape():
    image = np.full((8, 8, 3), 0.18, dtype=np.float32)
    baseline = project_image(image, {"camera_profile": "neutral_slr"})
    brighter = project_image(image, {"camera_profile": "neutral_slr", "exposure_ev": 1.0})

    assert baseline.shape == image.shape
    assert baseline.dtype == np.float32
    assert np.isfinite(baseline).all()
    assert brighter.mean() > baseline.mean()


def test_projected_preview_is_not_a_full_film_render():
    from core.pipeline import FilmPipeline

    image = np.full((8, 8, 3), 0.18, dtype=np.float32)
    projection = project_image(image, {"camera_profile": "neutral_slr", "contrast": 1.0})
    developed = FilmPipeline.from_stock("liminal_640t").render(
        image,
        {"temperature": 3200, "contrast": 1.0, "grain_intensity": 0},
        stages={
            "camera": False,
            "grain": False,
            "halation": False,
            "light_trails": False,
            "bloom": False,
            "print": False,
            "scanner": False,
        },
    )
    assert not np.allclose(projection, developed)


def test_projected_preview_respects_camera_stage_toggle():
    image = np.array([[[1.4, 0.4, 0.1]]], dtype=np.float32)
    settings = {"camera_profile": "compact_ccd", "contrast": 1.0}
    without_camera = project_image(image, settings, camera_enabled=False)
    with_camera = project_image(image, settings, camera_enabled=True)
    assert not np.allclose(without_camera, with_camera)
