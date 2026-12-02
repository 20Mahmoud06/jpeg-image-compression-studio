"""Quality / Compression Trade-off slider with floating percentage badge."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QResizeEvent
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from gui.components.icons import make_section_icon
from gui.services.backend_service import (
    ALLOWED_SUBSAMPLING_METHODS,
    ALLOWED_SUBSAMPLING_MODES,
)
from gui.styles.theme import CARD_BORDER, PRIMARY_BLUE, PRIMARY_TEXT, SECONDARY_TEXT


class QualitySliderWidget(QWidget):
    """Right half of the bottom card with quality slider and subsampling controls."""

    quality_changed = pyqtSignal(int)

    DEFAULT_QUALITY = 70
    DEFAULT_MODE = "4:2:2"
    DEFAULT_METHOD = "average"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Header + compact academic subsampling selectors
        header = QHBoxLayout()
        header.setSpacing(8)
        icon = QLabel(self)
        icon.setPixmap(make_section_icon("gear", PRIMARY_BLUE, 18))
        title = QLabel("Quality / Compression Trade-off", self)
        title.setObjectName("SectionTitle")
        header.addWidget(icon)
        header.addWidget(title)
        header.addStretch(1)

        combo_style = (
            f"QComboBox {{ background-color: #F8FAFC; color: {PRIMARY_TEXT}; "
            f"border: 1px solid {CARD_BORDER}; border-radius: 6px; "
            "padding: 2px 8px; font-size: 12px; font-weight: 600; }}"
        )

        self._mode_combo = QComboBox(self)
        self._mode_combo.addItems(list(ALLOWED_SUBSAMPLING_MODES))
        self._mode_combo.setCurrentText(self.DEFAULT_MODE)
        self._mode_combo.setToolTip("Chroma Subsampling Mode (4:2:2 or 4:4:4)")
        self._mode_combo.setStyleSheet(combo_style)

        self._method_combo = QComboBox(self)
        self._method_combo.addItems(list(ALLOWED_SUBSAMPLING_METHODS))
        self._method_combo.setCurrentText(self.DEFAULT_METHOD)
        self._method_combo.setToolTip("Chroma Subsampling Method")
        self._method_combo.setStyleSheet(combo_style)

        header.addWidget(self._mode_combo)
        header.addWidget(self._method_combo)
        layout.addLayout(header)

        # Badge track container so the blue pill floats cleanly above the handle
        self._badge_area = QWidget(self)
        self._badge_area.setFixedHeight(26)
        self._badge = QLabel(f"{self.DEFAULT_QUALITY}%", self._badge_area)
        self._badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._badge.setFixedSize(46, 22)
        self._badge.setStyleSheet(
            f"background-color: {PRIMARY_BLUE}; color: #FFFFFF; "
            "border-radius: 8px; font-size: 12px; font-weight: 700;"
        )
        layout.addWidget(self._badge_area)

        # Horizontal Slider
        self._slider = QSlider(Qt.Orientation.Horizontal, self)
        self._slider.setMinimum(1)
        self._slider.setMaximum(100)
        self._slider.setValue(self.DEFAULT_QUALITY)
        self._slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self._slider.setStyleSheet(
            f"""
            QSlider::groove:horizontal {{
                height: 6px;
                background: #E2E8F0;
                border-radius: 3px;
            }}
            QSlider::sub-page:horizontal {{
                background: {PRIMARY_BLUE};
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background: #BAE6FD;
                border: 2.5px solid {PRIMARY_BLUE};
                width: 18px;
                height: 18px;
                margin: -7px 0;
                border-radius: 11px;
            }}
            QSlider::handle:horizontal:hover {{
                background: #E0F2FE;
            }}
            """
        )
        self._slider.valueChanged.connect(self._on_value_changed)
        layout.addWidget(self._slider)

        # End labels
        labels_row = QHBoxLayout()
        labels_row.setContentsMargins(0, 0, 0, 0)
        left_lbl = QLabel("Lower Quality / Smaller File", self)
        left_lbl.setStyleSheet(f"color: {SECONDARY_TEXT}; font-size: 12px;")
        right_lbl = QLabel("Higher Quality / Larger File", self)
        right_lbl.setStyleSheet(f"color: {SECONDARY_TEXT}; font-size: 12px;")
        labels_row.addWidget(left_lbl)
        labels_row.addStretch(1)
        labels_row.addWidget(right_lbl)
        layout.addLayout(labels_row)

        self._position_badge()

    def value(self) -> int:
        return self._slider.value()

    def subsampling_mode(self) -> str:
        return self._mode_combo.currentText()

    def subsampling_method(self) -> str:
        return self._method_combo.currentText()

    def set_controls_enabled(self, enabled: bool) -> None:
        self._slider.setEnabled(enabled)
        self._mode_combo.setEnabled(enabled)
        self._method_combo.setEnabled(enabled)

    def reset(self) -> None:
        self._slider.setValue(self.DEFAULT_QUALITY)
        self._mode_combo.setCurrentText(self.DEFAULT_MODE)
        self._method_combo.setCurrentText(self.DEFAULT_METHOD)

    def _on_value_changed(self, val: int) -> None:
        self._badge.setText(f"{val}%")
        self._position_badge()
        self.quality_changed.emit(val)

    def _position_badge(self) -> None:
        span = self._slider.maximum() - self._slider.minimum()
        ratio = (self._slider.value() - self._slider.minimum()) / span if span else 0.0
        handle_w = 22
        usable = max(1, self._slider.width() - handle_w)
        center_x = int(handle_w / 2 + ratio * usable)
        badge_x = max(0, min(self._badge_area.width() - self._badge.width(), center_x - self._badge.width() // 2))
        self._badge.move(badge_x, 2)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._position_badge()
