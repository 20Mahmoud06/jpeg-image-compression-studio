"""Selected-stage blue gradient information banner."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from gui.data.pipeline_stages import PipelineStageData


def _make_banner_icon(stage_number: int, size: int = 40) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = float(size)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 255, 48))
    p.drawRoundedRect(QRectF(0, 0, s, s), 9, 9)

    p.setPen(QPen(QColor("#FFFFFF"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)

    if stage_number in (1, 2):
        p.drawEllipse(QRectF(s * 0.24, s * 0.26, s * 0.34, s * 0.34))
        p.drawEllipse(QRectF(s * 0.42, s * 0.40, s * 0.34, s * 0.34))
    elif stage_number in (3, 5, 6):
        p.drawRoundedRect(QRectF(s * 0.24, s * 0.24, s * 0.52, s * 0.52), 3, 3)
        p.drawLine(QPointF(s * 0.50, s * 0.24), QPointF(s * 0.50, s * 0.76))
        p.drawLine(QPointF(s * 0.24, s * 0.50), QPointF(s * 0.76, s * 0.50))
    else:
        wave = QPainterPath()
        wave.moveTo(s * 0.20, s * 0.62)
        wave.lineTo(s * 0.38, s * 0.36)
        wave.lineTo(s * 0.56, s * 0.66)
        wave.lineTo(s * 0.78, s * 0.32)
        p.drawPath(wave)

    p.end()
    return pixmap


class StageInfoBanner(QFrame):
    """Wide blue gradient banner showing active stage title and summary."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(64)
        self.setStyleSheet(
            """
            StageInfoBanner {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #0284C7,
                    stop: 0.55 #0EA5E9,
                    stop: 1 #38BDF8
                );
                border-radius: 10px;
            }
            """
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 10, 18, 10)
        layout.setSpacing(14)

        self._icon_label = QLabel(self)
        self._icon_label.setFixedSize(40, 40)
        self._icon_label.setStyleSheet("background: transparent;")

        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        self._title_label = QLabel(self)
        self._title_label.setStyleSheet(
            "color: #FFFFFF; font-size: 16px; font-weight: 700; background: transparent;"
        )

        self._desc_label = QLabel(self)
        self._desc_label.setStyleSheet(
            "color: #E0F2FE; font-size: 12.5px; font-weight: 400; background: transparent;"
        )

        text_col.addWidget(self._title_label)
        text_col.addWidget(self._desc_label)

        layout.addWidget(self._icon_label)
        layout.addLayout(text_col, 1)

    def set_stage(self, stage: PipelineStageData) -> None:
        self._icon_label.setPixmap(_make_banner_icon(stage.number, 40))
        self._title_label.setText(stage.banner_title)
        self._desc_label.setText(stage.banner_description)
