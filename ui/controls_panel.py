from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.camera_profiles import CAMERA_PROFILE_LABELS


CONTROL_GROUPS = [
    ("Exposure & Color", "Develop", [
        ("Exposure compensation", "exposure_ev", -4, 4, 0, 0.05, 100, "Exposure before film response, in stops."),
        ("Brightness", "brightness", -2, 2, 0, 0.05, 100, "Linear-light exposure adjustment, in stops."),
        ("White balance", "temperature", 2000, 7500, 3200, 100, 1, "White-balance color temperature applied to the scanned image."),
        ("Tint", "tint", -2, 2, 0, 0.05, 100, "Green-to-magenta balance adjustment."),
        ("Contrast", "contrast", 0.5, 1.8, 1.35, 0.05, 100, "Positive-scan contrast after development."),
        ("Saturation", "saturation", 0, 1.8, 1, 0.05, 100, "Colorfulness of the scanned positive."),
    ]),
    ("Film Response", "Film", [
        ("Film strength", "film_strength", 0, 1.5, 1, 0.05, 100, "Emulsion sensitivity multiplier."),
        ("Highlight roll-off", "highlight_rolloff", 0.4, 2, 1, 0.05, 100, "Scales each layer's density shoulder."),
        ("Shadow density", "shadow_density", 0, 2, 0, 0.05, 100, "Adds subtle low-exposure density shaping."),
        ("Film density", "film_density", 0.5, 1.6, 1, 0.05, 100, "Scales developed dye density."),
    ]),
    ("Spectral Response", "Film", [
        ("Inversion strength", "inversion_strength", 0, 1, 1, 0.01, 100, "Blend between normal and reversed wavelength coordinates."),
        ("Spectral response", "spectral_response", -80, 80, 0, 2, 1, "Shift all smooth sensitivity curves in nanometers."),
        ("Layer sensitivity", "layer_sensitivity", 0.5, 1.5, 1, 0.05, 100, "Overall emulsion-layer exposure multiplier."),
    ]),
    ("Film Halation", "Effects", [
        ("Halation intensity", "halation_intensity", 0, 5, 1, 0.05, 100, "Strength of film-exposure-driven internal light scatter."),
        ("Halation radius", "halation_radius", 0.1, 5, 1, 0.05, 100, "Spatial scale of multiscale film halation."),
        ("Halation threshold", "halation_threshold", 0, 1.5, 0.42, 0.01, 100, "Per-layer exposure cutoff; lower values include weaker highlights for more aggressive halation."),
        ("Bloom / diffusion", "bloom_intensity", 0, 1, 0.45, 0.02, 100, "Independent soft highlight bloom."),
    ]),
    ("Optical Light Trails", "Effects", [
        ("Trail threshold", "light_trails_threshold", 0, 2, 0.9, 0.05, 100, "Peak brightness cutoff; lower values pick up weaker point lights."),
        ("Trail strength", "light_trails_strength", 0, 5, 1, 0.05, 100, "Brightness of directional streaks from selected light sources."),
        ("Trail length (px)", "light_trails_length", 1, 240, 60, 1, 1, "Maximum streak length; individual sources may be shorter when variation is enabled."),
        ("Length randomness", "light_trails_length_randomness", 0, 1, 0.25, 0.05, 100, "Seeded per-source variation from zero to the selected maximum length."),
        ("Trail rays", "light_trails_rays", 2, 8, 4, 1, 1, "Number of directional streaks emitted by each selected source."),
        ("Trail angle", "light_trails_angle", 0, 180, 45, 1, 1, "Rotation of the repeated ray pattern in degrees."),
    ]),
    ("Grain", "Effects", [
        ("Grain intensity", "grain_intensity", 0, 2, 0.18, 0.05, 100, "Layer-specific stochastic density variation."),
        ("Grain size", "grain_size", 0.4, 2, 0.5, 0.05, 100, "Spatial scale of correlated grain."),
    ]),
    ("Camera & Lens", "Camera", [
        ("Capture profile", "camera_profile", CAMERA_PROFILE_LABELS, "neutral_slr", "Illustrative camera capture response applied before film exposure; not measured camera data."),
        ("Lens softness", "lens_softness", 0, 1, 0, 0.02, 100, "Subtle pre-emulsion optical blur."),
        ("Vignetting", "vignetting", 0, 0.8, 0.12, 0.02, 100, "Radial lens falloff before film exposure."),
        ("Optical diffusion", "optical_diffusion", 0, 1, 0, 0.02, 100, "Lens-stage light scatter, separate from halation."),
        ("Chromatic aberration", "chromatic_aberration", 0, 1, 0, 0.02, 100, "Subtle radial red/blue channel displacement."),
    ]),
    ("Print & Scanner", "Output", [
        ("Print stock", "paper_stock", ["Kodak Endura inspired", "Neutral"], "Kodak Endura inspired", "Select an approximate photographic paper response."),
        ("Print contrast", "print_contrast", 0.5, 1.8, 1, 0.05, 100, "Paper characteristic response."),
        ("Scanner response", "scanner_response", 0.6, 1.6, 1, 0.05, 100, "Scanner tonal gamma."),
        ("Scanner color", "scanner_color", -2, 2, 0, 0.05, 100, "Subtle red/cyan scanner balance."),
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


class _NoWheelMixin:
    def wheelEvent(self, event):
        event.ignore()


class _NoWheelSlider(_NoWheelMixin, QSlider):
    pass


class _NoWheelDoubleSpinBox(_NoWheelMixin, QDoubleSpinBox):
    pass


class _NoWheelSpinBox(_NoWheelMixin, QSpinBox):
    pass


class _NoWheelComboBox(_NoWheelMixin, QComboBox):
    pass


class ControlsPanel(QWidget):
    settingsChanged = Signal(dict)
    stagesChanged = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.values = {}
        self.sliders = {}
        self.stage_checks = {}
        self.spectral_groups = []
        self.combos = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 10)
        layout.setSpacing(8)

        stage_group = QGroupBox("PROCESSING STAGES")
        stage_layout = QVBoxLayout(stage_group)
        for key, title in STAGE_NAMES:
            check = QCheckBox(title)
            check.setChecked(key not in {"print", "light_trails"})
            check.toggled.connect(self._emit_stages)
            self.stage_checks[key] = check
            stage_layout.addWidget(check)
        layout.addWidget(stage_group)

        self.tabs = QTabWidget()
        tab_layouts = {}
        for name in ("Develop", "Film", "Effects", "Camera", "Output"):
            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(6, 8, 6, 8)
            page_layout.setSpacing(8)
            area = QScrollArea()
            area.setWidgetResizable(True)
            content = QWidget()
            content_layout = QVBoxLayout(content)
            content_layout.setContentsMargins(3, 3, 3, 3)
            content_layout.setSpacing(8)
            area.setWidget(content)
            page_layout.addWidget(area)
            self.tabs.addTab(page, name)
            tab_layouts[name] = content_layout
        layout.addWidget(self.tabs, 1)

        for title, tab_name, controls in CONTROL_GROUPS:
            group = QGroupBox(title.upper())
            group_layout = QVBoxLayout(group)
            group_layout.setSpacing(6)
            for entry in controls:
                key = entry[1]
                if key in {"paper_stock", "camera_profile"}:
                    label, _key, options, initial, tooltip = entry
                    row = QHBoxLayout()
                    caption = QLabel(label)
                    combo = _NoWheelComboBox()
                    if isinstance(options, dict):
                        for value, display in options.items():
                            combo.addItem(display, value)
                    else:
                        combo.addItems(options)
                    combo.setCurrentIndex(max(0, combo.findData(initial)) if isinstance(options, dict) else combo.findText(initial))
                    combo.setToolTip(tooltip)
                    combo.currentIndexChanged.connect(
                        lambda _index, k=key, c=combo: self._set_value(
                            k, c.currentData() if c.currentData() is not None else c.currentText()
                        )
                    )
                    self.combos[key] = combo
                    row.addWidget(caption)
                    row.addWidget(combo, 1)
                    group_layout.addLayout(row)
                    self.values[key] = initial
                    continue
                if key in {"cpu_threads", "export_quality"}:
                    label, _key, minimum, maximum, initial, tooltip = entry
                    row = QHBoxLayout()
                    caption = QLabel(label)
                    spin = _NoWheelSpinBox()
                    spin.setRange(minimum, maximum)
                    spin.setValue(initial)
                    spin.setToolTip(tooltip)
                    spin.valueChanged.connect(lambda value, k=key: self._set_value(k, value))
                    self.sliders[key] = (None, spin)
                    self.values[key] = initial
                    row.addWidget(caption, 1)
                    row.addWidget(spin)
                    group_layout.addLayout(row)
                    continue
                label, key, minimum, maximum, default, step, scale, tooltip = entry
                row = QHBoxLayout()
                caption = QLabel(label)
                spin = _NoWheelDoubleSpinBox()
                spin.setRange(minimum, maximum)
                spin.setSingleStep(step)
                spin.setDecimals(0 if scale == 1 else 2)
                spin.setValue(default)
                slider = _NoWheelSlider(Qt.Orientation.Horizontal)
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
            if title == "Spectral Response":
                self.spectral_groups.append(group)
            tab_layouts[tab_name].addWidget(group)

        export_group = QGroupBox("EXPORT & PROCESSING")
        export_layout = QVBoxLayout(export_group)
        for label, key, minimum, maximum, initial, tooltip in (
            ("JPEG quality", "export_quality", 70, 100, 95, "JPEG export quality; ignored for lossless formats."),
            ("CPU threads (0 = automatic)", "cpu_threads", 0, 64, 0, "Limits numerical worker threads for preview, Develop, and batch export."),
        ):
            row = QHBoxLayout()
            caption = QLabel(label)
            spin = _NoWheelSpinBox()
            spin.setRange(minimum, maximum)
            spin.setValue(initial)
            spin.setToolTip(tooltip)
            spin.valueChanged.connect(lambda value, k=key: self._set_value(k, value))
            self.sliders[key] = (None, spin)
            self.values[key] = initial
            row.addWidget(caption, 1)
            row.addWidget(spin)
            export_layout.addLayout(row)
        tab_layouts["Output"].addWidget(export_group)
        for tab_layout in tab_layouts.values():
            tab_layout.addStretch(1)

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
        for group in self.spectral_groups:
            group.setEnabled(stock == "impossible_640t")

    def set_values(self, settings: dict, stages: dict | None = None):
        self.values.update(settings)
        for key, value in settings.items():
            if key in self.combos:
                combo = self.combos[key]
                index = combo.findData(value)
                if index < 0:
                    index = combo.findText(value)
                if index >= 0:
                    combo.setCurrentIndex(index)
                    self.values[key] = combo.currentData() if combo.currentData() is not None else combo.currentText()
                continue
            if key not in self.sliders:
                continue
            slider, spin = self.sliders[key]
            scale = self._slider_scale(key)
            if slider is not None:
                slider.blockSignals(True)
            spin.blockSignals(True)
            if slider is not None:
                slider.setValue(int(round(value * scale)))
            spin.setValue(value)
            self.values[key] = spin.value()
            if slider is not None:
                slider.blockSignals(False)
            spin.blockSignals(False)
        if stages is not None:
            for key, value in stages.items():
                if key in self.stage_checks:
                    self.stage_checks[key].setChecked(bool(value))
            if "light_trails" not in stages:
                self.stage_checks["light_trails"].setChecked(False)

    @staticmethod
    def _slider_scale(key):
        return 1 if key in {
            "temperature",
            "spectral_response",
            "light_trails_length",
            "light_trails_rays",
            "light_trails_angle",
        } else 100

    def reset_defaults(self, defaults: dict):
        self.set_values(defaults)
