"""Horizontal 8-stage pipeline selector with connecting arrows."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QWidget,
)

from gui.components.pipeline_stage_card import PipelineStageCard
from gui.data.pipeline_stages import PipelineStageData
from gui.styles.theme import PRIMARY_BLUE


class PipelineStageSelector(QScrollArea):
    """Horizontally connected row of 8 clickable pipeline stage cards."""

    stage_selected = pyqtSignal(int)

    def __init__(
        self,
        stages: list[PipelineStageData],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setFixedHeight(162)
        self.setStyleSheet("QScrollArea { background: transparent; }")

        container = QWidget(self)
        container.setStyleSheet("background: transparent;")
        row = QHBoxLayout(container)
        row.setContentsMargins(2, 4, 2, 4)
        row.setSpacing(6)

        self._cards: dict[int, PipelineStageCard] = {}
        for idx, stage in enumerate(stages):
            card = PipelineStageCard(stage, container)
            card.stage_clicked.connect(self.stage_selected.emit)
            self._cards[stage.number] = card
            row.addWidget(card)

            if idx < len(stages) - 1:
                arrow = QLabel("→", container)
                arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
                arrow.setFixedWidth(18)
                arrow.setStyleSheet(
                    f"color: {PRIMARY_BLUE}; font-size: 18px; font-weight: 700; background: transparent;"
                )
                row.addWidget(arrow)

        row.addStretch(1)
        self.setWidget(container)

    def set_active_stage(self, stage_number: int) -> None:
        """Highlight active stage, mark preceding as completed, following as upcoming."""
        for num, card in self._cards.items():
            if num < stage_number:
                card.set_state("completed")
            elif num == stage_number:
                card.set_state("active")
            else:
                card.set_state("upcoming")
