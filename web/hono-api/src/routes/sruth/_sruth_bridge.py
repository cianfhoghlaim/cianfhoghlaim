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
            jurisdiction=jurisdiction,
            offence_codes=offences,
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Sruth workbench bridge")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("cianchosaint-overview")
    sub.add_parser("cianchosaint-public-politics")
    p_prov = sub.add_parser("cianchosaint-provenance")
    p_prov.add_argument("--subnation", default="ie")
    p_cls = sub.add_parser("classify-offence")
    p_cls.add_argument("--payload-json", required=True)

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
    if args.command == "classify-offence":
        return cmd_classify_offence(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
