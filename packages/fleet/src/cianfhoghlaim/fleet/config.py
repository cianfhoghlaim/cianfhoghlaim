"""Canonical fleet configuration backed by MODEL_REGISTRY."""
from __future__ import annotations

from dataclasses import dataclass

from cianfhoghlaim.model_registry import MODEL_REGISTRY


@dataclass
class _LiteLlmResolver:
    def resolve_model(self, family: str = "text_llm", role: str = "default") -> str:
        try:
            return MODEL_REGISTRY.resolve(family, role)
        except Exception:
            return MODEL_REGISTRY.resolve("text_llm", "default")


@dataclass
class TuathaConfig:
    litellm: _LiteLlmResolver

    @classmethod
    def from_env(cls) -> TuathaConfig:
        return cls(litellm=_LiteLlmResolver())


__all__ = ["TuathaConfig"]
