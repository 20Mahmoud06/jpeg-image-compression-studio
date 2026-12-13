<h1 align="center">JPEG Image Compression Studio</h1>
<p align="center">
  <strong>Digital Image Processing course project</strong><br>
  Python 3.10+ · NumPy · Pillow · PyQt6
</p>
<p align="center">
  <a href="https://github.com/20Mahmoud06/jpeg-image-compression-studio/releases">Download</a> ·
  <a href="#pipeline">Explore the pipeline</a> ·
  <a href="#run-from-source">Run from source</a> ·
  <a href="docs/codec.md">Python API &amp; math</a>
</p>

How much detail can you discard before you see the difference? Compress a photo, compare the reconstruction with the original, then follow any 8×8 block from pixels to encoded bits.

![Compression workspace showing the original and reconstructed images, quality controls and size comparison](docs/screenshots/compression.png)

### A run at quality 70

The [sample image](assets/test_py.png) measures 722 × 329 pixels. With **4:2:2** chroma subsampling and **average** filtering, the studio reported these results.

| Raw RGB | Original PNG | JICS container | Ratio vs. raw RGB | PSNR | SSIM |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 695.9 KB | 432.5 KB | **39.4 KB** | 17.65:1 | 34.26 dB | 0.945 |

The **94.3% reduction** compares the container with the uncompressed RGB pixels (width × height × 3 bytes). The PNG on disk is already compressed.

> [!NOTE]
> The studio saves compressed data in **`.jics`**, a custom teaching format. Open it in the studio to decode it. Export the reconstructed image as PNG or JPEG for ordinary image viewers.

<a id="pipeline"></a>

## Follow one 8×8 block

Open **[test_py.png](assets/test_py.png)**, keep the settings above and click **Compress Image**. Open **Pipeline**, select the **Y** channel and enter **1865** in the block selector. The inspector counts from zero, so the position reads *Block 1866 of 3822*.

### 1–4 · From pixels to frequencies

The encoder converts RGB to YCbCr, halves the horizontal resolution of the two color channels in 4:2:2 mode, then pads the edges and splits each channel into 8×8 blocks. It subtracts 128 from each sample before applying the forward discrete cosine transform (FDCT).

![FDCT inspector showing the luminance block, coefficient matrix and magnitude heatmap](docs/screenshots/fdct.png)

### 5 · Where detail disappears

Quantization divides each coefficient by the corresponding entry in the quality table and rounds the result. In this block, **34 of 64 coefficients become zero**. Try quality 30, compress again and check how many coefficients survive in the same block.

![Quantization inspector comparing the FDCT input, quality 70 table and 34 zero coefficients](docs/screenshots/quantization.png)

### 6–8 · From zeros to bits

Zigzag scanning puts low frequencies first. Run-length encoding groups consecutive zeros, then Huffman coding assigns shorter codes to common symbols. The studio packs the bits and decoding information into the container.

![Huffman inspector showing block symbols, the code table and a preview of the packed bitstream](docs/screenshots/huffman.png)

The decoder reverses these steps and crops away padding. Reopening a saved container restores the image. To inspect intermediate values, compress the source image again in the current session.

## Run from source

With Python 3.10 or newer in an active virtual environment, run these commands from the repository root.

```sh
python -m pip install -e . -r gui/requirements.txt
python gui/main.py
```

For a packaged build, see [GitHub Releases](https://github.com/20Mahmoud06/jpeg-image-compression-studio/releases) and the setup instructions for [Windows x64](releases/windows/README.md) or [Linux x86-64](releases/linux/README.md).

## Tests and further reading

```sh
python -m pip install pytest
python -m pytest -q tests gui/tests
```

On a headless machine, set `QT_QPA_PLATFORM=offscreen` before running the tests.

- [Python examples, color conversion and DCT math](docs/codec.md)
- [Zigzag scan order](docs/zigzag.md)
- [Backend architecture and container layout](docs/BACKEND_INTEGRATION.md)
- [Codec source](src/jpeg_studio/) · [Desktop interface](gui/) · [Test suite](tests/)
