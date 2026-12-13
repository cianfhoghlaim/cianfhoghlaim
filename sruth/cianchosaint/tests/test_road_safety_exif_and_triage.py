"""Tests for Stage-0 HEIC/PNG EXIF triage, Live Photo pairing, Solar Elevation & Police Jurisdiction Routing."""
from __future__ import annotations

from pathlib import Path

from dlt_sources.media_personal.library_export import _is_screenshot, _read_exif
from PIL import Image
from sruth.cianchosaint.dlt_sources.road_safety.catalog import (
    build_first_pass_photo_catalog,
)
from sruth.cianchosaint.dlt_sources.road_safety.photo_ingest_adapters import (
    ImageCaptureLocalAdapter,
)
from sruth.cianchosaint.dlt_sources.road_safety.pipeline import (
    classify_british_isles_plate,
)
from sruth.cianchosaint.dlt_sources.road_safety.solar_and_jurisdiction import (
    assign_city_and_cluster,
    compute_exposure_and_school_context,
    compute_solar_lighting_context,
    infer_residency_era,
    matches_geofence,
    resolve_british_isles_jurisdiction,
    resolve_geofence,
)


def test_screenshot_vs_iphone_camera_triage_fixed(tmp_path: Path) -> None:
    """Verify the inverted `_is_screenshot` bug is fixed: optical iPhone photos != screenshots, bare PNGs == screenshots."""
    png_path = tmp_path / "AAAM1435.PNG"
    Image.new("RGB", (1179, 2556), color=(20, 30, 40)).save(png_path, format="PNG")
    png_exif = _read_exif(png_path, include_gps=True)
    assert _is_screenshot(png_path, png_exif["camera_model"], exif=png_exif) is True

    # Real iPhone camera capture metadata (Make=Apple, Model=iPhone 16e, FocalLength=4.2mm)
    heic_stub = tmp_path / "IMG_0001.HEIC"
    assert (
        _is_screenshot(
            heic_stub,
            "iPhone 16e",
            exif={"focal_length_mm": 4.2, "is_screen_capture_flag": False},
        )
        is False
    )


def test_image_capture_bundle_pairing_mov_and_aae(tmp_path: Path) -> None:
    """Verify `IMG_0001.JPG` + `IMG_0001.MOV` + `IMG_0001.AAE` group into a single `CAMERA_LIVE_PHOTO_PAIR`."""
    jpg = tmp_path / "IMG_0001.JPG"
    mov = tmp_path / "IMG_0001.MOV"
    aae = tmp_path / "IMG_0001.AAE"
    sc = tmp_path / "SCREEN01.PNG"

    Image.new("RGB", (800, 600), color=(120, 130, 140)).save(jpg, format="JPEG")
    mov.write_bytes(b"fake-quicktime-live-photo")
    aae.write_text("<plist></plist>", encoding="utf-8")
    Image.new("RGB", (1170, 2532), color=(0, 0, 0)).save(sc, format="PNG")

    adapter = ImageCaptureLocalAdapter(tmp_path)
    bundles = {b.stem_key: b for b in adapter.iter_bundles(include_gps=True)}
    assert "IMG_0001" in bundles
    assert bundles["IMG_0001"].companion_mov_uri is not None
    assert bundles["IMG_0001"].companion_aae_uri is not None
    assert bundles["SCREEN01"].is_screenshot is True
    assert bundles["SCREEN01"].triage_kind == "SCREENSHOT_OR_GRAPHIC"


def test_solar_elevation_daylight_vs_night_proof() -> None:
    """Midday in Belfast in June/November must resolve to `DAYLIGHT`, 02:00 UTC to `NIGHT`."""
    day_ctx = compute_solar_lighting_context(54.5973, -5.9301, "2026-11-26T12:15:00+00:00")
    assert day_ctx.lighting_phase == "DAYLIGHT"
    assert day_ctx.solar_elevation_deg is not None and day_ctx.solar_elevation_deg > 10.0
    assert day_ctx.is_broad_daylight is True

    night_ctx = compute_solar_lighting_context(54.5973, -5.9301, "2026-11-26T02:15:00+00:00")
    assert night_ctx.lighting_phase == "NIGHT"
    assert night_ctx.solar_elevation_deg is not None and night_ctx.solar_elevation_deg < -18.0
    assert night_ctx.is_broad_daylight is False


def test_british_isles_jurisdiction_routing_psni_garda_met_and_border() -> None:
    """East Belfast -> PSNI, Galway & Donegal -> An Garda Siochana, Westminster -> Met Police, Newry -> near_border."""
    belfast = resolve_british_isles_jurisdiction(54.5973, -5.8850)
    assert belfast.target_police_force == "PSNI"
    assert belfast.jurisdiction_code == "UK-NIR"

    galway = resolve_british_isles_jurisdiction(53.2707, -9.0568)
    assert galway.target_police_force == "AN_GARDA_SIOCHANA"
    assert galway.jurisdiction_code == "IE"

    # Letterkenny, Co. Donegal (further north than Belfast, must STILL resolve to ROI / An Garda Siochana!)
    donegal = resolve_british_isles_jurisdiction(54.9558, -7.7342)
    assert donegal.target_police_force == "AN_GARDA_SIOCHANA"

    # Newry / South Armagh border corridor -> PSNI + near_ni_roi_border=True
    south_armagh = resolve_british_isles_jurisdiction(54.0950, -6.3600)
    assert south_armagh.target_police_force == "PSNI"
    assert south_armagh.near_ni_roi_border is True

    london = resolve_british_isles_jurisdiction(51.5014, -0.1419)
    assert london.target_police_force == "MET_POLICE"
    assert london.jurisdiction_code == "UK-ENG-LON"


def test_plate_format_recognition_ni_roi_gb_and_obfuscation() -> None:
    ni = classify_british_isles_plate(
        [{"text": "AAZ 4821", "confidence": 0.94, "x_min": 0.4, "y_min": 0.6, "x_max": 0.55, "y_max": 0.65}]
    )
    assert ni["plate_format"] == "UK_NI"
    assert ni["plate_text_normalized"] == "AAZ4821"

    roi = classify_british_isles_plate(
        [{"text": "241-G-12345", "confidence": 0.92, "x_min": 0.4, "y_min": 0.6, "x_max": 0.58, "y_max": 0.65}]
    )
    assert roi["plate_format"] == "IE_ROI"
    assert roi["plate_text_normalized"] == "241G12345"

    gb_altered = classify_british_isles_plate(
        [{"text": "AB23CDE", "confidence": 0.50, "x_min": 0.4, "y_min": 0.6, "x_max": 0.55, "y_max": 0.65}]
    )
    assert gb_altered["plate_format"] == "UK_GB"
    assert "ALTERED_FONT_OR_SPACING" in gb_altered["obfuscation_types"]
    assert "TINTED_OR_REFLECTIVE_COVER" in gb_altered["obfuscation_types"]


def test_bangor_co_down_geofence_and_locality_resolution() -> None:
    """Bangor, Co. Down resolves cleanly to PSNI + Bangor locality and matches ards-north-down geofence."""
    bangor_j = resolve_british_isles_jurisdiction(54.6534, -5.6689)
    assert bangor_j.target_police_force == "PSNI"
    assert "Bangor, Co. Down" in bangor_j.locality_hint

    gf = resolve_geofence("ards-north-down")
    assert gf is not None
    assert matches_geofence(54.6534, -5.6689, gf) is True  # Bangor
    assert matches_geofence(54.5919, -5.6961, gf) is True  # Newtownards
    assert matches_geofence(53.2707, -9.0568, gf) is False  # Galway
    assert matches_geofence(None, None, gf, include_ungeotagged=False) is False
    assert matches_geofence(None, None, gf, include_ungeotagged=True) is True


def test_stage0_optical_only_and_date_filter(tmp_path: Path) -> None:
    """Verify `optical_only=True` skips `.PNG` screenshots and `since_utc` filters older files before SHA-256."""
    import os

    old_jpg = tmp_path / "OLD_0001.JPG"
    new_jpg = tmp_path / "NEW_0002.JPG"
    png_sc = tmp_path / "SCREEN_0003.PNG"

    Image.new("RGB", (640, 480), color=(90, 90, 90)).save(old_jpg, format="JPEG")
    Image.new("RGB", (640, 480), color=(90, 90, 90)).save(new_jpg, format="JPEG")
    Image.new("RGB", (1179, 2556), color=(0, 0, 0)).save(png_sc, format="PNG")

    # Set deterministic mtimes: Oct 10 2026 vs Nov 15 2026
    os.utime(old_jpg, (1791590400, 1791590400))  # 2026-10-10
    os.utime(new_jpg, (1794700800, 1794700800))  # 2026-11-15
    os.utime(png_sc, (1794700800, 1794700800))

    adapter = ImageCaptureLocalAdapter(tmp_path)
    kept = list(
        adapter.iter_bundles(
            since_utc="2026-10-30",
            optical_only=True,
        )
    )
    assert [b.stem_key for b in kept] == ["NEW_0002"]


def test_galway_cookes_corner_corridor_ev100_and_residency_eras(tmp_path: Path) -> None:
    """Verify Galway Cooke's Corner / St. Enda's / Shantalla 30 km/h school-zone math, EV100, and First-Pass Catalog."""
    sp = assign_city_and_cluster(53.2742, -9.0695)
    assert sp.city_partition == "galway_city"
    assert sp.micro_corridor_slug == "galway_cookes_corner_st_endas_shantalla"
    assert sp.posted_speed_limit_kmh == 30

    assert infer_residency_era("2024-06-15T10:00:00+00:00") == "pre_2024_09_galway"
    assert infer_residency_era("2024-11-10T10:00:00+00:00") == "2024_09_to_2025_01_belfast"
    assert infer_residency_era("2025-04-10T10:00:00+00:00") == "2025_01_to_2025_07_galway"
    assert infer_residency_era("2025-11-10T10:00:00+00:00") == "2025_08_to_2026_04_london"
    assert infer_residency_era("2026-07-10T10:00:00+00:00") == "2026_04_to_2026_10_galway"
    assert infer_residency_era("2026-11-26T10:00:00+00:00") == "2026_10_30_onwards_bangor"

    # Bright outdoor daytime 2x zoomed school-run shot (Tuesday 08:35 UTC)
    exp = compute_exposure_and_school_context(
        exposure_time_s=0.001,
        f_number=1.64,
        iso=50,
        focal_length_35mm=52.0,
        capture_timestamp_utc="2026-09-15T08:35:00+00:00",
        burst_frame_count=3,
        micro_corridor_slug=sp.micro_corridor_slug,
    )
    assert exp.is_outdoor_ev_likely is True
    assert exp.zoom_tier == "TELEPHOTO_2X"
    assert exp.is_school_run_window is True
    assert exp.road_priority_score >= 90

    # Fast First-Pass Catalog writes DuckDB + Hive-partitioned Parquet
    img_dir = tmp_path / "photos"
    img_dir.mkdir()
    Image.new("RGB", (640, 480), color=(110, 120, 130)).save(img_dir / "IMG_1001.JPG", format="JPEG")
    vault = tmp_path / "vault"
    summary = build_first_pass_photo_catalog(
        source_dir=img_dir,
        source_library_id="test_lib",
        vault_dir=vault,
        optical_only=True,
    )
    assert summary["total_cataloged"] == 1
    assert (vault / "cianchosaint_road_lakehouse.duckdb").exists()
    assert (vault / "catalog_parquet").exists()
