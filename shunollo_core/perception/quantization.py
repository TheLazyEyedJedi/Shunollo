"""Conservative inverse ranges for quantized reference-asinh-v1 displays.

The result concerns digital control values, never perceptual discrimination.
Use raw readings when they exist. Missing samples have no display code.
"""

from __future__ import annotations

import numpy as np

from .reference_projection import MAX_EXACT_INT, ReferenceScale, numeric


def _integer(values, low, high):
    x = numeric(values)
    if np.any((x < low) | (x > high) | (x != np.rint(x))):
        raise ValueError("expected valid integer codes")
    return x.astype(np.int64)


def _search(reference, target, minimum, maximum, *, right):
    # Invert the actual forward function instead of evaluating a singular
    # expression at display endpoints. The sentinel is never evaluated.
    lo = np.full(target.shape, minimum, dtype=np.int64)
    hi = np.full(target.shape, maximum + 1, dtype=np.int64)
    while np.any(lo < hi):
        mid = lo + (hi - lo) // 2
        z = reference.forward(np.minimum(mid, maximum))
        u = 0.5 + 0.5 * (z / np.hypot(3.0, z))
        before = u <= target if right else u < target
        advance = before & (lo < hi)
        lo = np.where(advance, mid + 1, lo)
        hi = np.where(advance, hi, mid)
    return lo


def integer_bounds(
    reference: ReferenceScale,
    *,
    minimum: int,
    maximum: int,
    pitch_centihz=None,
    brightness8=None,
):
    """Return inclusive lower and upper integers for the default-width display.

    Require an explicit integer domain with resolution of at least one.
    Pitch is rounded to the nearest 0.01 Hz and supplied as integer hundredths.
    Brightness is rounded to the nearest 1/255. One or both may be provided.
    Their shapes must match. Preserve both sides of a rounding tie and pad the
    common display interval for small evaluation differences in binary64.

    An empty cell raises ValueError. This is a numerical enclosure on the
    given grid, not a proof for arbitrary floating point implementations.
    """
    if not isinstance(reference, ReferenceScale) or not (
        abs(reference.center) <= MAX_EXACT_INT and 1 <= reference.scale <= MAX_EXACT_INT
    ):
        raise ValueError("use a reference within the integer working range")
    if (
        type(minimum) is not int
        or type(maximum) is not int
        or not -MAX_EXACT_INT <= minimum <= maximum <= MAX_EXACT_INT
    ):
        raise ValueError("expected ordered exact integer limits")
    if pitch_centihz is None and brightness8 is None:
        raise ValueError("provide at least one digital code")
    # Unique codes often repeat. Search only once for each joint cell.
    pitch = (
        _integer(pitch_centihz, 11000, 176000) if pitch_centihz is not None else None
    )
    light = _integer(brightness8, 0, 255) if brightness8 is not None else None
    if pitch is not None and light is not None and pitch.shape != light.shape:
        raise ValueError("expected matching code shapes")
    if pitch is None:
        keys = light
    elif light is None:
        keys = pitch * 256
    else:
        keys = pitch * 256 + light
    codes, index = np.unique(keys.reshape(-1), return_inverse=True)
    low = np.zeros(len(codes))
    high = np.ones(len(codes))
    if light is not None:
        level = codes % 256
        low = np.maximum(low, (level - 0.5) / 255)
        high = np.minimum(high, (level + 0.5) / 255)
    if pitch is not None:
        hz100 = codes // 256
        low = np.maximum(low, np.log2((hz100 - 0.5) / 11000) / 4)
        high = np.minimum(high, np.log2((hz100 + 0.5) / 11000) / 4)
    pad = 64 * np.finfo(np.float64).eps
    left = _search(reference, low - pad, minimum, maximum, right=False)
    right = _search(reference, high + pad, minimum, maximum, right=True) - 1
    if np.any(left > right):
        raise ValueError("no integer matches these display codes in the domain")
    return left[index].reshape(keys.shape), right[index].reshape(keys.shape)
