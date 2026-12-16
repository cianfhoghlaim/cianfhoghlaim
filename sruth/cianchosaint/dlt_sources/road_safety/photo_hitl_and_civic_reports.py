"""CIANCHOSAINT Photo, License-Plate & Civic-Defect HITL Workbench Engine + Municipal Report Drafter.

Provides the zero-egress Zone-B Python backend for `/cianchosaint-workbench`:
1. Full-directory photo queue over `road_safety.photo_library_catalog` (all ~9,057 photos in
   `/Users/cianmacandeisigh/Documents/iphone`, LEFT JOINed with `road_vehicle_observations` and
   `photo_human_annotations`).
2. On-demand Local Unsloth Studio Gemma 4 VLM (`:8888`) + Apple Silicon `Vision` OCR analysis
   extracting license plates, road-safety anomalies, and civic infrastructure defects
   (`torn_open_electricity_box`, `crash_damaged_railing`, etc.).
3. Human-in-the-loop writeback of confirmed/edited license plates, preset & arbitrary custom
   user tags, civic defect classifications, and drawn bounding boxes into DuckDB
   (`road_safety.photo_human_annotations`, `road_vehicle_observations`, `road_repeat_plates_ledger`)
   and LanceDB (`cianchosaint_citizen_incidents`).
4. Non-auto-submitting (`auto_submitted = False`) GPS-routed council & utility hazard report
   draft generator for Galway City Council, ESB Networks, DfI Roads (`nidirect`), NIE Networks,
   Belfast City Council, Ards & North Down Borough Council, and Donegal County Council.
"""
from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import httpx
import lancedb
import pyarrow as pa
from cianfhoghlaim.model_registry import MODEL_REGISTRY
from sruth.cianchosaint.agents.cianchosaint.security import (
    ClearanceScope,
    ClearanceViolationError,
    is_local_unsloth_endpoint,
)

from .official_policy_scraper import _deterministic_text_embedding
from .photo_ingest_adapters import compute_sha256, render_image_to_jpeg_bytes
from .pipeline import (
    DEFAULT_ROAD_VAULT_DIR,
    _discover_local_gemma4_model,
    _resolve_unsloth_api_key,
    classify_british_isles_plate,
    run_local_apple_vision_ocr_batch,
)
from .solar_and_jurisdiction import (
    assign_city_and_cluster,
    resolve_british_isles_jurisdiction,
)

PRESET_TRIAGE_TAGS: tuple[dict[str, str], ...] = (
    {"tag": "torn_open_electricity_box", "category": "civic_utility", "label": "Torn-Open Electricity Box"},
    {"tag": "crash_damaged_railing", "category": "civic_council", "label": "Crash-Damaged Railing / Barrier"},
    {"tag": "damaged_road_sign", "category": "civic_council", "label": "Damaged / Obscured Road Sign"},
    {"tag": "pothole_footpath_hazard", "category": "civic_council", "label": "Carriageway / Footpath Hazard"},
    {"tag": "street_lighting_outage", "category": "civic_council", "label": "Street Lighting Outage"},
    {"tag": "daytime_fog_lights", "category": "policing", "label": "Illegal Daytime Fog Lights"},
    {"tag": "constant_brake_lights", "category": "policing", "label": "Constant / Faulty Brake Lights"},
    {"tag": "school_zone_speeding", "category": "policing", "label": "School-Zone Speeding"},
    {"tag": "laser_pointer_hazard", "category": "policing", "label": "Laser Pointer From Vehicle"},
    {"tag": "obfuscated_plate", "category": "policing", "label": "Obfuscated / Illegal Plate"},
    {"tag": "conlig_a21_corridor", "category": "ulster_case", "label": "A21 Bangor Rd / Conlig Corridor"},
    {"tag": "galway_shantalla_hill", "category": "galway_case", "label": "Galway Cooke's Corner / Shantalla"},
)

MUNICIPAL_UTILITY_PORTALS: tuple[dict[str, Any], ...] = (
    {
        "authority_id": "ESB_NETWORKS_DANGEROUS_PLANT",
        "authority_name": "ESB Networks (24/7 Dangerous Electrical Situation / Open Street Cabinet)",
        "jurisdiction_code": "IE",
        "cities": ["galway_city", "dublin", "donegal", "cavan", "monaghan", "other_location"],
        "defect_types": ["TORN_OPEN_ELECTRICITY_BOX", "torn_open_electricity_box"],
        "portal_url": "https://www.esbnetworks.ie/outages-updates/report-a-dangerous-situation",
        "emergency_phone": "1800 372 999 / +353 21 2382410",
        "contact_email": "esbnetworks@esb.ie",
        "statutory_basis": "Electricity Regulation Act 1999 & ESB Networks Public Safety Duty",
        "instructions": (
            "For any torn-open electricity pillar, meter box, or exposed live street cabinet in the Republic of Ireland, "
            "call ESB Networks 24/7 Emergency Helpline (1800 372 999) immediately and attach GPS coordinates, "
            "Eircode/street name, timestamp, and photo evidence."
        ),
    },
    {
        "authority_id": "GALWAY_CITY_COUNCIL_ROADS",
        "authority_name": "Galway City Council — Roads & Transportation Maintenance Section",
        "jurisdiction_code": "IE",
        "cities": ["galway_city"],
        "defect_types": [
            "CRASH_DAMAGED_RAILING_OR_BARRIER",
            "crash_damaged_railing",
            "DAMAGED_OR_OBSCURED_ROAD_SIGN",
            "damaged_road_sign",
            "UNREPAIRED_CARRIAGEWAY_OR_FOOTPATH_HAZARD",
            "pothole_footpath_hazard",
            "STREET_LIGHTING_OUTAGE",
            "street_lighting_outage",
        ],
        "portal_url": "https://www.galwaycity.ie/services/roads-and-transport",
        "secondary_portal_url": "https://www.fixyourstreet.ie/",
        "emergency_phone": "091 536400",
        "contact_email": "roads@galwaycity.ie",
        "statutory_basis": "Roads Act 1993 (Ireland) — Local Authority Road Maintenance & Safety Duty",
        "instructions": (
            "Email roads@galwaycity.ie or submit via fixyourstreet.ie / Galway City Council Customer Service (091 536400) "
            "with exact GPS pin, street/junction name (e.g. Cooke's Corner / St. Enda's Rd / Shantalla Rd), timestamp, "
            "and high-resolution photo of unrepaired crash-damaged railings or footpath hazards."
        ),
    },
    {
        "authority_id": "NIE_NETWORKS_EMERGENCY",
        "authority_name": "NIE Networks — Dangerous Electrical Equipment & Open Street Cabinets (NI)",
        "jurisdiction_code": "UK-NIR",
        "cities": ["belfast_city", "bangor_co_down", "derry_strabane", "newry_armagh", "other_location"],
        "defect_types": ["TORN_OPEN_ELECTRICITY_BOX", "torn_open_electricity_box"],
        "portal_url": "https://www.nienetworks.co.uk/help-advice/report-a-fault",
        "emergency_phone": "03457 643 643",
        "contact_email": "customerrelations@nienetworks.co.uk",
        "statutory_basis": "Electricity (Northern Ireland) Order 1992 — Public Electrical Safety",
        "instructions": (
            "For any torn-open electricity box, pillar, or damaged substation cabinet in Northern Ireland (Belfast, Bangor, "
            "Newtownards, Conlig), report immediately to NIE Networks 24/7 Fault Line on 03457 643 643 with exact GPS pin, "
            "street name, and timestamped photo."
        ),
    },
    {
        "authority_id": "DFI_ROADS_NIDIRECT",
        "authority_name": "Department for Infrastructure (DfI Roads NI) via nidirect Report a Fault",
        "jurisdiction_code": "UK-NIR",
        "cities": ["belfast_city", "bangor_co_down", "derry_strabane", "newry_armagh", "other_location"],
        "defect_types": [
            "CRASH_DAMAGED_RAILING_OR_BARRIER",
            "crash_damaged_railing",
            "DAMAGED_OR_OBSCURED_ROAD_SIGN",
            "damaged_road_sign",
            "UNREPAIRED_CARRIAGEWAY_OR_FOOTPATH_HAZARD",
            "pothole_footpath_hazard",
            "STREET_LIGHTING_OUTAGE",
            "street_lighting_outage",
        ],
        "portal_url": "https://www.nidirect.gov.uk/services/report-road-fault-or-obstruction",
        "emergency_phone": "0300 200 7899 (24/7 DfI Roads Emergency Obstruction/Hazard)",
        "contact_email": "dfiroads.eastern@infrastructure-ni.gov.uk",
        "statutory_basis": "Roads (Northern Ireland) Order 1993 — DfI Statutory Road Authority",
        "instructions": (
            "In Northern Ireland, public road crash barriers, pedestrian guardrails, road signs, street lighting, and "
            "potholes are maintained by DfI Roads (not local councils). Submit via nidirect.gov.uk Report a Road Fault "
            "with exact GPS coordinates, corridor/junction (e.g. A21 Bangor Rd Conlig or Belfast arterial), and photo."
        ),
    },
    {
        "authority_id": "BELFAST_CITY_COUNCIL",
        "authority_name": "Belfast City Council — Street Cleansing, Parks & Amenity Hazards",
        "jurisdiction_code": "UK-NIR",
        "cities": ["belfast_city"],
        "defect_types": ["ILLEGAL_DUMPING_OR_OBSTRUCTION"],
        "portal_url": "https://www.belfastcity.gov.uk/report",
        "emergency_phone": "028 9027 0230",
        "contact_email": "generalenquiries@belfastcity.gov.uk",
        "statutory_basis": "Local Government Act (Northern Ireland) 2014",
        "instructions": (
            "Report council-owned park railings, litter/fly-tipping obstructions, or public amenity damage to Belfast City "
            "Council online portal with GPS coordinates and timestamped photo."
        ),
    },
    {
        "authority_id": "ARDS_AND_NORTH_DOWN_COUNCIL",
        "authority_name": "Ards and North Down Borough Council — Public Amenity & Coastal Hazards",
        "jurisdiction_code": "UK-NIR",
        "cities": ["bangor_co_down"],
        "defect_types": ["ILLEGAL_DUMPING_OR_OBSTRUCTION"],
        "portal_url": "https://www.ardsandnorthdown.gov.uk/resident/report-it",
        "emergency_phone": "0300 013 3333",
        "contact_email": "enquiries@ardsandnorthdown.gov.uk",
        "statutory_basis": "Local Government Act (Northern Ireland) 2014",
        "instructions": (
            "Report council-managed promenade/park barrier damage or obstructions in Bangor, Conlig, Holywood, or "
            "Newtownards via Ards & North Down Report-It (use DfI Roads nidirect for public carriageway guardrails)."
        ),
    },
    {
        "authority_id": "DONEGAL_COUNTY_COUNCIL_ROADS",
        "authority_name": "Donegal County Council — Roads & Transportation Service",
        "jurisdiction_code": "IE",
        "cities": ["donegal"],
        "defect_types": [
            "CRASH_DAMAGED_RAILING_OR_BARRIER",
            "crash_damaged_railing",
            "DAMAGED_OR_OBSCURED_ROAD_SIGN",
            "damaged_road_sign",
            "UNREPAIRED_CARRIAGEWAY_OR_FOOTPATH_HAZARD",
            "pothole_footpath_hazard",
        ],
        "portal_url": "https://www.donegalcoco.ie/services/roadstransport/",
        "secondary_portal_url": "https://www.fixyourstreet.ie/",
        "emergency_phone": "074 915 3900",
        "contact_email": "info@donegalcoco.ie",
        "statutory_basis": "Roads Act 1993 (Ireland)",
        "instructions": (
            "Report damaged crash barriers, signage, or carriageway defects along Donegal N13/N14/N15 cross-border "
            "corridors to Donegal County Council Roads Service (074 915 3900) or via fixyourstreet.ie."
        ),
    },
)


def _db_path(vault_dir: Path = DEFAULT_ROAD_VAULT_DIR) -> Path:
    vault_dir.mkdir(parents=True, exist_ok=True)
    return vault_dir / "cianchosaint_road_lakehouse.duckdb"


def ensure_hitl_and_civic_tables(vault_dir: Path = DEFAULT_ROAD_VAULT_DIR) -> Path:
    """Create `photo_human_annotations`, `civic_defect_report_drafts`, and `municipal_utility_portals` if absent."""
    dbp = _db_path(vault_dir)
    con = duckdb.connect(str(dbp))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS road_safety")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS road_safety.photo_human_annotations (
                media_id VARCHAR PRIMARY KEY,
                primary_uri VARCHAR NOT NULL,
                primary_filename VARCHAR NOT NULL,
                capture_timestamp_utc VARCHAR,
                latitude DOUBLE,
                longitude DOUBLE,
                city_partition VARCHAR,
                micro_corridor_slug VARCHAR,
                plate_text_raw VARCHAR,
                plate_text_confirmed VARCHAR,
                plate_format_confirmed VARCHAR,
                plate_status VARCHAR NOT NULL,
                custom_tags_json VARCHAR NOT NULL,
                civic_defect_types_json VARCHAR NOT NULL,
                drawn_bboxes_json VARCHAR NOT NULL,
                vlm_model_used VARCHAR,
                vlm_analysis_json VARCHAR,
                reviewer_note VARCHAR,
                updated_at_utc VARCHAR NOT NULL
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS road_safety.civic_defect_report_drafts (
                defect_report_id VARCHAR PRIMARY KEY,
                media_id VARCHAR NOT NULL,
                primary_filename VARCHAR NOT NULL,
                evidence_sha256 VARCHAR NOT NULL,
                capture_timestamp_utc VARCHAR,
                latitude DOUBLE,
                longitude DOUBLE,
                jurisdiction_code VARCHAR NOT NULL,
                city_partition VARCHAR NOT NULL,
                locality_hint VARCHAR NOT NULL,
                defect_type VARCHAR NOT NULL,
                authority_id VARCHAR NOT NULL,
                authority_name VARCHAR NOT NULL,
                portal_url VARCHAR NOT NULL,
                emergency_phone VARCHAR,
                contact_email VARCHAR,
                reviewer_note VARCHAR,
                auto_submitted BOOLEAN NOT NULL,
                saved_json_path VARCHAR,
                saved_markdown_path VARCHAR,
                created_at_utc VARCHAR NOT NULL
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS road_safety.municipal_utility_portals (
                authority_id VARCHAR PRIMARY KEY,
                authority_name VARCHAR NOT NULL,
                jurisdiction_code VARCHAR NOT NULL,
                cities_json VARCHAR NOT NULL,
                defect_types_json VARCHAR NOT NULL,
                portal_url VARCHAR NOT NULL,
                emergency_phone VARCHAR,
                contact_email VARCHAR,
                statutory_basis VARCHAR,
                instructions VARCHAR
            )
            """
        )
        for p in MUNICIPAL_UTILITY_PORTALS:
            con.execute(
                """
                INSERT OR REPLACE INTO road_safety.municipal_utility_portals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    p["authority_id"],
                    p["authority_name"],
                    p["jurisdiction_code"],
                    json.dumps(p["cities"]),
                    json.dumps(p["defect_types"]),
                    p["portal_url"],
                    p.get("emergency_phone"),
                    p.get("contact_email"),
                    p.get("statutory_basis"),
                    p.get("instructions"),
                ],
            )
    finally:
        con.close()
    return dbp


def probe_unsloth_vlm_status() -> dict[str, Any]:
    """Live-probe local Unsloth Studio VLM (`:8888/v1/models`) enforcing zero external egress."""
    base_url = os.getenv("UNSLOTH_BASE_URL", "http://127.0.0.1:8888/v1").rstrip("/")
    local_ok = is_local_unsloth_endpoint(base_url)
    fallback_model = MODEL_REGISTRY.resolve("text_llm", "fallback_light")
    if not local_ok:
        return {
            "online": False,
            "local_only_enforced": True,
            "base_url": base_url,
            "error": f"Non-local endpoint blocked by ClearanceScope.INTERNAL: {base_url}",
            "loaded_models": [],
            "active_vision_model": fallback_model,
        }

    api_key = _resolve_unsloth_api_key()
    try:
        with httpx.Client(timeout=1.5) as client:
            resp = client.get(
                f"{base_url}/models",
                headers={"Authorization": f"Bearer {api_key}"},
            )
            if resp.status_code == 200:
                models = [str(m.get("id") or "") for m in resp.json().get("data", []) if m.get("id")]
                active = _discover_local_gemma4_model(base_url, api_key)
                return {
                    "online": True,
                    "local_only_enforced": True,
                    "base_url": base_url,
                    "loaded_models": models,
                    "active_vision_model": active,
                    "fallback_note": "Local Unsloth Studio Gemma 4 VLM online (zero cloud egress).",
                }
            return {
                "online": False,
                "local_only_enforced": True,
                "base_url": base_url,
                "http_status": resp.status_code,
                "loaded_models": [],
                "active_vision_model": fallback_model,
                "fallback_note": "Unsloth Studio returned non-200; offline Apple Vision OCR remains active.",
            }
    except Exception:
        return {
            "online": False,
            "local_only_enforced": True,
            "base_url": base_url,
            "loaded_models": [],
            "active_vision_model": fallback_model,
            "fallback_note": (
                "Unsloth Studio (:8888) currently offline — start Unsloth Studio with Gemma 4 to enable "
                "live VLM suggestions; offline Apple Vision OCR + manual tagging are fully active."
            ),
        }


def _strip_file_scheme(uri: str) -> str:
    return uri[7:] if uri.startswith("file://") else uri


def list_photo_triage_queue(
    *,
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
    city: str | None = None,
    corridor: str | None = None,
    optical_only: bool = False,
    has_plate_only: bool = False,
    review_status: str | None = None,  # "all" | "unreviewed" | "reviewed" | "civic_defect"
    tag: str | None = None,
    search: str | None = None,
    limit: int = 60,
    offset: int = 0,
) -> dict[str, Any]:
    """Return a paginated, filterable queue across ALL cataloged photos + human annotations + OCR plates."""
    dbp = ensure_hitl_and_civic_tables(vault_dir)
    con = duckdb.connect(str(dbp), read_only=True)
    try:
        tables = {
            r[0]
            for r in con.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'road_safety'"
            ).fetchall()
        }
        if "photo_library_catalog" not in tables:
            return {
                "total_catalog_photos": 0,
                "filtered_total": 0,
                "items": [],
                "city_counts": {},
                "tag_counts": {},
                "preset_tags": list(PRESET_TRIAGE_TAGS),
                "unsloth_status": probe_unsloth_vlm_status(),
            }

        has_obs = "road_vehicle_observations" in tables
        obs_cte = (
            """
            obs_latest AS (
                SELECT
                    primary_uri,
                    ANY_VALUE(plate_text_raw) AS obs_plate_raw,
                    ANY_VALUE(plate_text_normalized) AS obs_plate_norm,
                    ANY_VALUE(plate_format) AS obs_plate_format,
                    ANY_VALUE(plate_confidence) AS obs_plate_conf,
                    ANY_VALUE(plate_bbox_json) AS obs_plate_bbox_json,
                    ANY_VALUE(lighting_anomalies_json) AS obs_lighting_json,
                    ANY_VALUE(target_police_force) AS obs_police_force
                FROM road_safety.road_vehicle_observations
                GROUP BY primary_uri
            )
            """
            if has_obs
            else """
            obs_latest AS (
                SELECT
                    CAST(NULL AS VARCHAR) AS primary_uri,
                    CAST(NULL AS VARCHAR) AS obs_plate_raw,
                    CAST(NULL AS VARCHAR) AS obs_plate_norm,
                    CAST(NULL AS VARCHAR) AS obs_plate_format,
                    CAST(0.0 AS DOUBLE) AS obs_plate_conf,
                    CAST(NULL AS VARCHAR) AS obs_plate_bbox_json,
                    CAST('[]' AS VARCHAR) AS obs_lighting_json,
                    CAST(NULL AS VARCHAR) AS obs_police_force
                WHERE FALSE
            )
            """
        )

        where_clauses: list[str] = ["1=1"]
        params: list[Any] = []

        if city and city != "all":
            where_clauses.append("c.city_partition = ?")
            params.append(city)
        if corridor and corridor != "all":
            where_clauses.append("c.micro_corridor_slug = ?")
            params.append(corridor)
        if optical_only:
            where_clauses.append("c.is_optical_camera_capture = TRUE")
        if has_plate_only:
            where_clauses.append(
                "(COALESCE(a.plate_text_confirmed, o.obs_plate_norm, '') <> '')"
            )
        if review_status == "unreviewed":
            where_clauses.append("a.media_id IS NULL")
        elif review_status == "reviewed":
            where_clauses.append("a.media_id IS NOT NULL")
        elif review_status == "civic_defect":
            where_clauses.append(
                "(COALESCE(a.civic_defect_types_json, '[]') <> '[]' AND COALESCE(a.civic_defect_types_json, '[]') <> '[\"NONE_OBSERVED\"]')"
            )
        if tag and tag != "all":
            where_clauses.append("LOWER(COALESCE(a.custom_tags_json, '[]')) LIKE ?")
            params.append(f"%{tag.strip().lower()}%")
        if search and search.strip():
            needle = f"%{search.strip().lower()}%"
            where_clauses.append(
                "("
                "LOWER(c.primary_filename) LIKE ? OR "
                "LOWER(COALESCE(c.locality_hint, '')) LIKE ? OR "
                "LOWER(COALESCE(a.plate_text_confirmed, o.obs_plate_raw, '')) LIKE ? OR "
                "LOWER(COALESCE(a.custom_tags_json, '')) LIKE ? OR "
                "LOWER(COALESCE(a.reviewer_note, '')) LIKE ?"
                ")"
            )
            params.extend([needle, needle, needle, needle, needle])

        where_sql = " AND ".join(where_clauses)

        total_catalog = int(
            con.execute("SELECT COUNT(*) FROM road_safety.photo_library_catalog").fetchone()[0]
        )
        city_counts = {
            str(r[0] or "unknown"): int(r[1])
            for r in con.execute(
                "SELECT city_partition, COUNT(*) FROM road_safety.photo_library_catalog GROUP BY city_partition ORDER BY COUNT(*) DESC"
            ).fetchall()
        }
        annotated_count = int(
            con.execute("SELECT COUNT(*) FROM road_safety.photo_human_annotations").fetchone()[0]
        )
        civic_draft_count = int(
            con.execute("SELECT COUNT(*) FROM road_safety.civic_defect_report_drafts").fetchone()[0]
        )

        # Compute tag facets from saved human annotations
        tag_counts: dict[str, int] = {}
        for (raw_tags,) in con.execute(
            "SELECT custom_tags_json FROM road_safety.photo_human_annotations"
        ).fetchall():
            try:
                for t in json.loads(raw_tags or "[]"):
                    ts = str(t).strip()
                    if ts:
                        tag_counts[ts] = tag_counts.get(ts, 0) + 1
            except Exception:
                continue

        filtered_total = int(
            con.execute(
                f"""
                WITH {obs_cte}
                SELECT COUNT(*)
                FROM road_safety.photo_library_catalog c
                LEFT JOIN obs_latest o ON o.primary_uri = c.primary_uri
                LEFT JOIN road_safety.photo_human_annotations a ON a.media_id = c.catalog_key
                WHERE {where_sql}
                """,
                params,
            ).fetchone()[0]
        )

        cat_cols = {
            r[0]
            for r in con.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = 'road_safety' AND table_name = 'photo_library_catalog'"
            ).fetchall()
        }

        def _col(name: str, alias: str | None = None) -> str:
            out_name = alias or name
            if name in cat_cols:
                return f"c.{name} AS {out_name}" if alias else f"c.{name}"
            return f"NULL AS {out_name}"

        cur = con.execute(
            f"""
            WITH {obs_cte}
            SELECT
                c.catalog_key AS media_id,
                c.primary_filename,
                c.primary_uri,
                {_col("primary_ext")},
                {_col("triage_kind")},
                {_col("is_optical_camera_capture")},
                {_col("is_screenshot")},
                {_col("has_gps")},
                c.capture_timestamp_utc,
                {_col("latitude")},
                {_col("longitude")},
                {_col("altitude_m")},
                {_col("city_partition")},
                {_col("micro_corridor_slug")},
                {_col("posted_speed_limit_kmh")},
                {_col("locality_hint")},
                {_col("jurisdiction_code")},
                {_col("target_police_force")},
                {_col("lighting_phase", "solar_lighting_phase")},
                {_col("solar_elevation_deg")},
                {_col("ev100_estimated")},
                {_col("zoom_tier")},
                {_col("road_priority_score")},
                {_col("residency_era")},
                {_col("camera_model")},
                {_col("focal_length_35mm")},
                COALESCE(a.plate_text_raw, o.obs_plate_raw) AS plate_text_raw,
                a.plate_text_confirmed,
                COALESCE(a.plate_format_confirmed, o.obs_plate_format, 'NONE_VISIBLE') AS plate_format,
                COALESCE(a.plate_status, CASE WHEN o.obs_plate_norm IS NOT NULL THEN 'OCR_CANDIDATE' ELSE 'UNREVIEWED' END) AS plate_status,
                o.obs_plate_bbox_json,
                o.obs_lighting_json,
                COALESCE(a.custom_tags_json, '[]') AS custom_tags_json,
                COALESCE(a.civic_defect_types_json, '[]') AS civic_defect_types_json,
                COALESCE(a.drawn_bboxes_json, '[]') AS drawn_bboxes_json,
                a.vlm_model_used,
                a.vlm_analysis_json,
                COALESCE(a.reviewer_note, '') AS reviewer_note,
                a.updated_at_utc AS reviewed_at_utc
            FROM road_safety.photo_library_catalog c
            LEFT JOIN obs_latest o ON o.primary_uri = c.primary_uri
            LEFT JOIN road_safety.photo_human_annotations a ON a.media_id = c.catalog_key
            WHERE {where_sql}
            ORDER BY c.capture_timestamp_utc DESC
            LIMIT ? OFFSET ?
            """,
            [*params, max(1, min(limit, 250)), max(0, offset)],
        )
        cols = [d[0] for d in cur.description]
        items: list[dict[str, Any]] = []
        for row in cur.fetchall():
            rec = dict(zip(cols, row, strict=False))
            rec["file_path"] = _strip_file_scheme(str(rec.get("primary_uri") or ""))
            rec["custom_tags"] = json.loads(rec.pop("custom_tags_json", "[]") or "[]")
            rec["civic_defect_types"] = json.loads(rec.pop("civic_defect_types_json", "[]") or "[]")
            rec["drawn_bboxes"] = json.loads(rec.pop("drawn_bboxes_json", "[]") or "[]")
            rec["lighting_anomalies"] = json.loads(rec.pop("obs_lighting_json", "[]") or "[]")
            raw_pbox = rec.pop("obs_plate_bbox_json", None)
            rec["plate_bbox"] = json.loads(raw_pbox) if raw_pbox else None
            raw_vlm = rec.pop("vlm_analysis_json", None)
            rec["vlm_analysis"] = json.loads(raw_vlm) if raw_vlm else None
            items.append(rec)

        return {
            "total_catalog_photos": total_catalog,
            "filtered_total": filtered_total,
            "annotated_count": annotated_count,
            "civic_draft_count": civic_draft_count,
            "offset": offset,
            "limit": limit,
            "city_counts": city_counts,
            "tag_counts": tag_counts,
            "preset_tags": list(PRESET_TRIAGE_TAGS),
            "unsloth_status": probe_unsloth_vlm_status(),
            "items": items,
        }
    finally:
        con.close()


def _call_local_unsloth_unified_vlm(
    jpeg_bytes: bytes,
    *,
    locality: str,
    timestamp_utc: str,
) -> tuple[str | None, dict[str, Any] | None]:
    """Call local Unsloth Studio Gemma 4 VLM (`:8888`) with strict zero-egress enforcement."""
    base_url = os.getenv("UNSLOTH_BASE_URL", "http://127.0.0.1:8888/v1").rstrip("/")
    if not is_local_unsloth_endpoint(base_url):
        msg = f"ClearanceScope.INTERNAL forbids non-local VLM endpoint: {base_url!r}"
        raise ClearanceViolationError(msg)

    api_key = _resolve_unsloth_api_key()
    model_id = _discover_local_gemma4_model(base_url, api_key)
    b64 = base64.b64encode(jpeg_bytes).decode("ascii")

    prompt = (
        f"You are a local zero-egress British Isles road-safety & civic-infrastructure analyst. "
        f"Photo captured at {timestamp_utc} in {locality}. Return ONLY valid JSON with keys: "
        f"scene_summary (string), vehicle_present (bool), plate_text_raw (string or null — never guess unseen chars), "
        f"plate_format ('UK_NI'|'IE_ROI'|'UK_GB'|'PARTIAL_BLURRED'|'NONE_VISIBLE'), "
        f"lighting_anomalies (list of strings), civic_defects (list from: 'TORN_OPEN_ELECTRICITY_BOX', "
        f"'CRASH_DAMAGED_RAILING_OR_BARRIER', 'DAMAGED_OR_OBSCURED_ROAD_SIGN', "
        f"'UNREPAIRED_CARRIAGEWAY_OR_FOOTPATH_HAZARD', 'STREET_LIGHTING_OUTAGE', 'NONE_OBSERVED'), "
        f"suggested_tags (list of concise snake_case tags), immediate_public_safety_hazard (bool)."
    )
    payload = {
        "model": model_id,
        "temperature": 0.0,
        "max_tokens": 700,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            }
        ],
    }
    try:
        with httpx.Client(timeout=25.0) as client:
            resp = client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json=payload,
            )
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                if isinstance(parsed, dict):
                    return model_id, parsed
    except Exception:
        return None, None
    return None, None


def analyze_single_photo_local(
    *,
    media_id: str,
    file_path: str | None = None,
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
    prefer_unsloth_vlm: bool = True,
    run_apple_vision: bool = True,
) -> dict[str, Any]:
    """Run local Unsloth Studio Gemma 4 VLM (`:8888`) + offline Apple Silicon Vision OCR on one archived photo."""
    dbp = ensure_hitl_and_civic_tables(vault_dir)
    locality = "Unknown locality"
    timestamp_utc = datetime.now(UTC).isoformat()
    resolved_path: Path | None = Path(file_path).expanduser().resolve() if file_path else None

    if resolved_path is None:
        con = duckdb.connect(str(dbp), read_only=True)
        try:
            row = con.execute(
                "SELECT primary_uri, locality_hint, capture_timestamp_utc FROM road_safety.photo_library_catalog WHERE catalog_key = ? LIMIT 1",
                [media_id],
            ).fetchone()
            if row:
                resolved_path = Path(_strip_file_scheme(str(row[0]))).resolve()
                locality = str(row[1] or locality)
                timestamp_utc = str(row[2] or timestamp_utc)
        finally:
            con.close()

    if resolved_path is None or not resolved_path.is_file():
        msg = f"Photo not found on local disk for media_id={media_id!r}"
        raise FileNotFoundError(msg)

    ocr_boxes: list[dict[str, Any]] = []
    if run_apple_vision:
        ocr_map = run_local_apple_vision_ocr_batch([resolved_path], batch_size=1, max_workers=1)
        ocr_boxes = ocr_map.get(str(resolved_path), [])
    plate_info = classify_british_isles_plate(ocr_boxes)

    vlm_model: str | None = None
    vlm_json: dict[str, Any] | None = None
    if prefer_unsloth_vlm:
        try:
            jpeg_bytes = render_image_to_jpeg_bytes(resolved_path, max_edge=1280, quality=82)
            vlm_model, vlm_json = _call_local_unsloth_unified_vlm(
                jpeg_bytes,
                locality=locality,
                timestamp_utc=timestamp_utc,
            )
        except ClearanceViolationError:
            raise
        except Exception:
            vlm_model, vlm_json = None, None

    suggested_plate = plate_info.get("plate_text_raw")
    suggested_format = plate_info.get("plate_format") or "NONE_VISIBLE"
    suggested_tags: list[str] = []
    suggested_defects: list[str] = []

    if vlm_json:
        if not suggested_plate and vlm_json.get("plate_text_raw"):
            suggested_plate = str(vlm_json["plate_text_raw"]).strip().upper()
            suggested_format = str(vlm_json.get("plate_format") or "PARTIAL_BLURRED")
        for d in vlm_json.get("civic_defects") or []:
            ds = str(d).strip().upper()
            if ds and ds != "NONE_OBSERVED" and ds not in suggested_defects:
                suggested_defects.append(ds)
        for t in vlm_json.get("suggested_tags") or []:
            ts = re.sub(r"[^a-z0-9_]+", "_", str(t).strip().lower()).strip("_")
            if ts and ts not in suggested_tags:
                suggested_tags.append(ts)

    # Persist VLM analysis snapshot if annotation row already exists (non-destructive)
    con = duckdb.connect(str(dbp))
    try:
        existing = con.execute(
            "SELECT media_id FROM road_safety.photo_human_annotations WHERE media_id = ?",
            [media_id],
        ).fetchone()
        if existing and vlm_json:
            con.execute(
                "UPDATE road_safety.photo_human_annotations SET vlm_model_used = ?, vlm_analysis_json = ?, updated_at_utc = ? WHERE media_id = ?",
                [vlm_model, json.dumps(vlm_json), datetime.now(UTC).isoformat(), media_id],
            )
    finally:
        con.close()

    return {
        "media_id": media_id,
        "file_path": str(resolved_path),
        "clearance_scope": ClearanceScope.INTERNAL.value,
        "zero_cloud_egress_enforced": True,
        "unsloth_vlm_used": vlm_model is not None,
        "vlm_model_used": vlm_model,
        "vlm_analysis": vlm_json,
        "apple_vision_box_count": len(ocr_boxes),
        "suggested_plate_raw": suggested_plate,
        "suggested_plate_format": suggested_format,
        "plate_bbox": plate_info.get("plate_bbox"),
        "suggested_civic_defects": suggested_defects,
        "suggested_tags": suggested_tags,
    }


def _infer_plate_format(plate_text: str | None) -> str:
    if not plate_text or not plate_text.strip():
        return "NONE_VISIBLE"
    norm = re.sub(r"[^A-Z0-9]", "", plate_text.upper())
    if re.match(r"^[0-9]{2,3}[A-Z]{1,2}[0-9]{1,6}$", norm):
        return "IE_ROI"
    if re.match(r"^[A-Z]{1,2}Z[0-9]{1,4}$", norm):
        return "UK_NI"
    if re.match(r"^[A-Z]{2}[0-9]{2}[A-Z]{3}$", norm):
        return "UK_GB"
    return "PARTIAL_BLURRED"


def save_photo_human_annotation(
    *,
    media_id: str,
    plate_text_confirmed: str | None = None,
    plate_status: str = "CONFIRMED",
    custom_tags: list[str] | None = None,
    civic_defect_types: list[str] | None = None,
    drawn_bboxes: list[dict[str, Any]] | None = None,
    reviewer_note: str = "",
    vlm_model_used: str | None = None,
    vlm_analysis: dict[str, Any] | None = None,
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
) -> dict[str, Any]:
    """Save human-confirmed license plate, custom tags, civic defects, and drawn bboxes into DuckDB + LanceDB."""
    dbp = ensure_hitl_and_civic_tables(vault_dir)
    now_iso = datetime.now(UTC).isoformat()

    cleaned_tags: list[str] = []
    for t in custom_tags or []:
        norm_t = re.sub(r"[^a-z0-9_ -]+", "", str(t).strip().lower()).replace(" ", "_")
        if norm_t and norm_t not in cleaned_tags:
            cleaned_tags.append(norm_t)

    cleaned_defects: list[str] = []
    for d in civic_defect_types or []:
        ds = str(d).strip().upper()
        if ds and ds not in cleaned_defects:
            cleaned_defects.append(ds)

    # Auto-promote matching civic preset tags into civic_defect_types
    tag_to_defect = {
        "torn_open_electricity_box": "TORN_OPEN_ELECTRICITY_BOX",
        "crash_damaged_railing": "CRASH_DAMAGED_RAILING_OR_BARRIER",
        "damaged_road_sign": "DAMAGED_OR_OBSCURED_ROAD_SIGN",
        "pothole_footpath_hazard": "UNREPAIRED_CARRIAGEWAY_OR_FOOTPATH_HAZARD",
        "street_lighting_outage": "STREET_LIGHTING_OUTAGE",
    }
    for t in cleaned_tags:
        mapped = tag_to_defect.get(t)
        if mapped and mapped not in cleaned_defects:
            cleaned_defects.append(mapped)

    plate_clean = plate_text_confirmed.strip().upper() if plate_text_confirmed and plate_text_confirmed.strip() else None
    plate_norm = re.sub(r"[^A-Z0-9]", "", plate_clean) if plate_clean else None
    plate_fmt = _infer_plate_format(plate_clean)

    con = duckdb.connect(str(dbp))
    try:
        cat_cols = {
            r[0]
            for r in con.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = 'road_safety' AND table_name = 'photo_library_catalog'"
            ).fetchall()
        }
        lat_expr = "latitude" if "latitude" in cat_cols else "NULL AS latitude"
        lon_expr = "longitude" if "longitude" in cat_cols else "NULL AS longitude"
        cat_row = con.execute(
            f"""
            SELECT primary_uri, primary_filename, capture_timestamp_utc, {lat_expr}, {lon_expr},
                   city_partition, micro_corridor_slug, locality_hint, jurisdiction_code, target_police_force
            FROM road_safety.photo_library_catalog
            WHERE catalog_key = ?
            LIMIT 1
            """,
            [media_id],
        ).fetchone()
        if cat_row:
            (
                primary_uri,
                primary_filename,
                capture_ts,
                lat,
                lon,
                city_part,
                corridor_slug,
                locality_hint,
                juris_code,
                police_force,
            ) = cat_row
        else:
            primary_uri = f"unknown://{media_id}"
            primary_filename = media_id
            capture_ts = now_iso
            lat = lon = None
            city_part = "no_gps"
            corridor_slug = "none"
            locality_hint = "Unknown"
            juris_code = "UNKNOWN"
            police_force = "UNRESOLVED_NO_GPS"

        con.execute(
            """
            INSERT OR REPLACE INTO road_safety.photo_human_annotations (
                media_id, primary_uri, primary_filename, capture_timestamp_utc,
                latitude, longitude, city_partition, micro_corridor_slug,
                plate_text_raw, plate_text_confirmed, plate_format_confirmed, plate_status,
                custom_tags_json, civic_defect_types_json, drawn_bboxes_json,
                vlm_model_used, vlm_analysis_json, reviewer_note, updated_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                media_id,
                primary_uri,
                primary_filename,
                capture_ts,
                lat,
                lon,
                city_part,
                corridor_slug,
                plate_clean,
                plate_norm,
                plate_fmt,
                plate_status.upper(),
                json.dumps(cleaned_tags),
                json.dumps(cleaned_defects),
                json.dumps(drawn_bboxes or []),
                vlm_model_used,
                json.dumps(vlm_analysis) if vlm_analysis else None,
                reviewer_note.strip(),
                now_iso,
            ],
        )

        # Writeback confirmed plate to road_repeat_plates_ledger if present
        tables = {
            r[0]
            for r in con.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'road_safety'"
            ).fetchall()
        }
        if plate_norm and "road_repeat_plates_ledger" in tables:
            existing_plate = con.execute(
                "SELECT sighting_count FROM road_safety.road_repeat_plates_ledger WHERE plate_key = ?",
                [plate_norm],
            ).fetchone()
            if existing_plate:
                con.execute(
                    "UPDATE road_safety.road_repeat_plates_ledger SET last_seen_utc = ? WHERE plate_key = ?",
                    [capture_ts or now_iso, plate_norm],
                )
    finally:
        con.close()

    # Sync tagged photo into LanceDB (`cianchosaint_photo_annotations`) for hybrid semantic/FTS retrieval
    lance_dir = vault_dir / "lancedb"
    lance_dir.mkdir(parents=True, exist_ok=True)
    ldb = lancedb.connect(str(lance_dir))
    search_text = (
        f"{media_id} | {primary_filename} | {city_part} | {locality_hint} | "
        f"{plate_norm or 'NO_PLATE'} | {' '.join(cleaned_tags)} | {' '.join(cleaned_defects)} | {reviewer_note}"
    )
    lance_row = {
        "media_id": media_id,
        "primary_filename": str(primary_filename),
        "city_partition": str(city_part or "no_gps"),
        "jurisdiction_code": str(juris_code or "UNKNOWN"),
        "plate_text_confirmed": str(plate_norm or ""),
        "plate_status": plate_status.upper(),
        "custom_tags_json": json.dumps(cleaned_tags),
        "civic_defect_types_json": json.dumps(cleaned_defects),
        "reviewer_note": reviewer_note.strip(),
        "search_text": search_text,
        "vector": _deterministic_text_embedding(search_text, dim=256),
    }
    schema = pa.schema(
        [
            pa.field("media_id", pa.string()),
            pa.field("primary_filename", pa.string()),
            pa.field("city_partition", pa.string()),
            pa.field("jurisdiction_code", pa.string()),
            pa.field("plate_text_confirmed", pa.string()),
            pa.field("plate_status", pa.string()),
            pa.field("custom_tags_json", pa.string()),
            pa.field("civic_defect_types_json", pa.string()),
            pa.field("reviewer_note", pa.string()),
            pa.field("search_text", pa.string()),
            pa.field("vector", pa.list_(pa.float32(), 256)),
        ]
    )
    table_name = "cianchosaint_photo_annotations"
    existing_tables = (
        list(ldb.list_tables().tables)
        if hasattr(ldb, "list_tables") and hasattr(ldb.list_tables(), "tables")
        else list(ldb.list_tables())
        if hasattr(ldb, "list_tables")
        else ldb.table_names()
    )
    if table_name in existing_tables:
        tbl = ldb.open_table(table_name)
        tbl.delete(f"media_id = '{media_id}'")
        tbl.add([lance_row])
    else:
        tbl = ldb.create_table(table_name, data=[lance_row], schema=schema)
    with contextlib.suppress(Exception):
        tbl.create_fts_index("search_text", replace=True)

    return {
        "ok": True,
        "media_id": media_id,
        "primary_filename": primary_filename,
        "plate_text_confirmed": plate_norm,
        "plate_format_confirmed": plate_fmt,
        "plate_status": plate_status.upper(),
        "custom_tags": cleaned_tags,
        "civic_defect_types": cleaned_defects,
        "drawn_bboxes": drawn_bboxes or [],
        "reviewer_note": reviewer_note.strip(),
        "city_partition": city_part,
        "target_police_force": police_force,
        "updated_at_utc": now_iso,
    }


def resolve_municipal_or_utility_authority(
    *,
    jurisdiction_code: str,
    city_partition: str,
    defect_type: str,
) -> dict[str, Any]:
    """Deterministically route a civic infrastructure defect + GPS location to the statutory council or utility."""
    jur = (jurisdiction_code or "").upper()
    city = (city_partition or "").lower()
    defect_upper = (defect_type or "").strip().upper()
    defect_lower = (defect_type or "").strip().lower()

    is_electrical = "ELECTRIC" in defect_upper or "ESB" in defect_upper or "NIE" in defect_upper
    if is_electrical:
        target_id = "NIE_NETWORKS_EMERGENCY" if jur == "UK-NIR" or city in {"belfast_city", "bangor_co_down"} else "ESB_NETWORKS_DANGEROUS_PLANT"
        return next(p for p in MUNICIPAL_UTILITY_PORTALS if p["authority_id"] == target_id)

    if city == "galway_city":
        return next(p for p in MUNICIPAL_UTILITY_PORTALS if p["authority_id"] == "GALWAY_CITY_COUNCIL_ROADS")
    if city == "donegal":
        return next(p for p in MUNICIPAL_UTILITY_PORTALS if p["authority_id"] == "DONEGAL_COUNTY_COUNCIL_ROADS")
    if jur == "UK-NIR" or city in {"belfast_city", "bangor_co_down"}:
        if "dump" in defect_lower or "litter" in defect_lower:
            aid = "BELFAST_CITY_COUNCIL" if city == "belfast_city" else "ARDS_AND_NORTH_DOWN_COUNCIL"
            return next(p for p in MUNICIPAL_UTILITY_PORTALS if p["authority_id"] == aid)
        return next(p for p in MUNICIPAL_UTILITY_PORTALS if p["authority_id"] == "DFI_ROADS_NIDIRECT")

    return next(p for p in MUNICIPAL_UTILITY_PORTALS if p["authority_id"] == "GALWAY_CITY_COUNCIL_ROADS")


def generate_civic_defect_report_draft(
    *,
    media_id: str,
    defect_type: str,
    reviewer_note: str = "",
    jurisdiction_override: str | None = None,
    city_override: str | None = None,
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
) -> dict[str, Any]:
    """Generate a non-auto-submitting, SHA-256-evidenced municipal/utility hazard report draft."""
    dbp = ensure_hitl_and_civic_tables(vault_dir)
    con = duckdb.connect(str(dbp), read_only=True)
    try:
        cat_cols = {
            r[0]
            for r in con.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = 'road_safety' AND table_name = 'photo_library_catalog'"
            ).fetchall()
        }
        lat_expr = "c.latitude" if "latitude" in cat_cols else "NULL AS latitude"
        lon_expr = "c.longitude" if "longitude" in cat_cols else "NULL AS longitude"
        row = con.execute(
            f"""
            SELECT c.primary_uri, c.primary_filename, c.capture_timestamp_utc, {lat_expr}, {lon_expr},
                   c.city_partition, c.locality_hint, c.jurisdiction_code, a.reviewer_note
            FROM road_safety.photo_library_catalog c
            LEFT JOIN road_safety.photo_human_annotations a ON a.media_id = c.catalog_key
            WHERE c.catalog_key = ?
            LIMIT 1
            """,
            [media_id],
        ).fetchone()
    finally:
        con.close()

    if not row:
        msg = f"Catalog photo not found for media_id={media_id!r}"
        raise ValueError(msg)

    primary_uri, primary_filename, capture_ts, lat, lon, city_part, locality_hint, jur_code, saved_note = row
    file_path = Path(_strip_file_scheme(str(primary_uri)))
    evidence_sha = compute_sha256(file_path) if file_path.is_file() else media_id

    if jur_code in (None, "", "UNKNOWN") and lat is not None and lon is not None:
        juris = resolve_british_isles_jurisdiction(lat, lon)
        jur_code = juris.jurisdiction_code
        locality_hint = juris.locality_hint
    if city_part in (None, "", "no_gps") and lat is not None and lon is not None:
        city_part = assign_city_and_cluster(lat, lon).city_partition

    eff_jur = (jurisdiction_override or jur_code or "IE").upper()
    eff_city = (city_override or city_part or "galway_city").lower()
    authority = resolve_municipal_or_utility_authority(
        jurisdiction_code=eff_jur,
        city_partition=eff_city,
        defect_type=defect_type,
    )

    now_iso = datetime.now(UTC).isoformat()
    combined_note = reviewer_note.strip() or str(saved_note or "").strip() or f"Community safety report: {defect_type}"
    report_seed = f"{media_id}|{defect_type.upper()}|{authority['authority_id']}"
    report_id = f"civic_{hashlib.sha256(report_seed.encode('utf-8')).hexdigest()[:14]}"

    dossier_dir = vault_dir / "dossiers" / "civic"
    dossier_dir.mkdir(parents=True, exist_ok=True)
    json_path = dossier_dir / f"{report_id}_{authority['authority_id'].lower()}.json"
    md_path = dossier_dir / f"{report_id}_{authority['authority_id'].lower()}.md"

    loc_str = (
        f"{locality_hint} ({lat:.5f}, {lon:.5f})"
        if lat is not None and lon is not None
        else f"{locality_hint} (GPS unavailable — add street/Eircode before sending)"
    )

    draft_record: dict[str, Any] = {
        "defect_report_id": report_id,
        "media_id": media_id,
        "primary_filename": str(primary_filename),
        "evidence_sha256": evidence_sha,
        "capture_timestamp_utc": str(capture_ts or now_iso),
        "latitude": lat,
        "longitude": lon,
        "jurisdiction_code": eff_jur,
        "city_partition": eff_city,
        "locality_hint": str(locality_hint or eff_city),
        "defect_type": defect_type.upper(),
        "authority_id": authority["authority_id"],
        "authority_name": authority["authority_name"],
        "portal_url": authority["portal_url"],
        "emergency_phone": authority.get("emergency_phone"),
        "contact_email": authority.get("contact_email"),
        "reviewer_note": combined_note,
        "auto_submitted": False,
        "saved_json_path": str(json_path),
        "saved_markdown_path": str(md_path),
        "created_at_utc": now_iso,
    }

    email_subject = f"Public Safety Hazard Report ({defect_type.replace('_', ' ').title()}) — {loc_str}"
    email_body = (
        f"To: {authority['authority_name']}\n"
        f"Subject: {email_subject}\n\n"
        f"I am reporting a public-safety infrastructure hazard documented on {capture_ts}.\n"
        f"- Hazard Category: {defect_type}\n"
        f"- Location / GPS: {loc_str}\n"
        f"- Source Photo File: {primary_filename} (SHA-256: {evidence_sha})\n"
        f"- Details: {combined_note}\n\n"
        f"Please log this hazard for urgent inspection and repair.\n"
    )

    full_payload = {
        **draft_record,
        "analyst_review_required": True,
        "statutory_basis": authority.get("statutory_basis"),
        "submission_instructions": authority.get("instructions"),
        "ready_to_send_email_subject": email_subject,
        "ready_to_send_email_body": email_body,
    }
    json_path.write_text(json.dumps(full_payload, indent=2, default=str), encoding="utf-8")
    md_path.write_text(
        f"# Draft Community Infrastructure Hazard Report\n\n"
        f"- **Report ID**: `{report_id}`\n"
        f"- **Auto-Submitted**: `False` (Manual citizen review & submission required)\n"
        f"- **Authority**: **{authority['authority_name']}**\n"
        f"- **Official Portal**: {authority['portal_url']}\n"
        f"- **Phone / 24-7 Helpline**: `{authority.get('emergency_phone') or 'N/A'}`\n"
        f"- **Email**: `{authority.get('contact_email') or 'Portal only'}`\n"
        f"- **Hazard Type**: `{defect_type}`\n"
        f"- **Location**: `{loc_str}`\n"
        f"- **Timestamp (UTC)**: `{capture_ts}`\n"
        f"- **Evidence SHA-256**: `{evidence_sha}`\n\n"
        f"## Submission Instructions\n\n{authority.get('instructions')}\n\n"
        f"## Copy-Ready Report Message\n\n```text\n{email_body}```\n",
        encoding="utf-8",
    )

    con = duckdb.connect(str(dbp))
    try:
        con.execute(
            """
            INSERT OR REPLACE INTO road_safety.civic_defect_report_drafts (
                defect_report_id, media_id, primary_filename, evidence_sha256,
                capture_timestamp_utc, latitude, longitude, jurisdiction_code,
                city_partition, locality_hint, defect_type, authority_id,
                authority_name, portal_url, emergency_phone, contact_email,
                reviewer_note, auto_submitted, saved_json_path, saved_markdown_path,
                created_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                draft_record["defect_report_id"],
                draft_record["media_id"],
                draft_record["primary_filename"],
                draft_record["evidence_sha256"],
                draft_record["capture_timestamp_utc"],
                draft_record["latitude"],
                draft_record["longitude"],
                draft_record["jurisdiction_code"],
                draft_record["city_partition"],
                draft_record["locality_hint"],
                draft_record["defect_type"],
                draft_record["authority_id"],
                draft_record["authority_name"],
                draft_record["portal_url"],
                draft_record["emergency_phone"],
                draft_record["contact_email"],
                draft_record["reviewer_note"],
                draft_record["auto_submitted"],
                draft_record["saved_json_path"],
                draft_record["saved_markdown_path"],
                draft_record["created_at_utc"],
            ],
        )
    finally:
        con.close()

    return full_payload


__all__ = [
    "MUNICIPAL_UTILITY_PORTALS",
    "PRESET_TRIAGE_TAGS",
    "analyze_single_photo_local",
    "ensure_hitl_and_civic_tables",
    "generate_civic_defect_report_draft",
    "list_photo_triage_queue",
    "probe_unsloth_vlm_status",
    "resolve_municipal_or_utility_authority",
    "save_photo_human_annotation",
]
