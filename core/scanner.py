"""Scanner tonal and color response."""

from __future__ import annotations

import numpy as np


def scan(image: np.ndarray, settings: dict, scanner: dict) -> np.ndarray:
    gamma = max(0.1, float(settings.get("scanner_response", scanner.get("gamma", 1.0))))
    contrast = float(scanner.get("contrast", 1.0))
    matrix = np.asarray(scanner.get("color_matrix", np.eye(3).tolist()), dtype=np.float32)
    result = np.maximum(image, 0.0) ** (1.0 / gamma)
    result = (result - 0.5) * contrast + 0.5
    result = np.einsum("...c,dc->...d", result, matrix, optimize=True)
    adjustment = float(settings.get("scanner_color", 0.0))
    result[..., 0] *= 1.0 + adjustment * 0.02
    result[..., 2] *= 1.0 - adjustment * 0.02
    return np.maximum(result, 0.0).astype(np.float32)
