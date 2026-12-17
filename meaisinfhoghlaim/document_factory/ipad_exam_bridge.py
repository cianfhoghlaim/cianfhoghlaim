"""meaisinfhoghlaim/document_factory/ipad_exam_bridge.py — Education iPad Apple Pencil Bridge.

Connects downloaded Leaving Cert / Junior Cycle / A-Level / GCSE PDFs into:
  1. WebDAV iPad library (`stedding/education/{jurisdiction}/{exam}/{subject}/{year}/`)
  2. Paperless-ngx consume inbox (`stedding/paperless/consume/`)
  3. Annotated artefact writeback scanner (`stedding/artifacts/education/annotated/`)
     producing canonical `DocumentArtefact` records for DuckLake + ADK grading agents.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
STEDDING_ROOT = Path(os.environ.get("STEDDING_DIR", str(REPO_ROOT.parent / "stedding")))
EDUCATION_WEBDAV_ROOT = STEDDING_ROOT / "education"
ANNOTATED_WRITEBACK_DIR = STEDDING_ROOT / "artifacts" / "education" / "annotated"
PAPERLESS_CONSUME_DIR = STEDDING_ROOT / "paperless" / "consume"

SUPPORTED_ANNOTATED_EXTENSIONS: frozenset[str] = frozenset({".pdf", ".png", ".jpg", ".jpeg"})

_YEAR_RE = re.compile(r"(?:^|[^0-9])(19[7-9]\d|20[0-3]\d)(?:$|[^0-9])")

_SUBJECT_TOKEN_MAP: dict[str, str] = {
    "mathematics": "mathematics",
    "maths": "mathematics",
    "math": "mathematics",
    "mata": "mathematics",
    "applied_mathematics": "applied_mathematics",
    "applied_maths": "applied_mathematics",
    "appliedmaths": "applied_mathematics",
    "chemistry": "chemistry",
    "chem": "chemistry",
    "ceimic": "chemistry",
    "computer_science": "computer_science",
    "computerscience": "computer_science",
    "comp_sci": "computer_science",
    "cs": "computer_science",
    "riomheolaiocht": "computer_science",
    "ríomheolaíocht": "computer_science",
    "gaeilge": "gaeilge",
    "irish": "gaeilge",
    "english": "english",
    "bearla": "english",
    "béarla": "english",
    "geography": "geography",
    "geog": "geography",
    "tireolaiocht": "geography",
    "tíreolaíocht": "geography",
    "physics": "physics",
    "fisic": "physics",
    "biology": "biology",
    "bio": "biology",
    "bitheolaiocht": "biology",
    "bitheolaíocht": "biology",
    "history": "history",
    "stair": "history",
    "french": "french",
    "fraincis": "french",
    "accounting": "accounting",
    "cuntasaiocht": "accounting",
    "business": "business",
    "gno": "business",
    "gnó": "business",
    "music": "music",
    "ceol": "music",
    "art": "art",
    "ealain": "art",
    "ealaín": "art",
}

_IRISH_LANG_TOKENS: frozenset[str] = frozenset(
    {
        "ga",
        "gaeilge",
        "irish",
        "iv",
        "ardleibheal",
        "ardleibhéal",
        "gnathleibheal",
        "gnáthleibhéal",
        "ceimic",
        "mata",
        "fisic",
        "stair",
        "ríomheolaíocht",
        "riomheolaiocht",
        "tíreolaíocht",
        "tireolaiocht",
        "ceist",
    }
)

_ANNOTATION_STRIP_SUFFIX_RE = re.compile(
    r"(?:[_.\-]+(?:annotated|completed|marked|goodnotes|notability|pencil|ink|page\d+|pg\d+))+$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DocumentArtefact:
    artefact_id: str
    domain: str
    privacy_tier: str
    jurisdiction: str
    exam: str
    subject: str
    year: int
    filename: str
    local_path: str
    sha256: str
    serving_url: str
    parent_artefact_id: str
    created_at: str
    language: str = "en"
    level: str = "hl"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _tokenize_name(raw: str) -> list[str]:
    return [tok for tok in re.split(r"[^A-Za-z0-9ÁÉÍÓÚáéíóú]+", raw.lower()) if tok]


def parse_exam_metadata_from_path(
    file_path: Path,
    rel_parts: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Parse real `jurisdiction`, `exam`, `subject`, `year`, `language` (`ga`/`en`), and `level` from path/filename."""
    dir_parts = list(rel_parts[:-1]) if len(rel_parts) >= 2 else []
    stem = file_path.stem

    jurisdiction = "ie"
    exam = "leaving_cert"
    subject = "general"
    parsed_year: int | None = None

    # 1. Extract structured directory segments when organized as <jurisdiction>/<exam>/<subject>/[<year>/]<file>
    if len(dir_parts) >= 3:
        jurisdiction = dir_parts[0].lower()
        exam = dir_parts[1].lower()
        raw_subj = dir_parts[2].lower()
        subject = _SUBJECT_TOKEN_MAP.get(raw_subj, raw_subj)
        for seg in dir_parts[3:]:
            m = _YEAR_RE.search(seg)
            if m:
                parsed_year = int(m.group(1))
                break
    else:
        for seg in dir_parts:
            seg_low = seg.lower()
            if seg_low in ("ie", "uk", "ni", "en", "wl", "sc"):
                jurisdiction = seg_low
            elif seg_low in ("leaving_cert", "lc", "junior_cycle", "jc", "a_level", "gcse"):
                exam = "leaving_cert" if seg_low == "lc" else ("junior_cycle" if seg_low == "jc" else seg_low)
            elif seg_low in _SUBJECT_TOKEN_MAP:
                subject = _SUBJECT_TOKEN_MAP[seg_low]
            else:
                m = _YEAR_RE.search(seg)
                if m and parsed_year is None:
                    parsed_year = int(m.group(1))

    # 2. Extract 4-digit exam year from filename if not already in directory tree
    if parsed_year is None:
        m = _YEAR_RE.search(stem)
        if m:
            parsed_year = int(m.group(1))
    if parsed_year is None:
        parsed_year = datetime.now(timezone.utc).year

    tokens = _tokenize_name("/".join([*dir_parts, stem]))
    stem_tokens = _tokenize_name(stem)

    # 3. Infer canonical subject from filename tokens or SEC 202xL003/L219 barcode
    if subject == "general":
        joined_lower = stem.lower().replace("-", "_")
        if "l219" in joined_lower or "computer_science" in joined_lower or "comp_sci" in joined_lower:
            subject = "computer_science"
        elif "applied_math" in joined_lower or "l020" in joined_lower:
            subject = "applied_mathematics"
        elif "l003" in joined_lower:
            subject = "mathematics"
        else:
            for tok in stem_tokens:
                if tok in _SUBJECT_TOKEN_MAP:
                    subject = _SUBJECT_TOKEN_MAP[tok]
                    break

    # 4. Infer exam type if filename indicates Junior Cycle / GCSE / A-Level
    if "jc" in stem_tokens or "junior" in stem_tokens:
        exam = "junior_cycle"
    elif "gcse" in stem_tokens:
        exam = "gcse"
    elif "alevel" in stem_tokens or ("a" in stem_tokens and "level" in stem_tokens):
        exam = "a_level"

    # 5. Infer language ('ga' vs 'en')
    sec_iv_match = bool(re.search(r"(?:ALP|GLP|BLP)\d*IV\b|L(?:003|219)[A-Z0-9]*I[SLV]\b", stem, re.IGNORECASE))
    explicit_en = "en" in stem_tokens or "english_version" in stem.lower() or bool(
        re.search(r"(?:ALP|GLP|BLP)\d*EV\b|L(?:003|219)[A-Z0-9]*E[SLV]\b", stem, re.IGNORECASE)
    )
    explicit_ga = (
        sec_iv_match
        or any(tok in _IRISH_LANG_TOKENS for tok in tokens)
        or any(ch in stem for ch in "áéíóúÁÉÍÓÚ")
    )
    if subject == "gaeilge" and not explicit_en:
        language = "ga"
    elif explicit_ga and not ("en" in stem_tokens and "ga" not in stem_tokens):
        language = "ga"
    else:
        language = "en"

    # 6. Infer level ('hl', 'ol', 'fl', 'common')
    level = "hl"
    if any(tok in ("ol", "ordinary", "gnath", "gnáth", "gnathleibheal", "gnáthleibhéal") for tok in tokens) or re.search(
        r"GLP\d*", stem, re.IGNORECASE
    ):
        level = "ol"
    elif any(tok in ("fl", "foundation", "bonn", "bonnleibheal") for tok in tokens) or re.search(
        r"BLP\d*", stem, re.IGNORECASE
    ):
        level = "fl"
    elif any(tok in ("common", "comh", "comhleibheal") for tok in tokens):
        level = "common"
    elif any(tok in ("hl", "higher", "ard", "ardleibheal", "ardleibhéal") for tok in tokens) or re.search(
        r"ALP\d*", stem, re.IGNORECASE
    ):
        level = "hl"

    return {
        "jurisdiction": jurisdiction,
        "exam": exam,
        "subject": subject,
        "year": parsed_year,
        "language": language,
        "level": level,
    }


def _normalize_paper_stem(filename_or_stem: str) -> str:
    """Normalize an annotated filename stem back to its base blank exam paper stem."""
    stem = Path(filename_or_stem).stem
    cleaned = _ANNOTATION_STRIP_SUFFIX_RE.sub("", stem)
    return cleaned.lower().strip("_- ")


def find_matching_blank_exam_pdf(
    annotated_path: Path,
    *,
    jurisdiction: str,
    exam: str,
    subject: str,
    year: int,
    writeback_dir: Path | None = None,
    webdav_root: Path | None = None,
) -> Path | None:
    """Locate the matching blank exam PDF in the WebDAV library when present."""
    candidate_roots: list[Path] = []
    if webdav_root is not None:
        candidate_roots.append(Path(webdav_root))
    if writeback_dir is not None:
        wb_parent = Path(writeback_dir).parent
        candidate_roots.extend(
            [
                wb_parent / "webdav_education",
                wb_parent / "education",
                wb_parent.parent / "education",
            ]
        )
    candidate_roots.append(EDUCATION_WEBDAV_ROOT)

    target_stem = _normalize_paper_stem(annotated_path.stem)
    seen_roots: set[Path] = set()

    for root in candidate_roots:
        resolved = root.resolve() if root.exists() else root
        if resolved in seen_roots or not root.is_dir():
            continue
        seen_roots.add(resolved)

        search_dirs = [
            root / jurisdiction / exam / subject / str(year),
            root / jurisdiction / exam / subject,
            root,
        ]
        for sdir in search_dirs:
            if not sdir.is_dir():
                continue
            pdfs = sorted(sdir.glob("*.pdf")) if sdir != root else sorted(sdir.rglob("*.pdf"))
            for cand in pdfs:
                if cand.resolve() == annotated_path.resolve():
                    continue
                cand_stem = _normalize_paper_stem(cand.stem)
                if cand_stem == target_stem or (
                    cand_stem and target_stem and (target_stem.startswith(cand_stem) or cand_stem.startswith(target_stem))
                ):
                    return cand
    return None


def publish_exam_pdf_to_ipad(
    source_pdf: Path,
    *,
    jurisdiction: str,
    exam: str,
    subject: str,
    year: int,
    language: str | None = None,
    level: str | None = None,
    also_send_to_paperless: bool = False,
    webdav_root: Path = EDUCATION_WEBDAV_ROOT,
    paperless_consume: Path = PAPERLESS_CONSUME_DIR,
) -> DocumentArtefact:
    """Copy a blank exam paper or syllabus PDF into the iPad WebDAV tree (and optionally Paperless)."""
    if not source_pdf.is_file():
        raise FileNotFoundError(f"Exam PDF not found: {source_pdf}")

    parsed = parse_exam_metadata_from_path(
        source_pdf,
        (jurisdiction, exam, subject, str(year), source_pdf.name),
    )
    eff_lang = language or parsed["language"]
    eff_level = level or parsed["level"]

    dest_dir = webdav_root / jurisdiction / exam / subject / str(year)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / source_pdf.name
    if source_pdf.resolve() != dest.resolve():
        shutil.copy2(source_pdf, dest)

    if also_send_to_paperless:
        paperless_consume.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dest, paperless_consume / f"{jurisdiction}_{exam}_{subject}_{year}_{dest.name}")

    digest = _sha256_file(dest)
    base_url = os.environ.get("IPAD_WEBDAV_URL", "https://files.cianfhoghlaim.ie").rstrip("/")
    return DocumentArtefact(
        artefact_id=digest[:16],
        domain="education",
        privacy_tier="team_education",
        jurisdiction=jurisdiction,
        exam=exam,
        subject=subject,
        year=year,
        filename=dest.name,
        local_path=str(dest),
        sha256=digest,
        serving_url=f"{base_url}/education/{jurisdiction}/{exam}/{subject}/{year}/{dest.name}",
        parent_artefact_id="",
        created_at=datetime.now(timezone.utc).isoformat(),
        language=eff_lang,
        level=eff_level,
    )


def scan_annotated_education_artefacts(
    writeback_dir: Path = ANNOTATED_WRITEBACK_DIR,
    *,
    webdav_root: Path | None = None,
) -> list[DocumentArtefact]:
    """Scan Apple Pencil-annotated PDFs and `.png`/`.jpg` iPad page exports into DuckLake-ready records."""
    if not writeback_dir.is_dir():
        return []

    base_url = os.environ.get("IPAD_WEBDAV_URL", "https://files.cianfhoghlaim.ie").rstrip("/")
    artefacts: list[DocumentArtefact] = []
    candidate_files = sorted(
        p
        for p in writeback_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in SUPPORTED_ANNOTATED_EXTENSIONS
    )

    for item in candidate_files:
        digest = _sha256_file(item)
        rel = item.relative_to(writeback_dir)
        meta = parse_exam_metadata_from_path(item, rel.parts)
        blank_pdf = find_matching_blank_exam_pdf(
            item,
            jurisdiction=meta["jurisdiction"],
            exam=meta["exam"],
            subject=meta["subject"],
            year=meta["year"],
            writeback_dir=writeback_dir,
            webdav_root=webdav_root,
        )
        parent_id = _sha256_file(blank_pdf)[:16] if blank_pdf is not None else ""

        artefacts.append(
            DocumentArtefact(
                artefact_id=digest[:16],
                domain="education_annotated",
                privacy_tier="team_education",
                jurisdiction=meta["jurisdiction"],
                exam=meta["exam"],
                subject=meta["subject"],
                year=meta["year"],
                filename=item.name,
                local_path=str(item),
                sha256=digest,
                serving_url=f"{base_url}/artifacts/education/annotated/{rel.as_posix()}",
                parent_artefact_id=parent_id,
                created_at=datetime.now(timezone.utc).isoformat(),
                language=meta["language"],
                level=meta["level"],
            )
        )
    return artefacts


def sync_in_place_webdav_annotations(
    webdav_root: Path = EDUCATION_WEBDAV_ROOT,
    writeback_dir: Path = ANNOTATED_WRITEBACK_DIR,
    *,
    blank_originals_by_staged_path: dict[str, tuple[str, str]] | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Detect in-place Apple Pencil Markup edits inside `stedding/education/` on WebDAV.

    When a user opens a blank exam booklet directly in iPadOS Files.app over WebDAV
    (`https://files.cianfhoghlaim.ie/education/ie/leaving_cert/...`) and writes on it
    with Apple Pencil, this helper:
      1. Detects that the staged PDF now contains handwritten `/Ink` or markup annotations.
      2. Snapshots the completed exam artefact into `stedding/artifacts/education/annotated/...`.
      3. Restores the pristine blank template in `stedding/education/` from its original
         `source_path` in `education_blank_exam_catalog` (when known).
    """
    import duckdb

    from .annotated_pdf_layer_separator import has_handwritten_or_markup_annotations

    if not webdav_root.is_dir():
        return []

    originals: dict[str, tuple[str, str]] = dict(blank_originals_by_staged_path or {})
    eff_db = db_path or (STEDDING_ROOT / "lakehouse" / "education_annotated.duckdb")
    if not originals and eff_db.is_file():
        con = duckdb.connect(str(eff_db), read_only=True)
        try:
            tbls = {
                r[0]
                for r in con.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
                ).fetchall()
            }
            if "education_blank_exam_catalog" in tbls:
                for staged_p, source_p, blank_sha in con.execute(
                    "SELECT staged_path, source_path, sha256 FROM education_blank_exam_catalog"
                ).fetchall():
                    originals[str(Path(staged_p).resolve())] = (str(source_p), str(blank_sha))
        finally:
            con.close()

    synced: list[dict[str, Any]] = []
    for pdf in sorted(webdav_root.rglob("*.pdf")):
        if not pdf.is_file():
            continue
        cur_sha = _sha256_file(pdf)
        orig_info = originals.get(str(pdf.resolve()))
        if orig_info is not None and orig_info[1] == cur_sha:
            continue
        if not has_handwritten_or_markup_annotations(pdf):
            continue

        rel = pdf.relative_to(webdav_root)
        meta = parse_exam_metadata_from_path(pdf, rel.parts)
        dest_dir = writeback_dir / meta["jurisdiction"] / meta["exam"] / meta["subject"] / str(meta["year"])
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / f"{pdf.stem}_completed_{cur_sha[:8]}.pdf"
        if not dest.exists():
            shutil.copy2(pdf, dest)

        restored_blank = False
        if orig_info is not None and Path(orig_info[0]).is_file():
            shutil.copy2(Path(orig_info[0]), pdf)
            restored_blank = True

        synced.append(
            {
                "source_webdav_pdf": str(pdf),
                "completed_artefact_path": str(dest),
                "sha256": cur_sha,
                "restored_blank_template": restored_blank,
                **meta,
            }
        )
    return synced
