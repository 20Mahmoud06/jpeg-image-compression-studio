"""Entry point for the JPEG Image Compression Studio PyQt6 desktop application."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure repository root is importable when launched via `python gui/main.py`
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from PyQt6.QtWidgets import QApplication

from gui.app import MainWindow
from gui.styles import APP_STYLESHEET


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("JPEG Image Compression Studio")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
