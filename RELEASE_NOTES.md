# Shunollo release notes

## 0.4.1 · SPADE normalization

- Corrected SPADE Hermite–Gaussian normalization. For the same input,
  multiply 0.4.0 coefficients by π^(−1/8) and coefficient energies by
  π^(−1/4). Projecting and reconstructing together scales the previous
  waveform by π^(−1/4). Convert stored coefficients before using the
  corrected basis and review absolute thresholds. The finite interval
  [−4, 4] still truncates higher modes.
- The common factor cancels in energy fractions and mode ratios up to
  rounding. The absolute cutoff for the mode-zero coefficient remains
  unchanged. A smaller coefficient can now fall below it. The spectrum
  reports a zero ratio when `abs(c0) <= 1e-10`, while `detect_shadow_signal`
  returns `(False, 0.0, 0.0)` when `abs(c0) < 1e-10`.

## [0.4.0](docs/RELEASE_0.4.0.md) · timing, precision and explicit storage

- Removed duplicate abstract declarations for audit and cluster feedback
  reads. Both retain the effective default limit of 100. Hosts control
  retention and ordering.

- [Count traces](docs/numeric-fidelity.md), [event timelines](docs/EVENT_TIMELINE.md)
  and [paired timelines](docs/PAIRED_TIMELINE.md) retain timing and explicit gaps
  within their respective input bounds. Choose the opt-in v2 paired format
  for a JavaScript JSON relay. The original v1 writer is unchanged.
- Optional [elapsed-time smoothing](docs/ELAPSED_SMOOTHING.md), trailing
  estimates, calibrated projections and quantization checks make the time
  assumptions and display losses measurable.
- Normalization now rejects invalid and nonfinite input before updating
  history. Validate custom normalizers and interval bounds when migrating.
- Native integers remain integers in symbolic trait encoding. Recheck
  cache keys built from old floating-point tokens. Existing float tokens
  retain their type. Keep very large counters in an exact representation
  through any intermediary.
- New projection helpers reject masked data, including nested masked
  channels. Supply explicit gaps or handle missing values in the host.
- Feedback export and weight snapshots require a host-selected path.
  Manual trait feedback and prompt construction now use explicit inputs.
  The sensory worker starts at first accepted dispatch.
- New archives use an explicit source list, omit local observations and
  saved state, and declare NetworkX for the graph module. The distribution
  includes the full Apache 2.0 license and the original copyright notice.

## Earlier versions

- [0.3.14](docs/RELEASE_0.3.14.md) · bounded count images, host-owned
  feedback and symbolic memory repairs.
- [0.3.13](docs/RELEASE_0.3.13.md) · explicit host audit access.
- [0.3.12](docs/RELEASE_0.3.12.md) · see the version-specific migration notes.

## Earlier records

Older release notes, targets and benchmarks are preserved below for
historical context. Check the [current test guide](docs/TESTING.md)
before relying on any performance estimate.

### Shunollo 0.3.11

Release candidate. This patch restores symbolic trait reconstruction using explicit host-supplied count snapshots and independent `TraitMemory` instances. It removes the missing legacy-memory import, validates reconstruction atomically, and preserves the existing module-level API for in-memory use. Hosts own persistence and the selection of historical counts; learned weights are not counts.

The distribution includes the already-merged runtime audit middleware and its separate `shunollo_runtime` namespace. The release does not claim calibrated security accuracy, improved detection speed, or production readiness.

Validation before tagging: full tests across Python 3.10–3.12; clean installed-wheel signal, runtime-audit and trait checks; consuming application's actual wheel, browser, persistence and migration tests. See `docs/TRAIT_RECONSTRUCTION.md` for host integration requirements.

---

## Historical release notes (claims retained as historical, not revalidated here)

### Shunollo v0.3.9 Release Notes
v0.3.7: "Stable Release"

**Date**: 2026-01-09
**Status**: Production Stable (228 Tests Passing)

---

## 🚀 Major Milestone: Systematic Verification
**v0.3.9** marks the graduation of Shunollo to a stable, production-ready platform. This release completes the "Architecture 3.0" roadmap, featuring a fully modular physics core, verified sub-millisecond performance, and a comprehensive privacy hygiene scrub.

### 1. Performance Benchmarks (The Speed)
*   **Physics Latency**: ~21.5µs per calculation.
*   **Inference Latency**: ~0.07ms per cognitive cycle.
*   **Memory Retrieval**: ~48µs (Holographic Associative Memory).
*   **Result**: System is fully capable of sub-millisecond real-time cognitive loops.

### 2. End-to-End Functional Pipeline (The Flow)
*   **E2E Validation**: `tests/test_e2e_pipeline.py` verifies the full loop from **Signal Transduction** $\to$ **Nervous System Dispatch** $\to$ **Active Inference** $\to$ **Motor Action**.
*   **Vectorization**: Physics functions (Entropy, Roughness) now support high-performance NumPy vectorization.

### 3. Privacy & Sanitization (The Lock)
*   **Sanitized Codebase**: Scrubbed all internal project metadata, expert comments, and development phases.
*   **Hardened Privacy**: Updated `.gitignore` to prevent any future tracking of private audits, gap analyses, or agent-specific metadata.
*   **GitHub Integrity**: Successfully sanitized the public repository of runtime artifacts and accidental sensitive leaks.

---

## 🛠 Features & Fixes
*   **Decision Dynamics**: `DriftDiffusionModel` with urgency and refractory periods for biological realism.
*   **Thermodynamics**: Gradient-dependent cooling and Landauer heat tracking.
*   **API Consistency**: Standardized `UniversalAdapter` initialization and signal processing.

## 🧪 Verification
*   **Tiered Tests**: 156 Unit, 42 Integration, 26 Functional, 4 Performance.
*   **Result**: 100% Passing (228/228).

---

## 📦 Deploy / Release
- Official Tag: `v0.3.7`
- Branch: `main`
