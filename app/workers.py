from pathlib import Path

import cv2
import numpy as np
from PySide6.QtCore import QThread, Signal
from threadpoolctl import threadpool_limits

from core.batch_export import export_batch
from core.exporter import export_image
from core.image_loader import load_image
from core.pipeline import FilmPipeline
from core.projection import project_image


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
        output_depth=16, output_quality=95, metadata=None, projection=False,
        cpu_threads=0, parent=None
    ):
        super().__init__(parent)
        self.source = np.asarray(source, dtype=np.float32)
        self.profile = profile
        self.settings = dict(settings)
        self.stages = dict(stages)
        self.seed = seed
        self.output_path = Path(output_path) if output_path else None
        self.output_depth = output_depth
        self.output_quality = output_quality
        self.metadata = metadata or {}
        self.projection = projection
        self.cpu_threads = max(0, int(cpu_threads))

    def run(self):
        try:
            thread_limit = self.cpu_threads if self.cpu_threads > 0 else None
            with threadpool_limits(limits=thread_limit):
                source = self.source
                if self.projection:
                    longest = max(source.shape[:2])
                    if longest > 1100:
                        scale = 1100.0 / longest
                        source = cv2.resize(
                            source,
                            (
                                max(1, round(source.shape[1] * scale)),
                                max(1, round(source.shape[0] * scale)),
                            ),
                            interpolation=cv2.INTER_AREA,
                        )
                    output = project_image(
                        source,
                        self.settings,
                        camera_enabled=self.stages.get("camera", True),
                    )
                else:
                    def report(value):
                        if self.isInterruptionRequested():
                            raise InterruptedError("Render cancelled.")
                        self.progressChanged.emit(int(value * 100))

                    pipeline = FilmPipeline.from_stock(self.profile)
                    renderer = pipeline.render_tiled
                    output = renderer(
                        source, self.settings, self.stages, seed=self.seed, progress=report
                    )
                if self.isInterruptionRequested():
                    self.cancelled.emit()
                    return
                if self.output_path:
                    export_image(
                        output,
                        self.output_path,
                        bit_depth=self.output_depth,
                        quality=self.output_quality,
                        metadata=self.metadata,
                    )
                    self.exportReady.emit(str(self.output_path))
                else:
                    self.previewReady.emit(output)
        except InterruptedError:
            self.cancelled.emit()
            return
        except Exception as exc:
            self.failed.emit(str(exc))


class BatchExportWorker(QThread):
    itemFinished = Signal(str, str, str)
    batchFinished = Signal(object)
    failed = Signal(str)
    progressChanged = Signal(int)
    cancelled = Signal()

    def __init__(
        self,
        paths,
        output_directory,
        stock,
        settings,
        stages,
        output_format,
        parent=None,
    ):
        super().__init__(parent)
        self.paths = list(paths)
        self.output_directory = output_directory
        self.stock = stock
        self.settings = dict(settings)
        self.stages = dict(stages)
        self.output_format = output_format

    def run(self):
        try:
            results = export_batch(
                self.paths,
                self.output_directory,
                self.stock,
                self.settings,
                self.stages,
                self.output_format,
                quality=int(self.settings.get("export_quality", 95)),
                cpu_threads=int(self.settings.get("cpu_threads", 0)),
                cancel_check=self.isInterruptionRequested,
                progress=lambda completed, total, _path: self.progressChanged.emit(
                    int(completed * 100 / max(total, 1))
                ),
            )
            for result in results:
                self.itemFinished.emit(
                    str(result.source),
                    str(result.output or ""),
                    result.error or "",
                )
            self.batchFinished.emit(results)
        except InterruptedError:
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc))
