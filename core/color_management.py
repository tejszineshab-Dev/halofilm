"""Color transfer helpers used to keep the pipeline in linear-light RGB."""

from __future__ import annotations

import numpy as np


def srgb_to_linear(image: np.ndarray) -> np.ndarray:
    """Decode normalized sRGB values without clipping extended highlights."""
    value = np.asarray(image, dtype=np.float32)
    return np.where(value <= 0.04045, value / 12.92, ((value + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(image: np.ndarray) -> np.ndarray:
    """Encode linear RGB for display or standard sRGB export."""
    value = np.maximum(np.asarray(image, dtype=np.float32), 0.0)
    return np.where(value <= 0.0031308, value * 12.92, 1.055 * value ** (1.0 / 2.4) - 0.055)
