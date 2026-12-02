"""Background QThread worker for compression, decompression, and metrics."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal

from gui.services.backend_service import BackendService


class CompressionWorker(QThread):
    """Runs backend compression, reconstruction, and metrics off the UI thread."""

    progress_message = pyqtSignal(str)
    succeeded = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(
        self,
        image_path: Path,
        quality: int,
        subsampling_mode: str,
        subsampling_method: str,
        cached_image: np.ndarray | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._image_path = image_path
        self._quality = quality
        self._subsampling_mode = subsampling_mode
        self._subsampling_method = subsampling_method
        self._cached_image = cached_image

    def run(self) -> None:
        try:
            if self._cached_image is None:
                self.progress_message.emit("Loading image...")
                original_array = BackendService.load_rgb_image(self._image_path)
            else:
                original_array = self._cached_image

            self.progress_message.emit("Compressing image...")
            comp_result: dict[str, Any] = BackendService.compress(
                original_array,
                quality=self._quality,
                subsampling_mode=self._subsampling_mode,
                subsampling_method=self._subsampling_method,
                collect_trace=True,
            )

            self.progress_message.emit("Decompressing image...")
            reconstructed_array = BackendService.decompress(comp_result["container"])

            self.progress_message.emit("Calculating metrics...")
            metrics = BackendService.compute_metrics(
                original_array,
                reconstructed_array,
                comp_result["original_size"],
                comp_result["container_size"],
            )

            self.progress_message.emit("Preparing results...")
            self.succeeded.emit(
                {
                    "original_path": self._image_path,
                    "original_array": original_array,
                    "quality": self._quality,
                    "subsampling_mode": self._subsampling_mode,
                    "subsampling_method": self._subsampling_method,
                    "container": comp_result["container"],
                    "metadata": comp_result["metadata"],
                    "trace": comp_result.get("trace"),
                    "container_size": comp_result["container_size"],
                    "original_size": comp_result["original_size"],
                    "reconstructed_array": reconstructed_array,
                    "metrics": metrics,
                }
            )
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(f"Compression failed: {exc}")
        finally:
            self._cached_image = None
