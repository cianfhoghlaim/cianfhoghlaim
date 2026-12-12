"""Cross-agent context envelope protocol.

Public surface:

- ``ContextEnvelope`` — the Pydantic v2 model (defined in ``context_envelope.py``)
- ``AgentSurface`` — Literal type enumerating active surfaces
  (``antigravity``, ``paseo``, ``adk``, ``agno``, ``ocr-router``, plus
  back-compat aliases)
- ``LEGACY_SURFACE_ALIASES`` — mapping from retired surfaces to active ones
- ``receive_envelope`` — shared envelope recipient/expiry validator
"""

from __future__ import annotations

from .context_envelope import (
    LEGACY_SURFACE_ALIASES,
    AgentSurface,
    ContextEnvelope,
    receive_envelope,
)

__all__ = [
    "LEGACY_SURFACE_ALIASES",
    "AgentSurface",
    "ContextEnvelope",
    "receive_envelope",
]
