"""Size comparison bars component (placeholder-ready for compression results)."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from gui.components.icons import make_section_icon
from gui.styles.theme import MUTED_TEXT, PLACEHOLDER_TRACK, PRIMARY_BLUE, SECONDARY_TEXT, SUCCESS_GREEN


class _SizeBarRow(QWidget):
    """Single row: label, proportional bar track, and size text."""

    def __init__(self, label: str, fill_color: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._fill_color = fill_color
        self._ratio = 0.0

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        name_label = QLabel(label, self)
        name_label.setFixedWidth(96)
        name_label.setStyleSheet(f"color: {SECONDARY_TEXT}; font-size: 12.5px;")

        self._track = QFrame(self)
        self._track.setFixedHeight(14)
        self._track.setStyleSheet(
            f"background-color: {PLACEHOLDER_TRACK}; border-radius: 5px;"
        )
        track_layout = QHBoxLayout(self._track)
        track_layout.setContentsMargins(0, 0, 0, 0)
        track_layout.setSpacing(0)

        self._fill = QFrame(self._track)
        self._fill.setFixedHeight(14)
        self._fill.setStyleSheet(
            f"background-color: {fill_color}; border-radius: 5px;"
        )
        self._fill.setVisible(False)
        track_layout.addWidget(self._fill)
        track_layout.addStretch(1)

        self._value_label = QLabel("--", self)
        self._value_label.setFixedWidth(68)
        self._value_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self._value_label.setStyleSheet(
            f"color: {MUTED_TEXT}; font-size: 13px; font-weight: 600;"
        )

        layout.addWidget(name_label)
        layout.addWidget(self._track, 1)
        layout.addWidget(self._value_label)

    def set_bar(self, ratio: float, text: str) -> None:
        self._ratio = max(0.0, min(1.0, ratio))
        if self._ratio <= 0.0:
            self._fill.setVisible(False)
        else:
            self._fill.setVisible(True)
            self._fill.setFixedWidth(max(10, int(self._track.width() * self._ratio)))
        self._value_label.setText(text)
        self._value_label.setStyleSheet(
            "color: #0F172A; font-size: 13px; font-weight: 600;"
        )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._fill.isVisible() and self._ratio > 0.0:
            self._fill.setFixedWidth(max(10, int(self._track.width() * self._ratio)))

    def reset(self) -> None:
        self._ratio = 0.0
        self._fill.setVisible(False)
        self._value_label.setText("--")
        self._value_label.setStyleSheet(
            f"color: {MUTED_TEXT}; font-size: 13px; font-weight: 600;"
        )


class SizeComparisonWidget(QWidget):
    """Left half of the bottom card showing Original vs Compressed sizes."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(8)
        icon = QLabel(self)
        icon.setPixmap(make_section_icon("bars", PRIMARY_BLUE, 18))
        title = QLabel("Size Comparison", self)
        title.setObjectName("SectionTitle")
        header.addWidget(icon)
        header.addWidget(title)
        header.addStretch(1)

        self._original_row = _SizeBarRow("Raw RGB Data", PRIMARY_BLUE, self)
        self._compressed_row = _SizeBarRow("JICS Container", SUCCESS_GREEN, self)
        self._disk_file_label = QLabel("Disk File (PNG/JPG): --", self)
        self._disk_file_label.setStyleSheet(
            f"color: {MUTED_TEXT}; font-size: 11.5px;"
        )
        self.setToolTip(
            "Raw RGB Data is the uncompressed pixel buffer (W × H × 3). "
            "JICS Container is the compressed .jics output size. "
            "Disk File is the original PNG/JPG file size on disk."
        )

        layout.addLayout(header)
        layout.addWidget(self._original_row)
        layout.addWidget(self._compressed_row)
        layout.addWidget(self._disk_file_label)
        layout.addStretch(1)

    def set_sizes(
        self,
        raw_rgb_bytes: int,
        compressed_bytes: int,
        raw_text: str,
        comp_text: str,
        disk_file_text: str = "--",
    ) -> None:
        if raw_rgb_bytes <= 0 or compressed_bytes <= 0:
            self.reset()
            return
        scale_max = max(raw_rgb_bytes, compressed_bytes)
        self._original_row.set_bar(raw_rgb_bytes / scale_max, raw_text)
        self._compressed_row.set_bar(compressed_bytes / scale_max, comp_text)
        self._disk_file_label.setText(f"Disk File (PNG/JPG): {disk_file_text}")

    def reset(self) -> None:
        self._original_row.reset()
        self._compressed_row.reset()
        self._disk_file_label.setText("Disk File (PNG/JPG): --")
