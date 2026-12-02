"""Panel B: Stage matrix or structured data table card (supports real trace data)."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QStackedLayout,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gui.data.pipeline_stages import PipelineStageData
from gui.styles.theme import CARD_BORDER, MUTED_TEXT, PRIMARY_BLUE, PRIMARY_TEXT, SECONDARY_TEXT


class StageMatrixVisualization(QFrame):
    """Panel B card rendering an 8x8 matrix or scrollable structured table."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(6)
        icon = QLabel("⊞", self)
        icon.setStyleSheet(f"color: {PRIMARY_BLUE}; font-size: 15px; font-weight: 700;")
        self._title_label = QLabel("DCT Coefficients", self)
        self._title_label.setObjectName("SectionTitle")
        header.addWidget(icon)
        header.addWidget(self._title_label)
        header.addStretch(1)
        root.addLayout(header)

        self._stack = QStackedLayout()
        root.addLayout(self._stack, 1)

        # Page 0: 8x8 Matrix grid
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
                cell.setMinimumSize(26, 22)
                self._matrix_grid.addWidget(cell, r, c)
                row_cells.append(cell)
            self._matrix_cells.append(row_cells)

        # Page 1: Scrollable QTableWidget
        self._table = QTableWidget(self)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._table.verticalHeader().setVisible(False)
        self._table.verticalHeader().setDefaultSectionSize(28)
        self._table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self._table.setStyleSheet(
            f"""
            QTableWidget {{
                background-color: #FFFFFF;
                color: {SECONDARY_TEXT};
                gridline-color: {CARD_BORDER};
                border: 1px solid {CARD_BORDER};
                border-radius: 6px;
                font-size: 11.5px;
            }}
            QHeaderView::section {{
                background-color: #F0F4FF;
                color: {PRIMARY_TEXT};
                font-size: 11.5px;
                font-weight: 700;
                padding: 5px 6px;
                border: none;
                border-bottom: 1px solid {CARD_BORDER};
                border-right: 1px solid {CARD_BORDER};
            }}
            """
        )

        self._stack.addWidget(matrix_wrap)
        self._stack.addWidget(self._table)

    def set_stage(self, stage: PipelineStageData) -> None:
        self._title_label.setText(stage.matrix_title)
        if stage.matrix_kind == "matrix" and len(stage.matrix_rows) == 8:
            self.show_matrix(stage.matrix_title, stage.matrix_rows)
        else:
            self.show_table(stage.matrix_title, stage.table_headers, stage.table_rows)

    def show_matrix(
        self,
        title: str,
        matrix_rows: list[list[str]],
        highlight_zeros: bool = False,
    ) -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(0)
        for r in range(8):
            for c in range(8):
                val = matrix_rows[r][c]
                cell = self._matrix_cells[r][c]
                cell.setText(val)
                is_dc = r == 0 and c == 0
                is_zero = val in ("0", "0.0", "-0.0")
                if is_dc:
                    bg, fg, weight = "#EFF6FF", PRIMARY_TEXT, "700"
                elif highlight_zeros and is_zero:
                    bg, fg, weight = "#F8FAFC", "#94A3B8", "400"
                else:
                    bg = "#FFFFFF"
                    fg = MUTED_TEXT if is_zero else PRIMARY_TEXT
                    weight = "600" if not is_zero else "400"
                cell.setStyleSheet(
                    f"background-color: {bg}; color: {fg}; font-size: 10.5px; "
                    f"font-weight: {weight}; border: 1px solid {CARD_BORDER}; border-radius: 3px;"
                )

    def show_table(
        self,
        title: str,
        headers: list[str],
        rows: list[list[str]],
    ) -> None:
        self._title_label.setText(title)
        self._stack.setCurrentIndex(1)
        self._table.clear()
        self._table.setColumnCount(len(headers))
        self._table.setRowCount(len(rows))
        self._table.setHorizontalHeaderLabels(headers)

        for r_idx, row_vals in enumerate(rows):
            for c_idx, val in enumerate(row_vals):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self._table.setItem(r_idx, c_idx, item)
