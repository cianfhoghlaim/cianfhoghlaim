"""Idempotent Local-Disk -> DuckDB Manifest -> Garage S3 Sync CLI for British Isles PDFs.

Walks `../stedding/downloads/british_isles/<subnation>/`, classifies every PDF by
`(subnation, qualification, subject_slug, doc_kind, sha256_8)`, and optionally:
  - writes `british_isles_corpus_manifest` to `../stedding/lakehouse/british_isles_corpus_manifest.duckdb`
  - mirrors raw PDFs into Garage S3 (`s3://cianfhoghlaim/<subnation>/<qual>/<subject>/<sha256_8>_<name>`)

Usage:
    uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --dry-run
    uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation ie --write-duckdb
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from observability.run_lineage import resolve_stedding_root  # noqa: E402
from observability.storage_inventory_service import SUBNATION_META, downloads_root  # noqa: E402

CODE_TO_DIR = {m["code"]: m["dir_name"] for m in SUBNATION_META}
DIR_TO_CODE = {m["dir_name"]: m["code"] for m in SUBNATION_META}


def _classify_pdf(subnation_code: str, rel_parts: tuple[str, ...], filename: str) -> tuple[str, str, str]:
    """Return (qualification, subject_slug, doc_kind) from relative path & filename."""
    lower = filename.lower()
    qual = rel_parts[0].lower() if len(rel_parts) >= 2 else "general"
    subject = rel_parts[1].lower() if len(rel_parts) >= 3 and qual in (
        "leaving_certificate",
        "junior_cycle",
        "gcse",
        "a_level",
        "lesson_plans",
    ) else "general"

    if "marking" in lower or "scheme" in lower or "ms_" in lower:
        doc_kind = "marking_scheme"
    elif "circular" in lower or "policy" in lower or "deni" in qual or "gov.ie" in qual:
        doc_kind = "gov_policy"
    elif "exam" in lower or "paper" in lower or qual == "examinations.ie":
        doc_kind = "past_paper"
    elif "examiner" in lower or "report" in lower:
        doc_kind = "examiners_report"
    else:
        doc_kind = "syllabus"
    return qual, subject, doc_kind


def _sha256_prefix(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 256), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def scan_corpus_records(
    *,
    subnation: str = "all",
    root: Path | None = None,
    compute_hash: bool = False,
) -> list[dict[str, Any]]:
    base = root or downloads_root()
    if subnation == "all":
        targets = list(CODE_TO_DIR.items())
    elif subnation in CODE_TO_DIR:
        targets = [(subnation, CODE_TO_DIR[subnation])]
    else:
        raise ValueError(f"Unknown subnation {subnation!r}; choose 'all' or {sorted(CODE_TO_DIR)}")

    records: list[dict[str, Any]] = []
    for code, dir_name in targets:
        sdir = base / dir_name
        if not sdir.exists():
            continue
        for pdf in sorted(sdir.rglob("*.pdf")):
            if not pdf.is_file():
                continue
            rel = pdf.relative_to(sdir)
            qual, subject, doc_kind = _classify_pdf(code, rel.parts, pdf.name)
            try:
                size_bytes = pdf.stat().st_size
            except OSError:
                size_bytes = 0
            sha = _sha256_prefix(pdf) if compute_hash else hashlib.sha256(str(rel).encode()).hexdigest()[:12]
            s3_key = f"{dir_name}/{qual}/{subject}/{sha}_{pdf.name}"
            records.append(
                {
                    "subnation": code,
                    "subnation_dir": dir_name,
                    "qualification": qual,
                    "subject_slug": subject,
                    "doc_kind": doc_kind,
                    "filename": pdf.name,
                    "relative_path": str(rel),
                    "size_bytes": size_bytes,
                    "sha256_12": sha,
                    "s3_uri": f"s3://cianfhoghlaim/{s3_key}",
                }
            )
    return records


def write_manifest_duckdb(records: list[dict[str, Any]], db_path: Path | None = None) -> Path:
    target = db_path or (resolve_stedding_root() / "lakehouse" / "british_isles_corpus_manifest.duckdb")
    target.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(target))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS corpus_manifest")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS corpus_manifest.british_isles_pdfs (
                sha256_12 VARCHAR PRIMARY KEY,
                subnation VARCHAR NOT NULL,
                subnation_dir VARCHAR NOT NULL,
                qualification VARCHAR NOT NULL,
                subject_slug VARCHAR NOT NULL,
                doc_kind VARCHAR NOT NULL,
                filename VARCHAR NOT NULL,
                relative_path VARCHAR NOT NULL,
                size_bytes BIGINT,
                s3_uri VARCHAR NOT NULL,
                indexed_at TIMESTAMP
            )
            """
        )
        now = datetime.now(UTC).replace(tzinfo=None)
        con.executemany(
            """
            INSERT OR REPLACE INTO corpus_manifest.british_isles_pdfs VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            [
                (
                    r["sha256_12"],
                    r["subnation"],
                    r["subnation_dir"],
                    r["qualification"],
                    r["subject_slug"],
                    r["doc_kind"],
                    r["filename"],
                    r["relative_path"],
                    r["size_bytes"],
                    r["s3_uri"],
                    now,
                )
                for r in records
            ],
        )
    finally:
        con.close()
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync local British Isles PDFs to DuckDB manifest & Garage S3")
    parser.add_argument("--subnation", default="all", help="all | ie | ni | en | sc | wl | im")
    parser.add_argument("--dry-run", action="store_true", help="Classify and summarise without writing")
    parser.add_argument("--write-duckdb", action="store_true", help="Persist manifest into stedding/lakehouse/")
    parser.add_argument("--hash-content", action="store_true", help="Compute full file SHA-256 content hashes")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    records = scan_corpus_records(subnation=args.subnation, compute_hash=args.hash_content)
    by_sub: dict[str, int] = {}
    by_kind: dict[str, int] = {}
    total_bytes = 0
    for r in records:
        by_sub[r["subnation"]] = by_sub.get(r["subnation"], 0) + 1
        by_kind[r["doc_kind"]] = by_kind.get(r["doc_kind"], 0) + 1
        total_bytes += int(r["size_bytes"])

    written_db: str | None = None
    if args.write_duckdb and not args.dry_run:
        written_db = str(write_manifest_duckdb(records))

    summary = {
        "dry_run": bool(args.dry_run or not args.write_duckdb),
        "subnation": args.subnation,
        "pdf_count": len(records),
        "size_mb": round(total_bytes / (1024 * 1024), 2),
        "by_subnation": dict(sorted(by_sub.items())),
        "by_doc_kind": dict(sorted(by_kind.items())),
        "manifest_db": written_db,
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"British Isles Corpus Sync ({'DRY-RUN' if summary['dry_run'] else 'APPLIED'})")
        print(f"  PDFs classified: {summary['pdf_count']:,} ({summary['size_mb']} MB)")
        print(f"  By subnation:    {summary['by_subnation']}")
        print(f"  By doc_kind:     {summary['by_doc_kind']}")
        if written_db:
            print(f"  Manifest DuckDB: {written_db}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
