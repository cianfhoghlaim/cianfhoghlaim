"""Apple Photos OCR Chunks CocoIndex 1.4 App."""

from __future__ import annotations

import datetime
import os
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from ..._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    shared_lifespan,
)
from ..._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("apple_photos_chunks_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]

LANCEDB_TABLE = "apple_photos_chunks"
DUCKLAKE_TABLE = "apple_photos_ocr_chunks"
DUCKDB_URI = os.getenv("CIANFHOGHLAIM_DUCKDB_URI", "")
REFRESH_INTERVAL_SECS = 3600


@dataclass
class ApplePhotoChunkRecord:
    __coco_memo_type_id__ = "cianfhoghlaim.media.ApplePhotoChunkRecord/v1"

    id: str
    photo_id: str
    chunk_index: int
    text: str
    ocr_engine: str
    confidence: float
    embedding: Annotated[NDArray[Any], EMBEDDER]


def _read_ducklake_chunks(
    table_name: str = DUCKLAKE_TABLE,
    database: str = DUCKDB_URI,
) -> list[dict[str, Any]]:
    db_path = database if database and database != ":memory:" else None
    return read_ducklake_rows((table_name, f"cianfhoghlaim.media.{table_name}"), db_path=db_path)


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def index_chunk(
        row: dict[str, Any],
        table: lancedb.TableTarget[ApplePhotoChunkRecord],
    ) -> ApplePhotoChunkRecord:
        id_gen = IdGenerator()  # type: ignore[misc]
        text = str(row.get("text", ""))
        chunk_idx = int(row.get("chunk_index", 0) or 0)
        chunk_id = str(await id_gen.next_id(f"{row['photo_id']}::{chunk_idx}::{text[:50]}"))
        embedding = await coco.use_context(EMBEDDER).embed(text, prompt_name="Document")
        record = ApplePhotoChunkRecord(
            id=chunk_id,
            photo_id=str(row["photo_id"]),
            chunk_index=chunk_idx,
            text=text,
            ocr_engine=str(row.get("ocr_engine", "docling-serve")),
            confidence=float(row.get("confidence", 0.0) or 0.0),
            embedding=embedding,
        )
        table.declare_row(row=record)
        return record

    @coco.fn
    async def _sync_chunks(
        table: lancedb.TableTarget[ApplePhotoChunkRecord],
    ) -> None:
        rows = _read_ducklake_chunks()
        items = [(f"{r['photo_id']}::{r.get('chunk_index', idx)}", r) for idx, r in enumerate(rows)]
        await coco.mount_each(index_chunk, items, table)

    @coco.fn
    async def app_main() -> None:
        chunks_target = await lancedb.mount_table_target(
            LANCE_DB,
            LANCEDB_TABLE,
            await lancedb.TableSchema.from_class(
                ApplePhotoChunkRecord,
                primary_key=["id"],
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

__all__ = [
    "COCOINDEX_AVAILABLE",
    "DUCKDB_URI",
    "DUCKLAKE_TABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "REFRESH_INTERVAL_SECS",
    "ApplePhotoChunkRecord",
    "app",
    "apple_photos_chunks_app",
    "shared_lifespan",
]
