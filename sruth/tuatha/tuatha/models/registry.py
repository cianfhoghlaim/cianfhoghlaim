"""tuatha.models.registry — role-based model resolution backed by cianfhoghlaim.model_registry.

Canonical 3-tier chain:
  1. Google AI Ultra / Gemini API (``gemini-3.5-flash-aistudio``)
  2. Vertex AI Gemini (``gemini-3.5-flash``)
  3. Local Unsloth Studio Gemma 4 (``gemma-4-26b-a4b``, ``gemma-4-e4b``, ``gemma-4-e2b``)

Resolution order for a role:
  1. the role's explicit env var (e.g. ``VISION_MODEL_HADES``)
  2. the family-wide env var (e.g. ``TUATHA_VISION_MODEL``)
  3. the declared default (resolved via ``cianfhoghlaim.model_registry.MODEL_REGISTRY``)
"""

from __future__ import annotations

import os
from dataclasses import dataclass

try:
    from cianfhoghlaim.model_registry import MODEL_REGISTRY as _PLATFORM_REGISTRY
except Exception:  # noqa: BLE001 — fallback for isolated tuatha test runs
    _PLATFORM_REGISTRY = None

__all__ = ["ROLES", "ModelRole", "resolve", "vision_env"]


def _platform_default(family: str, role: str, fallback: str) -> str:
    if _PLATFORM_REGISTRY is not None:
        try:
            return _PLATFORM_REGISTRY.resolve(family, role)  # type: ignore[arg-type]
        except Exception:  # noqa: BLE001
            return fallback
    return fallback


_DEFAULT_TEXT_LLM = _platform_default("text_llm", "default", "gemini-3.5-flash-aistudio")
_DEFAULT_VISION_VLM = _platform_default("text_llm", "fallback", "gemma-4-26b-a4b")
_LIGHT_VISION_VLM = "unsloth/gemma-4-E2B-it-GGUF"


@dataclass(frozen=True)
class ModelRole:
    """One model role that tuatha consumes."""

    key: str
    family: str
    tier: str
    default: str
    env_var: str
    why: str


#: Family-wide override variables, consulted after the role-specific one.
_FAMILY_ENV: dict[str, str] = {
    "ocr_vision": "TUATHA_VISION_MODEL",
    "text_llm": "TUATHA_TEXT_MODEL",
}


ROLES: dict[str, ModelRole] = {
    "hades_boon": ModelRole(
        key="hades_boon",
        family="ocr_vision",
        tier="tier2_medium",
        default=_DEFAULT_VISION_VLM,
        env_var="VISION_MODEL_HADES",
        why=(
            "Boon icons occupy <5% of a 1080p frame and carry dense "
            "overlaid text; routed to Gemma 4 26B-A4B vision workhorse."
        ),
    ),
    "comic_particle": ModelRole(
        key="comic_particle",
        family="ocr_vision",
        tier="tier2_medium",
        default=_DEFAULT_VISION_VLM,
        env_var="VISION_MODEL_COMIC",
        why=(
            "Panel-level particle description needs colour fidelity and "
            "motion vocabulary across a full comic page via Gemma 4 26B-A4B."
        ),
    ),
    "gba_magic": ModelRole(
        key="gba_magic",
        family="ocr_vision",
        tier="tier3_light",
        default=_LIGHT_VISION_VLM,
        env_var="VISION_MODEL_GBA",
        why=(
            "GBA framebuffers are 240x160. The light Gemma 4 E2B tier is "
            "sufficient and keeps headless emulator sweeps cheap."
        ),
    ),
    "subject_agent": ModelRole(
        key="subject_agent",
        family="text_llm",
        tier="default",
        default=_DEFAULT_TEXT_LLM,
        env_var="TEXT_MODEL_SUBJECT_AGENT",
        why=(
            "The NCCA subject agents reason over extracted corpus text via "
            "the canonical Gemini 3.5 Flash -> Vertex -> Unsloth Gemma 4 chain."
        ),
    ),
    "educational_agent": ModelRole(
        key="educational_agent",
        family="text_llm",
        tier="default",
        default=_DEFAULT_TEXT_LLM,
        env_var="TEXT_MODEL_EDUCATIONAL_AGENT",
        why=(
            "The academic-history and Celtic grammar/morphology agents; "
            "separate from subject_agent so Irish-tuned overrides remain independent."
        ),
    ),
    "hackathon_agent": ModelRole(
        key="hackathon_agent",
        family="text_llm",
        tier="default",
        default=_DEFAULT_TEXT_LLM,
        env_var="TEXT_MODEL_HACKATHON_AGENT",
        why=(
            "The four BIEP features (marking grader, adaptive tutor, "
            "equivalency generator, curriculum change sensor) on Gemini -> Gemma 4."
        ),
    ),
    "anam_map": ModelRole(
        key="anam_map",
        family="text_llm",
        tier="default",
        default=_DEFAULT_TEXT_LLM,
        env_var="TEXT_MODEL_DEFAULT",
        why=(
            "Source-to-ANAM mapping is text-to-text over already extracted "
            "descriptors; routed through the canonical Gemini -> Gemma 4 chain."
        ),
    ),
}


def resolve(role: str) -> str:
    """Resolve a role name to a concrete model id."""
    try:
        spec = ROLES[role]
    except KeyError:
        raise KeyError(
            f"Unknown model role {role!r}. Declared roles: {sorted(ROLES)}. "
            "Add it to tuatha.models.registry.ROLES rather than hardcoding "
            "a model string at the call site."
        ) from None

    override = os.environ.get(spec.env_var)
    if override:
        return override

    family_override = os.environ.get(_FAMILY_ENV.get(spec.family, ""))
    if family_override:
        return family_override

    return spec.default


def vision_env() -> dict[str, str]:
    """Return the env mapping the Pydantic v2 clients read."""
    return {spec.env_var: resolve(name) for name, spec in ROLES.items()}
