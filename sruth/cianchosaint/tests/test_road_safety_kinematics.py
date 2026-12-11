"""Tests for Chronological Burst Clustering, Monocular Pinhole Velocity Math & Emissive Lamp Verification."""
from __future__ import annotations

import io

from PIL import Image, ImageDraw

from sruth.cianchosaint.dlt_sources.road_safety.kinematics import (
    cluster_media_into_bursts,
    compute_focal_length_px,
    compute_pinhole_receding_kinematics,
    measure_emissive_lamp_regions,
)
from sruth.cianchosaint.dlt_sources.road_safety.photo_ingest_adapters import (
    MediaBundleRecord,
)


def _make_stub_bundle(
    stem: str,
    epoch_s: float,
    *,
    is_screenshot: bool = False,
    lat: float = 54.5973,
    lon: float = -5.9301,
) -> MediaBundleRecord:
    return MediaBundleRecord(
        media_id=f"sha_{stem}",
        stem_key=stem,
        primary_filename=f"{stem}.HEIC" if not is_screenshot else f"{stem}.PNG",
        primary_uri=f"file:///tmp/{stem}",
        primary_ext=".heic" if not is_screenshot else ".png",
        file_size_bytes=1_000_000,
        companion_mov_uri=None,
        companion_aae_uri=None,
        triage_kind="SCREENSHOT_OR_GRAPHIC" if is_screenshot else "CAMERA_PHOTO",
        is_screenshot=is_screenshot,
        is_optical_camera_capture=not is_screenshot,
        has_gps=not is_screenshot,
        capture_timestamp_utc="2026-11-26T10:14:35+00:00",
        capture_epoch_s=epoch_s,
        subsec_precision_available=True,
        latitude=None if is_screenshot else lat,
        longitude=None if is_screenshot else lon,
        altitude_m=21.8,
        gps_speed_mps=0.0,
        gps_img_direction_deg=3.0,
        camera_make="Apple",
        camera_model="iPhone 16e",
        focal_length_mm=4.2,
        focal_length_35mm=26.0,
        exposure_time_s=0.0035,
        f_number=1.64,
        iso=20,
        width=4284,
        height=5712,
        source_adapter="test",
    )


def test_burst_clustering_groups_3_car_receding_shots_and_isolates_screenshots() -> None:
    b1 = _make_stub_bundle("IMG_0001", 1000.0)
    sc = _make_stub_bundle("SCREEN_X", 1000.5, is_screenshot=True)
    b2 = _make_stub_bundle("IMG_0002", 1001.0)
    b3 = _make_stub_bundle("IMG_0003", 1002.2)
    later = _make_stub_bundle("IMG_0099", 1050.0)

    clustered = cluster_media_into_bursts([b3, later, sc, b1, b2])
    by_stem = {c.bundle.stem_key: c for c in clustered}

    assert by_stem["IMG_0001"].burst_id == by_stem["IMG_0002"].burst_id == by_stem["IMG_0003"].burst_id
    assert by_stem["IMG_0001"].burst_frame_count == 3
    assert by_stem["SCREEN_X"].burst_id != by_stem["IMG_0001"].burst_id
    assert by_stem["IMG_0099"].burst_id != by_stem["IMG_0001"].burst_id


def test_monocular_pinhole_receding_car_3_frame_velocity_and_constant_brakes() -> None:
    """Verify exact pinhole physics for a car receding from Z=10m -> 20m -> 30m over 2.0s (= 10 m/s = 36 km/h)."""
    w_img, h_img = 4284, 5712
    f_px = compute_focal_length_px(w_img, h_img, focal_length_35mm=26.0)
    # Standard plate W = 0.520 m -> pixel width = f_px * 0.520 / Z
    pw_10m_norm = ((f_px * 0.520) / 10.0) / w_img
    pw_20m_norm = ((f_px * 0.520) / 20.0) / w_img
    pw_30m_norm = ((f_px * 0.520) / 30.0) / w_img

    frames = [
        {
            "media_id": "frame1_sha256_0001",
            "timestamp_s": 0.0,
            "subsec_precision": True,
            "image_width_px": w_img,
            "image_height_px": h_img,
            "focal_length_35mm": 26.0,
            "plate_bbox_norm": (0.45, 0.60, 0.45 + pw_10m_norm, 0.63),
            "vehicle_bbox_norm": (0.30, 0.40, 0.70, 0.80),
            "observer_speed_mps": 0.0,
            "brake_lights_on": True,
            "fog_or_flash_on": True,
        },
        {
            "media_id": "frame2_sha256_0002",
            "timestamp_s": 1.0,
            "subsec_precision": True,
            "image_width_px": w_img,
            "image_height_px": h_img,
            "focal_length_35mm": 26.0,
            "plate_bbox_norm": (0.47, 0.58, 0.47 + pw_20m_norm, 0.60),
            "vehicle_bbox_norm": (0.38, 0.45, 0.62, 0.72),
            "observer_speed_mps": 0.0,
            "brake_lights_on": True,
            "fog_or_flash_on": False,
        },
        {
            "media_id": "frame3_sha256_0003",
            "timestamp_s": 2.0,
            "subsec_precision": True,
            "image_width_px": w_img,
            "image_height_px": h_img,
            "focal_length_35mm": 26.0,
            "plate_bbox_norm": (0.48, 0.57, 0.48 + pw_30m_norm, 0.585),
            "vehicle_bbox_norm": (0.42, 0.48, 0.58, 0.68),
            "observer_speed_mps": 0.0,
            "brake_lights_on": True,
            "fog_or_flash_on": True,
        },
    ]

    est = compute_pinhole_receding_kinematics(burst_id="burst-test-001", frames=frames)
    assert est is not None
    assert est.reference_kind == "LICENSE_PLATE_0.52M"
    assert abs(est.range_start_m - 10.0) < 0.05
    assert abs(est.range_end_m - 30.0) < 0.05
    assert abs(est.displacement_m - 20.0) < 0.05
    assert abs(est.velocity_est_mps - 10.0) < 0.1
    assert abs(est.velocity_est_kmh - 36.0) < 0.3
    assert est.velocity_min_kmh < est.velocity_est_kmh < est.velocity_max_kmh
    assert est.motion_direction == "RECEDING_DRIVING_AWAY"
    assert est.constant_brake_lights_across_frames is True
    assert est.flashing_lamps_across_frames is True


def test_emissive_lamp_quantizer_detects_daytime_fog_and_red_brake_clusters() -> None:
    img = Image.new("RGB", (300, 300), color=(95, 105, 115))
    draw = ImageDraw.Draw(img)
    # Bright white lower-bumper fog lamps
    draw.rectangle((40, 230, 105, 275), fill=(255, 252, 240))
    draw.rectangle((195, 230, 260, 275), fill=(255, 252, 240))
    # Bright red brake lamps
    draw.rectangle((45, 140, 95, 170), fill=(250, 20, 20))
    draw.rectangle((205, 140, 255, 170), fill=(250, 20, 20))

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    sig = measure_emissive_lamp_regions(buf.getvalue())
    assert sig.bright_white_amber_ratio > 0.03
    assert sig.red_brake_tail_ratio > 0.02
    assert sig.lower_bumper_emissive_ratio > 0.08
