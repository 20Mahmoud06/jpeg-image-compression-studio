import math

import numpy as np


def normalization_factor(k):
    """ k is the coefficent u or v"""
    if k == 0:
        return 1 / math.sqrt(2)
    else:
        return 1


def cosine_weight(pos, freq):
    """ pos for pixel x or y, freq for coefficent u or v"""
    return math.cos((math.pi * (2 * pos + 1) * freq) / 16)


def _build_dct_matrix() -> np.ndarray:
    """Build and cache the 8x8 forward DCT transform matrix: 1/2 * C(u) * cos((2x+1)u*pi/16)."""
    matrix = np.empty((8, 8), dtype=np.float64)
    for u in range(8):
        cu = normalization_factor(u)
        for x in range(8):
            matrix[u, x] = 0.5 * cu * cosine_weight(x, u)
    return matrix


_DCT_MATRIX = _build_dct_matrix()
_DCT_MATRIX_T = np.ascontiguousarray(_DCT_MATRIX.T)


def calculate_coefficent(block, u, v):
    """ this function will work on each value of the result """
    value = 0.0
    cu = normalization_factor(u)
    cv = normalization_factor(v)

    for x in range(8):
        for y in range(8):
            pixel = block[x][y]
            val1 = cosine_weight(x, u)
            val2 = cosine_weight(y, v)
            value += pixel * val1 * val2

    value *= (1 / 4) * cu * cv
    return value


def forward_dct(block):
    """ input will be 8 * 8 matrics after level shifting """
    arr = np.asarray(block, dtype=np.float64)
    if arr.shape != (8, 8):
        raise ValueError(f"Expected an 8x8 block; got shape {arr.shape}.")
    return (_DCT_MATRIX @ arr @ _DCT_MATRIX_T).tolist()
