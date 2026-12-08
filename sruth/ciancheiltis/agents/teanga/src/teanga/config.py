"""Teanga (Celtic language) ADK configuration.

Per the `2026-09-06-ciancheiltis-v1` umbrella and `epic-09`, the Teanga ADK agents
(`celtic_corpus_search`, `gaelic_lexicographer`, `duchas_htr`,
`toponym_resolution`, `ncca_syllabus_lookup`, `irish_translation`)
read their model assignment + jurisdiction scope from this config.

Model resolution delegates to the canonical platform
``cianfhoghlaim.model_registry.MODEL_REGISTRY`` (3-tier Google AI Ultra Gemini ->
Vertex AI Gemini -> local Unsloth Studio Gemma 4 ``gemma-4-26b-a4b`` / ``gemma-4-e4b``).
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
    "ocr_vision": "vision_llm",
    "vision_llm": "vision_llm",
    "multimodal": "vision_llm",
}

_TASK_TO_REGISTRY_ROLE: dict[tuple[str, str], str] = {
    ("text_llm", "search"): "default",
    ("text_llm", "lexicon"): "default",
    ("text_llm", "toponym"): "default",
    ("text_llm", "ncca"): "default",
    ("text_llm", "translation"): "fallback",  # prefers local Gemma 4 26B-A4B or Gemini Ultra
    ("vision_llm", "htr"): "default",
}

_LOCAL_FALLBACKS: dict[str, str] = {
    "text_llm": "gemma-4-26b-a4b",
    "vision_llm": "gemma-4-e4b",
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
        """Resolve an active model key for a Teanga agent (family, task role).

        Delegates to ``cianfhoghlaim.model_registry.MODEL_REGISTRY`` and never
        returns a retired Qwen or MiniMax model.
        """
        override_key = f"{family}:{role}"
        if override_key in self.model_overrides:
            return self.model_overrides[override_key]
        if role in self.model_overrides:
            return self.model_overrides[role]

        canonical_family = _FAMILY_ALIASES.get(family, family)
        if self.prefer_local:
            canonical_role = "fallback" if canonical_family == "text_llm" else "fallback_light"
        else:
            canonical_role = _TASK_TO_REGISTRY_ROLE.get((canonical_family, role), role)

        if MODEL_REGISTRY is not None:
            for candidate_role in (canonical_role, "default", "fallback"):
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
        return "gemini-3.5-flash-aistudio" if canonical_family == "text_llm" else "gemma-4-26b-a4b"


@dataclass(frozen=True)
class TeangaConfig:
    """Resolved ADK config for the Teanga Celtic language agent fleet."""

    worker_model: str = "gemini-3.5-flash-aistudio"
    orchestrator_model: str = "gemini-4-carbon-aistudio"
    local_translation_model: str = "gemma-4-26b-a4b"
    local_vision_model: str = "gemma-4-e4b"
    litellm: TeangaLiteLLMResolver = field(default_factory=TeangaLiteLLMResolver)
    jurisdictions: tuple[str, ...] = field(
        default_factory=lambda: (
            "ireland",
            "northern_ireland",  # ulster_scots & gaeloideachas
            "scotland",
            "wales",
            "cornwall",
            "isle_of_man",
            "brittany",
        )
    )
    vernaculars: tuple[str, ...] = field(
        default_factory=lambda: (
            "ga",   # Irish (Gaeilge / Gaeloideachas)
            "gd",   # Scottish Gaelic (Gàidhlig)
            "cy",   # Welsh (Cymraeg)
            "gv",   # Manx (Gaelg)
            "kw",   # Cornish (Kernewek)
            "br",   # Breton (Brezhoneg)
            "uls",  # Ulster Scots (Ulstèr-Scotch)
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
            or resolver.resolve_model("text_llm", "fallback_light")
        )
        return cls(
            worker_model=worker,
            orchestrator_model=orchestrator,
            local_translation_model=local_translation,
            local_vision_model=local_vision,
            litellm=resolver,
        )


__all__ = ["TeangaConfig", "TeangaLiteLLMResolver"]
