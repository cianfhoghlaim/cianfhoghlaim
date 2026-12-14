"""
Apple Photos OCR Chunks CocoIndex v1 App — the canonical OCR text
discovery surface for Apple Photos.

Indexes the OCR'd text chunks from document scans + license plate
reads (populated by the `apple_photos_document_scan_route` and
`apple_photos_vehicle_route` Dagster assets) into the
`apple_photos_chunks` LanceDB table.

Each row corresponds to one OCR chunk from one photo. The OCR
engine is `paddleocr` (for license plates), `dots-ocr` (for
VLM classification), or `docling-serve` (for full document
OCR).

Source: the `apple_photos_ocr_chunks` DuckLake table (populated by
the 2 routing Dagster assets). IdGenerator() for stable IDs
across re-runs.
"""
from __future__ import annotations

import datetime
import os
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,  # noqa: F401
    EMBED_MODEL,  # noqa: F401
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,  # noqa: F401
    shared_lifespan,  # noqa: F401
)

logger = structlog.get_logger(__name__)

# CocoIndex is optional — degrade gracefully if not installed.
try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
except ImportError as e:
    logger.warning("apple_photos_chunks_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]


# =============================================================================
# Configuration
# =============================================================================


LANCEDB_TABLE = "apple_photos_chunks"
DUCKLAKE_TABLE = "apple_photos_ocr_chunks"
DUCKDB_URI = os.getenv("CIANFHOGHLAIM_DUCKDB_URI", ":memory:")
REFRESH_INTERVAL_SECS = 3600  # 1 hour


# =============================================================================
# Data model
# =============================================================================


@dataclass
class ApplePhotoChunkRecord:
    """One row per OCR chunk from one photo."""

    __coco_memo_type_id__ = "cianfhoghlaim.media.ApplePhotoChunkRecord/v1"

    id: str
    photo_id: str  # FK to apple_photos_metadata
    chunk_index: int
    text: str
    ocr_engine: str  # "paddleocr" | "dots-ocr" | "docling-serve"
    confidence: float  # 0-1
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[misc]


def _read_ducklake_chunks(
    table_name: str = DUCKLAKE_TABLE,
    database: str = DUCKDB_URI,
) -> list[dict[str, Any]]:
    """Read OCR chunk rows from DuckLake via duckdb."""
    import duckdb

    try:
        con = duckdb.connect(database, read_only=database != ":memory:")
        try:
            cur = con.execute(f"SELECT * FROM {table_name}")
            cols = [desc[0] for desc in cur.description]
            return [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]
        finally:
            con.close()
    except Exception as e:
        logger.warning(
            "apple_photos_chunks_ducklake_read_failed",
            table=table_name,
            database=database,
            error=str(e),
        )
        return []


# =============================================================================
# CocoIndex v1 App
# =============================================================================


if COCOINDEX_AVAILABLE:

    async def _embed(text: str) -> Any:
        embedder = coco.use_context(EMBEDDER)  # type: ignore[union-attr]
        return await embedder.embed(text)

    @coco.fn(memo=True)
    async def index_chunk(
        row: dict[str, Any],
        table: lancedb.TableTarget[ApplePhotoChunkRecord],
    ) -> ApplePhotoChunkRecord:
        id_gen = IdGenerator()  # type: ignore[misc]
        text = row.get("text", "")
        chunk_idx = int(row.get("chunk_index", 0))
        chunk_id = str(
            await id_gen.next_id(f"{row['photo_id']}::{chunk_idx}::{text[:50]}")
        )
        embedding = await _embed(text)
        record = ApplePhotoChunkRecord(
            id=chunk_id,
            photo_id=row["photo_id"],
            chunk_index=chunk_idx,
            text=text,
            ocr_engine=row.get("ocr_engine", "docling-serve"),
            confidence=float(row.get("confidence", 0.0)),
            embedding=embedding,
        )
        table.declare_row(row=record)
        return record

    @coco.fn
    async def _sync_chunks(
        table: lancedb.TableTarget[ApplePhotoChunkRecord],
    ) -> None:
        rows = _read_ducklake_chunks()
        items = [
            (f"{r['photo_id']}::{r.get('chunk_index', idx)}", r)
            for idx, r in enumerate(rows)
        ]
        await coco.mount_each(index_chunk, items, table)

    @coco.fn
    async def app_main() -> None:
        """Index the apple_photos_ocr_chunks DuckLake table into apple_photos_chunks."""
        chunks_target = await lancedb.mount_table_target(  # type: ignore[union-attr]
            LANCE_DB,
            LANCEDB_TABLE,
            await lancedb.TableSchema.from_class(  # type: ignore[union-attr]
                ApplePhotoChunkRecord, primary_key=["id"]
            ),
        )
        chunks_target.declare_vector_index(column="embedding")
        chunks_target.declare_fts_index(column="text")
        await coco.mount(
            coco.auto_refresh(
                _sync_chunks,
                interval=datetime.timedelta(seconds=REFRESH_INTERVAL_SECS),
            ),
            chunks_target,
        )

    apple_photos_chunks_app = coco.App(
        coco.AppConfig(name="apple_photos_chunks"),
        app_main,
    )
    app = apple_photos_chunks_app
else:
    apple_photos_chunks_app = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]
