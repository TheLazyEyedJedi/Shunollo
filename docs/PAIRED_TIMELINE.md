# Paired count timelines (source preview)

The optional `PairedTimeline` class in `shunollo_core.perception.paired_timeline` retains two ordered count channels on a fixed grid. No existing transducer behavior changes.

```python
from shunollo_core.perception.paired_timeline import PairedTimeline

t = PairedTimeline(period_ns=1_000_000_000, samples=((3, 0), (0, 3), (0, 0), (1, 0)))
assert PairedTimeline.decode(t.encode()) == t
summary = t.describe(blocks=2, lags=(1, 2))
```

## Original integer rows (v1)

Each row stores relative integer nanoseconds, total count and first minus second. Gaps are explicit pairs of nulls. Preserve integers exactly in transit. Totals and offsets may exceed JavaScript safe integers. Source counts range from 0 through 2**53 minus one. The caller owns channel names, units, absolute origin, coverage and binning. No inference of sub-bin timing or interpolation occurs.

## Portable direct pairs (v2)

Use `encode_portable()` when JSON passes through a system that parses all
numbers as binary64. Each source count is already within the safe integer
range. Store the pair directly and derive its offset from the array index.
The positive period is canonical decimal text through 2⁶⁴ − 1 nanoseconds.
A null sample marks a gap, distinct from the measured pair [0, 0].

```python
import json
from shunollo_core.perception.paired_timeline import PairedTimeline

timeline = PairedTimeline(1_000_000_000, ((2**53 - 1, 2), None, (0, 0)))
payload = json.loads(json.dumps(timeline.encode_portable()))
assert payload["period_ns"] == "1000000000"
assert payload["samples"][1] is None
assert PairedTimeline.decode(payload) == timeline
```

The original `encode()` remains v1. Choose v2 only when the consumer knows
that format. A reader must preserve order and empty positions. Convert the
period to an exact integer before multiplying by the index. In JavaScript
use `BigInt` for a large period, offset or total. A transport that edits
the array cannot be detected from v2 alone. Bind an independent sequence
identifier, expected length and integrity check at the host boundary.

## What the format test measures

The [transport check](../scripts/check_paired_transport.py) compares Python
objects before and after one Node.js JSON parse and stringify cycle. It
tests 11 count values in both positions at five periods, with a gap, a
swapped pair and a measured zero. These 605 boundary cases deliberately
stress numeric precision. They do not estimate the frequency of real loss.

| Encoding | Exact | Rejected | Changed without rejection |
| --- | ---: | ---: | ---: |
| v1 with numeric offsets and totals | 190 | 415 | 0 |
| Direct counts and numeric period | 363 | 0 | 242 |
| Direct counts and decimal period | 605 | 0 | 0 |
| v2 with a version and named fields | 605 | 0 | 0 |

Measured with CPython 3.12.14 and Node.js 24.24.0. The simple text-period
control also preserved every input and used fewer bytes. v2 adds named
fields, version dispatch and validation. A Python-only JSON round trip
that preserves arbitrary integers succeeds with v1.

## Summaries

The optional descriptor rejects gaps. It returns three lossy arrays.

- Sequence contains ordered equal-block means of log1p of total count.
- Rhythm contains uncentered cosine similarity of that log series with itself at each requested lag.
- Direction contains signed count imbalance divided by total (zero if silent), simultaneous cosine similarity of the two log1p channels, then first-leading-second and second-leading-first similarities for each lag.

For a zero norm the similarity is defined as zero. Lags are positive bin offsets. Similarity at a lag neither proves periodicity nor establishes causality. Constant signals, symmetric waveforms and short overlaps can produce high similarities. The original timeline is required for exact recovery.
