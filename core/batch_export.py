"""Sequential, memory-bounded export of selected queued images."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from threadpoolctl import threadpool_limits

from .exporter import export_image
from .image_loader import load_image
from .pipeline import FilmPipeline

OUTPUT_FORMATS = {
    "JPEG": (".jpg", 8),
    "PNG": (".png", 8),
    "16-bit TIFF": (".tif", 16),
    "32-bit float TIFF": (".tif", 32),
}


@dataclass(frozen=True)
class BatchItemResult:
    source: Path
    output: Path | None
    error: str | None


def _unique_target(directory: Path, source: Path, stock: str, extension: str) -> Path:
    stem = f"{source.stem}_{stock.replace('_', '-')}"
    target = directory / f"{stem}{extension}"
    suffix = 2
    while target.exists() or target.resolve() == source.resolve():
        target = directory / f"{stem}_{suffix}{extension}"
        suffix += 1
    return target


def export_batch(
    paths,
    output_directory,
    stock: str,
    settings: dict,
    stages: dict,
    output_format: str = "JPEG",
    quality: int = 95,
    cpu_threads: int = 0,
    seed: int = 640,
    cancel_check: Callable[[], bool] | None = None,
    progress: Callable[[float, int, Path], None] | None = None,
) -> list[BatchItemResult]:
    if output_format not in OUTPUT_FORMATS:
        raise ValueError(f"Unsupported batch export format: {output_format}")
    extension, bit_depth = OUTPUT_FORMATS[output_format]
    target_directory = Path(output_directory)
    target_directory.mkdir(parents=True, exist_ok=True)
    pipeline = FilmPipeline.from_stock(stock)
    results = []
    image_paths = [Path(path).expanduser().resolve() for path in paths]
    thread_limit = int(cpu_threads) if int(cpu_threads) > 0 else None

    with threadpool_limits(limits=thread_limit):
        for index, source_path in enumerate(image_paths, start=1):
            if cancel_check and cancel_check():
                raise InterruptedError("Batch export cancelled.")
            try:
                loaded = load_image(source_path)
                target = _unique_target(target_directory, source_path, stock, extension)

                def report_render(value):
                    if cancel_check and cancel_check():
                        raise InterruptedError("Batch export cancelled.")
                    if progress:
                        progress(index - 1 + value, len(image_paths), source_path)

                rendered = pipeline.render_tiled(
                    loaded.pixels,
                    settings,
                    stages,
                    seed=seed,
                    progress=report_render,
                )
                if cancel_check and cancel_check():
                    raise InterruptedError("Batch export cancelled.")
                export_image(
                    rendered,
                    target,
                    bit_depth=bit_depth,
                    quality=int(quality),
                    metadata=loaded.metadata,
                )
                results.append(BatchItemResult(source_path, target, None))
            except InterruptedError:
                raise
            except (OSError, RuntimeError, ValueError, FloatingPointError) as exc:
                results.append(BatchItemResult(source_path, None, str(exc)))
            if progress:
                progress(float(index), len(image_paths), source_path)
    return results
