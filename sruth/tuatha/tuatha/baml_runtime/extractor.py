"""tuatha.baml_runtime.extractor — rung-3 to rung-4 BAML runner."""
from __future__ import annotations
import asyncio, hashlib, json
from pathlib import Path
from typing import Any
import duckdb
from . import SUBJECTS, CATEGORY_TO_FUNCTION, extract_for_row


def _resolve_db_path() -> Path:
    p = (Path(__file__).resolve().parent.parent.parent
         / "sources" / "duckdb" / "tuatha_official_documents.duckdb")
    s = str(p)
    return Path("/tmp/" + s[len("/private/tmp/"):]) if s.startswith("/private/tmp/") else p


DB_PATH = _resolve_db_path()
CATEGORIES = list(CATEGORY_TO_FUNCTION.keys())
RUNG4_DDL = """
CREATE TABLE IF NOT EXISTS baml_extractions (
    ingest_id    VARCHAR  NOT NULL,
    subject      VARCHAR  NOT NULL,
    category     VARCHAR  NOT NULL,
    language     VARCHAR  NOT NULL,
    rung1_sha256 VARCHAR  NOT NULL,
    source_page  INT,
    output_json  VARCHAR,
    confidence   FLOAT,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (ingest_id)
);
"""


def _read_rung1_rows(db, subject, language):
    sql = ("SELECT source_key, source_name, jurisdiction, level, language, "
           "subject, pdf_path, file_size_bytes, page_count, sha256_hash, "
           "source_kind, first_page_text "
           "FROM (SELECT * FROM official_documents WHERE subject = ? AND language = ?) "
           "JOIN (SELECT pdf_path AS p_path, MAX(first_page_text) AS first_page_text "
           "FROM pdf_page_metadata WHERE page_number = 1 GROUP BY p_path) "
           "ON pdf_path = p_path")
    rows = db.execute(sql, [subject, language]).fetchall()
    cols = [d[0] for d in db.description]
    return [dict(zip(cols, r)) for r in rows]


def filter_categories_with_system1(
    row: dict[str, Any],
    categories: list[str],
    system1_prefilter_fn: Any = None,
    *,
    min_companion_noul: float = 0.50,
    uncertain_low: float = 0.30,
    uncertain_high: float = 0.70,
) -> tuple[list[str], int]:
    """Optionally narrow ``categories`` via a System-1 ``primary_category`` + Companion Noul verdict.

    When ``system1_prefilter_fn`` is ``None``, returns ``(categories, 0)`` unchanged.
    The callable receives ``(row, categories)`` and may return a dict with:
      - ``is_extractable_curriculum_content`` (float Noul probability, optional)
      - ``primary_category`` (str or list[str], optional)
      - ``confidence`` (float, optional)
    Uncertain Companion Noul probabilities (``0.30..0.70``) fail open to preserve recall.
    """
    if system1_prefilter_fn is None:
        return list(categories), 0

    verdict = system1_prefilter_fn(row, list(categories))
    if not isinstance(verdict, dict):
        return list(categories), 0

    p_extract = verdict.get("is_extractable_curriculum_content")
    if p_extract is not None:
        p_val = float(p_extract)
        # Companion Noul rejects boilerplate / non-curriculum rows outright.
        if p_val <= uncertain_low:
            return [], len(categories)
        # Tri-band uncertainty (0.30..0.70) fails open to keep recall high.
        if p_val < uncertain_high:
            return list(categories), 0

    primary = verdict.get("primary_category")
    if isinstance(primary, str) and primary in categories:
        selected = [primary]
        return selected, len(categories) - len(selected)
    if isinstance(primary, (list, tuple, set)):
        selected = [c for c in categories if c in primary]
        if selected:
            return selected, len(categories) - len(selected)

    return list(categories), 0


async def run_for_subject(
    db,
    subject,
    language="en",
    *,
    system1_prefilter_fn: Any = None,
):
    rows = _read_rung1_rows(db, subject, language)
    n_extracted = 0
    n_failed = 0
    skipped_by_system1 = 0
    for r in rows:
        selected_cats, n_skipped = filter_categories_with_system1(
            r, CATEGORIES, system1_prefilter_fn=system1_prefilter_fn
        )
        skipped_by_system1 += n_skipped
        for cat in selected_cats:
            ingest_id = hashlib.sha256((r["sha256_hash"] + ":" + cat).encode()).hexdigest()[:16]
            output = await extract_for_row(subject, cat, language, r)
            if output is None:
                n_failed += 1; continue
            try:
                if hasattr(output, "model_dump"):
                    output_json = json.dumps(output.model_dump()); confidence = getattr(output, "confidence", None) or 1.0
                elif hasattr(output, "dict"):
                    output_json = json.dumps(output.dict()); confidence = 1.0
                else:
                    output_json = json.dumps(output); confidence = 1.0
            except Exception:
                output_json = json.dumps(str(output)); confidence = 0.0
            db.execute(
                "INSERT OR REPLACE INTO baml_extractions "
                "(ingest_id, subject, category, language, rung1_sha256, source_page, output_json, confidence) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [ingest_id, subject, cat, language, r["sha256_hash"], r["page_count"],
                 output_json, confidence],
            )
            n_extracted += 1
    run_for_subject.last_skipped_by_system1 = skipped_by_system1
    return n_extracted, n_failed


async def run_all_subjects():
    db = duckdb.connect(str(DB_PATH))
    db.execute(RUNG4_DDL)
    total_e = 0; total_f = 0
    for subject in SUBJECTS:
        for language in ("en", "ga"):
            try: e, f = await run_for_subject(db, subject, language); total_e += e; total_f += f
            except Exception: total_f += 1
    db.close()
    print(f"  Phase 2: extracted={total_e} failed={total_f} "
          f"(across {len(SUBJECTS)} subjects × 2 languages × {len(CATEGORIES)} categories)")


if __name__ == "__main__":
    asyncio.run(run_all_subjects())
