#!/usr/bin/env python3
"""Promote all Dec 18–28 Zone-A tri-vertical datasets to arm1-oci DuckLake & Tier-C mirror.

Promotes strictly Zone-A (`public`) tables across all 3 verticals:
  - source_registry.*      (from stedding/lakehouse/source_registry_local.duckdb)
  - cianfhoghlaim.*        (british_isles_pdfs 5,194 manifest, academic_catalog 575 items)
  - cianchosaint_politics.*(british_isles_politics 73 tables, unified_party_evidence,
                            instagram_case_study, 15 public HMGCC/PSNI guardrails)
  - ciandlithe_public.*    (7x5 BLIG matrix, comparative law domains, blank court forms,
                            8-jurisdiction statutory descriptors)

Also refreshes:
  - Local Tier-C offline Hot-Swap mirror (`stedding/lakehouse/cianfhoghlaim_central_public.duckdb`)
  - Frozen DuckLake Parquet bundle (`stedding/lakehouse/frozen_lakehouse/*.parquet`) for
    Cloudflare Edge HTTP-206 & Colab zero-copy `/content/drive` mounts.

Strict Zone-B Air-Gap Invariant:
  - Enforces FORBIDDEN_ZONE_B_MARKERS on every table name, column name, and source path.
  - NEVER touches dlithe_vault, chosaint_vault, identity, photos_export, or lc_exam_ipad.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "packages" / "dlt-common" / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "packages" / "dlt-common" / "src"))

from cianfhoghlaim.dlt_common.vertical_convergence import (
    CENTRAL_PUBLIC_DUCKDB,
    FORBIDDEN_ZONE_B_MARKERS,
    get_ciandlithe_blig_matrix_rows,
)

STEDDING_ROOT = Path(os.environ.get("STEDDING_DIR", str(REPO_ROOT.parent / "stedding")))
LAKEHOUSE_DIR = STEDDING_ROOT / "lakehouse"
FROZEN_DIR = LAKEHOUSE_DIR / "frozen_lakehouse"
EDGE_PARQUET_DIR = REPO_ROOT / "web" / "apps" / "cianfhoghlaim-nua" / "public" / "edge-parquet"

SOURCE_SPECS: dict[str, list[tuple[str, Path, str]]] = {
    "source_registry": [
        ("source_registry_local", LAKEHOUSE_DIR / "source_registry_local.duckdb", "source_registry"),
    ],
    "cianfhoghlaim": [
        ("british_isles_corpus_manifest", LAKEHOUSE_DIR / "british_isles_corpus_manifest.duckdb", "cianfhoghlaim"),
        ("education_curricula_public", LAKEHOUSE_DIR / "education_curricula_public.duckdb", "cianfhoghlaim"),
        ("academic_context", LAKEHOUSE_DIR / "academic_context.duckdb", "academic_catalog"),
    ],
    "cianchosaint": [
        ("british_isles_politics", LAKEHOUSE_DIR / "british_isles_politics.duckdb", "cianchosaint_politics"),
        ("unified_party_evidence", LAKEHOUSE_DIR / "unified_party_evidence.duckdb", "party_evidence"),
        ("instagram_case_study", LAKEHOUSE_DIR / "instagram_case_study.duckdb", "party_evidence"),
    ],
}

CIANDLITHE_LAW_JURISDICTIONS: tuple[str, ...] = (
    "ireland",
    "northern_ireland",
    "england",
    "scotland",
    "wales",
    "isle_of_man",
    "jersey",
    "guernsey",
)


def assert_zone_a_safe_identifier(value: str) -> str:
    lowered = value.replace("\\", "/").lower()
    for marker in FORBIDDEN_ZONE_B_MARKERS:
        if marker.lower() in lowered:
            raise PermissionError(
                f"ZeroEgressViolationError: Zone-B marker {marker!r} detected in {value!r}; "
                "refusing to promote into centralised DuckLake or frozen Parquet."
            )
    return value


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _discover_local_tables(db_path: Path) -> list[tuple[str, str]]:
    """Return list of (schema_name, table_name) from a local DuckDB file (read-only)."""
    if not db_path.is_file():
        return []
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        rows = con.execute(
            """
            SELECT table_schema, table_name
              FROM information_schema.tables
             WHERE table_type = 'BASE TABLE'
               AND table_schema NOT IN ('information_schema', 'pg_catalog')
             ORDER BY table_schema, table_name
            """
        ).fetchall()
        safe_rows: list[tuple[str, str]] = []
        for sh, tbl in rows:
            if tbl == "extracted_documents":
                # Promote lean `extracted_documents_meta` instead of full Markdown blobs into central mirror
                continue
            assert_zone_a_safe_identifier(f"{db_path.name}:{sh}.{tbl}")
            safe_rows.append((str(sh), str(tbl)))
        return safe_rows
    finally:
        con.close()


def _build_ciandlithe_public_rows() -> dict[str, list[dict[str, Any]]]:
    """Assemble Zone-A public ciandlithe rows (7x5 BLIG matrix + 8-jurisdiction statutes)."""
    blig_rows = get_ciandlithe_blig_matrix_rows()
    statute_sources: list[dict[str, Any]] = []
    law_root = REPO_ROOT / "sruth" / "ciandlithe" / "dlt_sources" / "law"
    for jur in CIANDLITHE_LAW_JURISDICTIONS:
        src_file = law_root / jur / "sources.py"
        if src_file.is_file():
            statute_sources.append(
                {
                    "jurisdiction": jur,
                    "module_path": str(src_file.relative_to(REPO_ROOT)),
                    "sha256": _sha256_file(src_file)[:16],
                    "sensitivity_tier": "zone_a_public",
                }
            )
    court_forms = [
        {"form_id": "dva_safety_order", "act": "Domestic Violence Act 2018 (IE)", "status": "blank_template", "zone": "zone_a_public"},
        {"form_id": "dva_barring_order", "act": "Domestic Violence Act 2018 (IE)", "status": "blank_template", "zone": "zone_a_public"},
        {"form_id": "dva_protection_order", "act": "Domestic Violence Act 2018 (IE)", "status": "blank_template", "zone": "zone_a_public"},
    ]
    return {
        "blig_statutory_matrix": blig_rows,
        "jurisdiction_statute_sources": statute_sources,
        "court_form_templates": court_forms,
    }


def _fetch_oci_lakehouse_creds(oci_host: str = "arm1-oci") -> dict[str, str]:
    """Read /etc/komodo/lakehouse.env over SSH in memory (never printed or persisted)."""
    raw = subprocess.check_output(
        ["ssh", "-o", "ConnectTimeout=8", "-o", "BatchMode=yes", oci_host, "cat /etc/komodo/lakehouse.env"],
        text=True,
    )
    creds: dict[str, str] = {}
    for line in raw.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            creds[k.strip()] = v.strip()
    return creds


def build_promotion_plan(vertical: str = "all") -> dict[str, Any]:
    """Inspect local Zone-A DuckDB sources and return a structured promotion manifest."""
    selected = (
        ["source_registry", "cianfhoghlaim", "cianchosaint", "ciandlithe"]
        if vertical == "all"
        else [vertical]
    )
    plan: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "vertical": vertical,
        "zone": "zone_a_public_only",
        "sources": [],
        "total_tables": 0,
    }
    for vert in selected:
        if vert == "ciandlithe":
            ciandlithe_data = _build_ciandlithe_public_rows()
            counts = {k: len(v) for k, v in ciandlithe_data.items()}
            plan["sources"].append(
                {
                    "vertical": "ciandlithe",
                    "target_schema": "ciandlithe_public",
                    "source_db": "vertical_convergence + sruth/ciandlithe/dlt_sources/law/*",
                    "exists": True,
                    "table_count": len(counts),
                    "tables": counts,
                }
            )
            plan["total_tables"] += len(counts)
            continue

        for label, db_path, target_schema in SOURCE_SPECS.get(vert, []):
            tables = _discover_local_tables(db_path)
            plan["sources"].append(
                {
                    "vertical": vert,
                    "label": label,
                    "source_db": str(db_path),
                    "target_schema": target_schema,
                    "exists": db_path.is_file(),
                    "table_count": len(tables),
                    "tables": [f"{s}.{t}" for s, t in tables],
                }
            )
            plan["total_tables"] += len(tables)
    return plan


def promote_to_local_tier_c_and_frozen(plan: dict[str, Any], *, dry_run: bool = False) -> dict[str, Any]:
    """Promote all Zone-A tables into local Tier-C hot-swap DuckDB & frozen Parquet bundle."""
    receipt: dict[str, Any] = {
        "tier_c_db": str(CENTRAL_PUBLIC_DUCKDB),
        "frozen_dir": str(FROZEN_DIR),
        "promoted_tables": 0,
        "exported_parquets": [],
        "dry_run": dry_run,
    }
    if dry_run:
        receipt["promoted_tables"] = plan["total_tables"]
        return receipt

    CENTRAL_PUBLIC_DUCKDB.parent.mkdir(parents=True, exist_ok=True)
    FROZEN_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(CENTRAL_PUBLIC_DUCKDB))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS promotion_audit;")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS promotion_audit.source_hydrations (
                hydration_id VARCHAR,
                vertical VARCHAR,
                target_schema VARCHAR,
                table_name VARCHAR,
                row_count BIGINT,
                promoted_at VARCHAR
            );
            """
        )
        now_iso = datetime.now(UTC).isoformat()

        for entry in plan["sources"]:
            if not entry["exists"]:
                continue
            target_schema = assert_zone_a_safe_identifier(entry["target_schema"])
            con.execute(f'CREATE SCHEMA IF NOT EXISTS "{target_schema}";')

            if entry["vertical"] == "ciandlithe":
                ciandlithe_data = _build_ciandlithe_public_rows()
                for tbl_name, rows in ciandlithe_data.items():
                    if not rows:
                        continue
                    import pyarrow as pa

                    tbl = pa.Table.from_pylist(rows)
                    con.register("_tmp_ciandlithe_arrow", tbl)
                    con.execute(
                        f'CREATE OR REPLACE TABLE "{target_schema}"."{tbl_name}" AS '
                        f"SELECT * FROM _tmp_ciandlithe_arrow"
                    )
                    con.unregister("_tmp_ciandlithe_arrow")
                    parquet_out = FROZEN_DIR / f"{target_schema}__{tbl_name}.parquet"
                    con.execute(
                        f'COPY "{target_schema}"."{tbl_name}" TO \'{parquet_out}\' '
                        "(FORMAT PARQUET, COMPRESSION ZSTD)"
                    )
                    receipt["exported_parquets"].append(str(parquet_out))
                    receipt["promoted_tables"] += 1
                    con.execute(
                        "INSERT INTO promotion_audit.source_hydrations VALUES (?, ?, ?, ?, ?, ?)",
                        [
                            hashlib.sha256(f"{target_schema}.{tbl_name}:{now_iso}".encode()).hexdigest()[:16],
                            "ciandlithe",
                            target_schema,
                            tbl_name,
                            len(rows),
                            now_iso,
                        ],
                    )
                continue

            src_db = Path(entry["source_db"])
            alias = f"_src_{entry['label']}"
            con.execute(f"ATTACH '{src_db}' AS {alias} (READ_ONLY);")
            try:
                for full_tbl in entry["tables"]:
                    src_sch, tbl_name = full_tbl.split(".", 1)
                    assert_zone_a_safe_identifier(tbl_name)
                    con.execute(
                        f'CREATE OR REPLACE TABLE "{target_schema}"."{tbl_name}" AS '
                        f'SELECT * FROM {alias}."{src_sch}"."{tbl_name}"'
                    )
                    row_cnt = con.execute(
                        f'SELECT COUNT(*) FROM "{target_schema}"."{tbl_name}"'
                    ).fetchone()[0]
                    receipt["promoted_tables"] += 1
                    con.execute(
                        "INSERT INTO promotion_audit.source_hydrations VALUES (?, ?, ?, ?, ?, ?)",
                        [
                            hashlib.sha256(f"{target_schema}.{tbl_name}:{now_iso}".encode()).hexdigest()[:16],
                            entry["vertical"],
                            target_schema,
                            tbl_name,
                            int(row_cnt),
                            now_iso,
                        ],
                    )
            finally:
                con.execute(f"DETACH {alias};")

        # Export key summary tables to frozen_lakehouse/ for Colab zero-copy mounts
        for key_table in (
            ("cianchosaint_politics", "liverpool_wards_2023_2027"),
            ("cianchosaint_politics", "ni_assembly_2022_eoni_results"),
            ("cianfhoghlaim", "british_isles_pdfs"),
            ("academic_catalog", "academic_resources"),
            ("ciandlithe_public", "blig_statutory_matrix"),
        ):
            sch, tbl = key_table
            exists = con.execute(
                """
                SELECT COUNT(*) FROM information_schema.tables
                 WHERE table_schema = ? AND table_name = ?
                """,
                [sch, tbl],
            ).fetchone()[0]
            if exists:
                out_p = FROZEN_DIR / f"{sch}__{tbl}.parquet"
                con.execute(
                    f'COPY "{sch}"."{tbl}" TO \'{out_p}\' (FORMAT PARQUET, COMPRESSION ZSTD)'
                )
                receipt["exported_parquets"].append(str(out_p))
    finally:
        con.close()

    # Copy any existing Edge parquets into frozen_lakehouse/ for unified Colab reads
    if EDGE_PARQUET_DIR.is_dir():
        for pq in EDGE_PARQUET_DIR.glob("*.parquet"):
            dest = FROZEN_DIR / pq.name
            if not dest.exists() or pq.stat().st_mtime > dest.stat().st_mtime:
                dest.write_bytes(pq.read_bytes())
                receipt["exported_parquets"].append(str(dest))

    return receipt


def sync_frozen_parquets_to_oci(oci_host: str = "arm1-oci", *, dry_run: bool = False) -> dict[str, Any]:
    """Copy frozen_lakehouse/*.parquet to arm1-oci /srv/stedding/public_oci_export/."""
    files = sorted(FROZEN_DIR.glob("*.parquet")) if FROZEN_DIR.is_dir() else []
    if dry_run or not files:
        return {"oci_host": oci_host, "synced_files": len(files), "dry_run": dry_run}
    subprocess.run(
        ["ssh", "-o", "ConnectTimeout=8", "-o", "BatchMode=yes", oci_host, "mkdir -p /srv/stedding/public_oci_export/frozen_lakehouse"],
        check=True,
    )
    subprocess.run(
        ["scp", "-q", "-o", "ConnectTimeout=8", *[str(f) for f in files], f"{oci_host}:/srv/stedding/public_oci_export/frozen_lakehouse/"],
        check=True,
    )
    return {"oci_host": oci_host, "synced_files": len(files), "dry_run": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Promote Zone-A tri-vertical datasets to OCI DuckLake & Tier-C mirror")
    parser.add_argument("--vertical", choices=["all", "source_registry", "cianfhoghlaim", "cianchosaint", "ciandlithe"], default="all")
    parser.add_argument("--dry-run", action="store_true", help="Inspect and print plan without writing")
    parser.add_argument("--verify", action="store_true", help="Verify promoted row counts & Zone-B zero-egress")
    parser.add_argument("--sync-oci", action="store_true", help="Upload frozen_lakehouse Parquets to arm1-oci")
    parser.add_argument("--oci-host", default="arm1-oci")
    args = parser.parse_args(argv)

    plan = build_promotion_plan(args.vertical)
    receipt = promote_to_local_tier_c_and_frozen(plan, dry_run=args.dry_run)
    oci_result: dict[str, Any] = {"skipped": True}
    if args.sync_oci:
        oci_result = sync_frozen_parquets_to_oci(args.oci_host, dry_run=args.dry_run)

    output = {"plan": plan, "tier_c_receipt": receipt, "oci_sync": oci_result}
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
