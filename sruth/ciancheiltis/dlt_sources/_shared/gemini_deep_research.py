"""Gemini Deep Research API DLT source.

Resolves the active deep-research reasoning model dynamically via
Tier-1 `cianfhoghlaim.model_registry.MODEL_REGISTRY` (no hardcoded legacy
model string) and yields `gemini_deep_research_report` rows, supporting
`USE_LOCAL_SCRAPES=true` offline deterministic evaluation.
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator
from datetime import datetime, timezone
from typing import Any

import dlt
import structlog

try:
    from cianfhoghlaim.model_registry import MODEL_REGISTRY
except ImportError:  # pragma: no cover - standalone fallback
    MODEL_REGISTRY = None  # type: ignore[assignment]

logger = structlog.get_logger(__name__)

GOOGLE_API_KEY_ENV = "GOOGLE_API_KEY"


def resolve_deep_research_model() -> str:
    """Resolve the active strong reasoning model from Tier-1 `MODEL_REGISTRY`."""
    env_override = os.environ.get("GEMINI_DEEP_RESEARCH_MODEL")
    if env_override:
        return env_override
    if MODEL_REGISTRY is not None:
        for role in ("strong", "reasoning", "default"):
            try:
                key = MODEL_REGISTRY.resolve("text_llm", role)
                entry = MODEL_REGISTRY.get(key)
                if entry is not None and entry.upstream_id:
                    return entry.upstream_id.removeprefix("google/")
                return key
            except (KeyError, ValueError):
                continue
    raise RuntimeError(
        "MODEL_REGISTRY is unavailable and GEMINI_DEEP_RESEARCH_MODEL is unset."
    )


def _is_offline_mode() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").strip().lower() in {"1", "true", "yes"}


@dlt.source(name="gemini_deep_research_api")
def gemini_deep_research_source(
    queries: list[str],
    *,
    max_reports_per_query: int = 5,
    max_urls_per_report: int = 10,
    model: str | None = None,
    api_key: str | None = None,
):
    """DLT source that calls the Gemini Deep Research API using `MODEL_REGISTRY`."""
    resolved_model = model or resolve_deep_research_model()
    offline = _is_offline_mode()
    resolved_key = api_key or os.environ.get(GOOGLE_API_KEY_ENV) or os.environ.get("GEMINI_API_KEY")

    if not offline and not resolved_key:
        raise ValueError(
            "GOOGLE_API_KEY (or GEMINI_API_KEY) env var must be set for gemini_deep_research_source, "
            "or set USE_LOCAL_SCRAPES=true for offline fixture runs."
        )

    @dlt.resource(
        name="gemini_deep_research_report",
        write_disposition="merge",
        primary_key=["report_id"],
        columns={
            "model": {"partition": True},
            "query_hash": {"partition": True},
        },
    )
    def reports() -> Iterator[dict[str, Any]]:
        """One row per Gemini Deep Research synthesized report."""
        if offline:
            for query in queries[:max_reports_per_query]:
                synthetic = {
                    "interactions": [{"interaction_id": "offline-1", "action": "search", "target": query, "rationale": "USE_LOCAL_SCRAPES"}],
                    "citations": [{"url": "https://www.gaois.ie/", "title": "Gaois Research Corpus", "claim": query}],
                    "key_findings": [f"Offline fixture synthesis for: {query}"],
                    "synthesized_chunks": [f"Synthesized bilingual Celtic research brief for '{query}'."],
                    "urls_visited": 1,
                    "error": None,
                }
                row = _response_to_row(query, synthetic, resolved_model)
                if row is not None:
                    yield row
            return

        try:
            from google import genai
        except ImportError as exc:
            raise RuntimeError(
                "google-genai package not installed. Install with: uv add google-genai"
            ) from exc

        client = genai.Client(api_key=resolved_key)

        for query in queries[:max_reports_per_query]:
            logger.info(
                "gemini_deep_research_source.query_start",
                query=query[:100],
                model=resolved_model,
            )

            try:
                response = await_run(client, query, max_urls_per_report, resolved_model)
            except Exception as exc:
                logger.error(
                    "gemini_deep_research_source.query_failed",
                    query=query[:100],
                    error=str(exc),
                )
                continue

            row = _response_to_row(query, response, resolved_model)
            if row is not None:
                yield row

    return reports


def await_run(client: Any, query: str, max_urls: int, model: str) -> dict[str, Any]:
    """Run the Deep Research call synchronously and return a normalised dict."""
    response = client.deep_research(
        model=model,
        query=query,
        max_urls=max_urls,
    )

    interactions: list[dict[str, Any]] = []
    citations: list[dict[str, Any]] = []
    key_findings: list[str] = []
    synthesized_chunks: list[str] = []
    urls_visited = 0
    error: str | None = None

    for event in response:
        kind = getattr(event, "kind", None)
        if kind == "interaction":
            interactions.append(
                {
                    "interaction_id": getattr(event, "interaction_id", None),
                    "action": getattr(event, "action", None),
                    "target": getattr(event, "target", None),
                    "rationale": getattr(event, "rationale", None),
                }
            )
        elif kind == "url_visited":
            urls_visited += 1
        elif kind == "content_chunk":
            synthesized_chunks.append(getattr(event, "text", ""))
        elif kind == "citation":
            citations.append(
                {
                    "url": getattr(event, "url", None),
                    "title": getattr(event, "title", None),
                    "claim": getattr(event, "claim", None),
                }
            )
        elif kind == "key_finding":
            key_findings.append(getattr(event, "text", ""))
        elif kind == "error":
            error = getattr(event, "message", "unknown error")

    return {
        "interactions": interactions,
        "citations": citations,
        "key_findings": key_findings,
        "synthesized_chunks": synthesized_chunks,
        "urls_visited": urls_visited,
        "error": error,
    }


def _response_to_row(query: str, response: dict[str, Any], model: str) -> dict[str, Any] | None:
    """Convert a normalised response to a DLT row, or return None to skip."""
    synthesized_report = "".join(response["synthesized_chunks"])
    if not synthesized_report and response["error"] is None:
        return None

    report_id = hashlib.sha256(
        f"{query}:{synthesized_report}".encode("utf-8")
    ).hexdigest()[:16]
    query_hash = hashlib.sha256(query.encode("utf-8")).hexdigest()[:16]

    return {
        "report_id": report_id,
        "query": query,
        "query_hash": query_hash,
        "synthesized_report": synthesized_report,
        "interactions": response["interactions"],
        "citations": response["citations"],
        "key_findings": response["key_findings"],
        "urls_visited": response["urls_visited"],
        "model": model,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "error": response["error"],
        "extraction_status": "success" if response["error"] is None else "error",
    }


__all__ = [
    "GOOGLE_API_KEY_ENV",
    "await_run",
    "gemini_deep_research_source",
    "resolve_deep_research_model",
]
