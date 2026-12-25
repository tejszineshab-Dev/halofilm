"""Sparse directional streaks from isolated bright point sources."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import find_objects, label, maximum_filter, uniform_filter


_MAX_SOURCES = 512
_MAX_LENGTH = 240.0


def apply_light_trails(
    image: np.ndarray,
    settings: dict,
    seed: int = 640,
    origin: tuple[int, int] = (0, 0),
) -> np.ndarray:
    strength = float(np.clip(settings.get("light_trails_strength", 1.0), 0.0, 5.0))
    length = float(np.clip(settings.get("light_trails_length", 60.0), 0.0, _MAX_LENGTH))
    if strength <= 0.0 or length <= 0.0:
        return image

    source = np.asarray(image, dtype=np.float32)
    peak = np.max(np.maximum(source, 0.0), axis=-1)
    threshold = max(0.0, float(settings.get("light_trails_threshold", 0.9)))
    if float(peak.max()) <= threshold:
        return image

    local_max = maximum_filter(peak, size=3, mode="reflect")
    local_mean = uniform_filter(peak, size=15, mode="reflect")
    candidates = (
        (peak > threshold)
        & (peak >= local_max - 1e-6)
        & (peak - local_mean >= 0.08)
    )
    regions, count = label(candidates, structure=np.ones((3, 3), dtype=np.uint8))
    if count == 0:
        return image

    sources = []
    for region_id, region in enumerate(find_objects(regions), start=1):
        if region is None:
            continue
        plateau = regions[region] == region_id
        if int(plateau.sum()) > 64:
            continue
        region_peak = peak[region]
        peak_value = float(region_peak[plateau].max())
        peak_positions = np.argwhere(plateau & (region_peak >= peak_value - 1e-6))
        center = peak_positions.mean(axis=0)
        selected = peak_positions[
            np.argmin(np.sum((peak_positions - center) ** 2, axis=1))
        ]
        y = int(region[0].start + selected[0])
        x = int(region[1].start + selected[1])
        sources.append((peak_value, y, x))

    if not sources:
        return image
    sources.sort(key=lambda item: (-item[0], item[1], item[2]))
    sources = sources[:_MAX_SOURCES]

    rays = int(np.clip(round(float(settings.get("light_trails_rays", 4))), 2, 8))
    angle = np.deg2rad(float(settings.get("light_trails_angle", 45.0)))
    variation = float(np.clip(settings.get("light_trails_length_randomness", 0.25), 0.0, 1.0))
    origin_y, origin_x = origin
    height, width = peak.shape
    trails = np.zeros_like(source, dtype=np.float32)

    for peak_value, y, x in sources:
        coordinate_seed = (
            int(seed)
            ^ ((int(origin_y) + y + 1) * 0x9E3779B1)
            ^ ((int(origin_x) + x + 1) * 0x85EBCA77)
        ) & 0xFFFFFFFF
        random = np.random.default_rng(coordinate_seed)
        source_length = length * float(random.uniform(1.0 - variation, 1.0))
        if source_length <= 0.0:
            continue

        source_color = np.maximum(source[y, x], 0.0)
        source_energy = (peak_value - threshold) / max(peak_value, 1e-8)
        steps = np.arange(0.5, source_length, 0.5, dtype=np.float32)
        if not len(steps):
            continue
        fade = np.square(np.maximum(1.0 - steps / source_length, 0.0))
        line_color = (
            source_color[None, :]
            * (source_energy * strength * 0.25 * fade * 0.5)[:, None]
        )

        for ray in range(rays):
            ray_angle = angle + 2.0 * np.pi * ray / rays
            x_float = x + np.cos(ray_angle) * steps
            y_float = y + np.sin(ray_angle) * steps
            x_floor, y_floor = np.floor(x_float).astype(np.int32), np.floor(y_float).astype(np.int32)
            x_fraction, y_fraction = x_float - x_floor, y_float - y_floor
            for dx, x_weight in ((0, 1.0 - x_fraction), (1, x_fraction)):
                for dy, y_weight in ((0, 1.0 - y_fraction), (1, y_fraction)):
                    sample_x, sample_y = x_floor + dx, y_floor + dy
                    weights = x_weight * y_weight
                    valid = (
                        (sample_x >= 0)
                        & (sample_x < width)
                        & (sample_y >= 0)
                        & (sample_y < height)
                        & (weights > 0.0)
                    )
                    np.add.at(
                        trails,
                        (sample_y[valid], sample_x[valid]),
                        line_color[valid] * weights[valid, None],
                    )

    return np.maximum(source + trails, 0.0)
