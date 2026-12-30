"""dlt_sources.google_ai_ecosystem_docs — Primary Google AI docs DLT source.

Ingests machine-readable primary documentation from the three Google AI ecosystem
surfaces into the Cianfhoghlaim Lakehouse:
  1. `antigravity.google` (`llms.txt`, `llms-full.txt`, `api/learning-index.json`, `api/releases.json`)
  2. `ai.google.dev` / `aistudio.google.com` (`llms.txt`, `interactions.md`, `deep-research.md`, Gemma docs)
  3. `deepmind.google` (`models/` catalog + in-tree curated mirror at `docs/ANTIGRAVITY-AND-ECOSYSTEM.md`)

Respects `USE_LOCAL_SCRAPES=true` (offline-first default): reads cached copies from
`stedding/ingest_queue/google_ai_docs/` plus in-tree `docs/ANTIGRAVITY-AND-ECOSYSTEM.md`
before issuing live HTTP requests.
"""
from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import structlog

logger = structlog.get_logger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CACHE_DIR = REPO_ROOT / "stedding" / "ingest_queue" / "google_ai_docs"
IN_TREE_ECOSYSTEM_HANDBOOK = REPO_ROOT / "docs" / "ANTIGRAVITY-AND-ECOSYSTEM.md"
IN_TREE_ECOSYSTEM_DIR = IN_TREE_ECOSYSTEM_HANDBOOK


@dataclass(frozen=True)
class GoogleAiDocEndpoint:
    """One primary machine-readable Google AI documentation endpoint."""

    doc_id: str
    surface: str  # "antigravity" | "gemini_api" | "deepmind" | "gemma" | "adk"
    title: str
    url: str
    content_kind: str  # "llms_txt" | "markdown" | "json_index" | "html_normalized"
    cache_filename: str


PRIMARY_GOOGLE_AI_ENDPOINTS: tuple[GoogleAiDocEndpoint, ...] = (
    GoogleAiDocEndpoint(
        doc_id="antigravity_llms_txt",
        surface="antigravity",
        title="Google Antigravity llms.txt Sitemap",
        url="https://antigravity.google/llms.txt",
        content_kind="llms_txt",
        cache_filename="antigravity_llms.txt",
    ),
    GoogleAiDocEndpoint(
        doc_id="antigravity_learning_index",
        surface="antigravity",
        title="Google Antigravity Learning Index JSON",
        url="https://antigravity.google/api/learning-index.json",
        content_kind="json_index",
        cache_filename="antigravity_learning_index.json",
    ),
    GoogleAiDocEndpoint(
        doc_id="antigravity_releases",
        surface="antigravity",
        title="Google Antigravity Releases JSON",
        url="https://antigravity.google/api/releases.json",
        content_kind="json_index",
        cache_filename="antigravity_releases.json",
    ),
    GoogleAiDocEndpoint(
        doc_id="gemini_api_llms_txt",
        surface="gemini_api",
        title="Google AI Studio & Gemini API llms.txt",
        url="https://aistudio.google.com/llms.txt",
        content_kind="llms_txt",
        cache_filename="aistudio_llms.txt",
    ),
    GoogleAiDocEndpoint(
        doc_id="gemini_api_interactions",
        surface="gemini_api",
        title="Gemini Interactions API Documentation",
        url="https://ai.google.dev/gemini-api/docs/interactions.md",
        content_kind="markdown",
        cache_filename="gemini_interactions.md",
    ),
    GoogleAiDocEndpoint(
        doc_id="gemini_api_deep_research",
        surface="gemini_api",
        title="Gemini Deep Research Agent Documentation",
        url="https://ai.google.dev/gemini-api/docs/deep-research.md",
        content_kind="markdown",
        cache_filename="gemini_deep_research.md",
    ),
    GoogleAiDocEndpoint(
        doc_id="deepmind_models_catalog",
        surface="deepmind",
        title="Google DeepMind Models Surface",
        url="https://deepmind.google/models/",
        content_kind="html_normalized",
        cache_filename="deepmind_models.txt",
    ),
    GoogleAiDocEndpoint(
        doc_id="gemma_developer_docs",
        surface="gemma",
        title="Google Gemma 4 Developer Documentation",
        url="https://ai.google.dev/gemma/docs",
        content_kind="html_normalized",
        cache_filename="gemma_docs.txt",
    ),
    GoogleAiDocEndpoint(
        doc_id="antigravity_sandbox_docs",
        surface="antigravity",
        title="Google Antigravity Terminal Sandbox Documentation",
        url="https://antigravity.google/docs/sandbox.md",
        content_kind="markdown",
        cache_filename="antigravity_sandbox.md",
    ),
    GoogleAiDocEndpoint(
        doc_id="antigravity_permissions_docs",
        surface="antigravity",
        title="Google Antigravity Permission Engine & Enterprise MDM Documentation",
        url="https://antigravity.google/docs/permissions.md",
        content_kind="markdown",
        cache_filename="antigravity_permissions.md",
    ),
    GoogleAiDocEndpoint(
        doc_id="antigravity_hooks_docs",
        surface="antigravity",
        title="Google Antigravity Lifecycle Hooks Documentation",
        url="https://antigravity.google/docs/hooks.md",
        content_kind="markdown",
        cache_filename="antigravity_hooks.md",
    ),
    GoogleAiDocEndpoint(
        doc_id="deepmind_frontier_safety_framework",
        surface="deepmind",
        title="Google DeepMind Frontier Safety Framework & CodeMender Cyber Security",
        url="https://deepmind.google/discover/blog/updating-the-frontier-safety-framework/",
        content_kind="html_normalized",
        cache_filename="deepmind_frontier_safety.txt",
    ),
)


def _use_local_scrapes() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "true").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def _fetch_endpoint_text(
    endpoint: GoogleAiDocEndpoint,
    *,
    cache_dir: Path,
    use_local_scrapes: bool,
    timeout_seconds: float = 15.0,
) -> tuple[str, str]:
    """Return ``(content, fetch_source)`` from local cache or live HTTP."""
    cached = cache_dir / endpoint.cache_filename
    if use_local_scrapes and cached.exists():
        return cached.read_text(encoding="utf-8", errors="replace"), "local_cache"

    if use_local_scrapes:
        return "", "offline_manifest_stub"

    try:
        import httpx

        resp = httpx.get(
            endpoint.url,
            timeout=timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": "cianfhoghlaim-codeolas/1.0"},
        )
        resp.raise_for_status()
        text = resp.text
        cache_dir.mkdir(parents=True, exist_ok=True)
        cached.write_text(text, encoding="utf-8")
        return text, "live_http"
    except Exception as exc:
        logger.warning(
            "google_ai_doc_fetch_failed",
            doc_id=endpoint.doc_id,
            url=endpoint.url,
            error=str(exc),
        )
        if cached.exists():
            return cached.read_text(encoding="utf-8", errors="replace"), "stale_cache"
        return "", f"error:{type(exc).__name__}"


@dlt.source(name="google_ai_ecosystem_docs")
def google_ai_ecosystem_docs_source(
    *,
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
    use_local_scrapes: bool | None = None,
):
    """DLT source for primary Antigravity, DeepMind, Gemini API, and Gemma docs."""
    resolved_cache = Path(cache_dir)
    offline = _use_local_scrapes() if use_local_scrapes is None else use_local_scrapes

    @dlt.resource(
        name="google_ai_ecosystem_docs",
        write_disposition="merge",
        primary_key=["doc_id"],
    )
    def primary_docs() -> Iterator[dict[str, Any]]:
        now = datetime.now(UTC).isoformat()

        # 1. Always yield in-tree curated canonical catalog first (always available offline).
        if IN_TREE_ECOSYSTEM_HANDBOOK.is_file():
            text = IN_TREE_ECOSYSTEM_HANDBOOK.read_text(encoding="utf-8", errors="replace")
            doc_id = f"in_tree_{IN_TREE_ECOSYSTEM_HANDBOOK.stem.lower().replace('-', '_')}"
            yield {
                "doc_id": doc_id,
                "surface": "in_tree_catalog",
                "title": "Antigravity and Google AI Ecosystem Handbook",
                "url": f"file://{IN_TREE_ECOSYSTEM_HANDBOOK}",
                "content_kind": "markdown",
                "fetch_source": "in_tree_repo",
                "content_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "char_count": len(text),
                "content_text": text,
                "fetched_at": now,
            }

        # 2. Yield primary remote endpoints (cached or live).
        for ep in PRIMARY_GOOGLE_AI_ENDPOINTS:
            text, fetch_source = _fetch_endpoint_text(
                ep, cache_dir=resolved_cache, use_local_scrapes=offline
            )
            yield {
                "doc_id": ep.doc_id,
                "surface": ep.surface,
                "title": ep.title,
                "url": ep.url,
                "content_kind": ep.content_kind,
                "fetch_source": fetch_source,
                "content_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "char_count": len(text),
                "content_text": text,
                "fetched_at": now,
            }

    return primary_docs


__all__ = [
    "DEFAULT_CACHE_DIR",
    "PRIMARY_GOOGLE_AI_ENDPOINTS",
    "GoogleAiDocEndpoint",
    "google_ai_ecosystem_docs_source",
]
