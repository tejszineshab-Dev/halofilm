import numpy as np

from core.pipeline import load_profile
from core.print_simulation import apply_print
from core.scanner import scan


def test_paper_response_and_scanner_are_independent():
    image = np.linspace(0.0, 1.0, 60, dtype=np.float32).reshape(4, 5, 3)
    paper = load_profile("liminal_640t")["paper"]
    printed = apply_print(image, {"print_contrast": 1.3}, paper)
    scanned = scan(image, {"scanner_response": 1.2, "scanner_color": 0.5}, {"gamma": 1.0})
    assert np.isfinite(printed).all() and np.isfinite(scanned).all()
    assert not np.allclose(printed, image)
    assert not np.allclose(scanned, image)
