# -*- mode: python ; coding: utf-8 -*-
"""Size-optimized PyInstaller spec for JPEG Image Compression Studio."""

from pathlib import Path
import sys

_REPO_ROOT = Path(SPECPATH).resolve().parent
_SRC_ROOT = _REPO_ROOT / "src"

if str(_SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(_SRC_ROOT))

_EXCLUDED_PYQT6 = [
    "PyQt6.Qt3DAnimation",
    "PyQt6.Qt3DCore",
    "PyQt6.Qt3DExtras",
    "PyQt6.Qt3DInput",
    "PyQt6.Qt3DLogic",
    "PyQt6.Qt3DRender",
    "PyQt6.QtBluetooth",
    "PyQt6.QtCharts",
    "PyQt6.QtDataVisualization",
    "PyQt6.QtDesigner",
    "PyQt6.QtHelp",
    "PyQt6.QtMultimedia",
    "PyQt6.QtMultimediaWidgets",
    "PyQt6.QtNetwork",
    "PyQt6.QtNfc",
    "PyQt6.QtOpenGL",
    "PyQt6.QtOpenGLWidgets",
    "PyQt6.QtPdf",
    "PyQt6.QtPdfWidgets",
    "PyQt6.QtPositioning",
    "PyQt6.QtPrintSupport",
    "PyQt6.QtQml",
    "PyQt6.QtQuick",
    "PyQt6.QtQuick3D",
    "PyQt6.QtQuickWidgets",
    "PyQt6.QtRemoteObjects",
    "PyQt6.QtSensors",
    "PyQt6.QtSerialPort",
    "PyQt6.QtSpatialAudio",
    "PyQt6.QtSql",
    "PyQt6.QtStateMachine",
    "PyQt6.QtSvg",
    "PyQt6.QtSvgWidgets",
    "PyQt6.QtTest",
    "PyQt6.QtTextToSpeech",
    "PyQt6.QtWebChannel",
    "PyQt6.QtWebEngineCore",
    "PyQt6.QtWebEngineQuick",
    "PyQt6.QtWebEngineWidgets",
    "PyQt6.QtWebSockets",
    "PyQt6.QtXml",
]

a = Analysis(
    [str(_REPO_ROOT / "gui" / "main.py")],
    pathex=[str(_REPO_ROOT), str(_SRC_ROOT)],
    binaries=[],
    datas=[],
    hiddenimports=[
        "jpeg_studio",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pytest",
        "_pytest",
        "pluggy",
        "tests",
        "gui.tests",
        "tkinter",
        "skimage",
        "scipy",
        "cv2",
        "matplotlib",
        "pandas",
        "imageio",
        "tifffile",
        "networkx",
        "lazy_loader",
        *_EXCLUDED_PYQT6,
    ],
    noarchive=False,
)

# Drop unused Qt translation files and software OpenGL / FFmpeg binaries if pulled transitively
_DROP_SUBSTRINGS = (
    "qt6/translations/",
    "qt6\\translations\\",
    "opengl32sw.dll",
    "avcodec-",
    "avformat-",
    "avutil-",
    "swresample-",
    "swscale-",
    "libavcodec",
    "libavformat",
    "libavutil",
    "libswresample",
    "libswscale",
)
a.datas = [d for d in a.datas if not any(s in d[0].lower() for s in _DROP_SUBSTRINGS)]
a.binaries = [b for b in a.binaries if not any(s in b[0].lower() for s in _DROP_SUBSTRINGS)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="JPEGImageCompressionStudio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="JPEGImageCompressionStudio",
)
