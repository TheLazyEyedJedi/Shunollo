# Numeric fidelity in the development source

These features are part of the unreleased preview. For the published
package see the [0.3.14 contract](RELEASE_0.3.14.md).

## Normalization and symbolic measurement tests

A previous audit found that a missing measurement (NaN) could be reported as maximum unipolar or bipolar intensity, a zero log coordinate or a nonfinite tanh result. Two adjacent integers, 9007199254740992 and 9007199254740993, produced identical numeric trait tokens.

The adapter now checks the measurement and both endpoints before using even a constant interval. It rejects nonfinite readings, booleans, unknown schemes, reversed intervals and invalid custom normalizer outputs. The history remains unchanged after rejection. Existing constant-interval outputs and the log floor of 1e-10 remain for compatibility. The unbounded scheme uses a fixed tanh curve. Endpoints are inputs to the scale. No percentile training occurs.

A trait accepts a native JSON string, an integer, a finite float or an explicit unknown (None). Integer inputs now serialize as integers. Old float tokens still round-trip as floats. Consumers hashing the old float conversion of integer inputs should version their cache keys. Use a JSON reader supporting arbitrary-precision integers or an explicit string with a documented type for large counters in a binary64-only runtime. Coercion already performed by a caller cannot be undone.

These checks apply to the specified adapter and symbolic format. Clipping, finite-precision projections and quantized outputs can still be many-to-one. Retain the original value and measurement units separately.

## Exact count and time reference

For uniformly spaced measurements of unsigned counts, `perception.count_trace.CountTrace` stores one channel with a fixed period in nanoseconds. A measured zero differs from `None`, which means a gap. The optional wire format represents counts and the period with canonical decimal strings. This preserves all unsigned 64-bit inputs even for consumers that parse numeric JSON as binary64. The summary reports the latest measurement, observed total and maximum and every tied positive peak's relative left bin edge. Sums and offsets can exceed the size of one reading. No event time inside a bin can be recovered. A trace containing only gaps has no measured total or maximum.

Use `log_coordinates()` for a simple compressed numerical view. In real arithmetic expm1 inverts log1p. In binary64, adjacent large counts can have the same logarithm. Locate peaks on the original integers, retain their clock and handle missing samples explicitly. Replacing the newest bin with a fitted endpoint can suppress a new maximum or imply an impossible negative count. Use the optional trend estimator below as a separate descriptor.

## Optional reference projection

The reference_projection module uses the median c and a scale s equal to the larger of median absolute deviation and explicit instrument resolution. Fit one scale per channel on a declared reference interval. Reuse it unchanged. A signed coordinate z = asinh((x − c) / s) has the mathematical inverse x = c + s sinh(z). This is the fixed-shape case of the Johnson transform discussed in [NoRIN, equations 2 and 3](https://arxiv.org/html/2605.10823v1). We fix the shape and the reference. There is no forecasting model, per-query fit or learned normalizer.

The default display coordinate is u = 0.5 + 0.5 z / hypot(3, z). It drives brightness, hue, pitch in Hz and relative gain. A midscale sound corresponds to the reference center. The caller chooses a safe output gain, handles silence and provides coverage. A gap must never be converted into a numeric zero. Sound and light are deterministic functions of one input. Quantized images or sounds cannot reliably invert the curve. Even unrounded coordinates in binary64 can collide after centering values with disparate scales. Use explicit integer origins for absolute ticks or counters. The projection refuses native integer arrays outside the exact range.

Pass a separate coverage mask and process observed spans only. These projections reject NumPy masked arrays, including those inside lists or tuples of channels. Converting to a plain array before calling the projection can permanently remove a mask. The activity bit in the optional sparse display describes observed zeros and positive magnitudes only. It cannot indicate missing samples.

The signed_area function closes paired sample paths by a straight chord. Reversing order or exchanging axes reverses the sign. Collinear paths, cancellations and time reparameterization can hide distinct trajectories. Include time explicitly as an axis where appropriate. Area alone cannot establish causality or reconstruct a sequence.

## Resolution after rendering

The optional `perception.quantization.integer_bounds` estimates an inclusive range of plausible integer inputs for a calibrated default-width digital display. Give it integer hundredths of a hertz for pitch and/or integer brightness from 0 to 255. Supply the reference and an explicit integer domain within the exact working range. The reference scale must be at least one unit. A missing observation has no code.

For a brightness code b the common display coordinate is in [(b − 0.5)/255, (b + 0.5)/255]. For pitch code p in hundredths of a hertz the endpoints are log2((p ± 0.5)/11000)/4. Intersect with [0, 1] and with the other interval if present. Both rounding ties are retained. The numerical implementation adds 64 binary64 machine epsilons on each side, then uses monotone bisection of the forward function on the specified grid. This avoids extrapolating a point estimate at a display limit. Impossible cells raise an error. Ranges can include extra values around rounding thresholds and assume numerically monotone evaluation to this tolerance. Test containment in the target range before use.

An interval of one integer can resolve a digital input on that grid. A wider interval can still resolve some comparisons, for example when the upper limit of one reading is below the lower limit of a second. Neither calculation estimates how well a person could discriminate the cues. Pitch and brightness originate from one observation.

## Optional scale for sparse nonnegative signals

Use `perception.sparse_display` only when a measured zero has a distinct meaning and a positive-only reference is appropriate. Missing readings and coverage must travel separately. The module fits a median and MAD on the strictly positive reference with the same resolution floor. It rejects an all-zero reference. This separates occurrence and magnitude, a distinction also used for forecasting intermittent series in the [Switch-Hurdle preprint](https://arxiv.org/abs/2602.22685). This implementation is a static display transform and makes no forecast.

The analytic coordinate is continuous through zero. A separate activity bit gates rendering. Inactive readings get code 0, zero gain and a pitch sentinel of 0 Hz. A renderer should mute them. Positive readings get the usual pitch and gain and one of 255 equal-width active brightness cells numbered 1 to 255. The cells differ from rounding a full 0 through 255 display. Keep the mapping identifier `positive-magnitude-v1` separate from the general inverse bounds described above.

`midpoint` illustrates how much error a display-only interpretation could introduce. The inverse of a boundary cell's center can lie very far from the source. A larger number of distinct codes need not improve accuracy. Store original values, the reference, activity bit, time and coverage.

## Optional endpoint estimates

The causal_trend module implements the one-sided local quadratic and past-block variance estimators in [Heinrichs, section 2.2, December 2026 preprint](https://arxiv.org/html/2612.01962v1). Use a regular contiguous interval and supply the sample period for physical slope units. The default uses the last ten measurements, quadratic bandwidth nine intervals, variance bandwidth five and adjacent blocks of size two. These finite settings are experimental. The shifted quartic gives both endpoints zero weight. A shock on the current tick changes the raw measurement immediately and the estimate only later. Near a jump a quadratic fit can overshoot. The variance estimate may be zero and includes nonstationary effects. No tests, significance levels or stability guarantees are inferred.
