"""Bi-Temporal Stock, Software-Update Docs & Captive UX CocoIndex 1.4 App (`PlatformUxTemporalGraphIndex`).

Indexes dated stock/ARPU filing pressures, euphemistic software-update documentation claims,
captive UX dark-pattern changes, and UK/ROI/EU regulatory & open-source defensive countermeasures
(`dlt_sources.platform_ux_temporal_graph`) into the `platform_ux_temporal_chunks` LanceDB table
with `google/embeddinggemma-2` (768-d) vector + BM25 FTS indexes for hybrid RRF recall.

R1-R4 + R6 conformant:
- Imports `shared_lifespan`, `EMBEDDER`, `LANCE_DB` from `_shared._lifespan` (R1)
- Zero unapproved `ContextKey` declarations (R2)
- Module-scope `app = coco.App(...)` (R3)
- `@coco.fn(memo=True)` processor with stable `__coco_memo_type_id__`, `coco.timeout`,
  and `coco.stats_group("platform_ux_temporal_graph")` (R4)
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
    shared_lifespan,  # noqa: F401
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

LANCEDB_TABLE = "platform_ux_temporal_chunks"
REFRESH_INTERVAL_SECS = int(os.getenv("PLATFORM_UX_TEMPORAL_REFRESH_SECS", "3600"))
DEFAULT_DUCKDB_PATH = Path(
    os.getenv(
        "PLATFORM_UX_TEMPORAL_DUCKDB_PATH",
        str(Path(__file__).resolve().parents[2] / "stedding" / "ducklake" / "platform_ux_temporal_lakehouse.duckdb"),
    )
)


@dataclass
class PlatformUxTemporalChunk:
    """One embedded bi-temporal stock, update-doc, captive-UX, or regulatory-defence record."""

    __coco_memo_type_id__ = "cianfhoghlaim.local.PlatformUxTemporalChunk/v1"

    chunk_id: str
    node_type: str
    platform_slug: str
    valid_from: str
    valid_until: str
    title: str
    source_url: str
    chunk_text: str
    embedding: Annotated[NDArray[np.float32], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[valid-type]


def _load_temporal_nodes_sync(duckdb_path: str) -> dict[str, dict[str, Any]]:
    explicit = Path(duckdb_path) if duckdb_path and Path(duckdb_path).exists() else None
    rows = read_ducklake_rows(
        (
            "platform_ux_temporal_graph.temporal_graph_nodes",
            "cianfhoghlaim.platform_ux_temporal_graph.temporal_graph_nodes",
        ),
        duckdb_path=explicit,
    )
    out: dict[str, dict[str, Any]] = {}
    if rows:
        for row in rows:
            nid = str(row.get("node_id") or "")
            if nid:
                out[nid] = row
        return out

    from dlt_sources.platform_ux_temporal_graph import build_bitemporal_graph_records

    nodes, _ = build_bitemporal_graph_records()
    for node in nodes:
        out[node["node_id"]] = node
    return out


if COCOINDEX_AVAILABLE and coco is not None:

    @coco.fn(memo=True)
    async def process_temporal_node(
        row: dict[str, Any],
        table: lancedb.TableTarget[PlatformUxTemporalChunk],  # type: ignore[valid-type]
    ) -> None:
        node_id = str(row.get("node_id") or "")
        node_type = str(row.get("node_type") or "")
        platform_slug = str(row.get("platform_slug") or "")
        label = str(row.get("label") or "")
        valid_from = str(row.get("valid_from") or "")
        valid_until = str(row.get("valid_until") or "present")
        source_url = str(row.get("source_url") or "")
        attrs = str(row.get("attributes_json") or "").strip()
        if not node_id or not (label or attrs):
            return

        body = f"[{node_type} | {platform_slug} | {valid_from}..{valid_until}] {label}\n{attrs}".strip()
        step = 1200
        pieces = [body[i : i + 1400] for i in range(0, len(body), step)] or [body]
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]

        for idx, piece in enumerate(pieces):
            with coco.timeout(datetime.timedelta(seconds=45)):
                vec = await embedder.embed(piece)
            table.declare_row(
                row=PlatformUxTemporalChunk(
                    chunk_id=f"{node_id}::chunk_{idx:04d}",
                    node_type=node_type,
                    platform_slug=platform_slug,
                    valid_from=valid_from,
                    valid_until=valid_until,
                    title=label,
                    source_url=source_url,
                    chunk_text=piece,
                    embedding=vec,
                )
            )

    @coco.fn
    async def _poll_temporal_nodes(
        duckdb_path: str,
        table: lancedb.TableTarget[PlatformUxTemporalChunk],  # type: ignore[valid-type]
    ) -> None:
        items = await asyncio.to_thread(_load_temporal_nodes_sync, duckdb_path)
        with coco.stats_group("platform_ux_temporal_graph"):
            await coco.mount_each(process_temporal_node, items.items(), table)

    @coco.fn
    async def platform_ux_temporal_app_main(duckdb_path: str) -> None:
        table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                PlatformUxTemporalChunk,
                primary_key=["chunk_id"],
            ),
        )
        table.declare_vector_index(column="embedding")
        table.declare_fts_index(column="chunk_text")

        refresher = coco.auto_refresh(
            _poll_temporal_nodes,
            interval=datetime.timedelta(seconds=REFRESH_INTERVAL_SECS),
        )
        await coco.mount(refresher, duckdb_path, table)

    app = coco.App(
        coco.AppConfig(name="PlatformUxTemporalGraphIndex"),
        platform_ux_temporal_app_main,
        duckdb_path=str(DEFAULT_DUCKDB_PATH),
    )
else:  # pragma: no cover
    app = None  # type: ignore[assignment]


async def search_platform_ux_temporal_graph(
    query: str,
    *,
    platform_slug: str | None = None,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Hybrid RRF search over embedded bi-temporal stock, update-doc, and captive-UX chunks."""
    hits = await async_hybrid_search_lance_table(
        LANCEDB_TABLE,
        query,
        limit=limit * 2 if platform_slug else limit,
        text_column="chunk_text",
    )
    if platform_slug:
        hits = [h for h in hits if platform_slug in str(h.get("platform_slug", ""))]
    return hits[:limit]


__all__ = [
    "DEFAULT_DUCKDB_PATH",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "PlatformUxTemporalChunk",
    "app",
    "search_platform_ux_temporal_graph",
]
