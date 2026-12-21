# Pre-release review — 2026-09-18

> Historical review. [Version 0.3.12](RELEASE_0.3.12.md) subsequently
> shipped the scalar and neural changes. See the [current guide](../README.md)
> for installation and current source features.

Reviewed source after PR #10 (70ca9b7). This review targets neural numerical behavior, state isolation, checkpoint integrity and installed-package compatibility. It does not establish detection accuracy or complete coverage of every experimental feature.

## Additional fixes

- Autoencoder inference sanitized NaN/Inf, but loss and training reused the original invalid sample. Loss could become non-finite and training could permanently poison weights. All three paths now use the same sanitized single observation; the established zero-replacement policy remains unchanged.
- Both neural constructors reset NumPy's process-global random generator. A local RandomState preserves deterministic initial weights without affecting callers' experiment sampling.
- Reservoir input broadcasting could mutate recurrent state before rejecting a multi-column input. Both models now accept only a vector or one-column observation, validating before mutation. Batching is not supported.
- Invalid classifier targets could poison the readout. Targets must be finite and in [0,1], checked before the recurrent forward step.
- Checkpoint loading could partially overwrite a live model, accepted inconsistent/non-finite arrays, and retained stale dimensions. Loading now validates the complete checkpoint before committing, adopts its dimensions, and accepts pathlib paths. Historical missing reservoir bias fields remain supported. Missing files remain a no-op. Corrupt existing files now raise an exception instead of merely printing and continuing; callers should explicitly handle checkpoint errors.
- Python metadata claimed 3.9 support although runtime annotations require 3.10. The minimum is now 3.10, matching the existing CI matrix (3.10–3.12).

## Verification

23 new regression cases: 17 fail against the earlier inventory source, six already pass. Updated source: **279 passed**, with one existing holographic-capacity warning. Rebuilt wheel installed into an isolated environment passes the extended installed-runtime check, including invalid-sample training and dimension-changing checkpoint restoration. No source-tree imports are used by that check. GitHub matrix results are attached to the pull request.

## Release and remaining scope

This review preceded publication. The test build used a local 0.3.11
version label. Its results apply only to the reviewed source.

The transducer is responsible for normalization. Replacing non-finite
values with zero was a compatibility measure. Preserve missingness
separately. Extreme finite magnitudes, mutated parameters and concurrent
use of one instance were outside this review. Shared neural factories
retain state. Use separate instances for independent experiments.
Classifier outputs require calibration. The anomaly field was a
placeholder, and the autoencoder reported reconstruction error. The
review made no comparison of sound or light against a detection baseline.
