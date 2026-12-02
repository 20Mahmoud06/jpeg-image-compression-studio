"""Panel A: Stage input visualization card (supports real trace data and illustrative fallback)."""

from __future__ import annotations

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from gui.data.pipeline_stages import PipelineStageData
from gui.styles.theme import CARD_BORDER, MUTED_TEXT, PRIMARY_BLUE, PRIMARY_TEXT, SECONDARY_TEXT

_SAMPLE_BLOCK_GRAY = [
    [168, 172, 160, 145, 130, 118, 104, 96],
    [164, 166, 154, 138, 125, 110, 98, 90],
    [156, 152, 140, 126, 112, 98, 86, 78],
    [142, 136, 124, 110, 98, 84, 72, 66],
    [128, 122, 110, 96, 84, 72, 62, 56],
    [114, 108, 96, 82, 70, 60, 52, 46],
    [102, 95, 84, 72, 60, 50, 44, 38],
    [90, 84, 74, 62, 52, 42, 36, 32],
]


class _InputCanvas(QWidget):
    """Custom QPainter canvas for illustrative or real block/grid/image rendering."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._kind = "fdct_block"
        self._real_block: np.ndarray | None = None
        self._real_pixmap: QPixmap | None = None
        self._highlight_block: tuple[int, int, int, int] | None = None  # (row, col, rows_total, cols_total)
        self.setMinimumSize(170, 170)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_illustrative(self, kind: str) -> None:
        self._kind = kind
        self._real_block = None
        self._real_pixmap = None
        self._highlight_block = None
        self.update()

    def set_real_block(self, block_8x8: np.ndarray) -> None:
        self._kind = "real_block"
        self._real_block = block_8x8
        self._real_pixmap = None
        self._highlight_block = None
        self.update()

    def set_real_pixmap(
        self,
        pixmap: QPixmap,
        highlight_block: tuple[int, int, int, int] | None = None,
    ) -> None:
        self._kind = "real_pixmap"
        self._real_pixmap = pixmap
        self._real_block = None
        self._highlight_block = highlight_block
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self._kind == "real_pixmap" and self._real_pixmap is not None:
            avail = QRectF(4, 4, self.width() - 8, self.height() - 8)
            scaled = self._real_pixmap.scaled(
                avail.size().toSize(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            ox = (self.width() - scaled.width()) / 2.0
            oy = (self.height() - scaled.height()) / 2.0
            p.drawPixmap(int(ox), int(oy), scaled)
            if self._highlight_block is not None:
                br, bc, rows_t, cols_t = self._highlight_block
                cw = scaled.width() / max(1, cols_t)
                ch = scaled.height() / max(1, rows_t)
                p.setPen(QPen(QColor(PRIMARY_BLUE), 2.5))
                p.setBrush(QColor(14, 165, 233, 60))
                p.drawRect(QRectF(ox + bc * cw, oy + br * ch, cw, ch))
            p.end()
            return

        side = min(self.width(), self.height()) - 12
        if side <= 20:
            p.end()
            return
        ox = (self.width() - side) / 2.0
        oy = (self.height() - side) / 2.0
        area = QRectF(ox, oy, side, side)

        if self._kind == "real_block" and self._real_block is not None:
            cw, ch = side / 8.0, side / 8.0
            for r in range(8):
                for c in range(8):
                    v = int(max(0, min(255, round(float(self._real_block[r][c])))))
                    p.fillRect(QRectF(ox + c * cw, oy + r * ch, cw + 0.5, ch + 0.5), QColor(v, v, v))
            p.setPen(QPen(QColor("#CBD5E1"), 0.8))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(area)
            p.end()
            return

        if self._kind == "rgb_channels":
            bars = [("R", "#EF4444", 0.78), ("G", "#10B981", 0.56), ("B", "#0EA5E9", 0.42)]
            row_h = side / 4.0
            for idx, (lbl, col, frac) in enumerate(bars):
                y = oy + (idx + 0.5) * row_h
                p.setPen(QColor(PRIMARY_TEXT))
                p.drawText(QRectF(ox, y, 22, 22), Qt.AlignmentFlag.AlignCenter, lbl)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#E2E8F0"))
                p.drawRoundedRect(QRectF(ox + 28, y + 3, side - 34, 16), 5, 5)
                p.setBrush(QColor(col))
                p.drawRoundedRect(QRectF(ox + 28, y + 3, (side - 34) * frac, 16), 5, 5)
        elif self._kind == "chroma_input":
            p.setPen(QPen(QColor("#94A3B8"), 1.0))
            cols, rows = 4, 4
            cw, ch = side / cols, side / rows
            for r in range(rows):
                for c in range(cols):
                    p.setBrush(QColor("#BAE6FD" if (r + c) % 2 == 0 else "#7DD3FC"))
                    p.drawRect(QRectF(ox + c * cw, oy + r * ch, cw, ch))
        elif self._kind in ("blocking_input", "zigzag_input"):
            cw, ch = side / 8.0, side / 8.0
            for r in range(8):
                for c in range(8):
                    v = 235 if (self._kind == "zigzag_input" and r + c < 3) else max(40, 220 - (r + c) * 14)
                    p.fillRect(QRectF(ox + c * cw, oy + r * ch, cw, ch), QColor(v, v, v))
            p.setPen(QPen(QColor(PRIMARY_BLUE if self._kind == "blocking_input" else "#CBD5E1"), 1.0))
            for i in range(9):
                p.drawLine(QPointF(ox + i * cw, oy), QPointF(ox + i * cw, oy + side))
                p.drawLine(QPointF(ox, oy + i * ch), QPointF(ox + side, oy + i * ch))
        elif self._kind in ("fdct_block", "quant_input"):
            cw, ch = side / 8.0, side / 8.0
            for r in range(8):
                for c in range(8):
                    v = _SAMPLE_BLOCK_GRAY[r][c] if self._kind == "fdct_block" else (240 if (r == 0 and c == 0) else max(30, 170 - (r + c) * 20))
                    p.fillRect(QRectF(ox + c * cw, oy + r * ch, cw + 0.5, ch + 0.5), QColor(v, v, v))
            p.setPen(QPen(QColor("#CBD5E1"), 0.8))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(area)
        elif self._kind == "rle_input":
            vals = ["64", "-1", "-1", "1", "1", "1", "0", "0", "0", "0", "..."]
            box_w, box_h = (side - 8) / 4.0, 28.0
            for i, val in enumerate(vals):
                r, c = divmod(i, 4)
                bx, by = ox + 4 + c * box_w, oy + 24 + r * (box_h + 8)
                p.setPen(QPen(QColor(CARD_BORDER), 1.0))
                p.setBrush(QColor("#F8FAFC" if val != "0" else "#EFF6FF"))
                p.drawRoundedRect(QRectF(bx + 2, by, box_w - 4, box_h), 4, 4)
                p.setPen(QColor(PRIMARY_TEXT))
                p.drawText(QRectF(bx + 2, by, box_w - 4, box_h), Qt.AlignmentFlag.AlignCenter, val)
        elif self._kind == "huffman_input":
            bars = [("EOB", 0.85), ("(0,±1)", 0.58), ("(0,±2)", 0.34), ("(1,±1)", 0.22)]
            row_h = side / 5.0
            for idx, (lbl, frac) in enumerate(bars):
                y = oy + (idx + 0.5) * row_h
                p.setPen(QColor(PRIMARY_TEXT))
                p.drawText(QRectF(ox, y, 44, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, lbl)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(PRIMARY_BLUE))
                p.drawRoundedRect(QRectF(ox + 48, y + 3, (side - 52) * frac, 14), 4, 4)

        p.end()


class StageInputVisualization(QFrame):
    """Panel A card showing the selected stage's input representation."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(6)
        icon = QLabel("◩", self)
        icon.setStyleSheet(f"color: {PRIMARY_BLUE}; font-size: 15px; font-weight: 700;")
        self._title_label = QLabel("Input Block (8 × 8)", self)
        self._title_label.setObjectName("SectionTitle")
        header.addWidget(icon)
        header.addWidget(self._title_label)
        header.addStretch(1)
        layout.addLayout(header)

        self._stack = QStackedLayout()
        layout.addLayout(self._stack, 1)

        # Page 0: QPainter canvas
        self._canvas = _InputCanvas(self)
        self._stack.addWidget(self._canvas)

        # Page 1: 8x8 Matrix grid (used e.g. for Stage 5 FDCT input matrix)
        matrix_wrap = QWidget(self)
        self._matrix_grid = QGridLayout(matrix_wrap)
        self._matrix_grid.setContentsMargins(0, 0, 0, 0)
        self._matrix_grid.setSpacing(2)
        self._matrix_cells: list[list[QLabel]] = []
        for r in range(8):
            row_cells: list[QLabel] = []
            for c in range(8):
                cell = QLabel("0", matrix_wrap)
                cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
                cell.setMinimumSize(24, 22)
                self._matrix_grid.addWidget(cell, r, c)
                row_cells.append(cell)
            self._matrix_cells.append(row_cells)
        self._stack.addWidget(matrix_wrap)

        # Page 2: Dual image comparison (e.g. Cb before vs after subsampling)
        dual_wrap = QWidget(self)
        dual_layout = QVBoxLayout(dual_wrap)
        dual_layout.setContentsMargins(0, 0, 0, 0)
        dual_layout.setSpacing(6)
        self._dual_top_lbl = QLabel(dual_wrap)
        self._dual_top_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._dual_top_lbl.setStyleSheet(f"color: {SECONDARY_TEXT}; font-size: 11px;")
        self._dual_top_img = QLabel(dual_wrap)
        self._dual_top_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._dual_bot_lbl = QLabel(dual_wrap)
        self._dual_bot_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._dual_bot_lbl.setStyleSheet(f"color: {SECONDARY_TEXT}; font-size: 11px;")
        self._dual_bot_img = QLabel(dual_wrap)
        self._dual_bot_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dual_layout.addWidget(self._dual_top_lbl)
        dual_layout.addWidget(self._dual_top_img, 1)
        dual_layout.addWidget(self._dual_bot_lbl)
        dual_layout.addWidget(self._dual_bot_img, 1)
        self._stack.addWidget(dual_wrap)

        # Page 3: Scrollable text/sequence view (e.g. RLE input / Huffman symbols)
        text_scroll = QScrollArea(self)
        text_scroll.setWidgetResizable(True)
        text_scroll.setFrameShape(QFrame.Shape.NoFrame)
        text_scroll.setStyleSheet(
            f"QScrollArea {{ background-color: #F8FAFC; border: 1px solid {CARD_BORDER}; border-radius: 6px; }}"
        )
        self._text_box = QLabel(text_scroll)
        self._text_box.setWordWrap(True)
        self._text_box.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._text_box.setStyleSheet(
            f"background-color: #F8FAFC; color: {PRIMARY_TEXT}; font-size: 11.5px; padding: 8px;"
        )
        text_scroll.setWidget(self._text_box)
        self._stack.addWidget(text_scroll)

        self._caption = QLabel("", self)
        self._caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._caption.setStyleSheet(f"color: {MUTED_TEXT}; font-size: 11px;")
        self._caption.setVisible(False)
        layout.addWidget(self._caption)

    def set_stage(self, stage: PipelineStageData) -> None:
        self._title_label.setText(stage.input_title)
        self._caption.setVisible(False)
        self._stack.setCurrentIndex(0)
        self._canvas.set_illustrative(stage.input_kind)

    def show_real_block(self, title: str, block_8x8: np.ndarray, caption: str = "") -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(0)
        self._canvas.set_real_block(block_8x8)
        self._set_caption(caption)

    def show_real_pixmap(
        self,
        title: str,
        pixmap: QPixmap,
        caption: str = "",
        highlight_block: tuple[int, int, int, int] | None = None,
    ) -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(0)
        self._canvas.set_real_pixmap(pixmap, highlight_block=highlight_block)
        self._set_caption(caption)

    def show_real_matrix(self, title: str, rows_8x8: list[list[str]], caption: str = "") -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(1)
        for r in range(8):
            for c in range(8):
                val = rows_8x8[r][c]
                cell = self._matrix_cells[r][c]
                cell.setText(val)
                is_dc = r == 0 and c == 0
                bg = "#EFF6FF" if is_dc else "#FFFFFF"
                fg = PRIMARY_TEXT if val != "0" else MUTED_TEXT
                cell.setStyleSheet(
                    f"background-color: {bg}; color: {fg}; font-size: 10.5px; "
                    f"font-weight: {'700' if is_dc else '500'}; border: 1px solid {CARD_BORDER}; border-radius: 3px;"
                )
        self._set_caption(caption)

    def show_dual_pixmaps(
        self,
        title: str,
        top_label: str,
        top_pixmap: QPixmap,
        bot_label: str,
        bot_pixmap: QPixmap,
    ) -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(2)
        self._dual_top_lbl.setText(top_label)
        self._dual_top_img.setPixmap(
            top_pixmap.scaled(200, 72, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        )
        self._dual_bot_lbl.setText(bot_label)
        self._dual_bot_img.setPixmap(
            bot_pixmap.scaled(200, 72, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        )
        self._caption.setVisible(False)

    def show_text(self, title: str, body: str, caption: str = "") -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(3)
        self._text_box.setText(body)
        self._set_caption(caption)

    def _set_caption(self, caption: str) -> None:
        self._caption.setText(caption)
        self._caption.setVisible(bool(caption))
