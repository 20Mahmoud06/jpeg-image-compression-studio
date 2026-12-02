"""Panel D: About This Step academic explanation card."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from gui.styles.theme import SECONDARY_TEXT


class AboutStepPanel(QFrame):
    """Panel D card displaying a concise academic explanation of the active stage."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(8)
        icon = QLabel("💡", self)
        icon.setStyleSheet("font-size: 16px;")
        title = QLabel("About This Step", self)
        title.setObjectName("SectionTitle")
        header.addWidget(icon)
        header.addWidget(title)
        header.addStretch(1)

        self._body = QLabel(self)
        self._body.setWordWrap(True)
        self._body.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._body.setStyleSheet(
            f"color: {SECONDARY_TEXT}; font-size: 13px; line-height: 1.45;"
        )

        layout.addLayout(header)
        layout.addWidget(self._body, 1)

    def set_text(self, text: str) -> None:
        self._body.setText(text)
