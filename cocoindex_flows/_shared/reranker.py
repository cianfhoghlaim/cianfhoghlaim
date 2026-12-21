"""
reranker — CocoIndex 1.4 reranking primitive (`_shared.reranker`).

Supports 3 canonical rerank providers:
  - `jina` (`jina-reranker-v2-base-multilingual`, default fallback)
  - `cohere` (`rerank-v3.5`, Cohere v2 endpoint)
  - `local` (`BAAI/bge-reranker-v2-m3` via `cianfhoghlaim.model_registry` `rerank` family,
    routing through `${LITELLM_BASE_URL}/v1/rerank` or local `CrossEncoder` fallback)
"""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from typing import Any, Literal

import structlog

from .._shared._lifespan import COCOINDEX_AVAILABLE

try:
    import cocoindex as coco  # type: ignore[import-not-found]

    COCOINDEX_AVAILABLE_LOCAL = COCOINDEX_AVAILABLE
except ImportError:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    COCOINDEX_AVAILABLE_LOCAL = False

logger = structlog.get_logger(__name__)

# not-a-flow: call-time reranking service primitive (`RERANKER` ContextKey + `query_reranker`).

RerankProvider = Literal["jina", "cohere", "local"]


def _resolve_local_rerank_model() -> str:
    """Resolve the canonical local reranker model ID from `MODEL_REGISTRY`."""
    try:
        from cianfhoghlaim.model_registry import model_for

        return model_for("rerank").id
    except Exception:
        return "BAAI/bge-reranker-v2-m3"


@dataclass(frozen=True)
class RerankConfig:
    """Provider + API key + model + optional LiteLLM base URL for the rerank service."""

    provider: RerankProvider
    api_key: str | None
    model: str
    base_url: str | None = None

    @classmethod
    def from_env(cls) -> RerankConfig:
        """Read provider + key + model from environment variables (defaults to `jina`)."""
        raw_provider = os.getenv("RERANK_PROVIDER", "jina").lower().strip()
        if raw_provider == "litellm":
            raw_provider = "local"
        provider: RerankProvider = (
            raw_provider if raw_provider in ("jina", "cohere", "local") else "jina"  # type: ignore[assignment]
        )

        provider_key_env = {
            "jina": "JINA_API_KEY",
            "cohere": "COHERE_API_KEY",
            "local": "LITELLM_API_KEY",
        }[provider]
        api_key = os.getenv("RERANK_API_KEY") or os.getenv(provider_key_env)
        base_url = os.getenv("RERANK_BASE_URL") or (
            os.getenv("LITELLM_BASE_URL") if provider == "local" else None
        )

        default_model = {
            "jina": "jina-reranker-v2-base-multilingual",
            "cohere": "rerank-v3.5",
            "local": _resolve_local_rerank_model(),
        }[provider]

        return cls(
            provider=provider,
            api_key=api_key,
            model=os.getenv("RERANK_MODEL", default_model),
            base_url=base_url,
        )


if COCOINDEX_AVAILABLE_LOCAL and coco is not None:
    RERANKER = coco.ContextKey[RerankConfig]("cianfhoghlaim_reranker")  # type: ignore[index]
else:
    RERANKER = None  # type: ignore[assignment]


async def _jina_rerank(
    query: str,
    documents: list[str],
    model: str,
    api_key: str | None,
    top_n: int | None,
) -> list[dict[str, Any]]:
    """Jina AI reranker. Returns `[{index, relevance_score}, ...]`."""
    try:
        import aiohttp  # type: ignore[import-not-found]
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "aiohttp is required for the Jina rerank provider. Install with `uv add aiohttp`."
        ) from exc

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload: dict[str, Any] = {
        "model": model,
        "query": query,
        "documents": documents,
    }
    if top_n is not None:
        payload["top_n"] = top_n

    async with (
        aiohttp.ClientSession() as session,
        session.post("https://api.jina.ai/v1/rerank", headers=headers, json=payload) as response,
    ):
        response.raise_for_status()
        data = await response.json()
        return [
            {"index": r["index"], "relevance_score": r["relevance_score"]}
            for r in data.get("results", [])
        ]


async def _cohere_rerank(
    query: str,
    documents: list[str],
    model: str,
    api_key: str | None,
    top_n: int | None,
) -> list[dict[str, Any]]:
    """Cohere reranker (v2 endpoint)."""
    try:
        import aiohttp  # type: ignore[import-not-found]
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("aiohttp is required for the Cohere rerank provider.") from exc

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload: dict[str, Any] = {
        "model": model,
        "query": query,
        "documents": [{"text": d} for d in documents],
    }
    if top_n is not None:
        payload["top_n"] = top_n

    async with (
        aiohttp.ClientSession() as session,
        session.post("https://api.cohere.com/v2/rerank", headers=headers, json=payload) as response,
    ):
        response.raise_for_status()
        data = await response.json()
        return [
            {"index": r["index"], "relevance_score": r["relevance_score"]}
            for r in data.get("results", [])
        ]


async def _local_rerank(
    query: str,
    documents: list[str],
    model: str,
    api_key: str | None,
    top_n: int | None,
    base_url: str | None,
) -> list[dict[str, Any]]:
    """Self-hosted LiteLLM `/v1/rerank` or local `CrossEncoder` (`BAAI/bge-reranker-v2-m3`)."""
    if base_url:
        import aiohttp  # type: ignore[import-not-found]

        endpoint = base_url.rstrip("/")
        if not endpoint.endswith("/rerank"):
            endpoint = f"{endpoint}/rerank" if endpoint.endswith("/v1") else f"{endpoint}/v1/rerank"
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        payload: dict[str, Any] = {
            "model": model,
            "query": query,
            "documents": documents,
        }
        if top_n is not None:
            payload["top_n"] = top_n
        async with (
            aiohttp.ClientSession() as session,
            session.post(endpoint, headers=headers, json=payload) as response,
        ):
            response.raise_for_status()
            data = await response.json()
            return [
                {"index": r["index"], "relevance_score": r["relevance_score"]}
                for r in data.get("results", [])
            ]

    def _score_sync() -> list[dict[str, Any]]:
        from sentence_transformers import CrossEncoder

        encoder = CrossEncoder(model)
        pairs = [(query, doc) for doc in documents]
        raw_scores = encoder.predict(pairs)
        ranked = sorted(
            (
                {"index": idx, "relevance_score": float(score)}
                for idx, score in enumerate(raw_scores)
            ),
            key=lambda item: item["relevance_score"],
            reverse=True,
        )
        return ranked[:top_n] if top_n is not None else ranked

    return await asyncio.to_thread(_score_sync)


async def query_reranker(
    query: str,
    results: list[dict[str, Any]],
    top_n: int | None = None,
    config: RerankConfig | None = None,
) -> list[dict[str, Any]]:
    """Rerank search results using the configured provider (`jina`, `cohere`, or `local`)."""
    if not results:
        return results

    config = config or RerankConfig.from_env()
    documents = [r.get("text", "") for r in results]

    if config.provider == "jina":
        scores = await _jina_rerank(query, documents, config.model, config.api_key, top_n)
    elif config.provider == "cohere":
        scores = await _cohere_rerank(query, documents, config.model, config.api_key, top_n)
    elif config.provider == "local":
        scores = await _local_rerank(
            query,
            documents,
            config.model,
            config.api_key,
            top_n,
            config.base_url,
        )
    else:
        raise ValueError(f"Unknown rerank provider: {config.provider}")

    reranked: list[dict[str, Any]] = []
    for item in scores:
        idx = item["index"]
        if 0 <= idx < len(results):
            row = dict(results[idx])
            row["rerank_score"] = item["relevance_score"]
            reranked.append(row)
    return reranked


if COCOINDEX_AVAILABLE_LOCAL and coco is not None:

    @coco.fn
    def _reranker_app_main() -> None:
        return None

    reranker_app = coco.App(coco.AppConfig(name="Reranker"), _reranker_app_main)  # type: ignore[attr-defined]
else:  # pragma: no cover
    reranker_app = None


__all__ = [
    "RERANKER",
    "RerankConfig",
    "RerankProvider",
    "query_reranker",
    "reranker_app",
]
