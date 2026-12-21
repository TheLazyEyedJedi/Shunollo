"""Construct role text from a caller-supplied weight, without model or file access."""

import math
from numbers import Real

from shunollo_core.memory.base import AbstractMemory


class PromptBuilder:
    """Mixin for hosts with an explicit role and weight provider."""

    def _build_prompt(self, *, memory: AbstractMemory, base_prompt: str | None = None) -> str:
        """Select a tone for display. A weight is not a probability."""
        role = getattr(self, "role", None)
        if not isinstance(role, str) or not role.strip():
            raise ValueError("A named role is required")
        key = role.strip().lower()
        if base_prompt is None:
            base_prompt = f"Role: {key}."
        if not isinstance(base_prompt, str) or not base_prompt.strip():
            raise ValueError("A nonempty prompt is required")
        weight = memory.get_weight(key)
        if isinstance(weight, bool) or not isinstance(weight, Real) or not math.isfinite(weight):
            raise ValueError("The host must provide a finite weight")
        tone = "high-confidence" if weight > 0.75 else "cautious" if weight < 0.4 else "balanced"
        return f"{base_prompt} [tone:{tone}] (weight={weight:.2f})"
