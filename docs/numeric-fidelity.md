# Numeric fidelity in the research branch

## Normalization and symbolic measurement tests

A previous audit found that a missing measurement (NaN) could be reported as maximum unipolar or bipolar intensity, a zero log coordinate or a nonfinite tanh result. Two adjacent integers, 9007199254740992 and 9007199254740993, produced identical numeric trait tokens.

The adapter now checks the measurement and both endpoints before using even a constant interval. It rejects nonfinite readings, booleans, unknown schemes, reversed intervals and invalid custom normalizer outputs. The history remains unchanged after rejection. Existing constant-interval outputs and the log floor of 1e-10 remain for compatibility. The unbounded scheme uses a fixed tanh curve. Endpoints are inputs to the scale. No percentile training occurs.

A trait accepts a native JSON string, an integer, a finite float or an explicit unknown (None). Integer inputs now serialize as integers. Old float tokens still round-trip as floats. Consumers hashing the old float conversion of integer inputs should version their cache keys. Use a JSON reader supporting arbitrary-precision integers or an explicit string with a documented type for large counters in a binary64-only runtime. Coercion already performed by a caller cannot be undone.

These checks apply to the specified adapter and symbolic format. Clipping, finite-precision projections and quantized outputs can still be many-to-one. Retain the original value and measurement units separately.

## Optional reference projection

The reference_projection module uses the median c and a scale s equal to the larger of median absolute deviation and explicit instrument resolution. Fit one scale per channel on a declared reference interval. Reuse it unchanged. A signed coordinate z = asinh((x − c) / s) has the mathematical inverse x = c + s sinh(z). This is the fixed-shape case of the Johnson transform discussed in [NoRIN, equations 2 and 3](https://arxiv.org/html/2605.10823v1). We fix the shape and the reference. There is no forecasting model, per-query fit or learned normalizer.

The default display coordinate is u = 0.5 + 0.5 z / hypot(3, z). It drives brightness, hue, pitch in Hz and relative gain. A midscale sound corresponds to the reference center. The caller chooses a safe output gain, handles silence and provides coverage. A gap must never be converted into a numeric zero. Sound and light are deterministic functions of one input. Quantized images or sounds cannot reliably invert the curve. Even unrounded coordinates in binary64 can collide after centering values with disparate scales. Use explicit integer origins for absolute ticks or counters. The projection refuses native integer arrays outside the exact range.

The signed_area function closes paired sample paths by a straight chord. Reversing order or exchanging axes reverses the sign. Collinear paths, cancellations and time reparameterization can hide distinct trajectories. Include time explicitly as an axis where appropriate. Area alone cannot establish causality or reconstruct a sequence.

## Resolution after rendering

The optional `perception.quantization.integer_bounds` estimates an inclusive range of plausible integer inputs for a calibrated default-width digital display. Give it integer hundredths of a hertz for pitch and/or integer brightness from 0 to 255. Supply the reference and an explicit integer domain within the exact working range. The reference scale must be at least one unit. A missing observation has no code.

For a brightness code b the common display coordinate is in [(b − 0.5)/255, (b + 0.5)/255]. For pitch code p in hundredths of a hertz the endpoints are log2((p ± 0.5)/11000)/4. Intersect with [0, 1] and with the other interval if present. Both rounding ties are retained. The numerical implementation adds 64 binary64 machine epsilons on each side, then uses monotone bisection of the forward function on the specified grid. This avoids extrapolating a point estimate at a display limit. Impossible cells raise an error. Ranges can include extra values around rounding thresholds and assume numerically monotone evaluation to this tolerance. Test containment in the target range before use.

An interval of one integer can resolve a digital input on that grid. A wider interval can still resolve some comparisons, for example when the upper limit of one reading is below the lower limit of a second. Neither calculation estimates how well a person could discriminate the cues. Pitch and brightness originate from one observation.

## Optional endpoint estimates

The causal_trend module implements the one-sided local quadratic and past-block variance estimators in [Heinrichs, section 2.2, December 2026 preprint](https://arxiv.org/html/2612.01962v1). Use a regular contiguous interval and supply the sample period for physical slope units. The default uses the last ten measurements, quadratic bandwidth nine intervals, variance bandwidth five and adjacent blocks of size two. These finite settings are experimental. The shifted quartic gives both endpoints zero weight. A shock on the current tick changes the raw measurement immediately and the estimate only later. Near a jump a quadratic fit can overshoot. The variance estimate may be zero and includes nonstationary effects. No tests, significance levels or stability guarantees are inferred.
