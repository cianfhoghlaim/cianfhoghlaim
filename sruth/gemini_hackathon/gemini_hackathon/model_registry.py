"""gemini_hackathon.model_registry — delegating re-export shim over cianfhoghlaim.model_registry.

Routes all model lookups through the canonical monorepo registry at
``cianfhoghlaim.model_registry`` (3-tier Google AI Ultra -> Vertex AI ->
Unsloth Studio Gemma 4), preserving the ``gemini_hackathon`` profile-aware
helper surface (``for_profile``, ``active_profile``, ``model_for`` returning
``ModelRegistryEntry | None``, ``model_key_for``, ``public_model_roster``,
``public_tier_table``).
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any

from cianfhoghlaim.model_registry import (
    CLASSICAL_OCR,
    EMBEDDING_GEMMA_2_SPEC,
    FALLBACK_CHAIN_TEXT_LLM,
    FALLBACK_CHAIN_VISION_LLM,
    GOOGLE_AI_ULTRA_MODELS,
    MODEL_REGISTRY as _CANONICAL_MODEL_REGISTRY,
    ModelFamily,
    ModelProfile,
    ModelRegistryEntry,
    ModelRole,
    TEANGA_VERNACULAR_MODELS,
    TEXT_MODELS,
    VISION_MODELS,
)

logger = logging.getLogger(__name__)

Backend = str
PROFILES: tuple[ModelProfile, ...] = ("hackathon", "dev")
DEFAULT_PROFILE: ModelProfile = "hackathon"


class ModelRegistry:
    """Profile-aware delegating wrapper around ``cianfhoghlaim.model_registry.MODEL_REGISTRY``."""

    def __init__(self, canonical: Any = _CANONICAL_MODEL_REGISTRY) -> None:
        self._canonical = canonical

    @staticmethod
    def _is_policy_allowed(entry: ModelRegistryEntry) -> bool:
        key_l = entry.key.lower()
        alias_l = (entry.litellm_alias or "").lower()
        return (
            "@cf/" not in key_l
            and "@cf/" not in alias_l
            and "qwen3-coder" not in key_l
            and "qwen3-coder" not in alias_l
        )

    @property
    def _entries(self) -> dict[str, ModelRegistryEntry]:
        return {
            key: entry
            for key, entry in self._canonical._entries.items()
            if self._is_policy_allowed(entry)
        }

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self) -> Iterator[ModelRegistryEntry]:
        return iter(self._entries.values())

    def __contains__(self, key: str) -> bool:
        return key in self._entries

    def __getitem__(self, key: str) -> ModelRegistryEntry:
        return self._entries[key]

    def get(self, key: str, default: Any = None) -> ModelRegistryEntry | None:
        return self._entries.get(key, default)

    def entries(self) -> list[ModelRegistryEntry]:
        return list(self._entries.values())

    def keys(self) -> Iterable[str]:
        return self._entries.keys()

    def values(self) -> Iterable[ModelRegistryEntry]:
        return self._entries.values()

    def items(self) -> Iterable[tuple[str, ModelRegistryEntry]]:
        return self._entries.items()

    def summary(self) -> dict[str, Any]:
        return self._canonical.summary()

    @staticmethod
    def _profile_matches(entry: ModelRegistryEntry, active: ModelProfile) -> bool:
        if entry.profile == "both":
            return True
        return entry.profile == active

    def filter(
        self,
        family: ModelFamily | None = None,
        *,
        role: str | None = None,
        available: bool | None = None,
        profile: ModelProfile | None = None,
    ) -> list[ModelRegistryEntry]:
        """Delegate filtering to the canonical registry, enforcing policy exclusions."""
        entries = self._canonical.filter(
            family,
            role=role,
            available=available,
            profile=profile,
        )
        return [entry for entry in entries if self._is_policy_allowed(entry)]

    def resolve(
        self,
        family: ModelFamily,
        role: str,
        *,
        profile: ModelProfile = DEFAULT_PROFILE,
    ) -> ModelRegistryEntry | None:
        """Resolve ``(family, role)`` visible under ``profile`` as ``ModelRegistryEntry | None``."""
        for entry in self._canonical.values():
            if entry.family != family or entry.role != role:
                continue
            if not entry.available:
                continue
            if not self._profile_matches(entry, profile):
                continue
            return entry
        try:
            key = self._canonical.resolve(family, role)
        except KeyError:
            return None
        entry = self._canonical.get(key)
        if entry is not None and entry.available and self._profile_matches(entry, profile):
            return entry
        return None

    def for_profile(self, profile: ModelProfile) -> list[ModelRegistryEntry]:
        """Return every registry entry visible under ``profile``."""
        return self.filter(profile=profile)


MODEL_REGISTRY = ModelRegistry()


def active_profile() -> ModelProfile:
    """Read ``MODEL_PROFILE`` from env, defaulting safely to ``hackathon``."""
    raw = os.environ.get("MODEL_PROFILE", DEFAULT_PROFILE).strip().lower()
    if raw not in PROFILES:
        logger.warning("Unknown MODEL_PROFILE %r; falling back to %r", raw, DEFAULT_PROFILE)
        return DEFAULT_PROFILE
    return raw  # type: ignore[return-value]


def model_for(
    family: ModelFamily,
    role: str,
    *,
    profile: ModelProfile | None = None,
) -> ModelRegistryEntry | None:
    """Resolve ``(family, role)`` to a ``ModelRegistryEntry`` under ``profile``."""
    resolved_profile = active_profile() if profile is None else profile
    return MODEL_REGISTRY.resolve(family, role, profile=resolved_profile)


def model_key_for(
    family: ModelFamily,
    role: str,
    *,
    profile: ModelProfile | None = None,
) -> str | None:
    """Return the canonical key string for ``(family, role)`` under ``profile``."""
    entry = model_for(family, role, profile=profile)
    return entry.key if entry is not None else None


def filter_models(
    family: ModelFamily | None = None,
    *,
    role: str | None = None,
    available: bool | None = None,
    profile: ModelProfile | None = None,
) -> list[ModelRegistryEntry]:
    """Convenience wrapper around ``MODEL_REGISTRY.filter(...)``."""
    return MODEL_REGISTRY.filter(family, role=role, available=available, profile=profile)


class ModelPolicyError(RuntimeError):
    """Raised when the public roster is asked to include a dev-only entry."""


@dataclass(frozen=True)
class PublicModelEntry:
    """Flat view of a registry entry for docs and UI."""

    key: str
    family: ModelFamily
    role: str
    display_name: str
    backend: str
    upstream_id: str
    litellm_alias: str | None
    tier: int | None
    notes: str


_PUBLIC_TIER_INDEX: dict[tuple[str, str], int] = {
    ("text_llm", "default"): 1,
    ("text_llm", "aistudio"): 1,
    ("text_llm", "lite"): 1,
    ("text_llm", "pro"): 1,
    ("text_llm", "alt"): 1,
    ("text_llm", "embedder"): 1,
    ("text_llm", "fallback"): 2,
    ("text_llm", "fallback_light"): 2,
    ("text_llm", "local_fallback"): 2,
    ("text_llm", "local_fallback_old"): 2,
    ("text_llm", "dev_encoder_decoder"): 2,
    ("ocr_vision", "default"): 2,
    ("ocr_vision", "vision_medium"): 2,
    ("ocr_vision", "vision_light"): 2,
    ("ocr_vision", "vision_prior_gen"): 3,
    ("ocr_vision", "vision_mobile"): 2,
}


def public_model_roster(
    *,
    family: ModelFamily | None = None,
) -> tuple[PublicModelEntry, ...]:
    """Return the public (``hackathon`` profile) model roster."""
    entries = MODEL_REGISTRY.filter(family=family, profile="hackathon", available=True)
    roster: list[PublicModelEntry] = []
    for entry in entries:
        if entry.profile == "dev":
            raise ModelPolicyError(f"Dev-only model {entry.key!r} reached the public roster.")
        roster.append(
            PublicModelEntry(
                key=entry.key,
                family=entry.family,
                role=entry.role,
                display_name=entry.display_name,
                backend=entry.backend,
                upstream_id=entry.upstream_id,
                litellm_alias=entry.litellm_alias,
                tier=_PUBLIC_TIER_INDEX.get((entry.family, entry.role)),
                notes=entry.notes,
            )
        )
    roster.sort(key=lambda e: (e.tier is None, e.tier or 0, e.key))
    return tuple(roster)


def public_tier_table() -> tuple[PublicModelEntry, ...]:
    """Tiered ``text_llm`` entries in tier order."""
    return tuple(e for e in public_model_roster(family="text_llm") if e.tier is not None)


__all__ = [
    "CLASSICAL_OCR",
    "DEFAULT_PROFILE",
    "EMBEDDING_GEMMA_2_SPEC",
    "FALLBACK_CHAIN_TEXT_LLM",
    "FALLBACK_CHAIN_VISION_LLM",
    "GOOGLE_AI_ULTRA_MODELS",
    "MODEL_REGISTRY",
    "PROFILES",
    "TEANGA_VERNACULAR_MODELS",
    "TEXT_MODELS",
    "VISION_MODELS",
    "Backend",
    "ModelFamily",
    "ModelPolicyError",
    "ModelProfile",
    "ModelRegistry",
    "ModelRegistryEntry",
    "ModelRole",
    "PublicModelEntry",
    "active_profile",
    "filter_models",
    "model_for",
    "model_key_for",
    "public_model_roster",
    "public_tier_table",
]
