# JPEG Image Compression Studio

An academic Digital Image Processing project implementing a complete JPEG-style image compression and decompression pipeline in Python with a **PyQt6** desktop GUI.

> **Important:** The project uses a custom educational container format named `.jics` (`JICS-custom-jpeg`). It is **not** a standards-compliant JPEG file and cannot be opened directly by ordinary image viewers.

## Features

- **PyQt6 Desktop GUI**:
  - **Compression Page**: Load PNG/JPEG images (via file dialog or drag-and-drop), adjust Quality (`1%–100%`), Chroma Subsampling (`4:4:4` or `4:2:2`), and Subsampling Method (`average` or `nearest`), run background compression with live status updates and an indeterminate progress indicator, inspect reconstructed previews and metrics, save/open `.jics` containers, and export reconstructed images as PNG or JPEG.
  - **8-Stage JPEG Pipeline Inspector**: Inspect real intermediate encoder data from the latest compression run across all 8 stages, with per-channel (`Y`, `Cb`, `Cr`) and per-8×8-block navigation. Opening a standalone `.jics` file without encoder trace data displays a clear unavailable-trace state while preserving decompression and image export.
- **8-Stage Compression Pipeline**:
  1. **RGB to YCbCr** color conversion
  2. **Chroma subsampling** (`4:4:4` or `4:2:2`, `average` or `nearest`)
  3. **8×8 blocking and level shifting** (`-128`, edge-padded)
  4. **Forward DCT** (cached NumPy matrix transform)
  5. **Quantization** (JPEG luminance/chrominance tables scaled by quality `1–100`)
  6. **Zigzag ordering**
  7. **Run-Length Encoding** (`EOB`, `ZRL`, and `(run, value)` pairs)
  8. **Huffman encoding** & bit packing into `.jics`
- **Decompression Workflow**:
  - Unpack bits → Huffman/RLE decode → inverse zigzag → dequantization → inverse DCT → block merge & crop → chroma upsampling → YCbCr-to-RGB.
- **Quality & Size Metrics**:
  - **PSNR** (dB), **SSIM** (pure-NumPy Wang et al. uniform-window implementation), **Compression Ratio**, and **Size Reduction** relative to uncompressed Raw RGB buffer size (`W × H × 3`), alongside a visual size comparison of `Raw RGB Data`, `JICS Container`, and original `Disk File (PNG/JPG)`.

## Repository Structure

```text
jpeg-image-compression-studio/
├── src/
│   └── jpeg_studio/
│       ├── core/
│       │   ├── color/          # RGB <-> YCbCr conversion & chroma subsampling
│       │   ├── transforms/     # Blocking, level shift, FDCT, IDCT, reconstruction
│       │   ├── quantization/   # Quantization tables & block quantize/dequantize
│       │   ├── entropy/        # Zigzag, RLE, Huffman encoding & decoding
│       │   └── metrics.py      # MSE, PSNR, SSIM, compression ratio, size reduction
│       ├── pipeline/           # End-to-end compress/decompress & trace collection
│       ├── storage/            # .jics container serialization & image I/O
│       └── utils/              # Odd-dimension-safe subsampling helpers
├── gui/
│   ├── app/                    # MainWindow & shared ApplicationState
│   ├── components/             # Cards, sliders, charts, stage visualizers, icons
│   ├── data/                   # 8-stage pipeline metadata definitions
│   ├── pages/                  # CompressionPage & PipelinePage
│   ├── services/               # BackendService & entropy/pixmap helpers
│   ├── styles/                 # Qt stylesheet & theme constants
│   ├── workers/                # QThread CompressionWorker & DecompressionWorker
│   ├── tests/                  # PyQt6 GUI integration tests
│   └── main.py                 # Desktop application entry point
├── packaging/
│   └── jpeg_studio.spec        # PyInstaller onedir spec (Windows & Linux)
├── releases/
│   ├── windows/README.md       # Windows release instructions
│   └── linux/README.md         # Linux release instructions & system dependencies
├── tests/                      # Backend unit & integration tests
├── docs/                       # Architecture & algorithm notes
├── assets/                     # Sample test image
├── pyproject.toml
├── requirements.txt
└── .gitignore
```

## Prebuilt Releases (Windows & Linux)

For end users who do not want to install Python, standalone prebuilt packages are published on the GitHub Releases page:

- **GitHub Releases**: https://github.com/20Mahmoud06/jpeg-image-compression-studio/releases
- **Windows (`x64`)**: Download and extract the Windows `.zip` archive, then launch `JPEGImageCompressionStudio.exe` (see [releases/windows/README.md](releases/windows/README.md)).
- **Linux (`x86_64`)**: Download and extract the Linux `.tar.gz` archive, ensure Qt6 desktop libraries are present, and run `./JPEGImageCompressionStudio` (see [releases/linux/README.md](releases/linux/README.md)).

## Running from Source

### Requirements

- Python 3.10 or newer
- Runtime dependencies: `numpy`, `Pillow`, `PyQt6>=6.6.0`
- Test dependency: `pytest`

### Installation & Launch

```powershell
python -m pip install -e .
python -m pip install -r gui/requirements.txt
python gui/main.py
```

## Running Tests

Run the backend test suite:

```powershell
python -m pytest -q
```

Run the PyQt6 GUI integration tests (use `QT_QPA_PLATFORM=offscreen` in headless environments):

```powershell
python -m pytest gui/tests/test_gui_integration.py -v
```

## Backend Python API

```python
from jpeg_studio.pipeline import compress_image, decompress_image
from jpeg_studio.storage.image_io import load_image, save_image
from jpeg_studio.storage.compression_container import load_container, save_container

original = load_image("input.png")  # uint8 RGB, shape (H, W, 3)
result = compress_image(
    original,
    quality=70,
    subsampling_mode="4:2:2",
    subsampling_method="average",
)
save_container(result["container"], "output.jics")

container = load_container("output.jics")
reconstructed = decompress_image(container)
save_image(reconstructed, "reconstructed.png")
```

See [docs/BACKEND_INTEGRATION.md](docs/BACKEND_INTEGRATION.md) for the full backend contract and `.jics` container specification.
