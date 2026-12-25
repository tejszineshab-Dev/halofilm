from PySide6.QtWidgets import QFileDialog

from core.presets import load_preset, save_preset


def choose_image(parent):
    path, _ = QFileDialog.getOpenFileName(
        parent,
        "Open photograph",
        "",
        "Photographs (*.jpg *.jpeg *.png *.heic *.heif *.tif *.tiff *.dng *.cr2 *.cr3 *.nef *.arw *.raf *.orf *.rw2 *.pef *.raw);;All files (*)",
    )
    return path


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
