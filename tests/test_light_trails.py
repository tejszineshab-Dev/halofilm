import numpy as np

from core.pipeline import FilmPipeline


def _stages(light_trails):
    return {
        "camera": False,
        "film": False,
        "grain": False,
        "halation": False,
        "light_trails": light_trails,
        "bloom": False,
        "print": False,
        "scanner": False,
    }


def _settings(**overrides):
    return {
        "temperature": 3200,
        "tint": 0,
        "light_trails_threshold": 0.8,
        "light_trails_strength": 1.0,
        "light_trails_length": 80,
        "light_trails_length_randomness": 0.0,
        "light_trails_rays": 2,
        "light_trails_angle": 45,
        **overrides,
    }


def test_light_trails_are_off_by_default_and_stage_toggle_is_neutral():
    image = np.zeros((96, 96, 3), dtype=np.float32)
    image[48, 48] = [0.2, 0.5, 2.0]
    pipeline = FilmPipeline.from_stock("liminal_640t")
    default_stages = {
        key: value
        for key, value in _stages(False).items()
        if key != "light_trails"
    }
    default = pipeline.render(image, _settings(), stages=default_stages)
    disabled = pipeline.render(image, _settings(), stages=_stages(False))
    enabled = pipeline.render(image, _settings(), stages=_stages(True))

    np.testing.assert_array_equal(default, disabled)
    assert enabled[63, 63, 2] > disabled[63, 63, 2]
    assert enabled[0, 95, 2] == disabled[0, 95, 2]


def test_light_trail_threshold_strength_and_length_respond_monotonically():
    image = np.zeros((128, 128, 3), dtype=np.float32)
    image[40, 40] = [0.4, 0.7, 2.0]
    image[80, 40] = [0.2, 0.4, 1.2]
    pipeline = FilmPipeline.from_stock("liminal_640t")
    base = pipeline.render(image, _settings(), stages=_stages(False), seed=12)

    threshold_outputs = {
        threshold: pipeline.render(
            image,
            _settings(light_trails_threshold=threshold),
            stages=_stages(True),
            seed=12,
        )
        for threshold in (0.8, 1.8, 2.1)
    }
    at_twenty = (40 + 15, 40 + 15)
    assert threshold_outputs[0.8][at_twenty][2] > threshold_outputs[1.8][at_twenty][2]
    assert threshold_outputs[1.8][at_twenty][2] > threshold_outputs[2.1][at_twenty][2]
    weak_source_trail = (95, 55)
    assert threshold_outputs[0.8][weak_source_trail][2] > threshold_outputs[1.8][weak_source_trail][2]

    weaker = pipeline.render(
        image, _settings(light_trails_strength=0.5), stages=_stages(True), seed=12
    )
    stronger = pipeline.render(
        image, _settings(light_trails_strength=2.0), stages=_stages(True), seed=12
    )
    assert stronger[at_twenty][2] - base[at_twenty][2] > (
        weaker[at_twenty][2] - base[at_twenty][2]
    ) * 3.9

    short = pipeline.render(
        image,
        _settings(light_trails_length=20),
        stages=_stages(True),
        seed=12,
    )
    long = pipeline.render(
        image,
        _settings(light_trails_length=80),
        stages=_stages(True),
        seed=12,
    )
    beyond_short = (70, 70)
    assert short[beyond_short][2] == base[beyond_short][2]
    assert long[beyond_short][2] > base[beyond_short][2]


def test_light_trail_length_variation_is_seeded_and_tile_stable():
    image = np.zeros((192, 208, 3), dtype=np.float32)
    for y, x, color in (
        (29, 61, [0.2, 0.4, 2.0]),
        (62, 126, [0.5, 0.2, 1.8]),
        (126, 62, [0.2, 1.4, 1.5]),
        (129, 127, [1.8, 0.5, 0.2]),
    ):
        image[y, x] = color

    pipeline = FilmPipeline.from_stock("liminal_640t")
    settings = _settings(
        light_trails_length=52,
        light_trails_length_randomness=0.9,
    )
    stages = _stages(True)
    first = pipeline.render(image, settings, stages=stages, seed=77)
    same_seed = pipeline.render(image, settings, stages=stages, seed=77)
    other_seed = pipeline.render(image, settings, stages=stages, seed=78)
    np.testing.assert_array_equal(first, same_seed)
    assert not np.array_equal(first, other_seed)

    tiled_settings = {**settings}
    tiled_settings.pop("light_trails_length")
    default_length_full = pipeline.render(image, tiled_settings, stages=stages, seed=77)
    tiled = pipeline.render_tiled(image, tiled_settings, stages=stages, seed=77, tile_size=64)
    np.testing.assert_allclose(tiled, default_length_full, atol=1e-6, rtol=1e-6)
