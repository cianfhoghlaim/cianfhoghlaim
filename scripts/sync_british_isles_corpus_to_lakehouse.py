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
import re
import sys
from datetime import UTC, datetime
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dlt_sources.common.destinations.gdrive_rclone import DEFAULT_VAULT_EXCLUDES  # noqa: E402
from observability.run_lineage import resolve_stedding_root  # noqa: E402
from observability.storage_inventory_service import SUBNATION_META, downloads_root  # noqa: E402


def _resolve_bucket(explicit: str | None = None) -> str:
    raw = (explicit or os.getenv("GARAGE_BUCKET") or "cianfhoghlaim").strip()
    return raw.removeprefix("s3://").strip("/") or "cianfhoghlaim"


def _is_vault_excluded(rel_path: str) -> bool:
    return any(fnmatch(rel_path, pat) or fnmatch(f"/{rel_path}", pat) for pat in DEFAULT_VAULT_EXCLUDES)

CODE_TO_DIR = {m["code"]: m["dir_name"] for m in SUBNATION_META}
DIR_TO_CODE = {m["dir_name"]: m["code"] for m in SUBNATION_META}


SEC_NUMERIC_SUBJECTS: dict[str, str] = {
    "001": "gaeilge",
    "002": "english",
    "003": "mathematics",
    "004": "history",
    "005": "geography",
    "010": "french",
    "011": "german",
    "012": "spanish",
    "018": "art",
    "020": "applied_mathematics",
    "021": "chemistry",
    "022": "physics",
    "024": "agricultural_science",
    "025": "biology",
    "026": "engineering",
    "027": "music",
    "028": "home_economics",
    "032": "computer_science",
    "219": "computer_science",
    "033": "accounting",
    "034": "business",
    "035": "economics",
}

_SEC_CODE_RE = re.compile(r"(?<![A-Za-z0-9])(LC|JC)(\d{3})(?:[A-Za-z]{2,4}|[_\-.]|$)", re.IGNORECASE)
_SUBJECT_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("computer_science", "computer_science"),
    ("computer-science", "computer_science"),
    ("applied_math", "applied_mathematics"),
    ("applied-math", "applied_mathematics"),
    ("chemistry", "chemistry"),
    ("ceimic", "chemistry"),
    ("mathematics", "mathematics"),
    ("maths", "mathematics"),
    ("matamaitic", "mathematics"),
    ("physics", "physics"),
    ("fisic", "physics"),
    ("biology", "biology"),
    ("bitheolaiocht", "biology"),
    ("geography", "geography"),
    ("tireolaiocht", "geography"),
    ("history", "history"),
    ("stair", "history"),
    ("english", "english"),
    ("gaeilge", "gaeilge"),
    ("irish", "gaeilge"),
    ("business", "business"),
    ("accounting", "accounting"),
    ("economics", "economics"),
    ("french", "french"),
    ("german", "german"),
    ("spanish", "spanish"),
    ("music", "music"),
    ("art", "art"),
)


def _classify_pdf(subnation_code: str, rel_parts: tuple[str, ...], filename: str) -> tuple[str, str, str]:
    """Return (qualification, subject_slug, doc_kind) from relative path, SEC code & filename."""
    lower = filename.lower()
    qual = rel_parts[0].lower() if len(rel_parts) >= 2 else "general"
    subject = rel_parts[1].lower() if len(rel_parts) >= 3 and qual in (
        "leaving_certificate",
        "junior_cycle",
        "gcse",
        "a_level",
        "lesson_plans",
        "national_5",
        "higher",
    ) else "general"

    # SEC numeric exam code detection (e.g. LC021ALP100EV.pdf -> leaving_certificate, chemistry, past_paper)
    sec_m = _SEC_CODE_RE.search(filename)
    if sec_m:
        prefix, num = sec_m.group(1).upper(), sec_m.group(2)
        if qual in ("pdf_corpus", "examinations.ie", "general"):
            qual = "leaving_certificate" if prefix == "LC" else "junior_cycle"
        if subject == "general" and num in SEC_NUMERIC_SUBJECTS:
            subject = SEC_NUMERIC_SUBJECTS[num]

    # Subject keyword fallback for unclassified pdf_corpus / ncca.ie / curriculumonline.ie PDFs
    if subject == "general":
        for kw, slug in _SUBJECT_KEYWORDS:
            if kw in lower:
                subject = slug
                break

    if qual == "statistics" or "statistics" in rel_parts:
        doc_kind = "statistics_report"
    elif "marking" in lower or "scheme" in lower or re.search(r"(^|[_\-])ms([_\-.]|$)", lower):
        doc_kind = "marking_scheme"
    elif "circular" in lower or "policy" in lower or "deni" in qual or "gov.ie" in qual:
        doc_kind = "gov_policy"
    elif sec_m or "exam" in lower or "paper" in lower or qual == "examinations.ie":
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
            if _is_vault_excluded(rel.as_posix()):
                continue
            qual, subject, doc_kind = _classify_pdf(code, rel.parts, pdf.name)
            try:
                size_bytes = pdf.stat().st_size
            except OSError:
                size_bytes = 0
            sha = _sha256_prefix(pdf) if compute_hash else hashlib.sha256(str(rel).encode()).hexdigest()[:12]
            s3_key = f"{dir_name}/{qual}/{subject}/{sha}_{pdf.name}"
            active_bucket = _resolve_bucket()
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
                    "s3_uri": f"s3://{active_bucket}/{s3_key}",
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


def upload_records_to_garage_s3(
    records: list[dict[str, Any]],
    *,
    root: Path | None = None,
    limit: int = 50,
    bucket: str | None = None,
) -> dict[str, Any]:
    """Idempotently mirror PDFs to Garage S3 (:3900) skipping already-uploaded SHA keys."""
    import boto3
    from botocore.exceptions import ClientError

    target_bucket = _resolve_bucket(bucket)
    endpoint = (
        os.getenv("GARAGE_S3_ENDPOINT")
        or os.getenv("AWS_ENDPOINT_URL")
        or "http://127.0.0.1:3900"
    ).rstrip("/")
    access_key = os.getenv("GARAGE_ACCESS_KEY_ID", os.getenv("AWS_ACCESS_KEY_ID", ""))
    secret_key = os.getenv("GARAGE_SECRET_ACCESS_KEY", os.getenv("AWS_SECRET_ACCESS_KEY", ""))
    if not access_key or not secret_key:
        env_dev = REPO_ROOT / "bonneagar" / "stacks" / "lakehouse" / ".env.dev"
        if env_dev.exists():
            for ln in env_dev.read_text(encoding="utf-8", errors="ignore").splitlines():
                if ln.startswith(("GARAGE_ACCESS_KEY_ID=", "AWS_ACCESS_KEY_ID=")) and not access_key:
                    access_key = ln.split("=", 1)[1].strip().strip('"').strip("'")
                elif ln.startswith(("GARAGE_SECRET_ACCESS_KEY=", "AWS_SECRET_ACCESS_KEY=")) and not secret_key:
                    secret_key = ln.split("=", 1)[1].strip().strip('"').strip("'")

    if not access_key or not secret_key:
        return {"uploaded": 0, "skipped": 0, "error": "GARAGE_ACCESS_KEY_ID / GARAGE_SECRET_ACCESS_KEY not set"}

    s3 = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="garage",
    )
    base = root or downloads_root()
    uploaded = 0
    skipped = 0
    errors = 0
    for r in records[:limit]:
        if _is_vault_excluded(r["relative_path"]):
            skipped += 1
            continue
        key = r["s3_uri"].replace(f"s3://{target_bucket}/", "", 1)
        local_path = base / r["subnation_dir"] / r["relative_path"]
        if not local_path.exists():
            continue
        try:
            s3.head_object(Bucket=target_bucket, Key=key)
            skipped += 1
            continue
        except ClientError:
            pass
        try:
            s3.upload_file(str(local_path), target_bucket, key, ExtraArgs={"ContentType": "application/pdf"})
            uploaded += 1
        except Exception:
            errors += 1
    return {"uploaded": uploaded, "skipped": skipped, "errors": errors, "bucket": target_bucket}


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync local British Isles PDFs to DuckDB manifest & Garage S3")
    parser.add_argument("--subnation", default="all", help="all | ie | ni | en | sc | wl | im")
    parser.add_argument("--dry-run", action="store_true", help="Classify and summarise without writing")
    parser.add_argument("--write-duckdb", action="store_true", help="Persist manifest into stedding/lakehouse/")
    parser.add_argument("--upload-s3", action="store_true", help="Mirror PDFs into Garage S3 (:3900)")
    parser.add_argument("--limit-s3", type=int, default=50, help="Max PDFs to upload per S3 batch")
    parser.add_argument("--hash-content", action="store_true", help="Compute full file SHA-256 content hashes")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    records = scan_corpus_records(subnation=args.subnation, compute_hash=args.hash_content)
    by_sub: dict[str, int] = {}
    by_kind: dict[str, int] = {}
    classified_subjects = 0
    total_bytes = 0
    for r in records:
        by_sub[r["subnation"]] = by_sub.get(r["subnation"], 0) + 1
        by_kind[r["doc_kind"]] = by_kind.get(r["doc_kind"], 0) + 1
        if r["subject_slug"] != "general":
            classified_subjects += 1
        total_bytes += int(r["size_bytes"])

    written_db: str | None = None
    if args.write_duckdb and not args.dry_run:
        written_db = str(write_manifest_duckdb(records))

    s3_res: dict[str, Any] | None = None
    if args.upload_s3 and not args.dry_run:
        s3_res = upload_records_to_garage_s3(records, limit=args.limit_s3)

    summary = {
        "dry_run": bool(args.dry_run or (not args.write_duckdb and not args.upload_s3)),
        "subnation": args.subnation,
        "pdf_count": len(records),
        "classified_subject_pdfs": classified_subjects,
        "size_mb": round(total_bytes / (1024 * 1024), 2),
        "by_subnation": dict(sorted(by_sub.items())),
        "by_doc_kind": dict(sorted(by_kind.items())),
        "manifest_db": written_db,
        "s3_upload": s3_res,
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
