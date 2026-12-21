# Shunollo 0.4.0

## Choose a clock before you choose a display

The first question is what the source observed. Use a
[count trace](numeric-fidelity.md) for a fixed bin width, a
[paired timeline](PAIRED_TIMELINE.md) for two ordered counts per bin or an
[event timeline](EVENT_TIMELINE.md) for individual ticks. A zero count,
a gap and several events on one tick have different meanings. Keep the
original units, coverage, start time and clock identity alongside the data.

For a JavaScript relay use `PairedTimeline.encode_portable()`. The decoder
also reads v1. The original `encode()` still writes v1. Large derived
integers in v1 can lose precision if an intermediary converts them to
binary64. The [transport comparison](PAIRED_TIMELINE.md#what-the-format-test-measures)
includes a simpler direct representation that also preserves the test grid.

The [elapsed-time filter](ELAPSED_SMOOTHING.md) is opt-in. The existing
per-call filter retains its old meaning. Select a sample convention, time
constant and reset policy explicitly. Keep unsmoothed observations when
peak time or value matters. The [numeric guide](numeric-fidelity.md)
describes causal estimates, reference projections, quantization bounds
and the sparse display. These are measurements of representation fidelity.
Any improvement in human judgment or automated decisions requires its
own comparison with a direct control.

## Migrating from 0.3.x

Use a clean environment with Python 3.10 or newer. Pin the distribution
as `shunollo==0.4.0`, or `shunollo[runtime]==0.4.0` for the Redis driver.
The imports remain `shunollo_core` and `shunollo_runtime`. NetworkX is
now a declared dependency for the graph module. Speech synthesis still
depends on an independently installed optional speech driver and platform
support.

- **Trait keys.** Native integers retain integer tokens. Stored keys based
  on floats can differ. Keep the original value and version, and rebuild
  derived keys from those inputs where possible. A rounded value cannot
  recover a lost integer. Recheck custom normalizers and bounds. Reject
  nonfinite readings and represent missing values explicitly before
  projecting or filtering a series.
- **Feedback and snapshots.** Pass a keyword-only `path` to
  `save_feedback`, `percept_genome.flush_to_disk` and
  `percept_genome.load_from_disk`. Create the directory in the host,
  restrict access, and serialize writes. A missing snapshot leaves memory
  alone. Invalid weight mappings fail before replacing the table. The
  legacy weight table is process-wide. Use separate host adapters when
  isolating users or experiments. The codon adapter's `sync_to_disk()`
  compatibility hook does nothing. The host owns durable writes.
- **Traits and prompts.** `handle_manual_feedback` takes explicit
  `traits=` and `memory=` (a `TraitMemory`). The prompt mixin needs a
  named `role`, a `memory=` adapter with `get_weight`, and optionally
  `base_prompt=`. It formats text locally. A tone label has no calibrated
  probability attached.
- **Startup.** Importing the sensory module no longer starts a worker.
  The first dispatch or accepted signal starts it. The episodic store
  creates its directory only when recording an episode.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from shunollo_core.feedback.feedback_store import save_feedback
from shunollo_core.feedback.feedback_tracker import handle_manual_feedback
from shunollo_core.perception.meta_gene_layer import TraitMemory

traits = TraitMemory()
handle_manual_feedback("observer", 1, traits=("steady",), memory=traits)
assert traits.trait_profile("observer") == {"steady": 1}
with TemporaryDirectory() as folder:
    path = Path(folder) / "feedback.jsonl"
    save_feedback({"count": 0, "next_count": None}, path=path)
    row = json.loads(path.read_text(encoding="utf-8"))
    assert row["count"] == 0 and row["next_count"] is None
```

## Package review

The source archive uses an [explicit file list](../MANIFEST.in). The
wheel includes the two namespaces, two rule files, the copyright notice
and distribution metadata with the complete Apache 2.0 license. Historical
captures, saved feedback and local state are excluded from the new
archives. Earlier artifacts and Git history retain their original contents.
Upgrading does not remove data from old environments or migrate it. Keep
your original environment and host state separate while you compare a
fixed input against both versions. See [testing](TESTING.md) for the
distribution checks.
