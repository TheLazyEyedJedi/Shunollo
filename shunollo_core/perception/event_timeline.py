"""Exact relative event times with optional pairwise phase consistency."""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from math import cos, fsum, sin, tau

VERSION = "event-timeline-v1"
MAX_TICK = (1 << 53) - 1


def _valid(value: object, lower: int = 0) -> bool:
    return type(value) is int and lower <= value <= MAX_TICK


@dataclass(frozen=True)
class EventTimeline:
    """Ordered instants and explicit gaps in [0, duration_ticks).

    Equal offsets are distinct events. The caller owns the absolute origin and
    the meaning of an event. Unobserved intervals are half-open and canonical
    (sorted, disjoint and nonadjacent).
    """

    tick_ns: int
    duration_ticks: int
    offsets: tuple[int, ...]
    gaps: tuple[tuple[int, int], ...] = ()

    def __post_init__(self) -> None:
        if not _valid(self.tick_ns, 1) or not _valid(self.duration_ticks, 1):
            raise ValueError("expected a positive tick and duration")
        if type(self.offsets) is not tuple or type(self.gaps) is not tuple:
            raise ValueError("expected tuples of instants and gaps")
        previous = -1
        for gap in self.gaps:
            if type(gap) is not tuple or len(gap) != 2:
                raise ValueError("expected gap pairs")
            start, stop = gap
            if not (
                _valid(start)
                and _valid(stop)
                and previous < start < stop <= self.duration_ticks
            ):
                raise ValueError("invalid or noncanonical gap")
            previous = stop
        previous = -1
        cursor = 0
        for t in self.offsets:
            if not _valid(t) or not previous <= t < self.duration_ticks:
                raise ValueError("invalid or decreasing offset")
            while cursor < len(self.gaps) and self.gaps[cursor][1] <= t:
                cursor += 1
            if cursor < len(self.gaps) and t >= self.gaps[cursor][0]:
                raise ValueError("event inside an observation gap")
            previous = t

    def encode(self) -> dict:
        """Give a JSON-compatible delta sequence that preserves multiplicity."""
        deltas = []
        last = 0
        for t in self.offsets:
            deltas.append(t - last)
            last = t
        return {
            "version": VERSION,
            "tick_ns": self.tick_ns,
            "duration_ticks": self.duration_ticks,
            "deltas": deltas,
            "gaps": [list(g) for g in self.gaps],
        }

    @classmethod
    def decode(cls, data: dict) -> EventTimeline:
        """Validate all fields, including the cumulative offset and gap bounds."""
        if (
            type(data) is not dict
            or data.keys() != {"version", "tick_ns", "duration_ticks", "deltas", "gaps"}
            or data["version"] != VERSION
        ):
            raise ValueError("unknown event timeline format")
        gaps = data["gaps"]
        deltas = data["deltas"]
        if type(gaps) is not list or type(deltas) is not list:
            raise ValueError("expected lists")
        if any(type(g) is not list or len(g) != 2 for g in gaps):
            raise ValueError("invalid observation gap")
        t = 0
        times = []
        for d in deltas:
            if not _valid(d):
                raise ValueError("expected a nonnegative integer delta")
            t += d
            times.append(t)
        return cls(
            data["tick_ns"],
            data["duration_ticks"],
            tuple(times),
            tuple((a, b) for a, b in gaps),
        )

    def phase_consistency(
        self, periods: tuple[int, ...], *, min_cycles: int = 3
    ) -> tuple[float | None, ...]:
        """Mean cosine of all distinct event-pair phase differences per period.

        Periods are in ticks. None marks insufficient event span at that period.
        A window with a known gap is never interpreted as completely observed.
        """
        if self.gaps:
            raise ValueError("incomplete observation window")
        if (
            type(periods) is not tuple
            or not periods
            or any(not _valid(p, 2) for p in periods)
            or any(b <= a for a, b in itertools.pairwise(periods))
        ):
            raise ValueError(
                "expected strictly increasing periods of at least two ticks"
            )
        if not _valid(min_cycles, 1):
            raise ValueError("expected a positive integer cycle count")
        n = len(self.offsets)
        if n < 2:
            return (None,) * len(periods)
        first = self.offsets[0]
        span = self.offsets[-1] - first
        results: list[float | None] = []
        for p in periods:
            if span < min_cycles * p:
                results.append(None)
                continue
            # Reduce relative times with integer arithmetic before conversion
            # to float. Remove the n self-pairs from the squared resultant.
            phase = [tau * (((t - first) % p) / p) for t in self.offsets]
            re = fsum(map(cos, phase))
            im = fsum(map(sin, phase))
            value = (re * re + im * im - n) / (n * (n - 1))
            results.append(min(1.0, max(-1 / (n - 1), value)))
        return tuple(results)
