"""Update the traits selected by the caller in its own memory instance."""

from shunollo_core.feedback.training_loop import apply_feedback
from shunollo_core.perception.meta_gene_layer import TraitMemory


def handle_manual_feedback(agent: str, score: int, *, traits, memory: TraitMemory) -> None:
    """Apply a vote to explicit traits. A neutral vote leaves their counts alone."""
    apply_feedback(agent, score, traits=traits, memory=memory)
