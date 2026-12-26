"""Path-only queue for source photographs; originals are never modified."""

from __future__ import annotations

import os
from pathlib import Path


class ImageQueue:
    def __init__(self):
        self._paths: list[Path] = []
        self._keys: set[str] = set()

    def paths(self) -> tuple[Path, ...]:
        return tuple(self._paths)

    def add(self, paths) -> list[Path]:
        added = []
        for value in paths:
            path = Path(value).expanduser().resolve()
            key = os.path.normcase(str(path))
            if key not in self._keys:
                self._keys.add(key)
                self._paths.append(path)
                added.append(path)
        return added

    def remove(self, paths) -> list[Path]:
        remove_keys = {os.path.normcase(str(Path(value).expanduser().resolve())) for value in paths}
        removed = [path for path in self._paths if os.path.normcase(str(path)) in remove_keys]
        if removed:
            self._paths = [
                path for path in self._paths if os.path.normcase(str(path)) not in remove_keys
            ]
            self._keys = {os.path.normcase(str(path)) for path in self._paths}
        return removed

    def clear(self) -> list[Path]:
        removed = self._paths
        self._paths = []
        self._keys.clear()
        return removed
