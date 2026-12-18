# Irregular event times (source preview)

Use `EventTimeline` when individual event times matter. A fixed count grid can lose the order and separation of events within each bin. The timeline preserves integer times relative to a caller-supplied origin, including ties. It has no default period search or action policy.

```python
import json
from shunollo_core.perception.event_timeline import EventTimeline

# One tick is a millisecond. The interval covers [0, 1,000) milliseconds.
t = EventTimeline(tick_ns=1_000_000, duration_ticks=1000,
                  offsets=(10, 110, 210, 410, 510, 610, 910))
wire = json.loads(json.dumps(t.encode()))
assert EventTimeline.decode(wire) == t
assert t.phase_consistency((50, 100, 400)) == (1.0, 1.0, None)
```

## Data contract

The versioned encoding stores tick duration in nanoseconds, window duration in ticks, successive integer deltas from zero and half-open gap pairs in ticks. The first delta is the first offset. Equal times produce a zero delta. Both a wholly silent observation and an entirely unobserved window can be represented. Known gaps must be sorted, nonoverlapping and merged if touching. Gaps cannot contain events. Every serialized integer is in the interval from zero to 2⁵³ − 1 inclusive. Durations are positive. The product of tick duration and offset can exceed the exact integer range of floating point. Keep them separate on interchange.

Round trips preserve only supplied timing, multiplicity, units and coverage. The caller owns clock origin, clock quality, event definitions, identifiers and any attributes. Encoding an event rounded to a tick cannot recover its sub-tick time. Gaps are declared by the caller and cannot be inferred from silence.

## Optional descriptor

The descriptor implements [pairwise phase consistency (Vinck et al., 2010)](https://pubmed.ncbi.nlm.nih.gov/20114076/). For period p and offsets t, let z be the sum of unit phasors with angles 2πt/p. The squared magnitude includes n self-pairs. Subtracting n and dividing by n(n−1) gives the mean cosine of distinct event-pair phase differences in linear time per period. Integer modular reduction precedes conversion to floating point. Legal values range from −1/(n−1) to 1. Translating or reflecting all events leaves the descriptor unchanged. Preserve the encoding to retain time direction.

Provide increasing whole periods of at least two ticks. Results follow that order. With fewer than two events or an event span shorter than the requested number of cycles (default three), the entry is `None`. A known gap rejects the entire descriptor. An absent event during a fully observed interval and missing coverage therefore have distinct semantics.

A high value can come from harmonics, clustered events, quantization, or repeated observations at the same instant. A small number of events can align by chance. Evaluating many periods increases the chance of a high maximum. A phase score alone does not establish a generating period, reliability, or a cause. Selecting a period, defining support and validating against suitable controls remain application decisions.
