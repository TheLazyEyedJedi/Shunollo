# Optional elapsed-time smoothing (unreleased)

`VestibularDynamics.integrate_elapsed(value, dt=seconds)` uses the constructor's
`time_constant` as an e-folding time in seconds. A constant input applied over the
same duration has the same endpoint across different sampling rates, within floating
point tolerance. Piecewise-changing signals require consistent sample/hold semantics.

The existing `integrate_acceleration(value)` keeps its original per-call damping
behavior. There is no automatic mode switch or reinterpretation of old callers.
Choose one method per stream. Missing observations, session changes and gap resets
are host policy, not inferred by this primitive. Invalid inputs do not mutate state.

For an old reference damping d at interval h, the equivalent time constant is
`-h / log(d)` for 0 < d < 1. Do not silently substitute the constructor default of
10 seconds for an application's existing reference cadence. Both modes are optional
analysis/presentation operations; neither is a required step in data translation.
The complete precise sequence can be inverted with known state and parameters;
quantization, discarded samples or a final value alone can prevent recovery.

This change is source-only and unreleased. Applications continue importing their
published versions until an explicit release and dependency update is tested.

## Reference checks and limits

For interval h, time constant t and constant input x, the reference state is
x + (previous - x) exp(-h/t). Each call holds x for the full interval.
The implementation evaluates the smaller coefficient directly and splits
extreme decay into two factors. Rounding the new-input weight to one and
then subtracting it from one erased a measurable residual in earlier code.

The reference suite compares decay with 80-digit decimal calculations,
checks partitioning of piecewise holds and verifies equivalent legacy cadence.
The decay checks span 0.1 to 1,400 time constants. Floating-point state can
still lose information through cancellation, quantization and underflow.
The tests describe those inputs only. No guarantee of exact inversion follows.

The separate count-image test checks all 65,536 unsigned values in ordered
blocks through the 16-bit PNG channel. It tests counts only. A host must
retain bin width, coverage, meaning and source identity separately.
