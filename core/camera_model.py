"""Camera and lens-stage effects, separate from emulsion response."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

from .camera_profiles import CAMERA_PROFILES


def apply_camera(image: np.ndarray, settings: dict) -> np.ndarray:
    result = np.asarray(image, dtype=np.float32).copy()
    profile_key = settings.get("camera_profile", "neutral_slr")
    if profile_key not in CAMERA_PROFILES:
        raise ValueError(f"Unknown camera capture profile: {profile_key}")
    profile = CAMERA_PROFILES[profile_key]
    matrix = np.asarray(profile["matrix"], dtype=np.float32)
    if profile_key != "neutral_slr":
        result = np.maximum(np.einsum("...c,dc->...d", result, matrix, optimize=True), 0.0)
        compression = float(profile["highlight_compression"])
        if compression:
            highlights = np.maximum(result - 1.0, 0.0)
            result = np.minimum(result, 1.0) + highlights / (1.0 + compression * highlights)
    height, width = result.shape[:2]
    origin_y, origin_x = settings.get("_tile_origin", (0, 0))
    full_height, full_width = settings.get("_frame_shape", (height, width))
    softness = float(np.clip(settings.get("lens_softness", 0.0), 0.0, 1.0))
    if softness:
        blurred = gaussian_filter(result, sigma=(0.8, 0.8, 0), mode="reflect")
        result = result * (1.0 - softness) + blurred * softness
    diffusion = float(np.clip(settings.get("optical_diffusion", 0.0), 0.0, 1.0))
    if diffusion:
        scatter = gaussian_filter(
            result, sigma=(max(0.6, diffusion * 4.0),) * 2 + (0,), mode="reflect"
        )
        amount = diffusion * 0.22
        result = result * (1.0 - amount) + scatter * amount
    vignette = float(np.clip(settings.get("vignetting", 0.0), 0.0, 1.0))
    if vignette:
        y, x = np.mgrid[origin_y : origin_y + height, origin_x : origin_x + width]
        y = 2.0 * y / max(1, full_height - 1) - 1.0
        x = 2.0 * x / max(1, full_width - 1) - 1.0
        result *= np.clip(1.0 - vignette * (x * x + y * y) * 0.45, 0.45, 1.0)[..., None]
    aberration = float(np.clip(settings.get("chromatic_aberration", 0.0), 0.0, 1.0))
    if aberration:
        y, x = np.mgrid[origin_y : origin_y + height, origin_x : origin_x + width]
        dx, dy = x - (full_width - 1) / 2, y - (full_height - 1) / 2
        local_y, local_x = y - origin_y, x - origin_x
        scale = aberration * 0.0015
        result[..., 0] = map_coordinates(
            result[..., 0], np.array([local_y + dy * scale, local_x + dx * scale]), order=1, mode="reflect"
        )
        result[..., 2] = map_coordinates(
            result[..., 2], np.array([local_y - dy * scale, local_x - dx * scale]), order=1, mode="reflect"
        )
    return np.maximum(result, 0.0)
