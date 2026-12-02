"""Reusable image preview card with aspect-ratio scaling and optional drag-and-drop."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import (
    QDragEnterEvent,
    QDropEvent,
    QPainter,
    QPainterPath,
    QPixmap,
    QResizeEvent,
)
from PyQt6.QtWidgets import (
    QFrame,
    QLabel,
    QSizePolicy,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from gui.components.icons import make_placeholder_illustration
from gui.styles.theme import CARD_BORDER, MUTED_TEXT, PLACEHOLDER_BG, PRIMARY_BLUE


def _round_pixmap(pixmap: QPixmap, radius: int = 10) -> QPixmap:
    """Return a copy of pixmap clipped to rounded corners."""
    if pixmap.isNull():
        return pixmap
    rounded = QPixmap(pixmap.size())
    rounded.fill(Qt.GlobalColor.transparent)
    painter = QPainter(rounded)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, pixmap.width(), pixmap.height()), radius, radius)
    painter.setClipPath(path)
    painter.drawPixmap(0, 0, pixmap)
    painter.end()
    return rounded


class ImagePreviewCard(QFrame):
    """Card displaying an image preview or an empty placeholder state."""

    file_dropped = pyqtSignal(str)

    def __init__(
        self,
        title: str,
        empty_message: str,
        placeholder_kind: str = "upload",
        allow_drop: bool = False,
        default_footer: str = "--",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._allow_drop = allow_drop
        self._default_footer = default_footer
        self._source_pixmap: QPixmap | None = None

        if allow_drop:
            self.setAcceptDrops(True)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 12)
        root.setSpacing(10)

        # Card Header
        self._title_label = QLabel(title, self)
        self._title_label.setObjectName("CardTitle")
        root.addWidget(self._title_label)

        # Viewport frame (either empty state or scaled image)
        self._viewport = QFrame(self)
        self._viewport.setObjectName("PreviewViewport")
        self._viewport.setMinimumHeight(250)
        self._viewport.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._apply_viewport_style(empty=True, drag_active=False)

        self._stack = QStackedLayout(self._viewport)
        self._stack.setContentsMargins(0, 0, 0, 0)

        # Page 0: Empty placeholder
        empty_widget = QWidget(self._viewport)
        empty_layout = QVBoxLayout(empty_widget)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(10)

        icon_label = QLabel(empty_widget)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setPixmap(make_placeholder_illustration(placeholder_kind, 48))

        msg_label = QLabel(empty_message, empty_widget)
        msg_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        msg_label.setWordWrap(True)
        msg_label.setStyleSheet(f"color: {MUTED_TEXT}; font-size: 13px;")

        empty_layout.addWidget(icon_label)
        empty_layout.addWidget(msg_label)

        # Page 1: Image preview
        self._image_label = QLabel(self._viewport)
        self._image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._image_label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored
        )

        self._stack.addWidget(empty_widget)
        self._stack.addWidget(self._image_label)
        self._stack.setCurrentIndex(0)

        root.addWidget(self._viewport, 1)

        # Footer metadata line
        self._footer_label = QLabel(default_footer, self)
        self._footer_label.setObjectName("MetadataLabel")
        self._footer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._footer_label)

    def _apply_viewport_style(self, empty: bool, drag_active: bool) -> None:
        if drag_active:
            self._viewport.setStyleSheet(
                f"QFrame#PreviewViewport {{ background-color: #EFF6FF; "
                f"border: 2px dashed {PRIMARY_BLUE}; border-radius: 10px; }}"
            )
        elif empty:
            self._viewport.setStyleSheet(
                f"QFrame#PreviewViewport {{ background-color: {PLACEHOLDER_BG}; "
                f"border: 1.5px dashed {CARD_BORDER}; border-radius: 10px; }}"
            )
        else:
            self._viewport.setStyleSheet(
                "QFrame#PreviewViewport { background-color: transparent; border: none; }"
            )

    def set_image(self, pixmap: QPixmap, metadata_text: str) -> None:
        """Display a loaded QPixmap with rounded corners and metadata."""
        self._source_pixmap = pixmap
        self._footer_label.setText(metadata_text)
        self._apply_viewport_style(empty=False, drag_active=False)
        self._stack.setCurrentIndex(1)
        self._update_scaled_pixmap()

    def clear(self) -> None:
        """Restore the initial empty state."""
        self._source_pixmap = None
        self._image_label.clear()
        self._footer_label.setText(self._default_footer)
        self._apply_viewport_style(empty=True, drag_active=False)
        self._stack.setCurrentIndex(0)

    def _update_scaled_pixmap(self) -> None:
        if self._source_pixmap is None or self._source_pixmap.isNull():
            return
        target_size: QSize = self._viewport.size()
        if target_size.width() <= 4 or target_size.height() <= 4:
            return
        scaled = self._source_pixmap.scaled(
            target_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._image_label.setPixmap(_round_pixmap(scaled, radius=10))

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._source_pixmap is not None:
            self._update_scaled_pixmap()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._allow_drop and event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._apply_viewport_style(
                empty=self._source_pixmap is None, drag_active=True
            )
        else:
            event.ignore()

    def dragLeaveEvent(self, event) -> None:
        if self._allow_drop:
            self._apply_viewport_style(
                empty=self._source_pixmap is None, drag_active=False
            )
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        if not self._allow_drop:
            event.ignore()
            return
        self._apply_viewport_style(
            empty=self._source_pixmap is None, drag_active=False
        )
        urls = event.mimeData().urls()
        if not urls:
            event.ignore()
            return
        local_path = urls[0].toLocalFile()
        if local_path:
            event.acceptProposedAction()
            self.file_dropped.emit(str(Path(local_path)))
        else:
            event.ignore()
