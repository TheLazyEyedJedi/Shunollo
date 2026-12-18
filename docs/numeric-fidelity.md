# Numeric fidelity in the research branch

## Normalization and symbolic measurement tests

A previous audit found that a missing measurement (NaN) could be reported as maximum unipolar or bipolar intensity, a zero log coordinate or a nonfinite tanh result. Two adjacent integers, 9007199254740992 and 9007199254740993, produced identical numeric trait tokens.

The adapter now checks the measurement and both endpoints before using even a constant interval. It rejects nonfinite readings, booleans, unknown schemes, reversed intervals and invalid custom normalizer outputs. The history remains unchanged after rejection. Existing constant-interval outputs and the log floor of 1e-10 remain for compatibility. The unbounded scheme uses a fixed tanh curve. Endpoints are inputs to the scale. No percentile training occurs.

A trait accepts a native JSON string, an integer, a finite float or an explicit unknown (None). Integer inputs now serialize as integers. Old float tokens still round-trip as floats. Consumers hashing the old float conversion of integer inputs should version their cache keys. Use a JSON reader supporting arbitrary-precision integers or an explicit string with a documented type for large counters in a binary64-only runtime. Coercion already performed by a caller cannot be undone.

These checks apply to the specified adapter and symbolic format. Clipping, finite-precision projections and quantized outputs can still be many-to-one. Retain the original value and measurement units separately.
