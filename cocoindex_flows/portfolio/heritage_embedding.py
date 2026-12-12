"""Heritage + Hidden Heritages — CocoIndex v1 App.

Embeds heritage sites + hidden heritages records into LanceDB via the shared
``EMBEDDER``.

LanceDB table: ``cianfhoghlaim.language.heritage_chunks``.
Reads from:
- ``cianfhoghlaim.celtic.heritage.sites``
- ``cianfhoghlaim.celtic.heritage.hidden_sites``
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    coco,
    coco_lancedb,
    shared_lifespan,
)

logger = structlog.get_logger(__name__)

TABLE_NAME = "cianfhoghlaim.language.heritage_chunks"

HERITAGE_DUCKLAKE_TABLES = {
    "sites": "cianfhoghlaim.celtic.heritage.sites",
    "hidden_sites": "cianfhoghlaim.celtic.heritage.hidden_sites",
}


def _read_ducklake_table(table: str) -> list[dict[str, Any]]:
    try:
        import duckdb  # type: ignore[import-not-found]
    except ImportError:
        return []
    db_path = os.environ.get("DUCKDB_PATH", "/tmp/cianfhoghlaim.duckdb")
    if not os.path.exists(db_path):
        return []
    try:
        con = duckdb.connect(db_path, read_only=True)
        rows = con.execute(f"SELECT * FROM {table}").fetchall()
        columns = [d[0] for d in con.description]
        return [dict(zip(columns, r, strict=False)) for r in rows]
    except Exception:
        return []


@dataclass
class HeritageChunk:
    """One chunked + embedded heritage site record."""

    chunk_id: str
    site_id: str
    site_name: str
    site_name_ga: str
    site_type: str  # "monument" | "castle" | "ringfort" | "church" | "hidden"
    county: str
    latitude: float
    longitude: float
    description: str
    embedding: Annotated[NDArray, EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_heritage_site(
        row: dict[str, Any],
        is_hidden: bool = False,
        target: Any | None = None,
    ) -> HeritageChunk | None:
        if not row:
            return None
        site_id = str(row.get("site_id", ""))
        site_name = str(row.get("site_name", ""))
        site_name_ga = str(row.get("site_name_ga", ""))
        description = str(row.get("description", ""))
        embedder = coco.use_context(EMBEDDER)
        text = f"{site_name} / {site_name_ga} — {description}".strip(" /—")
        vector = await embedder.embed(text, prompt_name="Document")
        chunk = HeritageChunk(
            chunk_id=f"heritage:{site_id}",
            site_id=site_id,
            site_name=site_name,
            site_name_ga=site_name_ga,
            site_type="hidden" if is_hidden else str(row.get("site_type", "monument")),
            county=str(row.get("county", "")),
            latitude=float(row.get("latitude", 0.0)),
            longitude=float(row.get("longitude", 0.0)),
            description=description,
            embedding=vector,
        )
        if target is not None:
            target.declare_row(row=chunk)
        return chunk

    @coco.fn
    async def app_main() -> None:
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=TABLE_NAME,
            table_schema=await coco_lancedb.TableSchema.from_class(
                HeritageChunk, primary_key=["chunk_id"]
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="description")
        for row in _read_ducklake_table(HERITAGE_DUCKLAKE_TABLES["sites"]):
            await process_heritage_site(row, is_hidden=False, target=target)
        for row in _read_ducklake_table(HERITAGE_DUCKLAKE_TABLES["hidden_sites"]):
            await process_heritage_site(row, is_hidden=True, target=target)

    app = coco.App(
        coco.AppConfig(name="HeritageEmbeddingApp"),
        app_main,
    )
    HeritageEmbeddingApp = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    HeritageEmbeddingApp = None  # type: ignore[assignment]


async def mount_heritage_chunks_table() -> Any:
    if not COCOINDEX_AVAILABLE:
        return None
    target = await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            HeritageChunk, primary_key=["chunk_id"]
        ),
    )
    logger.info("heritage_chunks_mounted", table=TABLE_NAME, dim=EMBED_DIM)
    return target


__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "HERITAGE_DUCKLAKE_TABLES",
    "TABLE_NAME",
    "HeritageChunk",
    "HeritageEmbeddingApp",
    "app",
    "mount_heritage_chunks_table",
    "process_heritage_site",
    "shared_lifespan",
]
