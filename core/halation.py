"""Spatial halation and independent broad bloom/scattering."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter


def apply_halation(
    image: np.ndarray,
    exposures: np.ndarray,
    profile: dict,
    intensity: float = 1.0,
    radius: float = 1.0,
    layer_rgb_weights: np.ndarray | None = None,
    threshold: float | None = None,
) -> np.ndarray:
    if intensity <= 0:
        return image
    threshold = max(
        0.0,
        float(profile.get("halation_threshold", 1.8) if threshold is None else threshold),
    )
    layer_highlights = np.maximum(exposures - threshold, 0.0)
    if layer_rgb_weights is None:
        layer_rgb_weights = np.asarray(profile.get("halation_layer_rgb", np.eye(3)), dtype=np.float32)
    spectral_color = np.einsum("...l,lc->...c", layer_highlights, layer_rgb_weights, optimize=True)
    bloom = np.zeros_like(image, dtype=np.float32)
    for sigma, weight in ((1.2, 0.55), (3.5, 0.30), (8.0, 0.15)):
        scattered = gaussian_filter(
            spectral_color, sigma=(max(0.5, sigma * radius),) * 2 + (0,), mode="reflect"
        )
        bloom += scattered * weight
    strength = float(profile.get("halation_strength", 0.2))
    return np.maximum(image + bloom * (intensity * strength), 0.0)


def apply_bloom(image: np.ndarray, intensity: float = 0.0, radius: float = 1.0) -> np.ndarray:
    if intensity <= 0:
        return image
    highlights = np.maximum(np.max(image, axis=-1) - 0.9, 0.0)
    scatter = gaussian_filter(highlights, sigma=max(0.5, 5.0 * radius), mode="reflect")
    return np.maximum(image + scatter[..., None] * intensity, 0.0)
