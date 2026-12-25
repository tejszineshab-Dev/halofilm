from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QWidget, QHBoxLayout, QLabel


class FilmSelector(QWidget):
    stockChanged = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel("FILM STOCK")
        label.setObjectName("eyebrow")
        self.combo = QComboBox()
        self.combo.addItem("Liminal 640T", "liminal_640t")
        self.combo.addItem("Impossible 640T", "impossible_640t")
        self.combo.currentIndexChanged.connect(
            lambda: self.stockChanged.emit(self.combo.currentData())
        )
        layout.addWidget(label)
        layout.addWidget(self.combo, 1)

    def stock(self) -> str:
        return self.combo.currentData()

    def set_stock(self, stock: str):
        index = self.combo.findData(stock)
        if index >= 0:
            self.combo.setCurrentIndex(index)
