"""Service boundary wrapping the existing jpeg_studio backend public APIs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from PyQt6.QtGui import QImage

from jpeg_studio.core.entropy.entropy_coding import (
    ac_symbol,
    get_category,
    run_length_encode,
)
from jpeg_studio.core.entropy.huffman_decoding import HuffmanTable
from jpeg_studio.core.entropy.zigzag import zigzag_order
from jpeg_studio.core.metrics import calculate_all_metrics
from jpeg_studio.pipeline import compress_image, decompress_image
from jpeg_studio.storage.compression_container import load_container, save_container
from jpeg_studio.storage.image_io import load_image, save_image

ALLOWED_SUBSAMPLING_MODES = ("4:2:2", "4:4:4")
ALLOWED_SUBSAMPLING_METHODS = ("average", "nearest")


def numpy_rgb_to_qimage(array: np.ndarray) -> QImage:
    """Convert an RGB uint8 NumPy array (H, W, 3) into a standalone QImage."""
    contiguous = np.ascontiguousarray(array, dtype=np.uint8)
    height, width, channels = contiguous.shape
    if channels != 3:
        raise ValueError(f"Expected 3 RGB channels; got {channels}.")
    bytes_per_line = channels * width
    qimg = QImage(
        contiguous.data,
        width,
        height,
        bytes_per_line,
        QImage.Format.Format_RGB888,
    )
    return qimg.copy()


def numpy_gray_to_qimage(channel: np.ndarray) -> QImage:
    """Convert a 2D numeric channel into a standalone Format_Grayscale8 QImage."""
    clipped = np.rint(np.clip(channel, 0.0, 255.0)).astype(np.uint8)
    contiguous = np.ascontiguousarray(clipped)
    height, width = contiguous.shape
    qimg = QImage(
        contiguous.data,
        width,
        height,
        width,
        QImage.Format.Format_Grayscale8,
    )
    return qimg.copy()


def backend_zigzag_coords() -> list[tuple[int, int]]:
    """Return the exact 8x8 (row, col) traversal coordinates used by zigzag_order."""
    index_grid = [[r * 8 + c for c in range(8)] for r in range(8)]
    return [divmod(idx, 8) for idx in zigzag_order(index_grid)]


def analyze_block_entropy(
    zigzag_blocks: list[list[int]],
    block_index: int,
    dc_codes: dict[int, str],
    ac_codes: dict[int, str],
) -> dict[str, Any]:
    """Compute exact RLE pairs and Huffman symbols/codes for one block."""
    seq = [int(v) for v in zigzag_blocks[block_index]]
    prev_dc = int(zigzag_blocks[block_index - 1][0]) if block_index > 0 else 0
    dc_diff = seq[0] - prev_dc
    dc_cat = get_category(dc_diff)
    rle_pairs = run_length_encode(seq[1:])
    ac_entries: list[dict[str, Any]] = []
    for run, val in rle_pairs:
        cat = get_category(val)
        sym = ac_symbol(run, cat)
        ac_entries.append(
            {
                "run": run,
                "value": val,
                "category": cat,
                "symbol": sym,
                "code": ac_codes.get(sym, ""),
            }
        )
    return {
        "dc_value": seq[0],
        "previous_dc": prev_dc,
        "dc_diff": dc_diff,
        "dc_category": dc_cat,
        "dc_code": dc_codes.get(dc_cat, ""),
        "rle_pairs": rle_pairs,
        "ac_entries": ac_entries,
    }


class BackendService:
    """Stateless wrapper around jpeg_studio public APIs."""

    @staticmethod
    def load_rgb_image(path: str | Path) -> np.ndarray:
        return load_image(path)

    @staticmethod
    def save_rgb_image(image: np.ndarray, path: str | Path) -> None:
        save_image(image, path)

    @staticmethod
    def compress(
        image: np.ndarray,
        quality: int,
        subsampling_mode: str = "4:2:2",
        subsampling_method: str = "average",
        collect_trace: bool = False,
    ) -> dict[str, Any]:
        if subsampling_mode not in ALLOWED_SUBSAMPLING_MODES:
            raise ValueError(
                f"Unsupported subsampling mode '{subsampling_mode}'. "
                f"Supported modes: {', '.join(ALLOWED_SUBSAMPLING_MODES)}."
            )
        if subsampling_method not in ALLOWED_SUBSAMPLING_METHODS:
            raise ValueError(
                f"Unsupported subsampling method '{subsampling_method}'. "
                f"Supported methods: {', '.join(ALLOWED_SUBSAMPLING_METHODS)}."
            )
        return compress_image(
            image,
            quality=int(quality),
            subsampling_mode=subsampling_mode,
            subsampling_method=subsampling_method,
            collect_trace=collect_trace,
        )

    @staticmethod
    def decompress(container_or_bytes: Any) -> np.ndarray:
        return decompress_image(container_or_bytes)

    @staticmethod
    def compute_metrics(
        original_image: np.ndarray,
        reconstructed_image: np.ndarray,
        original_size: int,
        compressed_size: int,
    ) -> dict[str, float]:
        return calculate_all_metrics(
            original_image,
            reconstructed_image,
            original_size,
            compressed_size,
        )

    @staticmethod
    def save_jics(container: dict[str, Any], path: str | Path) -> None:
        save_container(container, path)

    @staticmethod
    def load_jics(path: str | Path) -> tuple[dict[str, Any], int]:
        p = Path(path)
        container = load_container(p)
        return container, p.stat().st_size
