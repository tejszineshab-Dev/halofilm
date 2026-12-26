import numpy as np
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from core.color_management import linear_to_srgb


def array_to_qimage(image: np.ndarray) -> QImage:
    rgb = np.clip(linear_to_srgb(image), 0.0, 1.0)
    pixels = np.ascontiguousarray(np.round(rgb * 255).astype(np.uint8))
    height, width, _ = pixels.shape
    return QImage(pixels.data, width, height, width * 3, QImage.Format.Format_RGB888).copy()


class ImageViewer(QWidget):
    filesDropped = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(420, 300)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.original = QImage()
        self.processed = QImage()
        self.processed_label = "PROCESSED"
        self.divider = 0.5
        self.zoom = 1.0
        self.pan = None
        self._dragging_divider = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_images(self, original=None, processed=None):
        if original is not None:
            self.original = array_to_qimage(original)
        if processed is not None:
            self.processed = array_to_qimage(processed)
        self.update()

    def clear_images(self):
        self.original = QImage()
        self.processed = QImage()
        self.processed_label = "PROCESSED"
        self.update()

    def set_processed(self, processed, label=None):
        self.processed = QImage() if processed is None else array_to_qimage(processed)
        if label:
            self.processed_label = label.upper()
        self.update()

    def reset_view(self):
        self.zoom = 1.0
        self.pan = None
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#101114"))
        if self.original.isNull():
            painter.setPen(QColor("#858b98"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Drop photographs here  ·  or use Add / Open Images")
            return
        source = self.processed if not self.processed.isNull() else self.original
        factor = min(self.width() / source.width(), self.height() / source.height()) * self.zoom
        target_w, target_h = source.width() * factor, source.height() * factor
        if self.pan is None:
            left = (self.width() - target_w) / 2
            top = (self.height() - target_h) / 2
        else:
            left, top = self.pan
        target = QRectF(left, top, target_w, target_h)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(target, self.original)
        if not self.processed.isNull():
            divider_x = left + target_w * self.divider
            painter.save()
            painter.setClipRect(QRectF(left, top, max(0.0, divider_x - left), target_h))
            painter.drawImage(target, self.processed)
            painter.restore()
            painter.setPen(QPen(QColor("#f0c46a"), 2))
            painter.drawLine(int(divider_x), int(top), int(divider_x), int(top + target_h))
            painter.setPen(QColor("#f1f1f1"))
            painter.drawText(int(left + 12), int(top + 24), self.processed_label)
            painter.drawText(int(divider_x + 12), int(top + 24), "ORIGINAL")
        painter.setPen(QColor("#aeb3be"))
        painter.drawText(14, self.height() - 12, f"{int(self.zoom * 100)}%  ·  Drag divider to compare")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self.original.isNull():
            self._dragging_divider = True
            self._move_divider(event.position().x())
        elif event.button() in (Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton):
            if self.pan is None:
                source = self.processed if not self.processed.isNull() else self.original
                factor = min(self.width() / source.width(), self.height() / source.height()) * self.zoom
                self.pan = (
                    (self.width() - source.width() * factor) / 2,
                    (self.height() - source.height() * factor) / 2,
                )
            self._pan_anchor = event.position()
            self._pan_origin = self.pan
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging_divider:
            self._move_divider(event.position().x())
        elif self.pan is not None and event.buttons() & (Qt.MouseButton.MiddleButton | Qt.MouseButton.RightButton):
            delta = event.position() - self._pan_anchor
            self.pan = (self._pan_origin[0] + delta.x(), self._pan_origin[1] + delta.y())
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging_divider = False
    def wheelEvent(self, event):
        self.zoom = min(8.0, max(0.2, self.zoom * (1.1 if event.angleDelta().y() > 0 else 0.9)))
        self.pan = None
        self.update()

    def _move_divider(self, x):
        self.divider = min(1.0, max(0.0, x / max(1, self.width())))
        self.update()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            self.filesDropped.emit([url.toLocalFile() for url in urls if url.isLocalFile()])
