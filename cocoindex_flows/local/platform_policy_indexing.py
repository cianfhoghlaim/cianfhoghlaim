"""7-Platform Official Policy CocoIndex 1.4 App (`PlatformPolicyIndex`).

Indexes official public policy documents (`dlt_sources.platform_policies`) and the
canonical handbook (`docs/PLATFORM-POLICIES-AND-RADICALISATION-CASE-STUDIES.md`)
into the `platform_policy_chunks` LanceDB table with `google/embeddinggemma-2`
(768-d) vector + BM25 FTS indexes for hybrid RRF recall.

R1-R4 + R6 conformant:
- Imports `shared_lifespan`, `EMBEDDER`, `LANCE_DB` from `_shared._lifespan` (R1)
- Zero unapproved `ContextKey` declarations (R2)
- Module-scope `app = coco.App(...)` (R3)
- `@coco.fn(memo=True)` processor with stable `__coco_memo_type_id__`, `coco.timeout`,
  and `coco.stats_group("platform_policies")` (R4)
- Zero deprecated CocoIndex APIs (R6)
"""

from __future__ import annotations

import asyncio
import datetime
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import numpy as np
import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    shared_lifespan,  # noqa: F401 — registers canonical lifespan
)
from .._shared.cocoindex_query_api import async_hybrid_search_lance_table
from .._shared.ducklake_source import read_ducklake_rows

if COCOINDEX_AVAILABLE:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
else:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]

logger = structlog.get_logger(__name__)

LANCEDB_TABLE = "platform_policy_chunks"
REFRESH_INTERVAL_SECS = int(os.getenv("PLATFORM_POLICY_REFRESH_SECS", "3600"))
DEFAULT_DUCKDB_PATH = Path(
    os.getenv(
        "PLATFORM_POLICY_DUCKDB_PATH",
        str(Path(__file__).resolve().parents[2] / "stedding" / "ducklake" / "platform_official_policies.duckdb"),
    )
)


@dataclass
class PlatformPolicyChunk:
    """One embedded official policy section across Discord, Meta, Instagram, Telegram, Signal, WhatsApp, or iMessage."""

    __coco_memo_type_id__ = "cianfhoghlaim.local.PlatformPolicyChunk/v1"

    chunk_id: str
    platform_id: str
    policy_category: str
    title: str
    source_url: str
    chunk_text: str
    embedding: Annotated[NDArray[np.float32], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[valid-type]


def _load_policy_rows_sync(duckdb_path: str) -> dict[str, dict[str, Any]]:
    explicit = Path(duckdb_path) if duckdb_path and Path(duckdb_path).exists() else None
    rows = read_ducklake_rows(
        (
            "platform_official_policies.platform_policy_documents",
            "cianfhoghlaim.platform_official_policies.platform_policy_documents",
        ),
        duckdb_path=explicit,
    )
    out: dict[str, dict[str, Any]] = {}
    if rows:
        for row in rows:
            did = str(row.get("doc_id") or "")
            if did:
                out[did] = row
        return out

    # Offline fallback directly from the verified baseline endpoints if DuckDB table not yet materialised
    from dlt_sources.platform_policies import OFFICIAL_PLATFORM_POLICY_ENDPOINTS

    for ep in OFFICIAL_PLATFORM_POLICY_ENDPOINTS:
        out[ep.doc_id] = {
            "doc_id": ep.doc_id,
            "platform_id": ep.platform_id,
            "policy_category": ep.policy_category,
            "title": ep.title,
            "url": ep.url,
            "content_text": f"{ep.title}\n{ep.eu_controller}\n{ep.baseline_summary}",
        }
    return out


if COCOINDEX_AVAILABLE and coco is not None:

    @coco.fn(memo=True)
    async def process_policy_doc(
        row: dict[str, Any],
        table: lancedb.TableTarget[PlatformPolicyChunk],  # type: ignore[valid-type]
    ) -> None:
        doc_id = str(row.get("doc_id") or "")
        title = str(row.get("title") or "")
        platform_id = str(row.get("platform_id") or "")
        category = str(row.get("policy_category") or "")
        url = str(row.get("url") or "")
        body = str(row.get("content_text") or "").strip()
        if not doc_id or not body:
            return

        # Deterministic 1400-char chunks with 200-char overlap
        step = 1200
        pieces = [body[i : i + 1400] for i in range(0, len(body), step)] or [body]
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]

        for idx, piece in enumerate(pieces):
            text = f"[{platform_id} | {category}] {title}\n{piece}".strip()
            with coco.timeout(datetime.timedelta(seconds=45)):
                vec = await embedder.embed(text)
            table.declare_row(
                row=PlatformPolicyChunk(
                    chunk_id=f"{doc_id}::chunk_{idx:04d}",
                    platform_id=platform_id,
                    policy_category=category,
                    title=title,
                    source_url=url,
                    chunk_text=text,
                    embedding=vec,
                )
            )

    @coco.fn
    async def _poll_policy_docs(
        duckdb_path: str,
        table: lancedb.TableTarget[PlatformPolicyChunk],  # type: ignore[valid-type]
    ) -> None:
        items = await asyncio.to_thread(_load_policy_rows_sync, duckdb_path)
        with coco.stats_group("platform_policies"):
            await coco.mount_each(process_policy_doc, items.items(), table)

    @coco.fn
    async def platform_policy_app_main(duckdb_path: str) -> None:
        table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                PlatformPolicyChunk,
                primary_key=["chunk_id"],
            ),
        )
        table.declare_vector_index(column="embedding")
        table.declare_fts_index(column="chunk_text")

        refresher = coco.auto_refresh(
            _poll_policy_docs,
            interval=datetime.timedelta(seconds=REFRESH_INTERVAL_SECS),
        )
        await coco.mount(refresher, duckdb_path, table)

    app = coco.App(
        coco.AppConfig(name="PlatformPolicyIndex"),
        platform_policy_app_main,
        duckdb_path=str(DEFAULT_DUCKDB_PATH),
    )
else:  # pragma: no cover
    app = None  # type: ignore[assignment]


async def search_platform_policies(
    query: str,
    *,
    platform_id: str | None = None,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Hybrid RRF search over embedded 7-platform official policy chunks."""
    hits = await async_hybrid_search_lance_table(
        LANCEDB_TABLE,
        query,
        limit=limit * 2 if platform_id else limit,
        text_column="chunk_text",
    )
    if platform_id:
        hits = [h for h in hits if str(h.get("platform_id")) == platform_id]
    return hits[:limit]


__all__ = [
    "DEFAULT_DUCKDB_PATH",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "PlatformPolicyChunk",
    "app",
    "search_platform_policies",
]
