"""Chronological Burst Clustering, Live-Photo Keyframes, Emissive Lamp Analysis & Pinhole Kinematics."""
from __future__ import annotations

import io
import math
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .photo_ingest_adapters import MediaBundleRecord
from .solar_and_jurisdiction import haversine_m

STANDARD_PLATE_WIDTH_M = 0.520
VEHICLE_CLASS_WIDTH_PRIORS_M: dict[str, float] = {
    "HATCHBACK_SALOON": 1.78,
    "SUV_CROSSOVER": 1.88,
    "VAN_LCV": 1.98,
    "HGV_BUS": 2.50,
    "MOTORCYCLE": 0.78,
    "UNKNOWN_VEHICLE": 1.80,
}

DEFAULT_BURST_MAX_GAP_S = 15.0
DEFAULT_BURST_MAX_DIST_M = 250.0
DEFAULT_SESSION_MAX_GAP_S = 30.0 * 60.0


@dataclass(frozen=True)
class BurstClusterItem:
    bundle: MediaBundleRecord
    session_id: str
    burst_id: str
    burst_frame_index: int
    burst_frame_count: int

    def to_dict(self) -> dict[str, Any]:
        d = self.bundle.to_dict()
        d["session_id"] = self.session_id
        d["burst_id"] = self.burst_id
        d["burst_frame_index"] = self.burst_frame_index
        d["burst_frame_count"] = self.burst_frame_count
        return d


@dataclass(frozen=True)
class EmissiveLampSignature:
    bright_white_amber_ratio: float
    red_brake_tail_ratio: float
    lower_bumper_emissive_ratio: float
    peak_emissive_hex: str
    mean_scene_luminance: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PinholeVelocityEstimate:
    sequence_pair_id: str
    burst_id: str
    frame_start_media_id: str
    frame_end_media_id: str
    frame_count_used: int
    reference_kind: str
    reference_width_m: float
    focal_length_px: float
    dt_seconds: float
    dt_uncertainty_s: float
    range_start_m: float
    range_end_m: float
    displacement_m: float
    observer_speed_along_los_mps: float
    velocity_est_mps: float
    velocity_est_kmh: float
    velocity_est_mph: float
    velocity_min_kmh: float
    velocity_max_kmh: float
    motion_direction: str
    confidence_tier: str
    constant_brake_lights_across_frames: bool
    flashing_lamps_across_frames: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def cluster_media_into_bursts(
    bundles: list[MediaBundleRecord],
    *,
    burst_gap_s: float = DEFAULT_BURST_MAX_GAP_S,
    burst_dist_m: float = DEFAULT_BURST_MAX_DIST_M,
    session_gap_s: float = DEFAULT_SESSION_MAX_GAP_S,
) -> list[BurstClusterItem]:
    ordered = sorted(bundles, key=lambda b: (b.capture_epoch_s, b.primary_filename))
    if not ordered:
        return []

    temp_assign: list[tuple[MediaBundleRecord, str, str, int]] = []
    session_num = 0
    burst_num = 0
    prev_optical: MediaBundleRecord | None = None
    prev_any_epoch: float | None = None
    current_session_id = ""
    current_burst_id = ""
    burst_idx = 0

    for b in ordered:
        day_slug = b.capture_timestamp_utc[:10].replace("-", "") or "00000000"
        if prev_any_epoch is None or (b.capture_epoch_s - prev_any_epoch) > session_gap_s:
            session_num += 1
            current_session_id = f"sess-{day_slug}-{session_num:04d}"
        prev_any_epoch = b.capture_epoch_s

        if b.is_screenshot:
            sc_burst_id = f"sc-{day_slug}-{b.stem_key}"
            temp_assign.append((b, current_session_id, sc_burst_id, 0))
            continue

        same_burst = False
        if prev_optical is not None:
            dt_s = b.capture_epoch_s - prev_optical.capture_epoch_s
            if 0.0 <= dt_s <= burst_gap_s:
                if (
                    b.latitude is not None
                    and b.longitude is not None
                    and prev_optical.latitude is not None
                    and prev_optical.longitude is not None
                ):
                    dist = haversine_m(
                        prev_optical.latitude,
                        prev_optical.longitude,
                        b.latitude,
                        b.longitude,
                    )
                    same_burst = dist <= burst_dist_m
                else:
                    same_burst = True

        if same_burst:
            burst_idx += 1
        else:
            burst_num += 1
            current_burst_id = f"burst-{day_slug}-{burst_num:04d}"
            burst_idx = 0

        prev_optical = b
        temp_assign.append((b, current_session_id, current_burst_id, burst_idx))

    counts: dict[str, int] = {}
    for _, _, bid, _ in temp_assign:
        counts[bid] = counts.get(bid, 0) + 1

    return [
        BurstClusterItem(
            bundle=b,
            session_id=sid,
            burst_id=bid,
            burst_frame_index=fidx,
            burst_frame_count=counts[bid],
        )
        for b, sid, bid, fidx in temp_assign
    ]


def compute_focal_length_px(
    width_px: int,
    height_px: int,
    *,
    focal_length_35mm: float | None = None,
    focal_length_mm: float | None = None,
) -> float:
    long_edge = float(max(width_px, height_px, 1))
    if focal_length_35mm is not None and focal_length_35mm > 0:
        return (float(focal_length_35mm) / 36.0) * long_edge
    if focal_length_mm is not None and focal_length_mm > 0:
        inferred_35mm = float(focal_length_mm) * 6.19
        return (inferred_35mm / 36.0) * long_edge
    return (26.0 / 36.0) * long_edge


def measure_emissive_lamp_regions(
    jpeg_bytes: bytes,
    vehicle_bbox_norm: tuple[float, float, float, float] | None = None,
) -> EmissiveLampSignature:
    from PIL import Image

    with Image.open(io.BytesIO(jpeg_bytes)) as img:
        rgb = img.convert("RGB")
        w, h = rgb.size
        if vehicle_bbox_norm is not None:
            x0, y0, x1, y1 = vehicle_bbox_norm
            left = max(0, min(w - 2, int(x0 * w)))
            top = max(0, min(h - 2, int(y0 * h)))
            right = max(left + 1, min(w, int(x1 * w)))
            bottom = max(top + 1, min(h, int(y1 * h)))
            roi = rgb.crop((left, top, right, bottom))
        else:
            roi = rgb

        roi_small = roi.resize((120, 120))
        pixels = list(
            roi_small.get_flattened_data()
            if hasattr(roi_small, "get_flattened_data")
            else roi_small.getdata()
        )
        total = max(1, len(pixels))

        bright_white_amber = 0
        red_brake = 0
        lower_emissive = 0
        lower_total = 0
        lum_sum = 0.0
        peak_score = -1.0
        peak_rgb = (0, 0, 0)

        for idx, (r, g, b) in enumerate(pixels):
            row = idx // 120
            lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
            lum_sum += lum
            if lum > peak_score:
                peak_score = lum
                peak_rgb = (r, g, b)

            is_white_amber_emitter = (r >= 238 and g >= 225 and b >= 175 and lum >= 230.0)
            is_red_emitter = (r >= 205 and (r - g) >= 85 and (r - b) >= 85)

            if is_white_amber_emitter:
                bright_white_amber += 1
            if is_red_emitter:
                red_brake += 1
            if row >= 72:
                lower_total += 1
                if is_white_amber_emitter or is_red_emitter:
                    lower_emissive += 1

        return EmissiveLampSignature(
            bright_white_amber_ratio=round(bright_white_amber / total, 5),
            red_brake_tail_ratio=round(red_brake / total, 5),
            lower_bumper_emissive_ratio=round(lower_emissive / max(1, lower_total), 5),
            peak_emissive_hex=f"#{peak_rgb[0]:02x}{peak_rgb[1]:02x}{peak_rgb[2]:02x}",
            mean_scene_luminance=round(lum_sum / total, 2),
        )


def extract_live_photo_keyframes(
    mov_path_or_uri: str | Path,
    *,
    num_frames: int = 4,
    max_edge: int = 1280,
) -> list[tuple[float, bytes]]:
    raw_str = str(mov_path_or_uri)
    mov_path = Path(raw_str.removeprefix("file://"))
    if not mov_path.exists() or shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        return []

    try:
        probe = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(mov_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        duration_s = float(probe.stdout.strip() or "0")
    except Exception:
        return []

    if duration_s <= 0.25:
        return []

    n = max(2, min(num_frames, 8))
    step = duration_s / (n + 1)
    timestamps = [round(step * (i + 1), 3) for i in range(n)]

    extracted: list[tuple[float, bytes]] = []
    with tempfile.TemporaryDirectory(prefix="cianchosaint_mov_") as tmpdir:
        for idx, t_s in enumerate(timestamps):
            out_jpg = Path(tmpdir) / f"kf_{idx:02d}.jpg"
            proc = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-ss",
                    f"{t_s:.3f}",
                    "-i",
                    str(mov_path),
                    "-frames:v",
                    "1",
                    "-vf",
                    f"scale='min({max_edge},iw)':-2",
                    "-q:v",
                    "3",
                    str(out_jpg),
                ],
                capture_output=True,
                timeout=15,
                check=False,
            )
            if proc.returncode == 0 and out_jpg.exists():
                extracted.append((t_s, out_jpg.read_bytes()))
    return extracted


def compute_pinhole_receding_kinematics(
    *,
    burst_id: str,
    frames: list[dict[str, Any]],
    vehicle_class: str = "HATCHBACK_SALOON",
) -> PinholeVelocityEstimate | None:
    if len(frames) < 2:
        return None

    ordered = sorted(frames, key=lambda f: float(f["timestamp_s"]))
    first = ordered[0]
    last = ordered[-1]
    dt_s = float(last["timestamp_s"]) - float(first["timestamp_s"])
    if dt_s <= 0.05:
        return None

    f_px = compute_focal_length_px(
        int(first.get("image_width_px") or 4284),
        int(first.get("image_height_px") or 5712),
        focal_length_35mm=first.get("focal_length_35mm"),
        focal_length_mm=first.get("focal_length_mm"),
    )

    p0 = first.get("plate_bbox_norm")
    p1 = last.get("plate_bbox_norm")
    v0 = first.get("vehicle_bbox_norm")
    v1 = last.get("vehicle_bbox_norm")

    w_img_0 = float(first.get("image_width_px") or 4284)
    w_img_1 = float(last.get("image_width_px") or 4284)

    if (
        p0 is not None
        and p1 is not None
        and (p0[2] - p0[0]) * w_img_0 >= 14.0
        and (p1[2] - p1[0]) * w_img_1 >= 10.0
    ):
        ref_kind = "LICENSE_PLATE_0.52M"
        ref_w_m = STANDARD_PLATE_WIDTH_M
        px_w_0 = (float(p0[2]) - float(p0[0])) * w_img_0
        px_w_1 = (float(p1[2]) - float(p1[0])) * w_img_1
        px_sigma = 2.0
    elif (
        v0 is not None
        and v1 is not None
        and (v0[2] - v0[0]) * w_img_0 >= 40.0
        and (v1[2] - v1[0]) * w_img_1 >= 25.0
    ):
        ref_kind = "VEHICLE_WIDTH_PRIOR"
        ref_w_m = VEHICLE_CLASS_WIDTH_PRIORS_M.get(vehicle_class, 1.80)
        px_w_0 = (float(v0[2]) - float(v0[0])) * w_img_0
        px_w_1 = (float(v1[2]) - float(v1[0])) * w_img_1
        px_sigma = 6.0
    else:
        return None

    z0_m = (f_px * ref_w_m) / px_w_0
    z1_m = (f_px * ref_w_m) / px_w_1
    dz_m = z1_m - z0_m

    obs_v = float(first.get("observer_speed_mps") or 0.0)
    obs_comp = max(-2.5, min(2.5, obs_v)) if obs_v > 0 else 0.0
    v_rel_mps = dz_m / dt_s
    v_abs_mps = abs(v_rel_mps) + (obs_comp if dz_m > 0 else 0.0)

    has_subsec = bool(first.get("subsec_precision")) and bool(last.get("subsec_precision"))
    dt_sigma = 0.05 if has_subsec else 0.50

    sigma_z0 = z0_m * (px_sigma / max(px_w_0, 1.0))
    sigma_z1 = z1_m * (px_sigma / max(px_w_1, 1.0))
    sigma_dz = math.hypot(sigma_z0, sigma_z1)
    rel_dt_err = dt_sigma / max(dt_s, 0.1)
    sigma_v_mps = math.hypot(sigma_dz / dt_s, abs(v_rel_mps) * rel_dt_err)

    v_est_kmh = v_abs_mps * 3.6
    v_sigma_kmh = sigma_v_mps * 3.6
    v_min_kmh = max(0.0, v_est_kmh - v_sigma_kmh)
    v_max_kmh = v_est_kmh + v_sigma_kmh

    if abs(dz_m) < 0.75:
        direction = "QUASI_STATIONARY"
    elif dz_m > 0:
        direction = "RECEDING_DRIVING_AWAY"
    else:
        direction = "APPROACHING"

    if has_subsec and ref_kind == "LICENSE_PLATE_0.52M":
        conf = "HIGH"
    elif dt_s >= 2.0:
        conf = "MEDIUM"
    else:
        conf = "LOW_INTEGER_SECOND_EXIF"

    brake_states = [bool(f.get("brake_lights_on")) for f in ordered]
    flash_states = [bool(f.get("fog_or_flash_on")) for f in ordered]
    constant_brakes = all(brake_states) and direction == "RECEDING_DRIVING_AWAY" and v_est_kmh >= 15.0
    flashing_lamps = any(flash_states) and not all(flash_states)

    pair_id = f"{burst_id}:{first['media_id'][:12]}:{last['media_id'][:12]}"
    return PinholeVelocityEstimate(
        sequence_pair_id=pair_id,
        burst_id=burst_id,
        frame_start_media_id=str(first["media_id"]),
        frame_end_media_id=str(last["media_id"]),
        frame_count_used=len(ordered),
        reference_kind=ref_kind,
        reference_width_m=round(ref_w_m, 3),
        focal_length_px=round(f_px, 2),
        dt_seconds=round(dt_s, 3),
        dt_uncertainty_s=round(dt_sigma, 3),
        range_start_m=round(z0_m, 2),
        range_end_m=round(z1_m, 2),
        displacement_m=round(dz_m, 2),
        observer_speed_along_los_mps=round(obs_comp, 2),
        velocity_est_mps=round(v_abs_mps, 2),
        velocity_est_kmh=round(v_est_kmh, 1),
        velocity_est_mph=round(v_abs_mps * 2.23694, 1),
        velocity_min_kmh=round(v_min_kmh, 1),
        velocity_max_kmh=round(v_max_kmh, 1),
        motion_direction=direction,
        confidence_tier=conf,
        constant_brake_lights_across_frames=constant_brakes,
        flashing_lamps_across_frames=flashing_lamps,
    )
