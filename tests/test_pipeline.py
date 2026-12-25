import numpy as np
import pytest

from core.halation import apply_bloom
from core.pipeline import FilmPipeline
from tests.synthetic import synthetic_chart


def test_stocks_render_distinct_finite_results():
    image = synthetic_chart()
    liminal = FilmPipeline.from_stock("liminal_640t").render(image, seed=8)
    impossible = FilmPipeline.from_stock("impossible_640t").render(image, seed=8)
    assert liminal.dtype == np.float32
    assert np.isfinite(liminal).all() and np.isfinite(impossible).all()
    assert np.mean(np.abs(liminal - impossible)) > 1e-3


def test_camera_and_film_stages_can_be_disabled_independently():
    image = synthetic_chart(32, 48)
    pipeline = FilmPipeline.from_stock("liminal_640t")
    camera_off = pipeline.render(image, stages={"camera": False}, seed=2)
    camera_on = pipeline.render(image, stages={"camera": True}, seed=2, settings={"vignetting": 0.8})
    film_off = pipeline.render(image, stages={"film": False}, seed=2)
    film_on = pipeline.render(image, stages={"film": True}, seed=2)
    assert not np.allclose(camera_off, camera_on)
    assert not np.allclose(film_off, film_on)


def test_highlight_shadow_output_is_finite_and_ordered():
    image = np.zeros((16, 16, 3), dtype=np.float32)
    image[:, 8:] = 4.0
    output = FilmPipeline.from_stock("liminal_640t").render(image, seed=1)
    assert np.isfinite(output).all()
    assert output[:, 8:].mean() > output[:, :8].mean()


def test_default_render_adds_independent_bloom_to_scanned_highlights():
    image = synthetic_chart(48, 64)
    pipeline = FilmPipeline.from_stock("liminal_640t")
    default = pipeline.render(image, seed=2)
    without_bloom = pipeline.render(image, stages={"bloom": False}, seed=2)
    assert np.max(default - without_bloom) > 1e-4


def test_bloom_knee_responds_to_positive_scan_highlights_below_one():
    image = np.full((31, 31, 3), 0.2, dtype=np.float32)
    image[15, 15] = 0.95
    output = apply_bloom(image, intensity=0.45, radius=0.8)
    assert output[15, 18, 0] > image[15, 18, 0]
    assert output[15, 18, 0] > output[15, 5, 0]


def test_white_balance_temperature_has_a_visible_warm_to_cool_range():
    image = np.full((32, 32, 3), 0.45, dtype=np.float32)
    pipeline = FilmPipeline.from_stock("liminal_640t")
    stages = {"camera": False, "grain": False, "halation": False, "bloom": False, "scanner": False}
    ratios = []
    for temperature in (2000, 3200, 7500):
        output = pipeline.render(image, {"temperature": temperature}, stages=stages, seed=5)
        means = output.mean(axis=(0, 1))
        ratios.append(float(means[0] / means[2]))
    assert ratios[0] < ratios[1] < ratios[2]
    assert ratios[2] / ratios[0] > 2.9


def test_tint_control_moves_between_green_and_magenta():
    image = np.full((32, 32, 3), 0.45, dtype=np.float32)
    pipeline = FilmPipeline.from_stock("liminal_640t")
    stages = {"camera": False, "grain": False, "halation": False, "bloom": False, "scanner": False}
    ratios = []
    for tint in (-2.0, 0.0, 2.0):
        output = pipeline.render(image, {"tint": tint}, stages=stages, seed=5)
        red, green, blue = output.mean(axis=(0, 1))
        ratios.append(float((red + blue) / (2.0 * green)))
    assert ratios[0] < ratios[1] < ratios[2]
    assert ratios[2] - ratios[0] > 0.75


def test_default_contrast_is_stronger_than_neutral():
    image = synthetic_chart(48, 64)
    pipeline = FilmPipeline.from_stock("liminal_640t")
    stages = {
        "camera": False,
        "grain": False,
        "halation": False,
        "bloom": False,
        "scanner": False,
    }
    default = pipeline.render(image, stages=stages, seed=2)
    neutral = pipeline.render(image, {"contrast": 1.0}, stages=stages, seed=2)
    luma = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    assert np.std(default @ luma) > np.std(neutral @ luma) * 1.3


def test_impossible_stock_keeps_distinct_blue_green_and_red_responses():
    image = np.array([[[1, 0, 0], [0, 1, 0], [0, 0, 1]]], dtype=np.float32)
    output = FilmPipeline.from_stock("impossible_640t").render(
        image,
        {"temperature": 3200, "tint": 0, "contrast": 1.0, "grain_intensity": 0},
        stages={"camera": False, "grain": False, "halation": False, "bloom": False, "scanner": False},
        seed=3,
    )[0]
    red, green, blue = output
    assert red[0] > red[1] > red[2]
    assert green[1] > green[2] > green[0]
    assert blue[2] > blue[1] > blue[0]
    assert blue[2] > 0.5


def test_impossible_mixed_blue_violet_palette_renders_blue_dominant():
    image = np.array(
        [[[0.35, 0.08, 0.8], [0.5, 0.08, 0.65], [0.55, 0.4, 0.8]]],
        dtype=np.float32,
    )
    output = FilmPipeline.from_stock("impossible_640t").render(
        image,
        {"temperature": 3200, "tint": 0, "contrast": 1.0, "grain_intensity": 0},
        stages={"camera": False, "grain": False, "halation": False, "bloom": False, "scanner": False},
        seed=3,
    )[0]
    blue_violet, violet, lavender = output
    assert blue_violet[2] > blue_violet[1] + 0.04
    assert violet[2] > violet[1] + 0.04
    assert lavender[2] > lavender[1] + 0.04


def test_halation_intensity_radius_and_default_stage_affect_normal_highlights():
    image = np.full((96, 96, 3), 0.45, dtype=np.float32)
    image[42:54, 42:54] = 1.0
    pipeline = FilmPipeline.from_stock("liminal_640t")
    stages = {"camera": False, "grain": False, "bloom": False, "scanner": False}
    settings = {"contrast": 1.0, "grain_intensity": 0, "bloom_intensity": 0}
    base = pipeline.render(
        image, {**settings, "halation_intensity": 0}, stages=stages, seed=3
    )
    default_radius = pipeline.render(
        image, {**settings, "halation_intensity": 1, "halation_radius": 1},
        stages=stages, seed=3,
    )
    stronger = pipeline.render(
        image, {**settings, "halation_intensity": 2, "halation_radius": 1},
        stages=stages, seed=3,
    )
    narrow = pipeline.render(
        image, {**settings, "halation_intensity": 1, "halation_radius": 0.5},
        stages=stages, seed=3,
    )
    wide = pipeline.render(
        image, {**settings, "halation_intensity": 1, "halation_radius": 2},
        stages=stages, seed=3,
    )
    default_delta = default_radius - base
    assert default_delta.max() > 0.02
    assert default_delta[48, 35].max() > 0.001
    assert (stronger - base).max() > default_delta.max() * 1.9
    assert (wide - base)[48, 35].max() > (narrow - base)[48, 35].max() * 2.0


def test_liminal_scanner_reduces_purple_cast_on_neutral_input():
    image = np.full((32, 32, 3), 0.4, dtype=np.float32)
    output = FilmPipeline.from_stock("liminal_640t").render(
        image,
        {"temperature": 3200, "tint": 0, "contrast": 1.0, "grain_intensity": 0},
        stages={"camera": False, "grain": False, "halation": False, "bloom": False},
        seed=3,
    )
    red, green, blue = output.mean(axis=(0, 1))
    assert blue < red
    assert green > red * 0.94


def test_print_and_scanner_stages_have_effect():
    image = synthetic_chart(20, 32)
    pipeline = FilmPipeline.from_stock("liminal_640t")
    baseline = pipeline.render(image, stages={"print": False, "scanner": False}, seed=5)
    printed = pipeline.render(image, stages={"print": True, "scanner": False}, seed=5)
    scanned = pipeline.render(
        image,
        {"scanner_response": 1.2, "scanner_color": 0.5},
        stages={"print": False, "scanner": True},
        seed=5,
    )
    assert not np.allclose(baseline, printed)
    assert not np.allclose(baseline, scanned)


def test_rejects_non_rgb_and_nonfinite_data():
    pipeline = FilmPipeline.from_stock("liminal_640t")
    with pytest.raises(ValueError):
        pipeline.render(np.zeros((4, 4), dtype=np.float32))
    bad = np.zeros((4, 4, 3), dtype=np.float32)
    bad[0, 0, 0] = np.nan
    with pytest.raises(ValueError):
        pipeline.render(bad)


def test_tiled_render_matches_full_frame_at_effect_boundaries():
    image = synthetic_chart(160, 190)
    pipeline = FilmPipeline.from_stock("liminal_640t")
    settings = {
        "grain_intensity": 0.8,
        "grain_size": 1.0,
        "halation_radius": 1.0,
        "vignetting": 0.2,
        "chromatic_aberration": 0.1,
    }
    full = pipeline.render(image, settings, seed=17)
    tiled = pipeline.render_tiled(image, settings, seed=17, tile_size=64)
    np.testing.assert_allclose(tiled, full, atol=2e-5, rtol=2e-5)
