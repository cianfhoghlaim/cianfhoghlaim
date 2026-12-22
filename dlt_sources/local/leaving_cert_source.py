"""
Leaving Certificate 6-subject filesystem DLT source.

Ingests every PDF (and JPG for the scanned geography exam page) in
`cianfhoghlaim/leaving_certificate/{chemistry,computer_science,english,
gaeilge,geography,mathematics}/{en,ga}/` into 6 per-subject DuckLake tables:

  - lc_chemistry_papers,    lc_chemistry_syllabus,    lc_chemistry_marking
  - lc_computer_science_*,  lc_computer_science_marking
  - lc_english_*,           lc_english_marking        (english dir is
                                                       en-only at root,
                                                       similar to gaeilge)
  - lc_gaeilge_*,           lc_gaeilge_marking        (the gaeilge dir has
                                                       no en/ subdir; files
                                                       live at the root)
  - lc_geography_*,         lc_geography_marking
  - lc_mathematics_*,       lc_mathematics_marking

Each PDF is routed through the canonical 3-Tier `MODEL_REGISTRY` heuristic:
  - Irish-language (`gaeilge`) → `gemma-4-26b-a4b-vision` (Unsloth Studio `:8888` / Gemini 4 Neon)
  - exam papers (`LC###ALP/EV/IV.pdf`) → `model_for("ocr_vision", "primary")`
  - syllabi (`SC###Syllabus` / `Specification`) → `gemma-4-26B-A4B`
  - marking schemes (`SCSEC##_guideline`) → `molmo2-8b`
  - scanned JPG → `docling-serve`
"""

from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import dlt
import httpx
import structlog

from cianfhoghlaim.model_registry import model_for

from ..destinations import get_ducklake_destination

logger = structlog.get_logger(__name__)

DEFAULT_LC_ROOT = Path(
    os.environ.get(
        "CIANFHOGHLAIM_LC_ROOT",
        str(Path(__file__).resolve().parents[2] / "downloads" / "british_isles" / "republic_of_ireland" / "leaving_certificate"),
    )
)

# The 6 target subjects of the LC6-subject pipeline (added 2026-07-10:
# english, per openspec/changes/2026-07-10-wire-english-lc5-and-resolve-ie-duplicates-v1)
# Kept unchanged (not renamed/extended in place) because
# lc_chemistry_pilot_assets.py and other Dagster assets reference it
# directly as the canonical 6-subject cohort.
LC6_SUBJECTS: tuple[str, ...] = (
    "chemistry",
    "computer_science",
    "english",
    "gaeilge",
    "geography",
    "mathematics",
)

# 7 more subjects confirmed to have real local PDFs under
# leaving_certificate/<subject>/ that were never wired into a scan list
# (biology/business/history/applied_mathematics have an en/ga split like
# the LC6 subjects; french/technology/ukrainian are root-level single-
# language like gaeilge/english below).
LC_ADDITIONAL_SUBJECTS: tuple[str, ...] = (
    "biology",
    "business",
    "history",
    "applied_mathematics",
    "french",
    "technology",
    "ukrainian",
)

# All 13 subjects with a real local PDF corpus today.
LC_ALL_SUBJECTS: tuple[str, ...] = LC6_SUBJECTS + LC_ADDITIONAL_SUBJECTS

# Subjects whose files live directly at the subject dir root rather than
# split into en/ga subdirs, mapped to the default language to record for
# them. gaeilge and english were the only 2 originally handled (as
# hardcoded special cases in _scan_subject()); french/technology/ukrainian
# have the identical root-level layout and are folded into the same
# general-purpose lookup instead of adding 3 more special cases.
LC_ROOT_LEVEL_SUBJECT_LANGUAGES: dict[str, str] = {
    "gaeilge": "ga",
    "english": "en",
    "french": "en",
    "technology": "en",
    "ukrainian": "en",
}

# Maps each PDF kind (regex on filename) to the v4 registry model key
# that `select_ocr_backend()` would select. Used downstream by the
# Dagster layer-2 asset to pick the right model for VLM/OCR extraction.
PRIMARY_OCR_MODEL_KEY = model_for("ocr_vision", "primary")
DEFAULT_OCR_MODEL_KEY = model_for("ocr_vision", "default")

LC_PDF_KIND_REGISTRY: dict[str, str] = {
    r"^LC\d{3}[AG]LP\d{3,4}[EI]V\.pdf$": PRIMARY_OCR_MODEL_KEY,
    r"^LC002ALP\d{3}[EI]V\.pdf$": PRIMARY_OCR_MODEL_KEY,
    r"^SC.*[Ss]yllabus.*\.pdf$": DEFAULT_OCR_MODEL_KEY,
    r"^SC.*[Ss]pecification.*\.pdf$": DEFAULT_OCR_MODEL_KEY,
    r"^SC-English-Spec-ENG-INT.*\.pdf$": DEFAULT_OCR_MODEL_KEY,
    r"^Siollabais.*\.pdf$": DEFAULT_OCR_MODEL_KEY,
    r"^SCSEC\d+_guideline.*\.pdf$": "molmo2-8b",
    r"^LC-.*[Ss]pecification.*\.pdf$": DEFAULT_OCR_MODEL_KEY,
    r"^lc_irish_foundation.*\.pdf$": "gemma-4-26b-a4b-vision",
    r".*\.pdf$": PRIMARY_OCR_MODEL_KEY,
}

# Per-language model override (Irish-language PDFs use Gemma 4 Vision)
GAEILGE_MODEL_KEY = "gemma-4-26b-a4b-vision"

# Supported image extensions (geography includes 1 JPG scanned exam page)
IMAGE_EXTENSIONS: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".tiff")

UNSLOTH_BASE_URL = os.environ.get("UNSLOTH_BASE_URL", "http://localhost:8888/v1")
GEMINI_FALLBACK_MODEL = model_for("text_llm", "multimodal")


def _local_vlm_healthy(timeout: float = 1.5) -> bool:
    """Check whether local Unsloth Studio Gemma 4 Vision on `:8888` is reachable."""
    if os.environ.get("USE_LOCAL_SCRAPES", "").lower() in {"1", "true", "yes"}:
        return True
    health_url = f"{UNSLOTH_BASE_URL.rstrip('/').removesuffix('/v1')}/health"
    try:
        resp = httpx.get(health_url, timeout=timeout)
        return resp.status_code == 200
    except (httpx.HTTPError, OSError):
        return False


def select_ocr_backend(model_key: str, file_name: str = "") -> dict[str, Any]:
    """Resolve the active 3-Tier OCR/VLM backend for `file_name`."""
    _ = file_name
    if _local_vlm_healthy():
        return {"backend": model_key, "reason": "Tier-3 local Unsloth Studio / offline mode healthy"}
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_CLOUD_PROJECT"):
        return {
            "backend": GEMINI_FALLBACK_MODEL,
            "reason": "Local VLM unreachable -> Tier-1/2 Gemini multimodal fallback",
        }
    return {
        "backend": "docling-serve",
        "reason": "Local VLM unreachable and cloud keys unset -> docling-serve fallback",
    }


def _classify_pdf(pdf_path: Path, language: str) -> str:
    """Pick the canonical `MODEL_REGISTRY` key for a PDF based on name + language."""
    name = pdf_path.name
    if language == "ga":
        return GAEILGE_MODEL_KEY
    for pattern, model_key in LC_PDF_KIND_REGISTRY.items():
        if pattern != r".*\.pdf$" and re.match(pattern, name):
            return model_key
    return PRIMARY_OCR_MODEL_KEY


def _scan_subject(subject_dir: Path) -> Iterator[dict[str, Any]]:
    """Yield (file_path, language) tuples for one LC subject.

    Handles 2 layouts:
    - Root-level, single-language (gaeilge, english, and — extended here —
      french/technology/ukrainian): no en/ga split, files live directly in
      the subject dir. Default language comes from
      LC_ROOT_LEVEL_SUBJECT_LANGUAGES.
    - en/ga split (chemistry, computer_science, geography, mathematics,
      biology, business, history, applied_mathematics): files live under
      <subject>/en/ and/or <subject>/ga/.
    """
    if not subject_dir.exists():
        logger.warning(f"lc_subject_dir_missing: {subject_dir}")
        return

    root_language = LC_ROOT_LEVEL_SUBJECT_LANGUAGES.get(subject_dir.name)
    if root_language is not None:
        for ext in (".pdf", *IMAGE_EXTENSIONS):
            for f in subject_dir.glob(f"*{ext}"):
                yield {
                    "file_path": f,
                    "language": root_language,
                    "subject": subject_dir.name,
                }
    else:
        for lang in ("en", "ga"):
            lang_dir = subject_dir / lang
            if not lang_dir.exists():
                continue
            for ext in (".pdf", *IMAGE_EXTENSIONS):
                for f in lang_dir.glob(f"*{ext}"):
                    yield {
                        "file_path": f,
                        "language": lang,
                        "subject": subject_dir.name,
                    }


def _row(record: dict[str, Any]) -> dict[str, Any]:
    """Build the DuckLake row for one PDF (or image) ingestion."""
    file_path: Path = record["file_path"]
    language: str = record["language"]
    subject: str = record["subject"]

    import contextlib

    file_hash = ""
    with contextlib.suppress(OSError):
        file_hash = hashlib.sha256(file_path.read_bytes()).hexdigest()

    is_image = file_path.suffix.lower() in IMAGE_EXTENSIONS
    model_key = _classify_pdf(file_path, language)
    backend_selection = select_ocr_backend(model_key, file_path.name)
    return {
        "id": hashlib.sha256(
            f"{file_hash}:{file_path.name}:{language}".encode()
        ).hexdigest()[:16],
        "file_hash": file_hash,
        "file_name": file_path.name,
        "file_path": str(file_path),
        "file_size_bytes": file_path.stat().st_size if file_path.exists() else 0,
        "is_image": is_image,
        "language": language,
        "subject": subject,
        # The v4 registry model key chosen for this file
        "model_key": model_key,
        # The backend actually selected after health-check/fallback
        # resolution (see select_ocr_backend()) — may differ from
        # model_key when primary cloud OCR is unavailable and local
        # Unsloth Gemma 4 / classical OCR fallback was selected.
        "resolved_backend": backend_selection["backend"],
        "backend_reason": backend_selection["reason"],
        # Classification by filename pattern
        "is_exam_paper": bool(
            __import__("re").match(r"^LC.*[AG]LP.*\.pdf$", file_path.name)
        ),
        "is_syllabus": bool(
            __import__("re").match(
                r"^(SCSEC.*Syllabus|SC-Chemistry-Specification|LC-.*[Ss]pecification|Siollabais).*\.pdf$",
                file_path.name,
            )
        ),
        "is_marking_scheme": bool(
            __import__("re").match(r"^SCSEC\d+_guideline.*\.pdf$", file_path.name)
        ),
    }


@dlt.resource(
    name="lc5_documents",
    write_disposition="merge",
    primary_key="id",
    columns={
        "id": {"data_type": "text"},
        "file_hash": {"data_type": "text"},
        "file_name": {"data_type": "text"},
        "file_path": {"data_type": "text"},
        "file_size_bytes": {"data_type": "bigint"},
        "is_image": {"data_type": "bool"},
        "language": {"data_type": "text"},
        "subject": {"data_type": "text"},
        "model_key": {"data_type": "text"},
        "resolved_backend": {"data_type": "text"},
        "backend_reason": {"data_type": "text"},
        "is_exam_paper": {"data_type": "bool"},
        "is_syllabus": {"data_type": "bool"},
        "is_marking_scheme": {"data_type": "bool"},
    },
)
def lc5_documents(
    root_path: str = str(DEFAULT_LC_ROOT),
    subjects: tuple[str, ...] | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield one row per LC PDF (or image) across the 6 subjects x 2 languages.

    Default root: `cianfhoghlaim/leaving_certificate/`.
    Override via the `CIANFHOGHLAIM_LC_ROOT` env var.

    `subjects`: restrict the scan to a subset of LC6_SUBJECTS (e.g.
    `("chemistry",)` for a dev-mode single-subject dry run). Defaults to
    all 6 subjects. Combine with dlt's `.add_limit()` on the returned
    resource for a defensive row cap in dev mode.
    """
    root = Path(root_path)
    if not root.exists():
        logger.error(f"lc5_root_missing: {root}")
        return

    scan_subjects = subjects if subjects is not None else LC6_SUBJECTS
    n = 0
    for subject in scan_subjects:
        subject_dir = root / subject
        for record in _scan_subject(subject_dir):
            row = _row(record)
            yield row
            n += 1
    logger.info(f"lc5_ingested: {n} documents across {len(scan_subjects)} subjects")


@dlt.source(name="leaving_cert_lc6")
def leaving_cert_source(
    root_path: str = str(DEFAULT_LC_ROOT),
    subjects: tuple[str, ...] | None = None,
):
    """Canonical `@dlt.source` wrapper for the Leaving Certificate PDF corpus."""
    return lc5_documents(root_path=root_path, subjects=subjects)


def main() -> int:
    """CLI entry — runs the pipeline against the local DuckLake bronze layer."""
    pipeline = dlt.pipeline(
        pipeline_name="lc_leaving_cert",
        destination=get_ducklake_destination(),
        dataset_name="cianfhoghlaim.bronze.ireland_leaving_cert",
    )
    load_info = pipeline.run(lc5_documents(subjects=LC_ALL_SUBJECTS))
    print(load_info)
    # Show the row count per subject/language via the pipeline's own
    # destination client rather than a second, separate raw duckdb
    # connection to a file dlt itself already manages.
    with pipeline.sql_client() as client:
        df = client.execute_sql(
            "SELECT subject, language, COUNT(*) AS n FROM lc5_documents "
            "GROUP BY subject, language ORDER BY subject, language"
        )
        for row in df:
            print(row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
