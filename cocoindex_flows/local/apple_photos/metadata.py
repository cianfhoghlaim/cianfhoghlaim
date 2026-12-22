"""Apple Photos Metadata CocoIndex 1.4 App."""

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
from ..._shared.cocoindex_query_api import hybrid_search_lance_table
from ..._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("apple_photos_metadata_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]

LANCEDB_TABLE = "apple_photos_metadata"
DUCKLAKE_TABLE = "apple_photos_metadata"
DUCKDB_URI = os.getenv("CIANFHOGHLAIM_DUCKDB_URI", "")
REFRESH_INTERVAL_SECS = 3600


@dataclass
class ApplePhotoMetadataRecord:
    __coco_memo_type_id__ = "cianfhoghlaim.media.ApplePhotoMetadataRecord/v1"

    photo_id: str
    capture_date: str
    latitude: float | None
    longitude: float | None
    camera_model: str
    width: int
    height: int
    file_path: str
    file_hash: str
    is_screenshot: bool
    is_document_scan: bool
    has_vehicle_hint: bool
    caption: str
    routed_to_paperless_at: str | None
    embedding: Annotated[NDArray[Any], EMBEDDER]


def _read_ducklake_photos(
    table_name: str = DUCKLAKE_TABLE,
    database: str = DUCKDB_URI,
) -> list[dict[str, Any]]:
    db_path = database if database and database != ":memory:" else None
    return read_ducklake_rows((table_name, f"cianfhoghlaim.media.{table_name}"), db_path=db_path)


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def index_photo(
        row: dict[str, Any],
        table: lancedb.TableTarget[ApplePhotoMetadataRecord],
    ) -> ApplePhotoMetadataRecord:
        caption = str(row.get("caption") or "")
        camera_model = str(row.get("camera_model", ""))
        is_document_scan = bool(row.get("is_document_scan", False))
        has_vehicle_hint = bool(row.get("has_vehicle_hint", False))
        text = (
            f"{caption} {camera_model} "
            f"{'document scan' if is_document_scan else ''} "
            f"{'vehicle' if has_vehicle_hint else ''}"
        ).strip()
        embedding = await coco.use_context(EMBEDDER).embed(
            text or str(row["photo_id"]),
            prompt_name="Document",
        )
        record = ApplePhotoMetadataRecord(
            photo_id=str(row["photo_id"]),
            capture_date=str(row.get("capture_date", "")),
            latitude=row.get("latitude"),
            longitude=row.get("longitude"),
            camera_model=camera_model,
            width=int(row.get("width", 0) or 0),
            height=int(row.get("height", 0) or 0),
            file_path=str(row.get("file_path", "")),
            file_hash=str(row.get("file_hash", "")),
            is_screenshot=bool(row.get("is_screenshot", False)),
            is_document_scan=is_document_scan,
            has_vehicle_hint=has_vehicle_hint,
            caption=caption,
            routed_to_paperless_at=row.get("routed_to_paperless_at"),
            embedding=embedding,
        )
        table.declare_row(row=record)
        return record

    @coco.fn
    async def _sync_photos(
        table: lancedb.TableTarget[ApplePhotoMetadataRecord],
    ) -> None:
        rows = _read_ducklake_photos()
        items = [(str(r["photo_id"]), r) for r in rows]
        await coco.mount_each(index_photo, items, table)

    @coco.fn
    async def app_main() -> None:
        metadata_target = await lancedb.mount_table_target(
            LANCE_DB,
            LANCEDB_TABLE,
            await lancedb.TableSchema.from_class(
                ApplePhotoMetadataRecord,
                primary_key=["photo_id"],
            ),
        )
        metadata_target.declare_vector_index(column="embedding")
        metadata_target.declare_fts_index(column="caption")
        await coco.mount(
            coco.auto_refresh(
                _sync_photos,
                interval=datetime.timedelta(seconds=REFRESH_INTERVAL_SECS),
            ),
            metadata_target,
        )

    apple_photos_metadata_app = coco.App(
        coco.AppConfig(name="apple_photos_metadata"),
        app_main,
    )
    app = apple_photos_metadata_app
else:
    apple_photos_metadata_app = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]


async def search_apple_photos(
    query: str,
    bbox: tuple[float, float, float, float] | None = None,
    date_range: tuple[str, str] | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Search `apple_photos_metadata` via canonical hybrid vector + BM25 RRF search."""
    where_clauses: list[str] = []
    if bbox is not None:
        min_lon, min_lat, max_lon, max_lat = bbox
        where_clauses.append(
            f"latitude BETWEEN {min_lat} AND {max_lat} AND "
            f"longitude BETWEEN {min_lon} AND {max_lon}"
        )
    if date_range is not None:
        start_iso, end_iso = date_range
        where_clauses.append(f"capture_date BETWEEN '{start_iso}' AND '{end_iso}'")
    where = " AND ".join(where_clauses) or None
    return [
        r
        for r in hybrid_search_lance_table(LANCEDB_TABLE, query, top_k=limit, where=where)
        if "error" not in r
    ]


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DUCKDB_URI",
    "DUCKLAKE_TABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "REFRESH_INTERVAL_SECS",
    "ApplePhotoMetadataRecord",
    "app",
    "apple_photos_metadata_app",
    "search_apple_photos",
    "shared_lifespan",
]
