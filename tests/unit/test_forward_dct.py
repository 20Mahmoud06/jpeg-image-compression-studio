"""Reference-based correctness tests for the NumPy-optimized forward_dct."""

from __future__ import annotations

import numpy as np

from jpeg_studio.core.entropy.entropy_coding import (
    build_tables,
    encode_blocks,
    run_length_encode,
)
from jpeg_studio.core.entropy.zigzag import zigzag_order
from jpeg_studio.core.quantization.quantization import (
    get_quantization_matrix,
    quantize_block,
)
from jpeg_studio.core.transforms.blocking import process_image
from jpeg_studio.core.transforms.dct import calculate_coefficent, forward_dct
from jpeg_studio.core.color.conversion import rgb_to_ycbcr
from jpeg_studio.utils.subsampling_utils import downsample_chroma_safe


def _reference_forward_dct(block: np.ndarray | list[list[float]]) -> list[list[float]]:
    return [[calculate_coefficent(block, u, v) for v in range(8)] for u in range(8)]


def test_forward_dct_matches_reference_on_diverse_blocks() -> None:
    rng = np.random.default_rng(12345)

    zero_block = np.zeros((8, 8), dtype=np.float32)
    const_block = np.full((8, 8), 42.0, dtype=np.float32)
    neg_block = np.full((8, 8), -128.0, dtype=np.float32)
    high_freq = np.array(
        [[127.0 if (r + c) % 2 == 0 else -128.0 for c in range(8)] for r in range(8)],
        dtype=np.float32,
    )
    random_blocks = [
        rng.uniform(-128.0, 127.0, size=(8, 8)).astype(np.float32) for _ in range(25)
    ]

    qt_y = get_quantization_matrix("Y", 70)
    qt_c = get_quantization_matrix("Cb", 70)

    for block in [zero_block, const_block, neg_block, high_freq, *random_blocks]:
        ref = _reference_forward_dct(block)
        opt = forward_dct(block)

        assert isinstance(opt, list) and len(opt) == 8 and len(opt[0]) == 8
        assert np.allclose(opt, ref, atol=1e-3, rtol=1e-5)
        assert quantize_block(opt, qt_y) == quantize_block(ref, qt_y)
        assert quantize_block(opt, qt_c) == quantize_block(ref, qt_c)


def test_forward_dct_matches_reference_on_padded_real_image_blocks() -> None:
    rng = np.random.default_rng(99)
    # Non-multiple-of-8 image to exercise edge-padded blocks
    img = rng.integers(0, 256, size=(19, 27, 3), dtype=np.uint8)
    y, cb, cr = rgb_to_ycbcr(img)
    cb_sub, cr_sub, _ = downsample_chroma_safe(cb, cr, mode="4:2:2", method="average")
    proc = process_image(y, cb_sub, cr_sub)

    for ch in ("Y", "Cb", "Cr"):
        qt = get_quantization_matrix(ch, 70)
        ref_zz = []
        opt_zz = []
        for blk in proc[ch]["blocks"]:
            ref = _reference_forward_dct(blk)
            opt = forward_dct(blk)
            assert np.allclose(opt, ref, atol=1e-3, rtol=1e-5)
            q_ref = quantize_block(ref, qt)
            q_opt = quantize_block(opt, qt)
            assert q_opt == q_ref
            zz_ref = zigzag_order(q_ref)
            zz_opt = zigzag_order(q_opt)
            assert zz_opt == zz_ref
            assert run_length_encode(zz_opt[1:]) == run_length_encode(zz_ref[1:])
            ref_zz.append(zz_ref)
            opt_zz.append(zz_opt)

        dc_ref, ac_ref = build_tables([ref_zz])
        dc_opt, ac_opt = build_tables([opt_zz])
        assert dc_opt.codes == dc_ref.codes
        assert ac_opt.codes == ac_ref.codes
        assert encode_blocks(opt_zz, dc_opt, ac_opt) == encode_blocks(
            ref_zz, dc_ref, ac_ref
        )
