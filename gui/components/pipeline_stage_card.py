"""Clickable pipeline stage card widget with status badge and thumbnail."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QLinearGradient, QMouseEvent, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from gui.data.pipeline_stages import PipelineStageData
from gui.styles.theme import CARD_BG, CARD_BORDER, PRIMARY_BLUE, PRIMARY_TEXT, SUCCESS_GREEN


class _StatusDot(QWidget):
    """Top-right status badge: completed check, active play, or upcoming dot."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(20, 20)
        self._state = "upcoming"

    def set_state(self, state: str) -> None:
        self._state = state
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(1, 1, 18, 18)

        if self._state == "completed":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(SUCCESS_GREEN))
            p.drawEllipse(r)
            p.setPen(QPen(QColor("#FFFFFF"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawLine(QPointF(5.5, 10.2), QPointF(8.5, 13.2))
            p.drawLine(QPointF(8.5, 13.2), QPointF(14.5, 6.8))
        elif self._state == "active":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(PRIMARY_BLUE))
            p.drawEllipse(r)
            tri = QPainterPath()
            tri.moveTo(8.0, 6.0)
            tri.lineTo(14.0, 10.0)
            tri.lineTo(8.0, 14.0)
            tri.closeSubpath()
            p.setBrush(QColor("#FFFFFF"))
            p.drawPath(tri)
        else:
            p.setPen(QPen(QColor("#CBD5E1"), 1.5))
            p.setBrush(QColor("#F1F5F9"))
            p.drawEllipse(r)
        p.end()


class _StageThumbnail(QWidget):
    """Lightweight QPainter thumbnail illustrating each pipeline stage."""

    def __init__(self, stage_number: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._stage = stage_number
        self.setFixedSize(86, 52)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())
        rect = QRectF(1, 1, w - 2, h - 2)

        clip = QPainterPath()
        clip.addRoundedRect(rect, 6, 6)
        p.setClipPath(clip)

        if self._stage in (1, 2, 3):
            # Colorful image swatch (blurred for 2, gridded for 3)
            grad = QLinearGradient(0, 0, w, h)
            grad.setColorAt(0.0, QColor("#EF4444" if self._stage != 2 else "#F87171"))
            grad.setColorAt(0.45, QColor("#F59E0B" if self._stage != 2 else "#FBBF24"))
            grad.setColorAt(0.75, QColor("#10B981" if self._stage != 2 else "#6EE7B7"))
            grad.setColorAt(1.0, QColor("#0EA5E9" if self._stage != 2 else "#7DD3FC"))
            p.fillRect(rect, grad)
            if self._stage == 3:
                p.setPen(QPen(QColor("#FFFFFF"), 1.0))
                p.setOpacity(0.75)
                for i in range(1, 6):
                    p.drawLine(QPointF(w * i / 6, 0), QPointF(w * i / 6, h))
                for j in range(1, 4):
                    p.drawLine(QPointF(0, h * j / 4), QPointF(w, h * j / 4))
                p.setOpacity(1.0)
        elif self._stage in (4, 5):
            # 8x8 grayscale block / quantized block
            cols, rows = 8, 5
            cw, ch = w / cols, h / rows
            for r in range(rows):
                for c in range(cols):
                    if self._stage == 4:
                        val = int(230 - (r * 25 + c * 22))
                    else:
                        val = 235 if (r == 0 and c == 0) else (150 if (r + c) < 3 else 65)
                    val = max(35, min(245, val))
                    p.fillRect(QRectF(c * cw, r * ch, cw + 0.5, ch + 0.5), QColor(val, val, val))
        elif self._stage == 6:
            p.fillRect(rect, QColor("#F8FAFC"))
            p.setPen(QPen(QColor("#CBD5E1"), 1.0))
            for i in range(1, 4):
                p.drawLine(QPointF(w * i / 4, 4), QPointF(w * i / 4, h - 4))
                p.drawLine(QPointF(6, h * i / 4), QPointF(w - 6, h * i / 4))
            p.setPen(QPen(QColor(PRIMARY_BLUE), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            zz = QPainterPath()
            zz.moveTo(12, 10)
            zz.lineTo(34, 10)
            zz.lineTo(12, 24)
            zz.lineTo(12, 38)
            zz.lineTo(54, 10)
            zz.lineTo(72, 10)
            zz.lineTo(34, 42)
            zz.lineTo(72, 42)
            p.drawPath(zz)
        elif self._stage == 7:
            p.fillRect(rect, QColor("#F8FAFC"))
            p.setPen(QColor(PRIMARY_TEXT))
            font = p.font()
            font.setPointSize(8)
            font.setBold(True)
            p.setFont(font)
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, "(0, 0, 3),\n(1, 5),\n(EOB)")
        elif self._stage == 8:
            p.fillRect(rect, QColor("#F8FAFC"))
            p.setPen(QPen(QColor(PRIMARY_BLUE), 1.6))
            nodes = [(w * 0.5, 10), (w * 0.3, 26), (w * 0.7, 26), (w * 0.2, 42), (w * 0.4, 42), (w * 0.6, 42), (w * 0.8, 42)]
            edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)]
            for a, b in edges:
                p.drawLine(QPointF(*nodes[a]), QPointF(*nodes[b]))
            p.setBrush(QColor(PRIMARY_BLUE))
            for nx, ny in nodes:
                p.drawEllipse(QPointF(nx, ny), 3.2, 3.2)

        p.setClipping(False)
        p.setPen(QPen(QColor(CARD_BORDER), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(rect, 6, 6)
        p.end()


class PipelineStageCard(QFrame):
    """Clickable card representing one of the 8 JPEG pipeline stages."""

    stage_clicked = pyqtSignal(int)

    def __init__(self, stage: PipelineStageData, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.stage = stage
        self.setFixedSize(116, 146)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        # Top row: centered number badge + top-right status dot
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        spacer = QWidget(self)
        spacer.setFixedSize(20, 20)

        self._num_badge = QLabel(str(stage.number), self)
        self._num_badge.setFixedSize(24, 24)
        self._num_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._status_dot = _StatusDot(self)

        top_row.addWidget(spacer)
        top_row.addStretch(1)
        top_row.addWidget(self._num_badge)
        top_row.addStretch(1)
        top_row.addWidget(self._status_dot)
        layout.addLayout(top_row)

        # Stage title
        self._title_label = QLabel(stage.name, self)
        self._title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title_label.setWordWrap(True)
        self._title_label.setFixedHeight(32)
        layout.addWidget(self._title_label)

        # Thumbnail
        thumb_row = QHBoxLayout()
        thumb_row.setContentsMargins(0, 0, 0, 0)
        thumb_row.addStretch(1)
        thumb_row.addWidget(_StageThumbnail(stage.number, self))
        thumb_row.addStretch(1)
        layout.addLayout(thumb_row)

        self.set_state("upcoming")

    def set_state(self, state: str) -> None:
        """Update visual style for 'completed', 'active', or 'upcoming'."""
        self._status_dot.set_state(state)
        if state == "active":
            self.setStyleSheet(
                f"PipelineStageCard {{ background-color: #F0F9FF; border: 2px solid {PRIMARY_BLUE}; border-radius: 10px; }}"
            )
            self._num_badge.setStyleSheet(
                f"background-color: {PRIMARY_BLUE}; color: #FFFFFF; border-radius: 12px; font-size: 12px; font-weight: 700;"
            )
            self._title_label.setStyleSheet(
                f"color: {PRIMARY_TEXT}; font-size: 11px; font-weight: 700; border: none; background: transparent;"
            )
        else:
            self.setStyleSheet(
                f"PipelineStageCard {{ background-color: {CARD_BG}; border: 1px solid {CARD_BORDER}; border-radius: 10px; }}"
                f"PipelineStageCard:hover {{ border-color: #93C5FD; background-color: #F8FAFC; }}"
            )
            self._num_badge.setStyleSheet(
                "background-color: #E2E8F0; color: #334155; border-radius: 12px; font-size: 12px; font-weight: 700;"
            )
            self._title_label.setStyleSheet(
                f"color: {PRIMARY_TEXT}; font-size: 11px; font-weight: 600; border: none; background: transparent;"
            )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.stage_clicked.emit(self.stage.number)
        super().mousePressEvent(event)
