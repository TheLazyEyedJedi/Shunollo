# Reading a scalar stream

[0.3.12](RELEASE_0.3.12.md) introduced the working `scalar-v2` mapping.
The following example works with [0.3.14](RELEASE_0.3.14.md). It records
two values two seconds apart. The resulting 0.5 Hz describes the sampling
rate. Two readings give no evidence of an oscillation.

```python
from math import isclose, sqrt
from shunollo_core.perception.generic_transducer import ScalarTransducer

stream = ScalarTransducer("temperature", window_size=50, value_scale=100)
first = stream.ingest(20, timestamp=1000)
assert first.metadata["temporal_available"] is False

second = stream.ingest(25, timestamp=1002)
assert second.metadata["mapping_version"] == "scalar-v2"
assert second.frequency == 0.5
assert isclose(second.energy, sqrt((0.20**2 + 0.25**2) / 2))

third = stream.ingest(125, timestamp=1003)
assert third.metadata["normalization"]["clipped_samples"] == 1
assert third.metadata["raw_value"] == 125
```

The last reading contributes 1.0 to the normalized series. A reading of
150 would make the same contribution. Keep the original values, timestamps,
units and missing intervals alongside the representation if that distinction
matters. Multiple outputs from this mapping share one measurement source.

## Interpret the fields

| Field | Interpretation |
| --- | --- |
| `sample_count` | Number of readings retained. The window holds 2–4,096 samples at capacity. Elapsed duration can vary. |
| `energy` | Root mean square after clipping to the fixed scale and dividing by that scale. Dimensionless. |
| `frequency` | Number of gaps divided by elapsed seconds. Check `temporal_available` before using the first result. |
| `volatility` and `entropy` | Population standard deviation and discrete distribution entropy of the normalized readings. |
| `flux` | Magnitude of the latest normalized change per second, scaled by `flux_scale`, bounded and passed through the flux mapping. |
| `roughness` and `harmony` | Roughness combines entropy and gap jitter. Harmony uses relative variation in gaps. Two readings provide just one gap. |
| `hue` | The signal uses a fraction of a turn. The light metadata uses degrees for rendering. |

Supply finite values, positive finite scales and increasing epoch seconds.
For replay, always pass the original timestamps. The default clock is wall
time. The adapter rejects a represented time difference below one microsecond
and returns UTC timestamps. Floating-point seconds can round near that limit.
Use `reset()` or a separate instance for another stream. The sample window
cannot establish uninterrupted observation by itself.

## Compatibility

The 0.3.11 scalar module referenced removed APIs. The replacement returns
a `ShunolloSignal` with `physics`, `sound`, `light` and normalization
metadata. The companion neural query repair returned a numeric classifier
score. An untrained readout can produce 0.5. That value carries no empirical
probability guarantee. The reservoir anomaly field and autoencoder
reconstruction error have separate meanings. See the
[original engineering review](PRE_RELEASE_REVIEW.md) for the test scope.
