"""Background QThread worker for loading and decompressing JICS files."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from gui.services.backend_service import BackendService


class DecompressionWorker(QThread):
    """Loads a .jics container and decompresses it off the UI thread."""

    progress_message = pyqtSignal(str)
    succeeded = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(self, jics_path: Path, parent=None) -> None:
        super().__init__(parent)
        self._jics_path = jics_path

    def run(self) -> None:
        try:
            self.progress_message.emit("Loading JICS container...")
            container, container_size = BackendService.load_jics(self._jics_path)

            self.progress_message.emit("Decompressing image...")
            reconstructed_array = BackendService.decompress(container)

            self.succeeded.emit(
                {
                    "jics_path": self._jics_path,
                    "container": container,
                    "metadata": container["metadata"],
                    "container_size": container_size,
                    "reconstructed_array": reconstructed_array,
                }
            )
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(f"Could not open JICS file: {exc}")
