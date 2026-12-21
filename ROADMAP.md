# Shunollo roadmap

Updated 21 December 2026. This roadmap describes evidence needed for a
decision. There is no scheduled production-readiness milestone.

## Shunollo 0.4.0

The [0.4.0 API](docs/RELEASE_0.4.0.md) preserves time and gaps across
three kinds of series. It also gives hosts explicit storage paths and
a choice of portable or native encodings. See the [release notes](RELEASE_NOTES.md).
The library and runtime have separate import namespaces in one distribution.

## Open validation questions

| Area | What the library provides | Next check |
| --- | --- | --- |
| Time | Fixed counts, ordered pairs, event ticks and explicit gaps | Exercise interrupted streams and independent clock sources with known offsets. |
| Precision | Exact integer traits, finite input checks and portable paired JSON | Confirm compatibility with downstream readers, including mixed-version inputs. |
| Perception | Calibrated display coordinates and quantization bounds | Compare against ordinary plots and direct values in a blinded task with equal information. |
| State | Optional elapsed-time filtering and trailing trend estimates | Verify endpoints across cadences and report missed or shifted short peaks. |
| Packaging | Explicit source list and installed-wheel checks | Recheck published files against the tagged source and isolate consumer upgrades. |

## What would change the decision?

A representation needs a defined quantity, units and a control.
Measure reconstruction error, lost coverage and runtime cost separately.
Keep unsuccessful comparisons. If a simpler mapping achieves the same
result, prefer it unless the additional contract serves a demonstrated need.

For claims about interpretation, use independent source groups, an agreed
error budget and records of abstentions. A detector or action policy
belongs in the consuming application. A feature name, test count or
simulated example cannot demonstrate readiness for a particular industry.

The earlier project essays and release materials are retained for
design context. Their timing estimates and target dates are historical.
See [testing](docs/TESTING.md) and [contributing](CONTRIBUTING.md).
