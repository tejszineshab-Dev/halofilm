from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class ImageQueuePanel(QGroupBox):
    addImagesRequested = Signal()
    pathChosen = Signal(str)
    removeRequested = Signal(list)
    batchExportRequested = Signal(bool)

    def __init__(self, parent=None):
        super().__init__("IMAGE QUEUE", parent)
        self.setMinimumHeight(155)
        layout = QVBoxLayout(self)
        actions = QHBoxLayout()
        self.add_button = QPushButton("Add Images…")
        self.remove_button = QPushButton("Remove Selected")
        self.clear_button = QPushButton("Clear Queue")
        self.export_selected_button = QPushButton("Export Selected")
        self.export_all_button = QPushButton("Export All")
        self.export_all_button.setObjectName("primary")
        for button in (
            self.add_button,
            self.remove_button,
            self.clear_button,
            self.export_selected_button,
            self.export_all_button,
        ):
            actions.addWidget(button)
        layout.addLayout(actions)
        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.list_widget.setToolTip("Queued source paths. Removing a path never deletes its source file.")
        layout.addWidget(self.list_widget, 1)

        self.add_button.clicked.connect(self.addImagesRequested)
        self.remove_button.clicked.connect(self._remove_selected)
        self.clear_button.clicked.connect(self._clear_queue)
        self.export_selected_button.clicked.connect(lambda: self.batchExportRequested.emit(False))
        self.export_all_button.clicked.connect(lambda: self.batchExportRequested.emit(True))
        self.list_widget.itemClicked.connect(
            lambda item: self.pathChosen.emit(item.data(Qt.ItemDataRole.UserRole))
        )

    def set_paths(self, paths, active_path=None):
        self.list_widget.clear()
        active_key = str(Path(active_path).resolve()) if active_path else None
        active_item = None
        for path in paths:
            path = Path(path)
            item = QListWidgetItem(str(path))
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            self.list_widget.addItem(item)
            if active_key and str(path.resolve()) == active_key:
                active_item = item
        if active_item:
            self.list_widget.setCurrentItem(active_item)
        self.remove_button.setEnabled(self.list_widget.count() > 0)
        self.clear_button.setEnabled(self.list_widget.count() > 0)
        self.export_all_button.setEnabled(self.list_widget.count() > 0)
        self.export_selected_button.setEnabled(self.list_widget.count() > 0)

    def selected_paths(self):
        return [item.data(Qt.ItemDataRole.UserRole) for item in self.list_widget.selectedItems()]

    def _remove_selected(self):
        paths = self.selected_paths()
        if paths:
            self.removeRequested.emit(paths)

    def _clear_queue(self):
        paths = [
            self.list_widget.item(index).data(Qt.ItemDataRole.UserRole)
            for index in range(self.list_widget.count())
        ]
        if paths:
            self.removeRequested.emit(paths)
