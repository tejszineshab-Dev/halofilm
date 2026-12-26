"""Modular end-to-end camera, film, paper, and scanner renderer."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .camera_model import apply_camera
from .emulsion import develop_layers, negative_transmission
from .grain import add_grain
from .halation import apply_bloom, apply_halation
from .light_trails import apply_light_trails
from .print_simulation import apply_print
from .scanner import scan
from .spectral_model import SpectralModel

PROFILE_DIR = Path(__file__).resolve().parent.parent / "profiles"
REFERENCE_TEMPERATURE = 3200.0
DEFAULT_STAGES = {
    "camera": True,
    "film": True,
    "grain": True,
    "halation": True,
    "light_trails": False,
    "bloom": True,
    "print": False,
    "scanner": True,
}


def load_profile(name: str) -> dict:
    safe_name = Path(name).stem
    path = PROFILE_DIR / f"{safe_name}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Film profile not found: {name}")
    with path.open("r", encoding="utf-8") as profile_file:
        return json.load(profile_file)


class FilmPipeline:
    """Process linear float RGB arrays with HxWx3 layout."""

    def __init__(self, profile: dict):
        self.profile = profile
        self.spectral = SpectralModel(profile)

    @classmethod
    def from_stock(cls, stock: str) -> "FilmPipeline":
        return cls(load_profile(stock))

    def render(self, image, settings=None, stages=None, seed=640, progress=None):
        settings = dict(settings or {})
        enabled = {**DEFAULT_STAGES, **(stages or {})}
        source = np.asarray(image, dtype=np.float32)
        if source.ndim != 3 or source.shape[-1] != 3:
            raise ValueError("Expected an HxWx3 linear RGB image.")
        if not np.isfinite(source).all():
            raise ValueError("Input image contains NaN or infinite values.")
        result = np.maximum(source, 0.0).copy()
        if progress:
            progress(0.05)

        if enabled["camera"]:
            result = apply_camera(result, settings)
        result *= 2.0 ** float(np.clip(settings.get("exposure_ev", 0.0), -10.0, 10.0))
        temperature = float(np.clip(settings.get("temperature", REFERENCE_TEMPERATURE), 2000, 7500))
        if "brightness" in settings:
            result *= 2.0 ** float(np.clip(settings["brightness"], -4.0, 4.0))
        if progress:
            progress(0.18)

        if enabled["film"]:
            spectrum = self.spectral.reconstruct(result)
            illuminant = self._illuminant()
            inversion = 0.0
            if self.profile.get("name") == "Impossible 640T":
                inversion = float(
                    np.clip(
                        settings.get("inversion_strength", self.profile.get("inversion_strength", 0.0)),
                        0.0,
                        1.0,
                    )
                )
            layers = self.profile["layers"]
            response_shift = float(settings.get("spectral_response", 0.0))
            highlight_rolloff = float(settings.get("highlight_rolloff", 1.0))
            if response_shift or highlight_rolloff != 1.0:
                layers = [
                    {
                        **layer,
                        "sensitivity_center_nm": layer["sensitivity_center_nm"] + response_shift,
                        "shoulder": float(layer["shoulder"]) * highlight_rolloff,
                    }
                    for layer in layers
                ]
            layer_exposures = self.spectral.layer_exposure(
                spectrum, layers, inversion, illuminant
            )
            layer_exposures *= (
                float(np.clip(settings.get("film_strength", 1.0), 0.0, 1.5))
                * float(settings.get("layer_sensitivity", 1.0))
                * float(self.profile.get("sensitivity", 1.0))
            )
            if progress:
                progress(0.36)
            density = develop_layers(layer_exposures, self.profile)
            if enabled["grain"]:
                density = add_grain(
                    density,
                    self.profile,
                    float(settings.get("grain_intensity", 0.18)),
                    float(settings.get("grain_size", 0.5)),
                    seed,
                    tuple(settings.get("_tile_origin", (0, 0))),
                )
            density *= float(settings.get("film_density", 1.0))
            result = negative_transmission(density, self.profile)
            shadow_adjustment = float(settings.get("shadow_density", 0.0))
            if shadow_adjustment:
                shadow_mask = np.exp(-np.maximum(layer_exposures.mean(axis=-1), 0.0))
                result *= np.clip(1.0 - shadow_mask[..., None] * shadow_adjustment * 0.08, 0.5, 1.5)
            result = np.maximum((result - 0.5) * float(settings.get("contrast", 1.35)) + 0.5, 0.0)
            saturation = float(settings.get("saturation", 1.0))
            luma = np.einsum("...c,c->...", result, [0.2126, 0.7152, 0.0722])
            result = luma[..., None] + (result - luma[..., None]) * saturation
            layer_rgb_weights = self._halation_weights(layers, inversion, illuminant)
            if progress:
                progress(0.64)
        else:
            layer_exposures = np.repeat(result.mean(axis=-1, keepdims=True), 3, axis=-1)
            layer_rgb_weights = np.eye(3, dtype=np.float32)

        if enabled["light_trails"]:
            result = apply_light_trails(
                result,
                settings,
                seed,
                tuple(settings.get("_tile_origin", (0, 0))),
            )
        if enabled["halation"]:
            result = apply_halation(
                result,
                layer_exposures,
                self.profile,
                float(settings.get("halation_intensity", 1.0)),
                float(settings.get("halation_radius", 1.0)),
                layer_rgb_weights,
                threshold=settings.get("halation_threshold"),
            )
        if enabled["bloom"]:
            result = apply_bloom(
                result,
                float(settings.get("bloom_intensity", 0.45)),
                float(settings.get("bloom_radius", 0.8)),
            )
        if enabled["print"]:
            paper = self.profile.get("paper", {})
            if settings.get("paper_stock") == "Neutral":
                paper = {
                    "contrast": 1.0,
                    "paper_midpoint": 0.8,
                    "color_matrix": np.eye(3).tolist(),
                }
            result = apply_print(result, settings, paper)
        if enabled["scanner"]:
            result = scan(result, settings, self.profile.get("scanner", {}))
        temperature_range = 4300.0 if temperature >= REFERENCE_TEMPERATURE else 1200.0
        temperature_shift = (temperature - REFERENCE_TEMPERATURE) / temperature_range
        temperature_stops = temperature_shift * 0.45
        tint_stops = float(np.clip(settings.get("tint", 0.0), -2.0, 2.0)) * 0.18
        result *= np.array(
            [
                2.0 ** (temperature_stops + tint_stops * 0.5),
                2.0 ** -tint_stops,
                2.0 ** (-temperature_stops + tint_stops * 0.5),
            ],
            dtype=np.float32,
        )
        if progress:
            progress(1.0)
        if not np.isfinite(result).all():
            raise FloatingPointError("Film pipeline produced NaN or infinite pixel values.")
        return result.astype(np.float32)

    def render_tiled(
        self,
        image,
        settings=None,
        stages=None,
        seed=640,
        tile_size=1024,
        progress=None,
    ):
        """Render bounded working tiles with effect halos; retain one full output array."""
        source = np.asarray(image, dtype=np.float32)
        if source.ndim != 3 or source.shape[-1] != 3:
            raise ValueError("Expected an HxWx3 linear RGB image.")
        if not np.isfinite(source).all():
            raise ValueError("Input image contains NaN or infinite values.")
        if tile_size < 1:
            raise ValueError("tile_size must be positive.")
        height, width = source.shape[:2]
        if max(height, width) <= tile_size:
            return self.render(source, settings, stages, seed, progress)

        settings = dict(settings or {})
        enabled = {**DEFAULT_STAGES, **(stages or {})}
        trail_halo = (
            int(np.ceil(float(np.clip(settings.get("light_trails_length", 60.0), 0.0, 240.0))))
            + 8
            if enabled["light_trails"]
            else 0
        )
        halo = max(
            32,
            int(np.ceil(float(settings.get("halation_radius", 1.0)) * 32.0)),
            int(np.ceil(float(settings.get("bloom_radius", 1.0)) * 20.0)),
            trail_halo,
            int(np.ceil(float(settings.get("optical_diffusion", 0.0)) * 16.0)),
            int(np.ceil(float(settings.get("grain_size", 1.0)) * 12.0)),
        )
        output = np.empty_like(source, dtype=np.float32)
        tile_rows = (height + tile_size - 1) // tile_size
        tile_columns = (width + tile_size - 1) // tile_size
        tile_count = tile_rows * tile_columns
        tile_number = 0

        for y0 in range(0, height, tile_size):
            y1 = min(height, y0 + tile_size)
            for x0 in range(0, width, tile_size):
                x1 = min(width, x0 + tile_size)
                source_y0, source_y1 = max(0, y0 - halo), min(height, y1 + halo)
                source_x0, source_x1 = max(0, x0 - halo), min(width, x1 + halo)
                tile_settings = {
                    **settings,
                    "_tile_origin": (source_y0, source_x0),
                    "_frame_shape": (height, width),
                }

                def tile_progress(value, current=tile_number):
                    if progress:
                        progress((current + value) / tile_count)

                processed = self.render(
                    source[source_y0:source_y1, source_x0:source_x1],
                    tile_settings,
                    stages,
                    seed,
                    tile_progress,
                )
                crop_y0, crop_x0 = y0 - source_y0, x0 - source_x0
                output[y0:y1, x0:x1] = processed[
                    crop_y0 : crop_y0 + (y1 - y0),
                    crop_x0 : crop_x0 + (x1 - x0),
                ]
                tile_number += 1
        if not np.isfinite(output).all():
            raise FloatingPointError("Tiled film pipeline produced NaN or infinite pixel values.")
        return output

    def _illuminant(self) -> np.ndarray:
        relative = np.linspace(0.0, 1.0, len(self.spectral.wavelengths), dtype=np.float32)
        reference_bias = (5600.0 - REFERENCE_TEMPERATURE) / 3600.0
        curve = np.exp((relative - 0.5) * reference_bias * 1.2)
        stock_tungsten = float(self.profile.get("tungsten_balance", 0.0))
        return (curve * np.exp((relative - 0.5) * stock_tungsten)).astype(np.float32)

    def _halation_weights(self, layers: list[dict], inversion: float, illuminant: np.ndarray):
        mapped = self.spectral.wavelength_map(inversion)
        weights = []
        for layer in layers:
            sensitivity = np.exp(
                -0.5 * ((mapped - float(layer["sensitivity_center_nm"])) / float(layer["sensitivity_width_nm"])) ** 2
            ) * illuminant
            response = np.einsum("cl,l->c", self.spectral.basis, sensitivity, optimize=True)
            weights.append(response / max(float(response.sum()), 1e-8))
        return np.asarray(weights, dtype=np.float32)
