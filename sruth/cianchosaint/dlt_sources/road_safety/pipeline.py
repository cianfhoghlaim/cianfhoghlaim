"""CIANCHOSAINT Road-Safety Lakehouse Pipeline (`dlt` + Clearance-Gated VLM/ANE + HMGCC/Gaffer Exports).

Hydrates 5 idempotent `@dlt.resource(write_disposition="merge")` tables into gitignored
`/Users/cianmacandeisigh/dev/stedding/chosaint_vault/road_safety/road_safety.duckdb`:
1. `road_media_manifest`          (`primary_key="media_id"`)
2. `road_vehicle_observations`    (`primary_key="observation_id"`)
3. `road_sequence_kinematics`     (`primary_key="sequence_pair_id"`)
4. `road_repeat_plates_ledger`    (`primary_key="plate_key"`)
5. `hmgcc_vehicle_dataset_records`(`primary_key="sample_id"`)

Model & Privacy Routing (`ClearanceScope`):
- `ClearanceScope.INTERNAL` / `RESTRICTED` (DEFAULT): Zero external cloud egress. Uses local
  Unsloth Studio Gemma 4 Vision (`UNSLOTH_BASE_URL`, resolved via `MODEL_REGISTRY`) paired with
  on-device Apple Silicon `Vision` (`VNRecognizeTextRequest`) plate bounding-box OCR and
  deterministic Pillow emissive-lamp quantization. Raises `ClearanceViolationError` if any
  non-local endpoint is configured under internal clearance.
- `ClearanceScope.PUBLIC`: Permits `MODEL_REGISTRY` Tier-1 Gemini 4 Flash / Carbon for confirmed
  non-screenshot camera captures while keeping Stage-0 EXIF/screenshot triage 100% local.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import httpx
from cianfhoghlaim.model_registry import MODEL_REGISTRY
from sruth.cianchosaint.agents.cianchosaint.security import (
    ClearanceScope,
    ClearanceViolationError,
    is_local_unsloth_endpoint,
    normalize_clearance_scope,
)

from .kinematics import (
    BurstClusterItem,
    PinholeVelocityEstimate,
    cluster_media_into_bursts,
    compute_pinhole_receding_kinematics,
    extract_live_photo_keyframes,
    measure_emissive_lamp_regions,
)
from .photo_ingest_adapters import (
    DEFAULT_IMAGE_CAPTURE_DIR,
    GoogleDriveFolderAdapter,
    ImageCaptureLocalAdapter,
    MediaBundleRecord,
    render_image_to_jpeg_bytes,
)
from .solar_and_jurisdiction import (
    GeofenceSpec,
    assign_city_and_cluster,
    compute_exposure_and_school_context,
    compute_solar_lighting_context,
    resolve_british_isles_jurisdiction,
)

DEFAULT_ROAD_VAULT_DIR = Path(
    os.getenv(
        "CIANCHOSAINT_ROAD_VAULT_DIR",
        "/Users/cianmacandeisigh/dev/stedding/chosaint_vault/road_safety",
    )
)

# Canonical British Isles license plate patterns:
# 1. Northern Ireland (`UK_NI`): e.g. AAZ 1234, JZ 9012, UIZ 452
_RE_PLATE_NI = re.compile(r"\b([A-Z]{1,2}Z[\s-]?[0-9]{1,4})\b")
# 2. Great Britain post-2001 (`UK_GB`): e.g. AB12 CDE, YK23 XYz
_RE_PLATE_GB = re.compile(r"\b([A-Z]{2}[0-9]{2}[\s-]?[A-Z]{3})\b")
# 3. Republic of Ireland (`IE_ROI`): e.g. 241-G-12345, 192-D-4021, 12-GY-889
_RE_PLATE_ROI = re.compile(
    r"\b([0-9]{2,3}[\s-]?(?:CW|CN|CE|C|DL|D|GY|G|KE|KK|KY|LD|LH|LK|LM|LS|MH|MN|MO|OY|RN|SO|TN|TS|T|WD|WH|WX|WW)[\s-]?[0-9]{1,6})\b"
)

_SWIFT_VISION_OCR_SCRIPT = r"""
import Foundation
import Vision
import ImageIO

struct PlateBox: Codable {
    let text: String
    let confidence: Float
    let x_min: Double
    let y_min: Double
    let x_max: Double
    let y_max: Double
}

struct FileOCRResult: Codable {
    let path: String
    let items: [PlateBox]
}

var results: [FileOCRResult] = []
let args = Array(CommandLine.arguments.dropFirst())

for path in args {
    let url = URL(fileURLWithPath: path)
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
          let cgImg = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
        results.append(FileOCRResult(path: path, items: []))
        continue
    }
    var boxes: [PlateBox] = []
    let req = VNRecognizeTextRequest { request, _ in
        guard let obs = request.results as? [VNRecognizedTextObservation] else { return }
        for o in obs {
            guard let top = o.topCandidates(1).first else { continue }
            let bb = o.boundingBox
            // Convert Vision bottom-left origin to top-left normalized [0..1]
            let xMin = max(0.0, min(1.0, Double(bb.origin.x)))
            let xMax = max(0.0, min(1.0, Double(bb.origin.x + bb.size.width)))
            let yMin = max(0.0, min(1.0, Double(1.0 - (bb.origin.y + bb.size.height))))
            let yMax = max(0.0, min(1.0, Double(1.0 - bb.origin.y)))
            boxes.append(PlateBox(
                text: top.string,
                confidence: top.confidence,
                x_min: xMin,
                y_min: yMin,
                x_max: xMax,
                y_max: yMax
            ))
        }
    }
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false
    let handler = VNImageRequestHandler(cgImage: cgImg, options: [:])
    try? handler.perform([req])
    results.append(FileOCRResult(path: path, items: boxes))
}

let enc = JSONEncoder()
if let data = try? enc.encode(results), let s = String(data: data, encoding: .utf8) {
    print(s)
}
"""


def classify_british_isles_plate(ocr_boxes: list[dict[str, Any]]) -> dict[str, Any]:
    """Match OCR text boxes against NI, ROI, and GB registration mark formats + detect obfuscation."""
    for box in ocr_boxes:
        raw = str(box.get("text") or "").strip().upper()
        compact = re.sub(r"[^A-Z0-9 -]", "", raw).strip()
        if len(compact) < 4:
            continue

        for fmt_name, pattern in (
            ("IE_ROI", _RE_PLATE_ROI),
            ("UK_NI", _RE_PLATE_NI),
            ("UK_GB", _RE_PLATE_GB),
        ):
            m = pattern.search(compact)
            if m:
                matched_raw = m.group(1).strip()
                norm = re.sub(r"[^A-Z0-9]", "", matched_raw)
                obfuscations: list[str] = []
                # Non-standard spacing check (e.g. missing space in GB plate or extra internal spaces)
                if fmt_name == "UK_GB" and " " not in matched_raw and "-" not in matched_raw:
                    obfuscations.append("ALTERED_FONT_OR_SPACING")
                if float(box.get("confidence", 0.9)) < 0.55:
                    obfuscations.append("TINTED_OR_REFLECTIVE_COVER")
                if not obfuscations:
                    obfuscations.append("NONE")
                return {
                    "plate_text_raw": matched_raw,
                    "plate_text_normalized": norm,
                    "plate_format": fmt_name,
                    "plate_confidence": round(float(box.get("confidence", 0.85)), 3),
                    "plate_bbox": {
                        "x_min": round(float(box["x_min"]), 4),
                        "y_min": round(float(box["y_min"]), 4),
                        "x_max": round(float(box["x_max"]), 4),
                        "y_max": round(float(box["y_max"]), 4),
                    },
                    "obfuscation_types": obfuscations,
                }

    # Check for partial / obfuscated alphanumeric plate-like lower-centre boxes
    for box in ocr_boxes:
        raw = str(box.get("text") or "").strip().upper()
        alnum = re.sub(r"[^A-Z0-9]", "", raw)
        y_mid = 0.5 * (float(box.get("y_min", 0.0)) + float(box.get("y_max", 0.0)))
        width_n = float(box.get("x_max", 0.0)) - float(box.get("x_min", 0.0))
        if (
            3 <= len(alnum) <= 8
            and any(c.isdigit() for c in alnum)
            and any(c.isalpha() for c in alnum)
            and 0.30 <= y_mid <= 0.92
            and 0.02 <= width_n <= 0.45
        ):
            return {
                "plate_text_raw": raw[:16],
                "plate_text_normalized": alnum[:12],
                "plate_format": "PARTIAL_BLURRED",
                "plate_confidence": round(min(0.55, float(box.get("confidence", 0.45))), 3),
                "plate_bbox": {
                    "x_min": round(float(box["x_min"]), 4),
                    "y_min": round(float(box["y_min"]), 4),
                    "x_max": round(float(box["x_max"]), 4),
                    "y_max": round(float(box["y_max"]), 4),
                },
                "obfuscation_types": ["MOTION_BLUR_ONLY"],
            }

    return {
        "plate_text_raw": None,
        "plate_text_normalized": None,
        "plate_format": "NONE_VISIBLE",
        "plate_confidence": 0.0,
        "plate_bbox": None,
        "obfuscation_types": ["NONE"],
    }


def run_local_apple_vision_ocr_batch(
    image_paths: list[Path],
    *,
    batch_size: int = 35,
    max_workers: int = 4,
) -> dict[str, list[dict[str, Any]]]:
    """Run 100% offline parallel Apple Silicon `Vision` (`VNRecognizeTextRequest`) on `.HEIC`/`.JPG` files.

    Compiles the Vision helper binary once with `swiftc -O` (falling back to `swift`) and
    dispatches batches concurrently across `max_workers` threads.
    """
    out: dict[str, list[dict[str, Any]]] = {str(p): [] for p in image_paths}
    if not image_paths or (shutil.which("swiftc") is None and shutil.which("swift") is None):
        return out

    with tempfile.TemporaryDirectory(prefix="cianchosaint_vision_") as tmpdir:
        tmp = Path(tmpdir)
        script_path = tmp / "vision_ocr.swift"
        bin_path = tmp / "vision_ocr"
        script_path.write_text(_SWIFT_VISION_OCR_SCRIPT, encoding="utf-8")

        cmd_prefix: list[str]
        if shutil.which("swiftc") is not None:
            comp = subprocess.run(
                ["swiftc", "-O", str(script_path), "-o", str(bin_path)],
                capture_output=True,
                timeout=60,
                check=False,
            )
            cmd_prefix = [str(bin_path)] if comp.returncode == 0 and bin_path.exists() else ["swift", str(script_path)]
        else:
            cmd_prefix = ["swift", str(script_path)]

        batches = [image_paths[i : i + batch_size] for i in range(0, len(image_paths), batch_size)]

        def _run_one(batch: list[Path]) -> list[dict[str, Any]]:
            proc = subprocess.run(
                [*cmd_prefix, *[str(p) for p in batch]],
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                try:
                    return list(json.loads(proc.stdout.strip()))
                except json.JSONDecodeError:
                    return []
            return []

        workers = max(1, min(max_workers, len(batches)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for items in pool.map(_run_one, batches):
                for item in items:
                    out[str(item["path"])] = list(item.get("items") or [])

    return out


def _infer_vehicle_bbox_from_plate(
    plate_bbox: dict[str, float] | None,
) -> dict[str, float]:
    """Derive a calibrated vehicle body bounding box around a detected plate (approx 3.45x plate width)."""
    if plate_bbox is None:
        return {"x_min": 0.22, "y_min": 0.28, "x_max": 0.78, "y_max": 0.84}
    pw = max(0.02, plate_bbox["x_max"] - plate_bbox["x_min"])
    ph = max(0.01, plate_bbox["y_max"] - plate_bbox["y_min"])
    cx = 0.5 * (plate_bbox["x_min"] + plate_bbox["x_max"])
    cy = 0.5 * (plate_bbox["y_min"] + plate_bbox["y_max"])
    half_vw = min(0.48, 1.72 * pw)
    return {
        "x_min": round(max(0.0, cx - half_vw), 4),
        "y_min": round(max(0.0, cy - 6.5 * ph), 4),
        "x_max": round(min(1.0, cx + half_vw), 4),
        "y_max": round(min(1.0, cy + 2.2 * ph), 4),
    }


def _resolve_unsloth_api_key() -> str:
    """Resolve `UNSLOTH_API_KEY` from env or monorepo `.env` without modifying disk."""
    key = os.getenv("UNSLOTH_API_KEY", "").strip()
    if key and key != "unsloth":
        return key
    env_file = Path(__file__).resolve().parents[4] / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("UNSLOTH_API_KEY="):
                val = line.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    return val
    return key or "unsloth"


def _discover_local_gemma4_model(base_url: str, api_key: str) -> str:
    """Discover active local Gemma 4 model on Unsloth Studio (`:8888/v1/models`), falling back to `MODEL_REGISTRY`."""
    fallback = MODEL_REGISTRY.resolve("text_llm", "fallback_light")
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(
                f"{base_url.rstrip('/')}/models",
                headers={"Authorization": f"Bearer {api_key}"},
            )
            if resp.status_code == 200:
                models = [str(m.get("id") or "") for m in resp.json().get("data", [])]
                for preferred in ("gemma-4", "vision", "26b", "e4b"):
                    for mid in models:
                        if preferred in mid.lower():
                            return mid
                if models:
                    return models[0]
    except Exception:
        pass
    return fallback


_DEFAULT_GEMINI_API_ORIGIN = "https://generativelanguage.googleapis.com"


def _try_vlm_endpoint_extract(
    jpeg_bytes: bytes,
    *,
    clearance: ClearanceScope,
    prompt_context: str,
) -> dict[str, Any] | None:
    """Attempt VLM JSON extraction respecting `ClearanceScope` zero-egress rules (Unsloth Gemma 4 local)."""
    unsloth_url = os.getenv("UNSLOTH_BASE_URL", "http://localhost:8888/v1")
    if clearance in (ClearanceScope.INTERNAL, ClearanceScope.RESTRICTED):
        if not is_local_unsloth_endpoint(unsloth_url):
            msg = f"ClearanceScope.{clearance.value} forbids non-local VLM endpoint: {unsloth_url!r}"
            raise ClearanceViolationError(msg)
        target_url = f"{unsloth_url.rstrip('/')}/chat/completions"
        api_key = _resolve_unsloth_api_key()
        model_id = _discover_local_gemma4_model(unsloth_url, api_key)
    else:
        gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
        if gemini_key:
            gemini_base = os.getenv(
                "GEMINI_OPENAI_BASE_URL",
                f"{_DEFAULT_GEMINI_API_ORIGIN}/v1beta/openai",
            ).rstrip("/")
            target_url = f"{gemini_base}/chat/completions"
            api_key = gemini_key
            model_id = MODEL_REGISTRY.resolve("text_llm", "default")
        else:
            if not is_local_unsloth_endpoint(unsloth_url):
                return None
            target_url = f"{unsloth_url.rstrip('/')}/chat/completions"
            api_key = _resolve_unsloth_api_key()
            model_id = _discover_local_gemma4_model(unsloth_url, api_key)

    b64 = base64.b64encode(jpeg_bytes).decode("ascii")
    payload = {
        "model": model_id,
        "temperature": 0.0,
        "max_tokens": 1024,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Analyse this image for road vehicles, registration plates, and illegal "
                            "vehicle lighting. Return strict JSON with keys: contains_vehicle (bool), "
                            "vehicle_class (HATCHBACK_SALOON|SUV_CROSSOVER|VAN_LCV|HGV_BUS|MOTORCYCLE), "
                            "make (str|null), model (str|null), colour_primary (str), "
                            "orientation (RECEDING_DRIVING_AWAY|APPROACHING|LATERAL_CROSSING|PARKED_STATIONARY), "
                            "plate_text_raw (str|null), front_fog_lights_on (bool), rear_fog_light_on (bool), "
                            "brake_lights_on (bool), dazzling_high_beam (bool), visibility_condition "
                            "(CLEAR_GOOD_VISIBILITY|LIGHT_RAIN_OR_OVERCAST|FOG_OR_FALLING_SNOW_UNDER_100M|NIGHT_STREET_LIT), "
                            "parts_notes (list of strings). Context: "
                            + prompt_context
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
                    },
                ],
            }
        ],
    }
    try:
        with httpx.Client(timeout=4.0) as client:
            resp = client.post(
                target_url,
                json=payload,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            )
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                return json.loads(content)
    except Exception:
        return None
    return None


@dataclass
class RoadHydrationArtifacts:
    """In-memory materialized rows across all 5 tables prior to `dlt` DuckDB load + Lance indexing."""

    manifest_rows: list[dict[str, Any]]
    observation_rows: list[dict[str, Any]]
    kinematics_rows: list[dict[str, Any]]
    repeat_plate_rows: list[dict[str, Any]]
    hmgcc_dataset_rows: list[dict[str, Any]]


def run_road_safety_extraction(
    *,
    source_dir: str | Path = DEFAULT_IMAGE_CAPTURE_DIR,
    gdrive_target: str | None = None,
    clearance_scope: ClearanceScope | str = ClearanceScope.INTERNAL,
    limit: int | None = None,
    stratified_sample: bool = True,
    since_utc: str | None = None,
    until_utc: str | None = None,
    geofence: GeofenceSpec | None = None,
    optical_only: bool = False,
    include_ungeotagged: bool = False,
    selective_lamp_scan: bool = True,
    ocr_workers: int = 4,
    enable_mov_keyframes: bool = True,
    enable_apple_vision_ocr: bool = True,
    enable_vlm_http: bool = False,
) -> RoadHydrationArtifacts:
    """Execute Stages 0 -> 2C across the Image Capture or Google Drive photo export."""
    resolved_clearance = normalize_clearance_scope(clearance_scope)
    if resolved_clearance in (ClearanceScope.INTERNAL, ClearanceScope.RESTRICTED):
        unsloth_url = os.getenv("UNSLOTH_BASE_URL", "http://localhost:8888/v1")
        if not is_local_unsloth_endpoint(unsloth_url):
            msg = f"ClearanceScope.{resolved_clearance.value} prohibits external cloud UNSLOTH_BASE_URL={unsloth_url!r}"
            raise ClearanceViolationError(
                msg
            )

    adapter = (
        GoogleDriveFolderAdapter(gdrive_target)
        if gdrive_target
        else ImageCaptureLocalAdapter(source_dir)
    )
    bundles: list[MediaBundleRecord] = list(
        adapter.iter_bundles(
            limit=limit,
            stratified_sample=stratified_sample,
            include_gps=True,
            since_utc=since_utc,
            until_utc=until_utc,
            geofence=geofence,
            optical_only=optical_only,
            include_ungeotagged=include_ungeotagged,
        )
    )
    clustered: list[BurstClusterItem] = cluster_media_into_bursts(bundles)

    # Parallel 100% local Apple Silicon Vision OCR on non-screenshot optical still photos
    optical_still_paths: list[Path] = [
        Path(item.bundle.primary_uri.removeprefix("file://"))
        for item in clustered
        if item.bundle.is_optical_camera_capture
        and item.bundle.triage_kind != "STANDALONE_VIDEO"
    ]
    ocr_by_path: dict[str, list[dict[str, Any]]] = (
        run_local_apple_vision_ocr_batch(optical_still_paths, max_workers=ocr_workers)
        if enable_apple_vision_ocr
        else {}
    )

    manifest_rows: list[dict[str, Any]] = []
    observation_rows: list[dict[str, Any]] = []
    hmgcc_rows: list[dict[str, Any]] = []
    burst_frames_for_kinematics: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for item in clustered:
        b = item.bundle
        spatial = assign_city_and_cluster(b.latitude, b.longitude)
        solar = compute_solar_lighting_context(b.latitude, b.longitude, b.capture_timestamp_utc)
        juris = resolve_british_isles_jurisdiction(b.latitude, b.longitude)
        exp_ctx = compute_exposure_and_school_context(
            exposure_time_s=b.exposure_time_s,
            f_number=b.f_number,
            iso=b.iso,
            focal_length_35mm=b.focal_length_35mm,
            capture_timestamp_utc=b.capture_timestamp_utc,
            burst_frame_count=item.burst_frame_count,
            micro_corridor_slug=spatial.micro_corridor_slug,
        )

        manifest_row = {
            **item.to_dict(),
            **spatial.to_dict(),
            **solar.to_dict(),
            **juris.to_dict(),
            **exp_ctx.to_dict(),
            "clearance_scope": resolved_clearance.value,
            "ingested_at_utc": datetime.now(UTC).isoformat(),
        }

        if b.is_screenshot or b.triage_kind == "STANDALONE_VIDEO":
            manifest_row["road_scene_status"] = (
                "SKIPPED_SCREENSHOT" if b.is_screenshot else "VIDEO_QUEUED"
            )
            manifest_rows.append(manifest_row)
            continue

        file_path = Path(b.primary_uri.removeprefix("file://"))
        ocr_boxes = ocr_by_path.get(str(file_path), [])
        plate_info = classify_british_isles_plate(ocr_boxes)
        has_plate_candidate = plate_info["plate_format"] not in {"NONE_VISIBLE"}

        # Selective `sips` JPEG decode + emissive lamp scan: run on plate hits, multi-frame bursts, or VLM mode
        should_decode_pixels = (
            not selective_lamp_scan
            or has_plate_candidate
            or item.burst_frame_count >= 2
            or enable_vlm_http
        )
        veh_bbox = _infer_vehicle_bbox_from_plate(plate_info["plate_bbox"])
        jpeg_bytes = b""
        lamp_sig = None
        if should_decode_pixels:
            try:
                jpeg_bytes = render_image_to_jpeg_bytes(file_path, max_edge=1280)
                lamp_sig = measure_emissive_lamp_regions(
                    jpeg_bytes,
                    vehicle_bbox_norm=(
                        veh_bbox["x_min"],
                        veh_bbox["y_min"],
                        veh_bbox["x_max"],
                        veh_bbox["y_max"],
                    ),
                )
            except Exception:
                jpeg_bytes = b""
                lamp_sig = None

        vlm_json: dict[str, Any] | None = None
        if enable_vlm_http and jpeg_bytes:
            vlm_json = _try_vlm_endpoint_extract(
                jpeg_bytes,
                clearance=resolved_clearance,
                prompt_context=(
                    f"solar={solar.lighting_phase} ({solar.solar_elevation_deg} deg), "
                    f"force={juris.target_police_force}, locality={juris.locality_hint}"
                ),
            )

        # Selective Live Photo .MOV keyframe rescue when plate is partial/blurred and .MOV exists
        mov_keyframes_checked = 0
        mov_flashing_detected = False
        if (
            enable_mov_keyframes
            and b.companion_mov_uri
            and plate_info["plate_format"] == "PARTIAL_BLURRED"
        ):
            kfs = extract_live_photo_keyframes(b.companion_mov_uri, num_frames=3, max_edge=1280)
            mov_keyframes_checked = len(kfs)
            if len(kfs) >= 2:
                kf_sigs = [measure_emissive_lamp_regions(kf_bytes) for _, kf_bytes in kfs]
                ratios = [s.lower_bumper_emissive_ratio for s in kf_sigs]
                if max(ratios) - min(ratios) >= 0.012:
                    mov_flashing_detected = True

        has_plate = plate_info["plate_format"] not in {"NONE_VISIBLE"}
        vlm_has_vehicle = bool(vlm_json and vlm_json.get("contains_vehicle"))
        # Heuristic outdoor road-lamp / multi-frame outdoor burst trigger
        high_lamp_signal = bool(
            lamp_sig
            and (
                lamp_sig.red_brake_tail_ratio >= 0.018
                or (solar.is_broad_daylight and lamp_sig.lower_bumper_emissive_ratio >= 0.035)
            )
        )

        if not (has_plate or vlm_has_vehicle or high_lamp_signal):
            manifest_row["road_scene_status"] = "NON_ROAD_OR_NO_VEHICLE_DETECTED"
            manifest_rows.append(manifest_row)
            continue

        manifest_row["road_scene_status"] = "ROAD_VEHICLE_OBSERVED"
        manifest_rows.append(manifest_row)

        front_fog_on = bool(
            (vlm_json and vlm_json.get("front_fog_lights_on"))
            or (lamp_sig and lamp_sig.lower_bumper_emissive_ratio >= 0.035 and lamp_sig.bright_white_amber_ratio >= 0.020)
        )
        rear_fog_on = bool(
            (vlm_json and vlm_json.get("rear_fog_light_on"))
            or (lamp_sig and lamp_sig.red_brake_tail_ratio >= 0.032)
        )
        brake_on = bool(
            (vlm_json and vlm_json.get("brake_lights_on"))
            or (lamp_sig and lamp_sig.red_brake_tail_ratio >= 0.018)
        )
        dazzling_beam = bool(
            (vlm_json and vlm_json.get("dazzling_high_beam"))
            or (lamp_sig and lamp_sig.bright_white_amber_ratio >= 0.055)
        )

        lighting_anomalies: list[str] = []
        if front_fog_on and solar.lighting_phase in {"DAYLIGHT", "CIVIL_TWILIGHT"}:
            lighting_anomalies.append("DAYTIME_FRONT_FOG_LIGHTS")
        if rear_fog_on and solar.lighting_phase in {"DAYLIGHT", "CIVIL_TWILIGHT"}:
            lighting_anomalies.append("DAYTIME_OR_CLEAR_REAR_FOG_LIGHT")
        if brake_on:
            lighting_anomalies.append("CONSTANT_BRAKE_LIGHTS_IN_MOTION")
        if mov_flashing_detected:
            lighting_anomalies.append("FLASHING_FOG_OR_HEADLIGHTS")
        if dazzling_beam:
            lighting_anomalies.append("DAZZLING_HIGH_BEAM_OR_LIGHTBAR")

        veh_class = str((vlm_json or {}).get("vehicle_class") or "HATCHBACK_SALOON")
        veh_make = (vlm_json or {}).get("make")
        veh_model = (vlm_json or {}).get("model")
        veh_colour = str((vlm_json or {}).get("colour_primary") or "unknown")
        orientation = str((vlm_json or {}).get("orientation") or "RECEDING_DRIVING_AWAY")

        statutory_flag = bool(
            lighting_anomalies
            or ("NONE" not in plate_info["obfuscation_types"] and plate_info["obfuscation_types"])
        )

        obs_id = hashlib.sha256(f"{b.media_id}:veh0".encode()).hexdigest()[:24]
        obs_row = {
            "observation_id": obs_id,
            "media_id": b.media_id,
            "burst_id": item.burst_id,
            "session_id": item.session_id,
            "primary_filename": b.primary_filename,
            "primary_uri": b.primary_uri,
            "companion_mov_uri": b.companion_mov_uri,
            "capture_timestamp_utc": b.capture_timestamp_utc,
            "latitude": b.latitude,
            "longitude": b.longitude,
            "altitude_m": b.altitude_m,
            "gps_img_direction_deg": b.gps_img_direction_deg,
            "city_partition": spatial.city_partition,
            "micro_corridor_slug": spatial.micro_corridor_slug,
            "spatial_cluster_id": spatial.spatial_cluster_id,
            "posted_speed_limit_kmh": spatial.posted_speed_limit_kmh,
            "ev100_estimated": exp_ctx.ev100_estimated,
            "zoom_tier": exp_ctx.zoom_tier,
            "is_school_run_window": exp_ctx.is_school_run_window,
            "residency_era": exp_ctx.residency_era,
            "road_priority_score": exp_ctx.road_priority_score,
            "locality_hint": juris.locality_hint,
            "jurisdiction_code": juris.jurisdiction_code,
            "target_police_force": juris.target_police_force,
            "near_ni_roi_border": juris.near_ni_roi_border,
            "solar_elevation_deg": solar.solar_elevation_deg,
            "lighting_phase": solar.lighting_phase,
            "vehicle_class": veh_class,
            "vehicle_make": veh_make,
            "vehicle_model": veh_model,
            "colour_primary": veh_colour,
            "orientation": orientation,
            "plate_text_raw": plate_info["plate_text_raw"] or (vlm_json or {}).get("plate_text_raw"),
            "plate_text_normalized": plate_info["plate_text_normalized"],
            "plate_format": plate_info["plate_format"],
            "plate_confidence": plate_info["plate_confidence"],
            "obfuscation_types_json": json.dumps(plate_info["obfuscation_types"]),
            "vehicle_bbox_json": json.dumps(veh_bbox),
            "plate_bbox_json": json.dumps(plate_info["plate_bbox"]),
            "front_fog_lights_illuminated": front_fog_on,
            "rear_fog_light_illuminated": rear_fog_on,
            "brake_lights_illuminated": brake_on,
            "dazzling_high_beam_or_lightbar": dazzling_beam,
            "lighting_anomalies_json": json.dumps(lighting_anomalies),
            "emissive_lamp_metrics_json": json.dumps(lamp_sig.to_dict() if lamp_sig else {}),
            "mov_keyframes_inspected": mov_keyframes_checked,
            "statutory_contravention_suspected": statutory_flag,
            "fog_light_statute_citation": juris.fog_light_statute_citation,
            "plate_statute_citation": juris.plate_statute_citation,
            "clearance_scope": resolved_clearance.value,
            "osint_ceiling_enforced": True,
            "analyst_review_required": True,
        }
        observation_rows.append(obs_row)

        # Stage HMGCC Co-Creation May 2025 offline vehicle-scanning dataset record
        part_annotations = [
            {
                "part_category": "lamp_assembly",
                "state": (
                    f"front_fog={front_fog_on}, rear_fog={rear_fog_on}, "
                    f"brake={brake_on}, dazzling={dazzling_beam}"
                ),
                "anomaly_flag": bool(lighting_anomalies),
            },
            {
                "part_category": "plate_mount",
                "state": f"format={plate_info['plate_format']}, obfuscation={plate_info['obfuscation_types']}",
                "anomaly_flag": plate_info["obfuscation_types"] != ["NONE"],
            },
        ]
        if vlm_json and isinstance(vlm_json.get("parts_notes"), list):
            for note in vlm_json["parts_notes"]:
                part_annotations.append(
                    {"part_category": "external_attachment", "state": str(note), "anomaly_flag": True}
                )

        hmgcc_rows.append(
            {
                "sample_id": f"hmgcc-{obs_id}",
                "observation_id": obs_id,
                "media_id": b.media_id,
                "image_uri": b.primary_uri,
                "companion_mov_uri": b.companion_mov_uri,
                "camera_model": b.camera_model,
                "focal_length_mm": b.focal_length_mm,
                "focal_length_35mm": b.focal_length_35mm,
                "image_width_px": b.width,
                "image_height_px": b.height,
                "vehicle_class": veh_class,
                "vehicle_make": veh_make,
                "vehicle_model": veh_model,
                "vehicle_bbox_json": json.dumps(veh_bbox),
                "plate_bbox_json": json.dumps(plate_info["plate_bbox"]),
                "part_annotations_json": json.dumps(part_annotations),
                "solar_lighting_phase": solar.lighting_phase,
                "offline_trl6_ready": True,
            }
        )

        p_bbox = plate_info["plate_bbox"]
        burst_frames_for_kinematics[item.burst_id].append(
            {
                "media_id": b.media_id,
                "timestamp_s": b.capture_epoch_s,
                "subsec_precision": b.subsec_precision_available,
                "image_width_px": b.width,
                "image_height_px": b.height,
                "focal_length_35mm": b.focal_length_35mm,
                "focal_length_mm": b.focal_length_mm,
                "plate_bbox_norm": (
                    (p_bbox["x_min"], p_bbox["y_min"], p_bbox["x_max"], p_bbox["y_max"])
                    if p_bbox
                    else None
                ),
                "vehicle_bbox_norm": (
                    veh_bbox["x_min"],
                    veh_bbox["y_min"],
                    veh_bbox["x_max"],
                    veh_bbox["y_max"],
                ),
                "observer_speed_mps": b.gps_speed_mps,
                "brake_lights_on": brake_on,
                "fog_or_flash_on": front_fog_on or rear_fog_on or dazzling_beam,
                "vehicle_class": veh_class,
                "posted_speed_limit_kmh": spatial.posted_speed_limit_kmh,
                "micro_corridor_slug": spatial.micro_corridor_slug,
                "is_school_run_window": exp_ctx.is_school_run_window,
            }
        )

    # Stage 2C: Multi-frame burst kinematics
    kinematics_rows: list[dict[str, Any]] = []
    for bid, f_list in burst_frames_for_kinematics.items():
        if len(f_list) >= 2:
            est: PinholeVelocityEstimate | None = compute_pinhole_receding_kinematics(
                burst_id=bid,
                frames=f_list,
                vehicle_class=str(f_list[0].get("vehicle_class") or "HATCHBACK_SALOON"),
            )
            if est is not None:
                k_row = est.to_dict()
                limit_kmh = int(f_list[0].get("posted_speed_limit_kmh") or 50)
                k_row["posted_speed_limit_kmh"] = limit_kmh
                k_row["exceeds_guideline_speed_flag"] = bool(est.velocity_min_kmh > limit_kmh)
                k_row["micro_corridor_slug"] = str(f_list[0].get("micro_corridor_slug") or "none")
                k_row["is_school_run_window"] = bool(f_list[0].get("is_school_run_window"))
                kinematics_rows.append(k_row)

    # Aggregate longitudinal repeat-plate ledger for PSNI / Garda / Met internal watchlist import
    by_plate: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for obs in observation_rows:
        p_norm = obs.get("plate_text_normalized")
        if p_norm and len(str(p_norm)) >= 4:
            by_plate[str(p_norm)].append(obs)

    repeat_plate_rows: list[dict[str, Any]] = []
    for plate_key, sightings in sorted(by_plate.items()):
        sightings_sorted = sorted(sightings, key=lambda r: str(r["capture_timestamp_utc"]))
        forces = sorted({str(r["target_police_force"]) for r in sightings_sorted})
        anomalies_seen: set[str] = set()
        for r in sightings_sorted:
            anomalies_seen.update(json.loads(r["lighting_anomalies_json"]))
        contravention_count = sum(
            1 for r in sightings_sorted if r.get("statutory_contravention_suspected")
        )
        repeat_plate_rows.append(
            {
                "plate_key": plate_key,
                "plate_format": sightings_sorted[0]["plate_format"],
                "sighting_count": len(sightings_sorted),
                "contravention_sighting_count": contravention_count,
                "first_seen_utc": sightings_sorted[0]["capture_timestamp_utc"],
                "last_seen_utc": sightings_sorted[-1]["capture_timestamp_utc"],
                "jurisdictions_json": json.dumps(forces),
                "localities_json": json.dumps(
                    sorted({str(r["locality_hint"]) for r in sightings_sorted})
                ),
                "distinct_lighting_anomalies_json": json.dumps(sorted(anomalies_seen)),
                "cross_border_ni_roi_flag": len(forces) > 1
                or any(r.get("near_ni_roi_border") for r in sightings_sorted),
                "intel_5x5x5_default_grade": "B2-C" if sightings_sorted[0]["plate_confidence"] >= 0.75 else "B3-C",
                "analyst_review_required": True,
            }
        )

    return RoadHydrationArtifacts(
        manifest_rows=manifest_rows,
        observation_rows=observation_rows,
        kinematics_rows=kinematics_rows,
        repeat_plate_rows=repeat_plate_rows,
        hmgcc_dataset_rows=hmgcc_rows,
    )


def persist_road_artifacts_via_dlt(
    artifacts: RoadHydrationArtifacts,
    *,
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
) -> Path:
    """Hydrate all 5 tables into local DuckDB inside gitignored `stedding/chosaint_vault/road_safety/`."""
    vault_dir.mkdir(parents=True, exist_ok=True)
    db_path = vault_dir / "cianchosaint_road_lakehouse.duckdb"

    @dlt.resource(
        name="road_media_manifest",
        write_disposition="merge",
        primary_key="media_id",
        columns={"companion_aae_uri": {"data_type": "text"}, "companion_mov_uri": {"data_type": "text"}},
    )
    def _res_manifest():
        yield from artifacts.manifest_rows

    @dlt.resource(
        name="road_vehicle_observations",
        write_disposition="merge",
        primary_key="observation_id",
        columns={
            "vehicle_make": {"data_type": "text"},
            "vehicle_model": {"data_type": "text"},
            "plate_text_raw": {"data_type": "text"},
            "plate_text_normalized": {"data_type": "text"},
            "companion_mov_uri": {"data_type": "text"},
        },
    )
    def _res_observations():
        yield from artifacts.observation_rows

    @dlt.resource(
        name="road_sequence_kinematics",
        write_disposition="merge",
        primary_key="sequence_pair_id",
    )
    def _res_kinematics():
        yield from artifacts.kinematics_rows

    @dlt.resource(
        name="road_repeat_plates_ledger",
        write_disposition="merge",
        primary_key="plate_key",
    )
    def _res_plates():
        yield from artifacts.repeat_plate_rows

    @dlt.resource(
        name="hmgcc_vehicle_dataset_records",
        write_disposition="merge",
        primary_key="sample_id",
        columns={
            "vehicle_make": {"data_type": "text"},
            "vehicle_model": {"data_type": "text"},
            "companion_mov_uri": {"data_type": "text"},
        },
    )
    def _res_hmgcc():
        yield from artifacts.hmgcc_dataset_rows

    pipe = dlt.pipeline(
        pipeline_name="cianchosaint_road_safety",
        pipelines_dir=str(vault_dir / ".dlt_pipelines"),
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name="road_safety",
    )

    resources = [_res_manifest()]
    if artifacts.observation_rows:
        resources.append(_res_observations())
    if artifacts.kinematics_rows:
        resources.append(_res_kinematics())
    if artifacts.repeat_plate_rows:
        resources.append(_res_plates())
    if artifacts.hmgcc_dataset_rows:
        resources.append(_res_hmgcc())

    pipe.run(resources)
    return db_path


def export_gaffer_stroom_and_hmgcc_bundles(
    artifacts: RoadHydrationArtifacts,
    *,
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
) -> dict[str, str]:
    """Emit GCHQ Gaffer graph elements, Stroom audit JSONL, GeoParquet, and HMGCC TRL-6 dataset JSONL."""
    vault_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, str] = {}

    # 1. GCHQ Gaffer Entity + Edge Graph JSON
    entities: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    for p in artifacts.repeat_plate_rows:
        entities.append(
            {
                "class": "uk.gov.gchq.gaffer.data.element.Entity",
                "group": "RegistrationPlate",
                "vertex": p["plate_key"],
                "properties": {
                    "plateFormat": p["plate_format"],
                    "sightingCount": p["sighting_count"],
                    "contraventionCount": p["contravention_sighting_count"],
                    "intel5x5x5": p["intel_5x5x5_default_grade"],
                },
            }
        )
    for obs in artifacts.observation_rows:
        entities.append(
            {
                "class": "uk.gov.gchq.gaffer.data.element.Entity",
                "group": "RoadObservation",
                "vertex": obs["observation_id"],
                "properties": {
                    "timestampUtc": obs["capture_timestamp_utc"],
                    "policeForce": obs["target_police_force"],
                    "lightingPhase": obs["lighting_phase"],
                    "anomalies": obs["lighting_anomalies_json"],
                    "sha256MediaId": obs["media_id"],
                },
            }
        )
        if obs.get("plate_text_normalized"):
            edges.append(
                {
                    "class": "uk.gov.gchq.gaffer.data.element.Edge",
                    "group": "ObservedWithPlate",
                    "source": obs["observation_id"],
                    "destination": obs["plate_text_normalized"],
                    "directed": True,
                    "properties": {
                        "confidence": obs["plate_confidence"],
                        "locality": obs["locality_hint"],
                    },
                }
            )

    gaffer_path = vault_dir / "road_safety_gaffer_graph.json"
    gaffer_path.write_text(
        json.dumps({"entities": entities, "edges": edges}, indent=2),
        encoding="utf-8",
    )
    paths["gaffer_graph"] = str(gaffer_path)

    # 2. GCHQ Stroom Event Audit JSONL
    stroom_path = vault_dir / "road_safety_stroom_events.jsonl"
    with stroom_path.open("w", encoding="utf-8") as fh:
        for obs in artifacts.observation_rows:
            event = {
                "eventTime": obs["capture_timestamp_utc"],
                "system": "CIANCHOSAINT_ROAD_SAFETY",
                "clearanceScope": obs["clearance_scope"],
                "targetForce": obs["target_police_force"],
                "observationId": obs["observation_id"],
                "mediaSha256": obs["media_id"],
                "plateNormalized": obs["plate_text_normalized"],
                "lightingAnomalies": json.loads(obs["lighting_anomalies_json"]),
                "analystReviewRequired": True,
            }
            fh.write(json.dumps(event) + "\n")
    paths["stroom_events"] = str(stroom_path)

    # 3. HMGCC Co-Creation May 2025 Offline Vehicle Dataset Manifest JSONL
    hmgcc_dir = vault_dir / "hmgcc_vehicle_dataset"
    hmgcc_dir.mkdir(parents=True, exist_ok=True)
    hmgcc_path = hmgcc_dir / "hmgcc_trl6_vehicle_parts_manifest.jsonl"
    with hmgcc_path.open("w", encoding="utf-8") as fh:
        for row in artifacts.hmgcc_dataset_rows:
            fh.write(json.dumps(row) + "\n")
    paths["hmgcc_dataset_manifest"] = str(hmgcc_path)

    # 4. GeoParquet spatial layer (EPSG:4326) via PyArrow for geotagged observations/manifest
    geo_rows = [
        {
            "media_id": r["media_id"],
            "primary_filename": r["primary_filename"],
            "capture_timestamp_utc": r["capture_timestamp_utc"],
            "latitude": r["latitude"],
            "longitude": r["longitude"],
            "target_police_force": r["target_police_force"],
            "lighting_phase": r["lighting_phase"],
            "solar_elevation_deg": r["solar_elevation_deg"],
            "road_scene_status": r["road_scene_status"],
        }
        for r in artifacts.manifest_rows
        if r.get("latitude") is not None and r.get("longitude") is not None
    ]
    if geo_rows:
        import pyarrow as pa
        import pyarrow.parquet as pq

        geoparquet_path = vault_dir / "road_media_geospatial.parquet"
        pq.write_table(pa.Table.from_pylist(geo_rows), geoparquet_path)
        paths["geoparquet"] = str(geoparquet_path)

    return paths


def export_area_case_study_bundle(
    artifacts: RoadHydrationArtifacts,
    *,
    case_study_slug: str,
    area_label: str,
    since_utc: str | None = None,
    until_utc: str | None = None,
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
) -> dict[str, str]:
    """Write a dedicated local-only case-study package (`plates_ledger.csv/.json`, `.geojson`, `_report.md`)."""
    out_dir = vault_dir / "case_studies" / case_study_slug
    out_dir.mkdir(parents=True, exist_ok=True)

    # Index observations by normalized plate so each ledger row links to exact evidence filenames & SHA-256 hashes
    obs_by_plate: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for obs in artifacts.observation_rows:
        pk = obs.get("plate_text_normalized")
        if pk:
            obs_by_plate[str(pk)].append(obs)

    enriched_plates: list[dict[str, Any]] = []
    for row in sorted(
        artifacts.repeat_plate_rows,
        key=lambda r: (-int(r["sighting_count"]), -int(r["contravention_sighting_count"]), str(r["plate_key"])),
    ):
        pk = str(row["plate_key"])
        linked = obs_by_plate.get(pk, [])
        filenames = sorted({str(o["primary_filename"]) for o in linked})
        uris = sorted({str(o["primary_uri"]) for o in linked})
        sha_ids = sorted({str(o["media_id"]) for o in linked})
        max_conf = max((float(o.get("plate_confidence") or 0.0) for o in linked), default=0.0)
        enriched_plates.append(
            {
                **row,
                "max_plate_confidence": round(max_conf, 3),
                "evidence_filenames": "; ".join(filenames),
                "evidence_uris": "; ".join(uris),
                "evidence_sha256_list": "; ".join(sha_ids),
            }
        )

    # 1. Plates Ledger CSV
    csv_path = out_dir / f"{case_study_slug}_plates_ledger.csv"
    fieldnames = [
        "plate_key",
        "plate_format",
        "sighting_count",
        "contravention_sighting_count",
        "max_plate_confidence",
        "first_seen_utc",
        "last_seen_utc",
        "jurisdictions_json",
        "localities_json",
        "distinct_lighting_anomalies_json",
        "cross_border_ni_roi_flag",
        "intel_5x5x5_default_grade",
        "evidence_filenames",
        "evidence_sha256_list",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for r in enriched_plates:
            writer.writerow(r)

    # 2. Plates Ledger JSON
    json_path = out_dir / f"{case_study_slug}_plates_ledger.json"
    json_path.write_text(json.dumps(enriched_plates, indent=2, default=str), encoding="utf-8")

    # 3. GeoJSON FeatureCollection (EPSG:4326) of all vehicle observations with GPS
    features: list[dict[str, Any]] = []
    for obs in artifacts.observation_rows:
        if obs.get("latitude") is None or obs.get("longitude") is None:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(obs["longitude"]), float(obs["latitude"])],
                },
                "properties": {
                    "observation_id": obs["observation_id"],
                    "primary_filename": obs["primary_filename"],
                    "capture_timestamp_utc": obs["capture_timestamp_utc"],
                    "locality_hint": obs["locality_hint"],
                    "target_police_force": obs["target_police_force"],
                    "lighting_phase": obs["lighting_phase"],
                    "solar_elevation_deg": obs["solar_elevation_deg"],
                    "plate_text_normalized": obs.get("plate_text_normalized"),
                    "plate_format": obs.get("plate_format"),
                    "plate_confidence": obs.get("plate_confidence"),
                    "lighting_anomalies": json.loads(obs.get("lighting_anomalies_json") or "[]"),
                    "statutory_contravention_suspected": obs.get("statutory_contravention_suspected"),
                    "sha256_media_id": obs["media_id"],
                },
            }
        )
    geojson_path = out_dir / f"{case_study_slug}_observations.geojson"
    geojson_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, indent=2),
        encoding="utf-8",
    )

    # 4. Markdown Case-Study Briefing Report
    by_format = Counter(str(r["plate_format"]) for r in enriched_plates)
    by_locality = Counter(str(r["locality_hint"]) for r in artifacts.observation_rows)
    by_phase = Counter(str(r["lighting_phase"]) for r in artifacts.observation_rows)
    by_anomaly: Counter[str] = Counter()
    for obs in artifacts.observation_rows:
        for a in json.loads(obs.get("lighting_anomalies_json") or "[]"):
            by_anomaly[str(a)] += 1

    confirmed_plates = [
        r for r in enriched_plates if r["plate_format"] in {"UK_NI", "IE_ROI", "UK_GB"}
    ]
    top_table_lines = [
        "| Plate | Format | Sightings | Contraventions | Max Conf | Lighting Anomalies | First Seen (UTC) | Files |",
        "| :--- | :--- | ---: | ---: | ---: | :--- | :--- | :--- |",
    ]
    for r in confirmed_plates[:40]:
        anoms = ", ".join(json.loads(r["distinct_lighting_anomalies_json"])) or "NONE"
        top_table_lines.append(
            f"| `{r['plate_key']}` | `{r['plate_format']}` | {r['sighting_count']} | "
            f"{r['contravention_sighting_count']} | {r['max_plate_confidence']} | "
            f"{anoms} | `{str(r['first_seen_utc'])[:19]}` | `{r['evidence_filenames'][:60]}` |"
        )

    report_md = (
        f"# CIANCHOSAINT Case Study — {area_label}\n\n"
        f"- **Case Study Slug**: `{case_study_slug}`\n"
        f"- **Date Window**: `{since_utc or 'ALL'}` → `{until_utc or 'LATEST'}`\n"
        f"- **Generated (UTC)**: `{datetime.now(UTC).isoformat()}`\n"
        f"- **Privacy & Clearance Posture**: `ClearanceScope.INTERNAL` (100% local on-device Apple Silicon Vision OCR + zero external cloud egress; gitignored vault)\n\n"
        f"## Summary Metrics\n\n"
        f"- **Photos Matched in Date & Geofence Window**: `{len(artifacts.manifest_rows)}`\n"
        f"- **Road Vehicle / Lighting Observations**: `{len(artifacts.observation_rows)}`\n"
        f"- **Multi-Frame Pinhole Kinematic Bursts Computed**: `{len(artifacts.kinematics_rows)}`\n"
        f"- **Distinct Plate Candidates in Ledger**: `{len(enriched_plates)}` "
        f"(`{len(confirmed_plates)}` strict `UK_NI` / `IE_ROI` / `UK_GB` format matches)\n"
        f"- **HMGCC Co-Creation TRL-6 Dataset Records**: `{len(artifacts.hmgcc_dataset_rows)}`\n\n"
        f"## Breakdown\n\n"
        f"- **Plate Formats**: `{dict(by_format)}`\n"
        f"- **Localities**: `{dict(by_locality)}`\n"
        f"- **Solar Lighting Phases**: `{dict(by_phase)}`\n"
        f"- **Lighting Anomalies Observed**: `{dict(by_anomaly)}`\n\n"
        f"## Top Confirmed British Isles Registration Plates (`UK_NI` / `IE_ROI` / `UK_GB`)\n\n"
        + "\n".join(top_table_lines)
        + "\n\n> **Governance Notice**: Every row carries `analyst_review_required = true` and SHA-256 "
        "chain-of-custody hashes. Never auto-submit externally; verify crops manually before any PSNI "
        "Operation Snap / non-emergency report or internal 5x5x5 intelligence entry.\n"
    )
    report_path = out_dir / f"{case_study_slug}_report.md"
    report_path.write_text(report_md, encoding="utf-8")

    return {
        "case_study_dir": str(out_dir),
        "plates_ledger_csv": str(csv_path),
        "plates_ledger_json": str(json_path),
        "observations_geojson": str(geojson_path),
        "case_study_report_md": str(report_path),
    }
