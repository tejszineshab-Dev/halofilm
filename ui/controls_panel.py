from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGroupBox,
    QLabel,
    QSlider,
    QVBoxLayout,
    QWidget,
    QHBoxLayout,
)
from PySide6.QtCore import Qt


CONTROL_GROUPS = [
    ("Exposure & Color", [
        ("Exposure compensation", "exposure_ev", -4, 4, 0, 0.05, 100, "Exposure before film response, in stops."),
        ("Brightness", "brightness", -2, 2, 0, 0.05, 100, "Linear-light exposure adjustment, in stops."),
        ("White balance", "temperature", 2000, 7500, 3200, 100, 1, "White-balance color temperature applied to the scanned image."),
        ("Tint", "tint", -2, 2, 0, 0.05, 100, "Green-to-magenta balance adjustment."),
        ("Contrast", "contrast", 0.5, 1.8, 1.35, 0.05, 100, "Positive-scan contrast after development."),
        ("Saturation", "saturation", 0, 1.8, 1, 0.05, 100, "Colorfulness of the scanned positive."),
    ]),
    ("Film Response", [
        ("Film strength", "film_strength", 0, 1.5, 1, 0.05, 100, "Emulsion sensitivity multiplier."),
        ("Highlight roll-off", "highlight_rolloff", 0.4, 2, 1, 0.05, 100, "Scales each layer's density shoulder."),
        ("Shadow density", "shadow_density", 0, 2, 0, 0.05, 100, "Adds subtle low-exposure density shaping."),
        ("Film density", "film_density", 0.5, 1.6, 1, 0.05, 100, "Scales developed dye density."),
    ]),
    ("Optical Effects", [
        ("Halation intensity", "halation_intensity", 0, 5, 1, 0.05, 100, "Strength of film-exposure-driven internal light scatter."),
        ("Halation radius", "halation_radius", 0.1, 5, 1, 0.05, 100, "Spatial scale of multiscale film halation."),
        ("Halation threshold", "halation_threshold", 0, 1.5, 0.42, 0.01, 100, "Per-layer exposure cutoff; lower values include weaker highlights for more aggressive halation."),
        ("Bloom / diffusion", "bloom_intensity", 0, 1, 0.45, 0.02, 100, "Independent soft highlight bloom."),
        ("Grain intensity", "grain_intensity", 0, 2, 0.18, 0.05, 100, "Layer-specific stochastic density variation."),
        ("Grain size", "grain_size", 0.4, 2, 0.5, 0.05, 100, "Spatial scale of correlated grain."),
    ]),
    ("Optical Light Trails", [
        ("Trail threshold", "light_trails_threshold", 0, 2, 0.9, 0.05, 100, "Peak brightness cutoff; lower values pick up weaker point lights."),
        ("Trail strength", "light_trails_strength", 0, 5, 1, 0.05, 100, "Brightness of directional streaks from selected light sources."),
        ("Trail length (px)", "light_trails_length", 1, 240, 60, 1, 1, "Maximum streak length; individual sources may be shorter when variation is enabled."),
        ("Length randomness", "light_trails_length_randomness", 0, 1, 0.25, 0.05, 100, "Seeded per-source variation from zero to the selected maximum length."),
        ("Trail rays", "light_trails_rays", 2, 8, 4, 1, 1, "Number of directional streaks emitted by each selected source."),
        ("Trail angle", "light_trails_angle", 0, 180, 45, 1, 1, "Rotation of the repeated ray pattern in degrees."),
    ]),
    ("Camera & Lens", [
        ("Lens softness", "lens_softness", 0, 1, 0, 0.02, 100, "Subtle pre-emulsion optical blur."),
        ("Vignetting", "vignetting", 0, 0.8, 0.12, 0.02, 100, "Radial lens falloff before film exposure."),
        ("Optical diffusion", "optical_diffusion", 0, 1, 0, 0.02, 100, "Lens-stage light scatter, separate from halation."),
        ("Chromatic aberration", "chromatic_aberration", 0, 1, 0, 0.02, 100, "Subtle radial red/blue channel displacement."),
    ]),
    ("Print & Scanner", [
        ("Print stock", "paper_stock", "Kodak Endura inspired", "Kodak Endura inspired", "Select an approximate photographic paper response."),
        ("Print contrast", "print_contrast", 0.5, 1.8, 1, 0.05, 100, "Paper characteristic response."),
        ("Scanner response", "scanner_response", 0.6, 1.6, 1, 0.05, 100, "Scanner tonal gamma."),
        ("Scanner color", "scanner_color", -2, 2, 0, 0.05, 100, "Subtle red/cyan scanner balance."),
    ]),
    ("Impossible 640T — Spectral", [
        ("Inversion strength", "inversion_strength", 0, 1, 1, 0.01, 100, "Blend between normal and reversed wavelength coordinates."),
        ("Spectral response", "spectral_response", -80, 80, 0, 2, 1, "Shift all smooth sensitivity curves in nanometers."),
        ("Layer sensitivity", "layer_sensitivity", 0.5, 1.5, 1, 0.05, 100, "Overall emulsion-layer exposure multiplier."),
    ]),
]

STAGE_NAMES = [
    ("camera", "Camera / optics"),
    ("film", "Emulsion & development"),
    ("grain", "Grain formation"),
    ("halation", "Film halation"),
    ("light_trails", "Optical light trails"),
    ("bloom", "Optical bloom"),
    ("print", "Photographic print"),
    ("scanner", "Scanner"),
]


class ControlsPanel(QWidget):
    settingsChanged = Signal(dict)
    stagesChanged = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.values = {}
        self.sliders = {}
        self.stage_checks = {}
        self.spectral_group = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 14)
        layout.setSpacing(10)

        stage_group = QGroupBox("PROCESSING STAGES")
        stage_layout = QVBoxLayout(stage_group)
        for key, title in STAGE_NAMES:
            check = QCheckBox(title)
            check.setChecked(key not in {"print", "light_trails"})
            check.toggled.connect(self._emit_stages)
            self.stage_checks[key] = check
            stage_layout.addWidget(check)
        layout.addWidget(stage_group)

        for title, controls in CONTROL_GROUPS:
            group = QGroupBox(title.upper())
            if title.startswith("Impossible"):
                self.spectral_group = group
            group_layout = QVBoxLayout(group)
            group_layout.setSpacing(6)
            for entry in controls:
                if entry[1] == "paper_stock":
                    label, key, initial, _default, tooltip = entry
                    row = QHBoxLayout()
                    caption = QLabel(label)
                    combo = QComboBox()
                    combo.addItems(["Kodak Endura inspired", "Neutral"])
                    combo.setCurrentText(initial)
                    combo.setToolTip(tooltip)
                    combo.currentTextChanged.connect(lambda value, k=key: self._set_value(k, value))
                    row.addWidget(caption)
                    row.addWidget(combo, 1)
                    group_layout.addLayout(row)
                    self.values[key] = initial
                    continue
                label, key, minimum, maximum, default, step, scale, tooltip = entry
                row = QHBoxLayout()
                caption = QLabel(label)
                spin = QDoubleSpinBox()
                spin.setRange(minimum, maximum)
                spin.setSingleStep(step)
                spin.setDecimals(0 if scale == 1 else 2)
                spin.setValue(default)
                slider = QSlider(Qt.Orientation.Horizontal)
                slider.setRange(int(minimum * scale), int(maximum * scale))
                slider.setSingleStep(max(1, int(step * scale)))
                slider.setPageStep(max(1, int(step * scale * 5)))
                slider.setValue(int(default * scale))
                spin.setToolTip(tooltip)
                slider.setToolTip(tooltip)
                spin.valueChanged.connect(lambda value, k=key, s=slider, f=scale: self._from_spin(k, value, s, f))
                slider.valueChanged.connect(lambda value, k=key, box=spin, f=scale: self._from_slider(k, value, box, f))
                self.sliders[key] = (slider, spin)
                self.values[key] = default
                row.addWidget(caption, 1)
                row.addWidget(spin)
                group_layout.addLayout(row)
                group_layout.addWidget(slider)
            layout.addWidget(group)
        layout.addStretch(1)

    def _from_spin(self, key, value, slider, scale):
        slider.blockSignals(True)
        slider.setValue(int(round(value * scale)))
        slider.blockSignals(False)
        self._set_value(key, value)

    def _from_slider(self, key, value, spin, scale):
        converted = value / scale
        spin.blockSignals(True)
        spin.setValue(converted)
        spin.blockSignals(False)
        self._set_value(key, converted)

    def _set_value(self, key, value):
        self.values[key] = value
        self.settingsChanged.emit(dict(self.values))

    def _emit_stages(self):
        self.stagesChanged.emit({key: check.isChecked() for key, check in self.stage_checks.items()})

    def settings(self):
        return dict(self.values)

    def stages(self):
        return {key: check.isChecked() for key, check in self.stage_checks.items()}

    def set_stock(self, stock: str):
        if self.spectral_group is not None:
            self.spectral_group.setEnabled(stock == "impossible_640t")

    def set_values(self, settings: dict, stages: dict | None = None):
        self.values.update(settings)
        for key, value in settings.items():
            if key == "paper_stock":
                for group in self.findChildren(QComboBox):
                    if group.findText(value) >= 0:
                        group.setCurrentText(value)
                        break
                continue
            if key not in self.sliders:
                continue
            slider, spin = self.sliders[key]
            scale = 1 if key in {
                "temperature",
                "spectral_response",
                "light_trails_length",
                "light_trails_rays",
                "light_trails_angle",
            } else 100
            slider.blockSignals(True)
            spin.blockSignals(True)
            slider.setValue(int(round(value * scale)))
            spin.setValue(value)
            self.values[key] = spin.value()
            slider.blockSignals(False)
            spin.blockSignals(False)
        if stages is not None:
            for key, value in stages.items():
                if key in self.stage_checks:
                    self.stage_checks[key].setChecked(bool(value))
            if "light_trails" not in stages:
                self.stage_checks["light_trails"].setChecked(False)

    def reset_defaults(self, defaults: dict):
        self.set_values(defaults)
