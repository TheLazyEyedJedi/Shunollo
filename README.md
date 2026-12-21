# Shunollo

[![PyPI](https://img.shields.io/pypi/v/shunollo.svg)](https://pypi.org/project/shunollo/)
[![CI](https://github.com/TheLazyEyedJedi/Shunollo/actions/workflows/ci.yml/badge.svg)](https://github.com/TheLazyEyedJedi/Shunollo/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

**Shunollo is a Python library for translating signals into representations
you can inspect, compare and sometimes reverse.** It includes numerical
features, symbolic traits, visual and audio mappings, memory utilities and
stateful filters. Each mapping has its own limits.

Consider a counter sampled once per second. A reading of zero means you
observed no events. A missing observation leaves the count unknown. Two
peaks can sound identical after rounding even when their counts differ.
Shunollo gives you ways to keep the measurements and check what survives
a change of representation.

## Start with the published package

Use Python 3.10 or later. The distribution is `shunollo`. Import its
library through `shunollo_core`.

```bash
python -m pip install "shunollo==0.3.14"
```

The [0.3.14 release](docs/RELEASE_0.3.14.md) includes a reversible count
image. This example encodes four observed bins as a one-row, 16-bit PNG.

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
| Can I recover the observed integer bins? | Count image in 0.3.14 | Original PNG, expected length and external clock |
| How can I label a quantity consistently? | [Symbolic traits](docs/TRAIT_RECONSTRUCTION.md) in the published library | Mapping, modality, units and explicit host memory |
| Which bins are missing and when did a peak repeat? | [Count trace](docs/numeric-fidelity.md) in the source preview | Exact counts, relative period and explicit gaps |
| Which of two channels leads? | [Paired timeline](docs/PAIRED_TIMELINE.md) in the source preview | Both ordered channels and cadence, alongside any lag summary |
| When did individual events occur? | [Event timeline](docs/EVENT_TIMELINE.md) in the source preview | Integer ticks, repeated instants and observation gaps |
| How should a filter respond to irregular sampling? | [Elapsed-time smoothing](docs/ELAPSED_SMOOTHING.md) in the source preview | Elapsed seconds, initial state, input convention and reset policy |

### Try the development source

The checkout is **0.3.15.dev0**, an unreleased development version. Use
a separate virtual environment and run `python -m pip install .` from
the repository root. The following example needs that checkout.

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

- [Worked examples](docs/EXAMPLES.md) and [a guide to interpreting outputs](docs/EXPLAINING_SHUNOLLO.md)
- [Numeric precision and calibration](docs/numeric-fidelity.md), [scalar streams](docs/SCALAR_STREAM_CONTRACT.md) and [host audit records](docs/HOST_AUDIT_LOG.md)
- [Package boundaries](docs/CORE_RECONCILIATION.md), [testing](docs/TESTING.md) and [release notes](RELEASE_NOTES.md)
- [Roadmap](ROADMAP.md), [contributing](CONTRIBUTING.md) and [issue tracker](https://github.com/TheLazyEyedJedi/Shunollo/issues)

The distribution also includes `shunollo_runtime`. The optional
`shunollo[runtime]` extra installs Redis support. No service is required
for the examples above.

## License

[Apache License 2.0](LICENSE). See the [trademark policy](TRADEMARK.md)
and [contributor agreement](.github/CLA.md).
