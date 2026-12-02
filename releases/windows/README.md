# JPEG Image Compression Studio — Windows Release

Standalone Windows (`x64`) distribution built with PyInstaller (`onedir`). No Python installation is required.

## Installation & Launch

1. Extract or copy the entire `JPEGImageCompressionStudio` folder to any location on your PC.
2. Double-click `JPEGImageCompressionStudio.exe` inside `JPEGImageCompressionStudio\`, or run from PowerShell/Command Prompt:
   ```powershell
   .\JPEGImageCompressionStudio\JPEGImageCompressionStudio.exe
   ```
   > **Note:** Keep `JPEGImageCompressionStudio.exe` together with its `_internal` directory.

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

> When opening an already-compressed `.jics` file directly, encoder intermediate arrays (spatial blocks, FDCT matrices, RLE tokens) are not stored in the container, so the Pipeline page displays an unavailable-data state while normal decompression and image export remain fully available.

## System Requirements & Known Limitations

- **OS**: Windows 10 or Windows 11 (64-bit).
- **Runtime**: Self-contained; no external Python or Qt installation required.
- **Limitations**:
  - Single-frame 8-bit RGB PNG/JPEG input only (alpha channels are converted to RGB; animated/HDR formats are not supported).
  - High-resolution images are CPU-intensive during compression due to pure-Python entropy coding; the UI remains responsive with an indeterminate progress bar while processing.
