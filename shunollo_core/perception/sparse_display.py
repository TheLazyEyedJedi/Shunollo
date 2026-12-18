"""Optional digital display for nonnegative series with meaningful measured zeroes.

The caller supplies coverage. This representation has an explicit occurrence
bit, a continuous reference coordinate, and a lossy eight-bit light level.
"""

from __future__ import annotations

import numpy as np

from .reference_projection import ReferenceScale, audiovisual, numeric

VERSION = "positive-magnitude-v1"


def nonnegative(values):
    x = numeric(values)
    if np.any(x < 0):
        raise ValueError("negative readings require a signed scale")
    return x


def fit_magnitudes(reference, *, resolution: float) -> ReferenceScale:
    """Calibrate on observed positive magnitudes only. Abstain if none exist."""
    x = nonnegative(reference)
    if x.ndim != 1 or not np.any(x > 0):
        raise ValueError("need a series with at least one observed positive value")
    return ReferenceScale.fit(x[x > 0], resolution=resolution)


def positive_codes(unit, active):
    """Quantize [0,1] into 255 equal active cells and one separate zero."""
    u = numeric(unit)
    if np.ma.isMaskedArray(active):
        raise ValueError("supply a complete boolean activity mask")
    mask = np.asarray(active)
    if mask.dtype.kind != "b" or mask.shape != u.shape or np.any((u < 0) | (u > 1)):
        raise ValueError("expected normalized display with matching boolean activity")
    return np.where(mask, np.minimum(255, 1 + np.floor(255 * u)), 0).astype(np.uint8)


def project(values, reference: ReferenceScale):
    """Exact zero mutes this channel. A gap must be retained outside this call."""
    x = nonnegative(values)
    active = x > 0
    z = reference.forward(x)
    output = audiovisual(z)
    codes = positive_codes(output["brightness"], active)
    return {
        "coordinate": z,
        "active": active,
        "brightness8": codes,
        "pitch_hz": np.where(active, output["pitch_hz"], 0.0),
        "relative_gain": np.where(active, output["relative_gain"], 0.0),
        "at_limit": active & output["at_limit"],
    }


def midpoint(codes, reference: ReferenceScale):
    """Approximate readout of active cell centers in original units.

    Rounding and minimum active values depend on the caller's unit. The result
    can be negative or very far outside the observed range near a display limit.
    Never use this estimate to overwrite a measurement.
    """
    c = numeric(codes)
    if np.any((c < 0) | (c > 255) | (np.rint(c) != c)):
        raise ValueError("expected integer codes in 0 through 255")
    # Code zero is separate. Use a harmless neutral coordinate for its unused inverse.
    v = np.where(c > 0, 2 * ((c - 0.5) / 255) - 1, 0.0)
    z = 3 * v / np.sqrt(1 - v * v)
    return np.where(c > 0, reference.inverse(z), 0.0)
