"""Shared GUI application state for compression results."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PyQt6.QtCore import QObject, pyqtSignal


@dataclass
class CompressionResultState:
    """In-memory snapshot of the latest compression or JICS decompression."""

    original_path: Path | None = None
    original_array: np.ndarray | None = None
    quality: int = 70
    subsampling_mode: str = "4:2:2"
    subsampling_method: str = "average"
    container: dict[str, Any] | None = None
    container_size: int = 0
    original_size: int = 0
    reconstructed_array: np.ndarray | None = None
    metrics: dict[str, float] | None = None
    metadata: dict[str, Any] | None = None
    trace: dict[str, Any] | None = None
    is_jics_only: bool = False
    saved_jics_path: Path | None = None


class ApplicationState(QObject):
    """Single source of truth shared between CompressionPage and PipelinePage."""

    result_updated = pyqtSignal(object)
    state_cleared = pyqtSignal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._state = CompressionResultState()

    @property
    def current(self) -> CompressionResultState:
        return self._state

    def set_result(self, new_state: CompressionResultState) -> None:
        self._state = new_state
        self.result_updated.emit(self._state)

    def clear(self) -> None:
        self._state = CompressionResultState()
        self.state_cleared.emit()
