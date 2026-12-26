import json
from pathlib import Path
import pytest

from core.pipeline import load_profile
from core.presets import load_preset, save_preset


def test_built_in_profiles_are_independent_spectral_stocks():
    liminal = load_profile("liminal_640t")
    impossible = load_profile("impossible_640t")
    assert liminal["inversion_strength"] == 0.0
    assert impossible["inversion_strength"] == 1.0
    assert liminal["layers"] != impossible["layers"]
    assert "not measured" in liminal["description"]


def test_custom_preset_round_trip(tmp_path):
    path = tmp_path / "mine.json"
    preset = {
        "name": "Mine",
        "stock": "impossible_640t",
        "settings": {"grain_intensity": 0.4},
        "stages": {"film": True, "light_trails": True},
    }
    save_preset(path, preset)
    assert load_preset(path) == preset
    assert json.loads(path.read_text(encoding="utf-8"))["name"] == "Mine"


def test_invalid_custom_preset_is_rejected(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text(
        json.dumps({"stock": "../../bad", "settings": {}, "stages": {}}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unknown film stock"):
        load_preset(path)


def test_default_preset_starts_with_stronger_contrast_and_less_grain():
    path = Path(__file__).resolve().parents[1] / "presets" / "default.json"
    preset = load_preset(path)
    settings = preset["settings"]
    assert settings["contrast"] > 1.3
    assert settings["grain_intensity"] <= 0.18
    assert settings["grain_size"] <= 0.5
    assert preset["stages"]["light_trails"] is False


def test_camera_profile_is_preserved_and_validated_in_presets(tmp_path):
    path = tmp_path / "camera.json"
    preset = {
        "stock": "liminal_640t",
        "settings": {"camera_profile": "cine_digital"},
        "stages": {"camera": True},
    }
    save_preset(path, preset)
    assert load_preset(path) == preset

    preset["settings"]["camera_profile"] = "unmeasured-camera"
    save_preset(path, preset)
    with pytest.raises(ValueError, match="unknown camera profile"):
        load_preset(path)
