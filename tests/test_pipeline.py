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
    assert ratios[2] - ratios[0] > 0.65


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


def test_impossible_stock_preserves_primary_hues_with_reversed_sensitivity():
    image = np.array([[[1, 0, 0], [0, 1, 0], [0, 0, 1]]], dtype=np.float32)
    output = FilmPipeline.from_stock("impossible_640t").render(
        image,
        {"temperature": 3200, "tint": 0, "contrast": 1.0, "grain_intensity": 0},
        stages={"camera": False, "grain": False, "halation": False, "bloom": False, "scanner": False},
        seed=3,
    )[0]
    red, green, blue = output
    assert red[0] > red[1] > red[2]
    assert green[1] > green[0] and green[1] > green[2]
    assert blue[2] > blue[1] > blue[0]
    assert min(np.ptp(red), np.ptp(green), np.ptp(blue)) > 0.08


def test_film_profiles_keep_warm_green_and_blue_cyan_scene_colors_distinct():
    colors = np.array(
        [[
            [0.8, 0.35, 0.08],
            [0.1, 0.65, 0.12],
            [0.1, 0.6, 0.75],
            [0.1, 0.2, 0.8],
        ]],
        dtype=np.float32,
    )
    stages = {
        "camera": False,
        "grain": False,
        "halation": False,
        "light_trails": False,
        "bloom": False,
        "print": False,
        "scanner": True,
    }
    outputs = {}
    for stock in ("liminal_640t", "impossible_640t"):
        settings = {
            "temperature": 3200,
            "tint": 0,
            "contrast": 1.35 if stock == "liminal_640t" else 1.0,
            "saturation": 1.0,
            "grain_intensity": 0,
        }
        outputs[stock] = FilmPipeline.from_stock(stock).render(
            colors, settings, stages=stages, seed=3
        )[0]
        warm, green, cyan, blue = outputs[stock]
        assert warm[0] > warm[2] + 0.2
        assert green[1] > green[0] and green[1] > green[2]
        assert cyan[1] > cyan[0] and cyan[2] > cyan[0]
        assert blue[2] > blue[0] + 0.15
        assert min(np.ptp(color) for color in outputs[stock]) > 0.08
        assert np.linalg.norm(warm - green) > 0.1
        assert np.linalg.norm(green - cyan) > 0.1
        assert np.linalg.norm(cyan - blue) > 0.08

    liminal_warmth = outputs["liminal_640t"][0, 0] - outputs["liminal_640t"][0, 2]
    impossible_warmth = outputs["impossible_640t"][0, 0] - outputs["impossible_640t"][0, 2]
    assert liminal_warmth > impossible_warmth + 0.08
    assert np.mean(np.abs(outputs["liminal_640t"] - outputs["impossible_640t"])) > 0.04


def test_stock_white_highlights_retain_linear_headroom():
    image = np.full((1, 1, 3), 0.8, dtype=np.float32)
    stages = {
        "camera": False,
        "grain": False,
        "halation": False,
        "light_trails": False,
        "bloom": False,
        "print": False,
    }
    liminal = FilmPipeline.from_stock("liminal_640t").render(
        image, {"contrast": 1.35, "grain_intensity": 0}, stages=stages, seed=3
    )
    impossible = FilmPipeline.from_stock("impossible_640t").render(
        image, {"contrast": 1.0, "grain_intensity": 0}, stages=stages, seed=3
    )
    assert np.max(liminal) < 1.0
    assert np.max(impossible) < 1.0


def test_impossible_night_scene_patches_retain_distinct_hues():
    colors = np.array(
        [[
            [0.25, 0.10, 0.06],
            [0.55, 0.25, 0.08],
            [0.08, 0.22, 0.55],
            [0.04, 0.35, 0.15],
            [0.10, 0.45, 1.0],
        ]],
        dtype=np.float32,
    )
    output = FilmPipeline.from_stock("impossible_640t").render(
        colors,
        {"temperature": 3200, "tint": 0, "contrast": 1.0, "grain_intensity": 0},
        stages={
            "camera": False,
            "grain": False,
            "halation": False,
            "bloom": False,
            "scanner": False,
        },
        seed=3,
    )[0]
    pairwise_distances = [
        np.linalg.norm(output[left] - output[right])
        for left in range(len(output))
        for right in range(left + 1, len(output))
    ]
    assert min(np.ptp(color) for color in output) > 0.06
    assert min(pairwise_distances) > 0.08


def test_impossible_halation_is_colored_spatial_and_independent_of_bloom():
    pipeline = FilmPipeline.from_stock("impossible_640t")
    image = np.zeros((81, 121, 3), dtype=np.float32)
    image[38:43, 28:33] = [0.2, 0.35, 1.0]
    image[38:43, 78:83] = [0.2, 0.7, 0.8]
    settings = {
        "temperature": 3200,
        "tint": 0,
        "contrast": 1.0,
        "grain_intensity": 0,
        "halation_intensity": 1.0,
        "halation_radius": 1.0,
        "bloom_intensity": 0.45,
        "bloom_radius": 0.8,
    }
    stages = {"camera": False, "grain": False, "scanner": False, "bloom": True}

    without_stage = pipeline.render(image, settings, stages={**stages, "halation": False}, seed=3)
    zero_intensity = pipeline.render(
        image, {**settings, "halation_intensity": 0}, stages={**stages, "halation": True}, seed=3
    )
    np.testing.assert_array_equal(zero_intensity, without_stage)

    base = pipeline.render(image, settings, stages={**stages, "halation": False, "bloom": False}, seed=3)
    deltas = {}
    for radius in (0.5, 1.0, 2.0):
        rendered = pipeline.render(
            image,
            {**settings, "halation_radius": radius},
            stages={**stages, "halation": True, "bloom": False},
            seed=3,
        )
        deltas[radius] = rendered - base

    near_source = deltas[1.0][40, 30]
    blue_halo = deltas[1.0][40, 35]
    cyan_halo = deltas[1.0][40, 85]
    assert blue_halo[2] > blue_halo[1] > blue_halo[0]
    assert cyan_halo[1] > cyan_halo[0] and cyan_halo[2] > cyan_halo[0]
    assert blue_halo[2] > 1e-3
    assert near_source[2] > blue_halo[2]
    assert deltas[2.0][40, 35, 2] > deltas[1.0][40, 35, 2]
    assert deltas[1.0][40, 35, 2] > deltas[0.5][40, 35, 2]

    threshold_deltas = {}
    for threshold in (0.4, 0.22, 0.05):
        rendered = pipeline.render(
            image,
            {**settings, "halation_threshold": threshold},
            stages={**stages, "halation": True, "bloom": False},
            seed=3,
        )
        threshold_deltas[threshold] = rendered - base
    assert threshold_deltas[0.05][40, 35, 2] > threshold_deltas[0.22][40, 35, 2]
    assert threshold_deltas[0.22][40, 35, 2] > threshold_deltas[0.4][40, 35, 2]

    stronger = pipeline.render(
        image,
        {**settings, "halation_intensity": 3.0},
        stages={**stages, "halation": True, "bloom": False},
        seed=3,
    )
    assert (stronger - base)[40, 35, 2] > blue_halo[2] * 2.9


def test_impossible_mixed_blue_violet_palette_retains_chromatic_separation():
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
    assert min(np.ptp(color) for color in output) > 0.06
    assert np.linalg.norm(blue_violet - violet) > 0.04
    assert np.linalg.norm(violet - lavender) > 0.04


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
