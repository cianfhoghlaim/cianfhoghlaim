"""Stage 0 SEC Leaving Certificate Mathematics (L003) & Computer Science (L219) Booklet Stager.

Scans already-downloaded `examinations.ie` PDFs in
`stedding/downloads/british_isles/republic_of_ireland/pdf_corpus/examinations.ie/`,
inspects Page 1-2 headers with PyMuPDF (`fitz`) to recover real metadata from obfuscated
crawler filenames (`.examinations.ie_misc-doc_IR-EX-19829342_3c1c3255.pdf`), separates
fill-in candidate exam booklets from reports/briefs/marking schemes, pairs parallel
English (`en`) & Irish (`ga`) booklets via `bilingual_pair_id`, and stages 0-byte APFS
Copy-on-Write clones (`cp -c`) with clean iPad-ready filenames into:
  `stedding/education/ie/leaving_cert/{mathematics,computer_science}/{year}/`

Also supports opt-in polite SEC archive hydration (`--fetch-missing-sec`) for missing
2020-2025 `LC003` (Mathematics) & `LC219` (Computer Science) `EV`/`IV` booklets.

Usage:
    .venv/bin/python -m meaisinfhoghlaim.document_factory.sec_exam_booklet_stager --dry-run
    .venv/bin/python -m meaisinfhoghlaim.document_factory.sec_exam_booklet_stager --apply
    .venv/bin/python -m meaisinfhoghlaim.document_factory.sec_exam_booklet_stager --apply --fetch-missing-sec
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import httpx
import pymupdf as fitz

from observability.run_lineage import RunLineageRecorder, resolve_stedding_root

fitz.TOOLS.mupdf_display_errors(False)

DEFAULT_EXAMINATIONS_CORPUS_DIR = (
    resolve_stedding_root()
    / "downloads"
    / "british_isles"
    / "republic_of_ireland"
    / "pdf_corpus"
    / "examinations.ie"
)
DEFAULT_WEBDAV_EDU_ROOT = resolve_stedding_root() / "education"
DEFAULT_DB_PATH = resolve_stedding_root() / "lakehouse" / "education_annotated.duckdb"

_SEC_BARCODE_RE = re.compile(r"\b(20\d{2})\s*L(003|219)([A-Z0-9]{2,6})\b")
_PROJECT_MATHS_RE = re.compile(r"\b(20\d{2})\.\s*(M\d{2,3}\s*[A-Z]{0,3})\b")
_YEAR_RE = re.compile(r"\b(20[12]\d)\b")

_BLANK_CATALOG_DDL = """
CREATE TABLE IF NOT EXISTS education_blank_exam_catalog (
    booklet_id VARCHAR PRIMARY KEY,
    jurisdiction VARCHAR NOT NULL,
    exam VARCHAR NOT NULL,
    subject_slug VARCHAR NOT NULL,
    exam_year INTEGER NOT NULL,
    level VARCHAR NOT NULL,
    paper_part VARCHAR NOT NULL,
    language_code VARCHAR NOT NULL,
    sec_code VARCHAR,
    bilingual_pair_id VARCHAR NOT NULL,
    is_fill_in_booklet BOOLEAN NOT NULL,
    page_count INTEGER NOT NULL,
    clean_filename VARCHAR NOT NULL,
    source_path VARCHAR NOT NULL,
    staged_path VARCHAR NOT NULL,
    sha256 VARCHAR NOT NULL,
    webdav_url VARCHAR NOT NULL,
    staged_at TIMESTAMP NOT NULL
)
"""

_MARKING_SCHEME_DDL = """
CREATE TABLE IF NOT EXISTS education_marking_scheme_catalog (
    scheme_id VARCHAR PRIMARY KEY,
    subject_slug VARCHAR NOT NULL,
    exam_year INTEGER NOT NULL,
    level VARCHAR NOT NULL,
    language_code VARCHAR NOT NULL,
    bilingual_pair_id VARCHAR NOT NULL,
    source_path VARCHAR NOT NULL,
    sha256 VARCHAR NOT NULL,
    page_count INTEGER NOT NULL,
    indexed_at TIMESTAMP NOT NULL
)
"""


@dataclass(frozen=True)
class StagedExamBooklet:
    booklet_id: str
    jurisdiction: str
    exam: str
    subject_slug: str
    exam_year: int
    level: str
    paper_part: str
    language_code: str
    sec_code: str
    bilingual_pair_id: str
    is_fill_in_booklet: bool
    page_count: int
    clean_filename: str
    source_path: str
    staged_path: str
    sha256: str
    webdav_url: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def apfs_clone_or_copy(source: Path, dest: Path) -> str:
    """Zero-byte macOS APFS Copy-on-Write clone (`cp -c`) with portable `shutil.copy2` fallback."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and _sha256_file(dest) == _sha256_file(source):
        return "unchanged"
    if dest.exists() or dest.is_symlink():
        dest.unlink()
    try:
        res = subprocess.run(["cp", "-c", str(source), str(dest)], capture_output=True, check=False)
        if res.returncode == 0:
            return "apfs_clone"
    except Exception:  # noqa: BLE001
        pass
    shutil.copy2(source, dest)
    return "copy2"


def inspect_sec_pdf_header(pdf_path: Path) -> dict[str, Any] | None:
    """Parse Page 1-2 text of a downloaded SEC PDF and classify LC Mathematics & Computer Science booklets."""
    try:
        doc = fitz.open(str(pdf_path))
    except Exception:  # noqa: BLE001
        return None

    try:
        page_count = len(doc)
        if page_count < 6:
            return None
        t0 = doc[0].get_text("text") or ""
        t1 = doc[1].get_text("text") if page_count > 1 else ""
    finally:
        doc.close()

    combined = f"{t0}\n{t1}"
    low = combined.lower()

    # Exclude Chief Examiner Reports, Coursework Briefs, Press Releases, Instructions to Superintendents
    if any(
        excl in low
        for excl in (
            "chief examiner",
            "instructions to superintendents",
            "instructions to examination aide",
            "strict embargo",
            "information note",
            "coursework",
            "obair chúrsa",
            "tionscadal na hoibre",
            "teacher questionnaire",
            "guide to your examination results",
            "further adjustments",
        )
    ):
        return None

    is_marking_scheme = "marking scheme" in low or "scéim mharcála" in low
    is_lc = (
        "leaving cert" in low
        or "scrúdú na hardteistiméireachta" in low
        or "ardteistiméireachta" in low
        or bool(_SEC_BARCODE_RE.search(combined))
    )
    if not is_lc:
        return None

    # Exclude Applied Mathematics (L020) when focusing on Mathematics (L003) & Computer Science (L219)
    if "applied math" in low or "matamaitic fheidhmeach" in low or "l020" in low:
        return None

    subject_slug: str | None = None
    if "computer science" in low or "ríomheolaíocht" in low or "riomheolaiocht" in low or "l219" in low:
        subject_slug = "computer_science"
    elif "mathematics" in low or "matamaitic" in low or "l003" in low:
        subject_slug = "mathematics"
    else:
        return None

    # Detect SEC barcode / Project Maths paper code
    barcode_m = _SEC_BARCODE_RE.search(combined)
    pm_m = _PROJECT_MATHS_RE.search(combined)
    sec_code = ""
    exam_year: int | None = None
    if barcode_m:
        exam_year = int(barcode_m.group(1))
        sec_code = f"{barcode_m.group(1)}L{barcode_m.group(2)}{barcode_m.group(3)}"
    elif pm_m:
        exam_year = int(pm_m.group(1))
        sec_code = re.sub(r"\s+", "", pm_m.group(2))
    else:
        ym = _YEAR_RE.search(combined)
        exam_year = int(ym.group(1)) if ym else 2024

    # Language detection ('ga' vs 'en')
    has_ga_marker = (
        "scrúduimhir" in low
        or "ardleibhéal" in low
        or "gnáthleibhéal" in low
        or "ríomheolaíocht" in low
        or "matamaitic" in low
        or bool(re.search(r"L(?:003|219)[A-Z0-9]*I[SLV]\b", sec_code))
        or "ir-ex" in pdf_path.name.lower()
    )
    has_en_only = "examination number" in low and "scrúduimhir" not in low
    language_code = "ga" if (has_ga_marker and not has_en_only) else "en"

    # Level detection ('hl' | 'ol' | 'fl')
    level = "hl"
    if (
        "ordinary level" in low
        or "gnáthleibhéal" in low
        or bool(re.search(r"L(?:003|219)G", sec_code))
        or "glp" in pdf_path.name.lower()
    ):
        level = "ol"
    elif "foundation level" in low or "bonnleibhéal" in low or "blp" in pdf_path.name.lower():
        level = "fl"
    elif (
        "higher level" in low
        or "ardleibhéal" in low
        or bool(re.search(r"L(?:003|219)A", sec_code))
        or "alp" in pdf_path.name.lower()
    ):
        level = "hl"

    # Paper part detection (Paper 1 / Paper 2 / Section A & B / Section C)
    if subject_slug == "computer_science":
        if "section c" in low or "roinn c" in low or re.search(r"L219[AG]C", sec_code):
            paper_part = "Section_C"
        else:
            paper_part = "Section_AB"
    else:
        if "paper 2" in low or "páipéar 2" in low or "p2" in pdf_path.name.lower() or "alp2" in pdf_path.name.lower():
            paper_part = "Paper2"
        elif "paper 1" in low or "páipéar 1" in low or "p1" in pdf_path.name.lower() or "alp1" in pdf_path.name.lower():
            paper_part = "Paper1"
        else:
            paper_part = "Paper1"

    is_fill_in = (
        not is_marking_scheme
        and page_count >= 8
        and (
            any(k in low for k in ("examination number", "scrúduimhir", "centre stamp", "stampa an ionaid", "write your answers"))
            or bool(barcode_m)
            or bool(pm_m)
        )
    )

    bilingual_pair_id = f"ie_lc_{subject_slug}_{exam_year}_{level}_{paper_part.lower()}"
    code_suffix = f"_{sec_code}" if sec_code else f"_{_sha256_file(pdf_path)[:8]}"
    subj_title = "Computer_Science" if subject_slug == "computer_science" else "Mathematics"
    clean_filename = f"LC_{exam_year}_{subj_title}_{level.upper()}_{paper_part}_{language_code.upper()}{code_suffix}.pdf"

    return {
        "subject_slug": subject_slug,
        "exam_year": exam_year,
        "level": level,
        "paper_part": paper_part,
        "language_code": language_code,
        "sec_code": sec_code,
        "bilingual_pair_id": bilingual_pair_id,
        "is_fill_in_booklet": is_fill_in,
        "is_marking_scheme": is_marking_scheme,
        "page_count": page_count,
        "clean_filename": clean_filename,
    }


def fetch_missing_sec_booklets(
    target_dir: Path,
    *,
    years: tuple[int, ...] = (2020, 2021, 2022, 2023, 2024, 2025),
    rate_limit_secs: float = 1.5,
) -> list[Path]:
    """Opt-in polite downloader for missing 2020-2025 LC Mathematics (003) & Computer Science (219) EV/IV PDFs."""
    target_dir.mkdir(parents=True, exist_ok=True)
    downloaded: list[Path] = []
    candidate_codes = [
        # Mathematics Paper 1 & Paper 2 (Higher & Ordinary, English & Irish)
        "LC003ALP100EV", "LC003ALP100IV", "LC003ALP200EV", "LC003ALP200IV",
        "LC003GLP100EV", "LC003GLP100IV", "LC003GLP200EV", "LC003GLP200IV",
        # Computer Science Section A & B (Higher & Ordinary, English & Irish)
        "LC219ALP000EV", "LC219ALP000IV", "LC219GLP000EV", "LC219GLP000IV",
    ]
    with httpx.Client(timeout=20.0, follow_redirects=True, headers={"User-Agent": "Cianfhoghlaim-Education-Research/1.0"}) as client:
        for year in years:
            for code in candidate_codes:
                dest = target_dir / f"{year}_{code}.pdf"
                if dest.is_file() and dest.stat().st_size > 10_000:
                    continue
                url = f"https://www.examinations.ie/archive/exampapers/{year}/{code}.pdf"
                try:
                    resp = client.get(url)
                    if resp.status_code == 200 and resp.content.startswith(b"%PDF"):
                        dest.write_bytes(resp.content)
                        downloaded.append(dest)
                except Exception:  # noqa: BLE001
                    pass
                time.sleep(rate_limit_secs)
    return downloaded


def stage_sec_booklets_for_ipad(
    corpus_dir: Path = DEFAULT_EXAMINATIONS_CORPUS_DIR,
    *,
    webdav_edu_root: Path = DEFAULT_WEBDAV_EDU_ROOT,
    db_path: Path = DEFAULT_DB_PATH,
    apply: bool = False,
    fetch_missing_sec: bool = False,
    subjects: tuple[str, ...] = ("mathematics", "computer_science"),
) -> dict[str, Any]:
    """Classify, deduplicate, and 0-byte APFS-stage LC Math & CS fill-in booklets for iPad."""
    t0 = time.monotonic()
    fetched_count = 0
    if fetch_missing_sec and apply:
        fetched = fetch_missing_sec_booklets(corpus_dir / "sec_2020_2025_cache")
        fetched_count = len(fetched)

    if not corpus_dir.is_dir():
        return {"ok": False, "error": f"Corpus directory not found: {corpus_dir}", "booklets": []}

    webdav_base = os.environ.get("IPAD_WEBDAV_URL", "https://files.cianfhoghlaim.ie").rstrip("/")
    staged: list[StagedExamBooklet] = []
    schemes: list[dict[str, Any]] = []
    seen_sha: set[str] = set()
    clone_modes: dict[str, int] = {}

    for pdf in sorted(corpus_dir.rglob("*.pdf")):
        if not pdf.is_file():
            continue
        meta = inspect_sec_pdf_header(pdf)
        if not meta or meta["subject_slug"] not in subjects:
            continue

        digest = _sha256_file(pdf)
        if digest in seen_sha:
            continue
        seen_sha.add(digest)

        if meta["is_marking_scheme"]:
            schemes.append(
                {
                    "scheme_id": digest[:16],
                    "subject_slug": meta["subject_slug"],
                    "exam_year": meta["exam_year"],
                    "level": meta["level"],
                    "language_code": meta["language_code"],
                    "bilingual_pair_id": meta["bilingual_pair_id"],
                    "source_path": str(pdf),
                    "sha256": digest,
                    "page_count": meta["page_count"],
                }
            )
            continue

        if not meta["is_fill_in_booklet"]:
            continue

        dest = (
            webdav_edu_root
            / "ie"
            / "leaving_cert"
            / meta["subject_slug"]
            / str(meta["exam_year"])
            / meta["clean_filename"]
        )
        if apply:
            mode = apfs_clone_or_copy(pdf, dest)
            clone_modes[mode] = clone_modes.get(mode, 0) + 1

        staged.append(
            StagedExamBooklet(
                booklet_id=digest[:16],
                jurisdiction="ie",
                exam="leaving_cert",
                subject_slug=meta["subject_slug"],
                exam_year=meta["exam_year"],
                level=meta["level"],
                paper_part=meta["paper_part"],
                language_code=meta["language_code"],
                sec_code=meta["sec_code"],
                bilingual_pair_id=meta["bilingual_pair_id"],
                is_fill_in_booklet=True,
                page_count=meta["page_count"],
                clean_filename=meta["clean_filename"],
                source_path=str(pdf),
                staged_path=str(dest),
                sha256=digest,
                webdav_url=f"{webdav_base}/education/ie/leaving_cert/{meta['subject_slug']}/{meta['exam_year']}/{meta['clean_filename']}",
            )
        )

    if apply and (staged or schemes):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        now = datetime.now(UTC).replace(tzinfo=None)
        con = duckdb.connect(str(db_path))
        try:
            con.execute(_BLANK_CATALOG_DDL)
            con.execute(_MARKING_SCHEME_DDL)
            for b in staged:
                con.execute(
                    "INSERT OR REPLACE INTO education_blank_exam_catalog VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [
                        b.booklet_id, b.jurisdiction, b.exam, b.subject_slug, b.exam_year,
                        b.level, b.paper_part, b.language_code, b.sec_code, b.bilingual_pair_id,
                        b.is_fill_in_booklet, b.page_count, b.clean_filename, b.source_path,
                        b.staged_path, b.sha256, b.webdav_url, now,
                    ],
                )
            for sc in schemes:
                con.execute(
                    "INSERT OR REPLACE INTO education_marking_scheme_catalog VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [
                        sc["scheme_id"], sc["subject_slug"], sc["exam_year"], sc["level"],
                        sc["language_code"], sc["bilingual_pair_id"], sc["source_path"],
                        sc["sha256"], sc["page_count"], now,
                    ],
                )
        finally:
            con.close()

        RunLineageRecorder().record_file_processing(
            pipeline_stage="sec_exam_booklet_stager",
            source_path=str(corpus_dir),
            source_sha256=hashlib.sha256(f"{len(staged)}:{len(schemes)}".encode()).hexdigest(),
            status="completed",
            jurisdiction="IE",
            subject_slug="mathematics,computer_science",
            converter_or_baml_fn="stage_sec_booklets_for_ipad",
            duration_ms=round((time.monotonic() - t0) * 1000.0, 2),
            output_table="education_blank_exam_catalog",
            rows_emitted=len(staged),
        )

    # Count parallel GA<->EN bilingual pairs
    langs_by_pair: dict[str, set[str]] = {}
    for b in staged:
        langs_by_pair.setdefault(b.bilingual_pair_id, set()).add(b.language_code)
    paired_bilingual_count = sum(1 for langs in langs_by_pair.values() if {"en", "ga"}.issubset(langs))

    by_subj_lang: dict[str, int] = {}
    for b in staged:
        k = f"{b.subject_slug}_{b.language_code}"
        by_subj_lang[k] = by_subj_lang.get(k, 0) + 1

    return {
        "ok": True,
        "apply": apply,
        "fetched_from_sec": fetched_count,
        "staged_booklets_count": len(staged),
        "marking_schemes_count": len(schemes),
        "paired_bilingual_ga_en_sets": paired_bilingual_count,
        "by_subject_language": dict(sorted(by_subj_lang.items())),
        "clone_modes": clone_modes,
        "webdav_root": str(webdav_edu_root),
        "db_path": str(db_path),
        "booklets": [b.to_dict() for b in staged],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stage downloaded SEC LC Math & CS booklets for iPad")
    parser.add_argument("--dry-run", action="store_true", help="Classify without copying or writing DuckDB")
    parser.add_argument("--apply", action="store_true", help="APFS-clone staged booklets and update DuckDB")
    parser.add_argument("--fetch-missing-sec", action="store_true", help="Opt-in polite download of 2020-2025 SEC EV/IV PDFs")
    args = parser.parse_args(argv)

    res = stage_sec_booklets_for_ipad(
        apply=bool(args.apply and not args.dry_run),
        fetch_missing_sec=bool(args.fetch_missing_sec),
    )
    summary = {k: v for k, v in res.items() if k != "booklets"}
    summary["sample_booklets"] = [b["clean_filename"] for b in res.get("booklets", [])[:12]]
    print(json.dumps(summary, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
