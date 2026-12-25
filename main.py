import sys

from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.theme import APP_STYLE


def main():
    application = QApplication(sys.argv)
    application.setApplicationName("HALOFILM")
    application.setOrganizationName("HALOFILM")
    application.setStyle("Fusion")
    application.setStyleSheet(APP_STYLE)
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
