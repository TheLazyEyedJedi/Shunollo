"""Robust scalar coordinates and a separate bounded audiovisual projection.

The caller chooses a reference and the unit resolution before observing the query.
No automatic fitting or persistent state. Keep original readings and coverage.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

VERSION = "reference-asinh-v1"
MAX_EXACT_INT = (1 << 53) - 1


def _check_unmasked(values, depth: int = 0) -> None:
    """Check containers before stacking can silently discard a member's mask."""
    if np.ma.isMaskedArray(values):
        raise ValueError("supply gaps explicitly")
    if isinstance(values, (list, tuple)):
        if depth >= 64:
            raise ValueError("too many nested measurement dimensions")
        for item in values:
            if isinstance(item, (list, tuple, np.ndarray)):
                _check_unmasked(item, depth + 1)


def numeric(values) -> np.ndarray:
    """Finite real arrays only. Missingness belongs in an explicit coverage mask."""
    _check_unmasked(values)
    if isinstance(values, (list, tuple)):
        # Validate before NumPy can promote a mixed list to float or integer.
        for item in np.asarray(values, dtype=object).flat:
            if isinstance(item, (bool, np.bool_)) or not isinstance(
                item, (int, float, np.integer, np.floating)
            ):
                raise ValueError("expected real measurements")  # noqa: TRY004 - uniform invalid measurement error
            if isinstance(item, (int, np.integer)) and abs(int(item)) > MAX_EXACT_INT:
                raise ValueError("integer exceeds working precision")
    x = np.asarray(values)
    if x.dtype.kind not in "iuf" or x.size == 0:
        raise ValueError("expected a nonempty real array")
    if x.dtype.kind in "iu" and (
        int(x.max()) > MAX_EXACT_INT or int(x.min()) < -MAX_EXACT_INT
    ):
        raise ValueError("subtract a precise integer origin before floating projection")
    if x.dtype.kind == "f" and x.dtype.itemsize > 8:
        raise ValueError("explicitly convert extended precision before projection")
    y = x.astype(np.float64, copy=False)
    if not np.isfinite(y).all():
        raise ValueError("provide finite measurements and mark gaps separately")
    return y


def _scalar(x) -> float:
    a = numeric(x)
    if a.ndim != 0:
        raise ValueError("expected a scalar")
    return float(a)


@dataclass(frozen=True)
class ReferenceScale:
    """One channel in a fixed unit. The MAD is unscaled and floored at resolution."""

    center: float
    scale: float

    def __post_init__(self):
        c, s = _scalar(self.center), _scalar(self.scale)
        if s <= 0:
            raise ValueError("scale must be positive")
        object.__setattr__(self, "center", c)
        object.__setattr__(self, "scale", s)

    @classmethod
    def fit(cls, reference, *, resolution: float) -> ReferenceScale:
        r = _scalar(resolution)
        x = numeric(reference)
        if x.ndim != 1 or r <= 0:
            raise ValueError("expected one reference series and positive resolution")
        with np.errstate(over="raise", invalid="raise"):
            try:
                center = np.median(x)
                mad = np.median(np.abs(x - center))
            except FloatingPointError as e:
                raise ValueError("reference exceeds working precision") from e
        return cls(center, max(mad, r))

    def forward(self, values):
        x = numeric(values)
        with np.errstate(over="ignore", under="ignore"):
            z = np.arcsinh((x - self.center) / self.scale)
        if not np.isfinite(z).all() or np.any((z == 0) & (x != self.center)):
            raise ValueError("projection exceeds working precision")
        return z

    def inverse(self, coordinates):
        z = numeric(coordinates)
        with np.errstate(over="ignore", under="ignore"):
            x = self.center + self.scale * np.sinh(z)
        if not np.isfinite(x).all():
            raise ValueError("inverse exceeds working precision")
        return x


def audiovisual(coordinates, *, width: float = 3.0):
    """Monotone soft display limits with pitch in Hz and brightness in [0, 1].

    A zero coordinate represents the reference center. The relative gain is a
    control signal, never a playback volume. Rendering policy belongs to the caller.
    """
    z = numeric(coordinates)
    w = _scalar(width)
    if w <= 0:
        raise ValueError("width must be positive")
    with np.errstate(over="ignore"):
        radius = np.hypot(w, z)
    if not np.isfinite(radius).all():
        raise ValueError("display range exceeds working precision")
    u = 0.5 + 0.5 * (z / radius)
    return {
        "brightness": u,
        "hue_degrees": 240.0 - 220.0 * u,
        "pitch_hz": 110.0 * np.exp2(4.0 * u),
        "relative_gain": np.sqrt(u),
        "at_limit": (u <= 0) | (u >= 1),
    }


def signed_area(first, second):
    """Oriented area of a piecewise linear path closed by a straight segment.

    Pairs are simultaneous samples on the last axis. Dividing a straight edge
    into more edges preserves this quantity. This is a summary of order only.
    """
    a, b = numeric(first), numeric(second)
    if a.ndim < 1 or a.shape != b.shape or a.shape[-1] < 2:
        raise ValueError("expected matching paths with at least two samples")
    with np.errstate(over="ignore", invalid="ignore"):
        a = a - a[..., :1]
        b = b - b[..., :1]
        result = 0.5 * np.sum(
            a[..., :-1] * b[..., 1:] - b[..., :-1] * a[..., 1:], axis=-1
        )
    if not np.isfinite(result).all():
        raise ValueError("path exceeds working precision")
    return result
