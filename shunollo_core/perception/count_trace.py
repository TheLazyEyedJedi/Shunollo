"""A single-channel count reference. Keep exact measurements apart from the display."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

VERSION = "count-trace-v1"
UINT64_MAX = 2**64 - 1


def _parse(text: str) -> int:
    if type(text) is not str or not re.fullmatch(r"0|[1-9][0-9]{0,19}", text):
        raise ValueError("expected canonical unsigned decimal text")
    return int(text)


@dataclass(frozen=True)
class CountTrace:
    """Uniform, relative, half-open bins of unsigned counts, with None for gaps.

    A timestamp denotes a bin's left boundary. It cannot resolve the time of
    an individual event within that bin. Absolute origins and units belong to
    the caller. For discrete events with exact instants use EventTimeline.
    """

    period_ns: int
    samples: tuple[int | None, ...]

    def __post_init__(self):
        if type(self.period_ns) is not int or not 1 <= self.period_ns <= UINT64_MAX:
            raise ValueError("expected a positive period in nanoseconds")
        if type(self.samples) is not tuple or not self.samples:
            raise ValueError("expected a nonempty tuple of counts")
        if any(
            v is not None and (type(v) is not int or not 0 <= v <= UINT64_MAX)
            for v in self.samples
        ):
            raise ValueError("expected unsigned 64-bit counts or explicit gaps")

    def encode(self) -> dict:
        """Use decimal strings so binary64 JSON readers cannot merge adjacent counts."""
        return {
            "version": VERSION,
            "period_ns": str(self.period_ns),
            "counts": [None if v is None else str(v) for v in self.samples],
        }

    @classmethod
    def decode(cls, data: dict) -> CountTrace:
        if (
            type(data) is not dict
            or set(data) != {"version", "period_ns", "counts"}
            or data["version"] != VERSION
            or type(data["counts"]) is not list
        ):
            raise ValueError("expected a count trace")
        return cls(
            _parse(data["period_ns"]),
            tuple(None if v is None else _parse(v) for v in data["counts"]),
        )

    def log_coordinates(self) -> tuple[float | None, ...]:
        """A lossy log1p reference. Never recover a count or locate a peak from it."""
        return tuple(None if v is None else math.log1p(v) for v in self.samples)

    def summary(self) -> dict:
        """Compute observed totals and all positive peak positions before projection."""
        seen = [x for x in self.samples if x is not None]
        maximum = max(seen, default=None)
        last = self.samples[-1]
        return {
            "observed_bins": len(seen),
            "missing_bins": len(self.samples) - len(seen),
            "observed_sum": str(sum(seen)) if seen else None,
            "current": None if last is None else str(last),
            "observed_max": None if maximum is None else str(maximum),
            "positive_peak_offsets_ns": [
                str(i * self.period_ns)
                for i, x in enumerate(self.samples)
                if maximum and x == maximum
            ],
        }
