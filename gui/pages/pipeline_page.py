"""Interactive JPEG Pipeline Visualization Page backed by real compression traces."""

from __future__ import annotations

from typing import Any

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from gui.app.application_state import ApplicationState, CompressionResultState
from gui.components.about_step_panel import AboutStepPanel
from gui.components.icons import make_reset_icon
from gui.components.pipeline_progress import PipelineProgressBar
from gui.components.pipeline_stage_selector import PipelineStageSelector
from gui.components.stage_heatmap_visualization import StageHeatmapVisualization
from gui.components.stage_info_banner import StageInfoBanner
from gui.components.stage_input_visualization import StageInputVisualization
from gui.components.stage_matrix_visualization import StageMatrixVisualization
from gui.data.pipeline_stages import PIPELINE_STAGES, PipelineStageData
from gui.services.backend_service import (
    analyze_block_entropy,
    backend_zigzag_coords,
    numpy_gray_to_qimage,
    numpy_rgb_to_qimage,
)
from gui.styles.theme import CARD_BG, CARD_BORDER, MUTED_TEXT, PRIMARY_BLUE, PRIMARY_TEXT, SECONDARY_TEXT


def _make_pipeline_header_icon(size: int = 44) -> QPixmap:
    """Draw a blue hierarchy/pipeline icon for the page header."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = float(size)
    p.setPen(
        QPen(
            QColor("#0284C7"),
            2.0,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(s * 0.36, s * 0.10, s * 0.28, s * 0.22), 3, 3)
    p.drawLine(QPointF(s * 0.50, s * 0.32), QPointF(s * 0.50, s * 0.48))
    p.drawLine(QPointF(s * 0.20, s * 0.48), QPointF(s * 0.80, s * 0.48))
    for cx in (0.20, 0.50, 0.80):
        p.drawLine(QPointF(s * cx, s * 0.48), QPointF(s * cx, s * 0.62))
        p.drawRoundedRect(QRectF(s * (cx - 0.11), s * 0.62, s * 0.22, s * 0.20), 3, 3)
    p.end()
    return pixmap


def _format_float_matrix(mat: Any, decimals: int = 1) -> list[list[str]]:
    rows: list[list[str]] = []
    for row in mat:
        formatted_row = []
        for v in row:
            val = float(v)
            if abs(val - round(val)) < 1e-3:
                formatted_row.append(str(int(round(val))))
            else:
                formatted_row.append(f"{val:.{decimals}f}")
        rows.append(formatted_row)
    return rows


def _format_int_matrix(mat: Any) -> list[list[str]]:
    return [[str(int(round(float(v)))) for v in row] for row in mat]


class PipelinePage(QWidget):
    """Interactive 8-stage JPEG Pipeline Visualization Page."""

    DEFAULT_STAGE = 4  # FDCT selected by default

    def __init__(
        self,
        app_state: ApplicationState | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._app_state = app_state or ApplicationState(self)
        self._stages_by_num = {s.number: s for s in PIPELINE_STAGES}
        self._current_stage = self.DEFAULT_STAGE
        self._selected_channel = "Y"
        self._selected_block_idx = 0
        self._zigzag_coords = backend_zigzag_coords()

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 14)
        root.setSpacing(10)

        # 1. Header row
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        header_icon = QLabel(self)
        header_icon.setPixmap(_make_pipeline_header_icon(44))

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("JPEG Pipeline", self)
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Step-by-step visualization of the JPEG compression process", self
        )
        subtitle.setObjectName("PageSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)

        self._context_badge = QLabel("Illustrative Visualization", self)
        self._context_badge.setStyleSheet(
            f"background-color: #F1F5F9; color: {MUTED_TEXT}; "
            f"border: 1px solid {CARD_BORDER}; border-radius: 8px; "
            "padding: 6px 12px; font-size: 12px; font-weight: 600;"
        )

        self._reset_btn = QPushButton(" Reset Pipeline", self)
        self._reset_btn.setIcon(make_reset_icon(PRIMARY_TEXT, 17))
        self._reset_btn.setIconSize(QSize(17, 17))
        self._reset_btn.setFixedHeight(38)
        self._reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reset_btn.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {CARD_BG};
                color: {PRIMARY_TEXT};
                border: 1px solid #93C5FD;
                border-radius: 8px;
                padding: 6px 16px;
                font-size: 13.5px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: #EFF6FF;
                border-color: {PRIMARY_BLUE};
            }}
            """
        )
        self._reset_btn.clicked.connect(self.reset_pipeline)

        header_row.addWidget(header_icon)
        header_row.addLayout(title_col)
        header_row.addStretch(1)
        header_row.addWidget(self._context_badge)
        header_row.addWidget(self._reset_btn)
        root.addLayout(header_row)

        # 2. Horizontal 8-stage selector
        self.stage_selector = PipelineStageSelector(PIPELINE_STAGES, self)
        self.stage_selector.stage_selected.connect(self.select_stage)
        root.addWidget(self.stage_selector)

        # 3. Selected-stage banner + compact Channel/Block inspector bar
        self.info_banner = StageInfoBanner(self)
        root.addWidget(self.info_banner)

        self._inspector_bar = QWidget(self)
        insp_layout = QHBoxLayout(self._inspector_bar)
        insp_layout.setContentsMargins(2, 0, 2, 0)
        insp_layout.setSpacing(10)

        ch_lbl = QLabel("Channel:", self._inspector_bar)
        ch_lbl.setStyleSheet(f"color: {SECONDARY_TEXT}; font-size: 12px; font-weight: 600;")
        self._channel_combo = QComboBox(self._inspector_bar)
        self._channel_combo.addItems(["Y", "Cb", "Cr"])
        self._channel_combo.setFixedWidth(72)
        self._channel_combo.currentTextChanged.connect(self._on_channel_changed)

        blk_lbl = QLabel("8×8 Block:", self._inspector_bar)
        blk_lbl.setStyleSheet(f"color: {SECONDARY_TEXT}; font-size: 12px; font-weight: 600;")
        self._prev_block_btn = QPushButton("◀", self._inspector_bar)
        self._prev_block_btn.setFixedSize(28, 26)
        self._prev_block_btn.clicked.connect(lambda: self._step_block(-1))

        self._block_spin = QSpinBox(self._inspector_bar)
        self._block_spin.setMinimum(0)
        self._block_spin.setMaximum(0)
        self._block_spin.setFixedWidth(78)
        self._block_spin.valueChanged.connect(self._on_block_changed)

        self._next_block_btn = QPushButton("▶", self._inspector_bar)
        self._next_block_btn.setFixedSize(28, 26)
        self._next_block_btn.clicked.connect(lambda: self._step_block(1))

        self._block_coords_lbl = QLabel("", self._inspector_bar)
        self._block_coords_lbl.setStyleSheet(f"color: {MUTED_TEXT}; font-size: 12px;")

        insp_layout.addWidget(ch_lbl)
        insp_layout.addWidget(self._channel_combo)
        insp_layout.addSpacing(8)
        insp_layout.addWidget(blk_lbl)
        insp_layout.addWidget(self._prev_block_btn)
        insp_layout.addWidget(self._block_spin)
        insp_layout.addWidget(self._next_block_btn)
        insp_layout.addWidget(self._block_coords_lbl)
        insp_layout.addStretch(1)
        self._inspector_bar.setVisible(False)
        root.addWidget(self._inspector_bar)

        # 4. Four detail panels
        details_row = QHBoxLayout()
        details_row.setSpacing(12)

        self.input_panel = StageInputVisualization(self)
        arrow = QLabel("→", self)
        arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        arrow.setFixedWidth(16)
        arrow.setStyleSheet(
            f"color: {PRIMARY_BLUE}; font-size: 20px; font-weight: 700;"
        )
        self.matrix_panel = StageMatrixVisualization(self)
        self.heatmap_panel = StageHeatmapVisualization(self)
        self.about_panel = AboutStepPanel(self)

        details_row.addWidget(self.input_panel, 2)
        details_row.addWidget(arrow)
        details_row.addWidget(self.matrix_panel, 3)
        details_row.addWidget(self.heatmap_panel, 3)
        details_row.addWidget(self.about_panel, 2)
        root.addLayout(details_row, 1)

        # 5. Bottom progress and navigation
        self.progress_bar = PipelineProgressBar(self)
        self.progress_bar.previous_clicked.connect(self.go_previous)
        self.progress_bar.next_clicked.connect(self.go_next)
        root.addWidget(self.progress_bar)

        self._app_state.result_updated.connect(self._on_state_updated)
        self._app_state.state_cleared.connect(self._on_state_cleared)
        self.select_stage(self.DEFAULT_STAGE)

    @property
    def current_stage(self) -> int:
        return self._current_stage

    def _on_channel_changed(self, channel: str) -> None:
        self._selected_channel = channel
        self._selected_block_idx = 0
        self._sync_block_limits()
        self.select_stage(self._current_stage)

    def _on_block_changed(self, idx: int) -> None:
        self._selected_block_idx = idx
        self.select_stage(self._current_stage)

    def _step_block(self, delta: int) -> None:
        self._block_spin.setValue(self._block_spin.value() + delta)

    def _sync_block_limits(self) -> None:
        trace = self._app_state.current.trace
        if not trace:
            return
        comp = trace["components"][self._selected_channel]
        count = max(1, int(comp["block_count"]))
        self._block_spin.blockSignals(True)
        self._block_spin.setRange(0, count - 1)
        self._selected_block_idx = min(self._selected_block_idx, count - 1)
        self._block_spin.setValue(self._selected_block_idx)
        self._block_spin.blockSignals(False)

        bpr = max(1, int(comp["blocks_per_row"]))
        br, bc = divmod(self._selected_block_idx, bpr)
        self._block_coords_lbl.setText(
            f"Block {self._selected_block_idx + 1} of {count} • Row {br}, Col {bc}"
        )
        self._prev_block_btn.setEnabled(self._selected_block_idx > 0)
        self._next_block_btn.setEnabled(self._selected_block_idx < count - 1)

    def _on_state_updated(self, state: CompressionResultState) -> None:
        name = (
            state.original_path.name
            if state.original_path is not None
            else (state.saved_jics_path.name if state.saved_jics_path else "JICS")
        )
        if state.trace is not None:
            self._context_badge.setText(
                f"Real Trace: {name} • Q{state.quality} • {state.subsampling_mode} ({state.subsampling_method})"
            )
            self._context_badge.setStyleSheet(
                "background-color: #E0F2FE; color: #0369A1; "
                "border: 1px solid #7DD3FC; border-radius: 8px; "
                "padding: 6px 12px; font-size: 12px; font-weight: 600;"
            )
            self._selected_block_idx = 0
            self._sync_block_limits()
        else:
            self._context_badge.setText(
                f"JICS Loaded ({name}) • Encoder Trace Unavailable"
            )
            self._context_badge.setStyleSheet(
                "background-color: #FEF3C7; color: #92400E; "
                "border: 1px solid #FCD34D; border-radius: 8px; "
                "padding: 6px 12px; font-size: 12px; font-weight: 600;"
            )
        self.select_stage(self._current_stage)

    def _on_state_cleared(self) -> None:
        self._selected_channel = "Y"
        self._channel_combo.blockSignals(True)
        self._channel_combo.setCurrentText("Y")
        self._channel_combo.blockSignals(False)
        self._selected_block_idx = 0
        self._context_badge.setText("Illustrative Visualization")
        self._context_badge.setStyleSheet(
            f"background-color: #F1F5F9; color: {MUTED_TEXT}; "
            f"border: 1px solid {CARD_BORDER}; border-radius: 8px; "
            "padding: 6px 12px; font-size: 12px; font-weight: 600;"
        )
        self.select_stage(self._current_stage)

    def select_stage(self, stage_number: int) -> None:
        """Single source of truth for switching the active pipeline stage."""
        if stage_number not in self._stages_by_num:
            return
        self._current_stage = stage_number
        stage = self._stages_by_num[stage_number]

        self.stage_selector.set_active_stage(stage_number)
        self.info_banner.set_stage(stage)
        self.progress_bar.set_stage(stage_number, stage.name, len(PIPELINE_STAGES))

        state = self._app_state.current
        trace = state.trace
        if trace is not None:
            self._inspector_bar.setVisible(stage_number >= 3)
            self._sync_block_limits()
            self._render_real_stage(stage, trace)
        else:
            self._inspector_bar.setVisible(False)
            self._render_no_trace_stage(stage, state)

    def _render_no_trace_stage(
        self, stage: PipelineStageData, state: CompressionResultState
    ) -> None:
        if (state.is_jics_only or state.metadata is not None) and state.metadata:
            unavail_msg = (
                "Encoder intermediate data is unavailable when opening an already-compressed .jics file.\n\n"
                "Compress an image from the Compression page to inspect live stage data."
            )
            self.input_panel.show_text(stage.input_title, unavail_msg)
            if stage.number == 5 and "Y" in state.metadata.get("components", {}):
                q_table = state.metadata["components"]["Y"]["quantization_table"]
                self.matrix_panel.show_matrix(
                    f"Y Quantization Table (Q{state.metadata.get('quality', '?')})",
                    _format_int_matrix(q_table),
                )
            else:
                self.matrix_panel.show_table(
                    stage.matrix_title,
                    ["Field", "JICS Container Value"],
                    [
                        ["Image Dimensions", f"{state.metadata.get('width')} × {state.metadata.get('height')}"],
                        ["Quality", str(state.metadata.get("quality"))],
                        ["Subsampling", f"{state.metadata.get('subsampling_mode')} ({state.metadata.get('subsampling_method')})"],
                        ["Payload Bits", str(state.metadata.get("payload_bit_length"))],
                        ["Container Size", f"{state.container_size} bytes"],
                    ],
                )
            self.heatmap_panel.show_scrollable_text(
                stage.heatmap_title,
                "Unavailable for an already-compressed .jics file.\n\n"
                "The .jics container stores quantized/entropy-coded stream metadata, "
                "not intermediate spatial blocks, FDCT matrices, or RLE tokens.",
            )
            self.about_panel.set_text(
                stage.about_text
                + "\n\nNote: Intermediate encoder arrays are unavailable for .jics files."
            )
        else:
            self.input_panel.set_stage(stage)
            self.matrix_panel.set_stage(stage)
            self.heatmap_panel.set_stage(stage)
            self.about_panel.set_text(
                stage.about_text
                + "\n\n(Illustrative Visualization — compress an image to inspect real data.)"
            )

    def _render_real_stage(self, stage: PipelineStageData, trace: dict[str, Any]) -> None:
        ch = self._selected_channel
        comp = trace["components"][ch]
        idx = min(self._selected_block_idx, comp["block_count"] - 1)
        bpr = max(1, int(comp["blocks_per_row"]))
        br, bc = divmod(idx, bpr)
        rows_total = max(1, comp["padded_shape"][0] // trace["block_size"])

        if stage.number == 1:
            rgb = trace["original_rgb"]
            y, cb, cr = trace["y"], trace["cb"], trace["cr"]
            h, w = rgb.shape[:2]
            self.input_panel.show_real_pixmap(
                "Original RGB Image",
                QPixmap.fromImage(numpy_rgb_to_qimage(rgb)),
                f"{w} × {h} • uint8 RGB",
            )
            self.matrix_panel.show_table(
                "YCbCr Channel Statistics",
                ["Channel", "Shape", "Min / Mean / Max"],
                [
                    ["Y (Luma)", f"{y.shape[0]}×{y.shape[1]}", f"{y.min():.1f} / {y.mean():.1f} / {y.max():.1f}"],
                    ["Cb (Blue)", f"{cb.shape[0]}×{cb.shape[1]}", f"{cb.min():.1f} / {cb.mean():.1f} / {cb.max():.1f}"],
                    ["Cr (Red)", f"{cr.shape[0]}×{cr.shape[1]}", f"{cr.min():.1f} / {cr.mean():.1f} / {cr.max():.1f}"],
                ],
            )
            self.heatmap_panel.show_channel_planes(
                "Actual Y, Cb, Cr Planes",
                [
                    (f"Y ({w}×{h})", QPixmap.fromImage(numpy_gray_to_qimage(y))),
                    (f"Cb ({w}×{h})", QPixmap.fromImage(numpy_gray_to_qimage(cb))),
                    (f"Cr ({w}×{h})", QPixmap.fromImage(numpy_gray_to_qimage(cr))),
                ],
            )
            self.about_panel.set_text(
                stage.about_text
                + f"\n\nActual Image: {w} × {h} RGB converted to float32 Y, Cb, Cr planes."
            )

        elif stage.number == 2:
            cb, cr = trace["cb"], trace["cr"]
            cb_sub, cr_sub = trace["cb_sub"], trace["cr_sub"]
            mode, method = trace["subsampling_mode"], trace["subsampling_method"]
            self.input_panel.show_dual_pixmaps(
                "Cb Before vs After",
                f"Before: {cb.shape[1]} × {cb.shape[0]}",
                QPixmap.fromImage(numpy_gray_to_qimage(cb)),
                f"After ({mode}): {cb_sub.shape[1]} × {cb_sub.shape[0]}",
                QPixmap.fromImage(numpy_gray_to_qimage(cb_sub)),
            )
            self.matrix_panel.show_table(
                f"Subsampling ({mode} • {method})",
                ["Channel", "Before", "After"],
                [
                    ["Y (Luma)", f"{trace['y'].shape[1]}×{trace['y'].shape[0]}", "Unchanged"],
                    ["Cb", f"{cb.shape[1]}×{cb.shape[0]}", f"{cb_sub.shape[1]}×{cb_sub.shape[0]}"],
                    ["Cr", f"{cr.shape[1]}×{cr.shape[0]}", f"{cr_sub.shape[1]}×{cr_sub.shape[0]}"],
                ],
            )
            self.heatmap_panel.show_dual_pixmaps(
                "Cr Before vs After",
                f"Before: {cr.shape[1]} × {cr.shape[0]}",
                QPixmap.fromImage(numpy_gray_to_qimage(cr)),
                f"After ({mode}): {cr_sub.shape[1]} × {cr_sub.shape[0]}",
                QPixmap.fromImage(numpy_gray_to_qimage(cr_sub)),
            )
            self.about_panel.set_text(
                stage.about_text + f"\n\nActive Mode: {mode} using {method} method."
            )

        elif stage.number == 3:
            chan_arr = {"Y": trace["y"], "Cb": trace["cb_sub"], "Cr": trace["cr_sub"]}[ch]
            shifted = comp["shifted_blocks"][idx]
            unshifted = shifted + trace["level_shift"]
            self.input_panel.show_real_pixmap(
                f"{ch} Channel ({chan_arr.shape[1]}×{chan_arr.shape[0]})",
                QPixmap.fromImage(numpy_gray_to_qimage(chan_arr)),
                f"Padded: {comp['padded_shape'][1]}×{comp['padded_shape'][0]} • Block ({br},{bc})",
                highlight_block=(br, bc, rows_total, bpr),
            )
            self.matrix_panel.show_matrix(
                f"Block ({br},{bc}) Before -128",
                _format_int_matrix(unshifted),
            )
            self.heatmap_panel.show_real_matrix(
                f"Block ({br},{bc}) After -128",
                _format_int_matrix(shifted),
            )
            self.about_panel.set_text(
                stage.about_text
                + f"\n\nChannel {ch}: original {comp['original_shape'][1]}×{comp['original_shape'][0]} "
                f"→ padded {comp['padded_shape'][1]}×{comp['padded_shape'][0]} ({comp['block_count']} blocks)."
            )

        elif stage.number == 4:
            shifted = comp["shifted_blocks"][idx]
            dct_blk = comp["dct_blocks"][idx]
            self.input_panel.show_real_block(
                f"Input Block ({ch} #{idx})",
                shifted + trace["level_shift"],
                f"Level-shifted [-128..127] • Row {br}, Col {bc}",
            )
            self.matrix_panel.show_matrix(
                f"FDCT Coefficients ({ch} #{idx})",
                _format_float_matrix(dct_blk, decimals=1),
            )
            self.heatmap_panel.show_real_heatmap(
                "FDCT Magnitude Heatmap",
                np.asarray(dct_blk),
            )
            self.about_panel.set_text(
                stage.about_text
                + f"\n\nDC coefficient (0,0) = {float(dct_blk[0][0]):.1f}; remaining 63 entries are AC frequencies."
            )

        elif stage.number == 5:
            dct_blk = comp["dct_blocks"][idx]
            q_table = comp["quantization_table"]
            q_blk = comp["quantized_blocks"][idx]
            zeros = sum(1 for row in q_blk for v in row if int(v) == 0)
            self.input_panel.show_real_matrix(
                f"FDCT Input ({ch} #{idx})",
                _format_float_matrix(dct_blk, decimals=1),
                f"Quality = {trace['quality']}",
            )
            self.matrix_panel.show_matrix(
                f"{ch} Quantization Table (Q{trace['quality']})",
                _format_int_matrix(q_table),
            )
            self.heatmap_panel.show_real_matrix(
                f"Quantized Block ({zeros}/64 zeros)",
                _format_int_matrix(q_blk),
                highlight_zeros=True,
            )
            self.about_panel.set_text(
                stage.about_text
                + f"\n\nAt Quality {trace['quality']}, {zeros} of 64 coefficients in block #{idx} became zero."
            )

        elif stage.number == 6:
            q_blk = comp["quantized_blocks"][idx]
            zz_seq = comp["zigzag_blocks"][idx]
            self.input_panel.show_real_matrix(
                f"Quantized Block ({ch} #{idx})",
                _format_int_matrix(q_blk),
                "8×8 Input Matrix",
            )
            rows = [
                [str(i), f"({r},{c})", str(int(zz_seq[i]))]
                for i, (r, c) in enumerate(self._zigzag_coords)
            ]
            self.matrix_panel.show_table(
                "Zigzag 64-Element Sequence",
                ["Idx", "Pos", "Value"],
                rows,
            )
            self.heatmap_panel.show_real_zigzag(
                "Backend Zigzag Traversal",
                self._zigzag_coords,
            )
            self.about_panel.set_text(
                stage.about_text
                + f"\n\nDC={zz_seq[0]} followed by 63 AC coefficients ordered from low to high frequency."
            )

        elif stage.number == 7:
            zz_seq = comp["zigzag_blocks"][idx]
            ent = analyze_block_entropy(
                comp["zigzag_blocks"], idx, comp["dc_codes"], comp["ac_codes"]
            )
            self.input_panel.show_text(
                f"Zigzag Input ({ch} #{idx})",
                f"DC = {ent['dc_value']} (prev DC = {ent['previous_dc']}, diff = {ent['dc_diff']})\n\n"
                f"63 AC values:\n{zz_seq[1:]}",
            )
            rle_rows = [
                [f"({p[0]}, {p[1]})", "EOB" if p == (0, 0) else ("ZRL (16 zeros)" if p == (15, 0) else f"{p[0]} zeros, val {p[1]}")]
                for p in ent["rle_pairs"]
            ]
            if not rle_rows:
                rle_rows = [["(none)", "No trailing zeros"]]
            self.matrix_panel.show_table(
                f"Actual RLE Pairs ({len(ent['rle_pairs'])})",
                ["(Run, Value)", "Meaning"],
                rle_rows,
            )
            self.heatmap_panel.show_scrollable_text(
                "RLE Compression Summary",
                f"Channel: {ch} • Block #{idx}\n"
                f"Input AC coefficients: 63\n"
                f"Encoded RLE pairs: {len(ent['rle_pairs'])}\n"
                f"DC difference: {ent['dc_diff']} (category {ent['dc_category']})\n\n"
                f"Pairs:\n{ent['rle_pairs']}",
            )
            self.about_panel.set_text(
                stage.about_text
                + f"\n\n63 AC coefficients in block #{idx} encoded into {len(ent['rle_pairs'])} RLE pair(s)."
            )

        elif stage.number == 8:
            ent = analyze_block_entropy(
                comp["zigzag_blocks"], idx, comp["dc_codes"], comp["ac_codes"]
            )
            ac_lines = [
                f"({e['run']},{e['value']}) -> sym 0x{e['symbol']:02X} : {e['code']}"
                for e in ent["ac_entries"]
            ]
            self.input_panel.show_text(
                f"Block #{idx} Symbols ({ch})",
                f"DC diff={ent['dc_diff']}, cat={ent['dc_category']}, code={ent['dc_code']}\n\n"
                + ("\n".join(ac_lines) if ac_lines else "No AC symbols"),
            )
            code_rows: list[list[str]] = [
                [f"DC cat {cat}", code]
                for cat, code in sorted(comp["dc_codes"].items())
            ]
            code_rows.extend(
                [f"AC 0x{sym:02X}", code]
                for sym, code in sorted(comp["ac_codes"].items())
            )
            self.matrix_panel.show_table(
                f"{ch} Huffman Code Table",
                ["Symbol", "Bit Code"],
                code_rows,
            )
            comp_bit_len = comp["bit_length"]
            preview = comp["bitstream_preview"] + ("..." if comp_bit_len > len(comp["bitstream_preview"]) else "")
            self.heatmap_panel.show_scrollable_text(
                "Bitstream & Container Sizes",
                f"{ch} bit length: {comp_bit_len} bits\n"
                f"Total entropy payload: {trace['payload_bit_length']} bits "
                f"({trace['payload_size']} bytes)\n"
                f"Complete .jics container: {trace['container_size']} bytes\n\n"
                f"{ch} Bitstream Preview:\n{preview}",
            )
            self.about_panel.set_text(
                stage.about_text
                + f"\n\n{ch} stream = {comp_bit_len} bits; total payload = {trace['payload_size']} B; "
                f"JICS container = {trace['container_size']} B."
            )

    def go_previous(self) -> None:
        if self._current_stage > 1:
            self.select_stage(self._current_stage - 1)

    def go_next(self) -> None:
        if self._current_stage < len(PIPELINE_STAGES):
            self.select_stage(self._current_stage + 1)

    def reset_pipeline(self) -> None:
        """Reset pipeline selection back to Stage 1."""
        self.select_stage(1)
