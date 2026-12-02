# GUI — JPEG Image Compression Studio

PyQt6 desktop application for **JPEG Image Compression Studio**.

## Setup

Install GUI dependencies (and optionally the editable backend package):

```powershell
python -m pip install -r gui/requirements.txt
python -m pip install -e .
```

## Launch

Run from the repository root:

```powershell
python gui/main.py
```

## Current Phase (Task 1)

- Main window (`1440 × 900`, minimum `1100 × 700`) with left sidebar and bottom status bar.
- Compression Home Page with image upload (file dialog + drag-and-drop), Original Image preview with metadata, Reconstructed Image placeholder, metric placeholders, Size Comparison placeholders, Quality slider (1–100, default 70), and Reset functionality.
- Pipeline and About navigation items are placeholders for upcoming phases.
