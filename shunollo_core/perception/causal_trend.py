"""One-sided descriptive estimates for uniformly spaced, fully observed data.

Adapted from Heinrichs (2026), arXiv:2612.01962v1, section 2.2. No hypothesis
test, stopping rule or asymptotic guarantee is supplied by this module.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .reference_projection import numeric

VERSION = "trailing-quadratic-v1"


def _kernel(u):
    # Shifted quartic on [-1, 0]. Both boundary observations have zero weight.
    return (15.0 / 8) * (1 - (2 * u + 1) ** 2) ** 2


@lru_cache(maxsize=32)
def _weights(span, variance_span):
    u = np.arange(-span, 1, dtype=np.float64) / span
    design = np.column_stack((np.ones_like(u), u, u * u))
    root = np.sqrt(_kernel(u))
    coef = np.linalg.pinv(design * root[:, None]) * root
    coef[1] /= span
    w = _kernel(np.arange(-variance_span, 1, dtype=np.float64) / variance_span)
    return coef[:2], w / w.sum()


@dataclass(frozen=True)
class CausalTrend:
    """Bandwidths count sample intervals. Inputs use the last axis as time."""

    span: int = 9
    variance_span: int = 5
    block: int = 2

    def __post_init__(self):
        for i, minimum in ((self.span, 4), (self.variance_span, 2), (self.block, 1)):
            if type(i) is not int or not minimum <= i <= 65536:
                raise ValueError("invalid integer bandwidth or block size")

    @property
    def required_samples(self):
        return max(self.span + 1, self.variance_span + 2 * self.block + 1)

    def estimate(self, samples, *, period: float):
        """Return endpoint level, slope per time unit and past-block variance."""
        step = numeric(period)
        if step.ndim != 0 or step <= 0:
            raise ValueError("expected a positive scalar cadence")
        x = numeric(samples)
        if x.ndim < 1 or x.shape[-1] < self.required_samples:
            raise ValueError("insufficient contiguous samples")
        fit, w = _weights(self.span, self.variance_span)
        m, k = self.block, self.variance_span + 2 * self.block
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            signal = x[..., -self.span - 1 :]
            pivot = signal[..., -2:-1]
            terms = (signal - pivot) @ fit.T
            # At each past endpoint compare sums of two adjacent m-sample blocks.
            # Remove a common level to preserve differences under large offsets.
            recent = x[..., -k:] - pivot
            c = np.cumsum(recent, axis=-1)
            c = np.concatenate((np.zeros_like(pivot), c), axis=-1)
            q = (2 * c[..., m:-m] - c[..., : -2 * m] - c[..., 2 * m :]) ** 2 / (2 * m)
            result = (terms[..., 0] + pivot[..., 0], terms[..., 1] / step, q @ w)
        if not all(np.isfinite(v).all() for v in result):
            raise ValueError("estimate exceeds working precision")
        return result
