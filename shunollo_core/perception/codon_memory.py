"""Access symbolic feedback through an explicit host memory adapter."""

from typing import List, Optional

from shunollo_core.memory.base import AbstractMemory


def sync_to_disk() -> None:
    """Compatibility hook. The host adapter owns writes and durability."""


def get_codon_weight(agent: str, codon: str, memory: AbstractMemory) -> float:
    """Read host-owned weights without sharing cached state across adapters.

    Hosts may cache within their own adapter, with their own invalidation policy.
    An agent name alone is not a safe cross-host cache key.
    """
    return memory.get_codon_weights(agent).get(codon, 1.0)

def record_codon_feedback(
    agent: str,
    codons: List[str],
    score: float,
    memory: AbstractMemory,
    feedback: Optional[str] = None,
) -> None:
    """Send each named feedback event to the same adapter used for reads."""
    if feedback:
        for codon in codons:
            memory.record_codon_feedback(agent, codon, feedback, score)

