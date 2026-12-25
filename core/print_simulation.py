"""Optional photographic paper response."""

from __future__ import annotations

import numpy as np


def apply_print(image: np.ndarray, settings: dict, paper: dict) -> np.ndarray:
    exposure = max(0.01, float(settings.get("print_exposure", 1.0)))
    contrast = float(settings.get("print_contrast", paper.get("contrast", 1.0)))
    exposed = np.maximum(image * exposure, 0.0)
    printable = np.clip(exposed, 0.0, 1.0) ** max(0.1, contrast)
    midpoint = float(paper.get("paper_midpoint", 0.8))
    printable = printable * (0.9 + 0.1 * np.clip(midpoint, 0.0, 1.0))
    matrix = np.asarray(paper.get("color_matrix", np.eye(3).tolist()), dtype=np.float32)
    return np.maximum(np.einsum("...c,dc->...d", printable, matrix, optimize=True), 0.0)
