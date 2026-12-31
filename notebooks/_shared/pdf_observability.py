"""Reusable British Isles Jurisdiction PDF Observability & Extraction Tracer.

Designed for Republic of Ireland (`subnation="ie"`, `5,003` real LC / JC / SC /
Aistear PDFs under `stedding/downloads/british_isles/republic_of_ireland/`) and
parameterized for seamless reuse across all remaining 7 British Isles subnations
(`"eng"`, `"ni"`, `"sct"`, `"wls"`, `"im"`, `"je"`, `"gg"`).

Public API
----------
- ``scan_jurisdiction_pdfs(root_dir, subnation="ie", sample_page_counts=False) -> pa.Table``
- ``pick_representative_pdfs(inventory_arrow, max_per_bucket=1) -> list[dict[str, Any]]``
- ``render_pdf_pages_gallery_html(pdf_path, max_pages=2, dpi=84) -> str``
- ``trace_pdf_extraction(pdf_path, max_pages=2, ocr_router_url="http://127.0.0.1:8091") -> dict[str, Any]``
- ``build_coverage_heatmap_svg(matrix_dict, row_labels, col_labels, title) -> str``
- ``inspect_manifest_duckdb(roi_dir) -> dict[str, Any]``

All filesystem & DuckDB operations are strictly **read-only** (`read_only=True`,
`followlinks=False`, zero mutations to `stedding/` or `leabharlann/`).
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import html
import importlib.metadata
import io
import math
import os
import re
import time
import urllib.error
import urllib.request
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
import pymupdf

# Silence noisy C-level MuPDF syntax warnings on legacy scanned/NCCA PDFs.
try:
    pymupdf.TOOLS.mupdf_display_errors(False)
    pymupdf.TOOLS.mupdf_display_warnings(False)
except Exception:
    pass


SUBNATION_SUBDIR_MAP: dict[str, str] = {
    "ie": "republic_of_ireland",
    "roi": "republic_of_ireland",
    "eng": "england",
    "en": "england",
    "ni": "northern_ireland",
    "sct": "scotland",
    "sc": "scotland",
    "wls": "wales",
    "wl": "wales",
    "im": "isle_of_man",
    "je": "jersey",
    "gg": "guernsey",
}

# Irish State Examinations Commission (SEC) 3-digit Leaving Certificate subject codes.
SEC_LC_SUBJECT_CODES: dict[str, str] = {
    "001": "gaeilge",
    "002": "english",
    "003": "mathematics",
    "004": "history",
    "005": "geography",
    "006": "latin",
    "007": "ancient_greek",
    "008": "classical_studies",
    "009": "hebrew_studies",
    "010": "french",
    "011": "german",
    "012": "spanish",
    "013": "italian",
    "020": "applied_mathematics",
    "021": "physics",
    "022": "chemistry",
    "023": "physics_and_chemistry",
    "024": "agricultural_science",
    "025": "biology",
    "027": "engineering",
    "028": "construction_studies",
    "032": "accounting",
    "033": "business",
    "034": "economics",
    "039": "art",
    "047": "home_economics",
    "063": "music",
    "065": "technology",
    "099": "design_and_communication_graphics",
    "219": "computer_science",
    "222": "politics_and_society",
    "226": "physical_education",
    "564": "ukrainian",
}

SEC_LEVEL_CODE_MAP: dict[str, str] = {
    "A": "HL",  # Ardleibhéal (Higher Level)
    "G": "OL",  # Gnáthleibhéal (Ordinary Level)
    "B": "FL",  # Bonnleibhéal (Foundation Level)
    "C": "CL",  # Comhleibhéal (Common Level)
}

SEC_LANG_SUFFIX_MAP: dict[str, str] = {
    "EV": "en",
    "IV": "ga",
    "BV": "bilingual",
}

# Ordered keyword -> canonical subject_slug patterns (longer / more specific first).
SUBJECT_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(pat, re.IGNORECASE), slug)
    for pat, slug in (
        (r"applied[_\-\s]?math", "applied_mathematics"),
        (r"computer[_\-\s]?science|digital[_\-\s]?technology|\bcomp[_\-\s]?sci\b", "computer_science"),
        (r"design[_\-\s]?(?:and[_\-\s]?)?communication[_\-\s]?graphics|\bdcg\b", "design_and_communication_graphics"),
        (r"construction[_\-\s]?studies", "construction_studies"),
        (r"agricultural[_\-\s]?science|\bag[_\-\s]?science\b", "agricultural_science"),
        (r"home[_\-\s]?economics", "home_economics"),
        (r"classical[_\-\s]?studies", "classical_studies"),
        (r"politics[_\-\s]?(?:and[_\-\s]?)?society|\bcitizenship\b|\bcspe\b", "politics_and_society"),
        (r"physical[_\-\s]?education|\blcpe\b", "physical_education"),
        (r"religious[_\-\s]?education|\breligion\b", "religious_education"),
        (r"business[_\-\s]?studies|\bbusiness\b|\blcbusiness\b|\bjc_bus\b", "business"),
        (r"accounting|\blcaccounting\b", "accounting"),
        (r"economics", "economics"),
        (r"gaeilge|\birish\b|scrúdú na gaeilge", "gaeilge"),
        (r"english[_\-\s]?literature", "english_literature"),
        (r"english[_\-\s]?language|\benglish\b|\bbéarla\b", "english"),
        (r"mathematics|\bmaths?\b|numeration|algebra|geometry|trigonometry|matamaitic", "mathematics"),
        (r"chemistry|ceimic", "chemistry"),
        (r"physics|fisic", "physics"),
        (r"biology|bitheolaíocht", "biology"),
        (r"geography|tíreolaíocht|\bgeo\b", "geography"),
        (r"history|stair", "history"),
        (r"french|fraincis", "french"),
        (r"german|gearmáinis", "german"),
        (r"spanish|spáinnis", "spanish"),
        (r"italian|iodáilis", "italian"),
        (r"ukrainian", "ukrainian"),
        (r"latin|laidin", "latin"),
        (r"ancient[_\-\s]?greek|\bgreek\b", "ancient_greek"),
        (r"hebrew|jewish[_\-\s]?studies", "hebrew_studies"),
        (r"music|ceol", "music"),
        (r"art(?:[_\-\s]?craft[_\-\s]?design|[_\-\s]?and[_\-\s]?design)?|\bvisual[_\-\s]?art", "art"),
        (r"graphics|grafaic|technical[_\-\s]?graphics", "graphics"),
        (r"engineering|innealtóireacht", "engineering"),
        (r"technology|teicneolaíocht|woodwork|metalwork", "technology"),
        (r"\bscience\b|eolaíocht", "science"),
        (r"\bsphe\b|wellbeing|follláine", "sphe_wellbeing"),
        (r"aistear|síolta|siolta|early[_\-\s]?childhood", "early_childhood_aistear"),
    )
)

FADA_AND_SEANCHLO_CHARS = frozenset("áéíóúÁÉÍÓÚḃċḋḟġṁṗṡṫḂĊḊḞĠṀṖṠṪ⁊àèìòùÀÈÌÒÙ")

_SEC_PAPER_RE = re.compile(
    r"\b(LC|JC)(\d{3})([AGBC])LP([A-Z0-9]{2,4})([EIB]V)\b",
    re.IGNORECASE,
)
_EXAMINATIONS_MISC_RE = re.compile(
    r"misc-doc_([A-Z]{2})-([A-Z]{2})-(\d+)",
    re.IGNORECASE,
)
_YEAR_RE = re.compile(r"(?:^|[^0-9])(199\d|20[0-2]\d)(?:[^0-9]|$)")
_URLENC_YEAR_RE = re.compile(r"_28(20[0-2]\d)_29")
_LATEX_MARKER_RE = re.compile(r"(\$\$?[^$]+\$\$?|\\[a-zA-Z]{2,}|[⇌∆∑∫√±≤≥\u00d7÷])")

INVENTORY_ARROW_SCHEMA = pa.schema(
    [
        pa.field("filename", pa.string()),
        pa.field("rel_path", pa.string()),
        pa.field("source_site", pa.string()),
        pa.field("stage", pa.string()),
        pa.field("doc_type", pa.string()),
        pa.field("subject", pa.string()),
        pa.field("level", pa.string()),
        pa.field("language", pa.string()),
        pa.field("year", pa.int32()),
        pa.field("size_bytes", pa.int64()),
        pa.field("sha256_prefix", pa.string()),
        pa.field("page_count", pa.int32()),
        pa.field("abs_path", pa.string()),
    ]
)


def count_celtic_diacritics(text: str) -> int:
    """Count Irish fadas, Seanchló dotted consonants, Tironian et, and Gaelic graves."""
    return sum(1 for ch in text if ch in FADA_AND_SEANCHLO_CHARS)


def _fast_sha256_prefix(path: Path, prefix_len: int = 12) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(131072)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()[:prefix_len]


def _load_manifest_lookups(root: Path) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    """Read-only lookup from `scrape_manifest.duckdb` & `british_isles_corpus_manifest.duckdb`."""
    endpoint_meta: dict[str, dict[str, Any]] = {}
    sha_lookup: dict[str, str] = {}

    scrape_db = root / "scrape_manifest.duckdb"
    if scrape_db.exists():
        try:
            con = duckdb.connect(str(scrape_db), read_only=True)
            try:
                for rel_p, fn, stg, subj, dtype, lang, title in con.execute(
                    """
                    SELECT relative_path, filename, stage, subject, doc_type, language, title
                      FROM curriculum_endpoints
                     WHERE is_pdf = 1
                    """
                ).fetchall():
                    rec = {
                        "stage": stg or "",
                        "subject": subj or "",
                        "doc_type": dtype or "",
                        "language": lang or "",
                        "title": title or "",
                    }
                    if rel_p:
                        endpoint_meta[str(rel_p)] = rec
                    if fn and fn not in endpoint_meta:
                        endpoint_meta[str(fn)] = rec

                for rel_p, fn, sha in con.execute(
                    "SELECT relative_path, filename, sha256 FROM scrape_files WHERE sha256 IS NOT NULL"
                ).fetchall():
                    s12 = str(sha)[:12]
                    if rel_p:
                        sha_lookup[str(rel_p)] = s12
                    if fn and fn not in sha_lookup:
                        sha_lookup[str(fn)] = s12
            finally:
                con.close()
        except Exception:
            pass

    # Check lakehouse corpus manifest if reachable relative to stedding/
    for candidate in (
        root.parents[2] / "lakehouse" / "british_isles_corpus_manifest.duckdb"
        if len(root.parents) >= 3
        else Path("/nonexistent"),
        Path.home() / "dev" / "stedding" / "lakehouse" / "british_isles_corpus_manifest.duckdb",
    ):
        if candidate.exists():
            try:
                con2 = duckdb.connect(str(candidate), read_only=True)
                try:
                    for rel_p, fn, sha12, qual, subj, dkind in con2.execute(
                        """
                        SELECT relative_path, filename, sha256_12, qualification, subject_slug, doc_kind
                          FROM corpus_manifest.british_isles_pdfs
                        """
                    ).fetchall():
                        if sha12:
                            if rel_p and str(rel_p) not in sha_lookup:
                                sha_lookup[str(rel_p)] = str(sha12)[:12]
                            if fn and str(fn) not in sha_lookup:
                                sha_lookup[str(fn)] = str(sha12)[:12]
                        if fn and str(fn) not in endpoint_meta:
                            endpoint_meta[str(fn)] = {
                                "stage": qual or "",
                                "subject": subj or "",
                                "doc_type": dkind or "",
                                "language": "",
                                "title": "",
                            }
                finally:
                    con2.close()
                break
            except Exception:
                pass

    return endpoint_meta, sha_lookup


def _infer_source_site(rel_parts: tuple[str, ...], filename: str) -> str:
    if not rel_parts:
        return "root"
    top = rel_parts[0]
    if top == "pdf_corpus" and len(rel_parts) >= 2:
        return rel_parts[1]
    low = filename.lower()
    if "examinations_ie" in low or "examinations.ie" in low or _SEC_PAPER_RE.search(filename):
        return "examinations.ie"
    if "curriculumonline" in low:
        return "curriculumonline.ie"
    if "ncca" in low:
        return "ncca.ie"
    if "oide" in low:
        return "oide.ie"
    return top


def _peek_header_and_pages(args: tuple[Path, bool, bool]) -> tuple[str, int | None]:
    pdf_path, need_text, need_pages = args
    text = ""
    pages: int | None = None
    try:
        with pymupdf.open(str(pdf_path)) as doc:
            if need_pages:
                pages = len(doc)
            if need_text and len(doc) > 0:
                text = doc[0].get_text("text")[:700]
    except Exception:
        pass
    return text, pages


def _classify_single_pdf(
    rel_path: str,
    rel_parts: tuple[str, ...],
    filename: str,
    subnation: str,
    manifest_rec: dict[str, Any] | None,
    header_text: str,
) -> tuple[str, str, str, str, str, int | None]:
    """Return `(stage, doc_type, subject, level, language, year)`."""
    stem = Path(filename).stem
    combined_path = f"{rel_path} {(manifest_rec or {}).get('title', '')}".strip()
    low_path = combined_path.lower()
    low_header = header_text.lower()
    low_all = f"{low_path} {low_header}"

    sec_m = _SEC_PAPER_RE.search(filename)
    misc_m = _EXAMINATIONS_MISC_RE.search(filename)

    # 1. Stage (`LC`, `JC`, `SC`, `primary_aistear`, `other`)
    stage = "other"
    if sec_m:
        stage = "LC" if sec_m.group(1).upper() == "LC" else "JC"
    elif rel_parts and rel_parts[0] == "leaving_certificate":
        stage = "LC"
    elif rel_parts and rel_parts[0] == "junior_cycle":
        stage = "JC"
    elif rel_parts and rel_parts[0] == "senior_cycle":
        stage = "SC"
    elif rel_parts and rel_parts[0] in ("aistear", "primary"):
        stage = "primary_aistear"
    elif any(k in low_path for k in ("a_level", "alevel", "gce", "advanced_higher", "sqa_higher")):
        stage = "LC" if subnation in ("ie", "roi") else "SC"
    elif any(k in low_path for k in ("gcse", "national_5", "ks3", "ks4")):
        stage = "JC"
    elif re.search(r"(?:^|[\s_\-/])(lc|lca|lcvp|scsec|leaving[_\-\s]+cert(?:ificate)?|ardteist|hardteist)", low_all):
        stage = "LC"
    elif re.search(
        r"(?:^|[\s_\-/])(jc|jcsec|jchistory|junior[_\-\s]+(?:cycle|cert(?:ificate)?)|sraith[_\-\s]+sh?[óo]isearach|teastas[_\-\s]+s[óo]isearach)",
        low_all,
    ):
        stage = "JC"
    elif re.search(r"(?:^|[\s_\-/])(psec|pmc|primary[_\-\s]+(?:curriculum|school|mathematics|language)|aistear|síolta|siolta|early[_\-\s]+childhood|bunscoil)", low_all):
        stage = "primary_aistear"
    elif re.search(r"(?:^|[\s_\-/])(senior[_\-\s]+cycle|ty[_\-\s]+programme|transition[_\-\s]+year|scl1|scl2)", low_all):
        stage = "SC"
    elif manifest_rec:
        mstg = str(manifest_rec.get("stage", "")).lower()
        if mstg == "leaving_certificate":
            stage = "LC"
        elif mstg == "junior_cycle":
            stage = "JC"
        elif mstg == "senior_cycle":
            stage = "SC"
        elif mstg in ("primary", "early_childhood", "aistear"):
            stage = "primary_aistear"

    # 2. Document Type (`exam_paper`, `marking_scheme`, `syllabus_spec`, `circular`, `sample_deferred`, `chief_examiner`, `other`)
    doc_type = "other"
    if any(k in low_all for k in ("marking scheme", "marking schemes", "markingindicators", "marking_scheme", "scéim mharcála", "sceim mharcala")):
        doc_type = "marking_scheme"
    elif any(k in low_all for k in ("chief examiner", "examiner's report", "examiners report", "examiners_report", "archive_examiners", "miners_reports", "_er_")):
        doc_type = "chief_examiner"
    elif any(k in low_path for k in ("schoolscircular", "circular", "ccea_circular", "s-if-")) or (
        misc_m and misc_m.group(2).upper() == "SC"
    ):
        doc_type = "circular"
    elif any(k in low_all for k in ("sample paper", "final examination sample", "páipéar samplach", "paipear samplach", "deferred examination", "scrúdú iarchurtha")) or re.search(
        r"(?:^|[_\-])(sample|deferred)(?:[_\-.]|ol|hl|$)", low_path
    ):
        doc_type = "sample_deferred"
    elif sec_m or (misc_m and misc_m.group(2).upper() in ("EX", "EN")) or any(
        k in low_header
        for k in (
            "leaving certificate examination",
            "junior cycle final examination",
            "junior certificate examination",
            "scrúdú na hardteistiméireachta",
            "scrúdú deiridh na sraithe sóisearaí",
        )
    ) or re.search(r"(?:^|[_\-/])exam[_\-]", low_path):
        doc_type = "exam_paper"
    elif any(
        k in low_all
        for k in (
            "syllabus",
            "specification",
            "curriculum",
            "guideline",
            "framework",
            "programme-statement",
            "raiteas-an-chlair",
            "sonraíocht",
            "siollabas",
            "scsec",
            "jcsec",
            "psec",
            "cba_",
        )
    ):
        doc_type = "syllabus_spec"
    elif manifest_rec:
        mdtype = str(manifest_rec.get("doc_type", "")).lower()
        if mdtype in ("specification", "syllabus", "assessment_guidelines", "teacher_resource"):
            doc_type = "syllabus_spec"
        elif mdtype == "examiners_report":
            doc_type = "chief_examiner"
        elif mdtype == "past_paper":
            doc_type = "exam_paper"
        elif mdtype == "marking_scheme":
            doc_type = "marking_scheme"
        elif mdtype == "gov_policy":
            doc_type = "circular"

    # 3. Subject
    subject = "general"
    if sec_m and sec_m.group(2) in SEC_LC_SUBJECT_CODES:
        subject = SEC_LC_SUBJECT_CODES[sec_m.group(2)]
    elif len(rel_parts) >= 2 and rel_parts[0] in ("leaving_certificate", "junior_cycle", "a_level", "gcse") and not rel_parts[1].startswith("."):
        cand_dir = rel_parts[1].lower()
        if not cand_dir.endswith(".pdf"):
            subject = cand_dir
    if subject == "general":
        for rx, slug in SUBJECT_PATTERNS:
            if rx.search(combined_path):
                subject = slug
                break
    if subject == "general" and header_text:
        for rx, slug in SUBJECT_PATTERNS:
            if rx.search(header_text[:350]):
                subject = slug
                break
    if subject == "general" and manifest_rec:
        msub = str(manifest_rec.get("subject", "")).strip().lower()
        if msub and msub not in ("general", "unknown", "none"):
            subject = msub

    # 4. Level (`HL`, `OL`, `FL`, `CL`, `unspecified`)
    level = "unspecified"
    if sec_m:
        level = SEC_LEVEL_CODE_MAP.get(sec_m.group(3).upper(), "unspecified")
    elif re.search(r"higher[_\-\s]?level|ardleibh[ée]al|(?:^|[_\-])hl(?:[_\-.]|$)|samplehl", low_all):
        level = "HL"
    elif re.search(r"ordinary[_\-\s]?level|gn[áa]thleibh[ée]al|(?:^|[_\-])ol(?:[_\-.]|$)|sampleol", low_all):
        level = "OL"
    elif re.search(r"foundation[_\-\s]?level|bonnleibh[ée]al|(?:^|[_\-])fl(?:[_\-.]|$)", low_all):
        level = "FL"
    elif re.search(r"common[_\-\s]?level|comhleibh[ée]al|(?:^|[_\-])cl(?:[_\-.]|$)", low_all):
        level = "CL"

    # 5. Language (`en`, `ga`, `bilingual`, `unknown`)
    language = "unknown"
    if sec_m:
        language = SEC_LANG_SUFFIX_MAP.get(sec_m.group(5).upper(), "unknown")
    elif misc_m:
        p_lang = misc_m.group(1).upper()
        language = {"EN": "en", "IR": "ga", "BI": "bilingual"}.get(p_lang, "unknown")
    elif "/ga/" in f"/{rel_path.lower()}/" or "irish-medium" in low_path:
        language = "ga"
    elif "/en/" in f"/{rel_path.lower()}/":
        language = "en"
    elif re.search(r"eng[_\-]ga|en[_\-]ga|bilingual|dhátheangach", low_path):
        language = "bilingual"
    elif re.search(
        r"(?:^|[_\-.])(ga|gaeilge|ir)(?:[_\-.]|$)|raiteas|thuismitheoir|moltaidontimpeallach|siolta_manual_gaeilge|teimplead",
        low_path,
    ):
        language = "ga"
    elif re.search(r"(?:^|[_\-.])(en|eng|english)(?:[_\-.]|$)", low_path):
        language = "en"
    elif header_text:
        fadas = count_celtic_diacritics(header_text)
        has_en_words = bool(re.search(r"\b(examination|leaving certificate|junior cycle|specification|curriculum|guidelines|the)\b", low_header))
        has_ga_words = bool(re.search(r"\b(scrúdú|ardteistiméireacht|sraith shóisearach|sonraíocht|agus|leibhéal)\b", low_header))
        if has_en_words and (has_ga_words or fadas >= 6):
            language = "bilingual"
        elif has_ga_words or fadas >= 5:
            language = "ga"
        elif has_en_words:
            language = "en"
    if language == "unknown" and manifest_rec:
        mlang = str(manifest_rec.get("language", "")).lower()
        if mlang in ("en", "ga", "bilingual"):
            language = mlang
    if language == "unknown" and subject == "gaeilge":
        language = "ga"

    # 6. Year
    year: int | None = None
    ym_enc = _URLENC_YEAR_RE.search(filename)
    if ym_enc:
        year = int(ym_enc.group(1))
    else:
        for text_src in (stem, rel_path, header_text[:300]):
            for ym in _YEAR_RE.finditer(text_src):
                y_val = int(ym.group(1))
                if 1995 <= y_val <= 2027:
                    year = y_val
                    break
            if year is not None:
                break

    return stage, doc_type, subject, level, language, year


def scan_jurisdiction_pdfs(
    root_dir: str | os.PathLike[str],
    subnation: str = "ie",
    sample_page_counts: bool = False,
    *,
    enrich_opaque_headers: bool = True,
) -> pa.Table:
    """Walk real regular `*.pdf` files under `root_dir` and return a typed PyArrow Table.

    Skips symlinks (`followlinks=False`, `not fp.is_symlink()`) so symlinked
    convenience aliases inside `leaving_certificate/` or `junior_cycle/` are never
    double-counted (returning the exact `5,003` regular PDFs for `republic_of_ireland/`).
    """
    root = Path(root_dir).expanduser()
    if not root.exists():
        return pa.Table.from_pylist([], schema=INVENTORY_ARROW_SCHEMA)

    # Allow callers to pass either `.../british_isles` or `.../british_isles/republic_of_ireland`
    mapped_sub = SUBNATION_SUBDIR_MAP.get(subnation.lower(), subnation.lower())
    if (root / mapped_sub).is_dir() and root.name != mapped_sub:
        root = root / mapped_sub

    endpoint_meta, sha_lookup = _load_manifest_lookups(root)

    discovered: list[tuple[Path, str, tuple[str, ...], int]] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        dp = Path(dirpath)
        for fn in sorted(filenames):
            if not fn.lower().endswith(".pdf"):
                continue
            fp = dp / fn
            if fp.is_symlink() or not fp.is_file():
                continue
            try:
                sz = fp.stat().st_size
            except OSError:
                continue
            rel_obj = fp.relative_to(root)
            discovered.append((fp, rel_obj.as_posix(), rel_obj.parts, int(sz)))

    # Identify files needing lightweight MuPDF open (opaque examinations.ie names or page counts)
    peek_jobs: dict[int, tuple[Path, bool, bool]] = {}
    for idx, (fp, rel_str, _rel_parts, _sz) in enumerate(discovered):
        fn = fp.name
        is_opaque_exam = enrich_opaque_headers and (
            "examinations.ie" in rel_str
            and (_EXAMINATIONS_MISC_RE.search(fn) is not None or bool(re.match(r"^[0-9a-f]{24,}", fn)))
        )
        if is_opaque_exam or sample_page_counts:
            peek_jobs[idx] = (fp, is_opaque_exam, sample_page_counts)

    peek_results: dict[int, tuple[str, int | None]] = {}
    if peek_jobs:
        indices = list(peek_jobs.keys())
        job_args = [peek_jobs[i] for i in indices]
        with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as pool:
            for i, res in zip(indices, pool.map(_peek_header_and_pages, job_args), strict=True):
                peek_results[i] = res

    rows: list[dict[str, Any]] = []
    for idx, (fp, rel_str, rel_parts, sz) in enumerate(discovered):
        fn = fp.name
        manifest_rec = endpoint_meta.get(rel_str) or endpoint_meta.get(fn)
        header_txt, pg_cnt = peek_results.get(idx, ("", None))

        stage, doc_type, subject, level, language, year = _classify_single_pdf(
            rel_path=rel_str,
            rel_parts=rel_parts,
            filename=fn,
            subnation=subnation.lower(),
            manifest_rec=manifest_rec,
            header_text=header_txt,
        )

        sha12 = sha_lookup.get(rel_str) or sha_lookup.get(fn)
        if not sha12:
            # Many scraped filenames end in `_<8-hex-chars>.pdf`; still compute real 12-char sha256 if uncached
            sha12 = _fast_sha256_prefix(fp, 12)

        rows.append(
            {
                "filename": fn,
                "rel_path": rel_str,
                "source_site": _infer_source_site(rel_parts, fn),
                "stage": stage,
                "doc_type": doc_type,
                "subject": subject,
                "level": level,
                "language": language,
                "year": year,
                "size_bytes": sz,
                "sha256_prefix": sha12,
                "page_count": pg_cnt if sample_page_counts else None,
                "abs_path": str(fp.resolve()),
            }
        )

    return pa.Table.from_pylist(rows, schema=INVENTORY_ARROW_SCHEMA)


def pick_representative_pdfs(
    inventory_arrow: pa.Table,
    max_per_bucket: int = 1,
) -> list[dict[str, Any]]:
    """Select a stratified gallery covering every `doc_type`, `LC` & `JC`, levels, and `en` & `ga`."""
    rows = [
        r
        for r in inventory_arrow.to_pylist()
        if int(r.get("size_bytes") or 0) >= 4096
    ]
    if not rows:
        return []

    # Sort deterministically: prefer clean named files (`leaving_certificate/` / `junior_cycle/`), mid-sized PDFs
    def _rank_key(r: dict[str, Any]) -> tuple[int, int, str]:
        rel = str(r["rel_path"])
        clean_dir_bonus = 0 if rel.startswith(("leaving_certificate/", "junior_cycle/")) else 1
        known_subj_bonus = 0 if r["subject"] not in ("general", "other", "cross_curricular") else 1
        return (clean_dir_bonus, known_subj_bonus, rel)

    rows_sorted = sorted(rows, key=_rank_key)

    # Target observability buckets across stage, doc_type, level, language, and STEM/humanities/Celtic
    target_specs: list[tuple[str, Any]] = [
        ("LC Exam Paper (HL, English, STEM)", lambda r: r["stage"] == "LC" and r["doc_type"] == "exam_paper" and r["level"] == "HL" and r["language"] == "en" and r["subject"] in ("chemistry", "mathematics", "computer_science", "physics", "biology")),
        ("LC Exam Paper (HL, Gaeilge / Irish-medium)", lambda r: r["stage"] == "LC" and r["doc_type"] == "exam_paper" and r["level"] == "HL" and r["language"] == "ga"),
        ("LC Exam Paper (OL, English)", lambda r: r["stage"] == "LC" and r["doc_type"] == "exam_paper" and r["level"] == "OL" and r["language"] == "en"),
        ("LC Exam Paper (FL / CL)", lambda r: r["stage"] == "LC" and r["doc_type"] == "exam_paper" and r["level"] in ("FL", "CL")),
        ("LC Marking Scheme", lambda r: r["stage"] == "LC" and r["doc_type"] == "marking_scheme"),
        ("Any Marking Scheme", lambda r: r["doc_type"] == "marking_scheme"),
        ("LC Syllabus / Specification (EN)", lambda r: r["stage"] == "LC" and r["doc_type"] == "syllabus_spec" and r["language"] == "en"),
        ("LC Syllabus / Specification (GA)", lambda r: r["stage"] == "LC" and r["doc_type"] == "syllabus_spec" and r["language"] == "ga"),
        ("LC Sample / Deferred Paper", lambda r: r["stage"] == "LC" and r["doc_type"] == "sample_deferred"),
        ("JC Exam / Sample Paper", lambda r: r["stage"] == "JC" and r["doc_type"] in ("exam_paper", "sample_deferred")),
        ("JC Syllabus / Specification", lambda r: r["stage"] == "JC" and r["doc_type"] == "syllabus_spec"),
        ("Chief Examiner Report", lambda r: r["doc_type"] == "chief_examiner"),
        ("Official Schools Circular", lambda r: r["doc_type"] == "circular"),
        ("Primary / Aistear Curriculum", lambda r: r["stage"] == "primary_aistear" and r["doc_type"] == "syllabus_spec"),
    ]

    selected: list[dict[str, Any]] = []
    used_paths: set[str] = set()

    for label, pred in target_specs:
        taken = 0
        for r in rows_sorted:
            ap = str(r["abs_path"])
            if ap in used_paths or not pred(r):
                continue
            # Verify readable by MuPDF before selecting for visual gallery
            try:
                with pymupdf.open(ap) as doc:
                    if len(doc) < 1:
                        continue
                    pg_cnt = len(doc)
            except Exception:
                continue
            enriched = dict(r)
            enriched["page_count"] = pg_cnt
            enriched["bucket_label"] = label
            selected.append(enriched)
            used_paths.add(ap)
            taken += 1
            if taken >= max_per_bucket:
                break

    # Ensure every present `doc_type` has at least one representative
    present_doc_types = {str(r["doc_type"]) for r in rows_sorted}
    covered_doc_types = {str(r["doc_type"]) for r in selected}
    for missing_dt in sorted(present_doc_types - covered_doc_types):
        for r in rows_sorted:
            ap = str(r["abs_path"])
            if ap in used_paths or r["doc_type"] != missing_dt:
                continue
            try:
                with pymupdf.open(ap) as doc:
                    if len(doc) < 1:
                        continue
                    pg_cnt = len(doc)
            except Exception:
                continue
            enriched = dict(r)
            enriched["page_count"] = pg_cnt
            enriched["bucket_label"] = f"Doc Type Coverage: {missing_dt}"
            selected.append(enriched)
            used_paths.add(ap)
            break

    return selected


def _pixmap_to_compact_png_b64(pix: pymupdf.Pixmap, max_colors: int = 48) -> tuple[str, int]:
    """Encode a PyMuPDF RGB pixmap as an optimized palette PNG (~20-45 KB/page)."""
    try:
        from PIL import Image

        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        quant = img.quantize(colors=max_colors, method=Image.Quantize.FASTOCTREE)
        buf = io.BytesIO()
        quant.save(buf, format="PNG", optimize=True)
        png_bytes = buf.getvalue()
    except Exception:
        png_bytes = pix.tobytes("png")
    return base64.b64encode(png_bytes).decode("ascii"), len(png_bytes)


def render_pdf_pages_gallery_html(
    pdf_path: str | os.PathLike[str],
    max_pages: int = 2,
    dpi: int = 84,
    *,
    title: str | None = None,
    subtitle: str | None = None,
) -> str:
    """Render up to `max_pages` of `pdf_path` with `pymupdf` into compact inline base64 PNG HTML cards."""
    p = Path(pdf_path).expanduser()
    if not p.exists():
        return f"<div style='padding:10px;border:1px solid #ef4444;color:#b91c1c;'>PDF not found: {html.escape(str(p))}</div>"

    size_kb = p.stat().st_size / 1024.0
    cards_html: list[str] = []

    with pymupdf.open(str(p)) as doc:
        total_pages = len(doc)
        n_render = min(max(1, int(max_pages)), total_pages)

        for pno in range(n_render):
            page = doc[pno]
            txt = page.get_text("text") or ""
            char_cnt = len(txt.strip())
            img_cnt = len(page.get_images(full=True))
            fada_cnt = count_celtic_diacritics(txt)
            is_scanned = (char_cnt < 40 and img_cnt >= 1) or char_cnt == 0

            pix = page.get_pixmap(dpi=int(dpi), alpha=False)
            b64_png, png_len = _pixmap_to_compact_png_b64(pix)

            badge_bg = "#fef3c7" if is_scanned else "#dcfce7"
            badge_fg = "#92400e" if is_scanned else "#166534"
            badge_txt = "SCANNED / VLM-OCR NEEDED" if is_scanned else "NATIVE EMBEDDED TEXT"

            cards_html.append(
                f"""
                <div style="flex:0 0 auto;width:300px;border:1px solid #cbd5e1;border-radius:8px;background:#ffffff;padding:10px;box-shadow:0 1px 3px rgba(0,0,0,0.06);">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;font-size:12px;font-family:system-ui,sans-serif;">
                    <strong style="color:#0f172a;">Page {pno + 1} / {total_pages}</strong>
                    <span style="background:{badge_bg};color:{badge_fg};padding:2px 6px;border-radius:999px;font-weight:600;font-size:10px;">{badge_txt}</span>
                  </div>
                  <div style="border:1px solid #e2e8f0;border-radius:4px;overflow:hidden;background:#f8fafc;text-align:center;">
                    <img src="data:image/png;base64,{b64_png}" alt="Page {pno + 1} of {html.escape(p.name)}" style="width:100%;height:auto;display:block;" />
                  </div>
                  <div style="margin-top:8px;font-size:11px;color:#334155;font-family:ui-monospace,SFMono-Regular,monospace;line-height:1.45;">
                    <div>px: <b>{pix.width}\u00d7{pix.height}</b> (@{dpi} dpi, {png_len / 1024.0:.1f} KB PNG)</div>
                    <div>chars: <b>{char_cnt:,}</b> | images: <b>{img_cnt}</b> | fadas: <b>{fada_cnt}</b></div>
                  </div>
                </div>
                """
            )

    hdr_title = html.escape(title or p.name)
    hdr_sub = (
        f"<div style='font-size:12px;color:#475569;margin-top:2px;'>{html.escape(subtitle)}</div>"
        if subtitle
        else ""
    )

    return f"""
    <div style="margin:12px 0;padding:12px;border:1px solid #94a3b8;border-radius:10px;background:#f8fafc;font-family:system-ui,sans-serif;">
      <div style="margin-bottom:10px;">
        <div style="font-size:14px;font-weight:700;color:#0f172a;">{hdr_title}
          <span style="font-weight:400;font-size:12px;color:#64748b;">({total_pages} pages · {size_kb:.1f} KB)</span>
        </div>
        {hdr_sub}
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:12px;align-items:flex-start;">
        {''.join(cards_html)}
      </div>
    </div>
    """


def _collect_live_package_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    dist_map = (
        ("pymupdf", "PyMuPDF"),
        ("pymupdf4llm", "pymupdf4llm"),
        ("pyarrow", "pyarrow"),
        ("duckdb", "duckdb"),
        ("dlt", "dlt"),
        ("lancedb", "lancedb"),
        ("ibis", "ibis-framework"),
        ("dagster", "dagster"),
        ("cianfhoghlaim.structured_output", "cianfhoghlaim-structured-output"),
        ("mlflow", "mlflow"),
        ("sentence_transformers", "sentence-transformers"),
    )
    for key, dist_name in dist_map:
        try:
            versions[key] = importlib.metadata.version(dist_name)
        except importlib.metadata.PackageNotFoundError:
            versions[key] = "not_installed"

    # Query exact DuckLake extension build hash from DuckDB 1.5.5
    try:
        con = duckdb.connect(":memory:")
        with contextlib.suppress(Exception):
            con.execute("LOAD ducklake;")
        row = con.execute(
            "SELECT extension_version, loaded, installed FROM duckdb_extensions() WHERE extension_name = 'ducklake'"
        ).fetchone()
        con.close()
        if row:
            versions["ducklake"] = f"{row[0]} (loaded={row[1]}, installed={row[2]})"
        else:
            versions["ducklake"] = "unavailable"
    except Exception as exc:
        versions["ducklake"] = f"error: {exc}"

    return versions


def _probe_ocr_router(ocr_router_url: str, timeout_s: float = 0.6) -> dict[str, Any]:
    url = f"{ocr_router_url.rstrip('/')}/capabilities"
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read(4096).decode("utf-8", errors="replace")
            return {
                "reachable": resp.status == 200,
                "status_code": resp.status,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "url": url,
                "body_preview": raw[:300],
            }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "reachable": False,
            "status_code": None,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "url": url,
            "note": f"skipped_offline ({type(exc).__name__})",
        }


def _clean_prose_for_chunking(markdown_text: str) -> str:
    """Strip inline base64 data URIs and collapse excess blank lines before chunking."""
    no_b64 = re.sub(r"data:image/[a-zA-Z0-9.+-]+;base64,[A-Za-z0-9+/=\s]+", "[IMAGE_STRIPPED]", markdown_text)
    no_ctrl = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", no_b64)
    return re.sub(r"\n{3,}", "\n\n", no_ctrl).strip()


def trace_pdf_extraction(
    pdf_path: str | os.PathLike[str],
    max_pages: int = 2,
    ocr_router_url: str = "http://127.0.0.1:8091",
    *,
    chunk_size: int = 600,
    chunk_overlap: int = 100,
) -> dict[str, Any]:
    """Run an instrumented step-by-step extraction & chunking trace on `pdf_path`."""
    p = Path(pdf_path).expanduser()
    pkg_versions = _collect_live_package_versions()
    ocr_probe = _probe_ocr_router(ocr_router_url)

    try:
        import pymupdf4llm  # type: ignore[import-untyped]

        has_pymupdf4llm = True
    except ImportError:
        pymupdf4llm = None  # type: ignore[assignment]
        has_pymupdf4llm = False

    t_start = time.perf_counter()
    per_page: list[dict[str, Any]] = []
    combined_md_parts: list[str] = []

    with pymupdf.open(str(p)) as doc:
        total_pages = len(doc)
        n_trace = min(max(1, int(max_pages)), total_pages)

        for pno in range(n_trace):
            page = doc[pno]

            t0 = time.perf_counter()
            native_txt = page.get_text("text") or ""
            native_ms = round((time.perf_counter() - t0) * 1000.0, 2)

            t1 = time.perf_counter()
            if has_pymupdf4llm:
                _sink = io.StringIO()
                try:
                    with contextlib.redirect_stdout(_sink):
                        md_txt = str(pymupdf4llm.to_markdown(doc, pages=[pno], show_progress=False) or "")
                except TypeError:
                    with contextlib.redirect_stdout(_sink):
                        md_txt = str(pymupdf4llm.to_markdown(doc, pages=[pno]) or "")
                except Exception:
                    md_txt = native_txt
                md_backend = "pymupdf4llm.to_markdown"
            else:
                md_txt = native_txt
                md_backend = "pymupdf.get_text_fallback"
            md_ms = round((time.perf_counter() - t1) * 1000.0, 2)

            clean_md = _clean_prose_for_chunking(md_txt)
            combined_md_parts.append(clean_md or native_txt.strip())

            img_cnt = len(page.get_images(full=True))
            native_stripped = native_txt.strip()
            words = native_stripped.split()
            fadas = count_celtic_diacritics(native_txt)
            latex_cnt = len(_LATEX_MARKER_RE.findall(clean_md or native_txt))
            table_lines = sum(1 for ln in clean_md.splitlines() if ln.strip().startswith("|") and ln.strip().endswith("|"))
            heading_cnt = sum(1 for ln in clean_md.splitlines() if ln.lstrip().startswith("#"))
            scanned_page = (len(native_stripped) < 40 and img_cnt >= 1) or len(native_stripped) == 0

            per_page.append(
                {
                    "page_number": pno + 1,
                    "markdown_backend": md_backend,
                    "native_pymupdf_ms": native_ms,
                    "pymupdf4llm_ms": md_ms,
                    "char_count": len(native_stripped),
                    "markdown_char_count": len(clean_md),
                    "word_count": len(words),
                    "image_count": img_cnt,
                    "fada_count": fadas,
                    "latex_math_markers": latex_cnt,
                    "markdown_table_lines": table_lines,
                    "heading_count": heading_cnt,
                    "is_scanned_candidate": scanned_page,
                    "native_preview": native_stripped[:280],
                    "markdown_preview": clean_md[:320],
                }
            )

    full_prose = "\n\n".join(part for part in combined_md_parts if part)
    step = max(1, int(chunk_size) - int(chunk_overlap))
    chunks: list[dict[str, Any]] = []
    if full_prose:
        for idx, start in enumerate(range(0, len(full_prose), step)):
            piece = full_prose[start : start + int(chunk_size)]
            if not piece.strip():
                continue
            overlap_used = 0 if idx == 0 else min(int(chunk_overlap), len(piece))
            chunks.append(
                {
                    "chunk_index": idx,
                    "start_char": start,
                    "char_len": len(piece),
                    "overlap_chars": overlap_used,
                    "fada_count": count_celtic_diacritics(piece),
                    "preview": piece[:220],
                }
            )
            if start + int(chunk_size) >= len(full_prose) or len(chunks) >= 8:
                break

    any_scanned = any(pg["is_scanned_candidate"] for pg in per_page)
    total_chars = sum(int(pg["char_count"]) for pg in per_page)
    is_scanned_doc = any_scanned and (total_chars < 80 * max(1, len(per_page)))

    return {
        "pdf_path": str(p),
        "filename": p.name,
        "size_bytes": p.stat().st_size if p.exists() else 0,
        "total_pages": total_pages,
        "pages_traced": len(per_page),
        "package_versions": pkg_versions,
        "ocr_router_probe": ocr_probe,
        "is_scanned_candidate": is_scanned_doc,
        "recommended_backend": (
            "ocr-router (:8091 docling-serve / Gemma-4 VLM)"
            if is_scanned_doc
            else "pymupdf4llm -> Pydantic v2 -> EmbeddingGemma-2 (768-d bf16)"
        ),
        "totals": {
            "total_elapsed_ms": round((time.perf_counter() - t_start) * 1000.0, 2),
            "native_pymupdf_ms": round(sum(float(pg["native_pymupdf_ms"]) for pg in per_page), 2),
            "pymupdf4llm_ms": round(sum(float(pg["pymupdf4llm_ms"]) for pg in per_page), 2),
            "char_count": total_chars,
            "word_count": sum(int(pg["word_count"]) for pg in per_page),
            "fada_count": sum(int(pg["fada_count"]) for pg in per_page),
            "latex_math_markers": sum(int(pg["latex_math_markers"]) for pg in per_page),
            "markdown_table_lines": sum(int(pg["markdown_table_lines"]) for pg in per_page),
            "heading_count": sum(int(pg["heading_count"]) for pg in per_page),
            "chunk_count_sampled": len(chunks),
            "chunk_size": int(chunk_size),
            "chunk_overlap": int(chunk_overlap),
        },
        "per_page": per_page,
        "chunks": chunks,
    }


def _lookup_matrix_cell(
    matrix_dict: Mapping[Any, Any],
    r_label: str,
    c_label: str,
) -> int:
    if (r_label, c_label) in matrix_dict:
        return int(matrix_dict[(r_label, c_label)] or 0)
    row_sub = matrix_dict.get(r_label)
    if isinstance(row_sub, Mapping):
        return int(row_sub.get(c_label, 0) or 0)
    return 0


def _lerp_color_hex(t: float) -> str:
    """Interpolate from soft mint (`#dcfce7`) to deep teal (`#0f766e`) for `t in [0, 1]`."""
    t_clamped = max(0.0, min(1.0, t))
    r0, g0, b0 = (220, 252, 231)
    r1, g1, b1 = (15, 118, 110)
    r = round(r0 + (r1 - r0) * t_clamped)
    g = round(g0 + (g1 - g0) * t_clamped)
    b = round(b0 + (b1 - b0) * t_clamped)
    return f"#{r:02x}{g:02x}{b:02x}"


def build_coverage_heatmap_svg(
    matrix_dict: Mapping[Any, Any],
    row_labels: Sequence[str],
    col_labels: Sequence[str],
    title: str,
) -> str:
    """Build a crisp, self-contained inline `<svg>` coverage heatmap (zero external CDN/JS).

    Accepts `matrix_dict` as either `{(row, col): count}` or `{row: {col: count}}`.
    """
    rows = [str(r) for r in row_labels]
    cols = [str(c) for c in col_labels]

    max_val = 0
    for r in rows:
        for c in cols:
            max_val = max(max_val, _lookup_matrix_cell(matrix_dict, r, c))

    left_pad = max(150, min(260, 12 + max((len(r) for r in rows), default=8) * 7))
    top_pad = 96
    cell_w = max(58, min(92, 680 // max(1, len(cols))))
    cell_h = 26
    right_pad = 74
    bottom_pad = 38

    width = left_pad + len(cols) * cell_w + right_pad
    height = top_pad + len(rows) * cell_h + bottom_pad
    log_denom = math.log1p(max_val) if max_val > 0 else 1.0

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" style="max-width:100%;height:auto;font-family:system-ui,-apple-system,sans-serif;background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;">',
        f'<text x="16" y="26" font-size="14" font-weight="700" fill="#0f172a">{html.escape(title)}</text>',
        '<text x="16" y="43" font-size="11" fill="#64748b">Zero cells highlighted in slate (#f1f5f9) to expose true corpus gaps; log-scaled emerald intensity.</text>',
    ]

    # Column headers
    for ci, col in enumerate(cols):
        cx = left_pad + ci * cell_w + cell_w // 2
        short_col = col if len(col) <= 13 else f"{col[:12]}…"
        parts.append(
            f'<text x="{cx}" y="{top_pad - 10}" text-anchor="middle" font-size="11" font-weight="600" fill="#334155">{html.escape(short_col)}</text>'
        )
    parts.append(
        f'<text x="{left_pad + len(cols) * cell_w + 34}" y="{top_pad - 10}" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">Σ Row</text>'
    )

    col_totals = [0] * len(cols)
    for ri, row in enumerate(rows):
        ry = top_pad + ri * cell_h
        short_row = row if len(row) <= 28 else f"{row[:27]}…"
        parts.append(
            f'<text x="{left_pad - 8}" y="{ry + 17}" text-anchor="end" font-size="11" fill="#1e293b">{html.escape(short_row)}</text>'
        )
        row_sum = 0
        for ci, col in enumerate(cols):
            val = _lookup_matrix_cell(matrix_dict, row, col)
            row_sum += val
            col_totals[ci] += val
            cx = left_pad + ci * cell_w
            if val <= 0:
                fill = "#f1f5f9"
                fg = "#94a3b8"
            else:
                norm = math.log1p(val) / log_denom
                fill = _lerp_color_hex(norm)
                fg = "#ffffff" if norm > 0.58 else "#0f172a"
            parts.append(
                f'<rect x="{cx + 1}" y="{ry + 1}" width="{cell_w - 2}" height="{cell_h - 2}" rx="3" fill="{fill}" stroke="#e2e8f0" stroke-width="0.6">'
                f"<title>{html.escape(row)} \u00d7 {html.escape(col)}: {val:,}</title></rect>"
            )
            parts.append(
                f'<text x="{cx + cell_w // 2}" y="{ry + 17}" text-anchor="middle" font-size="10.5" font-weight="600" fill="{fg}">{val if val > 0 else "·"}</text>'
            )

        parts.append(
            f'<text x="{left_pad + len(cols) * cell_w + 34}" y="{ry + 17}" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">{row_sum:,}</text>'
        )

    # Column totals footer
    fy = top_pad + len(rows) * cell_h + 18
    parts.append(
        f'<text x="{left_pad - 8}" y="{fy}" text-anchor="end" font-size="11" font-weight="700" fill="#0f172a">Σ Col</text>'
    )
    grand_total = sum(col_totals)
    for ci, ctot in enumerate(col_totals):
        cx = left_pad + ci * cell_w + cell_w // 2
        parts.append(
            f'<text x="{cx}" y="{fy}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f766e">{ctot:,}</text>'
        )
    parts.append(
        f'<text x="{left_pad + len(cols) * cell_w + 34}" y="{fy}" text-anchor="middle" font-size="11" font-weight="800" fill="#0f172a">{grand_total:,}</text>'
    )

    parts.append("</svg>")
    return "\n".join(parts)


def inspect_manifest_duckdb(roi_dir: str | os.PathLike[str]) -> dict[str, Any]:
    """Safely inspect `scrape_manifest.duckdb` & `key_curriculum_endpoints.parquet` (`read_only=True`)."""
    root = Path(roi_dir).expanduser()
    if (root / "republic_of_ireland").is_dir() and root.name != "republic_of_ireland":
        root = root / "republic_of_ireland"

    out: dict[str, Any] = {
        "roi_dir": str(root),
        "scrape_manifest_duckdb": {"exists": False},
        "key_curriculum_endpoints_parquet": {"exists": False},
        "british_isles_corpus_manifest_duckdb": {"exists": False},
    }

    scrape_db = root / "scrape_manifest.duckdb"
    if scrape_db.exists():
        con = duckdb.connect(str(scrape_db), read_only=True)
        try:
            ce_total, ce_pdf = con.execute(
                "SELECT COUNT(*), COALESCE(SUM(CASE WHEN is_pdf = 1 THEN 1 ELSE 0 END), 0) FROM curriculum_endpoints"
            ).fetchone()
            sf_total, sf_pdf = con.execute(
                """
                SELECT COUNT(*),
                       COALESCE(SUM(CASE WHEN lower(extension) IN ('.pdf', 'pdf') THEN 1 ELSE 0 END), 0)
                  FROM scrape_files
                """
            ).fetchone()
            by_domain = [
                {"domain": r[0], "total_endpoints": int(r[1]), "pdf_endpoints": int(r[2])}
                for r in con.execute(
                    """
                    SELECT domain, COUNT(*) AS total,
                           SUM(CASE WHEN is_pdf = 1 THEN 1 ELSE 0 END) AS pdfs
                      FROM curriculum_endpoints
                     GROUP BY domain
                     ORDER BY total DESC
                    """
                ).fetchall()
            ]
            out["scrape_manifest_duckdb"] = {
                "exists": True,
                "path": str(scrape_db),
                "size_bytes": scrape_db.stat().st_size,
                "curriculum_endpoints_rows": int(ce_total),
                "curriculum_endpoints_pdf_rows": int(ce_pdf),
                "scrape_files_rows": int(sf_total),
                "scrape_files_pdf_rows": int(sf_pdf),
                "by_domain": by_domain,
            }
        finally:
            con.close()

    pq_path = root / "key_curriculum_endpoints.parquet"
    if pq_path.exists():
        pcon = duckdb.connect(":memory:")
        try:
            pq_rows = int(pcon.execute("SELECT COUNT(*) FROM read_parquet(?)", [str(pq_path)]).fetchone()[0])
            by_doc_type = [
                {"doc_type": r[0], "count": int(r[1]), "pdf_count": int(r[2])}
                for r in pcon.execute(
                    """
                    SELECT doc_type, COUNT(*) AS c,
                           SUM(CASE WHEN is_pdf = 1 THEN 1 ELSE 0 END) AS pdfs
                      FROM read_parquet(?)
                     GROUP BY doc_type
                     ORDER BY c DESC
                    """,
                    [str(pq_path)],
                ).fetchall()
            ]
            out["key_curriculum_endpoints_parquet"] = {
                "exists": True,
                "path": str(pq_path),
                "size_bytes": pq_path.stat().st_size,
                "row_count": pq_rows,
                "by_doc_type": by_doc_type,
            }
        finally:
            pcon.close()

    corpus_db = Path.home() / "dev" / "stedding" / "lakehouse" / "british_isles_corpus_manifest.duckdb"
    if corpus_db.exists():
        ccon = duckdb.connect(str(corpus_db), read_only=True)
        try:
            by_sub = [
                {"subnation": r[0], "pdf_count": int(r[1]), "total_mb": round(float(r[2] or 0) / (1024 * 1024), 2)}
                for r in ccon.execute(
                    """
                    SELECT subnation, COUNT(*) AS c, SUM(size_bytes) AS b
                      FROM corpus_manifest.british_isles_pdfs
                     GROUP BY subnation
                     ORDER BY c DESC
                    """
                ).fetchall()
            ]
            out["british_isles_corpus_manifest_duckdb"] = {
                "exists": True,
                "path": str(corpus_db),
                "by_subnation": by_sub,
            }
        finally:
            ccon.close()

    return out


# ---------------------------------------------------------------------------
# Generalized Subject Bundle, Archetype & Missing-Slot Helpers (ie/ni/eng/…)
# ---------------------------------------------------------------------------

CANONICAL_BUNDLE_SLOTS: tuple[str, ...] = (
    "syllabus_spec",
    "exam_paper",
    "marking_scheme",
    "chief_examiner",
    "teacher_guidelines",
    "sample_deferred",
    "practical_brief",
    "experiment_guide",
    "circular",
    "other",
)

_DOC_TYPE_TO_BUNDLE_SLOT: dict[str, str] = {
    "syllabus": "syllabus_spec",
    "specification": "syllabus_spec",
    "syllabus_spec": "syllabus_spec",
    "curriculum": "syllabus_spec",
    "exam_paper": "exam_paper",
    "past_paper": "exam_paper",
    "marking_scheme": "marking_scheme",
    "marking_guideline": "marking_scheme",
    "chief_examiner": "chief_examiner",
    "examiners_report": "chief_examiner",
    "teacher_guidelines": "teacher_guidelines",
    "teacher_resource": "teacher_guidelines",
    "assessment_guidelines": "teacher_guidelines",
    "sample_paper": "sample_deferred",
    "sample_deferred": "sample_deferred",
    "practical_brief": "practical_brief",
    "coursework": "practical_brief",
    "cba": "practical_brief",
    "experiment_guide": "experiment_guide",
    "lab_manual": "experiment_guide",
    "circular": "circular",
    "gov_policy": "circular",
    "other": "other",
}

SUBJECT_ARCHETYPE_RULES: dict[str, tuple[str, ...]] = {
    "chemistry": ("written_exam", "experiment_lab"),
    "physics": ("written_exam", "experiment_lab"),
    "biology": ("written_exam", "experiment_lab"),
    "physics_and_chemistry": ("written_exam", "experiment_lab"),
    "agricultural_science": ("written_exam", "experiment_lab", "geospatial_maps"),
    "science": ("written_exam", "experiment_lab"),
    "computer_science": ("written_exam", "computational", "practical_project"),
    "digital_technology": ("written_exam", "computational", "practical_project"),
    "applied_mathematics": ("written_exam", "computational"),
    "mathematics": ("written_exam", "computational"),
    "geography": ("written_exam", "geospatial_maps"),
    "history": ("written_exam", "geospatial_maps"),
    "gaeilge": ("written_exam", "oral_aural"),
    "irish": ("written_exam", "oral_aural"),
    "french": ("written_exam", "oral_aural"),
    "german": ("written_exam", "oral_aural"),
    "spanish": ("written_exam", "oral_aural"),
    "italian": ("written_exam", "oral_aural"),
    "ukrainian": ("written_exam", "oral_aural"),
    "music": ("written_exam", "oral_aural", "portfolio_artwork"),
    "art": ("written_exam", "portfolio_artwork", "practical_project"),
    "design_and_communication_graphics": ("written_exam", "portfolio_artwork", "practical_project"),
    "graphics": ("written_exam", "portfolio_artwork", "practical_project"),
    "engineering": ("written_exam", "practical_project"),
    "construction_studies": ("written_exam", "practical_project"),
    "technology": ("written_exam", "practical_project", "computational"),
    "home_economics": ("written_exam", "practical_project"),
    "physical_education": ("written_exam", "practical_project"),
}

_ARCHETYPE_EXPECTED_SLOTS: dict[str, tuple[str, ...]] = {
    "experiment_lab": ("experiment_guide",),
    "practical_project": ("practical_brief",),
    "portfolio_artwork": ("practical_brief",),
}


def normalize_bundle_slot(doc_type: str, filename: str = "") -> str:
    """Map raw manifest/classifier `doc_type` (+ filename hints) to a canonical bundle slot."""
    dt = (doc_type or "").strip().lower()
    low = (filename or "").lower()
    if any(k in low for k in ("experiment", "lab_manual", "mandatory_experiment", "practical_investigation")):
        return "experiment_guide"
    if any(k in low for k in ("practical_brief", "coursework_brief", "project_brief", "cba_", "design_brief", "portfolio_brief")):
        return "practical_brief"
    if any(k in low for k in ("teacher_guideline", "teacher-guideline", "teachers_guide", "guidelines_for_teachers", "assessment_guideline")):
        return "teacher_guidelines"
    return _DOC_TYPE_TO_BUNDLE_SLOT.get(dt, "other")


def classify_subject_archetype(
    subject_slug: str,
    *,
    doc_types: Sequence[str] | None = None,
    filename_hints: Sequence[str] | None = None,
) -> list[str]:
    """Classify a subject into pedagogical/extraction archetypes for VLM & asset-gen routing."""
    slug = (subject_slug or "general").strip().lower().replace("-", "_").replace(" ", "_")
    archetypes = list(SUBJECT_ARCHETYPE_RULES.get(slug, ("written_exam",)))

    # Opportunistic refinement from observed document hints
    hints_text = " ".join(str(x).lower() for x in (filename_hints or ()))
    if any(k in hints_text for k in ("oral", "aural", "listening", "béaltriail", "cluastuiscint")) and "oral_aural" not in archetypes:
        archetypes.append("oral_aural")
    if any(k in hints_text for k in ("experiment", "titration", "lab_")) and "experiment_lab" not in archetypes:
        archetypes.append("experiment_lab")
    if any(k in hints_text for k in ("ordnance", "os_map", "gis", "topographic")) and "geospatial_maps" not in archetypes:
        archetypes.append("geospatial_maps")
    if any(k in hints_text for k in ("portfolio", "sketchbook", "craft")) and "portfolio_artwork" not in archetypes:
        archetypes.append("portfolio_artwork")
    if any(k in hints_text for k in ("python", "algorithm", "programming", "pseudocode")) and "computational" not in archetypes:
        archetypes.append("computational")

    # Preserve canonical ordering while deduplicating
    ordered: list[str] = []
    for a in archetypes:
        if a not in ordered:
            ordered.append(a)
    if doc_types and "other" in doc_types and not ordered:
        ordered.append("written_exam")
    return ordered


def _rows_from_inventory(inventory_arrow_or_rows: pa.Table | Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    if isinstance(inventory_arrow_or_rows, pa.Table):
        return [dict(r) for r in inventory_arrow_or_rows.to_pylist()]
    return [dict(r) for r in inventory_arrow_or_rows]


def build_subject_bundle_matrix(
    inventory_arrow_or_rows: pa.Table | Sequence[Mapping[str, Any]],
    jurisdiction: str = "ie",
    *,
    stage_filter: str | None = None,
) -> dict[str, Any]:
    """Group PDF records into Subject Bundles and per-subject completeness matrices.

    Each fine-grained bundle is keyed by `(jurisdiction, stage, subject, level, language, year)`.
    Each subject rollup aggregates across years/levels/languages for high-level stocktake views.
    """
    rows = _rows_from_inventory(inventory_arrow_or_rows)
    bundles: dict[tuple[str, str, str, str, str, int | None], dict[str, Any]] = {}
    subject_rollups: dict[tuple[str, str], dict[str, Any]] = {}

    for row in rows:
        stage = str(row.get("stage") or "other")
        if stage_filter and stage.lower() != stage_filter.lower():
            continue
        subject = str(row.get("subject") or "general").lower()
        level = str(row.get("level") or "unspecified")
        language = str(row.get("language") or "unknown")
        raw_year = row.get("year")
        year = int(raw_year) if raw_year is not None and str(raw_year).isdigit() else None
        filename = str(row.get("filename") or "")
        doc_type = str(row.get("doc_type") or "other")
        slot = normalize_bundle_slot(doc_type, filename=filename)
        proc_state = str(row.get("processing_state") or "raw_only")

        bkey = (jurisdiction.lower(), stage, subject, level, language, year)
        if bkey not in bundles:
            bundles[bkey] = {
                "jurisdiction": jurisdiction.lower(),
                "stage": stage,
                "subject": subject,
                "level": level,
                "language": language,
                "year": year,
                "slots": {},
                "processing_states": {},
                "file_count": 0,
                "paths": [],
            }
        b = bundles[bkey]
        b["slots"][slot] = int(b["slots"].get(slot, 0)) + 1
        b["processing_states"][proc_state] = int(b["processing_states"].get(proc_state, 0)) + 1
        b["file_count"] += 1
        ap = str(row.get("abs_path") or row.get("rel_path") or filename)
        if len(b["paths"]) < 5 and ap:
            b["paths"].append(ap)

        skey = (stage, subject)
        if skey not in subject_rollups:
            subject_rollups[skey] = {
                "jurisdiction": jurisdiction.lower(),
                "stage": stage,
                "subject": subject,
                "slot_counts": {s: 0 for s in CANONICAL_BUNDLE_SLOTS},
                "processing_states": {},
                "years": set(),
                "levels": set(),
                "languages": set(),
                "doc_types_seen": set(),
                "filename_hints": [],
                "total_files": 0,
            }
        sr = subject_rollups[skey]
        sr["slot_counts"][slot] = int(sr["slot_counts"].get(slot, 0)) + 1
        sr["processing_states"][proc_state] = int(sr["processing_states"].get(proc_state, 0)) + 1
        sr["total_files"] += 1
        if year is not None:
            sr["years"].add(year)
        if level and level != "unspecified":
            sr["levels"].add(level)
        if language and language != "unknown":
            sr["languages"].add(language)
        sr["doc_types_seen"].add(doc_type)
        if len(sr["filename_hints"]) < 40:
            sr["filename_hints"].append(filename)

    matrix_list: list[dict[str, Any]] = []
    for (_stg, _subj), sr in sorted(subject_rollups.items(), key=lambda kv: (-kv[1]["total_files"], kv[0][0], kv[0][1])):
        archetypes = classify_subject_archetype(
            sr["subject"],
            doc_types=sorted(sr["doc_types_seen"]),
            filename_hints=sr["filename_hints"],
        )
        core_present = sum(1 for k in ("syllabus_spec", "exam_paper", "marking_scheme") if sr["slot_counts"].get(k, 0) > 0)
        matrix_list.append(
            {
                "jurisdiction": sr["jurisdiction"],
                "stage": sr["stage"],
                "subject": sr["subject"],
                "archetypes": archetypes,
                "slot_counts": dict(sr["slot_counts"]),
                "processing_states": dict(sr["processing_states"]),
                "years": sorted(sr["years"]),
                "levels": sorted(sr["levels"]),
                "languages": sorted(sr["languages"]),
                "total_files": sr["total_files"],
                "core_completeness_pct": round((core_present / 3.0) * 100.0, 1),
            }
        )

    bundle_list = sorted(
        bundles.values(),
        key=lambda x: (x["stage"], x["subject"], -(x["year"] or 0), x["level"], x["language"]),
    )

    return {
        "jurisdiction": jurisdiction.lower(),
        "total_bundles": len(bundle_list),
        "total_subject_groups": len(matrix_list),
        "slot_columns": list(CANONICAL_BUNDLE_SLOTS),
        "bundles": bundle_list,
        "subjects": matrix_list,
    }


def find_missing_bundle_slots(
    bundle_matrix_or_bundles: Mapping[str, Any] | Sequence[Mapping[str, Any]],
    *,
    require_syllabus: bool = True,
    require_marking_scheme: bool = True,
) -> list[dict[str, Any]]:
    """Identify exact missing bundle slots across subject groups and year-level bundles."""
    if isinstance(bundle_matrix_or_bundles, Mapping):
        subjects = list(bundle_matrix_or_bundles.get("subjects", []))
        bundles = list(bundle_matrix_or_bundles.get("bundles", []))
    else:
        subjects = []
        bundles = list(bundle_matrix_or_bundles)

    # Index which (stage, subject) pairs have any syllabus/spec or archetype extras
    subj_slot_presence: dict[tuple[str, str], set[str]] = {}
    subj_meta: dict[tuple[str, str], dict[str, Any]] = {}
    for s in subjects:
        key = (str(s.get("stage", "other")), str(s.get("subject", "general")))
        subj_slot_presence[key] = {k for k, v in (s.get("slot_counts") or {}).items() if int(v or 0) > 0}
        subj_meta[key] = dict(s)

    if not subj_slot_presence:
        for b in bundles:
            key = (str(b.get("stage", "other")), str(b.get("subject", "general")))
            present = subj_slot_presence.setdefault(key, set())
            for k, v in (b.get("slots") or {}).items():
                if int(v or 0) > 0:
                    present.add(k)

    gaps: list[dict[str, Any]] = []

    # 1. Subject-level gaps (missing syllabus or archetype-specific support docs)
    for (stage, subject), present in sorted(subj_slot_presence.items()):
        if subject in ("general", "other"):
            continue
        meta = subj_meta.get((stage, subject), {})
        archetypes = meta.get("archetypes") or classify_subject_archetype(subject)
        if require_syllabus and "syllabus_spec" not in present:
            gaps.append(
                {
                    "scope": "subject",
                    "stage": stage,
                    "subject": subject,
                    "level": "all",
                    "language": "all",
                    "year": None,
                    "missing_slot": "syllabus_spec",
                    "reason": "No syllabus or specification PDF found for this stage/subject.",
                    "archetypes": archetypes,
                }
            )
        if "exam_paper" in present and require_marking_scheme and "marking_scheme" not in present:
            gaps.append(
                {
                    "scope": "subject",
                    "stage": stage,
                    "subject": subject,
                    "level": "all",
                    "language": "all",
                    "year": None,
                    "missing_slot": "marking_scheme",
                    "reason": "Exam papers exist for this subject, but no marking scheme was matched.",
                    "archetypes": archetypes,
                }
            )
        for arch in archetypes:
            for extra_slot in _ARCHETYPE_EXPECTED_SLOTS.get(arch, ()):
                if extra_slot not in present and stage in ("LC", "JC", "SC", "a_level", "gcse"):
                    gaps.append(
                        {
                            "scope": "subject_archetype",
                            "stage": stage,
                            "subject": subject,
                            "level": "all",
                            "language": "all",
                            "year": None,
                            "missing_slot": extra_slot,
                            "reason": f"Archetype '{arch}' benefits from '{extra_slot}' PDF, none matched.",
                            "archetypes": archetypes,
                        }
                    )

    # 2. Year/level/language exam-paper without matching marking scheme
    if require_marking_scheme:
        for b in bundles:
            slots = b.get("slots") or {}
            if int(slots.get("exam_paper", 0)) > 0 and int(slots.get("marking_scheme", 0)) == 0:
                stage = str(b.get("stage", "other"))
                subject = str(b.get("subject", "general"))
                if subject in ("general", "other"):
                    continue
                gaps.append(
                    {
                        "scope": "bundle_year",
                        "stage": stage,
                        "subject": subject,
                        "level": str(b.get("level", "unspecified")),
                        "language": str(b.get("language", "unknown")),
                        "year": b.get("year"),
                        "missing_slot": "marking_scheme",
                        "reason": f"Has {int(slots.get('exam_paper', 0))} exam_paper(s) with 0 matching marking_scheme PDFs.",
                        "archetypes": classify_subject_archetype(subject),
                    }
                )

    return gaps


def render_bundle_completeness_svg(
    bundle_matrix_or_subjects: Mapping[str, Any] | Sequence[Mapping[str, Any]],
    *,
    title: str = "Subject Bundle Completeness Matrix",
    max_subjects: int = 30,
) -> str:
    """Render a self-contained inline `<svg>` showing bundle slot coverage per `(stage, subject)`."""
    if isinstance(bundle_matrix_or_subjects, Mapping):
        subjects = list(bundle_matrix_or_subjects.get("subjects", []))
    else:
        subjects = list(bundle_matrix_or_subjects)

    subjects = subjects[: max(1, int(max_subjects))]
    display_slots = (
        "syllabus_spec",
        "exam_paper",
        "marking_scheme",
        "chief_examiner",
        "teacher_guidelines",
        "sample_deferred",
        "practical_brief",
        "experiment_guide",
    )
    matrix: dict[tuple[str, str], int] = {}
    row_labels: list[str] = []
    for s in subjects:
        label = f"{s.get('stage', '?')}:{s.get('subject', '?')}"
        row_labels.append(label)
        counts = s.get("slot_counts") or {}
        for slot in display_slots:
            matrix[(label, slot)] = int(counts.get(slot, 0) or 0)

    return build_coverage_heatmap_svg(matrix, row_labels, display_slots, title=title)


PDF_PAGE_OCR_ROUTER_SQL = """
-- MotherDuck SQL page router: PyMuPDF fast-path vs. Heavy VLM OCR (Zone-A public PDFs only)
CREATE OR REPLACE TABLE md_cianfhoghlaim.observability.pdf_page_ocr_routes AS
WITH deterministic_triage AS (
    SELECT
        doc_id,
        page_num,
        jurisdiction,
        pymupdf_text,
        page_thumb_560x784_png, -- Pre-resized strictly within [280, 1568] px!
        char_count,
        garbled_glyph_ratio,
        image_area_ratio,
        CASE
            WHEN char_count < 60 AND image_area_ratio > 0.50 THEN 'force_vlm_scan'
            WHEN garbled_glyph_ratio > 0.03 THEN 'force_vlm_bad_font_encoding'
            ELSE 'needs_system1_visual_check'
        END AS stage0_route
    FROM md_cianfhoghlaim.raw.roi_pdf_pages_5003
),
system1_evaluated AS (
    SELECT
        *,
        CASE
            WHEN stage0_route = 'needs_system1_visual_check' THEN
                prompt_jev(
                    [{name: 'pg', image: page_thumb_560x784_png, format: 'png'}],
                    questions := {
                        has_math_or_diagrams: {
                            type: 'noul',
                            instructions: 'Does `pg` contain mathematical equations, chemical structures, musical notation, or labeled diagrams whose structure would be lost in plain text?'
                        },
                        has_complex_table_or_clo_gaelach: {
                            type: 'noul',
                            instructions: 'Does `pg` contain multi-column marking-scheme grids, handwritten annotations, or traditional Gaelic script (Clo Gaelach)?'
                        },
                        layout_complexity: {
                            type: 'choice',
                            instructions: 'Classify the visual layout of `pg`.',
                            criteria: {
                                clean_prose: 'Single-column clean digital text or simple lists',
                                multi_column_or_boxed: 'Two-column layout, callout boxes, or side-by-side bilingual text',
                                dense_exam_rubric: 'Grid marking scheme, equations, or densely formatted exam paper'
                            }
                        }
                    }
                )
            ELSE NULL
        END AS jev_visual
    FROM deterministic_triage
)
SELECT
    doc_id,
    page_num,
    jurisdiction,
    stage0_route,
    jev_visual.layout_complexity.choice AS layout_class,
    jev_visual.layout_complexity.confidence AS layout_confidence,
    jev_visual.has_math_or_diagrams AS p_math_diagram,
    jev_visual.has_complex_table_or_clo_gaelach AS p_table_gaelach,
    CASE
        WHEN stage0_route LIKE 'force_vlm%' THEN 'vlm_heavy_ocr'
        WHEN jev_visual.has_math_or_diagrams >= 0.45 THEN 'vlm_heavy_ocr'
        WHEN jev_visual.has_complex_table_or_clo_gaelach >= 0.45 THEN 'vlm_heavy_ocr'
        WHEN jev_visual.layout_complexity.choice = 'dense_exam_rubric' THEN 'vlm_heavy_ocr'
        WHEN jev_visual.layout_complexity.confidence < 0.65 THEN 'vlm_heavy_ocr'
        ELSE 'pymupdf_fast_path'
    END AS final_extraction_engine
FROM system1_evaluated;
""".strip()


def compute_page_stage0_telemetry(page: pymupdf.Page) -> dict[str, Any]:
    """Compute zero-token Stage-0 PyMuPDF routing telemetry for a single PDF page.

    Measures ``char_count``, ``garbled_glyph_ratio`` (replacement / control / PUA codepoints
    indicative of broken legacy Irish fada font encodings), and bbox ``image_area_ratio``
    (union-bounded image area fraction over the page rectangle).
    """
    text = page.get_text("text") or ""
    stripped = text.strip()
    char_count = len(stripped)

    if char_count > 0:
        non_ws = [ch for ch in stripped if not ch.isspace()]
        denom = max(1, len(non_ws))
        garbled = sum(
            1
            for ch in non_ws
            if (
                ch == "\ufffd"
                or (0xE000 <= ord(ch) <= 0xF8FF)  # Private Use Area legacy glyphs
                or (ord(ch) < 32 and ch not in "\t\n\r")
            )
        )
        garbled_glyph_ratio = round(garbled / denom, 4)
    else:
        garbled_glyph_ratio = 0.0

    page_rect = page.rect
    page_area = max(1.0, float(page_rect.width) * float(page_rect.height))
    image_area = 0.0
    try:
        img_infos = page.get_image_info(xrefs=False)
    except Exception:
        img_infos = []
    for info in img_infos:
        bbox = info.get("bbox")
        if not bbox or len(bbox) != 4:
            continue
        clipped = pymupdf.Rect(bbox) & page_rect
        if not clipped.is_empty:
            image_area += max(0.0, float(clipped.width) * float(clipped.height))
    image_area_ratio = round(min(1.0, image_area / page_area), 4)

    if char_count < 60 and image_area_ratio > 0.50:
        stage0_route = "force_vlm_scan"
    elif garbled_glyph_ratio > 0.03:
        stage0_route = "force_vlm_bad_font_encoding"
    else:
        stage0_route = "needs_system1_visual_check"

    return {
        "char_count": char_count,
        "garbled_glyph_ratio": garbled_glyph_ratio,
        "image_area_ratio": image_area_ratio,
        "stage0_route": stage0_route,
    }


def render_jev_thumbnail_png(
    page: pymupdf.Page,
    width: int = 560,
    height: int = 784,
) -> bytes:
    """Render ``page`` as a PNG strictly clamped within TypeSafe Jev's ``[280, 1568]`` px bounds.

    Default ``560x784`` consumes ``2 * ceil(560/28) * ceil(784/28) = 1,120`` input tokens.
    """
    target_w = max(280, min(1568, int(width)))
    target_h = max(280, min(1568, int(height)))

    rect = page.rect
    src_w = max(1.0, float(rect.width))
    src_h = max(1.0, float(rect.height))
    sx = target_w / src_w
    sy = target_h / src_h
    mat = pymupdf.Matrix(sx, sy)
    pix = page.get_pixmap(matrix=mat, alpha=False)

    # Guarantee exact pixel clamp even if rounding shifts by 1px.
    if not (280 <= pix.width <= 1568 and 280 <= pix.height <= 1568):
        clamped_w = max(280, min(1568, pix.width))
        clamped_h = max(280, min(1568, pix.height))
        from PIL import Image

        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        img = img.resize((clamped_w, clamped_h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return buf.getvalue()

    return pix.tobytes("png")


__all__ = [
    "CANONICAL_BUNDLE_SLOTS",
    "INVENTORY_ARROW_SCHEMA",
    "PDF_PAGE_OCR_ROUTER_SQL",
    "SEC_LC_SUBJECT_CODES",
    "SUBJECT_ARCHETYPE_RULES",
    "SUBNATION_SUBDIR_MAP",
    "build_coverage_heatmap_svg",
    "build_subject_bundle_matrix",
    "classify_subject_archetype",
    "compute_page_stage0_telemetry",
    "count_celtic_diacritics",
    "find_missing_bundle_slots",
    "inspect_manifest_duckdb",
    "normalize_bundle_slot",
    "pick_representative_pdfs",
    "render_bundle_completeness_svg",
    "render_jev_thumbnail_png",
    "render_pdf_pages_gallery_html",
    "scan_jurisdiction_pdfs",
    "trace_pdf_extraction",
]
