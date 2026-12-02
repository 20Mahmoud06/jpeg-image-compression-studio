"""Data definitions and illustrative sample content for the 8 JPEG pipeline stages."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PipelineStageData:
    """Immutable definition for a single stage in the JPEG Pipeline page."""

    number: int
    name: str
    banner_title: str
    banner_description: str
    input_title: str
    matrix_title: str
    heatmap_title: str
    about_text: str
    input_kind: str
    matrix_kind: str
    heatmap_kind: str
    matrix_rows: list[list[str]] = field(default_factory=list)
    table_headers: list[str] = field(default_factory=list)
    table_rows: list[list[str]] = field(default_factory=list)


# Illustrative 8x8 FDCT coefficient matrix (matching the reference visual)
_FDCT_MATRIX: list[list[str]] = [
    ["1024", "-12", "8", "4", "2", "1", "0", "-1"],
    ["-15", "6", "3", "1", "0", "-1", "0", "0"],
    ["7", "2", "0", "0", "0", "0", "0", "0"],
    ["3", "1", "0", "0", "0", "0", "0", "0"],
    ["1", "0", "0", "0", "0", "0", "0", "0"],
    ["0", "0", "0", "0", "0", "0", "0", "0"],
    ["0", "0", "0", "0", "0", "0", "0", "0"],
    ["-1", "0", "0", "0", "0", "0", "0", "0"],
]

# Illustrative 8x8 level-shifted block values (-128..127)
_BLOCKING_MATRIX: list[list[str]] = [
    ["42", "45", "38", "24", "18", "12", "5", "-2"],
    ["40", "43", "35", "20", "14", "9", "2", "-6"],
    ["36", "37", "29", "15", "10", "4", "-3", "-10"],
    ["28", "26", "19", "8", "3", "-4", "-9", "-14"],
    ["18", "15", "9", "1", "-5", "-11", "-15", "-19"],
    ["10", "7", "2", "-6", "-12", "-17", "-21", "-24"],
    ["3", "-1", "-7", "-14", "-19", "-23", "-27", "-30"],
    ["-4", "-8", "-14", "-20", "-25", "-28", "-31", "-34"],
]

# Illustrative quantized 8x8 matrix (many high-frequency zeros)
_QUANTIZED_MATRIX: list[list[str]] = [
    ["64", "-1", "1", "0", "0", "0", "0", "0"],
    ["-1", "1", "0", "0", "0", "0", "0", "0"],
    ["1", "0", "0", "0", "0", "0", "0", "0"],
    ["0", "0", "0", "0", "0", "0", "0", "0"],
    ["0", "0", "0", "0", "0", "0", "0", "0"],
    ["0", "0", "0", "0", "0", "0", "0", "0"],
    ["0", "0", "0", "0", "0", "0", "0", "0"],
    ["0", "0", "0", "0", "0", "0", "0", "0"],
]

PIPELINE_STAGES: list[PipelineStageData] = [
    PipelineStageData(
        number=1,
        name="Color Conversion",
        banner_title="Color Conversion — RGB to YCbCr",
        banner_description="Separate brightness (Y) from chrominance (Cb, Cr) to match human visual perception.",
        input_title="RGB Input Channels",
        matrix_title="YCbCr Sample Values",
        heatmap_title="Y, Cb, Cr Channel Planes",
        about_text=(
            "Human vision is far more sensitive to luminance (Y) than to color differences "
            "(Cb and Cr). Converting RGB pixels into YCbCr allows later stages to compress "
            "chrominance more aggressively without noticeable visual loss."
        ),
        input_kind="rgb_channels",
        matrix_kind="table",
        heatmap_kind="ycbcr_planes",
        table_headers=["Channel", "Formula / Role", "Sample"],
        table_rows=[
            ["R, G, B", "8-bit Input", "(180, 110, 75)"],
            ["Y", "Luma (Brightness)", "127.0"],
            ["Cb", "Blue Difference", "98.6"],
            ["Cr", "Red Difference", "165.8"],
        ],
    ),
    PipelineStageData(
        number=2,
        name="Chroma Subsampling",
        banner_title="Chroma Subsampling — 4:4:4 vs 4:2:2",
        banner_description="Reduce horizontal chrominance resolution while keeping full luminance detail.",
        input_title="Full vs Subsampled Grid",
        matrix_title="Supported Academic Modes",
        heatmap_title="Chroma Sampling Comparison",
        about_text=(
            "Chroma subsampling lowers the spatial resolution of Cb and Cr planes while "
            "preserving every Y sample. This academic pipeline supports 4:4:4 (no reduction) "
            "and 4:2:2 (horizontal 2:1 chroma reduction using average or nearest)."
        ),
        input_kind="chroma_input",
        matrix_kind="table",
        heatmap_kind="chroma_grid",
        table_headers=["Mode", "Y : Cb : Cr", "Chroma Width"],
        table_rows=[
            ["4:4:4", "Full : Full : Full", "100% (W)"],
            ["4:2:2", "Full : Half : Half", "50% (W / 2)"],
            ["Method", "average / nearest", "Edge-safe"],
        ],
    ),
    PipelineStageData(
        number=3,
        name="Blocking & Level Shifting",
        banner_title="Blocking & Level Shifting — 8×8 Blocks",
        banner_description="Pad channels to multiples of 8, split into 8×8 blocks, and shift values by -128.",
        input_title="Padded Channel Grid",
        matrix_title="Level-Shifted Block (-128)",
        heatmap_title="8×8 Block Partitioning",
        about_text=(
            "Each channel is edge-padded to a multiple of 8 pixels and partitioned into "
            "non-overlapping 8×8 blocks. Subtracting 128 centers unsigned [0, 255] values "
            "around zero ([-128, 127]) before computing the DCT."
        ),
        input_kind="blocking_input",
        matrix_kind="matrix",
        heatmap_kind="blocking_grid",
        matrix_rows=_BLOCKING_MATRIX,
    ),
    PipelineStageData(
        number=4,
        name="FDCT",
        banner_title="FDCT - Forward Discrete Cosine Transform",
        banner_description="Convert each 8×8 block into frequency coefficients.",
        input_title="Input Block (8 × 8)",
        matrix_title="DCT Coefficients",
        heatmap_title="DCT Coefficient Heatmap",
        about_text=(
            "FDCT transforms spatial data into the frequency domain, concentrating most "
            "energy in low frequencies (top-left DC and near-DC coefficients) while leaving "
            "high-frequency detail near zero."
        ),
        input_kind="fdct_block",
        matrix_kind="matrix",
        heatmap_kind="fdct_heatmap",
        matrix_rows=_FDCT_MATRIX,
    ),
    PipelineStageData(
        number=5,
        name="Quantization",
        banner_title="Quantization — Quality-Scaled Lossy Step",
        banner_description="Divide DCT coefficients by a quality-scaled quantization matrix and round.",
        input_title="DCT Coefficient Input",
        matrix_title="Quantized Coefficients",
        heatmap_title="Quantized Energy Heatmap",
        about_text=(
            "Quantization is the primary lossy step in JPEG. Each frequency coefficient is "
            "divided by its corresponding quantization table entry (scaled by the quality "
            "factor) and rounded, zeroing out most high-frequency terms."
        ),
        input_kind="quant_input",
        matrix_kind="matrix",
        heatmap_kind="quant_heatmap",
        matrix_rows=_QUANTIZED_MATRIX,
    ),
    PipelineStageData(
        number=6,
        name="Zigzag Ordering",
        banner_title="Zigzag Ordering — 2D to 1D Scan",
        banner_description="Traverse the 8×8 quantized block diagonally from low to high frequencies.",
        input_title="8×8 Quantized Block",
        matrix_title="Ordered 1D Sequence",
        heatmap_title="Zigzag Traversal Path",
        about_text=(
            "Zigzag ordering converts the 8×8 coefficient matrix into a 64-element 1D "
            "vector ordered from lowest frequency (DC) to highest frequency, grouping "
            "trailing zeros together for efficient Run-Length Encoding."
        ),
        input_kind="zigzag_input",
        matrix_kind="table",
        heatmap_kind="zigzag_path",
        table_headers=["Index", "Position", "Value"],
        table_rows=[
            ["0 (DC)", "(0, 0)", "64"],
            ["1", "(0, 1)", "-1"],
            ["2", "(1, 0)", "-1"],
            ["3..5", "(2,0),(1,1),(0,2)", "1, 1, 1"],
            ["6..63", "High freq.", "0, 0, ... 0"],
        ],
    ),
    PipelineStageData(
        number=7,
        name="RLE",
        banner_title="RLE — Run-Length Encoding",
        banner_description="Compactly represent runs of zero AC coefficients as (run, level) pairs.",
        input_title="Zigzag 1D Stream",
        matrix_title="Run-Length Pairs",
        heatmap_title="Zero-Run Compression",
        about_text=(
            "Run-Length Encoding replaces consecutive zeros in the AC coefficients with "
            "(zero_run, value) pairs and appends an End-of-Block (EOB) marker once all "
            "remaining coefficients in the 8×8 block are zero."
        ),
        input_kind="rle_input",
        matrix_kind="table",
        heatmap_kind="rle_bars",
        table_headers=["Token", "Meaning", "Output"],
        table_rows=[
            ["DC", "Predicted diff", "64"],
            ["(0, -1)", "0 zeros, val -1", "Pair 1"],
            ["(0, -1)", "0 zeros, val -1", "Pair 2"],
            ["(2, 1)", "2 zeros, val 1", "Pair 3"],
            ["EOB", "Remaining zeros", "(0, 0)"],
        ],
    ),
    PipelineStageData(
        number=8,
        name="Huffman Encoding",
        banner_title="Huffman Encoding — Entropy Bitstream",
        banner_description="Assign shorter variable-length bit codes to frequent symbols and pack into JICS.",
        input_title="Symbol Frequencies",
        matrix_title="Huffman Code Table",
        heatmap_title="Huffman Binary Tree",
        about_text=(
            "Huffman coding is a lossless entropy stage that builds prefix-free binary "
            "codes from symbol frequencies—assigning the shortest bit strings to common "
            "tokens like EOB and small AC pairs—before bit-packing into the JICS container."
        ),
        input_kind="huffman_input",
        matrix_kind="table",
        heatmap_kind="huffman_tree",
        table_headers=["Symbol", "Freq.", "Codeword"],
        table_rows=[
            ["EOB (0x00)", "42%", "0"],
            ["(0, ±1)", "28%", "10"],
            ["(0, ±2)", "15%", "110"],
            ["(1, ±1)", "10%", "1110"],
            ["Other", "5%", "1111..."],
        ],
    ),
]
