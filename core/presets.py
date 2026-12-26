"""Persistence for user settings and custom preset JSON files."""

from __future__ import annotations

import json
import math
from pathlib import Path

from .camera_profiles import CAMERA_PROFILES

ALLOWED_STOCKS = {"liminal_640t", "impossible_640t"}
ALLOWED_STAGES = {
    "camera",
    "film",
    "grain",
    "halation",
    "light_trails",
    "bloom",
    "print",
    "scanner",
}
ALLOWED_PAPER_STOCKS = {"Kodak Endura inspired", "Neutral"}
ALLOWED_CAMERA_PROFILES = set(CAMERA_PROFILES)


def save_preset(path: str | Path, preset: dict) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as output:
        json.dump(preset, output, indent=2)


def load_preset(path: str | Path) -> dict:
    with Path(path).open("r", encoding="utf-8") as source:
        preset = json.load(source)
    if not isinstance(preset, dict) or not isinstance(preset.get("settings"), dict):
        raise ValueError(f"Invalid preset structure: {path}")
    if preset.get("stock", "liminal_640t") not in ALLOWED_STOCKS:
        raise ValueError(f"Preset references an unknown film stock: {path}")
    if not isinstance(preset.get("stages", {}), dict):
        raise ValueError(f"Invalid preset stage settings: {path}")
    if set(preset.get("stages", {})) - ALLOWED_STAGES:
        raise ValueError(f"Preset contains an unknown processing stage: {path}")
    if any(not isinstance(value, bool) for value in preset.get("stages", {}).values()):
        raise ValueError(f"Preset stage values must be boolean: {path}")
    for key, value in preset["settings"].items():
        if key == "paper_stock":
            if value not in ALLOWED_PAPER_STOCKS:
                raise ValueError(f"Preset contains an unknown paper stock: {path}")
        elif key == "camera_profile":
            if value not in ALLOWED_CAMERA_PROFILES:
                raise ValueError(f"Preset contains an unknown camera profile: {path}")
        elif not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"Preset setting '{key}' must be a finite number: {path}")
    return preset
