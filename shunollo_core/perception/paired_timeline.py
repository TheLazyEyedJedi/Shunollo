"""An ordered pair of count channels at a fixed cadence, with explicit gaps."""

from dataclasses import dataclass
from math import fsum, log1p, sqrt

VERSION = "paired-timeline-v1"
MAX_COUNT = 2**53 - 1


def _similarity(left, right):
    norm = sqrt(fsum(x * x for x in left) * fsum(y * y for y in right))
    if not norm:
        return 0.0
    return min(1.0, fsum(x * y for x, y in zip(left, right, strict=True)) / norm)


@dataclass(frozen=True)
class PairedTimeline:
    """Samples are (first, second) or None. Time is relative to the first bin."""

    period_ns: int
    samples: tuple[tuple[int, int] | None, ...]

    def __post_init__(self):
        if type(self.period_ns) is not int or self.period_ns <= 0:
            raise ValueError("period_ns must be a positive integer")
        if type(self.samples) is not tuple or not self.samples:
            raise ValueError("expected a nonempty tuple of samples")
        for sample in self.samples:
            if sample is not None and (
                type(sample) is not tuple
                or len(sample) != 2
                or any(type(x) is not int or not 0 <= x <= MAX_COUNT for x in sample)
            ):
                raise ValueError("expected a pair of unsigned counts or None")

    def encode(self):
        """Return JSON-compatible rows of relative time, total and signed difference."""
        return {
            "version": VERSION,
            "period_ns": self.period_ns,
            "rows": [
                [
                    i * self.period_ns,
                    *([None, None] if p is None else [p[0] + p[1], p[0] - p[1]]),
                ]
                for i, p in enumerate(self.samples)
            ],
        }

    @classmethod
    def decode(cls, data):
        """Check cadence, parity, range and missingness before reconstruction."""
        if type(data) is not dict or data.get("version") != VERSION:
            raise ValueError("unknown timeline format")
        period = data.get("period_ns")
        rows = data.get("rows")
        if type(period) is not int or period <= 0 or type(rows) is not list:
            raise ValueError("invalid cadence or rows")
        pairs = []
        for i, row in enumerate(rows):
            if (
                type(row) is not list
                or len(row) != 3
                or type(row[0]) is not int
                or row[0] != i * period
            ):
                raise ValueError("out-of-order or malformed row")
            _, total, delta = row
            if total is None and delta is None:
                pairs.append(None)
            elif type(total) is int and type(delta) is int and (total + delta) % 2 == 0:
                pairs.append(((total + delta) // 2, (total - delta) // 2))
            else:
                raise ValueError("inconsistent total and difference")
        return cls(period, tuple(pairs))

    def describe(self, *, blocks: int, lags: tuple[int, ...]):
        """Lossy summaries of complete windows. Lags count sample intervals."""
        n = len(self.samples)
        if type(blocks) is not int or blocks <= 0 or n % blocks:
            raise ValueError("blocks must divide the window")
        if (
            type(lags) is not tuple
            or not lags
            or any(type(k) is not int or not 0 < k < n for k in lags)
            or tuple(sorted(set(lags))) != lags
        ):
            raise ValueError(
                "expected increasing positive lags shorter than the window"
            )
        if None in self.samples:
            raise ValueError("incomplete window")
        a, b = zip(*self.samples, strict=True)
        total = [log1p(x + y) for x, y in self.samples]
        left, right = [log1p(x) for x in a], [log1p(y) for y in b]
        step = n // blocks
        sequence = [fsum(total[i : i + step]) / step for i in range(0, n, step)]
        rhythm = [_similarity(total[:-k], total[k:]) for k in lags]
        direction = [
            (sum(a) - sum(b)) / max(1, sum(a) + sum(b)),
            _similarity(left, right),
        ]
        for k in lags:
            direction.extend(
                (_similarity(left[:-k], right[k:]), _similarity(right[:-k], left[k:]))
            )
        return {"sequence": sequence, "rhythm": rhythm, "direction": direction}
