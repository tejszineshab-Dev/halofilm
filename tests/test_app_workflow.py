import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow


def test_main_window_starts_with_queue_develop_and_batch_actions(tmp_path):
    app = QApplication.instance() or QApplication([])
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path))

    window = MainWindow()
    assert window.open_button.text() == "Add / Open Images…"
    assert window.develop_button.text() == "Develop"
    assert window.queue_panel.export_selected_button.isEnabled() is False
    assert window.controls.tabs.count() == 5
    window.close()
    app.processEvents()
