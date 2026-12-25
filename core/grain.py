"""Deterministic, layer-specific correlated density-grain approximation."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter


def add_grain(
    density: np.ndarray,
    profile: dict,
    intensity: float = 1.0,
    size: float = 1.0,
    seed: int = 640,
) -> np.ndarray:
    if intensity <= 0:
        return density.copy()
    result = density.copy()
    height, width = density.shape[:2]
    for layer_index, layer in enumerate(profile["layers"]):
        layer_seed = (int(seed) + 104729 * (layer_index + 1)) % (2**32)
        rng = np.random.default_rng(layer_seed)
        noise = gaussian_filter(
            rng.normal(0.0, 1.0, (height, width)).astype(np.float32),
            sigma=max(0.35, float(layer.get("grain_size", 1.0)) * max(size, 0.05)),
            mode="reflect",
        )
        noise /= max(float(noise.std()), 1e-6)
        developed = density[..., layer_index]
        visibility = np.exp(-((developed - float(layer.get("grain_midpoint", 0.8))) / 1.25) ** 2)
        result[..., layer_index] = (
            developed + noise * visibility * float(layer.get("grain_amplitude", 0.035)) * intensity
        )
    return np.maximum(result, 0.0)
