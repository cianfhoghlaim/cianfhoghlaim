"""CIANCHOSAINT — Langfuse v3 prompt management resolver (`schemas_src._shared.langfuse_prompt_resolver`)."""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

LANGFUSE_HOST = os.environ.get(
    "LANGFUSE_HOST",
    "https://langfuse.cianchosaint.ie",
)
LANGFUSE_PUBLIC_KEY = os.environ.get("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.environ.get("LANGFUSE_SECRET_KEY", "")

CIRCUIT_BREAKER_THRESHOLD = int(os.environ.get("LANGFUSE_CIRCUIT_BREAKER_THRESHOLD", "3"))
CIRCUIT_BREAKER_RESET_SECONDS = int(os.environ.get("LANGFUSE_CIRCUIT_BREAKER_RESET_SECONDS", "60"))

CANONICAL_PROMPT_NAMES: dict[str, str] = {
    "extract_isc_report": "ExtractISCReport",
    "extract_ipco_report": "ExtractIPCOReport",
    "extract_ipt_decision": "ExtractIPTDecision",
    "extract_ipb_evidence": "ExtractInvestigatoryPowersBillEvidence",
    "extract_court_judgment": "ExtractCourtJudgment",
    "extract_statute_reference": "ExtractStatuteReference",
    "extract_foia_request": "ExtractFOIARequest",
    "extract_reform_uk_dossier": "ExtractReformUkDossier",
    "extract_source_policy": "ExtractSourcePolicy",
    "extract_stop_and_search_record": "ExtractStopAndSearchRecord",
    "extract_police_crime_statistics": "ExtractCrimeStatistics",
    "extract_intelligence_oversight_report": "ExtractPolicingBoardReport",
    "extract_cross_jurisdiction_finding": "ExtractCompositePilotDossier",
    "extract_political_party_dossier": "ExtractPartyPressRelease",
    "extract_reform_uk_devolved_dossier": "ExtractReformUkDevolvedDossier",
    "extract_ni_political_dossier": "ExtractNiPoliticalAccountabilityDossier",
    "extract_scottish_political_dossier": "ExtractScottishPoliticalAccountabilityDossier",
    "extract_welsh_london_dossier": "ExtractWelshLondonPoliticalAccountabilityDossier",
    "extract_roi_political_dossier": "ExtractRoiPoliticalAccountabilityDossier",
    "extract_intelligence_cybersecurity_dossier": "ExtractIntelligenceCybersecurityDossier",
}


@dataclass
class LangfusePromptHit:
    """One Langfuse prompt resolution result."""

    prompt_name: str
    prompt_version: int | None
    prompt_text: str
    variables: dict[str, Any]
    langfuse_host: str
    resolved_at: str
    fallback_used: bool


@dataclass
class LangfuseCircuitBreaker:
    """3-strike circuit-breaker per Langfuse prompt resolution."""

    fail_threshold: int = CIRCUIT_BREAKER_THRESHOLD
    reset_seconds: float = float(CIRCUIT_BREAKER_RESET_SECONDS)

    failure_count: int = 0
    last_failure_time: float = 0.0
    is_open: bool = False

    def record_failure(self) -> None:
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.fail_threshold:
            self.is_open = True
            logger.warning(
                "langfuse_circuit_breaker_opened",
                extra={"threshold": self.fail_threshold},
            )

    def record_success(self) -> None:
        self.failure_count = 0
        self.is_open = False

    def is_open_now(self) -> bool:
        if self.is_open and (time.time() - self.last_failure_time) > self.reset_seconds:
            self.is_open = False
            self.failure_count = 0
        return self.is_open


class LangfusePromptUnavailable(Exception):
    """Raised when Langfuse is unavailable AND no fallback is provided."""


class LangfusePromptResolver:
    """Canonical Langfuse v3 prompt resolver for structured extractors."""

    def __init__(
        self,
        *,
        host: str | None = None,
        public_key: str | None = None,
        secret_key: str | None = None,
        inline_fallbacks: dict[str, str] | None = None,
    ) -> None:
        self.host = host if host is not None else os.environ.get("LANGFUSE_HOST", "https://langfuse.cianchosaint.ie")
        self.public_key = public_key if public_key is not None else os.environ.get("LANGFUSE_PUBLIC_KEY", "")
        self.secret_key = secret_key if secret_key is not None else os.environ.get("LANGFUSE_SECRET_KEY", "")
        self.inline_fallbacks: dict[str, str] = dict(inline_fallbacks or {})
        self.circuit_breaker = LangfuseCircuitBreaker()
        self._client: Any = None
        self._last_span: dict[str, Any] = field(default_factory=dict) if False else {}

    @property
    def is_configured(self) -> bool:
        return bool(self.public_key) and bool(self.secret_key)

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        from langfuse import Langfuse

        self._client = Langfuse(
            public_key=self.public_key,
            secret_key=self.secret_key,
            host=self.host,
        )
        return self._client

    def resolve(
        self,
        prompt_name: str,
        *,
        variables: dict[str, Any] | None = None,
        label: str = "production",
    ) -> LangfusePromptHit:
        vars_dict = dict(variables or {})
        if not self.is_configured or self.circuit_breaker.is_open_now():
            return self._fallback(prompt_name, vars_dict)
        try:
            client = self._get_client()
            prompt = client.get_prompt(prompt_name, label=label)
            prompt_text = prompt.compile(**vars_dict) if hasattr(prompt, "compile") else str(prompt)
            self.circuit_breaker.record_success()
            self._last_span = {
                "prompt_name": prompt_name,
                "prompt_version": getattr(prompt, "version", None),
                "langfuse_host": self.host,
                "fallback_used": False,
            }
            return LangfusePromptHit(
                prompt_name=prompt_name,
                prompt_version=getattr(prompt, "version", None),
                prompt_text=prompt_text,
                variables=vars_dict,
                langfuse_host=self.host,
                resolved_at=datetime.now(timezone.utc).isoformat(),
                fallback_used=False,
            )
        except Exception as exc:  # noqa: BLE001
            self.circuit_breaker.record_failure()
            logger.warning(
                "langfuse_resolve_failed_using_fallback",
                extra={"prompt_name": prompt_name, "error": str(exc)},
            )
            return self._fallback(prompt_name, vars_dict)

    def _fallback(
        self,
        prompt_name: str,
        variables: dict[str, Any],
    ) -> LangfusePromptHit:
        inline_text = self.inline_fallbacks.get(
            prompt_name,
            f"[MISSING_PROMPT_FALLBACK] prompt_name={prompt_name!r}",
        )
        compiled = inline_text
        for k, v in variables.items():
            compiled = compiled.replace(f"{{{{{k}}}}}", str(v))
        return LangfusePromptHit(
            prompt_name=prompt_name,
            prompt_version=None,
            prompt_text=compiled,
            variables=variables,
            langfuse_host="(inline_fallback)",
            resolved_at=datetime.now(timezone.utc).isoformat(),
            fallback_used=True,
        )

    def register_inline_fallback(self, prompt_name: str, prompt_text: str) -> None:
        self.inline_fallbacks[prompt_name] = prompt_text

    def health_check(self) -> dict[str, Any]:
        base: dict[str, Any] = {
            "langfuse_host": self.host,
            "is_configured": self.is_configured,
            "circuit_breaker_open": self.circuit_breaker.is_open_now(),
            "circuit_breaker_failure_count": self.circuit_breaker.failure_count,
            "last_span": self._last_span,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
        if not self.is_configured:
            base["status"] = "not_configured"
            return base
        if self.circuit_breaker.is_open_now():
            base["status"] = "circuit_breaker_open"
            return base
        try:
            client = self._get_client()
            auth_ok = client.auth_check()
            base["status"] = "ok" if auth_ok else "auth_failed"
            return base
        except Exception as exc:  # noqa: BLE001
            base["status"] = "unreachable"
            base["error"] = str(exc)
            return base

    @staticmethod
    def canonical_prompt_names() -> list[str]:
        return list(CANONICAL_PROMPT_NAMES.keys())

    @staticmethod
    def canonical_extractor_function(prompt_name: str) -> str:
        return CANONICAL_PROMPT_NAMES.get(prompt_name, prompt_name)


_DEFAULT_RESOLVER: LangfusePromptResolver | None = None


def get_default_resolver() -> LangfusePromptResolver:
    global _DEFAULT_RESOLVER
    if _DEFAULT_RESOLVER is None:
        _DEFAULT_RESOLVER = LangfusePromptResolver()
    return _DEFAULT_RESOLVER


__all__ = [
    "CANONICAL_PROMPT_NAMES",
    "CIRCUIT_BREAKER_RESET_SECONDS",
    "CIRCUIT_BREAKER_THRESHOLD",
    "LangfuseCircuitBreaker",
    "LangfusePromptHit",
    "LangfusePromptResolver",
    "LangfusePromptUnavailable",
    "get_default_resolver",
]


if __name__ == "__main__":
    print(json.dumps(get_default_resolver().health_check(), indent=2))
