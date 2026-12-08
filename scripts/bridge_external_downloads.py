#!/usr/bin/env python3
"""scripts/bridge_external_downloads.py — Indexes the canonical 8-subnation British Isles corpus.

Scans:
  <repo_root>/downloads/british_isles/{republic_of_ireland,northern_ireland,england,scotland,wales,isle_of_man,jersey,guernsey}
(symlinked to /Users/cianmacandeisigh/dev/stedding/downloads/british_isles)
and writes:
  <repo_root>/stedding/ingest_queue/unified_manifest.parquet
  <repo_root>/stedding/ingest_queue/manifest_summary.json

Uses Polars + PyArrow with zero storage duplication: DLT sources and Dagster sensors query
this manifest first and fall back to Firecrawl v4 for live delta discovery.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

try:
    import polars as pl
except ImportError:  # pragma: no cover - fallback before uv sync installs polars
    pl = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[1]
EXTERNAL_ROOT = REPO_ROOT / "downloads" / "british_isles"
OUTPUT_DIR = REPO_ROOT / "stedding" / "ingest_queue"
OUTPUT_PARQUET = OUTPUT_DIR / "unified_manifest.parquet"
OUTPUT_SUMMARY = OUTPUT_DIR / "manifest_summary.json"

SUBNATION_SLUGS: dict[str, str] = {
    "republic_of_ireland": "ie",
    "northern_ireland": "ni",
    "england": "eng",
    "scotland": "sct",
    "wales": "wls",
    "isle_of_man": "im",
    "jersey": "je",
    "guernsey": "gg",
}


def compute_sha256(path: Path) -> str:
    """Compute SHA-256 with 64 KB chunking."""
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return ""


def classify_document(rel_path: str, filename: str) -> dict[str, str]:
    """Classify canonical subnation, slug, language, authority, subject, phase, level, and doc type."""
    parts = Path(rel_path).parts
    top_folder = parts[0].lower() if parts else ""
    path_lower = rel_path.lower()
    fn_lower = filename.lower()

    # 1. Canonical Subnation & Slug
    if top_folder in SUBNATION_SLUGS:
        jurisdiction = top_folder
    elif "republic_of_ireland" in path_lower or "ireland/" in path_lower:
        jurisdiction = "republic_of_ireland"
    elif "northern_ireland" in path_lower:
        jurisdiction = "northern_ireland"
    elif "scotland" in path_lower:
        jurisdiction = "scotland"
    elif "england" in path_lower:
        jurisdiction = "england"
    elif "wales" in path_lower:
        jurisdiction = "wales"
    elif "isle_of_man" in path_lower:
        jurisdiction = "isle_of_man"
    elif "jersey" in path_lower:
        jurisdiction = "jersey"
    elif "guernsey" in path_lower:
        jurisdiction = "guernsey"
    else:
        jurisdiction = "republic_of_ireland"
    subnation_slug = SUBNATION_SLUGS[jurisdiction]

    # 2. ISO Language (en, ga, gd, sco, uls, cy, gv, nrf)
    if any(tok in path_lower or tok in fn_lower for tok in ("/ga/", "_ga.", "-ga-", "gaeilge", "irish_medium")):
        language = "ga"
    elif any(tok in path_lower or tok in fn_lower for tok in ("/gd/", "gaidhlig", "gaelic_medium", "storlann")):
        language = "gd"
    elif "ulster_scots" in path_lower or "ulster-scots" in fn_lower:
        language = "uls"
    elif any(tok in path_lower or tok in fn_lower for tok in ("/sco/", "scots_language", "lallans")):
        language = "sco"
    elif any(tok in path_lower or tok in fn_lower for tok in ("/cy/", "cymraeg", "welsh_medium")):
        language = "cy"
    elif any(tok in path_lower or tok in fn_lower for tok in ("/gv/", "gaelg", "manx")):
        language = "gv"
    elif any(tok in path_lower or tok in fn_lower for tok in ("jerriais", "guernesiais", "/nrf/")):
        language = "nrf"
    else:
        language = "en"

    # 3. Educational Authority
    if "examinations.ie" in path_lower:
        authority = "sec_examinations_ie"
    elif "curriculumonline.ie" in path_lower:
        authority = "ncca_curriculumonline_ie"
    elif "ncca.ie" in path_lower:
        authority = "ncca_ie"
    elif "oide.ie" in path_lower:
        authority = "oide_ie"
    elif "ncce" in path_lower or "lesson_plans/computing" in path_lower or "teachcomputing" in path_lower:
        authority = "uk_ncce"
    elif "aqa" in path_lower:
        authority = "uk_aqa"
    elif "ocr" in path_lower:
        authority = "uk_ocr"
    elif "edexcel" in path_lower or "pearson" in path_lower:
        authority = "uk_pearson_edexcel"
    elif "ccea" in path_lower:
        authority = "ni_ccea"
    elif "comhairle" in path_lower:
        authority = "ni_comhairle_na_gaelscolaiochta"
    elif "ulster_scots" in path_lower:
        authority = "ni_ulster_scots_agency"
    elif "sqa" in path_lower:
        authority = "sct_sqa"
    elif "storlann" in path_lower:
        authority = "sct_storlann"
    elif "scotslanguage" in path_lower:
        authority = "sct_scots_language_centre"
    elif "education.gov.scot" in path_lower or jurisdiction == "scotland":
        authority = "sct_education_scotland"
    elif "wjec" in path_lower or "cbac" in path_lower:
        authority = "wls_wjec_cbac"
    elif "hwb.gov.wales" in path_lower or jurisdiction == "wales":
        authority = "wls_hwb"
    elif jurisdiction == "england":
        authority = "eng_dfe_gov_uk"
    elif jurisdiction == "northern_ireland":
        authority = "ni_deni"
    else:
        authority = f"{subnation_slug}_department_of_education"

    # 4. Subject
    if any(k in path_lower or k in fn_lower for k in ("chemistry", "ceimic")):
        subject = "chemistry"
    elif any(k in path_lower or k in fn_lower for k in ("computer", "computing", "python", "scratch")):
        subject = "computing"
    elif any(k in path_lower or k in fn_lower for k in ("applied_math", "applied-math")):
        subject = "applied_mathematics"
    elif any(k in path_lower or k in fn_lower for k in ("math", "mata", "algebra", "calculus")):
        subject = "mathematics"
    elif any(k in path_lower or k in fn_lower for k in ("biology", "bitheolaiocht")):
        subject = "biology"
    elif any(k in path_lower or k in fn_lower for k in ("physics", "fisic")):
        subject = "physics"
    elif any(k in path_lower or k in fn_lower for k in ("gaeilge", "irish")):
        subject = "gaeilge"
    elif any(k in path_lower or k in fn_lower for k in ("gaidhlig", "scottish_gaelic")):
        subject = "gaidhlig"
    elif "scots" in path_lower or "scots" in fn_lower:
        subject = "scots"
    elif any(k in path_lower or k in fn_lower for k in ("english", "bearla", "literacy")):
        subject = "english"
    elif any(k in path_lower or k in fn_lower for k in ("geography", "tireolaiocht")):
        subject = "geography"
    elif any(k in path_lower or k in fn_lower for k in ("history", "stair")):
        subject = "history"
    elif any(k in path_lower or k in fn_lower for k in ("business", "gnó")):
        subject = "business"
    elif any(k in path_lower or k in fn_lower for k in ("accounting", "cuntasaiocht")):
        subject = "accounting"
    elif any(k in path_lower or k in fn_lower for k in ("french", "fraincis")):
        subject = "french"
    elif any(k in path_lower or k in fn_lower for k in ("music", "ceol")):
        subject = "music"
    elif any(k in path_lower or k in fn_lower for k in ("art", "ealain")):
        subject = "art"
    elif any(k in path_lower or k in fn_lower for k in ("ukrain", "570")):
        subject = "ukrainian"
    else:
        subject = "cross_curricular"

    # 5. Education Phase & Level
    if any(k in path_lower for k in ("aistear", "eyfs", "early_level", "foundation_stage")):
        education_phase = "early_years"
        level = "early_years"
    elif any(k in path_lower for k in ("primary", "ks1", "ks2", "key_stage_1", "key_stage_2", "first_level", "second_level")):
        education_phase = "primary"
        level = "primary"
    elif any(k in path_lower for k in ("junior_cycle", "ks3", "key_stage_3", "third_level", "fourth_level", "bge")):
        education_phase = "lower_secondary"
        level = "junior_cycle" if subnation_slug == "ie" else "ks3_bge"
    elif any(
        k in path_lower
        for k in (
            "leaving_cert",
            "senior_cycle",
            "gcse",
            "ks4",
            "a_level",
            "a-level",
            "gce",
            "national_4",
            "national_5",
            "higher",
            "advanced_higher",
        )
    ):
        education_phase = "upper_secondary"
        level = "senior_cycle" if subnation_slug == "ie" else "upper_secondary"
    else:
        education_phase = "unspecified"
        level = "unspecified"

    # 6. Document Type
    if any(k in fn_lower for k in ("marking", "ms_", "scheme")):
        doc_type = "marking_scheme"
    elif any(k in fn_lower for k in ("exam", "paper", "ev_")):
        doc_type = "exam_paper"
    elif any(k in fn_lower for k in ("syllabus", "curriculum", "spec")):
        doc_type = "curriculum_syllabus"
    elif any(k in fn_lower for k in ("lesson", "plan", "quick_read")):
        doc_type = "lesson_plan"
    elif any(k in fn_lower for k in ("guide", "teacher")):
        doc_type = "teacher_guide"
    else:
        doc_type = "educational_material"

    return {
        "jurisdiction": jurisdiction,
        "subnation_slug": subnation_slug,
        "language": language,
        "authority": authority,
        "subject": subject,
        "education_phase": education_phase,
        "level": level,
        "document_type": doc_type,
    }


def build_manifest() -> None:
    if not EXTERNAL_ROOT.exists():
        print(f"ERROR: External downloads directory not found at {EXTERNAL_ROOT}")
        sys.exit(1)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Scanning British Isles corpus: {EXTERNAL_ROOT}...")

    records: list[dict[str, Any]] = []
    supported_extensions = {".pdf", ".json", ".docx", ".parquet", ".csv", ".xlsx", ".md"}

    for root, _, files in os.walk(EXTERNAL_ROOT, followlinks=True):
        for f in files:
            if f.startswith(".") or f.endswith(".DS_Store"):
                continue
            path = Path(root) / f
            ext = path.suffix.lower()
            if ext not in supported_extensions:
                continue

            rel = path.relative_to(EXTERNAL_ROOT).as_posix()
            size = path.stat().st_size
            meta = classify_document(rel, f)

            records.append(
                {
                    "file_path": str(path.resolve()),
                    "relative_path": rel,
                    "file_name": f,
                    "extension": ext,
                    "size_bytes": size,
                    "sha256": compute_sha256(path) if ext == ".pdf" and size < 25_000_000 else "",
                    "jurisdiction": meta["jurisdiction"],
                    "subnation_slug": meta["subnation_slug"],
                    "language": meta["language"],
                    "authority": meta["authority"],
                    "subject": meta["subject"],
                    "education_phase": meta["education_phase"],
                    "level": meta["level"],
                    "document_type": meta["document_type"],
                }
            )

    print(f"Indexed {len(records)} British Isles files.")

    schema = pa.schema(
        [
            ("file_path", pa.string()),
            ("relative_path", pa.string()),
            ("file_name", pa.string()),
            ("extension", pa.string()),
            ("size_bytes", pa.int64()),
            ("sha256", pa.string()),
            ("jurisdiction", pa.string()),
            ("subnation_slug", pa.string()),
            ("language", pa.string()),
            ("authority", pa.string()),
            ("subject", pa.string()),
            ("education_phase", pa.string()),
            ("level", pa.string()),
            ("document_type", pa.string()),
        ]
    )

    if pl is not None and records:
        df = pl.from_dicts(records)
        df.write_parquet(OUTPUT_PARQUET, compression="snappy")
        by_juris = dict(df.group_by("jurisdiction").len().iter_rows())
        by_slug = dict(df.group_by("subnation_slug").len().iter_rows())
        by_lang = dict(df.group_by("language").len().iter_rows())
        by_phase = dict(df.group_by("education_phase").len().iter_rows())
        by_subj = dict(df.group_by("subject").len().iter_rows())
        by_type = dict(df.group_by("document_type").len().iter_rows())
        total_bytes = int(df["size_bytes"].sum())
    else:
        table = pa.Table.from_pylist(records, schema=schema)
        pq.write_table(table, OUTPUT_PARQUET, compression="snappy")
        by_juris, by_slug, by_lang, by_phase, by_subj, by_type = {}, {}, {}, {}, {}, {}
        total_bytes = 0
        for r in records:
            by_juris[r["jurisdiction"]] = by_juris.get(r["jurisdiction"], 0) + 1
            by_slug[r["subnation_slug"]] = by_slug.get(r["subnation_slug"], 0) + 1
            by_lang[r["language"]] = by_lang.get(r["language"], 0) + 1
            by_phase[r["education_phase"]] = by_phase.get(r["education_phase"], 0) + 1
            by_subj[r["subject"]] = by_subj.get(r["subject"], 0) + 1
            by_type[r["document_type"]] = by_type.get(r["document_type"], 0) + 1
            total_bytes += r["size_bytes"]

    summary = {
        "total_files": len(records),
        "total_size_mb": round(total_bytes / (1024 * 1024), 2),
        "by_jurisdiction": by_juris,
        "by_subnation_slug": by_slug,
        "by_language": by_lang,
        "by_education_phase": by_phase,
        "by_subject": by_subj,
        "by_document_type": by_type,
    }

    OUTPUT_SUMMARY.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Written unified manifest to {OUTPUT_PARQUET} and summary to {OUTPUT_SUMMARY}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    build_manifest()
