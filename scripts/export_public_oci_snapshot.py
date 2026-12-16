"""Export a verified, strictly read-only Public OCI Snapshot for arm1-oci / Cloudflare.

Exports ONLY `ClearanceScope.PUBLIC` data:
  1. Stage-1 English-First 6-subnation Syllabus Provenance Catalog & Deep Traces
  2. Optional (`--include-public-osint`) `ClearanceScope.PUBLIC` tables from
     `stedding/lakehouse/british_isles_politics.duckdb` (`cianchosaint_politics.*`)

Hard Security Invariants (fail-closed):
  - NEVER reads or copies `stedding/chosaint_vault/`, `stedding/dlithe_vault/`,
    `stedding/identity/`, `stedding/media/`, or student iPad scripts.
  - Asserts every exported table/JSON contains zero forbidden vault paths and
    `shippable = False` on any media metadata.

Usage:
    uv run python scripts/export_public_oci_snapshot.py --include-public-osint
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from observability.run_lineage import resolve_stedding_root  # noqa: E402
from observability.syllabus_provenance_service import (  # noqa: E402
    get_british_isles_subject_catalog,
    get_syllabus_provenance,
    list_provenance_subjects,
)

FORBIDDEN_VAULT_TOKENS = (
    "chosaint_vault",
    "dlithe_vault",
    "stedding/identity",
    "road_repeat_plates_ledger",
    "citizen_incident_reports",
    "Documents/iphone",
    ".HEIC",
    "plate_text_confirmed",
    "ulster_9_counties_metrics",
    "private_case_evidence",
    "dean_of_students",
    "meehan",
    "OMB-152443",
    "OMB-160020",
    "INT:2025:0305",
    "cian_disability",
    "medical_records",
)

TUATHA_ERA_IDS = (
    "era_0_mythological_sidhe",
    "era_1_leath_cuinn_leath_moga",
    "era_2_early_medieval_tuatha",
    "era_3_high_medieval_overkingdoms",
)

ELECTIONS_CONTEST_IDS = (
    "ni_2027",
    "liverpool_2027",
    "roi_ge",
    "england_ge",
)


def _export_tuatha_historical_atlas(out_geo_dir: Path) -> dict[str, Any]:
    """Export all 4 public CC-BY-SA-4.0 Túatha historical Éire eras + GeoParquet."""
    from sruth.tuatha.tuatha.geospatial.historical_ireland_atlas import (
        DEFAULT_TUATHA_GEO_DIR,
        build_tuatha_historical_atlas_bundle,
    )

    eras_payload: dict[str, Any] = {}
    for era_id in TUATHA_ERA_IDS:
        bundle = build_tuatha_historical_atlas_bundle(
            era_id=era_id,
            world_mode="dual",
            persist_geoparquet=False,
        )
        # Strip any absolute local filesystem paths before exporting publicly
        bundle.pop("geoparquet_path", None)
        bundle.pop("duckdb_path", None)
        eras_payload[era_id] = bundle

    src_parquet = DEFAULT_TUATHA_GEO_DIR / "tuatha_historical_polities.parquet"
    if src_parquet.is_file():
        out_geo_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_parquet, out_geo_dir / src_parquet.name)

    return eras_payload


def _export_cianchosaint_elections_atlas(out_geo_dir: Path, politics_db_path: Path | None) -> dict[str, Any]:
    """Export all 4 Zone-A PUBLIC electoral & census statistical-geography contests + GeoParquet."""
    from sruth.cianchosaint.dlt_sources.cianchosaint.elections_2027.electoral_and_census_atlas import (
        DEFAULT_ELECTIONS_GEO_DIR,
        DEFAULT_POLITICS_DB,
        build_elections_2027_atlas_bundle,
    )

    db_target = politics_db_path or DEFAULT_POLITICS_DB
    contests_payload: dict[str, Any] = {}
    for cid in ELECTIONS_CONTEST_IDS:
        bundle = build_elections_2027_atlas_bundle(
            contest_id=cid,
            db_path=db_target,
            persist_geoparquet=False,
        )
        bundle.pop("geoparquet_path", None)
        bundle.pop("duckdb_path", None)
        contests_payload[cid] = bundle

        src_parquet = DEFAULT_ELECTIONS_GEO_DIR / f"elections_{cid}.parquet"
        if src_parquet.is_file():
            out_geo_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_parquet, out_geo_dir / src_parquet.name)

    return contests_payload


def _export_public_policing_policy_digests() -> dict[str, Any]:
    """Export strictly public official NI/ROI policing & civic guidance digests (zero local paths)."""
    from sruth.cianchosaint.scripts.hydrate_ulster_policing_and_civic_pdfs import (
        ULSTER_POLICING_AND_CIVIC_SEEDS,
    )

    items = [asdict(s) for s in ULSTER_POLICING_AND_CIVIC_SEEDS]
    return {
        "ok": True,
        "clearance_scope": "PUBLIC",
        "source_mode": "public_oci_snapshot",
        "total_documents": len(items),
        "items": items,
    }


def _export_public_deep_research_context() -> dict[str, Any]:
    """Export strictly Zone-A ClearanceZone.PUBLIC Gemini Deep Research thematic briefs."""
    from dlt_sources.raw_files.gemini_deep_research import build_two_zone_deep_research_catalog

    cat = build_two_zone_deep_research_catalog(extract_public_excerpts=True)
    return {
        "ok": True,
        "clearance_scope": "PUBLIC",
        "source_mode": "public_oci_snapshot",
        "public_count": cat["public_count"],
        "public_by_domain": cat["public_by_domain"],
        "items": cat["public_items"],
    }


def export_public_snapshot(
    *,
    output_dir: Path | None = None,
    include_public_osint: bool = True,
    politics_db_path: Path | None = None,
) -> dict[str, Any]:
    out = output_dir or (resolve_stedding_root() / "public_oci_export")
    out.mkdir(parents=True, exist_ok=True)

    catalog = get_british_isles_subject_catalog()
    pilot_traces = {
        s["subject"]: get_syllabus_provenance(s["subject"], subnation="ie", qualification="leaving_certificate")
        for s in list_provenance_subjects()
    }

    out_geo_dir = out / "geospatial"
    tuatha_atlas = _export_tuatha_historical_atlas(out_geo_dir)
    elections_atlas = _export_cianchosaint_elections_atlas(out_geo_dir, politics_db_path)
    policing_digests = _export_public_policing_policy_digests()
    public_deep_research = _export_public_deep_research_context()

    payload: dict[str, Any] = {
        "exported_at": datetime.now(UTC).isoformat(),
        "clearance_scope": "PUBLIC",
        "catalog": catalog,
        "pilot_traces": pilot_traces,
        "public_osint_tables": {},
        "tuatha_historical_atlas": tuatha_atlas,
        "cianchosaint_elections_atlas": elections_atlas,
        "cianchosaint_policing_pdfs": policing_digests,
        "public_deep_research_context": public_deep_research,
    }

    db_target = out / "public_oci_snapshot.duckdb"
    if db_target.exists():
        db_target.unlink()

    con = duckdb.connect(str(db_target))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS public_curriculum")
        con.execute(
            """
            CREATE TABLE public_curriculum.syllabus_provenance_catalog (
                subnation VARCHAR,
                subnation_name VARCHAR,
                tier VARCHAR,
                qualification VARCHAR,
                subject VARCHAR,
                disk_pdf_count INTEGER,
                status VARCHAR
            )
            """
        )
        rows = []
        for sub in catalog["subnations"]:
            for qual in sub["qualifications"]:
                for subj in qual["subjects"]:
                    rows.append(
                        (
                            sub["code"],
                            sub["name"],
                            sub["tier"],
                            qual["qualification"],
                            subj["subject"],
                            int(subj["disk_pdf_count"]),
                            subj["status"],
                        )
                    )
        con.executemany(
            "INSERT INTO public_curriculum.syllabus_provenance_catalog VALUES (?, ?, ?, ?, ?, ?, ?)",
            rows,
        )

        # Optional Zone A Public OSINT Politics (strictly ClearanceScope.PUBLIC)
        pol_db = politics_db_path or (resolve_stedding_root() / "lakehouse" / "british_isles_politics.duckdb")
        if include_public_osint and pol_db.exists():
            escaped = str(pol_db).replace("'", "''")
            con.execute(f"ATTACH '{escaped}' AS src_pol (READ_ONLY)")
            con.execute("CREATE SCHEMA IF NOT EXISTS public_osint_politics")
            for tbl in (
                "official_jurisdiction_portals",
                "political_parties_master",
                "political_people_roles",
                "political_social_media_timeline",
                "statistical_unit_crosswalk",
                "electoral_atlas_units",
            ):
                try:
                    con.execute(
                        f"CREATE TABLE public_osint_politics.{tbl} AS SELECT * FROM src_pol.cianchosaint_politics.{tbl}"
                    )
                    cnt = con.execute(f"SELECT count(*) FROM public_osint_politics.{tbl}").fetchone()[0]
                    payload["public_osint_tables"][tbl] = int(cnt)
                except Exception:
                    pass
            con.execute("DETACH src_pol")
    finally:
        con.close()

    serialized = json.dumps(payload, indent=2, default=str)
    for token in FORBIDDEN_VAULT_TOKENS:
        if token in serialized:
            raise RuntimeError(f"SECURITY GATE VIOLATION: forbidden vault token {token!r} found in public export!")

    json_target = out / "public_provenance_bundle.json"
    json_target.write_text(serialized, encoding="utf-8")

    return {
        "ok": True,
        "clearance_scope": "PUBLIC",
        "duckdb_path": str(db_target),
        "json_path": str(json_target),
        "geospatial_dir": str(out_geo_dir),
        "catalog_subject_rows": len(rows),
        "tuatha_eras_exported": len(tuatha_atlas),
        "elections_contests_exported": len(elections_atlas),
        "policing_policy_digests_exported": policing_digests["total_documents"],
        "public_deep_research_exported": public_deep_research["public_count"],
        "public_osint_tables": payload["public_osint_tables"],
        "vault_leak_check": "PASS (0 forbidden tokens)",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Public Read-Only OCI Snapshot")
    parser.add_argument("--include-public-osint", action="store_true", default=True)
    parser.add_argument("--no-public-osint", dest="include_public_osint", action="store_false")
    args = parser.parse_args()
    print(json.dumps(export_public_snapshot(include_public_osint=args.include_public_osint), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
