"""Three-layer emulsion exposure and smooth development-density response."""

from __future__ import annotations

import numpy as np


def development_curve(exposure: np.ndarray, toe: float, gamma: float, shoulder: float) -> np.ndarray:
    """Soft toe/shoulder response to log exposure, returning developed density."""
    log_exposure = np.log2(np.maximum(exposure, 1e-6))
    toe_response = np.logaddexp(0.0, (log_exposure - toe) * gamma) / gamma
    shoulder = max(float(shoulder), 1e-4)
    density = shoulder * (1.0 - np.exp(-toe_response / shoulder))
    return density.astype(np.float32)


def develop_layers(exposures: np.ndarray, profile: dict) -> np.ndarray:
    developed = []
    for index, layer in enumerate(profile["layers"]):
        base = development_curve(
            exposures[..., index],
            float(layer.get("toe", -2.0)),
            float(layer.get("gamma", 1.0)),
            float(layer.get("shoulder", 2.2)),
        )
        developed.append(base * float(layer.get("development", 1.0)))
    layers = np.stack(developed, axis=-1)
    crossover = np.asarray(
        profile.get("layer_crossover", np.eye(3).tolist()), dtype=np.float32
    )
    return np.maximum(np.einsum("...c,dc->...d", layers, crossover, optimize=True), 0.0)


def negative_transmission(density: np.ndarray, profile: dict) -> np.ndarray:
    """Convert dye density to a positive scan signal after negative inversion."""
    dye_matrix = np.asarray(profile["dye_density_matrix"], dtype=np.float32)
    base = np.asarray(profile.get("base_density_rgb", [0.08, 0.07, 0.06]), dtype=np.float32)
    rgb_density = np.einsum("...c,cr->...r", density, dye_matrix, optimize=True) + base
    transmission = np.exp(-np.maximum(rgb_density, 0.0))
    return np.maximum(1.0 - transmission, 0.0).astype(np.float32)
