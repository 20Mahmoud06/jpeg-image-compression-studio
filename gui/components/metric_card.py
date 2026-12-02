"""Metric summary card component."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from gui.components.icons import make_metric_badge


class MetricCard(QFrame):
    """Compact card displaying a circular icon, metric label, and value."""

    def __init__(
        self,
        title: str,
        icon_kind: str,
        initial_value: str = "--",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.setFixedHeight(88)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(14)

        icon_label = QLabel(self)
        icon_label.setFixedSize(40, 40)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setPixmap(make_metric_badge(icon_kind, 40))

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        title_label = QLabel(title, self)
        title_label.setObjectName("MetricTitle")

        self._value_label = QLabel(initial_value, self)
        self._value_label.setObjectName("MetricValue")

        text_col.addWidget(title_label)
        text_col.addWidget(self._value_label)

        layout.addWidget(icon_label)
        layout.addLayout(text_col, 1)

    def set_value(self, value: str) -> None:
        self._value_label.setText(value)

    def reset(self) -> None:
        self._value_label.setText("--")
