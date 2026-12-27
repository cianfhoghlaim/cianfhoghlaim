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
    if args.command == "classify-offence":
        return cmd_classify_offence(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
