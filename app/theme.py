APP_STYLE = """
QWidget { background: #17191e; color: #e7e8eb; font-size: 13px; }
QMainWindow { background: #17191e; }
QLabel#eyebrow { color: #caa66a; font-size: 10px; font-weight: 700; letter-spacing: 1px; }
QLabel#brand { font-size: 23px; font-weight: 700; color: #f2eee5; }
QLabel#subtitle { color: #a4a8b1; font-size: 12px; }
QGroupBox { border: 1px solid #343740; border-radius: 7px; margin-top: 12px; padding: 10px 8px 8px 8px; color: #d7d9de; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; color: #d1ad70; font-size: 10px; }
QPushButton, QComboBox { background: #282b32; border: 1px solid #3c4049; border-radius: 5px; padding: 7px 10px; }
QPushButton:hover, QComboBox:hover { background: #343840; border-color: #b48d52; }
QPushButton#primary { background: #c59c5b; border-color: #c59c5b; color: #17191e; font-weight: 700; }
QPushButton#primary:hover { background: #d8b272; }
QPushButton:disabled { color: #737782; }
QComboBox QAbstractItemView { background: #252830; selection-background-color: #53432d; }
QSlider::groove:horizontal { height: 4px; background: #373a43; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #c59c5b; border-radius: 2px; }
QSlider::handle:horizontal { background: #e1bc7d; width: 12px; margin: -5px 0; border-radius: 6px; }
QDoubleSpinBox { background: #202229; border: 1px solid #383b43; border-radius: 4px; padding: 3px; min-width: 62px; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 14px; height: 14px; }
QCheckBox::indicator:checked { background: #c59c5b; border: 1px solid #e1bc7d; border-radius: 3px; }
QScrollArea { border: none; }
QScrollBar:vertical { width: 9px; background: #17191e; }
QScrollBar::handle:vertical { background: #454852; border-radius: 4px; min-height: 24px; }
QStatusBar { color: #b0b4bd; border-top: 1px solid #2a2d34; }
"""
