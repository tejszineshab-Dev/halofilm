"""Illustrative capture-response profiles applied before film exposure."""

from __future__ import annotations

CAMERA_PROFILES = {
    "neutral_slr": {
        "name": "Neutral SLR",
        "description": "Linear, neutral capture response used as a reference.",
        "matrix": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        "highlight_compression": 0.0,
    },
    "compact_ccd": {
        "name": "Compact CCD",
        "description": "Slightly stronger channel separation and restrained highlight compression.",
        "matrix": [
            [1.035, -0.015, -0.020],
            [-0.020, 1.035, -0.015],
            [-0.020, -0.015, 1.035],
        ],
        "highlight_compression": 0.08,
    },
    "cine_digital": {
        "name": "Cine Digital",
        "description": "Gentler channel crossover with extra linear highlight headroom.",
        "matrix": [
            [1.025, -0.015, -0.005],
            [-0.010, 1.020, -0.010],
            [-0.005, -0.015, 1.025],
        ],
        "highlight_compression": 0.04,
    },
}

CAMERA_PROFILE_LABELS = {
    key: f"{profile['name']} — {profile['description']}"
    for key, profile in CAMERA_PROFILES.items()
}
