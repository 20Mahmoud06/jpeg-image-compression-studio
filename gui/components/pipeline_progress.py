"""Bottom pipeline progress bar and Previous / Next navigation controls."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QWidget,
)

from gui.styles.theme import PRIMARY_BLUE, PRIMARY_TEXT


class PipelineProgressBar(QWidget):
    """Bottom bar with Step X of 8 label, progress bar, and Previous/Next buttons."""

    previous_clicked = pyqtSignal()
    next_clicked = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(16)

        self._step_label = QLabel("Step 4 of 8 • FDCT", self)
        self._step_label.setMinimumWidth(190)
        self._step_label.setStyleSheet(
            f"color: {PRIMARY_TEXT}; font-size: 13px; font-weight: 500;"
        )

        self._progress = QProgressBar(self)
        self._progress.setRange(0, 100)
        self._progress.setValue(50)
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(10)
        self._progress.setStyleSheet(
            f"""
            QProgressBar {{
                background-color: #E2E8F0;
                border: none;
                border-radius: 5px;
            }}
            QProgressBar::chunk {{
                background-color: {PRIMARY_BLUE};
                border-radius: 5px;
            }}
            """
        )

        self._prev_btn = QPushButton("←  Previous", self)
        self._prev_btn.setObjectName("SecondaryButton")
        self._prev_btn.setFixedHeight(38)
        self._prev_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._prev_btn.clicked.connect(self.previous_clicked.emit)

        self._next_btn = QPushButton("Next  →", self)
        self._next_btn.setObjectName("PrimaryButton")
        self._next_btn.setFixedHeight(38)
        self._next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._next_btn.clicked.connect(self.next_clicked.emit)

        layout.addWidget(self._step_label)
        layout.addWidget(self._progress, 1)
        layout.addWidget(self._prev_btn)
        layout.addWidget(self._next_btn)

    def set_stage(self, stage_number: int, stage_name: str, total: int = 8) -> None:
        self._step_label.setText(f"Step {stage_number} of {total} • {stage_name}")
        self._progress.setValue(int(stage_number / total * 100))
        self._prev_btn.setEnabled(stage_number > 1)
        self._next_btn.setEnabled(stage_number < total)
