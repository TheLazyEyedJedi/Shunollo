# Reconstructing symbolic traits

`TraitMemory` accepts counts supplied by the host. Each instance keeps
its own state. The example below uses [shunollo 0.3.14](RELEASE_0.3.14.md).
The snapshot contains three observations of one legacy label. Splitting
that label gives two traits with three counts each. Summing the resulting
trait counts would overstate the number of observations.

```python
from shunollo_core.perception.meta_gene_layer import TraitMemory

traits = TraitMemory()
snapshot = {"observer": {"warm_bright": {"count": 3}}}
traits.reconstruct_state(snapshot)
traits.adapt("observer", ["steady"])
counts = dict(traits.summary("observer")["top_traits"])
assert counts == {"warm": 3, "bright": 3, "steady": 1}

other = TraitMemory()
assert other.summary("observer")["trait_count"] == 0
traits.reconstruct_state(None)
assert traits.summary("observer")["trait_count"] == 0
```

## What survives a restart?

The host chooses a source of actual nonnegative integer counts. A
learned weight cannot supply the observation count. Reconstruction
replaces the old state atomically. Invalid entries leave the previous
state intact. Passing `None` explicitly clears the state. Incremental
deprecation can still produce negative balances under the legacy API.

The example uses the legacy underscore convention. Preserve the original
label and mapping version when delimiters have domain meaning. A summary
of the top traits is a limited view. For a restart, supply the complete
host snapshot and verify counts in an independent instance.

Persistence and interpretation belong to the host. The module-level
convenience functions share process state. To isolate sessions, create
separate instances. Historical version 0.3.10 relied on a removed memory
API. See the [release history](../RELEASE_NOTES.md) before migrating older
code.
