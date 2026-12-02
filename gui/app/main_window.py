"""Main application window combining sidebar, stacked pages, and status bar."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from gui.app.application_state import ApplicationState
from gui.components import Sidebar
from gui.components.icons import create_app_icon, make_status_icon
from gui.pages import CompressionPage, PipelinePage


class MainWindow(QMainWindow):
    """Top-level desktop window for JPEG Image Compression Studio."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("JPEG Image Compression Studio")
        self.setWindowIcon(create_app_icon())
        self.resize(1440, 900)
        self.setMinimumSize(1100, 700)

        root = QWidget(self)
        root.setObjectName("RootContainer")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Body: Sidebar + Stacked Pages
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.app_state = ApplicationState(self)
        self.sidebar = Sidebar(root)
        self.stack = QStackedWidget(root)

        self.compression_page = CompressionPage(self.app_state, self.stack)
        self.pipeline_page = PipelinePage(self.app_state, self.stack)

        self.stack.addWidget(self.compression_page)
        self.stack.addWidget(self.pipeline_page)

        body.addWidget(self.sidebar)
        body.addWidget(self.stack, 1)
        outer.addLayout(body, 1)

        # Bottom Status Bar
        status_bar = QFrame(root)
        status_bar.setObjectName("StatusBar")
        status_bar.setFixedHeight(34)
        status_layout = QHBoxLayout(status_bar)
        status_layout.setContentsMargins(16, 0, 16, 0)
        status_layout.setSpacing(8)

        self._status_icon = QLabel(status_bar)
        self._status_label = QLabel(status_bar)
        self._status_label.setObjectName("StatusText")

        status_layout.addWidget(self._status_icon)
        status_layout.addWidget(self._status_label)
        status_layout.addStretch(1)
        outer.addWidget(status_bar)

        # Signals
        self.sidebar.page_selected.connect(self._on_page_selected)
        self.compression_page.status_changed.connect(self.set_status)

        # Initial state
        self.set_status("ready", "Ready • Select an image to get started")

    def _on_page_selected(self, key: str) -> None:
        index_map = {
            "compression": 0,
            "pipeline": 1,
        }
        self.stack.setCurrentIndex(index_map.get(key, 0))

    def set_status(self, state: str, message: str) -> None:
        """Update the bottom status bar icon and text."""
        self._status_icon.setPixmap(make_status_icon(state, 16))
        self._status_label.setText(message)
        self._status_label.setProperty("state", state)
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)

    def closeEvent(self, event) -> None:
        self.compression_page.wait_for_worker()
        super().closeEvent(event)
