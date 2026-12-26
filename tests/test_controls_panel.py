import os
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from ui.controls_panel import ControlsPanel


def test_controls_are_grouped_and_mouse_wheel_does_not_change_slider_values():
    app = QApplication.instance() or QApplication([])
    panel = ControlsPanel()
    assert [panel.tabs.tabText(index) for index in range(panel.tabs.count())] == [
        "Develop",
        "Film",
        "Effects",
        "Camera",
        "Output",
    ]

    slider, spin = panel.sliders["halation_intensity"]
    before = slider.value()
    event = Mock()
    slider.wheelEvent(event)
    spin.wheelEvent(event)
    event.ignore.assert_called()
    assert slider.value() == before
    panel.close()
    app.processEvents()


def test_camera_profile_defaults_and_queue_stage_persist_in_controls():
    app = QApplication.instance() or QApplication([])
    panel = ControlsPanel()
    assert panel.settings()["camera_profile"] == "neutral_slr"
    panel.set_values(
        {"camera_profile": "compact_ccd"},
        {"light_trails": True},
    )
    assert panel.settings()["camera_profile"] == "compact_ccd"
    assert panel.stages()["light_trails"] is True
    panel.close()
    app.processEvents()
