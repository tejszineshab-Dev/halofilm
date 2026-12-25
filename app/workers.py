from pathlib import Path

import cv2
import numpy as np
from PySide6.QtCore import QThread, Signal

from core.exporter import export_image
from core.image_loader import load_image
from core.pipeline import FilmPipeline


class LoadWorker(QThread):
    loaded = Signal(object)
    failed = Signal(str)

    def __init__(self, path, parent=None):
        super().__init__(parent)
        self.path = path

    def run(self):
        try:
            self.loaded.emit(load_image(self.path))
        except Exception as exc:
            self.failed.emit(str(exc))


class RenderWorker(QThread):
    previewReady = Signal(object)
    exportReady = Signal(str)
    failed = Signal(str)
    progressChanged = Signal(int)
    cancelled = Signal()

    def __init__(
        self, source, profile, settings, stages, seed=640, output_path=None,
        output_depth=16, metadata=None, parent=None
    ):
        super().__init__(parent)
        self.source = np.asarray(source, dtype=np.float32)
        self.profile = profile
        self.settings = dict(settings)
        self.stages = dict(stages)
        self.seed = seed
        self.output_path = Path(output_path) if output_path else None
        self.output_depth = output_depth
        self.metadata = metadata or {}

    def run(self):
        try:
            source = self.source
            if self.output_path is None:
                longest = max(source.shape[:2])
                if longest > 1400:
                    scale = 1400.0 / longest
                    source = cv2.resize(
                        source,
                        (max(1, round(source.shape[1] * scale)), max(1, round(source.shape[0] * scale))),
                        interpolation=cv2.INTER_AREA,
                    )

            def report(value):
                if self.isInterruptionRequested():
                    raise InterruptedError("Render cancelled.")
                self.progressChanged.emit(int(value * 100))

            pipeline = FilmPipeline.from_stock(self.profile)
            renderer = pipeline.render_tiled if self.output_path else pipeline.render
            output = renderer(
                source, self.settings, self.stages, seed=self.seed, progress=report
            )
            if self.isInterruptionRequested():
                self.cancelled.emit()
                return
            if self.output_path:
                export_image(output, self.output_path, bit_depth=self.output_depth, metadata=self.metadata)
                self.exportReady.emit(str(self.output_path))
            else:
                self.previewReady.emit(output)
        except InterruptedError:
            self.cancelled.emit()
            return
        except Exception as exc:
            self.failed.emit(str(exc))
