# What does a transformation preserve?

Imagine a wheel passing a sensor. The source records each passage. A display
shows pulses, and a speaker plays a tone. All three describe the same wheel.
An observer might spot a change faster in one view. That is a question for a
controlled comparison.

## Three different questions

**How many events arrived?** Store the count together with its interval and
coverage. An observed zero is informative. A gap means the count is unknown.
An image of complete, bounded counts can preserve the numbers exactly.
The image alone cannot tell you when a sensor stopped reporting.

**When did they arrive?** Two events at the start of a second and two at the
end give the same one-second count. A reversible count encoding preserves
that count. Recovering the original instants requires an event record.
The source preview has separate [event](EVENT_TIMELINE.md) and
[count](numeric-fidelity.md) formats for this reason.

**Did anything change?** Compare the raw signal with a stated reference. A
display may compress large values so smaller changes remain visible.
Rounding can make distinct readings look or sound alike. With smoothing,
a fast peak may move or disappear. Whenever the time of a peak matters,
locate it from the original observations first.

## What the terminology means

“Energy” and similar names in the code refer to specific calculations.
Record their input scale and formula. Physical units require a justified
mapping and calibration. A stored vector provides a way to retrieve
similar examples. The distance depends on the representation, scaling,
reference population and metric. An application has to determine whether
a neighbor is relevant.

A useful validation has two parts. First check whether the encoding
retains the quantities the application needs. Then compare the decision
or task against a straightforward control at the same information and
error budget. A round trip can pass even if the extra representation adds
nothing to the decision.

See [worked examples](EXAMPLES.md), [testing](TESTING.md) and
[development priorities](../ROADMAP.md). Historical design notes explore
broader analogies. Use the versioned contracts for implementation.
