from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from core.presets import load_preset, save_preset


def choose_image(parent):
    path, _ = QFileDialog.getOpenFileName(
        parent,
        "Open photograph",
        "",
        "Photographs (*.jpg *.jpeg *.png *.heic *.heif *.tif *.tiff *.dng *.cr2 *.cr3 *.nef *.arw *.raf *.orf *.rw2 *.pef *.raw);;All files (*)",
    )
    return path


def choose_images(parent):
    paths, _ = QFileDialog.getOpenFileNames(
        parent,
        "Add photographs to queue",
        "",
        "Photographs (*.jpg *.jpeg *.png *.heic *.heif *.tif *.tiff *.dng *.cr2 *.cr3 *.nef *.arw *.raf *.orf *.rw2 *.pef *.raw);;All files (*)",
    )
    return paths


def choose_export_path(parent, source_path, stock_name):
    source_name = source_path.stem if source_path else "Photograph"
    default_name = f"{source_name}_{stock_name.replace(' ', '_')}.jpg"
    path, selected_filter = QFileDialog.getSaveFileName(
        parent,
        "Export processed photograph",
        str(source_path.with_name(default_name)) if source_path else default_name,
        "JPEG (*.jpg *.jpeg);;PNG (*.png);;16-bit TIFF (*.tif *.tiff);;32-bit float TIFF (*.tif *.tiff)",
    )
    if not path:
        return None, None
    if not any(path.lower().endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".tif", ".tiff")):
        extension = ".png" if "PNG" in selected_filter else ".tif" if "TIFF" in selected_filter else ".jpg"
        path += extension
    depth = 32 if "32-bit" in selected_filter else 16
    return path, depth


def choose_batch_export_options(parent, default_directory):
    dialog = QDialog(parent)
    dialog.setWindowTitle("Batch Export")
    layout = QVBoxLayout(dialog)
    form = QFormLayout()
    directory_row = QHBoxLayout()
    directory = QLineEdit(str(default_directory))
    browse = QPushButton("Browse…")
    directory_row.addWidget(directory, 1)
    directory_row.addWidget(browse)
    browse.clicked.connect(
        lambda: directory.setText(
            QFileDialog.getExistingDirectory(dialog, "Choose export folder", directory.text())
            or directory.text()
        )
    )
    format_combo = QComboBox()
    format_combo.addItems(["JPEG", "PNG", "16-bit TIFF", "32-bit float TIFF"])
    form.addRow("Destination", directory_row)
    form.addRow("Format", format_combo)
    layout.addLayout(form)
    layout.addWidget(QLabel("Files are written to the selected folder; source files are never modified."))
    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
    )
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    if dialog.exec() != QDialog.DialogCode.Accepted or not directory.text().strip():
        return None
    return {
        "directory": directory.text().strip(),
        "format": format_combo.currentText(),
    }


def save_custom_preset(parent, preset):
    path, _ = QFileDialog.getSaveFileName(parent, "Save custom preset", "My HALOFILM Preset.json", "HALOFILM preset (*.json)")
    if not path:
        return None
    save_preset(path, preset)
    return path


def load_custom_preset(parent):
    path, _ = QFileDialog.getOpenFileName(parent, "Load custom preset", "", "HALOFILM preset (*.json);;All files (*)")
    if not path:
        return None
    return load_preset(path)
