"""Panel C: Stage heatmap / visual diagram card (supports real trace data)."""

from __future__ import annotations

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QSizePolicy,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from gui.data.pipeline_stages import PipelineStageData
from gui.styles.theme import CARD_BORDER, MUTED_TEXT, PRIMARY_BLUE, PRIMARY_TEXT, SECONDARY_TEXT, SUCCESS_GREEN


def _heat_color(norm: float) -> QColor:
    norm = max(0.0, min(1.0, norm))
    if norm > 0.75:
        return QColor("#FACC15")
    if norm > 0.50:
        return QColor("#4ADE80")
    if norm > 0.25:
        return QColor("#22D3EE")
    if norm > 0.08:
        return QColor("#2563EB")
    return QColor("#1E3A8A")


class _HeatmapCanvas(QWidget):
    """Custom QPainter canvas for heatmaps, zigzag traversal, and diagrams."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._kind = "fdct_heatmap"
        self._real_dct: np.ndarray | None = None
        self._zigzag_coords: list[tuple[int, int]] | None = None
        self.setMinimumSize(200, 170)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_illustrative(self, kind: str) -> None:
        self._kind = kind
        self._real_dct = None
        self._zigzag_coords = None
        self.update()

    def set_real_heatmap(self, dct_8x8: np.ndarray) -> None:
        self._kind = "real_heatmap"
        self._real_dct = dct_8x8
        self._zigzag_coords = None
        self.update()

    def set_real_zigzag(self, coords: list[tuple[int, int]]) -> None:
        self._kind = "real_zigzag"
        self._zigzag_coords = coords
        self._real_dct = None
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())

        if self._kind == "real_heatmap" and self._real_dct is not None:
            side = min(w - 66, h - 8)
            if side <= 20:
                p.end()
                return
            ox, oy = 4.0, (h - side) / 2.0
            cw, ch = side / 8.0, side / 8.0
            mags = np.abs(self._real_dct.astype(np.float64))
            max_val = float(np.max(mags)) if np.max(mags) > 0 else 1.0
            for r in range(8):
                for c in range(8):
                    # Log scaling makes both DC and AC magnitudes readable
                    norm = float(np.log1p(mags[r, c]) / np.log1p(max_val))
                    p.fillRect(QRectF(ox + c * cw, oy + r * ch, cw + 0.5, ch + 0.5), _heat_color(norm))

            bar_x, bar_w = ox + side + 10, 12.0
            bar_rect = QRectF(bar_x, oy, bar_w, side)
            grad = QLinearGradient(bar_x, oy, bar_x, oy + side)
            grad.setColorAt(0.0, QColor("#FACC15"))
            grad.setColorAt(0.35, QColor("#4ADE80"))
            grad.setColorAt(0.65, QColor("#22D3EE"))
            grad.setColorAt(1.0, QColor("#1E3A8A"))
            p.fillRect(bar_rect, grad)
            p.setPen(QPen(QColor("#64748B"), 1.0))
            p.drawRect(bar_rect)
            p.setPen(QColor(PRIMARY_TEXT))
            p.drawText(QRectF(bar_x + 16, oy - 4, 46, 16), Qt.AlignmentFlag.AlignLeft, f"{int(round(max_val))}")
            p.drawText(QRectF(bar_x + 16, oy + side / 2 - 8, 46, 16), Qt.AlignmentFlag.AlignLeft, f"{int(round(max_val / 2))}")
            p.drawText(QRectF(bar_x + 16, oy + side - 12, 46, 16), Qt.AlignmentFlag.AlignLeft, "0")
            p.end()
            return

        if self._kind == "real_zigzag" and self._zigzag_coords:
            side = min(w - 16, h - 16)
            ox, oy = (w - side) / 2.0, (h - side) / 2.0
            p.setPen(QPen(QColor(CARD_BORDER), 1.0))
            p.setBrush(QColor("#F8FAFC"))
            p.drawRect(QRectF(ox, oy, side, side))
            cw = side / 8.0
            for i in range(1, 8):
                p.drawLine(QPointF(ox + i * cw, oy), QPointF(ox + i * cw, oy + side))
                p.drawLine(QPointF(ox, oy + i * cw), QPointF(ox + side, oy + i * cw))
            path = QPainterPath()
            for idx, (r, c) in enumerate(self._zigzag_coords):
                px, py = ox + (c + 0.5) * cw, oy + (r + 0.5) * cw
                if idx == 0:
                    path.moveTo(px, py)
                else:
                    path.lineTo(px, py)
            p.setPen(QPen(QColor(PRIMARY_BLUE), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
            p.end()
            return

        if self._kind in ("fdct_heatmap", "quant_heatmap"):
            side = min(w - 66, h - 8)
            if side <= 20:
                p.end()
                return
            ox, oy = 4.0, (h - side) / 2.0
            cw, ch = side / 8.0, side / 8.0
            for r in range(8):
                for c in range(8):
                    norm = (
                        max(0.0, 1.0 - ((r + c) / 7.5) ** 0.75)
                        if self._kind == "fdct_heatmap"
                        else (1.0 if (r == 0 and c == 0) else (0.35 if r + c <= 2 else 0.0))
                    )
                    p.fillRect(QRectF(ox + c * cw, oy + r * ch, cw + 0.5, ch + 0.5), _heat_color(norm))
            bar_x, bar_w = ox + side + 10, 12.0
            bar_rect = QRectF(bar_x, oy, bar_w, side)
            grad = QLinearGradient(bar_x, oy, bar_x, oy + side)
            grad.setColorAt(0.0, QColor("#FACC15"))
            grad.setColorAt(0.35, QColor("#4ADE80"))
            grad.setColorAt(0.65, QColor("#22D3EE"))
            grad.setColorAt(1.0, QColor("#1E3A8A"))
            p.fillRect(bar_rect, grad)
            p.setPen(QPen(QColor("#64748B"), 1.0))
            p.drawRect(bar_rect)
            p.setPen(QColor(PRIMARY_TEXT))
            top_lbl = "1024" if self._kind == "fdct_heatmap" else "64"
            mid_lbl = "512" if self._kind == "fdct_heatmap" else "32"
            p.drawText(QRectF(bar_x + 16, oy - 4, 42, 16), Qt.AlignmentFlag.AlignLeft, top_lbl)
            p.drawText(QRectF(bar_x + 16, oy + side / 2 - 8, 42, 16), Qt.AlignmentFlag.AlignLeft, mid_lbl)
            p.drawText(QRectF(bar_x + 16, oy + side - 12, 42, 16), Qt.AlignmentFlag.AlignLeft, "0")
        elif self._kind == "ycbcr_planes":
            planes = [("Y (Luma)", "#64748B", "#E2E8F0"), ("Cb (Blue-diff)", "#0EA5E9", "#BAE6FD"), ("Cr (Red-diff)", "#EF4444", "#FECACA")]
            pw = (w - 24) / 3.0
            for i, (lbl, border_c, fill_c) in enumerate(planes):
                rx, ry = 6 + i * (pw + 6), (h - pw) / 2.0
                p.setPen(QPen(QColor(border_c), 1.5))
                p.setBrush(QColor(fill_c))
                p.drawRoundedRect(QRectF(rx, ry, pw, pw), 6, 6)
                p.setPen(QColor(PRIMARY_TEXT))
                p.drawText(QRectF(rx, ry + pw + 4, pw, 18), Qt.AlignmentFlag.AlignCenter, lbl)
        elif self._kind == "chroma_grid":
            half_w = (w - 24) / 2.0
            for idx, (title, cols) in enumerate([("4:4:4 (Full)", 4), ("4:2:2 (Half W)", 2)]):
                gx, gy, gs = 6 + idx * (half_w + 12), 28.0, min(half_w, h - 42)
                p.setPen(QColor(PRIMARY_TEXT))
                p.drawText(QRectF(gx, 4, half_w, 20), Qt.AlignmentFlag.AlignCenter, title)
                cw, ch = gs / cols, gs / 4
                for r in range(4):
                    for c in range(cols):
                        p.setPen(QPen(QColor("#FFFFFF"), 1.2))
                        p.setBrush(QColor(PRIMARY_BLUE if (r + c) % 2 == 0 else "#38BDF8"))
                        p.drawRect(QRectF(gx + c * cw, gy + r * ch, cw, ch))
        elif self._kind == "blocking_grid":
            side = min(w - 16, h - 16)
            ox, oy = (w - side) / 2.0, (h - side) / 2.0
            p.setPen(QPen(QColor(CARD_BORDER), 1.0))
            p.setBrush(QColor("#F0F9FF"))
            p.drawRect(QRectF(ox, oy, side, side))
            cw = side / 4.0
            p.setPen(QPen(QColor(PRIMARY_BLUE), 1.4))
            for i in range(1, 4):
                p.drawLine(QPointF(ox + i * cw, oy), QPointF(ox + i * cw, oy + side))
                p.drawLine(QPointF(ox, oy + i * cw), QPointF(ox + side, oy + i * cw))
            p.setPen(QColor(PRIMARY_TEXT))
            p.drawText(QRectF(ox, oy, cw, cw), Qt.AlignmentFlag.AlignCenter, "8×8")
        elif self._kind == "zigzag_path":
            side = min(w - 16, h - 16)
            ox, oy = (w - side) / 2.0, (h - side) / 2.0
            p.setPen(QPen(QColor(CARD_BORDER), 1.0))
            p.setBrush(QColor("#F8FAFC"))
            p.drawRect(QRectF(ox, oy, side, side))
            cw = side / 4.0
            for i in range(1, 4):
                p.drawLine(QPointF(ox + i * cw, oy), QPointF(ox + i * cw, oy + side))
                p.drawLine(QPointF(ox, oy + i * cw), QPointF(ox + side, oy + i * cw))
            pts = [(0, 0), (1, 0), (0, 1), (0, 2), (1, 1), (2, 0), (3, 0), (2, 1), (1, 2), (0, 3), (1, 3), (2, 2), (3, 1), (3, 2), (2, 3), (3, 3)]
            path = QPainterPath()
            for idx, (cx, cy) in enumerate(pts):
                px, py = ox + (cx + 0.5) * cw, oy + (cy + 0.5) * cw
                path.moveTo(px, py) if idx == 0 else path.lineTo(px, py)
            p.setPen(QPen(QColor(PRIMARY_BLUE), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
        elif self._kind == "rle_bars":
            p.setPen(QColor(SECONDARY_TEXT))
            p.drawText(QRectF(8, 12, w - 16, 20), Qt.AlignmentFlag.AlignLeft, "Uncompressed (64 coefficients)")
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#CBD5E1"))
            p.drawRoundedRect(QRectF(8, 36, w - 16, 18), 5, 5)
            p.setPen(QColor(SECONDARY_TEXT))
            p.drawText(QRectF(8, 76, w - 16, 20), Qt.AlignmentFlag.AlignLeft, "RLE Tokens (DC + AC pairs + EOB)")
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(SUCCESS_GREEN))
            p.drawRoundedRect(QRectF(8, 100, (w - 16) * 0.24, 18), 5, 5)
        elif self._kind == "huffman_tree":
            nodes = [(w * 0.5, 22), (w * 0.28, 72), (w * 0.72, 72), (w * 0.16, 128), (w * 0.40, 128), (w * 0.60, 128), (w * 0.84, 128)]
            edges = [(0, 1, "0"), (0, 2, "1"), (1, 3, "0"), (1, 4, "1"), (2, 5, "0"), (2, 6, "1")]
            p.setPen(QPen(QColor(PRIMARY_BLUE), 1.8))
            for a, b, bit in edges:
                p.drawLine(QPointF(*nodes[a]), QPointF(*nodes[b]))
                mx, my = (nodes[a][0] + nodes[b][0]) / 2.0, (nodes[a][1] + nodes[b][1]) / 2.0
                p.drawText(QRectF(mx - 8, my - 10, 16, 16), Qt.AlignmentFlag.AlignCenter, bit)
            p.setBrush(QColor(PRIMARY_BLUE))
            for nx, ny in nodes:
                p.drawEllipse(QPointF(nx, ny), 7, 7)

        p.end()


class StageHeatmapVisualization(QFrame):
    """Panel C card showing heatmaps, channel planes, matrices, or bitstreams."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(6)
        icon = QLabel("▤", self)
        icon.setStyleSheet(f"color: {PRIMARY_BLUE}; font-size: 15px; font-weight: 700;")
        self._title_label = QLabel("DCT Coefficient Heatmap", self)
        self._title_label.setObjectName("SectionTitle")
        header.addWidget(icon)
        header.addWidget(self._title_label)
        header.addStretch(1)
        layout.addLayout(header)

        self._stack = QStackedLayout()
        layout.addLayout(self._stack, 1)

        # Page 0: QPainter canvas
        self._canvas = _HeatmapCanvas(self)
        self._stack.addWidget(self._canvas)

        # Page 1: 3-channel grayscale planes (Stage 1)
        planes_wrap = QWidget(self)
        planes_layout = QHBoxLayout(planes_wrap)
        planes_layout.setContentsMargins(0, 0, 0, 0)
        planes_layout.setSpacing(6)
        self._plane_labels: list[tuple[QLabel, QLabel]] = []
        for _ in range(3):
            col = QVBoxLayout()
            img_lbl = QLabel(planes_wrap)
            img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cap_lbl = QLabel(planes_wrap)
            cap_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cap_lbl.setStyleSheet(f"color: {SECONDARY_TEXT}; font-size: 10.5px;")
            col.addWidget(img_lbl, 1)
            col.addWidget(cap_lbl)
            planes_layout.addLayout(col, 1)
            self._plane_labels.append((img_lbl, cap_lbl))
        self._stack.addWidget(planes_wrap)

        # Page 2: Dual pixmaps (Stage 2 Cr before vs after)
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

        # Page 3: 8x8 Matrix grid (Stage 3 shifted block / Stage 5 quantized block)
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

        # Page 4: Scrollable text / bitstream view (Stage 7 summary / Stage 8 bitstream)
        self._text_view = QPlainTextEdit(self)
        self._text_view.setReadOnly(True)
        self._text_view.setStyleSheet(
            f"QPlainTextEdit {{ background-color: #F8FAFC; color: {PRIMARY_TEXT}; "
            f"font-family: Consolas, monospace; font-size: 11px; "
            f"border: 1px solid {CARD_BORDER}; border-radius: 6px; padding: 6px; }}"
        )
        self._stack.addWidget(self._text_view)

    def set_stage(self, stage: PipelineStageData) -> None:
        self._title_label.setText(stage.heatmap_title)
        self._stack.setCurrentIndex(0)
        self._canvas.set_illustrative(stage.heatmap_kind)

    def show_real_heatmap(self, title: str, dct_8x8: np.ndarray) -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(0)
        self._canvas.set_real_heatmap(dct_8x8)

    def show_real_zigzag(self, title: str, coords: list[tuple[int, int]]) -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(0)
        self._canvas.set_real_zigzag(coords)

    def show_channel_planes(
        self,
        title: str,
        planes: list[tuple[str, QPixmap]],
    ) -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(1)
        for idx, (lbl_text, pix) in enumerate(planes[:3]):
            img_lbl, cap_lbl = self._plane_labels[idx]
            img_lbl.setPixmap(
                pix.scaled(90, 120, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )
            cap_lbl.setText(lbl_text)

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

    def show_real_matrix(
        self,
        title: str,
        rows_8x8: list[list[str]],
        highlight_zeros: bool = False,
    ) -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(3)
        for r in range(8):
            for c in range(8):
                val = rows_8x8[r][c]
                cell = self._matrix_cells[r][c]
                cell.setText(val)
                is_zero = val in ("0", "0.0", "-0.0")
                if highlight_zeros and is_zero:
                    bg, fg = "#F1F5F9", MUTED_TEXT
                else:
                    bg, fg = "#FFFFFF", PRIMARY_TEXT
                cell.setStyleSheet(
                    f"background-color: {bg}; color: {fg}; font-size: 10.5px; "
                    f"font-weight: {'600' if not is_zero else '400'}; border: 1px solid {CARD_BORDER}; border-radius: 3px;"
                )

    def show_scrollable_text(self, title: str, text: str) -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(4)
        self._text_view.setPlainText(text)
