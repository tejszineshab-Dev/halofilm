import numpy as np

from core.grain import add_grain
from core.pipeline import load_profile


def test_grain_is_deterministic_for_same_seed():
    density = np.full((32, 48, 3), 0.7, dtype=np.float32)
    profile = load_profile("liminal_640t")
    first = add_grain(density, profile, seed=123)
    second = add_grain(density, profile, seed=123)
    np.testing.assert_array_equal(first, second)


def test_different_seeds_produce_different_grain():
    density = np.full((32, 48, 3), 0.7, dtype=np.float32)
    profile = load_profile("liminal_640t")
    first = add_grain(density, profile, seed=123)
    second = add_grain(density, profile, seed=456)
    assert not np.array_equal(first, second)
