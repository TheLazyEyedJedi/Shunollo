# Worked examples

These examples use [Shunollo 0.4.1](../RELEASE_NOTES.md).

## Small count images

A one-row PNG can carry small count series without changing their
integers. Here the source explicitly observed all five intervals.

```python
from shunollo_core.perception.count_image import decode_counts, encode_counts

readings = [0, 1, 255, 256, 65_535]
image = encode_counts(readings)
assert decode_counts(image, expected_bins=5) == readings
```

Retain the original bytes. An image editor may change bit depth or size.
Keep start time and measurement units separately.

## Time resolution

The two sources below have the same counts if you aggregate ticks 0–9
and 10–19. They have different event instants.

```python
from shunollo_core.perception.event_timeline import EventTimeline

a = EventTimeline(tick_ns=1000, duration_ticks=20, offsets=(1, 1, 12))
b = EventTimeline(tick_ns=1000, duration_ticks=20, offsets=(7, 9, 18))
assert a.encode() != b.encode()
assert EventTimeline.decode(a.encode()).offsets == (1, 1, 12)
assert [sum(t // 10 == i for t in a.offsets) for i in range(2)] == [2, 1]
assert [sum(t // 10 == i for t in b.offsets) for i in range(2)] == [2, 1]
```

## Two channels

```python
from shunollo_core.perception.paired_timeline import PairedTimeline

samples = ((2, 0), (0, 2), None, (0, 0))
pair = PairedTimeline(period_ns=500_000_000, samples=samples)
assert PairedTimeline.decode(pair.encode_portable()).samples == samples
```

The third bin is missing. The last one was observed and empty.
The lag descriptor refuses a window containing a gap. An application
must decide whether there is enough coverage for a comparison.

## Other illustrations

The [example scripts](../examples/) explore different signal mappings.
They are historical demonstrations, with their own data assumptions.
No diagnostic, trading or maintenance decision was validated by these
examples. See [how to evaluate a representation](EXPLAINING_SHUNOLLO.md).
