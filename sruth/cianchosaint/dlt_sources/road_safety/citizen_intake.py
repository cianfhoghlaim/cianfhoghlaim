"""Generalised Citizen Photo + Brief Description Intake Pipeline (Zero Firecrawl, Zero Auto-Submit).

Turns ANY citizen-captured photo of a vehicle / license plate + a brief witness description
(e.g., laser pointer shone from inside a vehicle, daytime fog lights blaring, constant brake riding,
school-zone speeding, obfuscated plate, coordinated convoy) into:

1. A canonical, SHA-256 chain-of-custody-hashed DuckDB record in
   `road_safety.citizen_incident_reports` (`cianchosaint_road_lakehouse.duckdb`) via `dlt` merge.
2. A hybrid Vector + FTS searchable record in LanceDB (`cianchosaint_citizen_incidents`).
3. A non-auto-submitting, human-reviewed draft report packet routed to the correct authority
   (`PSNI`, `AN_GARDA_SIOCHANA`, or `MET_POLICE`) under `stedding/chosaint_vault/road_safety/dossiers/public/`.
4. The applicable 7-stage statutory investigation roadmap (UK England & Wales / Northern Ireland /
   Republic of Ireland) with hard `osint_ceiling_enforced = True` (citizen stops at Stage 0).
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import lancedb
import pyarrow as pa
from sruth.cianchosaint.agents.cianchosaint.security import (
    ClearanceScope,
    normalize_clearance_scope,
)

from .official_policy_scraper import (
    _deterministic_text_embedding,
    search_official_policing_policies,
)
from .photo_ingest_adapters import (
    MediaBundleRecord,
    _batch_mdls_metadata,
    _extract_bundle_metadata,
    compute_sha256,
    render_image_to_jpeg_bytes,
)
from .pipeline import (
    DEFAULT_ROAD_VAULT_DIR,
    _try_vlm_endpoint_extract,
    classify_british_isles_plate,
    run_local_apple_vision_ocr_batch,
)
from .solar_and_jurisdiction import (
    assign_city_and_cluster,
    compute_exposure_and_school_context,
    compute_solar_lighting_context,
    resolve_british_isles_jurisdiction,
)
from .statutory_investigation_chain import (
    SERIOUS_ESCALATION_OFFENCES,
    build_statutory_investigation_roadmap,
    classify_witness_description_offences,
)

_RE_PLATE_INLINE = re.compile(
    r"\b("
    r"[0-9]{2,3}[\s-]?(?:CW|CN|CE|C|DL|D|GY|G|KE|KK|KY|LD|LH|LK|LM|LS|MH|MN|MO|OY|RN|SO|TN|TS|T|WD|WH|WX|WW)[\s-]?[0-9]{1,6}"
    r"|[A-Z]{1,2}Z[\s-]?[0-9]{1,4}"
    r"|[A-Z]{2}[0-9]{2}[\s-]?[A-Z]{3}"
    r")\b"
)

_PORTAL_URLS: dict[str, str] = {
    "PSNI": "https://www.psni.police.uk/report",
    "AN_GARDA_SIOCHANA": "https://www.garda.ie/en/trafficwatchreport/",
    "MET_POLICE": "https://www.met.police.uk/ro/report/rti/rti-beta-2.1/report-a-road-traffic-incident/",
}


def _extract_single_bundle(photo_path: Path) -> MediaBundleRecord:
    """Extract deterministic Stage-0 EXIF/GPS/camera metadata for a single photo file in O(1) time."""
    resolved = photo_path.expanduser().resolve()
    if not resolved.is_file():
        msg = f"Photo file not found: {resolved}"
        raise FileNotFoundError(msg)

    stat = resolved.stat()
    mdls_map = _batch_mdls_metadata([resolved], batch_size=1)
    meta = _extract_bundle_metadata(resolved, mdls_map.get(resolved), include_gps=True)
    mov_companion = resolved.with_suffix(".MOV")
    if not mov_companion.is_file():
        mov_companion = resolved.with_suffix(".mov")
    aae_companion = resolved.with_suffix(".AAE")
    if not aae_companion.is_file():
        aae_companion = resolved.with_suffix(".aae")

    is_sc = bool(meta.get("is_screen_capture_flag"))
    triage_kind = (
        "SCREENSHOT_OR_GRAPHIC"
        if is_sc
        else ("CAMERA_LIVE_PHOTO_PAIR" if mov_companion.is_file() else "CAMERA_PHOTO")
    )
    return MediaBundleRecord(
        media_id=compute_sha256(resolved),
        stem_key=resolved.stem.upper(),
        primary_filename=resolved.name,
        primary_uri=str(resolved),
        primary_ext=resolved.suffix.lower(),
        file_size_bytes=stat.st_size,
        companion_mov_uri=str(mov_companion) if mov_companion.is_file() else None,
        companion_aae_uri=str(aae_companion) if aae_companion.is_file() else None,
        triage_kind=triage_kind,
        is_screenshot=is_sc,
        is_optical_camera_capture=not is_sc,
        has_gps=meta.get("latitude") is not None and meta.get("longitude") is not None,
        capture_timestamp_utc=str(meta["capture_timestamp_utc"]),
        capture_epoch_s=float(meta["capture_epoch_s"]),
        subsec_precision_available=bool(meta.get("subsec_precision_available")),
        latitude=meta.get("latitude"),
        longitude=meta.get("longitude"),
        altitude_m=meta.get("altitude_m"),
        gps_speed_mps=meta.get("gps_speed_mps"),
        gps_img_direction_deg=meta.get("gps_img_direction_deg"),
        camera_make=str(meta.get("camera_make") or ""),
        camera_model=str(meta.get("camera_model") or ""),
        focal_length_mm=meta.get("focal_length_mm"),
        focal_length_35mm=meta.get("focal_length_35mm"),
        exposure_time_s=meta.get("exposure_time_s"),
        f_number=meta.get("f_number"),
        iso=meta.get("iso"),
        width=int(meta.get("width") or 0),
        height=int(meta.get("height") or 0),
        source_adapter="single_photo_intake",
    )


def _extract_plate_from_description(description: str) -> dict[str, Any] | None:
    """Fallback: extract a British Isles plate mentioned directly in the witness description."""
    match = _RE_PLATE_INLINE.search((description or "").upper())
    if not match:
        return None
    raw = match.group(1).strip()
    norm = re.sub(r"[^A-Z0-9]", "", raw)
    fmt = "UK_GB"
    if re.match(r"^[0-9]{2,3}", norm):
        fmt = "IE_ROI"
    elif "Z" in norm[:3]:
        fmt = "UK_NI"
    return {
        "plate_text_raw": raw,
        "plate_text_normalized": norm,
        "plate_format": fmt,
        "plate_confidence": 0.75,
        "plate_bbox": None,
        "obfuscation_types": ["NONE"],
    }


def _infer_cross_border(jurisdiction_code: str, plate_format: str, near_border: bool) -> bool:
    if near_border:
        return True
    if jurisdiction_code == "UK-NIR" and plate_format == "IE_ROI":
        return True
    return jurisdiction_code == "IE" and plate_format in {"UK_NI", "UK_GB"}


def ingest_single_citizen_photo_incident(
    *,
    photo_path: str | Path,
    witness_description: str,
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
    clearance_scope: str | ClearanceScope = ClearanceScope.INTERNAL,
    use_apple_vision: bool = True,
    enable_vlm_http: bool = False,
    jurisdiction_override: str | None = None,
    write_dossier: bool = True,
) -> dict[str, Any]:
    """Generalise one citizen photo + brief witness description into DuckDB, LanceDB & a draft dossier.

    Hard legal guardrails:
    - `osint_ceiling_enforced = True`: never attempts keeper/social-media lookups.
    - `auto_submitted = False` & `analyst_review_required = True`: never submits forms automatically.
    - Zero Firecrawl usage; zero external cloud egress under `ClearanceScope.INTERNAL`.
    """
    active_scope = normalize_clearance_scope(clearance_scope)
    p = Path(photo_path).expanduser().resolve()
    bundle = _extract_single_bundle(p)

    # 1. Solar, jurisdiction, and city/corridor resolution
    solar = compute_solar_lighting_context(
        bundle.latitude,
        bundle.longitude,
        bundle.capture_timestamp_utc,
    )
    juris = resolve_british_isles_jurisdiction(bundle.latitude, bundle.longitude)
    jurisdiction_code = jurisdiction_override.upper() if jurisdiction_override else juris.jurisdiction_code
    if jurisdiction_override:
        if jurisdiction_code == "IE":
            target_force = "AN_GARDA_SIOCHANA"
            portal_name = "An Garda Síochána Traffic Watch"
        elif jurisdiction_code == "UK-NIR":
            target_force = "PSNI"
            portal_name = "PSNI Online Crime & Road-Traffic Reporting"
        else:
            target_force = "MET_POLICE"
            portal_name = "Metropolitan Police RoadSafe London / RTI Portal"
    else:
        target_force = juris.target_police_force
        portal_name = juris.force_display_name

    city_ctx = assign_city_and_cluster(bundle.latitude, bundle.longitude)
    school_ctx = compute_exposure_and_school_context(
        exposure_time_s=bundle.exposure_time_s,
        f_number=bundle.f_number,
        iso=bundle.iso,
        focal_length_35mm=bundle.focal_length_35mm,
        capture_timestamp_utc=bundle.capture_timestamp_utc,
        micro_corridor_slug=city_ctx.micro_corridor_slug,
    )

    # 2. Plate OCR (Apple Silicon Vision offline) + optional local Gemma 4 VLM
    ocr_boxes: list[dict[str, Any]] = []
    if use_apple_vision:
        ocr_map = run_local_apple_vision_ocr_batch([p], batch_size=1, max_workers=1)
        ocr_boxes = ocr_map.get(str(p), [])

    plate_info = classify_british_isles_plate(ocr_boxes)
    plate_source = "apple_vision_ocr" if plate_info.get("plate_text_normalized") else "none"

    if not plate_info.get("plate_text_normalized"):
        desc_plate = _extract_plate_from_description(witness_description)
        if desc_plate:
            plate_info = desc_plate
            plate_source = "witness_description"

    vlm_result: dict[str, Any] | None = None
    if enable_vlm_http:
        jpeg_bytes = render_image_to_jpeg_bytes(p)
        if jpeg_bytes:
            vlm_result = _try_vlm_endpoint_extract(
                jpeg_bytes,
                clearance=active_scope,
                prompt_context=f"solar_phase={solar.lighting_phase}; witness={witness_description[:240]}",
            )
        if vlm_result and vlm_result.get("plate_text_raw") and not plate_info.get("plate_text_normalized"):
            raw_v = str(vlm_result["plate_text_raw"]).strip().upper()
            plate_info["plate_text_raw"] = raw_v
            plate_info["plate_text_normalized"] = re.sub(r"[^A-Z0-9]", "", raw_v)
            plate_info["plate_format"] = str(vlm_result.get("plate_format") or "PARTIAL_BLURRED")
            plate_source = "local_vlm"

    # 3. Offence classification & 7-stage statutory roadmap
    offence_types = classify_witness_description_offences(witness_description)
    if (
        "ILLEGAL_DAYTIME_FOG_LIGHTS" in offence_types
        and solar.lighting_phase not in {"DAYLIGHT", "CIVIL_TWILIGHT"}
    ):
        # Keep the witness-reported offence, and annotate lighting phase accurately
        pass
    if (
        city_ctx.micro_corridor_slug == "galway_cookes_corner_st_endas_shantalla"
        and "SCHOOL_ZONE_SPEEDING" not in offence_types
        and "speed" in (witness_description or "").lower()
    ):
        offence_types.append("SCHOOL_ZONE_SPEEDING")

    cross_border = _infer_cross_border(
        jurisdiction_code,
        str(plate_info.get("plate_format") or "NONE_VISIBLE"),
        juris.near_ni_roi_border,
    )
    roadmap = build_statutory_investigation_roadmap(
        jurisdiction_code,
        offence_types=offence_types,
        cross_border=cross_border,
    )

    serious_escalation = any(o in SERIOUS_ESCALATION_OFFENCES for o in offence_types)
    has_laser = "LASER_POINTER_FROM_VEHICLE" in offence_types
    severity = "CRITICAL_ENDANGERMENT" if has_laser else ("HIGH" if serious_escalation else "STANDARD_TRAFFIC")

    # Retrieve relevant official policy excerpts from LanceDB if indexed
    policy_query = f"{jurisdiction_code} {' '.join(offence_types)} {witness_description[:160]}"
    policy_hits = search_official_policing_policies(
        policy_query,
        vault_dir=vault_dir,
        limit=4,
    )

    # 4. Canonical incident record
    now_iso = datetime.now(UTC).isoformat()
    incident_seed = f"{bundle.media_id}|{witness_description.strip().lower()}|{jurisdiction_code}"
    incident_id = f"inc_{hashlib.sha256(incident_seed.encode('utf-8')).hexdigest()[:16]}"

    record: dict[str, Any] = {
        "incident_id": incident_id,
        "media_id": bundle.media_id,
        "primary_filename": bundle.primary_filename,
        "primary_uri": bundle.primary_uri,
        "capture_timestamp_utc": bundle.capture_timestamp_utc,
        "ingested_at_utc": now_iso,
        "latitude": bundle.latitude,
        "longitude": bundle.longitude,
        "has_gps": bundle.has_gps,
        "jurisdiction_code": jurisdiction_code,
        "target_police_force": target_force,
        "portal_name": portal_name,
        "portal_url": _PORTAL_URLS.get(target_force, _PORTAL_URLS["PSNI"]),
        "locality_hint": juris.locality_hint,
        "city_region": city_ctx.city_partition,
        "corridor_id": city_ctx.micro_corridor_slug,
        "school_zone_active": school_ctx.is_school_run_window,
        "solar_lighting_phase": solar.lighting_phase,
        "solar_elevation_deg": solar.solar_elevation_deg,
        "plate_text_raw": plate_info.get("plate_text_raw"),
        "plate_text_normalized": plate_info.get("plate_text_normalized"),
        "plate_format": plate_info.get("plate_format") or "NONE_VISIBLE",
        "plate_confidence": float(plate_info.get("plate_confidence") or 0.0),
        "plate_source": plate_source,
        "obfuscation_types_json": json.dumps(plate_info.get("obfuscation_types") or ["NONE"]),
        "witness_description": witness_description.strip(),
        "offence_types_json": json.dumps(offence_types),
        "severity": severity,
        "serious_escalation_triggered": serious_escalation,
        "laser_pointer_involved": has_laser,
        "cross_border_cooperation_recommended": cross_border,
        "fog_light_statute_citation": juris.fog_light_statute_citation,
        "plate_statute_citation": juris.plate_statute_citation,
        "clearance_scope": active_scope.value,
        "osint_ceiling_enforced": True,
        "public_citizen_stops_at_stage": 0,
        "auto_submitted": False,
        "analyst_review_required": True,
        "statutory_roadmap_json": json.dumps(roadmap),
        "policy_citations_json": json.dumps(
            [
                {
                    "policy_id": h.get("policy_id"),
                    "title": h.get("title"),
                    "source_url": h.get("source_url"),
                }
                for h in policy_hits
            ]
        ),
    }

    # 5. Persist via dlt into DuckDB (`road_safety.citizen_incident_reports`)
    vault_dir.mkdir(parents=True, exist_ok=True)
    db_path = vault_dir / "cianchosaint_road_lakehouse.duckdb"

    @dlt.resource(
        name="citizen_incident_reports",
        write_disposition="merge",
        primary_key="incident_id",
    )
    def _res_incidents():
        yield record

    pipe = dlt.pipeline(
        pipeline_name="cianchosaint_citizen_intake",
        pipelines_dir=str(vault_dir / ".dlt_pipelines"),
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name="road_safety",
    )
    pipe.run([_res_incidents()])

    # 6. Index into LanceDB (`cianchosaint_citizen_incidents`) for hybrid Vector + FTS search
    lance_dir = vault_dir / "lancedb"
    lance_dir.mkdir(parents=True, exist_ok=True)
    ldb = lancedb.connect(str(lance_dir))
    search_blob = (
        f"{incident_id} | {target_force} | {jurisdiction_code} | {city_ctx.city_partition} | "
        f"{plate_info.get('plate_text_normalized') or 'UNREAD_PLATE'} | "
        f"{' '.join(offence_types)} | {witness_description}"
    )
    lance_row = {
        "incident_id": incident_id,
        "media_id": bundle.media_id,
        "capture_timestamp_utc": bundle.capture_timestamp_utc,
        "jurisdiction_code": jurisdiction_code,
        "target_police_force": target_force,
        "plate_text_normalized": str(plate_info.get("plate_text_normalized") or ""),
        "severity": severity,
        "offence_types_json": record["offence_types_json"],
        "witness_description": witness_description.strip(),
        "search_text": search_blob,
        "vector": _deterministic_text_embedding(search_blob, dim=256),
    }
    schema = pa.schema(
        [
            pa.field("incident_id", pa.string()),
            pa.field("media_id", pa.string()),
            pa.field("capture_timestamp_utc", pa.string()),
            pa.field("jurisdiction_code", pa.string()),
            pa.field("target_police_force", pa.string()),
            pa.field("plate_text_normalized", pa.string()),
            pa.field("severity", pa.string()),
            pa.field("offence_types_json", pa.string()),
            pa.field("witness_description", pa.string()),
            pa.field("search_text", pa.string()),
            pa.field("vector", pa.list_(pa.float32(), 256)),
        ]
    )
    table_name = "cianchosaint_citizen_incidents"
    if table_name in ldb.table_names():
        tbl = ldb.open_table(table_name)
        tbl.delete(f"incident_id = '{incident_id}'")
        tbl.add([lance_row])
    else:
        tbl = ldb.create_table(table_name, data=[lance_row], schema=schema)
    with contextlib.suppress(Exception):
        tbl.create_fts_index("search_text", replace=True)

    # 7. Write non-auto-submitting human-reviewed draft report dossier
    saved_json_path: str | None = None
    saved_md_path: str | None = None
    if write_dossier:
        dossier_dir = vault_dir / "dossiers" / "public"
        dossier_dir.mkdir(parents=True, exist_ok=True)
        json_path = dossier_dir / f"citizen_incident_{incident_id}.json"
        md_path = dossier_dir / f"citizen_incident_{incident_id}.md"
        dossier_payload = {
            **record,
            "offence_types": offence_types,
            "statutory_roadmap": roadmap,
            "policy_citations": policy_hits,
            "vlm_enrichment": vlm_result,
        }
        json_path.write_text(json.dumps(dossier_payload, indent=2, default=str), encoding="utf-8")

        stages_md = "\n".join(
            f"{s['stage_number']}. **{s['stage_name']}** (`{s['actor']}`, Public lawful: `{s['lawful_for_public']}`) — "
            f"{s['statutory_authority']}"
            for s in roadmap["stages"]
        )
        md_path.write_text(
            f"# Draft Citizen Road-Safety Incident Report (`{target_force}`)\n\n"
            f"- **Incident ID**: `{incident_id}`\n"
            f"- **Auto-Submitted**: `False` (Human citizen review & manual official portal upload required)\n"
            f"- **Official Portal**: {record['portal_url']}\n"
            f"- **OSINT Legal Ceiling Enforced**: `True` (Public citizen workflow terminates at Stage 0)\n"
            f"- **Evidence SHA-256**: `{bundle.media_id}`\n"
            f"- **Source Photo**: `{bundle.primary_filename}`\n"
            f"- **Capture Timestamp (UTC)**: `{bundle.capture_timestamp_utc}`\n"
            f"- **Jurisdiction / Locality**: `{jurisdiction_code}` — {juris.locality_hint} (`{city_ctx.city_partition}`)\n"
            f"- **Solar Phase**: `{solar.lighting_phase}` (`{solar.solar_elevation_deg}` deg)\n"
            f"- **Detected Plate**: `{plate_info.get('plate_text_raw') or 'NONE_VISIBLE'}` "
            f"(`{plate_info.get('plate_format')}`, source=`{plate_source}`)\n"
            f"- **Classified Offences**: `{', '.join(offence_types)}` (Severity: `{severity}`)\n\n"
            f"## Witness Description\n\n{witness_description.strip()}\n\n"
            f"## Behind-the-Scenes Statutory Investigation Chain ({roadmap.get('jurisdiction_code', jurisdiction_code)})\n\n"
            f"{stages_md}\n",
            encoding="utf-8",
        )
        saved_json_path = str(json_path)
        saved_md_path = str(md_path)

    return {
        "incident_id": incident_id,
        "media_id": bundle.media_id,
        "capture_timestamp_utc": bundle.capture_timestamp_utc,
        "jurisdiction_code": jurisdiction_code,
        "target_police_force": target_force,
        "portal_url": record["portal_url"],
        "locality_hint": juris.locality_hint,
        "city_region": city_ctx.city_partition,
        "corridor_id": city_ctx.micro_corridor_slug,
        "solar_lighting_phase": solar.lighting_phase,
        "solar_elevation_deg": solar.solar_elevation_deg,
        "plate_text_raw": plate_info.get("plate_text_raw"),
        "plate_text_normalized": plate_info.get("plate_text_normalized"),
        "plate_format": plate_info.get("plate_format"),
        "plate_source": plate_source,
        "offence_types": offence_types,
        "severity": severity,
        "serious_escalation_triggered": serious_escalation,
        "laser_pointer_involved": has_laser,
        "cross_border_cooperation_recommended": cross_border,
        "osint_ceiling_enforced": True,
        "public_citizen_stops_at_stage": 0,
        "auto_submitted": False,
        "analyst_review_required": True,
        "duckdb_path": str(db_path),
        "lancedb_table": table_name,
        "saved_json_path": saved_json_path,
        "saved_markdown_path": saved_md_path,
        "statutory_roadmap": roadmap,
        "policy_citations": [
            {
                "policy_id": h.get("policy_id"),
                "title": h.get("title"),
                "source_url": h.get("source_url"),
            }
            for h in policy_hits
        ],
    }


__all__ = ["ingest_single_citizen_photo_incident"]
