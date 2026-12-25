import numpy as np

from core.pipeline import FilmPipeline, load_profile
from core.spectral_model import SpectralModel


def test_impossible_mapping_reverses_wavelength_order():
    model = SpectralModel(load_profile("impossible_640t"))
    mapped = model.wavelength_map(1.0)
    assert mapped[0] == model.lambda_max
    assert mapped[-1] == model.lambda_min
    assert np.all(np.diff(mapped) < 0)


def test_impossible_layer_centers_align_to_reversed_rgb_spectral_bands():
    profile = load_profile("impossible_640t")
    model = SpectralModel(profile)
    rgb_centers = np.array([610.0, 545.0, 455.0], dtype=np.float32)
    expected_centers = model.lambda_min + model.lambda_max - rgb_centers
    actual_centers = np.array(
        [layer["sensitivity_center_nm"] for layer in profile["layers"]],
        dtype=np.float32,
    )
    np.testing.assert_allclose(actual_centers, expected_centers)


def test_liminal_keeps_normal_wavelength_order():
    model = SpectralModel(load_profile("liminal_640t"))
    mapped = model.wavelength_map(0.0)
    assert np.all(np.diff(mapped) > 0)
    np.testing.assert_allclose(mapped, model.wavelengths)


def test_inversion_changes_emulsion_exposure_not_rgb_channels():
    profile = load_profile("impossible_640t")
    pipeline = FilmPipeline(profile)
    spectrum = pipeline.spectral.reconstruct(np.array([[[0.8, 0.15, 0.3]]], dtype=np.float32))
    normal = pipeline.spectral.layer_exposure(spectrum, profile["layers"], 0.0)
    reversed_response = pipeline.spectral.layer_exposure(spectrum, profile["layers"], 1.0)
    assert not np.allclose(normal, reversed_response)


def test_liminal_cannot_be_switched_to_impossible_mapping_by_settings():
    image = np.full((12, 12, 3), 0.35, dtype=np.float32)
    pipeline = FilmPipeline.from_stock("liminal_640t")
    normal = pipeline.render(image, seed=3)
    attempted_inversion = pipeline.render(image, {"inversion_strength": 1.0}, seed=3)
    np.testing.assert_array_equal(normal, attempted_inversion)
