"""Approximate RGB spectral upsampling and configurable wavelength remapping.

The three broad, non-negative basis functions are a low-dimensional estimate,
not a unique recovery of scene spectra. Their parameters are profile-configurable.
"""

from __future__ import annotations

import numpy as np


class SpectralModel:
    def __init__(self, config: dict):
        spectral = config["spectral"]
        self.wavelengths = np.linspace(
            float(spectral.get("lambda_min_nm", 380)),
            float(spectral.get("lambda_max_nm", 780)),
            int(spectral.get("bands", 41)),
            dtype=np.float32,
        )
        self.lambda_min = float(self.wavelengths[0])
        self.lambda_max = float(self.wavelengths[-1])
        basis = spectral.get("rgb_basis", {})
        centers = basis.get("centers_nm", [610, 545, 455])
        widths = basis.get("widths_nm", [58, 48, 42])
        self.basis = np.stack(
            [
                np.exp(-0.5 * ((self.wavelengths - center) / width) ** 2)
                for center, width in zip(centers, widths)
            ],
            axis=0,
        ).astype(np.float32)
        self.basis /= np.maximum(self.basis.max(axis=1, keepdims=True), 1e-8)

    def wavelength_map(self, strength: float = 0.0) -> np.ndarray:
        """Blend the physical coordinate toward lambda_min+lambda_max-lambda."""
        strength = float(np.clip(strength, 0.0, 1.0))
        normal = self.wavelengths
        reversed_wave = self.lambda_min + self.lambda_max - normal
        return (normal * (1.0 - strength) + reversed_wave * strength).astype(np.float32)

    def reconstruct(self, linear_rgb: np.ndarray) -> np.ndarray:
        """Upsample RGB amplitudes with broad Gaussian red/green/blue basis curves."""
        rgb = np.maximum(np.asarray(linear_rgb, dtype=np.float32), 0.0)
        return np.einsum("...c,cl->...l", rgb, self.basis, optimize=True)

    def layer_exposure(
        self,
        spectrum: np.ndarray,
        layer_curves: list[dict],
        inversion_strength: float = 0.0,
        illuminant: np.ndarray | None = None,
    ) -> np.ndarray:
        mapped = self.wavelength_map(inversion_strength)
        exposures = []
        for layer in layer_curves:
            center = float(layer["sensitivity_center_nm"])
            width = float(layer["sensitivity_width_nm"])
            sensitivity = np.exp(-0.5 * ((mapped - center) / width) ** 2)
            if illuminant is not None:
                sensitivity = sensitivity * illuminant
            sensitivity /= max(float(sensitivity.sum()), 1e-8)
            exposures.append(np.einsum("...l,l->...", spectrum, sensitivity, optimize=True))
        return np.stack(exposures, axis=-1).astype(np.float32)
