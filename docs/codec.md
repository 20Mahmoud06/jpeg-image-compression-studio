# Python API and algorithm notes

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

See [BACKEND_INTEGRATION.md](BACKEND_INTEGRATION.md) for the full backend contract and `.jics` container specification.

One-call file API:

```python
from jpeg_studio.pipeline import compress_file, decompress_file

result = compress_file("input.png", "output.jics", quality=80)
reconstructed = decompress_file("output.jics", "output.png")
```

## Public and internal interfaces

Stable public interfaces:

- `jpeg_studio.pipeline` • `compress_image`, `decompress_image`,
  `compress_file`, `decompress_file`.
- `jpeg_studio.storage` • image loading/saving and the JICS container helpers.
- `jpeg_studio.core.metrics` • MSE, PSNR, SSIM, compression ratio, and size
  reduction.
- `jpeg_studio.utils.subsampling_utils` • odd-dimension-safe chroma helpers
  used by the pipeline.

Internal algorithm modules live under `jpeg_studio.core` (`color`,
`transforms`, `quantization`, and `entropy`). They are available for study and
testing, but GUI code should not call them directly. The pipeline owns stage
ordering, metadata, and entropy predictor-reset rules.

See `BACKEND_INTEGRATION.md` for the complete integration contract,
container layout, and GUI guidance.

## Pipeline overview

Forward:

```text
RGB -> YCbCr -> chroma subsampling -> padding/blocking/level shift
    -> FDCT -> quantization -> zigzag -> RLE/Huffman -> bit packing
    -> JICS container
```

Reverse:

```text
JICS container -> bit unpacking -> Huffman/RLE decode -> inverse zigzag
    -> dequantization -> IDCT -> inverse level shift/merge/crop
    -> chroma upsampling -> YCbCr-to-RGB
```

## RGB to YCbCr conversion

The color conversion stage takes an 8-bit RGB image and separates luma from
color information.

| Channel | What it represents |
| --- | --- |
| `Y` | Luma, a weighted combination of red, green, and blue that approximates perceived brightness |
| `Cb` | Blue difference, based on the difference between blue and luma |
| `Cr` | Red difference, based on the difference between red and luma |

The conversion uses NumPy to apply these formulas to every pixel:

```text
Y  =       0.299000 R + 0.587000 G + 0.114000 B
Cb = 128 - 0.168736 R - 0.331264 G + 0.500000 B
Cr = 128 + 0.500000 R - 0.418688 G - 0.081312 B
```

The `128` offset places neutral color at the midpoint of the 8-bit range. For
example, a gray pixel with RGB values `(90, 90, 90)` becomes approximately
`(90, 128, 128)` in YCbCr.

The input is a NumPy array with shape `(height, width, 3)`, dtype `uint8`, and
channels in RGB order. The function returns three `float32` arrays, each with
shape `(height, width)` and values clipped to `[0, 255]`.

## Forward Discrete Cosine Transform (FDCT)

The Forward Discrete Cosine Transform (FDCT) is a fundamental stage in JPEG compression. It transforms image data from the **spatial domain** into the **frequency domain**, making it easier to represent the image using fewer significant values.

Instead of describing the image only through pixel intensities, the FDCT represents each block as a combination of cosine functions with different frequencies.

### How It Works

The FDCT operates on an `8 × 8` block of image data. Before applying the transform, the pixel values are level-shifted by subtracting `128`, converting the original unsigned intensity range `[0, 255]` into a signed range approximately centered around zero.

This level shifting is performed before the FDCT:

```
f(x, y) = pixel(x, y) - 128
```

The transform then calculates an `8 × 8` matrix of frequency coefficients.

| **Coefficient** | **What it represents** |
| --------------- | ---------------------- |
| `F(0, 0)`       | The DC coefficient, representing the average intensity of the block relative to the level-shifted values |
| `F(u, v)`       | AC coefficients, representing different horizontal and vertical frequency components |

The DC coefficient corresponds to the lowest frequency in both directions. The remaining coefficients describe variations in intensity, such as gradual changes and finer details.

### Mathematical Formula

The implementation follows the standard two-dimensional FDCT formula:

\[
F(u,v)=\frac{1}{4}C(u)C(v)
\sum_{x=0}^{7}\sum_{y=0}^{7}
f(x,y)
\cos\left(\frac{(2x+1)u\pi}{16}\right)
\cos\left(\frac{(2y+1)v\pi}{16}\right)
\]

The normalization factor `C` is defined as:

```
C(0) = 1 / sqrt(2)
C(k) = 1, for k > 0
```

These factors ensure that the transform is properly normalized.

### Implementation

`src/jpeg_studio/core/transforms/dct.py` separates the one-time transform matrix construction from the per-block transform:

1. **One-time matrix construction (`_build_dct_matrix()`)**: At module load, an `8 × 8` DCT basis matrix `D` is precomputed and cached as `_DCT_MATRIX` (along with its contiguous transpose `_DCT_MATRIX_T`), where `D[u, x] = 0.5 * C(u) * cos((2x + 1) * u * pi / 16)`.
2. **Per-block transform (`forward_dct(block)`)**: Converts the `8 × 8` level-shifted block to `float64` and evaluates the 2D FDCT via NumPy matrix multiplication:

```python
D @ block @ D.T
```

The scalar `calculate_coefficent()` helper is retained in `dct.py` as a direct mathematical reference and is verified against `forward_dct()` in `tests/unit/test_forward_dct.py`.

### Input and Output

The function accepts a single `8 × 8` level-shifted image block (NumPy array or nested sequence).

- **Input shape:** `(8, 8)`
- **Input values:** Signed pixel values after subtracting `128`
- **Output shape:** `8 × 8` nested Python list (`list[list[float]]`)
- **Output values:** Floating-point frequency coefficients

The output is a coefficient matrix that can be passed to the next stage of JPEG compression, **Quantization**.

### Computational Complexity

- **Generalized `N × N` block**: Two `N × N` matrix multiplications (`D @ block @ D.T`) have computational complexity \[O(N^3)\] (compared with \[O(N^4)\] for a naive four-nested-loop scalar evaluation).
- **Fixed JPEG block size**: In this project, the block size is fixed at `8 × 8` (`N = 8`), and `D` is precomputed once rather than recomputed per block.
## Notes

- The custom `.jics` format is not a standard JPEG file.
- `compress_image` requires a non-empty uint8 RGB array.
- Quality must be an integer from 1 to 100.
- Supported subsampling modes are `4:4:4` and `4:2:2`; supported
  methods are `average` and `nearest`.
- The reconstructed image keeps the original height, width, and three RGB
  channels with dtype `uint8`.
