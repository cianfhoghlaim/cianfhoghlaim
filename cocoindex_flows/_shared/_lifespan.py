"""
cianfhoghlaim.cocoindex_flows._lifespan — Shared CocoIndex v1 lifespan.

The 12 CocoIndex v1 Apps in `cianfhoghlaim/cocoindex_flows/` previously
re-declared the same `@coco.lifespan` and 3 ContextKeys
(LANCE_DB, EMBEDDER, RESOLVED_FILE_REGISTRY) in every file
(REFACTORING.md item 12).

This module is the canonical home. Every v1 App imports from here
instead of re-declaring. The 12 files now contain only the
domain-specific processors; the shared lifespan is shared.

The 12 v1 Apps (as of 2026-06-25):

1. `leabharlann_embedding.leabharlann_books_app`
2. `leabharlann_embedding.leabharlann_zotero_app`
3. `leabharlann_embedding.leabharlann_takeout_app`
4. `docs_skills_consolidation.docs_skills_app`
5. `codebase_indexing.codebase_app`
6. `culture_heritage_embedding.culture_heritage_embedding_app`
7. `api_indexing.api_indexing_app`
8. `filesystem_indexing.filesystem_indexing_app`
9. `storage_indexing.storage_indexing_app`
10. `config_indexing.config_indexing_app`
11. `unified_embedding.unified_embedding_app`
12. `upstream_blog_monitor.upstream_blog_monitor_app`
13. `upstream_api_surface.upstream_api_surface_app`
14. `cocoindex_v1_conformance.cocoindex_v1_conformance_app`

(Counted: 14 module-level `app = coco.App(...)` declarations after
the `upstream-package-monitoring` change lands. Apps 12-14 are new
in that change. App 6 migrated from the v0-style hybrid
`@coco.flow` + `coco.index_flow` wrapper to the canonical pattern.)

Reference: the v1 pattern from
`cianfhoghlaim/cocoindex_flows/leabharlann_embedding.py:236-249` is
the original canonical lifespan; this module is its generalised form.
"""
from __future__ import annotations

import inspect
import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

import structlog

# Auto-load MacBook -> arm1-oci SSH tunnel ports (/tmp/cianfhoghlaim-lakehouse-tunnel.env)
try:
    from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

    load_lakehouse_tunnel_env()
except Exception:
    pass

# Canonical env-var matrix (CIANFHOGHLAIM_*); the legacy LANCEDB_URI
# env var is honoured as a backwards-compat alias.
try:
    from cianfhoghlaim.observability.env_config import (
        LANCEDB_URL as _CIANFHOGHLAIM_LANCEDB_URL,
    )
except ImportError:  # pragma: no cover - the env-config module ships in the same wheel
    _CIANFHOGHLAIM_LANCEDB_URL = os.getenv("LANCEDB_URI", "rest://lakehouse-lance-namespace:8182")

logger = structlog.get_logger(__name__)

# Canonical EmbeddingGemma 2 embedder (with graceful fallback to CocoIndex's SentenceTransformerEmbedder).
try:
    from cocoindex_flows._shared.embedder import (
        EmbedderConfig,
        EmbeddingGemma2Embedder,
    )

    _GEMMA2_AVAILABLE = True
except ImportError:
    EmbedderConfig = None  # type: ignore[assignment,misc]
    EmbeddingGemma2Embedder = None  # type: ignore[assignment,misc]
    _GEMMA2_AVAILABLE = False

# CocoIndex is optional — degrade gracefully if not installed.
try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb as coco_lancedb  # type: ignore[import-not-found]
    from cocoindex.ops.sentence_transformers import (  # type: ignore[import-not-found]
        SentenceTransformerEmbedder,
    )

    COCOINDEX_AVAILABLE = True
except ImportError as e:
    logger.warning("cocoindex_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    coco_lancedb = None  # type: ignore[assignment]
    SentenceTransformerEmbedder = None  # type: ignore[assignment]


# The 3 shared ContextKeys (per the v1 best practice).
#
# `LANCE_DB` — the LanceDB async connection. Shared across all 9 Apps
#              so we have 1 LMDB state file, 1 embedder, 1 connection.
# `EMBEDDER` — the SentenceTransformer embedder. `detect_change=True`
#              so a model swap auto-re-embeds.
# `RESOLVED_FILE_REGISTRY` — the resolved file registry (used by the
#              3 v1 Apps that walk the filesystem).
_LIFESPAN_PROVIDERS: dict[str, Callable[[Any], Any]] = {}


def register_lifespan_provider(name: str, provider_fn: Callable[[Any], Any]) -> None:
    """Register an App-scoped `ContextKey` provider hook executed inside `shared_lifespan`.

    Avoids calling `@coco.lifespan` outside `_lifespan.py` (which would clobber
    the single process-wide CocoIndex 1.4 default lifespan).
    """
    _LIFESPAN_PROVIDERS[name] = provider_fn


if COCOINDEX_AVAILABLE:
    LANCE_DB = coco.ContextKey[coco_lancedb.LanceAsyncConnection](  # type: ignore[index]
        "cianfhoghlaim_lance_db"
    )
    EMBEDDER = coco.ContextKey[SentenceTransformerEmbedder](  # type: ignore[index]
        "cianfhoghlaim_embedder",
        detect_change=True,
    )
    RESOLVED_FILE_REGISTRY = coco.ContextKey[dict](  # type: ignore[index]
        "cianfhoghlaim_resolved_file_registry"
    )
else:
    LANCE_DB = None  # type: ignore[assignment]
    EMBEDDER = None  # type: ignore[assignment]
    RESOLVED_FILE_REGISTRY = None  # type: ignore[assignment]


# Canonical env-var defaults.
# Note: the production endpoint `rest://lance-api.cianfhoghlaim.ie`
# is no longer the default — the dev mode default is the local
# lakehouse-lance-namespace service (in the cianfhoghlaim docker
# network). For host-side dagster dev, override with
# `CIANFHOGHLAIM_LANCEDB_URL=http://127.0.0.1:8182` or set
# `LANCEDB_URI=rest://lakehouse-lance-namespace:8182` in `.env.dev.local`.
LANCEDB_URI = _CIANFHOGHLAIM_LANCEDB_URL
EMBED_MODEL = os.getenv("CIANFHOGHLAIM_EMBED_MODEL", "google/embeddinggemma-2")
EMBED_DIM = int(os.getenv("CIANFHOGHLAIM_EMBED_DIM", "768"))
_STRICT_EMBEDDER = os.getenv("CIANFHOGHLAIM_STRICT_EMBEDDER", "") == "1"


if COCOINDEX_AVAILABLE:

    class _CocoEmbeddingGemma2Embedder(SentenceTransformerEmbedder):  # type: ignore[misc]
        """CocoIndex VectorSchemaProvider delegating to ``EmbeddingGemma2Embedder``."""

        def __init__(
            self,
            model_name_or_path: str = EMBED_MODEL,
            *,
            dims: int = EMBED_DIM,
            embedder: EmbeddingGemma2Embedder | None = None,
        ) -> None:
            super().__init__(model_name_or_path=model_name_or_path)
            self._dims = dims
            self._gemma2 = embedder or EmbeddingGemma2Embedder(
                EmbedderConfig(model_id=model_name_or_path, dims=dims)
            )

        def _get_model(self):  # type: ignore[override]
            return self._gemma2._ensure_loaded()

        # CocoIndex 1.4 pattern: the inherited ``embed()`` is
        # ``@coco.fn(memo=True)`` (cached per text) and awaits this batched
        # body, so concurrent ``embed()`` calls are grouped into one model call
        # of up to 64 texts on the GPU runner. A failed batch (e.g. MPS/CUDA
        # OOM) is halved and retried via ``coco.RetryWithSmallerBatch``.
        @coco.fn.as_async(batching=True, runner=coco.GPU, max_batch_size=64)
        def _embed(  # type: ignore[override]
            self,
            texts: list[str],
            prompt_name: str | None = None,
            normalize_embeddings: bool = True,
        ) -> list[Any]:
            import numpy as np

            role = "query" if prompt_name == "SearchQuery" else "document"
            try:
                vecs = self._gemma2.embed_batch(list(texts), role=role)
            except Exception as exc:
                if "out of memory" in str(exc).lower() and len(texts) > 1:
                    raise coco.RetryWithSmallerBatch() from exc
                raise
            loaded = getattr(self._gemma2, "_loaded_model_id", self._model_name_or_path)
            if loaded != self._model_name_or_path:
                if _STRICT_EMBEDDER:
                    raise RuntimeError(
                        f"embedder fell back to {loaded!r} instead of "
                        f"{self._model_name_or_path!r} (CIANFHOGHLAIM_STRICT_EMBEDDER=1)"
                    )
                logger.warning(
                    "embedder_fallback_active",
                    requested=self._model_name_or_path,
                    loaded=loaded,
                )
            return [np.asarray(v, dtype=np.float32) for v in vecs]

        @coco.fn.as_async(runner=coco.GPU, memo=True)
        def dimension(self) -> int:  # type: ignore[override]
            return int(self._gemma2.dims)

        def __coco_memo_key__(self) -> object:
            return ("EmbeddingGemma2Embedder", self._model_name_or_path, self._dims)

    def _build_embedder() -> SentenceTransformerEmbedder:
        if (
            EMBED_MODEL == "google/embeddinggemma-2"
            and _GEMMA2_AVAILABLE
            and EmbeddingGemma2Embedder is not None
        ):
            try:
                return _CocoEmbeddingGemma2Embedder(EMBED_MODEL, dims=EMBED_DIM)
            except ImportError as exc:
                logger.warning("embeddinggemma2_deps_unavailable_falling_back: %s", exc)
        return SentenceTransformerEmbedder(EMBED_MODEL)

    @coco.lifespan
    async def shared_lifespan(builder: coco.EnvironmentBuilder) -> AsyncIterator[None]:  # type: ignore[no-redef]
        """Shared lifespan for all oideachais / cianfhoghlaim v1 CocoIndex Apps."""
        # 1. LanceDB connection (shared).
        conn = await coco_lancedb.connect_async(LANCEDB_URI)  # type: ignore[arg-type]
        builder.provide(LANCE_DB, conn)  # type: ignore[arg-type]

        # 2. Embedder (re-used; detect_change=True so a model swap
        #    auto-re-embeds). Uses EmbeddingGemma2Embedder for google/embeddinggemma-2
        #    with graceful fallback to SentenceTransformerEmbedder.
        builder.provide(  # type: ignore[arg-type]
            EMBEDDER,
            _build_embedder(),
        )

        # 3. Resolved file registry (the in-memory cache used by
        #    `localfs.walk_dir`).
        builder.provide(RESOLVED_FILE_REGISTRY, {})  # type: ignore[arg-type]

        # 4. Registered R2-exempt App-scoped ContextKey providers (FalkorDB graphs, etc.).
        for hook_name, hook_fn in list(_LIFESPAN_PROVIDERS.items()):
            try:
                maybe_awaitable = hook_fn(builder)
                if inspect.isawaitable(maybe_awaitable):
                    await maybe_awaitable
            except Exception as exc:
                logger.warning(
                    "shared_lifespan_provider_hook_failed",
                    hook=hook_name,
                    error=str(exc),
                )

        yield

    # `coco.lifespan` registers the provider but returns the async-generator
    # function unchanged, so it cannot be used with `async with` directly.
    # Apps that delegate to the shared lifespan use this wrapper instead.
    shared_lifespan_ctx = asynccontextmanager(shared_lifespan)
else:  # pragma: no cover
    shared_lifespan = None  # type: ignore[assignment]
    shared_lifespan_ctx = None  # type: ignore[assignment]

# Backwards-compat aliases exported by cocoindex_flows.__init__ and corpus flows
lifespan = shared_lifespan
RESOLVED_REGISTRY = RESOLVED_FILE_REGISTRY


def embed(text: str, *, role: str = "document") -> list[float]:
    """Embed a single text using the canonical `EmbeddingGemma2Embedder` (`768`-d default) with Logfire telemetry."""
    import time as _time

    t0 = _time.perf_counter()
    if _GEMMA2_AVAILABLE and EmbeddingGemma2Embedder is not None and EmbedderConfig is not None:
        resolved_role = "query" if role == "query" else "document"
        vec_out = EmbeddingGemma2Embedder(
            EmbedderConfig(model_id=EMBED_MODEL, dims=EMBED_DIM)
        ).embed(text, role=resolved_role)  # type: ignore[arg-type]
    elif SentenceTransformerEmbedder is not None:
        from sentence_transformers import SentenceTransformer

        vec = SentenceTransformer(EMBED_MODEL).encode([text], normalize_embeddings=True)[0]
        vec_out = vec.tolist() if hasattr(vec, "tolist") else list(vec)
    else:
        vec_out = [0.0] * EMBED_DIM

    latency_ms = round((_time.perf_counter() - t0) * 1000.0, 2)
    try:
        from cianfhoghlaim.observability.logfire_config import log_embedding_call

        log_embedding_call(
            model=EMBED_MODEL,
            text_count=1,
            latency_ms=latency_ms,
            dimensions=len(vec_out),
        )
    except Exception:
        pass
    return vec_out


__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBEDDER",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_URI",
    "LANCE_DB",
    "RESOLVED_FILE_REGISTRY",
    "RESOLVED_REGISTRY",
    "embed",
    "lifespan",
    "register_lifespan_provider",
    "shared_lifespan",
    "shared_lifespan_ctx",
]
