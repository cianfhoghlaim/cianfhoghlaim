"""
Apple Photos Metadata CocoIndex v1 App — the canonical Apple Photos
metadata discovery surface.

Indexes the 12-column metadata rows from the `apple_photos` DuckLake
table (one row per photo, populated by the `apple_photos_source`
dlt source) into the `apple_photos_metadata` LanceDB table.

Privacy gate: when `LEABHARLANN_PHOTOS_INCLUDE_GPS=false` (the
default), the `latitude` and `longitude` columns SHALL be `NULL`
in the source rows; the v1 App preserves that gate.

Source: the `apple_photos` DuckLake table (populated by
`apple_photos_source` in `cianfhoghlaim/dlt/apple_photos/`).

Query helper: `await search_apple_photos(query, bbox=None, date_range=None, limit=10)`.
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
except ImportError as e:
    logger.warning("apple_photos_metadata_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]


# =============================================================================
# Configuration
# =============================================================================


LANCEDB_TABLE = "apple_photos_metadata"
DUCKLAKE_TABLE = "apple_photos_metadata"
DUCKDB_URI = os.getenv("CIANFHOGHLAIM_DUCKDB_URI", ":memory:")
REFRESH_INTERVAL_SECS = 3600  # 1 hour (the Apple Photos source is incremental)


# =============================================================================
# Data model
# =============================================================================


@dataclass
class ApplePhotoMetadataRecord:
    """One row per photo in the apple_photos_metadata table."""

    __coco_memo_type_id__ = "cianfhoghlaim.media.ApplePhotoMetadataRecord/v1"

    photo_id: str  # Apple's UUID (primary key)
    capture_date: str  # ISO 8601
    latitude: float | None  # NULL when LEABHARLANN_PHOTOS_INCLUDE_GPS=false
    longitude: float | None
    camera_model: str
    width: int
    height: int
    file_path: str
    file_hash: str  # SHA-256
    is_screenshot: bool
    is_document_scan: bool
    has_vehicle_hint: bool
    caption: str  # filled by the apple_photos_captioning Dagster asset
    routed_to_paperless_at: str | None  # ISO 8601; NULL = not yet routed
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[misc]


def _read_ducklake_photos(
    table_name: str = DUCKLAKE_TABLE,
    database: str = DUCKDB_URI,
) -> list[dict[str, Any]]:
    """Read photo metadata rows from DuckLake via duckdb."""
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
            "apple_photos_metadata_ducklake_read_failed",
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
    async def index_photo(
        row: dict[str, Any],
        table: lancedb.TableTarget[ApplePhotoMetadataRecord],
    ) -> ApplePhotoMetadataRecord:
        caption = row.get("caption") or ""
        camera_model = row.get("camera_model", "")
        is_document_scan = bool(row.get("is_document_scan", False))
        has_vehicle_hint = bool(row.get("has_vehicle_hint", False))
        text = (
            f"{caption} {camera_model} "
            f"{'document scan' if is_document_scan else ''} "
            f"{'vehicle' if has_vehicle_hint else ''}"
        ).strip()
        embedding = await _embed(text or row["photo_id"])
        record = ApplePhotoMetadataRecord(
            photo_id=row["photo_id"],
            capture_date=str(row.get("capture_date", "")),
            latitude=row.get("latitude"),
            longitude=row.get("longitude"),
            camera_model=camera_model,
            width=int(row.get("width", 0)),
            height=int(row.get("height", 0)),
            file_path=row.get("file_path", ""),
            file_hash=row.get("file_hash", ""),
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
        """Index the apple_photos DuckLake table into apple_photos_metadata."""
        metadata_target = await lancedb.mount_table_target(  # type: ignore[union-attr]
            LANCE_DB,
            LANCEDB_TABLE,
            await lancedb.TableSchema.from_class(  # type: ignore[union-attr]
                ApplePhotoMetadataRecord, primary_key=["photo_id"]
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


# =============================================================================
# Query helpers (the public API)
# =============================================================================


async def search_apple_photos(
    query: str,
    bbox: tuple[float, float, float, float] | None = None,
    date_range: tuple[str, str] | None = None,
    limit: int = 10,
) -> list[ApplePhotoMetadataRecord]:
    """Search the apple_photos_metadata LanceDB table for the top-N matches."""
    if not COCOINDEX_AVAILABLE:
        logger.warning(
            "search_apple_photos: CocoIndex not available; returning empty list"
        )
        return []

    embedder = coco.use_context(EMBEDDER)  # type: ignore[union-attr]
    db = coco.use_context(LANCE_DB)  # type: ignore[union-attr]
    query_embedding = await embedder.embed(query)

    where_clauses: list[str] = []
    if bbox is not None:
        min_lon, min_lat, max_lon, max_lat = bbox
        where_clauses.append(
            f"latitude BETWEEN {min_lat} AND {max_lat} AND "
            f"longitude BETWEEN {min_lon} AND {max_lon}"
        )
    if date_range is not None:
        start_iso, end_iso = date_range
        where_clauses.append(
            f"capture_date BETWEEN '{start_iso}' AND '{end_iso}'"
        )
    where = " AND ".join(where_clauses)

    table = await db.open_table(LANCEDB_TABLE)
    search_q = table.search(query_embedding).limit(limit)
    if where:
        search_q = search_q.where(where)
    rows = await search_q.to_list()
    return [ApplePhotoMetadataRecord(**r) for r in rows]
