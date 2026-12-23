# Shunollo

[![PyPI](https://img.shields.io/pypi/v/shunollo.svg)](https://pypi.org/project/shunollo/)
[![CI](https://github.com/TheLazyEyedJedi/Shunollo/actions/workflows/ci.yml/badge.svg)](https://github.com/TheLazyEyedJedi/Shunollo/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/LICENSE)

**Shunollo is a Python library for translating signals into representations
you can inspect, compare and sometimes reverse.** It includes numerical
features, symbolic traits, visual and audio mappings, memory utilities and
stateful filters. Each mapping has its own limits.

Consider a counter sampled once per second. A reading of zero means you
observed no events. A missing observation leaves the count unknown. Two
peaks can sound identical after rounding even when their counts differ.
Shunollo gives you ways to keep the measurements and check what survives
a change of representation.

## Install Shunollo 0.4.1

Use Python 3.10 or later. The distribution is `shunollo`. Import its
library through `shunollo_core`.

```bash
python -m pip install "shunollo==0.4.1"
```

If you use SPADE, review the [0.4.1 scale correction](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/RELEASE_NOTES.md)
before reusing coefficients or thresholds.

Upgrading from 0.3.x? Review [the migration guide](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/RELEASE_0.4.0.md)
before reusing stored traits or feedback paths. You can confirm the installed
version with `python -I -m pip show shunollo`.

### Keep small integer counts in an image

This example encodes four observed bins as a one-row, 16-bit PNG.

```python
from shunollo_core.perception.count_image import decode_counts, encode_counts

counts = [0, 2, 2, 5]
png = encode_counts(counts)
assert decode_counts(png, expected_bins=len(counts)) == counts
```

Supply 1–6,000 integers in the range 0–65,535. Keep the source, units,
bin duration and coverage with the image. This format has no missing-bin
marker. Resizing the PNG or converting it to eight bits can destroy counts.

## Choose a representation

| Question | Tool | What to retain |
| --- | --- | --- |
| Can I recover the observed integer bins? | Count image | Original PNG, expected length and external clock |
| How can I label a quantity consistently? | [Symbolic traits](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/TRAIT_RECONSTRUCTION.md) | Mapping, modality, units and explicit host memory |
| Which bins are missing and when did a peak repeat? | [Count trace](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/numeric-fidelity.md) | Exact counts, relative period and explicit gaps |
| Which of two channels leads? | [Paired timeline](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/PAIRED_TIMELINE.md) | Both ordered channels and cadence, alongside any lag summary |
| When did individual events occur? | [Event timeline](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/EVENT_TIMELINE.md) | Integer ticks, repeated instants and observation gaps |
| How should a filter respond to irregular sampling? | [Elapsed-time smoothing](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/ELAPSED_SMOOTHING.md) | Elapsed seconds, initial state, input convention and reset policy |

### Keep a gap distinct from zero

A count trace keeps a fixed period and represents a missing bin with
`None`. Both observed peaks below have an exact integer time offset.

```python
from shunollo_core.perception.count_trace import CountTrace

trace = CountTrace(period_ns=1_000_000_000, samples=(0, 7, None, 7))
assert CountTrace.decode(trace.encode()) == trace
observed = trace.summary()
assert observed["missing_bins"] == 1
assert observed["observed_sum"] == "14"
assert observed["positive_peak_offsets_ns"] == ["1000000000", "3000000000"]
```

The sum covers three measured bins. The missing bin could contain a larger
peak. Brightness, pitch, smoothed values and summary statistics are useful
views, each with measurable losses. Count multiple views of one observation
as one source of evidence.

## How to use it responsibly

The host application defines the clock, measurement units, source identity,
coverage and decisions. A similarity score describes a relationship under
a chosen mapping. Check the outcome that matters against a direct baseline
before using that score to make decisions. Biological and physical terms
in earlier writing describe design ideas. A computed feature needs a
definition and a unit before it can be interpreted as a physical quantity.

- [Worked examples](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/EXAMPLES.md) and [a guide to interpreting outputs](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/EXPLAINING_SHUNOLLO.md)
- [Numeric precision and calibration](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/numeric-fidelity.md), [scalar streams](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/SCALAR_STREAM_CONTRACT.md) and [host audit records](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/HOST_AUDIT_LOG.md)
- [Package boundaries](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/CORE_RECONCILIATION.md), [testing](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/TESTING.md) and [release notes](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/RELEASE_NOTES.md)
- [Roadmap](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/ROADMAP.md), [contributing](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/CONTRIBUTING.md) and [issue tracker](https://github.com/TheLazyEyedJedi/Shunollo/issues)

The distribution also includes `shunollo_runtime`. The optional
`shunollo[runtime]` extra installs Redis support. No service is required
for the examples above.

## License

[Apache License 2.0](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/LICENSE). See the [trademark policy](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/TRADEMARK.md)
and [contributor agreement](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/.github/CLA.md).
