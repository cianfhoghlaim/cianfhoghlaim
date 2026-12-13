"""Generalised Multi-Library First-Pass DuckDB / DuckLake Photo Catalog (`photo_library_catalog`).

Sweeps ANY photo library (`ImageCaptureLocalAdapter`, `osxphotos` exports, or mounted
Google Drive folders) in seconds with ZERO OCR and ZERO VLM calls, populating:
1. DuckDB table `road_safety.photo_library_catalog` (`primary_key="catalog_key"`,
   supporting multiple `source_library_id` sources merged into one catalog).
2. Hive-partitioned Parquet lakehouse under
   `<vault_dir>/catalog_parquet/city_partition=<city>/year_month=<YYYY-MM>/`
   for instantaneous DuckDB / Ibis / MotherDuck / Marimo slicing by:
   - City partition & micro-corridor (`galway_cookes_corner_st_endas_shantalla`, `galway_city`,
     `belfast_city`, `bangor_co_down`, `greater_london`, `dublin`, plus unsupervised ~1.1 km
     `spatial_cluster_id` for any unseen city)
   - Multi-year residency era (`pre_2024_09_galway`, `2024_09_to_2025_01_belfast`,
     `2025_01_to_2025_07_galway`, `2025_08_to_2026_04_london`, `2026_04_to_2026_10_galway`,
     `2026_10_30_onwards_bangor`)
   - 3D elevation (`altitude_m`) & compass bearing (`gps_img_direction_deg`) for hill-slope context
   - Optical physics (`ev100_estimated`, `is_outdoor_ev_likely`, `zoom_tier`, `focal_length_35mm`)
   - School-run window (`is_school_run_window`), solar daylight phase, and deterministic
     `road_priority_score` (0-100).
"""
from __future__ import annotations

import hashlib
import json
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import duckdb

from dlt_sources.media_personal.library_export import _is_screenshot

from .kinematics import cluster_media_into_bursts
from .photo_ingest_adapters import (
    DEFAULT_IMAGE_CAPTURE_DIR,
    VIDEO_EXTS,
    ImageCaptureLocalAdapter,
    MediaBundleRecord,
    TriageKind,
    _batch_mdls_metadata,
    _extract_bundle_metadata,
)
from .pipeline import DEFAULT_ROAD_VAULT_DIR
from .solar_and_jurisdiction import (
    assign_city_and_cluster,
    compute_exposure_and_school_context,
    compute_solar_lighting_context,
    resolve_british_isles_jurisdiction,
)


def build_first_pass_photo_catalog(
    *,
    source_dir: str | Path = DEFAULT_IMAGE_CAPTURE_DIR,
    source_library_id: str = "iphone_image_capture",
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
    optical_only: bool = False,
    limit: int | None = None,
    write_hive_parquet: bool = True,
) -> dict[str, Any]:
    """Run a fast, zero-VLM, zero-SHA256 first-pass metadata catalog into DuckDB + Hive Parquet."""
    t0 = time.perf_counter()
    adapter = ImageCaptureLocalAdapter(source_dir)
    grouped = adapter._group_files_by_stem()
    if optical_only:
        optical_exts = {".heic", ".heif", ".jpg", ".jpeg", ".dng", ".tiff", ".tif"}
        grouped = [
            (stem, bucket)
            for stem, bucket in grouped
            if any(p.suffix.lower() in optical_exts for p in bucket["stills"])
        ]

    selected = adapter._select_bundles(grouped, limit=limit, stratified_sample=False)
    primaries = [item[1] for item in selected]
    mdls_map = _batch_mdls_metadata(primaries, batch_size=300)

    bundles: list[MediaBundleRecord] = []
    for stem_key, primary, mov_path, aae_path in selected:
        meta = _extract_bundle_metadata(primary, mdls_map.get(primary), include_gps=True)
        ext = primary.suffix.lower()
        stat = primary.stat()
        if ext in VIDEO_EXTS:
            is_sc = False
            is_cam = True
            triage: TriageKind = "STANDALONE_VIDEO"
        else:
            is_sc = _is_screenshot(primary, meta["camera_model"], exif=meta)
            is_cam = not is_sc
            triage = (
                "SCREENSHOT_OR_GRAPHIC"
                if is_sc
                else "CAMERA_LIVE_PHOTO_PAIR"
                if mov_path is not None
                else "CAMERA_PHOTO"
            )

        # Deterministic catalog key without reading file bytes (keeps full-library scan < 5s)
        cat_key = hashlib.sha256(f"{source_library_id}:{primary.resolve()}".encode()).hexdigest()[:24]
        bundles.append(
            MediaBundleRecord(
                media_id=cat_key,
                stem_key=stem_key,
                primary_filename=primary.name,
                primary_uri=f"file://{primary.resolve()}",
                primary_ext=ext,
                file_size_bytes=stat.st_size,
                companion_mov_uri=f"file://{mov_path.resolve()}" if mov_path else None,
                companion_aae_uri=f"file://{aae_path.resolve()}" if aae_path else None,
                triage_kind=triage,
                is_screenshot=is_sc,
                is_optical_camera_capture=is_cam,
                has_gps=(meta["latitude"] is not None and meta["longitude"] is not None),
                capture_timestamp_utc=meta["capture_timestamp_utc"],
                capture_epoch_s=meta["capture_epoch_s"],
                subsec_precision_available=meta["subsec_precision_available"],
                latitude=meta["latitude"],
                longitude=meta["longitude"],
                altitude_m=meta["altitude_m"],
                gps_speed_mps=meta["gps_speed_mps"],
                gps_img_direction_deg=meta["gps_img_direction_deg"],
                camera_make=meta["camera_make"],
                camera_model=meta["camera_model"],
                focal_length_mm=meta["focal_length_mm"],
                focal_length_35mm=meta["focal_length_35mm"],
                exposure_time_s=meta["exposure_time_s"],
                f_number=meta["f_number"],
                iso=meta["iso"],
                width=meta["width"],
                height=meta["height"],
                source_adapter=adapter.adapter_name,
            )
        )

    clustered = cluster_media_into_bursts(bundles)
    now_iso = datetime.now(UTC).isoformat()

    catalog_rows: list[dict[str, Any]] = []
    for item in clustered:
        b = item.bundle
        spatial = assign_city_and_cluster(b.latitude, b.longitude)
        juris = resolve_british_isles_jurisdiction(b.latitude, b.longitude)
        solar = compute_solar_lighting_context(b.latitude, b.longitude, b.capture_timestamp_utc)
        exp_ctx = compute_exposure_and_school_context(
            exposure_time_s=b.exposure_time_s,
            f_number=b.f_number,
            iso=b.iso,
            focal_length_35mm=b.focal_length_35mm,
            capture_timestamp_utc=b.capture_timestamp_utc,
            burst_frame_count=item.burst_frame_count,
            micro_corridor_slug=spatial.micro_corridor_slug,
        )
        year_month = b.capture_timestamp_utc[:7] if len(b.capture_timestamp_utc) >= 7 else "unknown"
        catalog_rows.append(
            {
                "catalog_key": b.media_id,
                "source_library_id": source_library_id,
                "stem_key": b.stem_key,
                "primary_filename": b.primary_filename,
                "primary_uri": b.primary_uri,
                "primary_ext": b.primary_ext,
                "file_size_bytes": b.file_size_bytes,
                "has_companion_mov": b.companion_mov_uri is not None,
                "companion_mov_uri": b.companion_mov_uri,
                "triage_kind": b.triage_kind,
                "is_screenshot": b.is_screenshot,
                "is_optical_camera_capture": b.is_optical_camera_capture,
                "has_gps": b.has_gps,
                "capture_timestamp_utc": b.capture_timestamp_utc,
                "year_month": year_month,
                "latitude": b.latitude,
                "longitude": b.longitude,
                "altitude_m": b.altitude_m,
                "gps_speed_mps": b.gps_speed_mps,
                "gps_img_direction_deg": b.gps_img_direction_deg,
                "camera_model": b.camera_model,
                "focal_length_mm": b.focal_length_mm,
                "focal_length_35mm": b.focal_length_35mm,
                "exposure_time_s": b.exposure_time_s,
                "f_number": b.f_number,
                "iso": b.iso,
                "width": b.width,
                "height": b.height,
                "session_id": item.session_id,
                "burst_id": item.burst_id,
                "burst_frame_index": item.burst_frame_index,
                "burst_frame_count": item.burst_frame_count,
                **spatial.to_dict(),
                "jurisdiction_code": juris.jurisdiction_code,
                "target_police_force": juris.target_police_force,
                "locality_hint": juris.locality_hint,
                "near_ni_roi_border": juris.near_ni_roi_border,
                **solar.to_dict(),
                **exp_ctx.to_dict(),
                "cataloged_at_utc": now_iso,
            }
        )

    vault_dir.mkdir(parents=True, exist_ok=True)
    db_path = vault_dir / "cianchosaint_road_lakehouse.duckdb"

    @dlt.resource(
        name="photo_library_catalog",
        write_disposition="merge",
        primary_key="catalog_key",
        columns={
            "companion_mov_uri": {"data_type": "text"},
            "latitude": {"data_type": "double"},
            "longitude": {"data_type": "double"},
            "altitude_m": {"data_type": "double"},
            "gps_speed_mps": {"data_type": "double"},
            "gps_img_direction_deg": {"data_type": "double"},
            "focal_length_mm": {"data_type": "double"},
            "focal_length_35mm": {"data_type": "double"},
            "exposure_time_s": {"data_type": "double"},
            "f_number": {"data_type": "double"},
            "iso": {"data_type": "bigint"},
            "ev100_estimated": {"data_type": "double"},
            "solar_elevation_deg": {"data_type": "double"},
            "solar_azimuth_deg": {"data_type": "double"},
        },
    )
    def _res_catalog():
        yield from catalog_rows

    pipe = dlt.pipeline(
        pipeline_name="cianchosaint_photo_catalog",
        pipelines_dir=str(vault_dir / ".dlt_pipelines"),
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name="road_safety",
    )
    if catalog_rows:
        pipe.run([_res_catalog()])

    parquet_dir = vault_dir / "catalog_parquet"
    if write_hive_parquet and catalog_rows:
        parquet_dir.mkdir(parents=True, exist_ok=True)
        con = duckdb.connect(str(db_path), read_only=True)
        try:
            con.execute(
                f"""
                COPY (SELECT * FROM road_safety.photo_library_catalog)
                TO '{parquet_dir}'
                (FORMAT PARQUET, PARTITION_BY (city_partition, year_month), OVERWRITE_OR_IGNORE)
                """
            )
        finally:
            con.close()

    elapsed_s = round(time.perf_counter() - t0, 2)
    summary = {
        "source_library_id": source_library_id,
        "source_dir": str(source_dir),
        "elapsed_seconds": elapsed_s,
        "total_cataloged": len(catalog_rows),
        "city_partition_counts": dict(Counter(r["city_partition"] for r in catalog_rows)),
        "micro_corridor_counts": dict(Counter(r["micro_corridor_slug"] for r in catalog_rows)),
        "residency_era_counts": dict(Counter(r["residency_era"] for r in catalog_rows)),
        "zoom_tier_counts": dict(Counter(r["zoom_tier"] for r in catalog_rows)),
        "outdoor_ev_likely_count": sum(1 for r in catalog_rows if r["is_outdoor_ev_likely"]),
        "school_run_window_count": sum(1 for r in catalog_rows if r["is_school_run_window"]),
        "high_priority_road_candidates": sum(1 for r in catalog_rows if r["road_priority_score"] >= 60),
        "duckdb_path": str(db_path),
        "hive_parquet_dir": str(parquet_dir) if write_hive_parquet else None,
    }
    (vault_dir / "latest_catalog_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )
    return summary


__all__ = ["build_first_pass_photo_catalog"]
