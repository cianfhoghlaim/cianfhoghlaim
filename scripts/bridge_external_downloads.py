#!/usr/bin/env python3
"""scripts/bridge_external_downloads.py — Indexes downloaded external British Isles corpus.

Bridges the 4,670+ external PDFs and lesson plan files from:
  /Users/cianmacandeisigh/dev/united_kingdom_of_great_britain_and_northern_ireland/cianfhoghlaim/downloads/british_isles
into:
  stedding/ingest_queue/unified_manifest.parquet

Zero storage duplication: references original paths by file pointer and SHA-256.
Enables DLT sources and Dagster assets to process local files with Firecrawl v3 fallback.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

import pyarrow as pa
import pyarrow.parquet as pq

EXTERNAL_ROOT = Path("/Users/cianmacandeisigh/dev/united_kingdom_of_great_britain_and_northern_ireland/cianfhoghlaim/downloads/british_isles")
OUTPUT_DIR = Path("stedding/ingest_queue")
OUTPUT_PARQUET = OUTPUT_DIR / "unified_manifest.parquet"
OUTPUT_SUMMARY = OUTPUT_DIR / "manifest_summary.json"


def compute_sha256(path: Path) -> str:
    """Compute sha256 with 64KB chunking."""
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def classify_document(rel_path: str, filename: str) -> Dict[str, str]:
    """Classify jurisdiction, authority, subject, level, and document type."""
    path_lower = rel_path.lower()
    fn_lower = filename.lower()

    # Jurisdiction
    if "republic_of_ireland" in path_lower:
        jurisdiction = "republic_of_ireland"
    elif "england" in path_lower:
        jurisdiction = "england"
    elif "northern_ireland" in path_lower:
        jurisdiction = "northern_ireland"
    elif "isle_of_man" in path_lower:
        jurisdiction = "isle_of_man"
    else:
        jurisdiction = "british_isles_other"

    # Authority
    if "examinations.ie" in path_lower:
        authority = "examinations.ie"
    elif "curriculumonline.ie" in path_lower:
        authority = "curriculumonline.ie"
    elif "ncca.ie" in path_lower:
        authority = "ncca.ie"
    elif "oide.ie" in path_lower:
        authority = "oide.ie"
    elif "ncce" in path_lower or "lesson_plans/computing" in path_lower:
        authority = "uk_ncce"
    elif "aqa" in path_lower:
        authority = "uk_aqa"
    else:
        authority = "department_of_education"

    # Subject
    if any(k in path_lower or k in fn_lower for k in ["chemistry", "ceimic"]):
        subject = "chemistry"
    elif any(k in path_lower or k in fn_lower for k in ["computer", "computing", "python", "scratch"]):
        subject = "computing"
    elif any(k in path_lower or k in fn_lower for k in ["math", "mata", "algebra", "calculus"]):
        subject = "mathematics"
    elif any(k in path_lower or k in fn_lower for k in ["gaeilge", "irish", "t1", "t2"]):
        subject = "irish"
    elif any(k in path_lower or k in fn_lower for k in ["ukrain", "570"]):
        subject = "ukrainian"
    elif any(k in path_lower or k in fn_lower for k in ["english", "bearla"]):
        subject = "english"
    elif any(k in path_lower or k in fn_lower for k in ["geography", "tireolaiocht"]):
        subject = "geography"
    else:
        subject = "cross_curricular"

    # Level
    if "leaving_cert" in path_lower or "senior_cycle" in path_lower:
        level = "senior_cycle"
    elif "junior_cycle" in path_lower:
        level = "junior_cycle"
    elif "primary" in path_lower or "aistear" in path_lower:
        level = "primary"
    elif "gcse" in path_lower or "ks4" in path_lower:
        level = "gcse_ks4"
    elif "ks3" in path_lower:
        level = "ks3"
    elif "ks2" in path_lower:
        level = "ks2"
    else:
        level = "unspecified"

    # Document type
    if any(k in fn_lower for k in ["marking", "ms_", "scheme"]):
        doc_type = "marking_scheme"
    elif any(k in fn_lower for k in ["exam", "paper", "ev_"]):
        doc_type = "exam_paper"
    elif any(k in fn_lower for k in ["syllabus", "curriculum", "spec"]):
        doc_type = "curriculum_syllabus"
    elif any(k in fn_lower for k in ["lesson", "plan", "quick_read"]):
        doc_type = "lesson_plan"
    elif any(k in fn_lower for k in ["guide", "teacher"]):
        doc_type = "teacher_guide"
    else:
        doc_type = "educational_material"

    return {
        "jurisdiction": jurisdiction,
        "authority": authority,
        "subject": subject,
        "level": level,
        "document_type": doc_type,
    }


def build_manifest() -> None:
    if not EXTERNAL_ROOT.exists():
        print(f"ERROR: External downloads directory not found at {EXTERNAL_ROOT}")
        sys.exit(1)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Scanning external corpus: {EXTERNAL_ROOT}...")

    records: List[Dict[str, Any]] = []
    supported_extensions = {".pdf", ".json", ".docx", ".parquet", ".csv"}

    for root, _, files in os.walk(EXTERNAL_ROOT):
        for f in files:
            if f.startswith(".") or f.endswith(".DS_Store"):
                continue
            path = Path(root) / f
            ext = path.suffix.lower()
            if ext not in supported_extensions:
                continue

            rel = str(path.relative_to(EXTERNAL_ROOT))
            size = path.stat().st_size
            meta = classify_document(rel, f)

            records.append({
                "file_path": str(path.resolve()),
                "relative_path": rel,
                "file_name": f,
                "extension": ext,
                "size_bytes": size,
                "sha256": compute_sha256(path) if ext == ".pdf" and size < 25000000 else "",
                "jurisdiction": meta["jurisdiction"],
                "authority": meta["authority"],
                "subject": meta["subject"],
                "level": meta["level"],
                "document_type": meta["document_type"],
            })

    print(f"Indexed {len(records)} external files.")

    # Convert to PyArrow Table
    schema = pa.schema([
        ("file_path", pa.string()),
        ("relative_path", pa.string()),
        ("file_name", pa.string()),
        ("extension", pa.string()),
        ("size_bytes", pa.int64()),
        ("sha256", pa.string()),
        ("jurisdiction", pa.string()),
        ("authority", pa.string()),
        ("subject", pa.string()),
        ("level", pa.string()),
        ("document_type", pa.string()),
    ])

    table = pa.Table.from_pylist(records, schema=schema)
    pq.write_table(table, OUTPUT_PARQUET, compression="snappy")
    print(f"Written unified manifest to {OUTPUT_PARQUET}")

    # Summary
    by_subj: Dict[str, int] = {}
    by_juris: Dict[str, int] = {}
    by_type: Dict[str, int] = {}
    total_bytes = 0

    for r in records:
        by_subj[r["subject"]] = by_subj.get(r["subject"], 0) + 1
        by_juris[r["jurisdiction"]] = by_juris.get(r["jurisdiction"], 0) + 1
        by_type[r["document_type"]] = by_type.get(r["document_type"], 0) + 1
        total_bytes += r["size_bytes"]

    summary = {
        "total_files": len(records),
        "total_size_mb": round(total_bytes / (1024 * 1024), 2),
        "by_jurisdiction": by_juris,
        "by_subject": by_subj,
        "by_document_type": by_type,
    }

    with open(OUTPUT_SUMMARY, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"Written summary to {OUTPUT_SUMMARY}")
    print("\nSummary Breakdown:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    build_manifest()
