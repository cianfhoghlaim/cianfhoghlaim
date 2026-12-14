"""Teanga (Celtic language) ADK configuration.

Configures the 10-agent Teanga ADK fleet:
- `celtic_corpus_search_agent`
- `duchas_htr_agent`
- `gaelic_lexicographer_agent`
- `ncca_syllabus_lookup_agent`
- `toponym_resolution_agent`
- `irish_translation_agent`
- `scottish_gaelic_translation_agent`
- `cornish_translation_agent`
- `manx_translation_agent`
- `breton_translation_agent`

Model resolution delegates to Tier-1 ``cianfhoghlaim.model_registry.MODEL_REGISTRY``
(Google AI Ultra Gemini -> Vertex AI Gemini -> local Unsloth Studio Gemma 4).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

try:
    from cianfhoghlaim.model_registry import MODEL_REGISTRY
except ImportError:  # pragma: no cover - standalone fallback
    MODEL_REGISTRY = None  # type: ignore[assignment]


_FAMILY_ALIASES: dict[str, str] = {
    "text_llm": "text_llm",
    "ocr_vision": "ocr_vision",
    "vision_llm": "ocr_vision",
    "local_vision": "ocr_vision",
    "multimodal": "ocr_vision",
}

_TASK_TO_REGISTRY_ROLE: dict[tuple[str, str], str] = {
    ("text_llm", "search"): "default",
    ("text_llm", "lexicon"): "default",
    ("text_llm", "toponym"): "default",
    ("text_llm", "ncca"): "default",
    ("text_llm", "translation"): "fallback",
    ("ocr_vision", "htr"): "default",
}

_LOCAL_FALLBACKS: dict[str, str] = {
    "text_llm": "gemma-4-26b-a4b",
    "ocr_vision": "gemma-4-e4b",
}


@dataclass(frozen=True)
class TeangaLiteLLMResolver:
    """LiteLLM / Google AI Ultra + Gemma 4 model resolver backed by MODEL_REGISTRY."""

    prefer_local: bool = False
    model_overrides: dict[str, str] = field(default_factory=dict)

    def resolve_model(
        self,
        family: str,
        role: str = "default",
        *,
        language: str | None = None,
    ) -> str:
        """Resolve an active model key for a Teanga agent `(family, role)`."""
        override_key = f"{family}:{role}"
        if override_key in self.model_overrides:
            return self.model_overrides[override_key]
        if role in self.model_overrides:
            return self.model_overrides[role]

        canonical_family = _FAMILY_ALIASES.get(family, family)
        if self.prefer_local:
            canonical_role = (
                "fallback" if canonical_family == "text_llm" else "lightweight"
            )
        else:
            canonical_role = _TASK_TO_REGISTRY_ROLE.get((canonical_family, role), role)

        if MODEL_REGISTRY is not None:
            fallback_roles = (
                (canonical_role, "lightweight", "gemma4_vision", "default", "primary")
                if canonical_family == "ocr_vision"
                else (canonical_role, "default", "fallback")
            )
            for candidate_role in fallback_roles:
                try:
                    return MODEL_REGISTRY.resolve(
                        canonical_family,  # type: ignore[arg-type]
                        candidate_role,
                        language=language,
                    )
                except (KeyError, ValueError):
                    continue

        if self.prefer_local:
            return _LOCAL_FALLBACKS.get(canonical_family, "gemma-4-26b-a4b")
        return (
            "gemini-4-neon-aistudio"
            if canonical_family == "text_llm"
            else "gemma-4-e4b"
        )


@dataclass(frozen=True)
class TeangaConfig:
    """Resolved ADK config for the 10-agent Teanga Celtic language fleet."""

    worker_model: str = "gemini-4-neon-aistudio"
    orchestrator_model: str = "gemini-4-carbon-aistudio"
    local_translation_model: str = "gemma-4-26b-a4b"
    local_vision_model: str = "gemma-4-e4b"
    litellm: TeangaLiteLLMResolver = field(default_factory=TeangaLiteLLMResolver)
    jurisdictions: tuple[str, ...] = field(
        default_factory=lambda: (
            "ireland",
            "northern_ireland",
            "scotland",
            "wales",
            "cornwall",
            "isle_of_man",
            "brittany",
        )
    )
    vernaculars: tuple[str, ...] = field(
        default_factory=lambda: (
            "ga",
            "gd",
            "cy",
            "gv",
            "kw",
            "br",
            "uls",
        )
    )

    @classmethod
    def from_env(cls, env: dict[str, Any] | None = None) -> TeangaConfig:
        """Build a TeangaConfig from environment variables and MODEL_REGISTRY."""
        environ = os.environ if env is None else env
        prefer_local = str(environ.get("TEANGA_PREFER_LOCAL", "")).lower() in {
            "1",
            "true",
            "yes",
        }
        overrides: dict[str, str] = {}
        if environ.get("TEANGA_TRANSLATION_MODEL"):
            overrides["translation"] = str(environ["TEANGA_TRANSLATION_MODEL"])
        if environ.get("TEANGA_HTR_MODEL"):
            overrides["htr"] = str(environ["TEANGA_HTR_MODEL"])

        resolver = TeangaLiteLLMResolver(
            prefer_local=prefer_local,
            model_overrides=overrides,
        )
        worker = str(
            environ.get("TEANGA_WORKER_MODEL")
            or resolver.resolve_model("text_llm", "default")
        )
        orchestrator = str(
            environ.get("TEANGA_ORCHESTRATOR_MODEL")
            or resolver.resolve_model("text_llm", "strong")
        )
        local_translation = str(
            environ.get("TEANGA_LOCAL_TRANSLATION_MODEL")
            or resolver.resolve_model("text_llm", "fallback")
        )
        local_vision = str(
            environ.get("TEANGA_LOCAL_VISION_MODEL")
            or resolver.resolve_model("ocr_vision", "lightweight")
        )
        return cls(
            worker_model=worker,
            orchestrator_model=orchestrator,
            local_translation_model=local_translation,
            local_vision_model=local_vision,
            litellm=resolver,
        )


__all__ = ["TeangaConfig", "TeangaLiteLLMResolver"]
