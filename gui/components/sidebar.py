"""Left navigation sidebar component."""

from __future__ import annotations

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gui.components.icons import (
    create_app_logo_pixmap,
    make_home_icon,
    make_layers_icon,
)
from gui.styles.theme import PRIMARY_BLUE


class _NavItem(QWidget):
    """Navigation row with a left blue accent bar and icon/text button."""

    clicked = pyqtSignal()

    def __init__(
        self,
        key: str,
        label: str,
        active_icon,
        inactive_icon,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.key = key
        self._active_icon = active_icon
        self._inactive_icon = inactive_icon

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._indicator = QFrame(self)
        self._indicator.setFixedWidth(4)
        self._indicator.setFixedHeight(26)
        self._indicator.setStyleSheet(
            f"background-color: {PRIMARY_BLUE}; border-radius: 2px;"
        )

        self._button = QPushButton(f"  {label}", self)
        self._button.setObjectName("NavButton")
        self._button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._button.setFixedHeight(42)
        self._button.setIconSize(QSize(18, 18))
        self._button.clicked.connect(self.clicked.emit)

        layout.addWidget(self._indicator)
        layout.addSpacing(4)
        layout.addWidget(self._button, 1)

        self.set_active(False)

    def set_active(self, active: bool) -> None:
        self._indicator.setVisible(active)
        self._button.setProperty("active", "true" if active else "false")
        self._button.setIcon(self._active_icon if active else self._inactive_icon)
        self._button.style().unpolish(self._button)
        self._button.style().polish(self._button)


class Sidebar(QFrame):
    """Application sidebar with branding and page navigation."""

    page_selected = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(216)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 24, 14, 20)
        layout.setSpacing(6)

        # Branding block
        logo_label = QLabel(self)
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_label.setPixmap(create_app_logo_pixmap(68))
        layout.addWidget(logo_label)

        layout.addSpacing(8)

        title_label = QLabel("JPEG Image\nCompression\nStudio", self)
        title_label.setObjectName("SidebarTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        layout.addSpacing(26)

        # Navigation items
        self._items: dict[str, _NavItem] = {}
        nav_specs = [
            (
                "compression",
                "Compression",
                make_home_icon("#0369A1"),
                make_home_icon("#475569"),
            ),
            (
                "pipeline",
                "Pipeline",
                make_layers_icon("#0369A1"),
                make_layers_icon("#475569"),
            ),
        ]

        for key, label, active_icon, inactive_icon in nav_specs:
            item = _NavItem(key, label, active_icon, inactive_icon, self)
            item.clicked.connect(lambda k=key: self._on_item_clicked(k))
            self._items[key] = item
            layout.addWidget(item)

        layout.addStretch(1)
        self.set_active_page("compression")

    def _on_item_clicked(self, key: str) -> None:
        self.set_active_page(key)
        self.page_selected.emit(key)

    def set_active_page(self, key: str) -> None:
        for item_key, item in self._items.items():
            item.set_active(item_key == key)
