"""Apple Photos Geospatial CocoIndex 1.4 App — privacy-gated GeoParquet writer.

IMPORTANT: Never writes inside read-only `/Users/cianmacandeisigh/dev/leabharlann`.
Default output directory lives under `stedding/lakehouse/photos/_derived/` and is
strictly gated on `LEABHARLANN_PHOTOS_INCLUDE_GPS=true`.
"""

from __future__ import annotations

import datetime
import os
import pathlib
import struct
from dataclasses import asdict, dataclass
from typing import Annotated, Any

import structlog

from ..._shared._lifespan import COCOINDEX_AVAILABLE, shared_lifespan
from ..._shared.ducklake_source import read_ducklake_rows, resolve_stedding_dir

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("apple_photos_geospatial_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]

DEFAULT_OUTPUT_DIR = pathlib.Path(
    os.getenv(
        "APPLE_PHOTOS_GEOPARQUET_DIR",
        str(resolve_stedding_dir() / "lakehouse" / "photos" / "_derived"),
    )
)

ALL_PHOTOS_PARQUET = "all_photos.geo.parquet"
VEHICLES_PARQUET = "vehicles.geo.parquet"
DUCKDB_URI = os.getenv("CIANFHOGHLAIM_DUCKDB_URI", "")
REFRESH_INTERVAL_SECS = int(os.getenv("APPLE_PHOTOS_GEO_REFRESH_SECS", "43200"))
PRIVACY_GATE = os.getenv("LEABHARLANN_PHOTOS_INCLUDE_GPS", "false").lower() == "true"


@dataclass
class ApplePhotoGeoRecord:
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
    return struct.pack("<BIddd", 1, 1001, float(lon), float(lat), float(z))


def _read_ducklake_geo_rows(table_name: str, database: str = DUCKDB_URI) -> list[dict[str, Any]]:
    db_path = database if database and database != ":memory:" else None
    return read_ducklake_rows(
        table_name,
        db_path=db_path,
        where_sql="latitude IS NOT NULL AND longitude IS NOT NULL",
    )


def _write_geoparquet(records: list[Any], output_path: pathlib.Path) -> None:
    if not records or not PRIVACY_GATE:
        return
    import pyarrow as pa
    import pyarrow.parquet as pq

    output_path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist([asdict(r) for r in records])
    pq.write_table(table, output_path)


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def photo_to_geo(row: dict[str, Any]) -> ApplePhotoGeoRecord:
        lat = float(row["latitude"])
        lon = float(row["longitude"])
        return ApplePhotoGeoRecord(
            photo_id=str(row["photo_id"]),
            capture_date=str(row.get("capture_date", "")),
            latitude=lat,
            longitude=lon,
            camera_model=str(row.get("camera_model", "")),
            is_document_scan=bool(row.get("is_document_scan", False)),
            has_vehicle_hint=bool(row.get("has_vehicle_hint", False)),
            caption=str(row.get("caption") or ""),
            geometry=_point_z_wkb(lon, lat),
        )

    @coco.fn(memo=True)
    async def vehicle_to_geo(row: dict[str, Any]) -> VehicleObservationGeoRecord:
        lat = float(row["latitude"])
        lon = float(row["longitude"])
        return VehicleObservationGeoRecord(
            observation_id=str(row["observation_id"]),
            photo_id=str(row["photo_id"]),
            plate_text=str(row.get("plate_text", "")),
            vehicle_make=str(row.get("vehicle_make", "")),
            vehicle_model=str(row.get("vehicle_model", "")),
            vehicle_colour=str(row.get("vehicle_colour", "")),
            latitude=lat,
            longitude=lon,
            capture_date=str(row.get("capture_date", "")),
            velocity_estimate_mps=row.get("velocity_estimate_mps"),
            geometry=_point_z_wkb(lon, lat),
        )

    @coco.fn
    async def _sync_geoparquet(output_dir: pathlib.Path) -> None:
        if not PRIVACY_GATE:
            return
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

__all__ = [
    "ALL_PHOTOS_PARQUET",
    "COCOINDEX_AVAILABLE",
    "DEFAULT_OUTPUT_DIR",
    "PRIVACY_GATE",
    "REFRESH_INTERVAL_SECS",
    "VEHICLES_PARQUET",
    "ApplePhotoGeoRecord",
    "VehicleObservationGeoRecord",
    "app",
    "apple_photos_geospatial_app",
    "shared_lifespan",
]
