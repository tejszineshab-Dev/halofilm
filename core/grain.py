"""Deterministic, layer-specific correlated density-grain approximation."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter


def _coordinate_noise(height: int, width: int, seed: int, origin: tuple[int, int]) -> np.ndarray:
    origin_y, origin_x = origin
    y = np.arange(origin_y, origin_y + height, dtype=np.uint64)[:, None]
    x = np.arange(origin_x, origin_x + width, dtype=np.uint64)[None, :]

    def mix(value):
        value = value + np.uint64(0x9E3779B97F4A7C15)
        value = (value ^ (value >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        value = (value ^ (value >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return value ^ (value >> np.uint64(31))

    coordinates = (
        x * np.uint64(0xD6E8FEB86659FD93)
    ) ^ (y * np.uint64(0xA5A3564E27F8862B))
    coordinates ^= np.uint64(seed)
    first = mix(coordinates)
    second = mix(coordinates ^ np.uint64(0xDB4F0B9175AE2165))
    uniform_a = ((first >> np.uint64(11)).astype(np.float64) + 0.5) / (2**53)
    uniform_b = ((second >> np.uint64(11)).astype(np.float64) + 0.5) / (2**53)
    noise = np.sqrt(-2.0 * np.log(uniform_a)) * np.cos(2.0 * np.pi * uniform_b)
    return noise.astype(np.float32)


def add_grain(
    density: np.ndarray,
    profile: dict,
    intensity: float = 1.0,
    size: float = 1.0,
    seed: int = 640,
    origin: tuple[int, int] = (0, 0),
) -> np.ndarray:
    if intensity <= 0:
        return density.copy()
    result = density.copy()
    height, width = density.shape[:2]
    for layer_index, layer in enumerate(profile["layers"]):
        layer_seed = (int(seed) + 104729 * (layer_index + 1)) % (2**32)
        sigma = max(0.35, float(layer.get("grain_size", 1.0)) * max(size, 0.05))
        noise = gaussian_filter(
            _coordinate_noise(height, width, layer_seed, origin),
            sigma=sigma,
            mode="reflect",
        )
        radius = int(4.0 * sigma + 0.5)
        coordinates = np.arange(-radius, radius + 1, dtype=np.float64)
        kernel = np.exp(-0.5 * (coordinates / sigma) ** 2)
        kernel /= kernel.sum()
        noise /= max(float(np.sum(kernel * kernel)), 1e-6)
        developed = density[..., layer_index]
        visibility = np.exp(-((developed - float(layer.get("grain_midpoint", 0.8))) / 1.25) ** 2)
        result[..., layer_index] = (
            developed + noise * visibility * float(layer.get("grain_amplitude", 0.035)) * intensity
        )
    return np.maximum(result, 0.0)
