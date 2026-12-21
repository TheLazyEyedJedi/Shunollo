# Shunollo roadmap

Updated 21 December 2026. This roadmap describes evidence needed for a
decision. There is no scheduled production-readiness milestone.

## Available today

The [published 0.3.14 package](https://pypi.org/project/shunollo/0.3.14/)
includes the bounded count image, explicit memory contracts and
symbolic-mapping repairs. See the [release notes](RELEASE_NOTES.md).
The library and runtime have separate import namespaces in one distribution.

## Under evaluation in source

| Area | What now works in the preview | Next check |
| --- | --- | --- |
| Time | Fixed counts, ordered pairs, event ticks and explicit gaps | Exercise interrupted streams and independent clock sources with known offsets. |
| Precision | Exact integer traits, finite input checks and portable paired JSON | Confirm compatibility with downstream readers, including mixed-version inputs. |
| Perception | Calibrated display coordinates and quantization bounds | Compare against ordinary plots and direct values in a blinded task with equal information. |
| State | Optional elapsed-time filtering and trailing trend estimates | Verify endpoints across cadences and report missed or shifted short peaks. |
| Packaging | Separate development version and installed-wheel checks | Repeat in clean supported environments and document any migration before tagging. |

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
