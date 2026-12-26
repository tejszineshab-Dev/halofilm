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

from app.workers import BatchExportWorker, LoadWorker, RenderWorker
from core.image_queue import ImageQueue
from core.pipeline import load_profile
from ui.controls_panel import ControlsPanel
from ui.dialogs import (
    choose_batch_export_options,
    choose_export_path,
    choose_images,
    load_custom_preset,
    save_custom_preset,
)
from ui.film_selector import FilmSelector
from ui.image_viewer import ImageViewer
from ui.queue_panel import ImageQueuePanel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HALOFILM — Analog Darkroom")
        self.resize(1480, 940)
        self.setMinimumSize(1080, 700)
        self.settings_store = QSettings("HALOFILM", "HALOFILM")
        self.loaded = None
        self._active_path = None
        self._queue = ImageQueue()
        self._workers = []
        self._preview_worker = None
        self._export_worker = None
        self._batch_worker = None
        self._load_worker = None
        self._render_revision = 0

        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(22, 18, 22, 12)
        root.setSpacing(12)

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
        self.open_button = QPushButton("Add / Open Images…")
        self.open_button.setObjectName("primary")
        self.develop_button = QPushButton("Develop")
        self.develop_button.setObjectName("primary")
        self.reset_button = QPushButton("Reset to Stock")
        self.load_preset_button = QPushButton("Load Preset")
        self.save_preset_button = QPushButton("Save Preset")
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setEnabled(False)
        self.export_button = QPushButton("Export Current…")
        actions.addWidget(self.open_button)
        actions.addWidget(self.develop_button)
        actions.addWidget(self.reset_button)
        actions.addWidget(self.load_preset_button)
        actions.addWidget(self.save_preset_button)
        actions.addWidget(self.cancel_button)
        actions.addStretch(1)
        actions.addWidget(self.export_button)
        root.addLayout(actions)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)
        self.viewer = ImageViewer()
        self.viewer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left_layout.addWidget(self.viewer, 1)
        self.queue_panel = ImageQueuePanel()
        left_layout.addWidget(self.queue_panel)
        splitter.addWidget(left_panel)
        self.controls = ControlsPanel()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(360)
        scroll.setMaximumWidth(470)
        scroll.setWidget(self.controls)
        splitter.addWidget(scroll)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)
        splitter.setSizes([1040, 410])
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
        self._debounce.setInterval(180)
        self.open_button.clicked.connect(self._choose_and_open)
        self.develop_button.clicked.connect(self._develop_current)
        self.export_button.clicked.connect(self._export_current)
        self.reset_button.clicked.connect(self._reset_to_stock)
        self.save_preset_button.clicked.connect(self._save_preset)
        self.load_preset_button.clicked.connect(self._load_preset)
        self.cancel_button.clicked.connect(self._cancel_processing)
        self.stock_selector.stockChanged.connect(self._stock_changed)
        self.controls.settingsChanged.connect(self._schedule_preview)
        self.controls.stagesChanged.connect(self._schedule_preview)
        self.viewer.filesDropped.connect(self._add_files)
        self.queue_panel.addImagesRequested.connect(self._choose_and_open)
        self.queue_panel.pathChosen.connect(self._queue_path_chosen)
        self.queue_panel.removeRequested.connect(self._remove_queued_paths)
        self.queue_panel.batchExportRequested.connect(self._export_batch)
        self._debounce.timeout.connect(self._render_projected_preview)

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
        saved_queue = self.settings_store.value("queue_paths", [])
        if isinstance(saved_queue, (list, tuple)):
            self._queue.add(saved_queue)
            self._refresh_queue()

    def _choose_and_open(self):
        paths = choose_images(self)
        if paths:
            added = self._add_files(paths)
            target = added[0] if added else paths[0]
            self._open_path(target)

    def _add_files(self, paths):
        if isinstance(paths, str):
            paths = [paths]
        added = self._queue.add(paths)
        self._refresh_queue()
        if added:
            self.statusBar().showMessage(f"Added {len(added)} image(s) to the queue")
        return added

    def _refresh_queue(self):
        self.queue_panel.set_paths(self._queue.paths(), self._active_path)

    def _queue_path_chosen(self, path):
        if self._active_path != Path(path).resolve():
            self._open_path(path)

    def _remove_queued_paths(self, paths):
        removed = self._queue.remove(paths)
        if self._active_path in removed:
            self.loaded = None
            self._active_path = None
            self.viewer.clear_images()
            remaining = self._queue.paths()
            if remaining:
                self._open_path(remaining[0])
            else:
                self.source_label.setText("No photograph loaded")
                self.develop_button.setEnabled(False)
                self.export_button.setEnabled(False)
        self._refresh_queue()

    def _open_path(self, path):
        path = Path(path).expanduser().resolve()
        self._queue.add([path])
        self._active_path = path
        self._render_revision += 1
        self._debounce.stop()
        if self._preview_worker and self._preview_worker.isRunning():
            self._preview_worker.requestInterruption()
        self.loaded = None
        self.viewer.clear_images()
        self.develop_button.setEnabled(False)
        self.export_button.setEnabled(False)
        self._refresh_queue()
        if self._load_worker and self._load_worker.isRunning():
            self._load_worker.requestInterruption()
        self.progress.setValue(0)
        self.statusBar().showMessage(f"Opening {path.name}…")
        self.open_button.setEnabled(False)
        worker = LoadWorker(path, self)
        self._load_worker = worker
        self._track(worker)
        worker.loaded.connect(self._image_loaded)
        worker.failed.connect(lambda message, p=path: self._load_failed(message, p))
        worker.start()

    def _image_loaded(self, loaded):
        if Path(loaded.source_path).resolve() != self._active_path:
            return
        self.loaded = loaded
        self.viewer.reset_view()
        self.viewer.set_images(original=loaded.pixels)
        self.viewer.set_processed(None)
        self.source_label.setText(
            f"{loaded.source_path.name}  ·  {loaded.pixels.shape[1]} × {loaded.pixels.shape[0]}"
        )
        self.open_button.setEnabled(True)
        self.develop_button.setEnabled(True)
        self.export_button.setEnabled(True)
        self._refresh_queue()
        if loaded.warning:
            self.statusBar().showMessage(loaded.warning, 10000)
        else:
            self.statusBar().showMessage("Creating fast projected preview…")
        self._schedule_preview()

    def _load_failed(self, message, path):
        if path != self._active_path:
            return
        self.open_button.setEnabled(True)
        self.develop_button.setEnabled(False)
        self.export_button.setEnabled(False)
        self.statusBar().showMessage(f"Could not open {path.name}")
        QMessageBox.critical(self, "Image load failed", message)

    def _stock_changed(self, stock):
        profile = load_profile(stock)
        self.controls.set_stock(stock)
        defaults = self._stock_defaults(profile)
        self.controls.set_values(defaults, self._default_stages())
        self.statusBar().showMessage(f"Loaded {profile['name']} stock parameters")
        self._schedule_preview()

    @staticmethod
    def _stock_defaults(profile):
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
            "camera_profile": "neutral_slr",
            "paper_stock": "Kodak Endura inspired" if profile["name"] == "Liminal 640T" else "Neutral",
            "print_contrast": 1.0,
            "scanner_response": 1.0,
            "scanner_color": 0.0,
            "inversion_strength": float(profile.get("inversion_strength", 0.0)),
            "spectral_response": 0.0,
            "layer_sensitivity": 1.0,
            "export_quality": 95,
            "cpu_threads": 0,
        }

    @staticmethod
    def _default_stages():
        return {
            "camera": True,
            "film": True,
            "grain": True,
            "halation": True,
            "light_trails": False,
            "bloom": True,
            "print": False,
            "scanner": True,
        }

    def _reset_to_stock(self):
        self._stock_changed(self.stock_selector.stock())

    def _schedule_preview(self, *_):
        if self.loaded is None:
            return
        self._render_revision += 1
        if self._preview_worker and self._preview_worker.isRunning():
            self._preview_worker.requestInterruption()
        self.viewer.set_processed(None)
        self.statusBar().showMessage("Projected preview — not film developed")
        self._debounce.start()

    def _render_projected_preview(self):
        if self.loaded is None:
            return
        revision = self._render_revision
        worker = RenderWorker(
            self.loaded.pixels,
            self.stock_selector.stock(),
            self.controls.settings(),
            self.controls.stages(),
            seed=640,
            projection=True,
            cpu_threads=self.controls.settings().get("cpu_threads", 0),
            parent=self,
        )
        self._preview_worker = worker
        self._track(worker)
        worker.previewReady.connect(
            lambda image, rev=revision: self._preview_ready(image, rev, "PROJECTED PREVIEW")
        )
        worker.failed.connect(lambda message, rev=revision: self._render_failed(message, rev))
        worker.progressChanged.connect(self._update_progress)
        worker.cancelled.connect(lambda w=worker: self._cancelled(w))
        self.cancel_button.setEnabled(True)
        worker.start()

    def _develop_current(self):
        if self.loaded is None:
            return
        self._debounce.stop()
        self._render_revision += 1
        revision = self._render_revision
        for worker in (self._preview_worker, self._export_worker):
            if worker and worker.isRunning():
                worker.requestInterruption()
        self.viewer.set_processed(None)
        self.progress.setValue(0)
        self.statusBar().showMessage("Developing full simulated image…")
        settings = self.controls.settings()
        worker = RenderWorker(
            self.loaded.pixels,
            self.stock_selector.stock(),
            settings,
            self.controls.stages(),
            seed=640,
            cpu_threads=settings.get("cpu_threads", 0),
            parent=self,
        )
        self._preview_worker = worker
        self._track(worker)
        worker.previewReady.connect(
            lambda image, rev=revision: self._preview_ready(image, rev, "DEVELOPED")
        )
        worker.failed.connect(lambda message, rev=revision: self._render_failed(message, rev))
        worker.progressChanged.connect(self._update_progress)
        worker.cancelled.connect(lambda w=worker: self._cancelled(w))
        self.cancel_button.setEnabled(True)
        worker.start()

    def _preview_ready(self, image, revision, label):
        if revision != self._render_revision:
            return
        self.viewer.set_processed(image, label)
        self.progress.setValue(100)
        self.cancel_button.setEnabled(False)
        self.statusBar().showMessage(
            "Projected preview — press Develop for full film simulation"
            if label == "PROJECTED PREVIEW"
            else "Developed — current settings"
        )

    def _render_failed(self, message, revision=None):
        if revision is not None and revision != self._render_revision:
            return
        self.cancel_button.setEnabled(False)
        self.statusBar().showMessage("Render failed")
        QMessageBox.critical(self, "Render failed", message)

    def _update_progress(self, value):
        self.progress.setValue(value)

    def _export_current(self):
        if self.loaded is None:
            return
        path, depth = choose_export_path(
            self, self.loaded.source_path, self.stock_selector.stock().replace("_", " ")
        )
        if not path:
            return
        target = Path(path)
        if target.resolve() == self.loaded.source_path.resolve():
            QMessageBox.warning(
                self,
                "Choose another filename",
                "HALOFILM will not overwrite the source photograph.",
            )
            return
        if any(worker and worker.isRunning() for worker in (self._export_worker, self._batch_worker)):
            QMessageBox.information(self, "Export in progress", "Wait for the current export to finish.")
            return
        settings = self.controls.settings()
        worker = RenderWorker(
            self.loaded.pixels,
            self.stock_selector.stock(),
            settings,
            self.controls.stages(),
            seed=640,
            output_path=target,
            output_depth=depth,
            output_quality=settings.get("export_quality", 95),
            metadata=self.loaded.metadata,
            cpu_threads=settings.get("cpu_threads", 0),
            parent=self,
        )
        self._export_worker = worker
        self._track(worker)
        worker.exportReady.connect(self._export_ready)
        worker.failed.connect(self._export_failed)
        worker.progressChanged.connect(self._update_progress)
        worker.cancelled.connect(lambda w=worker: self._cancelled(w))
        self.cancel_button.setEnabled(True)
        self.statusBar().showMessage("Rendering full-resolution export…")
        worker.start()

    def _export_batch(self, all_queued):
        if any(worker and worker.isRunning() for worker in (self._export_worker, self._batch_worker)):
            QMessageBox.information(self, "Export in progress", "Wait for the current export to finish.")
            return
        paths = list(self._queue.paths()) if all_queued else self.queue_panel.selected_paths()
        if not paths:
            QMessageBox.information(self, "No images selected", "Select one or more queue entries to export.")
            return
        default_directory = str(Path(paths[0]).parent)
        default_directory = self.settings_store.value("last_export_directory", default_directory)
        options = choose_batch_export_options(self, default_directory)
        if not options:
            return
        worker = BatchExportWorker(
            paths,
            options["directory"],
            self.stock_selector.stock(),
            self.controls.settings(),
            self.controls.stages(),
            options["format"],
            self,
        )
        self._batch_worker = worker
        self._track(worker)
        worker.progressChanged.connect(self._update_progress)
        worker.batchFinished.connect(self._batch_export_finished)
        worker.failed.connect(self._export_failed)
        worker.cancelled.connect(lambda w=worker: self._cancelled(w))
        self.progress.setValue(0)
        self.cancel_button.setEnabled(True)
        self.statusBar().showMessage(f"Batch exporting {len(paths)} image(s)…")
        worker.start()

    def _export_ready(self, path):
        self.cancel_button.setEnabled(False)
        self.progress.setValue(100)
        self.settings_store.setValue("last_export_directory", str(Path(path).parent))
        self.statusBar().showMessage(f"Exported {Path(path).name}")

    def _batch_export_finished(self, results):
        self.cancel_button.setEnabled(False)
        succeeded = sum(result.output is not None for result in results)
        failed = [result for result in results if result.error]
        self.progress.setValue(100)
        if results and any(result.output is not None for result in results):
            output_path = next(result.output for result in results if result.output is not None)
            self.settings_store.setValue("last_export_directory", str(output_path.parent))
        self.statusBar().showMessage(f"Batch export complete: {succeeded} succeeded, {len(failed)} failed")
        if failed:
            details = "\n".join(f"{result.source.name}: {result.error}" for result in failed[:8])
            QMessageBox.warning(
                self,
                "Batch export finished with errors",
                f"{succeeded} exported; {len(failed)} failed.\n\n{details}",
            )

    def _export_failed(self, message):
        self.cancel_button.setEnabled(False)
        self.statusBar().showMessage("Export failed")
        QMessageBox.critical(self, "Export failed", message)

    def _cancel_processing(self):
        for worker in (self._preview_worker, self._export_worker, self._batch_worker, self._load_worker):
            if worker and worker.isRunning():
                worker.requestInterruption()
        self.cancel_button.setEnabled(False)
        self.statusBar().showMessage("Cancelling processing…")

    def _cancelled(self, worker):
        if worker in (self._preview_worker, self._export_worker, self._batch_worker):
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
        self.settings_store.setValue("queue_paths", [str(path) for path in self._queue.paths()])
        for worker in list(self._workers):
            if worker.isRunning():
                worker.requestInterruption()
                worker.wait()
        event.accept()
