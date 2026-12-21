"""percept_genome.py
=====================

In‑memory adaptive weight table mapping ``(agent, codon) -> weight``.

* Weights default to **1.0**.
* ``update_weights()`` applies exponential moving‑average learning.
* ``decay_all()`` globally decays every stored weight.
* Optional ``flush_to_disk(path=...) / load_from_disk(path=...)`` helpers write a small JSON
  snapshot so that learned weights survive restarts.
"""  # noqa: E501

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from shunollo_core.perception.codon_memory import (
    record_codon_feedback,
    get_codon_weight,
)

_weights: Dict[str, Dict[str, float]] = defaultdict(dict)

_LR = 0.1          # learning‑rate for new reward
_DECAY = 0.99      # weight decay per tick
_MIN_W, _MAX_W = 0.0, 5.0

# ------------------------------------------------------------------ #
def update_weights(agent: str, codons: List[str], reward: float, *, memory=None) -> None:
    """
    Blend ``reward`` into each codon’s weight for *agent*.

    Positive reward pushes weight up, negative pushes down.
    """  # noqa: E501
    if memory is None:
        raise ValueError('An explicit host memory adapter is required')
    if not isinstance(agent, str) or not agent or not codons or any(not isinstance(c, str) or not c for c in codons):
        raise ValueError('Named agent and nonempty codon strings required')
    if isinstance(reward, bool) or not isinstance(reward, (int, float)) or not math.isfinite(reward):
        raise ValueError('Finite reward required')
    feedback_tag = 'positive' if reward > 0 else 'negative' if reward < 0 else None
    if feedback_tag:
        record_codon_feedback(agent, codons, score=reward, memory=memory, feedback=feedback_tag)
    mem = _weights[agent]
    for codon in codons:
        old = mem.get(codon, 1.0)
        new = max(_MIN_W, min(_MAX_W, old * (1 - _LR) + reward * _LR))
        mem[codon] = new


def get_weight(agent: str, codon: str, *, memory=None) -> float:
    """Read from an explicit adapter or use the current in-memory table."""
    if memory is not None:
        return memory.get_codon_weights(agent).get(codon, 1.0)
    if codon in _weights.get(agent, {}):
        return _weights[agent][codon]
    return 1.0

def decay_all() -> None:
    for mem in _weights.values():
        for codon, w in mem.items():
            mem[codon] = max(_MIN_W, w * _DECAY)


def _validated(snapshot):
    if not isinstance(snapshot, dict):
        raise ValueError("Expected a mapping of agents to weights")
    for agent, weights in snapshot.items():
        if not isinstance(agent, str) or not agent or not isinstance(weights, dict):
            raise ValueError("Expected a named agent and a mapping of weights")
        for name, value in weights.items():
            if (not isinstance(name, str) or not name or type(value) not in (int, float)
                    or not _MIN_W <= value <= _MAX_W):
                raise ValueError("Expected a named codon and a finite weight from 0 to 5")
    return snapshot


def flush_to_disk(*, path: str | Path) -> None:
    """Write a snapshot to a host-selected path. The host serializes access."""
    contents = json.dumps(_validated(_weights), indent=2, allow_nan=False)
    Path(path).write_text(contents, encoding="utf-8")


def load_from_disk(*, path: str | Path) -> None:
    """Replace weights only after the entire snapshot has been validated."""
    source = Path(path)
    if source.exists():
        replacement = _validated(json.loads(source.read_text(encoding="utf-8")))
        _weights.clear()
        _weights.update(replacement)
