# Paired count timelines (source preview)

The optional PairedTimeline class in shunollo_core.perception.paired_timeline retains two ordered count channels on a fixed grid. No existing transducer behavior changes.

```python
from shunollo_core.perception.paired_timeline import PairedTimeline

t = PairedTimeline(period_ns=1_000_000_000, samples=((3, 0), (0, 3), (0, 0), (1, 0)))
assert PairedTimeline.decode(t.encode()) == t
summary = t.describe(blocks=2, lags=(1, 2))
```

Each row stores relative integer nanoseconds, total count and first minus second. Gaps are explicit pairs of nulls. Preserve integers exactly in transit. Totals and offsets may exceed JavaScript safe integers. Source counts range from 0 through 2**53 minus one. The caller owns channel names, units, absolute origin, coverage and binning. No inference of sub-bin timing or interpolation occurs.

The optional descriptor rejects gaps. It returns three lossy arrays.

- Sequence contains ordered equal-block means of log1p of total count.
- Rhythm contains uncentered cosine similarity of that log series with itself at each requested lag.
- Direction contains signed count imbalance divided by total (zero if silent), simultaneous cosine similarity of the two log1p channels, then first-leading-second and second-leading-first similarities for each lag.

For a zero norm the similarity is defined as zero. Lags are positive bin offsets. Similarity at a lag neither proves periodicity nor establishes causality. Constant signals, symmetric waveforms and short overlaps can produce high similarities. The original timeline is required for exact recovery.
