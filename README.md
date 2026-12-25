# HALOFILM

HALOFILM is a Windows desktop darkroom for an independently designed, physics-inspired analog-film simulation. Its processing stages are separate from the PySide6 interface and accept linear-light NumPy RGB arrays, so the engine can also be used from scripts.

The built-in **Liminal 640T** and **Impossible 640T** profiles are configurable approximations, not measured Kodak/AaronFilm data. The Impossible profile blends each wavelength coordinate toward

`lambda_min + lambda_max - lambda`

before evaluating the emulsion-layer sensitivity curves. The default 100% setting therefore reverses the wavelength ordering inside spectral exposure calculations; it does not swap rendered RGB channels. RGB-to-spectrum conversion is inherently underdetermined, so HALOFILM uses broad, non-negative Gaussian spectral basis functions and does not claim to recover the original scene spectrum. Grain uses seeded, correlated density fields as a practical approximation and does not simulate billions of individual crystals.

## Background references

These public descriptions inform the independent model and stock concepts; HALOFILM does not use proprietary source code, assets, unpublished curves, or claim to reproduce the referenced implementation.

- [AaronFilm product information](https://www.aanalog.co/products/)
- [AaronFilm App Store listing](https://apps.apple.com/app/id6834455803)
- [CineD: AaronFilm iPhone app simulates film physics](https://www.cined.com/aaronfilm-iphone-app-simulates-film-physics-down-to-the-silver-halide-crystal/)
- [PetaPixel: film app and silver-halide crystals](https://petapixel.com/2026/12/15/this-film-loving-iphone-camera-app-simulates-14-7-billion-silver-halide-crystals/)

## Windows installation

1. Install 64-bit Python 3.12 or newer and ensure the Python Launcher (`py`) is available.
2. [Download the latest HALOFILM release](https://github.com/tejszineshab-Dev/halofilm/releases) and extract its ZIP.
3. Double-click `install.bat`. It creates a project-local `.venv` and installs the pinned-by-range dependencies. Internet is required only for this initial installation.
4. Start the application with `run.bat`.

The normal application workflow does not contact a network service. RAW support is provided by rawpy/LibRaw; HEIC/HEIF support by pillow-heif. A file that LibRaw cannot decode produces an explicit error.

## Use

- Choose **Open Image** or drop a supported photograph onto the preview. Supported raster formats include JPEG, PNG, HEIC/HEIF, TIFF, BMP, and WebP; RAW extensions include DNG, CR2/CR3, NEF, ARW, RAF, ORF, RW2, PEF, and other LibRaw formats.
- Select Liminal 640T or Impossible 640T. The stock selector loads that stock's wavelength, layer, development, grain, dye, halation, paper, and scanner parameters.
- Adjust controls in the right-hand panel. Preview renders are debounced and run on a worker thread at a reduced resolution; the grain seed stays fixed between updates. Drag the comparison divider to reveal original and processed views. Mouse wheel zooms; middle/right drag pans.
- Enable or disable processing stages independently. Optional (off by default) optical light trails create sparse directional streaks from isolated bright points, with separate threshold, strength, length, length variation, ray count, and angle controls. Print simulation is optional. Choose a paper response in Print & Scanner.
- Use **Save Preset** and **Load Preset** for portable JSON presets. **Reset to Stock** restores the selected stock defaults.
- **Export** processes the full image and writes JPEG, PNG, 16-bit TIFF, or 32-bit floating-point TIFF. Standard exports are sRGB-encoded and carry an sRGB ICC profile; float TIFF retains extended highlights. The source file is never overwritten.

Processed JPEG/HEIC/PNG images have already lost some camera/sensor information; loading them cannot recreate RAW data. Raster files with embedded ICC profiles are converted to sRGB before the sRGB transfer curve is decoded. RAW is developed with camera white balance, disabled automatic brightness, 16-bit linear output, then passed to the same linear pipeline.

## Processing model

`linear RGB -> smooth spectral upsampling -> illumination and three-layer spectral sensitivity -> exposure and toe/shoulder development -> dye-density crossover and grain -> positive transmission -> optional directional point-source trails / spatial halation / independent optical bloom -> optional paper -> scanner -> white balance / tint`

Camera/lens optics are implemented separately and run before the emulsion. Halation is derived from above-threshold per-layer exposure, multiscale spatial scatter, and layer-to-color weights derived from the same wavelength-mapped sensitivity curves used for exposure. Optical light trails are an independent optional stage: isolated high-contrast bright points emit thin directional rays, with deterministic per-source length variation. Bloom is a separate broad highlight-scatter stage. These are useful, testable computational models, not claims of chemical or proprietary equivalence.

## Architecture

- `core/`: image loading and color transfer, spectral model, camera optics, emulsion/development, grain, halation, optical light trails, paper, scanner, presets, export, and end-to-end array renderer.
- `profiles/`: independent JSON film stock parameter sets.
- `app/`: PySide6 application shell, theme, and background workers.
- `ui/`: preview/comparison canvas, stock selector, parameter controls, and file dialogs.
- `tests/`: deterministic tests and a synthetic chart with a grayscale ramp, saturated patches, skin-like patch, HDR ramp, and point highlights.

## Development

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
```

The rendering API is `FilmPipeline.from_stock("impossible_640t").render(linear_rgb, settings, stages, seed=640)`. Full-resolution exports use `render_tiled` with effect-sized overlap and coordinate-stable grain and light-trail variation so tile boundaries match a whole-frame render. Input and output arrays use H×W×3 float32 linear-light RGB. See `core/pipeline.py` and the JSON profiles for the configurable model.

## Current engineering limits

RGB spectral upsampling is approximate and cannot infer metameric spectra uniquely. Tiled export bounds intermediate processing arrays, but retains the source and final output in memory; exceptionally large images can still require substantial memory. The UI provides a responsive reduced-resolution preview and performs full-size export on a worker thread. Camera/scanner profiles and paper response are deliberately modest approximations rather than calibrated hardware/material data.
