"""
Python bridge for `/api/sruth/*` endpoints in `web/hono-api`.

Provides read-only inspection of:
  - `stedding/chosaint_vault/cianchosaint_road_lakehouse.duckdb` (`road_safety.*`)
  - Statutory investigation chain classifier (`sruth/cianchosaint/dlt_sources/road_safety/statutory_investigation_chain.py`)

Strictly zero-egress: never transmits vault data to any external endpoint.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[5]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))


def cmd_cianchosaint_overview() -> int:
    candidates = [
        _REPO_ROOT.parent / "stedding" / "chosaint_vault" / "road_safety" / "cianchosaint_road_lakehouse.duckdb",
        _REPO_ROOT / "stedding" / "chosaint_vault" / "road_safety" / "cianchosaint_road_lakehouse.duckdb",
        _REPO_ROOT / "stedding" / "chosaint_vault" / "cianchosaint_road_lakehouse.duckdb",
    ]
    db_path = next((p for p in candidates if p.exists()), candidates[0])
    result: dict[str, Any] = {
        "privacy_tier": "vault_zero_egress",
        "db_path": str(db_path),
        "db_exists": db_path.exists(),
        "table_counts": {},
        "recent_incidents": [],
        "recent_plates": [],
    }

    if db_path.exists():
        try:
            import duckdb

            conn = duckdb.connect(str(db_path), read_only=True)
            try:
                tables = [
                    "road_safety.photo_library_catalog",
                    "road_safety.road_media_manifest",
                    "road_safety.road_vehicle_observations",
                    "road_safety.hmgcc_vehicle_dataset_records",
                    "road_safety.road_repeat_plates_ledger",
                    "road_safety.road_sequence_kinematics",
                    "road_safety.official_policing_policies",
                    "road_safety.citizen_incident_reports",
                ]
                for tbl in tables:
                    try:
                        cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()
                        result["table_counts"][tbl] = int(cnt[0]) if cnt else 0
                    except Exception:
                        continue

                for key, tbl in [
                    ("recent_incidents", "road_safety.citizen_incident_reports"),
                    ("recent_plates", "road_safety.road_repeat_plates_ledger"),
                ]:
                    try:
                        cur = conn.execute(f"SELECT * FROM {tbl} LIMIT 25")
                        cols = [d[0] for d in cur.description]
                        rows = []
                        for row in cur.fetchall():
                            rec: dict[str, Any] = {}
                            for c, v in zip(cols, row, strict=False):
                                rec[c] = (
                                    v
                                    if isinstance(v, (str, int, float, bool)) or v is None
                                    else str(v)
                                )
                            rows.append(rec)
                        result[key] = rows
                    except Exception:
                        continue
            finally:
                conn.close()
        except Exception as exc:
            result["warning"] = f"duckdb read error: {exc}"

    print(json.dumps(result))
    return 0


def cmd_classify_offence(args: argparse.Namespace) -> int:
    payload = json.loads(args.payload_json)
    description = str(payload.get("description") or "").strip()
    jurisdiction = str(payload.get("jurisdiction") or "IE").upper()

    sruth_root = _REPO_ROOT / "sruth" / "cianchosaint"
    if str(sruth_root) not in sys.path:
        sys.path.insert(0, str(sruth_root))

    try:
        from dlt_sources.road_safety.statutory_investigation_chain import (
            build_statutory_investigation_roadmap,
            classify_witness_description_offences,
        )

        offences = classify_witness_description_offences(description)
        roadmap = build_statutory_investigation_roadmap(
            jurisdiction,
            offence_types=offences,
        )
        print(
            json.dumps(
                {
                    "ok": True,
                    "jurisdiction": jurisdiction,
                    "offences": offences,
                    "roadmap": roadmap,
                    "privacy_tier": "vault_zero_egress",
                },
                default=str,
            )
        )
        return 0
    except Exception as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "jurisdiction": jurisdiction,
                    "error": f"statutory_investigation_chain unavailable: {exc}",
                    "privacy_tier": "vault_zero_egress",
                }
            )
        )
        return 0


def cmd_ciandlithe_artifacts(args: argparse.Namespace) -> int:
    import duckdb
    from sruth.ciandlithe.case_studies import DEFAULT_PRIVATE_CASES_DB

    params = json.loads(args.params_json or "{}")
    case_id = str(params.get("case_id") or "").strip()
    if not case_id:
        print(json.dumps({"ok": False, "error": "case_id_required"}))
        return 0

    cursor = str(params.get("cursor") or "").strip()
    raw_limit = int(params.get("limit") or 50)
    limit = min(max(raw_limit, 1), 200)
    modality = str(params.get("modality") or "").strip() or None
    sub_folder = str(params.get("sub_folder") or "").strip() or None
    search = str(params.get("search") or "").strip() or None

    db_path = Path(params.get("db_path") or DEFAULT_PRIVATE_CASES_DB)
    if not db_path.exists():
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "vault_db_unavailable",
                    "privacy_tier": "vault_zero_egress",
                    "case_id": case_id,
                    "message": "Ciandlithe private vault DuckDB is not initialized locally.",
                }
            )
        )
        return 0

    where_clauses = ["case_id = ?"]
    where_params: list[Any] = [case_id]
    if modality:
        where_clauses.append("modality = ?")
        where_params.append(modality)
    if sub_folder:
        where_clauses.append("sub_folder = ?")
        where_params.append(sub_folder)
    if search:
        like_pat = f"%{search}%"
        where_clauses.append(
            "(file_name ILIKE ? OR source_path ILIKE ? OR legacy_label ILIKE ? OR artifact_id ILIKE ?)"
        )
        where_params.extend([like_pat, like_pat, like_pat, like_pat])

    base_where = " AND ".join(where_clauses)
    page_clauses = list(where_clauses)
    page_params = list(where_params)
    if cursor:
        page_clauses.append("artifact_id > ?")
        page_params.append(cursor)
    page_where = " AND ".join(page_clauses)

    conn = duckdb.connect(str(db_path), read_only=True)
    try:
        total_row = conn.execute(
            f"SELECT COUNT(*) FROM ciandlithe_private.case_evidence_artifacts WHERE {base_where}",
            where_params,
        ).fetchone()
        total_count = int(total_row[0]) if total_row else 0

        cur = conn.execute(
            f"""
            SELECT artifact_id, case_id, sub_folder, file_name, source_path,
                   sha256, modality, file_ext, file_size_bytes, page_count,
                   case_references_json, procedural_tags_json, legacy_label, indexed_at_utc
            FROM ciandlithe_private.case_evidence_artifacts
            WHERE {page_where}
            ORDER BY artifact_id ASC
            LIMIT ?
            """,
            [*page_params, limit + 1],
        )
        cols = [d[0] for d in cur.description]
        fetched = cur.fetchall()
    finally:
        conn.close()

    has_more = len(fetched) > limit
    page_rows = fetched[:limit]
    items: list[dict[str, Any]] = []
    for row in page_rows:
        rec: dict[str, Any] = {}
        for col, val in zip(cols, row, strict=False):
            rec[col] = val if isinstance(val, (str, int, float, bool)) or val is None else str(val)
        items.append(rec)

    next_cursor = str(items[-1]["artifact_id"]) if has_more and items else None
    print(
        json.dumps(
            {
                "ok": True,
                "privacy_tier": "vault_zero_egress",
                "case_id": case_id,
                "items": items,
                "next_cursor": next_cursor,
                "has_more": has_more,
                "limit": limit,
                "total_count": total_count,
            },
            default=str,
        )
    )
    return 0


def cmd_ciandlithe_export_order24(args: argparse.Namespace) -> int:
    from dataclasses import asdict

    import duckdb
    from sruth.ciandlithe.case_studies import DEFAULT_PRIVATE_CASES_DB
    from sruth.ciandlithe.case_studies.bundle_exporters import export_ni_order24_bundle

    payload = json.loads(args.payload_json or "{}")
    case_id = str(payload.get("case_id") or "").strip()
    if not case_id:
        print(json.dumps({"ok": False, "error": "case_id_required"}))
        return 0

    db_path = Path(payload.get("db_path") or DEFAULT_PRIVATE_CASES_DB)
    if not db_path.exists():
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "vault_db_unavailable",
                    "privacy_tier": "vault_zero_egress",
                    "case_id": case_id,
                    "message": "Ciandlithe private vault DuckDB is not initialized locally.",
                }
            )
        )
        return 0

    bates_prefix = str(payload.get("bates_prefix") or "CL-NI-")
    include_part2 = bool(
        payload.get(
            "include_part2_descriptions",
            payload.get("include_part_ii_privileged", True),
        )
    )
    out_dir = Path(payload.get("out_dir") or (db_path.parent / "exports" / case_id / "order24"))

    conn = duckdb.connect(str(db_path), read_only=True)
    try:
        receipt = export_ni_order24_bundle(
            conn,
            case_id,
            out_dir,
            bates_prefix=bates_prefix,
            include_part2_descriptions=include_part2,
        )
    finally:
        conn.close()

    print(
        json.dumps(
            {
                **asdict(receipt),
                "privacy_tier": "vault_zero_egress",
                "bundle_type": "rcj_ni_1980_order_24",
                "automated_submission_allowed": False,
                "track_isolation": "CRIMINAL_HOLD_BLOCKED_FROM_PART_I",
            },
            default=str,
        )
    )
    return 0


def cmd_ciandlithe_export_criminal_pack(args: argparse.Namespace) -> int:
    from dataclasses import asdict

    import duckdb
    from sruth.ciandlithe.case_studies import DEFAULT_PRIVATE_CASES_DB
    from sruth.ciandlithe.case_studies.bundle_exporters import (
        export_sealed_criminal_referral_pack,
    )

    payload = json.loads(args.payload_json or "{}")
    case_id = str(payload.get("case_id") or "").strip()
    if not case_id:
        print(json.dumps({"ok": False, "error": "case_id_required"}))
        return 0

    db_path = Path(payload.get("db_path") or DEFAULT_PRIVATE_CASES_DB)
    if not db_path.exists():
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "vault_db_unavailable",
                    "privacy_tier": "vault_zero_egress",
                    "case_id": case_id,
                    "message": "Ciandlithe private vault DuckDB is not initialized locally.",
                }
            )
        )
        return 0

    target_agency = str(payload.get("target_agency") or "PSNI/PPS NI")
    out_dir = Path(
        payload.get("out_dir") or (db_path.parent / "exports" / case_id / "criminal_referral")
    )

    conn = duckdb.connect(str(db_path), read_only=True)
    try:
        receipt = export_sealed_criminal_referral_pack(
            conn,
            case_id,
            out_dir,
            target_agency=target_agency,
        )
    finally:
        conn.close()

    print(
        json.dumps(
            {
                **asdict(receipt),
                "privacy_tier": "vault_zero_egress",
                "bundle_type": "sealed_criminal_referral_pack",
                "automated_submission_allowed": False,
                "track_isolation": "OPPONENT_DISCOVERY_BLOCKED_FROM_CRIMINAL_PACK",
            },
            default=str,
        )
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sruth workbench bridge")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("cianchosaint-overview")
    sub.add_parser("cianchosaint-public-politics")
    p_prov = sub.add_parser("cianchosaint-provenance")
    p_prov.add_argument("--subnation", default="ie")
    p_cls = sub.add_parser("classify-offence")
    p_cls.add_argument("--payload-json", required=True)
    p_photos = sub.add_parser("cianchosaint-photos")
    p_photos.add_argument("--params-json", default="{}")
    p_analyze = sub.add_parser("cianchosaint-photo-analyze")
    p_analyze.add_argument("--payload-json", required=True)
    p_ann = sub.add_parser("cianchosaint-photo-annotate")
    p_ann.add_argument("--payload-json", required=True)
    p_civic = sub.add_parser("cianchosaint-civic-draft")
    p_civic.add_argument("--payload-json", required=True)
    p_geo = sub.add_parser("cianchosaint-ulster-geo")
    p_geo.add_argument("--params-json", default="{}")
    sub.add_parser("cianchosaint-policing-pdfs")
    p_tuatha = sub.add_parser("tuatha-historical-atlas")
    p_tuatha.add_argument("--params-json", default="{}")
    p_elec = sub.add_parser("cianchosaint-elections-atlas")
    p_elec.add_argument("--params-json", default="{}")
    p_sim = sub.add_parser("cianchosaint-elections-simulate")
    p_sim.add_argument("--payload-json", required=True)
    p_dr_pub = sub.add_parser("deep-research-public")
    p_dr_pub.add_argument("--params-json", default="{}")
    sub.add_parser("ciandlithe-cases")
    p_cd = sub.add_parser("ciandlithe-case-detail")
    p_cd.add_argument("--params-json", default="{}")
    p_ca = sub.add_parser("ciandlithe-annotate")
    p_ca.add_argument("--payload-json", required=True)
    p_cl = sub.add_parser("ciandlithe-analyze-local")
    p_cl.add_argument("--payload-json", required=True)
    p_ce = sub.add_parser("ciandlithe-export-schedule")
    p_ce.add_argument("--payload-json", required=True)
    p_cart = sub.add_parser("ciandlithe-artifacts")
    p_cart.add_argument("--params-json", default="{}")
    p_co24 = sub.add_parser("ciandlithe-export-order24")
    p_co24.add_argument("--payload-json", required=True)
    p_ccrim = sub.add_parser("ciandlithe-export-criminal-pack")
    p_ccrim.add_argument("--payload-json", required=True)
    p_cport = sub.add_parser("ciandlithe-portfolio")
    p_cport.add_argument("--params-json", default="{}")
    p_cschema = sub.add_parser("ciandlithe-schema-overview")
    p_cschema.add_argument("--params-json", default="{}")
    p_cproj = sub.add_parser("ciandlithe-case-projections")
    p_cproj.add_argument("--payload-json", required=True)
    p_cedisc = sub.add_parser("ciandlithe-email-discovery-stats")
    p_cedisc.add_argument("--params-json", default="{}")
    p_ccpane = sub.add_parser("ciandlithe-control-pane")
    p_ccpane.add_argument("--params-json", default="{}")
    p_crstage = sub.add_parser("ciandlithe-run-stage")
    p_crstage.add_argument("--payload-json", required=True)
    p_cvis = sub.add_parser("ciandlithe-visualiser")
    p_cvis.add_argument("--params-json", default="{}")
    p_cdtq = sub.add_parser("ciandlithe-duck-triad-query")
    p_cdtq.add_argument("--payload-json", required=True)

    args = parser.parse_args()
    if args.command == "cianchosaint-overview":
        return cmd_cianchosaint_overview()
    if args.command == "cianchosaint-public-politics":
        from observability.cianchosaint_provenance_service import get_public_politics_overview

        print(json.dumps(get_public_politics_overview(), default=str))
        return 0
    if args.command == "cianchosaint-provenance":
        from observability.cianchosaint_provenance_service import get_cianchosaint_provenance

        print(json.dumps(get_cianchosaint_provenance(args.subnation), default=str))
        return 0
    if args.command == "cianchosaint-photos":
        from sruth.cianchosaint.dlt_sources.road_safety.photo_hitl_and_civic_reports import (
            list_photo_triage_queue,
        )

        params = json.loads(args.params_json or "{}")
        print(
            json.dumps(
                list_photo_triage_queue(
                    city=params.get("city"),
                    corridor=params.get("corridor"),
                    optical_only=bool(params.get("optical_only", False)),
                    has_plate_only=bool(params.get("has_plate_only", False)),
                    review_status=params.get("review_status"),
                    tag=params.get("tag"),
                    search=params.get("search"),
                    limit=int(params.get("limit", 60)),
                    offset=int(params.get("offset", 0)),
                ),
                default=str,
            )
        )
        return 0
    if args.command == "cianchosaint-photo-analyze":
        from sruth.cianchosaint.dlt_sources.road_safety.photo_hitl_and_civic_reports import (
            analyze_single_photo_local,
        )

        payload = json.loads(args.payload_json)
        print(
            json.dumps(
                analyze_single_photo_local(
                    media_id=str(payload["media_id"]),
                    file_path=payload.get("file_path"),
                    prefer_unsloth_vlm=bool(payload.get("prefer_unsloth_vlm", True)),
                    run_apple_vision=bool(payload.get("run_apple_vision", True)),
                ),
                default=str,
            )
        )
        return 0
    if args.command == "cianchosaint-photo-annotate":
        from sruth.cianchosaint.dlt_sources.road_safety.photo_hitl_and_civic_reports import (
            save_photo_human_annotation,
        )

        payload = json.loads(args.payload_json)
        print(
            json.dumps(
                save_photo_human_annotation(
                    media_id=str(payload["media_id"]),
                    plate_text_confirmed=payload.get("plate_text_confirmed"),
                    plate_status=str(payload.get("plate_status") or "CONFIRMED"),
                    custom_tags=list(payload.get("custom_tags") or []),
                    civic_defect_types=list(payload.get("civic_defect_types") or []),
                    drawn_bboxes=list(payload.get("drawn_bboxes") or []),
                    reviewer_note=str(payload.get("reviewer_note") or ""),
                    vlm_model_used=payload.get("vlm_model_used"),
                    vlm_analysis=payload.get("vlm_analysis"),
                ),
                default=str,
            )
        )
        return 0
    if args.command == "cianchosaint-civic-draft":
        from sruth.cianchosaint.dlt_sources.road_safety.photo_hitl_and_civic_reports import (
            generate_civic_defect_report_draft,
        )

        payload = json.loads(args.payload_json)
        print(
            json.dumps(
                generate_civic_defect_report_draft(
                    media_id=str(payload["media_id"]),
                    defect_type=str(payload.get("defect_type") or "CRASH_DAMAGED_RAILING_OR_BARRIER"),
                    reviewer_note=str(payload.get("reviewer_note") or ""),
                    jurisdiction_override=payload.get("jurisdiction_override"),
                    city_override=payload.get("city_override"),
                ),
                default=str,
            )
        )
        return 0
    if args.command == "cianchosaint-ulster-geo":
        from sruth.cianchosaint.dlt_sources.road_safety.ulster_geospatial_case_study import (
            build_ulster_geospatial_bundle,
        )

        params = json.loads(args.params_json or "{}")
        print(
            json.dumps(
                build_ulster_geospatial_bundle(
                    corridor_id=str(params.get("corridor_id") or "a21_bangor_road_conlig"),
                    buffer_m=float(params.get("buffer_m", 2000.0)),
                    dusk_window_only=bool(params.get("dusk_window_only", False)),
                    persist_geoparquet=False,
                ),
                default=str,
            )
        )
        return 0
    if args.command == "cianchosaint-policing-pdfs":
        from sruth.cianchosaint.scripts.hydrate_ulster_policing_and_civic_pdfs import (
            list_policing_and_civic_pdfs,
        )

        print(json.dumps({"items": list_policing_and_civic_pdfs()}, default=str))
        return 0
    if args.command == "tuatha-historical-atlas":
        from sruth.tuatha.tuatha.geospatial.historical_ireland_atlas import (
            build_tuatha_historical_atlas_bundle,
        )

        params = json.loads(args.params_json or "{}")
        print(
            json.dumps(
                build_tuatha_historical_atlas_bundle(
                    era_id=str(params.get("era_id") or "era_2_early_medieval_tuatha"),
                    world_mode=str(params.get("world_mode") or "dual"),
                    persist_geoparquet=False,
                ),
                default=str,
            )
        )
        return 0
    if args.command == "cianchosaint-elections-atlas":
        from sruth.cianchosaint.dlt_sources.cianchosaint.elections_2027.electoral_and_census_atlas import (
            build_elections_2027_atlas_bundle,
        )

        params = json.loads(args.params_json or "{}")
        print(
            json.dumps(
                build_elections_2027_atlas_bundle(
                    contest_id=str(params.get("contest_id") or "ni_2027"),
                    persist_geoparquet=False,
                ),
                default=str,
            )
        )
        return 0
    if args.command == "cianchosaint-elections-simulate":
        from sruth.cianchosaint.dlt_sources.cianchosaint.elections_2027.simulator import (
            simulate_electoral_scenario,
        )

        payload = json.loads(args.payload_json)
        print(
            json.dumps(
                simulate_electoral_scenario(
                    contest_id=str(payload.get("contest_id") or "ni_2027"),
                    party_swings=dict(payload.get("party_swings") or {}),
                    transfer_strength=float(payload.get("transfer_strength", 1.0)),
                    weight_by_deprivation=bool(payload.get("weight_by_deprivation", False)),
                ),
                default=str,
            )
        )
        return 0
    if args.command == "deep-research-public":
        from dlt_sources.local.gemini_deep_research import build_two_zone_deep_research_catalog

        params = json.loads(args.params_json or "{}")
        domain = str(params.get("domain") or "all")
        cat = build_two_zone_deep_research_catalog(extract_public_excerpts=True)
        items = cat["public_items"]
        if domain != "all":
            items = [i for i in items if i["primary_domain"] == domain or domain in i.get("domains", [])]
        print(
            json.dumps(
                {
                    "ok": True,
                    "clearance_scope": "PUBLIC",
                    "public_count": len(items),
                    "total_public_count": cat["public_count"],
                    "public_by_domain": cat["public_by_domain"],
                    "items": items,
                },
                default=str,
            )
        )
        return 0
    if args.command == "ciandlithe-cases":
        from sruth.ciandlithe.case_studies import list_private_case_studies

        print(json.dumps(list_private_case_studies(), default=str))
        return 0
    if args.command == "ciandlithe-case-detail":
        from sruth.ciandlithe.case_studies import get_private_case_detail

        params = json.loads(args.params_json or "{}")
        print(
            json.dumps(
                get_private_case_detail(
                    case_id=str(params.get("case_id") or "uog_dean_of_students_and_mgo"),
                    modality=params.get("modality"),
                    sub_folder=params.get("sub_folder"),
                    search=params.get("search"),
                ),
                default=str,
            )
        )
        return 0
    if args.command == "ciandlithe-annotate":
        from sruth.ciandlithe.case_studies import save_case_hitl_annotation

        payload = json.loads(args.payload_json)
        print(
            json.dumps(
                save_case_hitl_annotation(
                    case_id=str(payload["case_id"]),
                    artifact_id=str(payload["artifact_id"]),
                    verified_event_date=str(payload.get("verified_event_date") or ""),
                    actor_role=str(payload.get("actor_role") or ""),
                    breach_tags=list(payload.get("breach_tags") or []),
                    disability_context_linked=bool(payload.get("disability_context_linked", False)),
                    exhibit_priority=str(payload.get("exhibit_priority") or "standard"),
                    analyst_notes=str(payload.get("analyst_notes") or ""),
                ),
                default=str,
            )
        )
        return 0
    if args.command == "ciandlithe-analyze-local":
        from sruth.ciandlithe.case_studies import analyze_case_artifact_local

        payload = json.loads(args.payload_json)
        print(
            json.dumps(
                analyze_case_artifact_local(
                    case_id=str(payload["case_id"]),
                    artifact_id=str(payload["artifact_id"]),
                ),
                default=str,
            )
        )
        return 0
    if args.command == "ciandlithe-export-schedule":
        from sruth.ciandlithe.case_studies import export_case_evidence_schedule

        payload = json.loads(args.payload_json)
        print(
            json.dumps(
                export_case_evidence_schedule(case_id=str(payload["case_id"])),
                default=str,
            )
        )
        return 0
    if args.command == "ciandlithe-artifacts":
        return cmd_ciandlithe_artifacts(args)
    if args.command == "ciandlithe-export-order24":
        return cmd_ciandlithe_export_order24(args)
    if args.command == "ciandlithe-export-criminal-pack":
        return cmd_ciandlithe_export_criminal_pack(args)
    if args.command == "ciandlithe-portfolio":
        return cmd_ciandlithe_portfolio(args)
    if args.command == "ciandlithe-schema-overview":
        return cmd_ciandlithe_schema_overview(args)
    if args.command == "ciandlithe-case-projections":
        return cmd_ciandlithe_case_projections(args)
    if args.command == "ciandlithe-email-discovery-stats":
        return cmd_ciandlithe_email_discovery_stats(args)
    if args.command == "ciandlithe-control-pane":
        return cmd_ciandlithe_control_pane(args)
    if args.command == "ciandlithe-run-stage":
        return cmd_ciandlithe_run_stage(args)
    if args.command == "ciandlithe-visualiser":
        return cmd_ciandlithe_visualiser(args)
    if args.command == "ciandlithe-duck-triad-query":
        return cmd_ciandlithe_duck_triad_query(args)
    if args.command == "classify-offence":
        return cmd_classify_offence(args)
    return 1


_CIANDLITHE_FK_EDGES: list[dict[str, str]] = [
    {"from": "case_evidence_artifacts", "from_col": "case_id", "to": "case_studies_catalog", "to_col": "case_id", "kind": "fk"},
    {"from": "case_custody_ledger", "from_col": "artifact_id", "to": "case_evidence_artifacts", "to_col": "artifact_id", "kind": "chain"},
    {"from": "case_artifact_sightings", "from_col": "artifact_id", "to": "case_evidence_artifacts", "to_col": "artifact_id", "kind": "fk"},
    {"from": "case_multimodal_spans", "from_col": "artifact_id", "to": "case_evidence_artifacts", "to_col": "artifact_id", "kind": "fk"},
    {"from": "case_email_chronology", "from_col": "artifact_id", "to": "case_evidence_artifacts", "to_col": "artifact_id", "kind": "fk"},
    {"from": "case_deep_research_links", "from_col": "case_id", "to": "case_studies_catalog", "to_col": "case_id", "kind": "fk"},
    {"from": "case_hitl_annotations", "from_col": "artifact_id", "to": "case_evidence_artifacts", "to_col": "artifact_id", "kind": "fk"},
    {"from": "case_local_llm_analyses", "from_col": "artifact_id", "to": "case_evidence_artifacts", "to_col": "artifact_id", "kind": "fk"},
    {"from": "case_entities_and_actors", "from_col": "analysis_id", "to": "case_local_llm_analyses", "to_col": "analysis_id", "kind": "fk"},
    {"from": "case_claim_elements", "from_col": "analysis_id", "to": "case_local_llm_analyses", "to_col": "analysis_id", "kind": "fk"},
    {"from": "case_disability_harm_ledger", "from_col": "analysis_id", "to": "case_local_llm_analyses", "to_col": "analysis_id", "kind": "fk"},
    {"from": "case_damages_ledger", "from_col": "analysis_id", "to": "case_local_llm_analyses", "to_col": "analysis_id", "kind": "fk"},
    {"from": "case_deadlines_and_bundles", "from_col": "case_id", "to": "case_studies_catalog", "to_col": "case_id", "kind": "fk"},
]

_CIANDLITHE_SWIMLANES: dict[str, str] = {
    "case_studies_catalog": "catalog_custody",
    "case_custody_ledger": "catalog_custody",
    "case_artifact_sightings": "catalog_custody",
    "case_evidence_artifacts": "evidence_extracted",
    "case_multimodal_spans": "evidence_extracted",
    "case_email_chronology": "evidence_extracted",
    "case_deep_research_links": "evidence_extracted",
    "case_local_llm_analyses": "litigation_ledgers",
    "case_entities_and_actors": "litigation_ledgers",
    "case_claim_elements": "litigation_ledgers",
    "case_disability_harm_ledger": "litigation_ledgers",
    "case_damages_ledger": "litigation_ledgers",
    "case_deadlines_and_bundles": "litigation_ledgers",
    "case_hitl_annotations": "human_review",
}


def _probe_loopback_port(port: int, timeout_s: float = 0.25) -> bool:
    import socket

    s = socket.socket()
    s.settimeout(timeout_s)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    except Exception:
        return False
    finally:
        s.close()


def _table_exists(conn: Any, schema: str, table: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return row is not None


def cmd_ciandlithe_portfolio(args: argparse.Namespace) -> int:
    import duckdb
    from sruth.ciandlithe.case_studies import DEFAULT_PRIVATE_CASES_DB

    params = json.loads(args.params_json or "{}")
    db_path = Path(params.get("db_path") or DEFAULT_PRIVATE_CASES_DB)
    if not db_path.exists():
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "vault_db_unavailable",
                    "privacy_tier": "vault_zero_egress",
                    "cases": [],
                    "totals": {},
                }
            )
        )
        return 0

    conn = duckdb.connect(str(db_path), read_only=True)
    try:
        has_spans = _table_exists(conn, "ciandlithe_private", "case_multimodal_spans")
        has_emails = _table_exists(conn, "ciandlithe_private", "case_email_chronology")
        has_hitl = _table_exists(conn, "ciandlithe_private", "case_hitl_annotations")
        has_llm = _table_exists(conn, "ciandlithe_private", "case_local_llm_analyses")
        has_custody = _table_exists(conn, "ciandlithe_private", "case_custody_ledger")
        has_sightings = _table_exists(conn, "ciandlithe_private", "case_artifact_sightings")
        has_artifacts = _table_exists(conn, "ciandlithe_private", "case_evidence_artifacts")

        cur = conn.execute(
            """
            SELECT case_id, title, jurisdiction, institution, summary, statutes_json,
                   artifact_count, email_turn_count, deep_research_link_count,
                   disability_link_count, legacy_labels_imported, clearance_zone, updated_at_utc
            FROM ciandlithe_private.case_studies_catalog
            ORDER BY artifact_count DESC, case_id ASC
            """
        )
        cols = [d[0] for d in cur.description]
        raw_cases = [dict(zip(cols, row, strict=False)) for row in cur.fetchall()]

        span_map: dict[str, dict[str, int]] = {}
        if has_spans:
            for cid, backend, cnt in conn.execute(
                "SELECT case_id, extraction_backend, COUNT(*) FROM ciandlithe_private.case_multimodal_spans GROUP BY 1, 2"
            ).fetchall():
                entry = span_map.setdefault(str(cid), {"total": 0, "pymupdf": 0, "offline_deferred": 0, "unreadable": 0})
                c = int(cnt)
                entry["total"] += c
                b = str(backend or "")
                if "pymupdf" in b:
                    entry["pymupdf"] += c
                elif "offline_deferred" in b:
                    entry["offline_deferred"] += c
                elif "unreadable" in b:
                    entry["unreadable"] += c

        email_map: dict[str, dict[str, int]] = {}
        if has_emails:
            for cid, tot, iso_ok in conn.execute(
                """
                SELECT case_id, COUNT(*),
                       COUNT(NULLIF(TRIM(COALESCE(sent_at_iso, '')), ''))
                FROM ciandlithe_private.case_email_chronology
                GROUP BY 1
                """
            ).fetchall():
                email_map[str(cid)] = {"total": int(tot), "iso_ok": int(iso_ok)}

        hitl_map: dict[str, int] = {}
        if has_hitl:
            for cid, cnt in conn.execute(
                "SELECT case_id, COUNT(*) FROM ciandlithe_private.case_hitl_annotations GROUP BY 1"
            ).fetchall():
                hitl_map[str(cid)] = int(cnt)

        llm_map: dict[str, int] = {}
        track_counts: dict[str, int] = {}
        if has_llm:
            for cid, cnt in conn.execute(
                "SELECT case_id, COUNT(*) FROM ciandlithe_private.case_local_llm_analyses GROUP BY 1"
            ).fetchall():
                llm_map[str(cid)] = int(cnt)
            for trk, cnt in conn.execute(
                "SELECT COALESCE(track_isolation, 'UNSET'), COUNT(*) FROM ciandlithe_private.case_local_llm_analyses GROUP BY 1"
            ).fetchall():
                track_counts[str(trk)] = int(cnt)

        custody_total = (
            int(conn.execute("SELECT COUNT(*) FROM ciandlithe_private.case_custody_ledger").fetchone()[0])
            if has_custody
            else 0
        )
        sightings_dups = (
            int(
                conn.execute(
                    "SELECT COUNT(*) FROM ciandlithe_private.case_artifact_sightings WHERE is_duplicate_content = TRUE"
                ).fetchone()[0]
            )
            if has_sightings
            else 0
        )
        artifacts_live = (
            int(conn.execute("SELECT COUNT(*) FROM ciandlithe_private.case_evidence_artifacts").fetchone()[0])
            if has_artifacts
            else 0
        )

        jurisdiction_counts: dict[str, int] = {}
        cases: list[dict[str, Any]] = []
        tot_spans = 0
        tot_deferred = 0
        tot_emails = 0
        tot_email_iso = 0
        tot_hitl = 0
        tot_llm = 0

        for rec in raw_cases:
            cid = str(rec["case_id"])
            jur = str(rec["jurisdiction"] or "UNKNOWN")
            jurisdiction_counts[jur] = jurisdiction_counts.get(jur, 0) + 1
            try:
                statutes = json.loads(rec.get("statutes_json") or "[]")
            except Exception:
                statutes = []
            sp = span_map.get(cid, {"total": 0, "pymupdf": 0, "offline_deferred": 0, "unreadable": 0})
            em = email_map.get(cid, {"total": 0, "iso_ok": 0})
            hc = hitl_map.get(cid, 0)
            lc = llm_map.get(cid, 0)
            tot_spans += sp["total"]
            tot_deferred += sp["offline_deferred"]
            tot_emails += em["total"]
            tot_email_iso += em["iso_ok"]
            tot_hitl += hc
            tot_llm += lc
            cases.append(
                {
                    "case_id": cid,
                    "title": str(rec["title"]),
                    "jurisdiction": jur,
                    "institution": str(rec["institution"]),
                    "summary": str(rec["summary"]),
                    "statutes": statutes,
                    "artifact_count": int(rec["artifact_count"]),
                    "email_turn_count": int(rec["email_turn_count"]),
                    "deep_research_link_count": int(rec["deep_research_link_count"]),
                    "disability_link_count": int(rec["disability_link_count"]),
                    "legacy_labels_imported": int(rec["legacy_labels_imported"]),
                    "clearance_zone": str(rec["clearance_zone"]),
                    "updated_at_utc": str(rec["updated_at_utc"]),
                    "span_count": sp["total"],
                    "pymupdf_spans": sp["pymupdf"],
                    "offline_deferred_spans": sp["offline_deferred"],
                    "unreadable_spans": sp["unreadable"],
                    "email_iso_ok": em["iso_ok"],
                    "email_iso_fill_pct": round((100.0 * em["iso_ok"] / em["total"]), 1) if em["total"] else 0.0,
                    "hitl_annotation_count": hc,
                    "llm_analysis_count": lc,
                }
            )
    finally:
        conn.close()

    print(
        json.dumps(
            {
                "ok": True,
                "privacy_tier": "vault_zero_egress",
                "cases": cases,
                "jurisdiction_counts": jurisdiction_counts,
                "track_isolation_counts": track_counts,
                "totals": {
                    "case_count": len(cases),
                    "artifacts_live": artifacts_live,
                    "custody_ledger_rows": custody_total,
                    "duplicate_sightings": sightings_dups,
                    "total_spans": tot_spans,
                    "offline_deferred_spans": tot_deferred,
                    "total_emails": tot_emails,
                    "email_iso_ok": tot_email_iso,
                    "email_iso_fill_pct": round((100.0 * tot_email_iso / tot_emails), 1) if tot_emails else 0.0,
                    "total_hitl_annotations": tot_hitl,
                    "total_llm_analyses": tot_llm,
                },
            },
            default=str,
        )
    )
    return 0


def cmd_ciandlithe_schema_overview(args: argparse.Namespace) -> int:
    import duckdb
    from sruth.ciandlithe.case_studies import DEFAULT_PRIVATE_CASES_DB

    params = json.loads(args.params_json or "{}")
    db_path = Path(params.get("db_path") or DEFAULT_PRIVATE_CASES_DB)
    skip_probe = bool(params.get("skip_probe", False))

    tables_out: list[dict[str, Any]] = []
    if db_path.exists():
        conn = duckdb.connect(str(db_path), read_only=True)
        try:
            rows = conn.execute(
                """
                SELECT table_schema, table_name
                FROM information_schema.tables
                WHERE table_schema = 'ciandlithe_private'
                ORDER BY table_name
                """
            ).fetchall()
            for schema_name, tbl_name in rows:
                cnt = int(conn.execute(f"SELECT COUNT(*) FROM {schema_name}.{tbl_name}").fetchone()[0])
                col_rows = conn.execute(f"DESCRIBE {schema_name}.{tbl_name}").fetchall()
                columns = [
                    {
                        "name": str(r[0]),
                        "type": str(r[1]),
                        "nullable": str(r[2]) == "YES",
                        "is_pk": str(r[3] or "") == "PRI",
                    }
                    for r in col_rows
                ]
                tables_out.append(
                    {
                        "schema": str(schema_name),
                        "name": str(tbl_name),
                        "fqn": f"{schema_name}.{tbl_name}",
                        "swimlane": _CIANDLITHE_SWIMLANES.get(str(tbl_name), "other"),
                        "row_count": cnt,
                        "column_count": len(columns),
                        "columns": columns,
                    }
                )
        finally:
            conn.close()

    services = (
        []
        if skip_probe
        else [
            {"plane": "Plane 1 (Local Tier-3)", "name": "unsloth-gemma4", "port": 8888, "up": _probe_loopback_port(8888)},
            {"plane": "Plane 1 (Local Tier-3)", "name": "paddleocr", "port": 8891, "up": _probe_loopback_port(8891)},
            {"plane": "Plane 1 (Local Tier-3)", "name": "system1-kev", "port": 8892, "up": _probe_loopback_port(8892)},
            {"plane": "Plane 1 (Local Tier-3)", "name": "docling-serve", "port": 5001, "up": _probe_loopback_port(5001)},
            {"plane": "Plane 2 (Lakehouse)", "name": "garage-s3", "port": 3900, "up": _probe_loopback_port(3900)},
            {"plane": "Plane 2 (Lakehouse)", "name": "lakehouse-postgres", "port": 5433, "up": _probe_loopback_port(5433)},
            {"plane": "Plane 2 (Lakehouse)", "name": "lakekeeper-iceberg", "port": 8181, "up": _probe_loopback_port(8181)},
        ]
    )

    print(
        json.dumps(
            {
                "ok": True,
                "privacy_tier": "vault_zero_egress",
                "db_exists": db_path.exists(),
                "schema_name": "ciandlithe_private",
                "table_count": len(tables_out),
                "total_rows": sum(t["row_count"] for t in tables_out),
                "populated_tables": sum(1 for t in tables_out if t["row_count"] > 0),
                "empty_tables": sum(1 for t in tables_out if t["row_count"] == 0),
                "tables": tables_out,
                "edges": _CIANDLITHE_FK_EDGES,
                "planes": {
                    "plane_1_local_duckdb": db_path.exists(),
                    "plane_2_garage_buckets": ["ciandlithe-private-vault", "ciandlithe-osint-ni-roi"],
                    "plane_2_postgres_dbs": ["ducklake_ciandlithe_private", "ducklake_ciandlithe_osint"],
                    "plane_3_rclone_crypt_remote": "dlithe-crypt:",
                },
                "services": services,
                "zero_row_contents_exposed": True,
            },
            default=str,
        )
    )
    return 0


def cmd_ciandlithe_case_projections(args: argparse.Namespace) -> int:
    from sruth.ciandlithe.case_studies.litigation_reference_models import (
        compute_civil_reward_summary,
        generate_draft_application_plan,
        get_criminal_conviction_matrix,
        list_application_tracks,
    )

    payload = json.loads(args.payload_json or "{}")
    case_id = str(payload.get("case_id") or "")
    jurisdiction = str(payload.get("jurisdiction") or "NI")
    track_type = str(payload.get("track_type") or "ni_high_court_kbd")
    event_date_iso = str(payload.get("event_date_iso") or "").strip() or None
    date_of_knowledge_iso = str(payload.get("date_of_knowledge_iso") or "").strip() or None
    selected_heads = payload.get("selected_heads")
    if isinstance(selected_heads, list):
        selected_heads = [str(x) for x in selected_heads]
    else:
        selected_heads = None
    special_damages_total = float(payload.get("special_damages_total") or 0.0)
    aggravated_uplift_pct = float(payload.get("aggravated_uplift_pct") or 0.0)
    conviction_jur = payload.get("conviction_jurisdiction")
    offence_filter = payload.get("offence_filter")

    print(
        json.dumps(
            {
                "ok": True,
                "privacy_tier": "vault_zero_egress",
                "reference_only": True,
                "analyst_review_required": True,
                "automated_submission_allowed": False,
                "available_tracks": list_application_tracks(),
                "application_plan": generate_draft_application_plan(
                    jurisdiction=jurisdiction,
                    track_type=track_type,
                    case_id=case_id,
                    event_date_iso=event_date_iso,
                    date_of_knowledge_iso=date_of_knowledge_iso,
                ),
                "civil_rewards": compute_civil_reward_summary(
                    jurisdiction=jurisdiction,
                    selected_heads=selected_heads,
                    special_damages_total=special_damages_total,
                    aggravated_uplift_pct=aggravated_uplift_pct,
                ),
                "criminal_convictions": get_criminal_conviction_matrix(
                    jurisdiction=str(conviction_jur) if conviction_jur else None,
                    offence_filter=str(offence_filter) if offence_filter else None,
                ),
            },
            default=str,
        )
    )
    return 0


def cmd_ciandlithe_email_discovery_stats(args: argparse.Namespace) -> int:
    import duckdb
    from sruth.ciandlithe.case_studies import DEFAULT_PRIVATE_CASES_DB

    params = json.loads(args.params_json or "{}")
    case_id = str(params.get("case_id") or "").strip() or None
    db_path = Path(params.get("db_path") or DEFAULT_PRIVATE_CASES_DB)
    out: dict[str, Any] = {
        "ok": True,
        "privacy_tier": "vault_zero_egress",
        "reference_only": True,
        "analyst_review_required": True,
        "automated_submission_allowed": False,
        "db_exists": db_path.exists(),
        "queries": [],
        "hits": [],
        "estimates": [],
    }
    if not db_path.exists():
        print(json.dumps(out))
        return 0

    conn = duckdb.connect(str(db_path), read_only=True)
    try:
        tbls = {
            str(r[0])
            for r in conn.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'ciandlithe_private'"
            ).fetchall()
        }
        where = "WHERE case_id = ?" if case_id else ""
        qparams = [case_id] if case_id else []
        if "case_email_search_queries" in tbls:
            out["queries"] = [
                {
                    "query_id": r[0],
                    "case_id": r[1],
                    "dialect": r[2],
                    "query_text": r[3],
                    "entity_count": int(r[4]),
                    "includes_criminal_hold_terms": bool(r[5]),
                }
                for r in conn.execute(
                    f"SELECT query_id, case_id, dialect, query_text, entity_count, includes_criminal_hold_terms FROM ciandlithe_private.case_email_search_queries {where} ORDER BY case_id, dialect LIMIT 120",
                    qparams,
                ).fetchall()
            ]
        if "email_discovery_hits" in tbls:
            out["hits"] = [
                {
                    "hit_id": r[0],
                    "pass_number": int(r[1]),
                    "case_id": r[2],
                    "account_slug": r[3],
                    "sent_at_iso": r[4],
                    "from_addr": r[5],
                    "raw_subject": r[6],
                    "relevance_score": float(r[7]),
                    "incapacity_window_unseen_flag": bool(r[8]),
                    "review_status": r[9],
                    "track_isolation": r[10],
                    "safety_hold": bool(r[11]),
                }
                for r in conn.execute(
                    f"SELECT hit_id, pass_number, case_id, account_slug, sent_at_iso, from_addr, raw_subject, relevance_score, incapacity_window_unseen_flag, review_status, track_isolation, safety_hold FROM ciandlithe_private.email_discovery_hits {where} ORDER BY relevance_score DESC LIMIT 200",
                    qparams,
                ).fetchall()
            ]
        if "case_statistical_estimates" in tbls:
            out["estimates"] = [
                {
                    "case_id": r[0],
                    "jurisdiction": r[1],
                    "currency": r[2],
                    "track_id": r[3],
                    "corroboration_index": float(r[4]),
                    "discovered_email_hits": int(r[5]),
                    "unseen_incapacity_hits": int(r[6]),
                    "contradiction_count": int(r[7]),
                    "timeline_p10_months": float(r[8]),
                    "timeline_p50_months": float(r[9]),
                    "timeline_p90_months": float(r[10]),
                    "quantum_p10": float(r[11]),
                    "quantum_p50": float(r[12]),
                    "quantum_p90": float(r[13]),
                    "nipso_non_stay_warning": bool(r[14]),
                }
                for r in conn.execute(
                    f"SELECT case_id, jurisdiction, currency, track_id, corroboration_index, discovered_email_hits, unseen_incapacity_hits, contradiction_count, timeline_p10_months, timeline_p50_months, timeline_p90_months, quantum_p10, quantum_p50, quantum_p90, nipso_non_stay_warning FROM ciandlithe_private.case_statistical_estimates {where} ORDER BY case_id",
                    qparams,
                ).fetchall()
            ]
    finally:
        conn.close()
    print(json.dumps(out, default=str))
    return 0


def cmd_ciandlithe_control_pane(args: argparse.Namespace) -> int:
    from sruth.ciandlithe.case_studies.ciandlithe_duck_triad import (
        ANALYSER_SQL_PRESETS,
        get_control_pane_snapshot,
    )

    params = json.loads(args.params_json or "{}")
    skip_probe = bool(params.get("skip_probe", False))
    snap = get_control_pane_snapshot(skip_probe=skip_probe)
    snap["sql_presets"] = list(ANALYSER_SQL_PRESETS)
    print(json.dumps(snap, default=str))
    return 0


def cmd_ciandlithe_run_stage(args: argparse.Namespace) -> int:
    from types import SimpleNamespace

    from sruth.ciandlithe.case_studies.private_case_engine import (
        DEFAULT_DLITHE_VAULT_ROOT,
        DEFAULT_PRIVATE_CASES_DB,
    )
    from sruth.ciandlithe.case_studies.vault_cli import run_pipeline

    allowed_stages = {
        "intake",
        "email-sync",
        "extract-lexicon",
        "discover-emails",
        "case-stats",
        "self-heal",
    }
    payload = json.loads(args.payload_json or "{}")
    stage = str(payload.get("stage") or "").strip()
    if stage not in allowed_stages:
        print(json.dumps({"ok": False, "error": f"Disallowed stage: {stage!r}"}))
        return 0

    dry_run = bool(payload.get("dry_run", True))
    case_id = str(payload.get("case_id") or "").strip() or None
    limit_val = payload.get("limit")
    limit = int(limit_val) if isinstance(limit_val, (int, float)) and int(limit_val) > 0 else None

    ns = SimpleNamespace(
        stage=stage,
        vault_root=DEFAULT_DLITHE_VAULT_ROOT,
        db_path=DEFAULT_PRIVATE_CASES_DB,
        case_id=case_id,
        out_dir=None,
        dry_run=dry_run,
        limit=limit,
        max_pdfs=None,
        no_diarization=True,
    )
    res = run_pipeline(ns)
    print(json.dumps(res, default=str))
    return 0


def cmd_ciandlithe_visualiser(args: argparse.Namespace) -> int:
    from sruth.ciandlithe.case_studies.ciandlithe_duck_triad import (
        build_case_visualiser_payload,
    )

    params = json.loads(args.params_json or "{}")
    case_id = str(params.get("case_id") or "").strip() or None
    umbrella_group = str(params.get("umbrella_group") or "").strip() or None
    payload = build_case_visualiser_payload(case_id=case_id, umbrella_group=umbrella_group)
    print(json.dumps(payload, default=str))
    return 0


def cmd_ciandlithe_duck_triad_query(args: argparse.Namespace) -> int:
    from sruth.ciandlithe.case_studies.ciandlithe_duck_triad import (
        ANALYSER_SQL_PRESETS,
        GuardedSqlError,
        execute_guarded_vault_sql,
    )

    payload = json.loads(args.payload_json or "{}")
    preset_id = str(payload.get("preset_id") or "").strip()
    sql = str(payload.get("sql") or "").strip()
    max_rows = int(payload.get("max_rows") or 250)
    if preset_id and not sql:
        match = next((p for p in ANALYSER_SQL_PRESETS if p["id"] == preset_id), None)
        if not match:
            print(json.dumps({"ok": False, "error": f"Unknown preset_id: {preset_id!r}"}))
            return 0
        sql = match["sql"]
    try:
        res = execute_guarded_vault_sql(sql=sql, max_rows=max_rows)
        print(json.dumps(res, default=str))
    except GuardedSqlError as exc:
        print(json.dumps({"ok": False, "error": str(exc), "guarded_rejection": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
