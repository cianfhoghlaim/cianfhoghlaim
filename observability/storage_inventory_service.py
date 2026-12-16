"""Live Physical-to-Logical Storage & Lakehouse Inventory Service.

Audits:
  1. `../stedding/downloads/british_isles/<subnation>/` (exact PDF counts, file counts,
     size in MB/GB, and per-qualification subject folders on local disk)
  2. Local DuckDB stores in `../stedding/lakehouse/` and `sruth/tuatha/sources/duckdb/`
  3. Live Garage S3 bucket sizes & object counts (via `docker exec lakehouse-garage`)
  4. Live DuckLake Postgres registered tables (`ducklake_cianfhoghlaim` on `:5433`)

Consumed by:
  - `GET /api/ops/storage-map` (Hono API -> `/ops` Tab 5)
  - `observability/syllabus_provenance_service.py` (live hydration badges per subject)
"""

from __future__ import annotations

import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from observability.run_lineage import resolve_stedding_root

REPO_ROOT = Path(__file__).resolve().parents[1]

SUBNATION_META: tuple[dict[str, str], ...] = (
    {
        "code": "ie",
        "dir_name": "republic_of_ireland",
        "name": "Republic of Ireland",
        "tier": "tier_1_priority",
        "authorities": "NCCA · SEC · Dept. of Education · Oide",
        "qualifications": "Leaving Cert (HL/OL), Junior Cycle, Transition Year, Gov Circulars",
    },
    {
        "code": "ni",
        "dir_name": "northern_ireland",
        "name": "Northern Ireland",
        "tier": "tier_1_priority",
        "authorities": "CCEA · DENI · ETI",
        "qualifications": "GCSE, GCE A-Level, KS3, DENI Circulars",
    },
    {
        "code": "en",
        "dir_name": "england",
        "name": "England",
        "tier": "tier_1_priority",
        "authorities": "DfE · Ofqual · NCCE · AQA · Edexcel · OCR",
        "qualifications": "GCSE, A-Level, KS3, NCCE Computing, DfE Policies",
    },
    {
        "code": "sc",
        "dir_name": "scotland",
        "name": "Scotland",
        "tier": "tier_2_transfer",
        "authorities": "SQA · Education Scotland",
        "qualifications": "National 5, Higher, Advanced Higher, CfE (English-medium transfer)",
    },
    {
        "code": "wl",
        "dir_name": "wales",
        "name": "Wales",
        "tier": "tier_2_transfer",
        "authorities": "WJEC / CBAC · Qualifications Wales · Hwb",
        "qualifications": "GCSE Wales, A-Level Wales, Curriculum for Wales (English-medium transfer)",
    },
    {
        "code": "im",
        "dir_name": "isle_of_man",
        "name": "Isle of Man",
        "tier": "tier_2_transfer",
        "authorities": "DESC (gov.im)",
        "qualifications": "Primary, KS3, GCSE & A-Level Equivalency (English-medium transfer)",
    },
)


def downloads_root() -> Path:
    return resolve_stedding_root() / "downloads" / "british_isles"


def scan_subnation_disk(dir_name: str, root: Path | None = None) -> dict[str, Any]:
    """Scan a single sub-nation folder under `stedding/downloads/british_isles/`."""
    base = (root or downloads_root()) / dir_name
    if not base.exists():
        return {
            "exists": False,
            "path": str(base),
            "pdf_count": 0,
            "total_files": 0,
            "size_bytes": 0,
            "size_mb": 0.0,
            "qualification_dirs": {},
            "subject_pdf_counts": {},
        }

    pdf_count = 0
    total_files = 0
    size_bytes = 0
    qual_counts: dict[str, int] = {}
    subject_pdfs: dict[str, int] = {}

    for p in base.rglob("*"):
        if not p.is_file():
            continue
        total_files += 1
        try:
            size_bytes += p.stat().st_size
        except OSError:
            pass
        if p.suffix.lower() == ".pdf":
            pdf_count += 1
            rel = p.relative_to(base).parts
            if rel:
                qual = rel[0]
                qual_counts[qual] = qual_counts.get(qual, 0) + 1
                if len(rel) >= 3 and qual in (
                    "leaving_certificate",
                    "junior_cycle",
                    "gcse",
                    "a_level",
                    "lesson_plans",
                    "national_5",
                    "higher",
                    "gov_policies",
                    "senior_cycle",
                ):
                    subj = rel[1].lower()
                    subject_pdfs[subj] = subject_pdfs.get(subj, 0) + 1

    return {
        "exists": True,
        "path": str(base),
        "pdf_count": pdf_count,
        "total_files": total_files,
        "size_bytes": size_bytes,
        "size_mb": round(size_bytes / (1024 * 1024), 2),
        "qualification_dirs": dict(sorted(qual_counts.items())),
        "subject_pdf_counts": dict(sorted(subject_pdfs.items())),
    }


def _probe_garage_buckets() -> list[dict[str, Any]]:
    buckets = ("cianfhoghlaim", "oideachais", "ducklake", "ducklake-cianfhoghlaim", "lance", "iceberg")
    out: list[dict[str, Any]] = []
    for name in buckets:
        try:
            proc = subprocess.run(
                ["docker", "exec", "lakehouse-garage", "/garage", "bucket", "info", name],
                capture_output=True,
                text=True,
                timeout=4,
            )
            if proc.returncode != 0:
                continue
            size_m = re.search(r"Size:\s+([^\n]+)", proc.stdout)
            obj_m = re.search(r"Objects:\s+(\d+)", proc.stdout)
            out.append(
                {
                    "bucket": name,
                    "objects": int(obj_m.group(1)) if obj_m else 0,
                    "size_human": size_m.group(1).strip() if size_m else "0 B",
                }
            )
        except (OSError, subprocess.SubprocessError):
            break
    return out


def _probe_ducklake_tables() -> list[str]:
    try:
        proc = subprocess.run(
            [
                "docker",
                "exec",
                "lakehouse-postgres",
                "psql",
                "-U",
                "lakekeeper",
                "-d",
                "ducklake_cianfhoghlaim",
                "-tAq",
                "-c",
                "SELECT s.schema_name || '.' || t.table_name "
                "FROM ducklake_table t JOIN ducklake_schema s ON t.schema_id = s.schema_id "
                "WHERE t.end_snapshot IS NULL ORDER BY 1;",
            ],
            capture_output=True,
            text=True,
            timeout=4,
        )
        if proc.returncode != 0:
            return []
        return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    except (OSError, subprocess.SubprocessError):
        return []


def get_storage_and_lakehouse_map(
    *,
    include_live_docker: bool = True,
    downloads_dir: Path | None = None,
) -> dict[str, Any]:
    """Return the complete physical-to-logical storage & sync map."""
    subnations: list[dict[str, Any]] = []
    total_pdfs = 0
    total_files = 0
    total_mb = 0.0

    for meta in SUBNATION_META:
        disk = scan_subnation_disk(meta["dir_name"], root=downloads_dir)
        total_pdfs += disk["pdf_count"]
        total_files += disk["total_files"]
        total_mb += disk["size_mb"]
        subnations.append({**meta, **disk})

    garage = _probe_garage_buckets() if include_live_docker else []
    ducklake_tables = _probe_ducklake_tables() if include_live_docker else []
    garage_objects = sum(b["objects"] for b in garage)

    try:
        from observability.cianchosaint_provenance_service import get_cianchosaint_two_zone_storage

        cianchosaint_zones = get_cianchosaint_two_zone_storage()
    except Exception:  # noqa: BLE001
        cianchosaint_zones = {}

    return {
        "checked_at": datetime.now(UTC).isoformat(),
        "downloads_root": str(downloads_dir or downloads_root()),
        "totals": {
            "pdf_count": total_pdfs,
            "total_files": total_files,
            "size_mb": round(total_mb, 2),
            "size_gb": round(total_mb / 1024.0, 2),
            "garage_objects": garage_objects,
            "ducklake_table_count": len(ducklake_tables),
        },
        "subnations": subnations,
        "garage_buckets": garage,
        "ducklake_tables": ducklake_tables,
        "cianchosaint_two_zone": cianchosaint_zones,
        "sync_gap_note": (
            f"{total_pdfs:,} PDFs ({round(total_mb / 1024.0, 2)} GB) on local disk vs. "
            f"{garage_objects:,} objects currently mirrored in Garage S3 (:3900)."
        ),
        "sync_command": "uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --dry-run",
    }
