from pathlib import Path

from PySide6.QtCore import QSettings, QTimer, Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from app.workers import LoadWorker, RenderWorker
from core.pipeline import load_profile
from ui.controls_panel import ControlsPanel
from ui.dialogs import (
    choose_export_path,
    choose_image,
    load_custom_preset,
    save_custom_preset,
)
from ui.film_selector import FilmSelector
from ui.image_viewer import ImageViewer


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HALOFILM — Analog Darkroom")
        self.resize(1480, 940)
        self.setMinimumSize(1080, 700)
        self.settings_store = QSettings("HALOFILM", "HALOFILM")
        self.loaded = None
        self._workers = []
        self._preview_worker = None
        self._export_worker = None
        self._load_worker = None

        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(22, 18, 22, 12)
        root.setSpacing(14)

        header = QHBoxLayout()
        title_block = QVBoxLayout()
        brand = QLabel("HALOFILM")
        brand.setObjectName("brand")
        subtitle = QLabel("A PHYSICS-INSPIRED ANALOG DARKROOM")
        subtitle.setObjectName("eyebrow")
        title_block.addWidget(brand)
        title_block.addWidget(subtitle)
        header.addLayout(title_block)
        header.addStretch(1)
        self.stock_selector = FilmSelector()
        header.addWidget(self.stock_selector)
        root.addLayout(header)

        actions = QHBoxLayout()
        self.open_button = QPushButton("Open Image")
        self.open_button.setObjectName("primary")
        self.reset_button = QPushButton("Reset to Stock")
        self.load_preset_button = QPushButton("Load Preset")
        self.save_preset_button = QPushButton("Save Preset")
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setEnabled(False)
        self.export_button = QPushButton("Export…")
        self.export_button.setObjectName("primary")
        actions.addWidget(self.open_button)
        actions.addWidget(self.reset_button)
        actions.addWidget(self.load_preset_button)
        actions.addWidget(self.save_preset_button)
        actions.addWidget(self.cancel_button)
        actions.addStretch(1)
        actions.addWidget(self.export_button)
        root.addLayout(actions)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.viewer = ImageViewer()
        self.viewer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        splitter.addWidget(self.viewer)
        self.controls = ControlsPanel()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(360)
        scroll.setMaximumWidth(440)
        scroll.setWidget(self.controls)
        splitter.addWidget(scroll)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)
        splitter.setSizes([1040, 390])
        root.addWidget(splitter, 1)

        footer = QHBoxLayout()
        self.source_label = QLabel("No photograph loaded")
        self.source_label.setObjectName("subtitle")
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setMaximumWidth(240)
        footer.addWidget(self.source_label, 1)
        footer.addWidget(self.progress)
        root.addLayout(footer)
        self.setCentralWidget(central)
        self.statusBar().showMessage("Ready")

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(220)
        self._debounce.timeout.connect(self._render_preview)
        self.open_button.clicked.connect(self._choose_and_open)
        self.export_button.clicked.connect(self._export)
        self.reset_button.clicked.connect(self._reset_to_stock)
        self.save_preset_button.clicked.connect(self._save_preset)
        self.load_preset_button.clicked.connect(self._load_preset)
        self.cancel_button.clicked.connect(self._cancel_processing)
        self.stock_selector.stockChanged.connect(self._stock_changed)
        self.controls.settingsChanged.connect(self._schedule_preview)
        self.controls.stagesChanged.connect(self._schedule_preview)
        self.viewer.fileDropped.connect(self._open_path)

        saved_stock = self.settings_store.value("stock", "liminal_640t")
        if saved_stock not in {"liminal_640t", "impossible_640t"}:
            saved_stock = "liminal_640t"
        self.stock_selector.set_stock(saved_stock)
        self._stock_changed(saved_stock)
        saved_settings = self.settings_store.value("settings", None)
        if isinstance(saved_settings, dict):
            self.controls.set_values(saved_settings)
        saved_stages = self.settings_store.value("stages", None)
        if isinstance(saved_stages, dict):
            self.controls.set_values({}, saved_stages)

    def _choose_and_open(self):
        path = choose_image(self)
        if path:
            self._open_path(path)

    def _open_path(self, path):
        if self._load_worker and self._load_worker.isRunning():
            self._load_worker.requestInterruption()
        self.progress.setValue(0)
        self.statusBar().showMessage(f"Opening {Path(path).name}…")
        self.open_button.setEnabled(False)
        worker = LoadWorker(path, self)
        self._load_worker = worker
        self._track(worker)
        worker.loaded.connect(self._image_loaded)
        worker.failed.connect(self._load_failed)
        worker.start()

    def _image_loaded(self, loaded):
        self.loaded = loaded
        self.viewer.reset_view()
        self.viewer.set_images(original=loaded.pixels)
        self.viewer.set_processed(None)
        self.source_label.setText(f"{loaded.source_path.name}  ·  {loaded.pixels.shape[1]} × {loaded.pixels.shape[0]}")
        if loaded.warning:
            self.statusBar().showMessage(loaded.warning, 10000)
        else:
            self.statusBar().showMessage("Image ready")
        self.open_button.setEnabled(True)
        self.export_button.setEnabled(True)
        self._schedule_preview()

    def _load_failed(self, message):
        self.open_button.setEnabled(True)
        self.statusBar().showMessage("Could not open image")
        QMessageBox.critical(self, "Image load failed", message)

    def _stock_changed(self, stock):
        profile = load_profile(stock)
        self.controls.set_stock(stock)
        defaults = self._stock_defaults(profile)
        self.controls.set_values(defaults, self._default_stages())
        self.statusBar().showMessage(f"Loaded {profile['name']} stock parameters")
        self._schedule_preview()

    def _stock_defaults(self, profile):
        return {
            "exposure_ev": 0.0,
            "brightness": 0.0,
            "temperature": 3200,
            "tint": 0.0,
            "contrast": 1.0 if profile["name"] == "Impossible 640T" else 1.35,
            "saturation": 1.0,
            "film_strength": 1.0,
            "highlight_rolloff": 1.0,
            "shadow_density": 0.0,
            "film_density": 1.0,
            "halation_intensity": 1.0,
            "halation_radius": 1.0,
            "halation_threshold": float(profile.get("halation_threshold", 0.42)),
            "light_trails_threshold": 0.9,
            "light_trails_strength": 1.0,
            "light_trails_length": 60,
            "light_trails_length_randomness": 0.25,
            "light_trails_rays": 4,
            "light_trails_angle": 45,
            "bloom_intensity": 0.45,
            "bloom_radius": 0.8,
            "grain_intensity": 0.18,
            "grain_size": 0.5,
            "lens_softness": 0.0,
            "vignetting": 0.12,
            "optical_diffusion": 0.0,
            "chromatic_aberration": 0.0,
            "paper_stock": "Kodak Endura inspired" if profile["name"] == "Liminal 640T" else "Neutral",
            "print_contrast": 1.0,
            "scanner_response": 1.0,
            "scanner_color": 0.0,
            "inversion_strength": float(profile.get("inversion_strength", 0.0)),
            "spectral_response": 0.0,
            "layer_sensitivity": 1.0,
        }

    @staticmethod
    def _default_stages():
        return {
            "camera": True, "film": True, "grain": True, "halation": True,
            "light_trails": False, "bloom": True, "print": False, "scanner": True,
        }

    def _reset_to_stock(self):
        self._stock_changed(self.stock_selector.stock())

    def _schedule_preview(self, *_):
        if self.loaded is not None:
            self._debounce.start()

    def _render_preview(self):
        if self.loaded is None:
            return
        if self._preview_worker and self._preview_worker.isRunning():
            self._preview_worker.requestInterruption()
        worker = RenderWorker(
            self.loaded.pixels,
            self.stock_selector.stock(),
            self.controls.settings(),
            self.controls.stages(),
            seed=640,
            parent=self,
        )
        self._preview_worker = worker
        self._track(worker)
        worker.previewReady.connect(self._preview_ready)
        worker.failed.connect(self._render_failed)
        worker.progressChanged.connect(self._update_progress)
        worker.cancelled.connect(lambda w=worker: self._cancelled(w))
        self.cancel_button.setEnabled(True)
        self.statusBar().showMessage("Rendering preview…")
        worker.start()

    def _preview_ready(self, image):
        self.viewer.set_processed(image)
        self.progress.setValue(100)
        self.cancel_button.setEnabled(False)
        self.statusBar().showMessage("Preview updated")

    def _render_failed(self, message):
        self.cancel_button.setEnabled(False)
        self.statusBar().showMessage("Render failed")
        QMessageBox.critical(self, "Render failed", message)

    def _update_progress(self, value):
        self.progress.setValue(value)

    def _export(self):
        if self.loaded is None:
            return
        path, depth = choose_export_path(
            self, self.loaded.source_path, self.stock_selector.stock().replace("_", " ")
        )
        if not path:
            return
        target = Path(path)
        if target.resolve() == self.loaded.source_path.resolve():
            QMessageBox.warning(self, "Choose another filename", "HALOFILM will not overwrite the source photograph.")
            return
        if self._export_worker and self._export_worker.isRunning():
            QMessageBox.information(self, "Export in progress", "Wait for the current full-resolution export to finish.")
            return
        worker = RenderWorker(
            self.loaded.pixels,
            self.stock_selector.stock(),
            self.controls.settings(),
            self.controls.stages(),
            seed=640,
            output_path=target,
            output_depth=depth,
            metadata=self.loaded.metadata,
            parent=self,
        )
        self._export_worker = worker
        self._track(worker)
        worker.exportReady.connect(self._export_ready)
        worker.failed.connect(self._render_failed)
        worker.progressChanged.connect(self._update_progress)
        worker.cancelled.connect(lambda w=worker: self._cancelled(w))
        self.cancel_button.setEnabled(True)
        self.statusBar().showMessage("Rendering full-resolution export…")
        worker.start()

    def _export_ready(self, path):
        self.cancel_button.setEnabled(False)
        self.progress.setValue(100)
        self.statusBar().showMessage(f"Exported {Path(path).name}")

    def _cancel_processing(self):
        for worker in (self._preview_worker, self._export_worker, self._load_worker):
            if worker and worker.isRunning():
                worker.requestInterruption()
        self.cancel_button.setEnabled(False)
        self.statusBar().showMessage("Cancelling processing…")

    def _cancelled(self, worker):
        if worker in (self._preview_worker, self._export_worker):
            self.cancel_button.setEnabled(False)
            self.statusBar().showMessage("Processing cancelled")

    def _save_preset(self):
        preset = {
            "name": "Custom",
            "stock": self.stock_selector.stock(),
            "settings": self.controls.settings(),
            "stages": self.controls.stages(),
        }
        path = save_custom_preset(self, preset)
        if path:
            self.statusBar().showMessage(f"Saved preset: {Path(path).name}")

    def _load_preset(self):
        try:
            preset = load_custom_preset(self)
            if not preset:
                return
            stock = preset.get("stock", self.stock_selector.stock())
            self.stock_selector.set_stock(stock)
            self._stock_changed(stock)
            self.controls.set_values(preset["settings"], preset.get("stages"))
            self._schedule_preview()
        except (OSError, ValueError, KeyError) as exc:
            QMessageBox.critical(self, "Preset could not be loaded", str(exc))

    def _track(self, worker):
        self._workers.append(worker)
        worker.finished.connect(lambda w=worker: self._remove_worker(w))

    def _remove_worker(self, worker):
        if worker in self._workers:
            self._workers.remove(worker)

    def closeEvent(self, event):
        self.settings_store.setValue("stock", self.stock_selector.stock())
        self.settings_store.setValue("settings", self.controls.settings())
        self.settings_store.setValue("stages", self.controls.stages())
        for worker in list(self._workers):
            if worker.isRunning():
                worker.requestInterruption()
                worker.wait()
        event.accept()
