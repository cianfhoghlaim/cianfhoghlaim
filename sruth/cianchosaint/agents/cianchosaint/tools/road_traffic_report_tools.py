"""Google ADK 2.16 HITL-Guarded Road-Safety, Citizen Reporting, Force 5x5x5 & HMGCC Dataset Tools.

Integrates:
- Citizen reporting automation (`draft_public_road_traffic_report`): wraps `psni_form_fill`,
  `garda_form_fill`, and `met_form_fill` behind ADK 2.16 `@require_hitl_confirmation`, attaching
  solar-elevation daylight proof, statutory lighting/plate citations, monocular pinhole velocity
  intervals, and SHA-256 chain-of-custody hashes — strictly without auto-submitting.
- Internal force roads-policing & intelligence case study (`ingest_force_watchlist_observation`):
  enforces `ClearanceScope.INTERNAL` / `RESTRICTED` (zero cloud egress) + `@require_hitl_confirmation`,
  emitting a 5x5x5 intelligence record and GCHQ Gaffer / Stroom watchlist entry for PSNI,
  An Garda Siochana, or the Metropolitan Police.
- Long-running batch directory hydration (`start_batch_photo_hydration_ticket` / `check_hydration_ticket`)
  backed by `LongRunningStore`.
- Hybrid DuckDB + Lance Namespace query (`query_road_safety_lakehouse`) and HMGCC Co-Creation
  May 2025 TRL-6 offline vehicle-component dataset query (`query_hmgcc_vehicle_dataset`).
"""
from __future__ import annotations

import asyncio
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
from sruth.cianchosaint.cocoindex_flows.cianchosaint.road_safety_index import (
    search_road_observations_hybrid,
)

from ..security import (
    ClearanceScope,
    ClearanceViolationError,
    normalize_clearance_scope,
    require_clearance_scope,
    require_hitl_confirmation,
)
from .garda_form_fill import garda_form_fill
from .long_running import LongRunningStore
from .met_form_fill import met_form_fill
from .psni_form_fill import psni_form_fill

DEFAULT_ROAD_VAULT_DIR = Path(
    os.getenv(
        "CIANCHOSAINT_ROAD_VAULT_DIR",
        "/Users/cianmacandeisigh/dev/stedding/chosaint_vault/road_safety",
    )
)

_HYDRATION_TICKET_STORE: LongRunningStore | None = None


def _get_ticket_store(vault_dir: Path = DEFAULT_ROAD_VAULT_DIR) -> LongRunningStore:
    global _HYDRATION_TICKET_STORE
    if _HYDRATION_TICKET_STORE is None:
        vault_dir.mkdir(parents=True, exist_ok=True)
        _HYDRATION_TICKET_STORE = LongRunningStore(str(vault_dir / "hydration_tickets.sqlite"))
    return _HYDRATION_TICKET_STORE


def _lookup_observation_and_kinematics(
    observation_id: str,
    *,
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    db_path = vault_dir / "cianchosaint_road_lakehouse.duckdb"
    if not db_path.exists():
        return None, None

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        cur = con.execute(
            "SELECT * FROM road_safety.road_vehicle_observations WHERE observation_id = ? LIMIT 1",
            [observation_id],
        )
        row = cur.fetchone()
        if not row:
            return None, None
        cols = [d[0] for d in cur.description]
        obs = dict(zip(cols, row, strict=False))

        kin = None
        try:
            k_cur = con.execute(
                "SELECT * FROM road_safety.road_sequence_kinematics WHERE burst_id = ? LIMIT 1",
                [obs.get("burst_id")],
            )
            k_row = k_cur.fetchone()
            if k_row:
                k_cols = [d[0] for d in k_cur.description]
                kin = dict(zip(k_cols, k_row, strict=False))
        except duckdb.Error:
            kin = None
        return obs, kin
    except duckdb.Error:
        return None, None
    finally:
        con.close()


async def query_road_safety_lakehouse(
    query: str,
    police_force: str | None = None,
    only_contraventions: bool = False,
    since_utc: str | None = None,
    until_utc: str | None = None,
    locality_contains: str | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    """Search the CIANCHOSAINT Road-Safety Lakehouse (Lance Namespace hybrid Vector+FTS + DuckDB repeat ledger).

    Args:
        query: Registration mark (e.g. 'AAZ 1234', '241G') or natural-language lighting/vehicle query
            (e.g. 'daytime front fog lights constant brake lights').
        police_force: Optional filter ('PSNI', 'AN_GARDA_SIOCHANA', 'MET_POLICE').
        only_contraventions: If True, filter to observations with statutory lighting or plate anomalies.
        since_utc: Optional ISO lower date bound (e.g. '2026-10-30').
        until_utc: Optional ISO upper date bound.
        locality_contains: Optional case-insensitive locality substring (e.g. 'Bangor', 'Down').
        limit: Max observations returned.
    """
    hits = search_road_observations_hybrid(
        query,
        lance_dir=DEFAULT_ROAD_VAULT_DIR / "lancedb",
        police_force=police_force,
        limit=max(limit * 4, 40),
    )
    if only_contraventions:
        hits = [h for h in hits if h.get("statutory_contravention_suspected")]
    if since_utc:
        hits = [h for h in hits if str(h.get("capture_timestamp_utc") or "") >= since_utc]
    if until_utc:
        hits = [h for h in hits if str(h.get("capture_timestamp_utc") or "") <= f"{until_utc}T23:59:59"]
    if locality_contains:
        needle = locality_contains.strip().lower()
        hits = [h for h in hits if needle in str(h.get("locality_hint") or "").lower()]
    hits = hits[:limit]

    repeat_summary: list[dict[str, Any]] = []
    db_path = DEFAULT_ROAD_VAULT_DIR / "cianchosaint_road_lakehouse.duckdb"
    if db_path.exists():
        con = duckdb.connect(str(db_path), read_only=True)
        try:
            cur = con.execute(
                """
                SELECT plate_key, plate_format, sighting_count, contravention_sighting_count,
                       jurisdictions_json, distinct_lighting_anomalies_json, intel_5x5x5_default_grade
                FROM road_safety.road_repeat_plates_ledger
                ORDER BY sighting_count DESC, contravention_sighting_count DESC
                LIMIT 10
                """
            )
            cols = [d[0] for d in cur.description]
            repeat_summary = [dict(zip(cols, r, strict=False)) for r in cur.fetchall()]
        except duckdb.Error:
            repeat_summary = []
        finally:
            con.close()

    return {
        "query": query,
        "police_force_filter": police_force,
        "hit_count": len(hits),
        "observations": hits,
        "top_repeat_plates_ledger": repeat_summary,
    }


@require_hitl_confirmation(
    action_label="Draft Public Police Road-Traffic Report Dossier",
    reason=(
        "Generates a citizen non-emergency road-traffic report dossier (PSNI / An Garda Siochana / "
        "Metropolitan Police) containing registration mark, GPS coordinates, timestamp, solar "
        "daylight proof, and SHA-256 evidence hashes. Never auto-submits externally."
    ),
)
async def draft_public_road_traffic_report(
    observation_id: str,
    additional_witness_notes: str = "",
    reporter_name: str | None = None,
    reporter_contact: str | None = None,
    vault_dir_override: str | None = None,
) -> dict[str, Any]:
    """Generate a human-reviewed draft public road-traffic report routed to PSNI, Garda, or Met Police."""
    vault = Path(vault_dir_override) if vault_dir_override else DEFAULT_ROAD_VAULT_DIR
    obs, kin = _lookup_observation_and_kinematics(observation_id, vault_dir=vault)
    if obs is None:
        return {
            "status": "not_found",
            "observation_id": observation_id,
            "message": "Observation ID not found in road_safety.duckdb; run hydration first.",
        }

    anomalies = json.loads(obs.get("lighting_anomalies_json") or "[]")
    obfuscations = json.loads(obs.get("obfuscation_types_json") or "[]")
    plate_display = obs.get("plate_text_raw") or obs.get("plate_text_normalized") or "OBFUSCATED/UNREADABLE"
    veh_desc = (
        f"Registration: {plate_display} ({obs.get('plate_format')}); "
        f"Class: {obs.get('vehicle_class')}; Colour: {obs.get('colour_primary')}; "
        f"Make/Model: {obs.get('vehicle_make') or 'Unknown'} {obs.get('vehicle_model') or ''}".strip()
    )

    kin_narrative = ""
    if kin:
        kin_narrative = (
            f" Multi-frame monocular pinhole kinematics ({kin['frame_count_used']} frames over "
            f"{kin['dt_seconds']}s, f_px={kin['focal_length_px']}, ref={kin['reference_kind']}): "
            f"range {kin['range_start_m']}m -> {kin['range_end_m']}m ({kin['motion_direction']}), "
            f"estimated speed {kin['velocity_est_kmh']} km/h ({kin['velocity_est_mph']} mph, "
            f"interval [{kin['velocity_min_kmh']}, {kin['velocity_max_kmh']}] km/h), "
            f"constant_brakes_across_frames={kin['constant_brake_lights_across_frames']}, "
            f"flashing_lamps_across_frames={kin['flashing_lamps_across_frames']}."
        )

    evidence_narrative = (
        f"Photographic road-safety observation captured at {obs['capture_timestamp_utc']} "
        f"in {obs['locality_hint']} (EXIF SHA-256: {obs['media_id']}). "
        f"Astronomical solar phase: {obs['lighting_phase']} (solar elevation {obs['solar_elevation_deg']} deg). "
        f"Observed lighting anomalies: {anomalies or ['NONE']}; plate obfuscation indicators: {obfuscations}. "
        f"Applicable lighting law: {obs['fog_light_statute_citation']} "
        f"Applicable plate law: {obs['plate_statute_citation']}."
        + kin_narrative
        + (f" Witness notes: {additional_witness_notes}" if additional_witness_notes else "")
    )

    force = str(obs.get("target_police_force") or "PSNI")
    loc_str = (
        f"{obs['locality_hint']} ({obs['latitude']:.5f}, {obs['longitude']:.5f})"
        if obs.get("latitude") is not None and obs.get("longitude") is not None
        else str(obs["locality_hint"])
    )

    if force == "AN_GARDA_SIOCHANA":
        portal_form = await garda_form_fill(
            location=loc_str,
            time=str(obs["capture_timestamp_utc"]),
            description=evidence_narrative,
            vehicle_reg=str(plate_display),
            reporter_name=reporter_name,
            reporter_contact=reporter_contact,
            hitl_confirmed=True,
        )
    elif force == "MET_POLICE":
        portal_form = await met_form_fill(
            incident_type="road_incident",
            location=loc_str,
            time=str(obs["capture_timestamp_utc"]),
            description=evidence_narrative,
            vehicle_details=veh_desc,
            reporter_name=reporter_name,
            reporter_contact=reporter_contact,
            hitl_confirmed=True,
        )
    else:
        portal_form = await psni_form_fill(
            incident_type="road_incident",
            location=loc_str,
            time=str(obs["capture_timestamp_utc"]),
            description=evidence_narrative,
            vehicle_details=veh_desc,
            reporter_name=reporter_name,
            reporter_contact=reporter_contact,
            near_border=bool(obs.get("near_ni_roi_border")),
            hitl_confirmed=True,
        )

    dossier_dir = vault / "dossiers" / "public"
    dossier_dir.mkdir(parents=True, exist_ok=True)
    packet = {
        "dossier_kind": "PUBLIC_CITIZEN_ROAD_TRAFFIC_REPORT_DRAFT",
        "auto_submitted": False,
        "analyst_review_required": True,
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "observation_id": observation_id,
        "target_police_force": force,
        "chain_of_custody": {
            "primary_uri": obs["primary_uri"],
            "companion_mov_uri": obs.get("companion_mov_uri"),
            "sha256_media_id": obs["media_id"],
            "capture_timestamp_utc": obs["capture_timestamp_utc"],
        },
        "portal_form_payload": portal_form,
        "kinematics": kin,
    }
    json_path = dossier_dir / f"draft_report_{force.lower()}_{observation_id}.json"
    md_path = dossier_dir / f"draft_report_{force.lower()}_{observation_id}.md"
    json_path.write_text(json.dumps(packet, indent=2, default=str), encoding="utf-8")
    md_path.write_text(
        f"# Draft Citizen Road-Traffic Report ({force})\n\n"
        f"- **Portal**: {portal_form['submission_url']}\n"
        f"- **Auto-Submitted**: `False` (Manual citizen review & portal upload required)\n"
        f"- **Observation ID**: `{observation_id}`\n"
        f"- **Evidence SHA-256**: `{obs['media_id']}`\n"
        f"- **Timestamp (UTC)**: `{obs['capture_timestamp_utc']}`\n"
        f"- **Location**: `{loc_str}`\n"
        f"- **Vehicle & Plate**: {veh_desc}\n"
        f"- **Solar Phase**: `{obs['lighting_phase']}` (`{obs['solar_elevation_deg']}` deg)\n"
        f"- **Lighting Anomalies**: `{anomalies}`\n\n"
        f"## Prepared Statement & Statutory Citations\n\n{evidence_narrative}\n",
        encoding="utf-8",
    )
    packet["saved_json_path"] = str(json_path)
    packet["saved_markdown_path"] = str(md_path)
    return packet


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Record Internal Police 5x5x5 Watchlist & Gaffer Intelligence Entry",
    reason=(
        "Appends a 5x5x5 graded road-policing intelligence record to the internal force repeat-plate "
        "watchlist (PSNI Centralized Digital Intelligence / Garda Roads Policing / Met Vision Zero). "
        "Requires ClearanceScope.INTERNAL or RESTRICTED (zero cloud egress)."
    ),
)
async def ingest_force_watchlist_observation(
    observation_id: str,
    source_evaluation_5x5x5: str = "B",
    intel_evaluation_5x5x5: str = "2",
    handling_code_5x5x5: str = "C",
    officer_unit: str = "Roads Policing / Centralized Digital Intelligence",
    clearance_scope: str | None = None,
    vault_dir_override: str | None = None,
) -> dict[str, Any]:
    """Case-study tool for PSNI, An Garda Siochana, or Met Police officers operating air-gapped."""
    active_scope = normalize_clearance_scope(clearance_scope)
    if active_scope == ClearanceScope.PUBLIC:
        msg = (
            "ingest_force_watchlist_observation requires ClearanceScope.INTERNAL or RESTRICTED "
            "(100% air-gapped local Gemma 4 / DPA 2018 Part 3 & NPCC OSINT guardrails)."
        )
        raise ClearanceViolationError(
            msg
        )

    vault = Path(vault_dir_override) if vault_dir_override else DEFAULT_ROAD_VAULT_DIR
    obs, kin = _lookup_observation_and_kinematics(observation_id, vault_dir=vault)
    if obs is None:
        return {"status": "not_found", "observation_id": observation_id}

    force_dir = vault / "dossiers" / "internal_force"
    force_dir.mkdir(parents=True, exist_ok=True)
    grade = f"{source_evaluation_5x5x5}{intel_evaluation_5x5x5}-{handling_code_5x5x5}"

    record = {
        "record_type": "INTERNAL_FORCE_5X5X5_ROAD_INTELLIGENCE",
        "clearance_scope": active_scope.value,
        "zero_cloud_egress_enforced": True,
        "statutory_guardrails": [
            "Data Protection Act 2018 Part 3 (Law Enforcement Processing) / Irish DPA 2018 LED",
            "NPCC Open Source Investigation Guidance (Level 1/2 overt evidential intake; RIPA DSA required before persistent named-individual tracking)",
            "PSNI McCullough Review (September 2025) centralized digital intelligence compliance",
        ],
        "grading_5x5x5": grade,
        "officer_unit": officer_unit,
        "target_police_force": obs["target_police_force"],
        "observation_id": observation_id,
        "plate_text_normalized": obs.get("plate_text_normalized"),
        "plate_format": obs.get("plate_format"),
        "lighting_anomalies": json.loads(obs.get("lighting_anomalies_json") or "[]"),
        "kinematics": kin,
        "evidence_sha256": obs["media_id"],
        "recorded_at_utc": datetime.now(UTC).isoformat(),
    }
    out_path = force_dir / f"intel_5x5x5_{obs['target_police_force'].lower()}_{observation_id}.json"
    out_path.write_text(json.dumps(record, indent=2, default=str), encoding="utf-8")
    record["saved_intel_path"] = str(out_path)
    return record


@require_clearance_scope(ClearanceScope.INTERNAL)
async def query_hmgcc_vehicle_dataset(
    only_anomalies: bool = False,
    limit: int = 20,
) -> dict[str, Any]:
    """Inspect curated vehicle-component & pinhole-calibrated records for the May 2025 HMGCC Co-Creation TRL-6 offline assistant."""
    db_path = DEFAULT_ROAD_VAULT_DIR / "cianchosaint_road_lakehouse.duckdb"
    if not db_path.exists():
        return {"sample_count": 0, "samples": []}

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        cur = con.execute(
            """
            SELECT sample_id, observation_id, camera_model, focal_length_mm, focal_length_35mm,
                   image_width_px, image_height_px, vehicle_class, vehicle_make, vehicle_model,
                   part_annotations_json, solar_lighting_phase, offline_trl6_ready
            FROM road_safety.hmgcc_vehicle_dataset_records
            LIMIT ?
            """,
            [limit * 2],
        )
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, r, strict=False)) for r in cur.fetchall()]
        if only_anomalies:
            rows = [
                r
                for r in rows
                if any(
                    p.get("anomaly_flag")
                    for p in json.loads(r.get("part_annotations_json") or "[]")
                )
            ]
        return {"sample_count": len(rows[:limit]), "samples": rows[:limit]}
    except duckdb.Error:
        return {"sample_count": 0, "samples": []}
    finally:
        con.close()


async def start_batch_photo_hydration_ticket(
    source_dir: str = "/Users/cianmacandeisigh/Documents/iphone",
    sample_limit: int = 100,
    clearance_scope: str = "internal",
) -> dict[str, Any]:
    """Start an asynchronous `LongRunningStore` ticket to hydrate an Image Capture photo export."""
    store = _get_ticket_store()
    ticket = store.create(max_age_seconds=3600.0)

    async def _worker() -> None:
        from sruth.cianchosaint.dlt_sources.road_safety.pipeline import (
            export_gaffer_stroom_and_hmgcc_bundles,
            persist_road_artifacts_via_dlt,
            run_road_safety_extraction,
        )

        try:
            artifacts = await asyncio.to_thread(
                run_road_safety_extraction,
                source_dir=source_dir,
                clearance_scope=clearance_scope,
                limit=None if sample_limit <= 0 else sample_limit,
            )
            db_path = await asyncio.to_thread(persist_road_artifacts_via_dlt, artifacts)
            exports = await asyncio.to_thread(export_gaffer_stroom_and_hmgcc_bundles, artifacts)
            store.complete(
                ticket,
                json.dumps(
                    {
                        "manifest_total": len(artifacts.manifest_rows),
                        "observations": len(artifacts.observation_rows),
                        "kinematics": len(artifacts.kinematics_rows),
                        "duckdb_path": str(db_path),
                        "exports": exports,
                    }
                ),
            )
        except Exception as exc:  # noqa: BLE001
            store.cancel(ticket, str(exc))

    asyncio.create_task(_worker())
    return {
        "ticket": ticket,
        "status": "pending",
        "source_dir": source_dir,
        "clearance_scope": clearance_scope,
    }


async def check_batch_photo_hydration_ticket(ticket: str) -> dict[str, Any]:
    """Check the status of a `LongRunningStore` batch photo hydration ticket."""
    rec = _get_ticket_store().get(ticket)
    return rec or {"ticket": ticket, "status": "not_found"}


async def ingest_citizen_photo_incident(
    photo_path: str,
    witness_description: str,
    jurisdiction_override: str | None = None,
    use_apple_vision: bool = True,
    vault_dir_override: str | None = None,
) -> dict[str, Any]:
    """Generalise a citizen photo + brief witness description into DuckDB + LanceDB + a draft report dossier.

    Hard legal guardrails:
    - Never submits forms automatically (`auto_submitted = False`, `analyst_review_required = True`).
    - Strictly enforces the public OSINT ceiling (`osint_ceiling_enforced = True`, citizen stops at Stage 0).
    """
    from sruth.cianchosaint.dlt_sources.road_safety.citizen_intake import (
        ingest_single_citizen_photo_incident,
    )

    vault = Path(vault_dir_override) if vault_dir_override else DEFAULT_ROAD_VAULT_DIR
    return await asyncio.to_thread(
        ingest_single_citizen_photo_incident,
        photo_path=photo_path,
        witness_description=witness_description,
        vault_dir=vault,
        use_apple_vision=use_apple_vision,
        enable_vlm_http=False,
        jurisdiction_override=jurisdiction_override,
        write_dossier=True,
    )


async def explain_statutory_investigation_chain(
    jurisdiction_code: str,
    offence_types: list[str] | None = None,
    witness_description: str = "",
    cross_border: bool = False,
    vault_dir_override: str | None = None,
) -> dict[str, Any]:
    """Explain the lawful 7-stage Plate -> Registered Keeper -> Driver -> Social Media Group statutory chain.

    Covers England & Wales (`UK-ENG`), Northern Ireland (`UK-NIR` / PSNI), and Republic of Ireland
    (`IE` / An Garda Síochána), enriched with official statutory policy hits from LanceDB.
    """
    from sruth.cianchosaint.dlt_sources.road_safety.official_policy_scraper import (
        search_official_policing_policies,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.statutory_investigation_chain import (
        build_statutory_investigation_roadmap,
        classify_witness_description_offences,
    )

    resolved_offences = list(offence_types or [])
    if witness_description.strip():
        for code in classify_witness_description_offences(witness_description):
            if code not in resolved_offences:
                resolved_offences.append(code)

    roadmap = build_statutory_investigation_roadmap(
        jurisdiction_code,
        offence_types=resolved_offences or None,
        cross_border=cross_border,
    )
    vault = Path(vault_dir_override) if vault_dir_override else DEFAULT_ROAD_VAULT_DIR
    policy_query = f"{jurisdiction_code} {' '.join(resolved_offences)} {witness_description[:160]}".strip()
    policy_hits = await asyncio.to_thread(
        search_official_policing_policies,
        policy_query or jurisdiction_code,
        vault_dir=vault,
        limit=5,
    )
    return {
        **roadmap,
        "official_policy_hits": [
            {
                "policy_id": h.get("policy_id"),
                "title": h.get("title"),
                "jurisdiction_code": h.get("jurisdiction_code"),
                "source_url": h.get("source_url"),
                "verified_digest": h.get("verified_digest"),
            }
            for h in policy_hits
        ],
    }


PUBLIC_ROAD_REPORTING_TOOLS = [
    query_road_safety_lakehouse,
    ingest_citizen_photo_incident,
    explain_statutory_investigation_chain,
    draft_public_road_traffic_report,
    start_batch_photo_hydration_ticket,
    check_batch_photo_hydration_ticket,
]

INTERNAL_FORCE_ROAD_INTEL_TOOLS = [
    query_road_safety_lakehouse,
    ingest_citizen_photo_incident,
    explain_statutory_investigation_chain,
    ingest_force_watchlist_observation,
    draft_public_road_traffic_report,
    query_hmgcc_vehicle_dataset,
    start_batch_photo_hydration_ticket,
    check_batch_photo_hydration_ticket,
]

HMGCC_OFFLINE_VEHICLE_TOOLS = [
    query_hmgcc_vehicle_dataset,
    query_road_safety_lakehouse,
]

__all__ = [
    "HMGCC_OFFLINE_VEHICLE_TOOLS",
    "INTERNAL_FORCE_ROAD_INTEL_TOOLS",
    "PUBLIC_ROAD_REPORTING_TOOLS",
    "check_batch_photo_hydration_ticket",
    "draft_public_road_traffic_report",
    "explain_statutory_investigation_chain",
    "ingest_citizen_photo_incident",
    "ingest_force_watchlist_observation",
    "query_hmgcc_vehicle_dataset",
    "query_road_safety_lakehouse",
    "start_batch_photo_hydration_ticket",
]
