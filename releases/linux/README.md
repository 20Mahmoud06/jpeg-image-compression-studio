# JPEG Image Compression Studio — Linux Release

Standalone Linux (`x86_64`) distribution built natively on Ubuntu (`onedir`). No Python installation is required.

## Installation & Launch

1. Extract or copy the `JPEGImageCompressionStudio` directory to your preferred location.
2. Ensure the executable has run permission and launch it:
   ```bash
   chmod +x ./JPEGImageCompressionStudio/JPEGImageCompressionStudio
   ./JPEGImageCompressionStudio/JPEGImageCompressionStudio
   ```
   > **Note:** Keep the `JPEGImageCompressionStudio` binary together with its `_internal` directory.

## Minimum Supported Linux Distribution & System Dependencies

- **Minimum Tested / Target Distribution**: Ubuntu 22.04 LTS / 24.04 LTS / 26.04 LTS (`x86_64`, glibc >= 2.34) or equivalent modern Linux distributions.
- **Bundled Python Runtime**: Python, NumPy, Pillow, and PyQt6/Qt6 plugins are bundled inside `_internal/` (SSIM uses pure NumPy; `scikit-image` and `SciPy` are not required or bundled).
- **System Shared Libraries Required for Qt6 GUI** (installed by default on most desktop Linux distributions; install if using a minimal/headless or X11-only environment):
  ```bash
  sudo apt-get install -y libegl1 libgl1 libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0 libxcb-xinerama0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxcb-xkb1 libfontconfig1 libdbus-1-3
  ```
- For headless/CI execution without a display server, set `QT_QPA_PLATFORM=offscreen`.

## Supported Functionality

- **Image Compression**: Load PNG or JPEG images (via **Open Image** or drag-and-drop), choose Quality (`1%–100%`), Chroma Subsampling (`4:2:2` or `4:4:4`), and Subsampling Method (`average` or `nearest`), then compress in the background.
- **Quality & Size Metrics**: Displays Compression Ratio and Size Reduction relative to uncompressed Raw RGB data (`W × H × 3`), PSNR, SSIM, and a size comparison bar chart (`Raw RGB Data` vs. `JICS Container` vs. `Disk File (PNG/JPG)`).
- **8-Stage JPEG Pipeline Inspector**: Inspect real intermediate data from the latest compression run across all 8 stages (RGB→YCbCr, Chroma Subsampling, Blocking & Level Shift, FDCT, Quantization, Zigzag Scan, Run-Length Encoding, Huffman Coding & Bitstream) with channel and 8×8 block navigation.
- **Save & Open `.jics` Files**: Save compressed containers (`Save Compressed File`), open existing `.jics` files (`Open JICS`) to decompress and view the reconstructed image, and export reconstructed images as PNG or JPEG (`Save Reconstructed Image`).

## Custom `.jics` Format

`.jics` is the custom container format for JPEG Image Compression Studio. It stores:
- Binary magic header and format version (`JICS-custom-jpeg`, v1)
- JSON metadata (image dimensions, quality, subsampling mode/method, per-component quantization tables, DC/AC Huffman tables, and exact payload bit length)
- SHA-256 payload integrity checksum
- Packed entropy-coded bitstream payload

> When opening an already-compressed `.jics` file directly, encoder intermediate arrays are not stored in the container, so the Pipeline page displays an unavailable-data state while normal decompression and image export remain fully available.

## Known Platform Limitations

- Requires standard X11/Wayland Qt6 system libraries (`libxcb-cursor0`, `libegl1`, `libxkbcommon0`, `libfontconfig1`) on minimal server or WSL installations.
- Single-frame 8-bit RGB PNG/JPEG input only.
- High-resolution images are CPU-intensive during compression due to pure-Python entropy coding; the UI remains responsive with an indeterminate progress bar while processing.
