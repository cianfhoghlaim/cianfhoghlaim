"""
Apple Photos Geospatial CocoIndex v1 App — emits 2 GeoParquet files
for QGIS / marimo visualisation.

NOT a LanceDB App — this is the 18th v1 App in the
`cianfhoghlaim-cocoindex-v1-migration` spec's `GEOSPATIAL_APP_REGISTRY`
(separate from the 17 LanceDB-output Apps).

Outputs:
- `leabharlann/photos/_derived/all_photos.geo.parquet` — every
  photo with EXIF GPS (POINT Z, EPSG:4326)
- `leabharlann/photos/_derived/vehicles.geo.parquet` — every
  vehicle observation with GPS (POINT Z, EPSG:4326)

Privacy gate: both files SHALL be emitted only when
`LEABHARLANN_PHOTOS_INCLUDE_GPS=true` (defaults to false).
"""
from __future__ import annotations

import datetime
import os
import pathlib
import struct
from dataclasses import asdict, dataclass
from typing import Annotated, Any

import structlog

from .._shared._lifespan import COCOINDEX_AVAILABLE, shared_lifespan  # noqa: F401

logger = structlog.get_logger(__name__)

# CocoIndex is optional — degrade gracefully if not installed.
try:
    import cocoindex as coco  # type: ignore[import-not-found]
except ImportError as e:
    logger.warning("apple_photos_geospatial_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]


# =============================================================================
# Configuration
# =============================================================================


# Default output directory: leabharlann/photos/_derived/
DEFAULT_OUTPUT_DIR = pathlib.Path(
    os.getenv(
        "APPLE_PHOTOS_GEOPARQUET_DIR",
        str(pathlib.Path(__file__).resolve().parents[2] / "leabharlann" / "photos" / "_derived"),
    )
)

ALL_PHOTOS_PARQUET = "all_photos.geo.parquet"
VEHICLES_PARQUET = "vehicles.geo.parquet"
DUCKDB_URI = os.getenv("CIANFHOGHLAIM_DUCKDB_URI", ":memory:")
REFRESH_INTERVAL_SECS = int(os.getenv("APPLE_PHOTOS_GEO_REFRESH_SECS", "43200"))  # 12h

# Privacy gate
PRIVACY_GATE = os.getenv("LEABHARLANN_PHOTOS_INCLUDE_GPS", "false").lower() == "true"


# =============================================================================
# Data models
# =============================================================================


@dataclass
class ApplePhotoGeoRecord:
    """One row per photo (POINT Z, EPSG:4326)."""

    __coco_memo_type_id__ = "cianfhoghlaim.media.ApplePhotoGeoRecord/v1"

    photo_id: str
    capture_date: str
    latitude: float
    longitude: float
    camera_model: str
    is_document_scan: bool
    has_vehicle_hint: bool
    caption: str
    geometry: Annotated[bytes, "POINT Z (WKB)"]


@dataclass
class VehicleObservationGeoRecord:
    """One row per vehicle observation (POINT Z, EPSG:4326)."""

    __coco_memo_type_id__ = "cianfhoghlaim.media.VehicleObservationGeoRecord/v1"

    observation_id: str
    photo_id: str
    plate_text: str
    vehicle_make: str
    vehicle_model: str
    vehicle_colour: str
    latitude: float
    longitude: float
    capture_date: str
    velocity_estimate_mps: float | None
    geometry: Annotated[bytes, "POINT Z (WKB)"]


def _point_z_wkb(lon: float, lat: float, z: float = 0.0) -> bytes:
    """Encode an EPSG:4326 POINT Z in little-endian ISO WKB."""
    return struct.pack("<BIddd", 1, 1001, float(lon), float(lat), float(z))


def _read_ducklake_geo_rows(
    table_name: str,
    database: str = DUCKDB_URI,
) -> list[dict[str, Any]]:
    """Read GPS-tagged rows from DuckLake via duckdb."""
    import duckdb

    try:
        con = duckdb.connect(database, read_only=database != ":memory:")
        try:
            cur = con.execute(
                f"SELECT * FROM {table_name} "
                "WHERE latitude IS NOT NULL AND longitude IS NOT NULL"
            )
            cols = [desc[0] for desc in cur.description]
            return [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]
        finally:
            con.close()
    except Exception as e:
        logger.warning(
            "apple_photos_geo_ducklake_read_failed",
            table=table_name,
            database=database,
            error=str(e),
        )
        return []


def _write_geoparquet(records: list[Any], output_path: pathlib.Path) -> None:
    """Write geo records with WKB geometry to a Parquet file."""
    if not records:
        return
    import pyarrow as pa
    import pyarrow.parquet as pq

    output_path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist([asdict(r) for r in records])
    pq.write_table(table, output_path)


# =============================================================================
# CocoIndex v1 App
# =============================================================================


if COCOINDEX_AVAILABLE and PRIVACY_GATE:

    @coco.fn(memo=True)
    async def photo_to_geo(row: dict[str, Any]) -> ApplePhotoGeoRecord:
        lat = float(row["latitude"])
        lon = float(row["longitude"])
        return ApplePhotoGeoRecord(
            photo_id=row["photo_id"],
            capture_date=str(row.get("capture_date", "")),
            latitude=lat,
            longitude=lon,
            camera_model=row.get("camera_model", ""),
            is_document_scan=bool(row.get("is_document_scan", False)),
            has_vehicle_hint=bool(row.get("has_vehicle_hint", False)),
            caption=row.get("caption") or "",
            geometry=_point_z_wkb(lon, lat),
        )

    @coco.fn(memo=True)
    async def vehicle_to_geo(row: dict[str, Any]) -> VehicleObservationGeoRecord:
        lat = float(row["latitude"])
        lon = float(row["longitude"])
        return VehicleObservationGeoRecord(
            observation_id=row["observation_id"],
            photo_id=row["photo_id"],
            plate_text=row.get("plate_text", ""),
            vehicle_make=row.get("vehicle_make", ""),
            vehicle_model=row.get("vehicle_model", ""),
            vehicle_colour=row.get("vehicle_colour", ""),
            latitude=lat,
            longitude=lon,
            capture_date=str(row.get("capture_date", "")),
            velocity_estimate_mps=row.get("velocity_estimate_mps"),
            geometry=_point_z_wkb(lon, lat),
        )

    @coco.fn
    async def _sync_geoparquet(output_dir: pathlib.Path) -> None:
        with coco.stats_group("apple_photos_geospatial_photos"):
            photo_rows = _read_ducklake_geo_rows("apple_photos_geospatial")
            photo_records = [await photo_to_geo(r) for r in photo_rows]
            _write_geoparquet(photo_records, output_dir / ALL_PHOTOS_PARQUET)

        with coco.stats_group("apple_photos_geospatial_vehicles"):
            vehicle_rows = _read_ducklake_geo_rows("vehicle_observations")
            vehicle_records = [await vehicle_to_geo(r) for r in vehicle_rows]
            _write_geoparquet(vehicle_records, output_dir / VEHICLES_PARQUET)

    @coco.fn
    async def app_main(output_dir: pathlib.Path = DEFAULT_OUTPUT_DIR) -> None:
        """Emit the 2 GeoParquet files on a periodic refresh schedule."""
        await coco.mount(
            coco.auto_refresh(
                _sync_geoparquet,
                interval=datetime.timedelta(seconds=REFRESH_INTERVAL_SECS),
            ),
            output_dir,
        )

    apple_photos_geospatial_app = coco.App(
        coco.AppConfig(name="ApplePhotosGeospatial"),
        app_main,
        output_dir=DEFAULT_OUTPUT_DIR,
    )
    app = apple_photos_geospatial_app
else:
    apple_photos_geospatial_app = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]
    if not COCOINDEX_AVAILABLE:
        logger.warning(
            "apple_photos_geospatial: CocoIndex not available; skipping"
        )
    if not PRIVACY_GATE:
        logger.warning(
            "apple_photos_geospatial: LEABHARLANN_PHOTOS_INCLUDE_GPS=false; "
            "GeoParquet output is gated (set to true to enable)"
        )
