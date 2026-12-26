"""Fast display projection without film, grain, halation, or scanner simulation."""

from __future__ import annotations

import numpy as np

from .camera_model import apply_camera

REFERENCE_TEMPERATURE = 3200.0


def project_image(image: np.ndarray, settings: dict, camera_enabled: bool = True) -> np.ndarray:
    source = np.asarray(image, dtype=np.float32)
    if source.ndim != 3 or source.shape[-1] != 3:
        raise ValueError("Expected an HxWx3 linear RGB image.")
    if not np.isfinite(source).all():
        raise ValueError("Input image contains NaN or infinite values.")
    result = np.maximum(source, 0.0)
    if camera_enabled:
        result = apply_camera(result, settings)
    exposure = float(settings.get("exposure_ev", 0.0)) + float(settings.get("brightness", 0.0))
    result = result * (2.0 ** float(np.clip(exposure, -10.0, 4.0)))

    temperature = float(np.clip(settings.get("temperature", REFERENCE_TEMPERATURE), 2000, 7500))
    temperature_range = 4300.0 if temperature >= REFERENCE_TEMPERATURE else 1200.0
    temperature_stops = ((temperature - REFERENCE_TEMPERATURE) / temperature_range) * 0.45
    tint_stops = float(np.clip(settings.get("tint", 0.0), -2.0, 2.0)) * 0.18
    result = result * np.array(
        [
            2.0 ** (temperature_stops + tint_stops * 0.5),
            2.0 ** -tint_stops,
            2.0 ** (-temperature_stops + tint_stops * 0.5),
        ],
        dtype=np.float32,
    )
    contrast = float(settings.get("contrast", 1.0))
    result = np.maximum((result - 0.18) * contrast + 0.18, 0.0)
    saturation = float(settings.get("saturation", 1.0))
    luma = np.einsum("...c,c->...", result, [0.2126, 0.7152, 0.0722])
    return np.maximum(luma[..., None] + (result - luma[..., None]) * saturation, 0.0).astype(
        np.float32, copy=False
    )
