"""Zero-Egress Google Docs & Takeout Drive Legal Document Merger (`sruth/ciandlithe`).

Scans `stedding/deep_research/gdrive_exports/` and read-only `stedding/Takeout/Drive/`
for legal-processing `.md`, `.docx`, `.txt`, and `.json` files, deduplicates near-identical
drafts via SHA-256 + normalized text-shingle fingerprinting, maps each document to the
6 priority cases, and persists:
  - `ciandlithe_private.case_gdocs_documents`
  - `ciandlithe_private.case_gdocs_sections`

Strictly local DuckDB writes; zero external cloud API calls.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[3]
DEV_ROOT = REPO_ROOT.parent
DEFAULT_STEDDING_ROOT = Path(os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", str(DEV_ROOT / "stedding")))
DEFAULT_GDRIVE_EXPORTS_DIR = DEFAULT_STEDDING_ROOT / "deep_research" / "gdrive_exports"
DEFAULT_TAKEOUT_DRIVE_DIR = DEFAULT_STEDDING_ROOT / "Takeout" / "Drive"
DEFAULT_PRIVATE_CASES_DB = DEFAULT_STEDDING_ROOT / "dlithe_vault" / "ciandlithe_private_cases.duckdb"

PRIORITY_CASE_MATCHERS: dict[str, tuple[str, ...]] = {
    "qub_equality_act_nipso": ("qub", "queen's", "queens", "nipso", "sendo", "rvh"),
    "uog_dean_of_students_and_mgo": ("nuig", "university of galway", "galway", "qa611", "dean of students", "mgo", "omb-"),
    "bangor_castle_park_medical_redress": (
        "castle park",
        "castle_park",
        "ni healthcare redress",
        "blip-ni-2026-014",
        "s.r. 2004 no. 140",
        "s.r. 2004/140",
        "s.r. 2010/222",
        "nimdta",
        "sppg",
        "mchp",
        "emis",
        "hsc/r1",
        "hs200",
        "reflex epilepsy",
        "nipso",
    ),
    "bangor_13_belfast_road": ("13 belfast road", "belfast_road", "belfast road", "food", "darvo", "accessibility"),
    "bangor_56_dufferin_avenue": ("56 dufferin", "dufferin avenue", "dufferin_avenue", "stalking", "hate crime", "34 dba"),
    "bangor_shared_tenancy_and_council": ("bangor", "ards", "north down", "southwark", "lsani", "belfast_bangor"),
    "belfast_earlscourt_deposit_lockout_psni": ("earlscourt", "bt12", "ni31001306", "tds", "deposit", "eviction", "nihe", "lockout", "psni"),
    "willow_park_case": ("willow park", "willow_park", "domestic", "family abuse", "coercive", "barring", "safety order", "rtb"),
    "eric_employer_breach": ("eric", "crypto", "cryptocurrency", "bitcoin", "ethereum", "wallet", "threat to life", "oitfet"),
}

_SUPPORTED_EXTS = frozenset({".md", ".docx", ".txt", ".json"})
_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$", re.MULTILINE)
_STATUTE_RE = re.compile(
    r"\b(?:DDA\s*1995|Disability Discrimination Act\s*1995|Equal Status Acts?(?:\s*2000-2018)?|"
    r"Domestic Violence Act\s*2018|Rent \(NI\) Order\s*1978|Housing \(NI\) Order\s*1988|"
    r"Private Tenancies \(NI\) Order\s*2006|Private Tenancies Act \(NI\)\s*2022|"
    r"Tenancy Deposit Schemes Regulations \(NI\)\s*2012|Limitation \(NI\) Order\s*1989|"
    r"Protection from Harassment \(NI\) Order\s*1997|Protection from Stalking Act \(NI\)\s*2022|"
    r"Defamation Act \(NI\)\s*2022|Noise Act\s*1996|Clean Neighbourhoods and Environment Act \(NI\)\s*2011|"
    r"Public Services Ombudsman Act \(NI\)\s*2016|Health and Social Care Act \(NI\)\s*2022|"
    r"S\.?R\.?\s*2004(?:\s*No\.?|/)\s*140|S\.?R\.?\s*2004(?:\s*No\.?|/)\s*149|"
    r"S\.?R\.?\s*2008(?:\s*No\.?|/)\s*434|S\.?R\.?\s*2010(?:\s*No\.?|/)\s*376|"
    r"S\.?R\.?\s*2010(?:\s*No\.?|/)\s*222|S\.?R\.?\s*2022(?:\s*No\.?|/)\s*109|"
    r"S\.?R\.?\s*1976(?:\s*No\.?|/)\s*175|S\.?R\.?\s*2016(?:\s*No\.?|/)\s*(?:216|217|221)|"
    r"S\.?R\.?\s*2019(?:\s*No\.?|/)\s*77|S\.?I\.?\s*2006/312|S\.?I\.?\s*2012/1916|"
    r"Human Medicines Regulations\s*2012|Criminal Law Act \(NI\)\s*1967|"
    r"Non-Fatal Offences Against the Person Act\s*1997|DPA\s*2018|Data Protection Act\s*2018|"
    r"UK GDPR|GDPR|QA611)\b",
    re.IGNORECASE,
)


def init_gdocs_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS ciandlithe_private")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_gdocs_documents (
            doc_id VARCHAR PRIMARY KEY,
            source_origin VARCHAR NOT NULL,
            file_name VARCHAR NOT NULL,
            source_path VARCHAR NOT NULL,
            file_ext VARCHAR NOT NULL,
            sha256 VARCHAR NOT NULL,
            shingle_hash VARCHAR NOT NULL,
            is_duplicate_draft BOOLEAN NOT NULL,
            char_count INTEGER NOT NULL,
            matched_case_ids_json VARCHAR NOT NULL,
            statutes_cited_json VARCHAR NOT NULL,
            section_count INTEGER NOT NULL,
            modified_at_utc VARCHAR NOT NULL,
            merged_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_gdocs_sections (
            section_id VARCHAR PRIMARY KEY,
            doc_id VARCHAR NOT NULL,
            section_index INTEGER NOT NULL,
            heading_level INTEGER NOT NULL,
            heading_title VARCHAR NOT NULL,
            char_count INTEGER NOT NULL,
            body_excerpt VARCHAR NOT NULL,
            matched_case_ids_json VARCHAR NOT NULL,
            statutes_cited_json VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_cross_artifact_links (
            link_id VARCHAR PRIMARY KEY,
            source_case_id VARCHAR NOT NULL,
            source_kind VARCHAR NOT NULL,
            source_id VARCHAR NOT NULL,
            target_case_id VARCHAR NOT NULL,
            target_artifact_id VARCHAR NOT NULL,
            link_basis VARCHAR NOT NULL,
            confidence DOUBLE NOT NULL,
            created_at_utc VARCHAR NOT NULL
        )
        """
    )


def _read_doc_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in {".md", ".txt"}:
        return path.read_text(encoding="utf-8", errors="replace")
    if ext == ".json":
        try:
            obj = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            return json.dumps(obj, indent=2, ensure_ascii=False)
        except Exception:
            return path.read_text(encoding="utf-8", errors="replace")
    if ext == ".docx":
        try:
            import docx  # type: ignore[import-untyped]

            d = docx.Document(str(path))
            return "\n".join(p.text for p in d.paragraphs if p.text.strip())
        except Exception:
            return ""
    return ""


def _shingle_fingerprint(text: str) -> str:
    norm = re.sub(r"\s+", " ", (text or "").lower()).strip()
    tokens = norm.split()[:400]
    joined = " ".join(tokens)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:24]


def _match_cases(text: str, file_name: str) -> list[str]:
    hay = f"{file_name}\n{text}".lower()
    matched = [cid for cid, kws in PRIORITY_CASE_MATCHERS.items() if any(kw in hay for kw in kws)]
    return sorted(matched)


def _split_sections(text: str) -> list[tuple[int, str, str]]:
    matches = list(_HEADING_RE.finditer(text or ""))
    if not matches:
        return [(1, "Document Body", (text or "").strip())]
    out: list[tuple[int, str, str]] = []
    for idx, m in enumerate(matches):
        lvl = len(m.group(1))
        title = m.group(2).strip()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        out.append((lvl, title, body))
    return out


def merge_gdocs_legal_documents(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    gdrive_dir: Path = DEFAULT_GDRIVE_EXPORTS_DIR,
    takeout_drive_dir: Path = DEFAULT_TAKEOUT_DRIVE_DIR,
    max_takeout_files: int = 120,
) -> dict[str, Any]:
    """Scan, deduplicate, map, and merge Google Docs / Takeout legal documents into DuckDB."""
    con = duckdb.connect(str(db_path))
    init_gdocs_schema(con)
    now_iso = datetime.now(UTC).isoformat()

    candidates: list[tuple[str, Path]] = []
    if gdrive_dir.is_dir():
        for p in sorted(gdrive_dir.rglob("*")):
            if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in _SUPPORTED_EXTS:
                candidates.append(("gdrive_exports", p))
    if takeout_drive_dir.is_dir():
        added = 0
        for p in sorted(takeout_drive_dir.rglob("*")):
            if added >= max_takeout_files:
                break
            if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in _SUPPORTED_EXTS:
                candidates.append(("takeout_drive", p))
                added += 1

    seen_shingles: set[str] = set()
    docs_merged = 0
    dup_drafts = 0
    sections_merged = 0
    case_link_counts: dict[str, int] = {cid: 0 for cid in PRIORITY_CASE_MATCHERS}

    try:
        for origin, path in candidates:
            text = _read_doc_text(path)
            if not text.strip():
                continue
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            shingle = _shingle_fingerprint(text)
            is_dup = shingle in seen_shingles
            if is_dup:
                dup_drafts += 1
            else:
                seen_shingles.add(shingle)

            matched_cases = _match_cases(text, path.name)
            # Only ingest Takeout/Drive docs if they match at least one priority case
            if origin == "takeout_drive" and not matched_cases:
                continue
            for cid in matched_cases:
                case_link_counts[cid] += 1

            statutes = sorted({m.group(0) for m in _STATUTE_RE.finditer(text)})
            sections = _split_sections(text)
            doc_id = f"gdoc_{hashlib.sha256(str(path).encode('utf-8')).hexdigest()[:14]}"
            mtime_iso = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC).isoformat()

            con.execute(
                """
                INSERT OR REPLACE INTO ciandlithe_private.case_gdocs_documents
                (doc_id, source_origin, file_name, source_path, file_ext, sha256,
                 shingle_hash, is_duplicate_draft, char_count, matched_case_ids_json,
                 statutes_cited_json, section_count, modified_at_utc, merged_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    doc_id,
                    origin,
                    path.name,
                    str(path),
                    path.suffix.lower(),
                    sha,
                    shingle,
                    bool(is_dup),
                    len(text),
                    json.dumps(matched_cases),
                    json.dumps(statutes),
                    len(sections),
                    mtime_iso,
                    now_iso,
                ],
            )
            docs_merged += 1

            for idx, (lvl, title, body) in enumerate(sections[:60]):
                sec_id = f"{doc_id}::s{idx:03d}"
                sec_cases = _match_cases(f"{title}\n{body}", path.name) or matched_cases
                sec_stats = sorted({m.group(0) for m in _STATUTE_RE.finditer(f"{title}\n{body}")})
                con.execute(
                    """
                    INSERT OR REPLACE INTO ciandlithe_private.case_gdocs_sections
                    (section_id, doc_id, section_index, heading_level, heading_title,
                     char_count, body_excerpt, matched_case_ids_json, statutes_cited_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        sec_id,
                        doc_id,
                        idx,
                        int(lvl),
                        title[:160],
                        len(body),
                        body[:1200],
                        json.dumps(sec_cases),
                        json.dumps(sec_stats),
                    ],
                )
                sections_merged += 1

        # Cross-link merged GDocs directly against vault artifacts by case_id match
        cross_links_created = 0
        has_artifacts = con.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema='ciandlithe_private' AND table_name='case_evidence_artifacts'"
        ).fetchone()
        if has_artifacts and has_artifacts[0] > 0:
            art_rows = con.execute(
                "SELECT artifact_id, case_id, file_name FROM ciandlithe_private.case_evidence_artifacts"
            ).fetchall()
            gdoc_rows = con.execute(
                "SELECT doc_id, file_name, matched_case_ids_json FROM ciandlithe_private.case_gdocs_documents"
            ).fetchall()
            for gdoc_id, gdoc_name, matched_json in gdoc_rows:
                try:
                    gdoc_cases = json.loads(matched_json)
                except json.JSONDecodeError:
                    gdoc_cases = []
                gname_low = gdoc_name.lower()
                for art_id, art_cid, art_fname in art_rows:
                    if art_cid not in gdoc_cases:
                        continue
                    basis = "case_id_statute_match"
                    conf = 0.72
                    stem_tok = Path(art_fname).stem.lower().replace("_", " ").replace("-", " ")
                    if len(stem_tok) >= 6 and stem_tok in gname_low.replace("_", " ").replace("-", " "):
                        basis = "direct_filename_mention"
                        conf = 0.95
                    lid = f"xlink_{hashlib.sha256(f'{gdoc_id}|{art_id}'.encode('utf-8')).hexdigest()[:16]}"
                    con.execute(
                        """
                        INSERT OR REPLACE INTO ciandlithe_private.case_cross_artifact_links
                        (link_id, source_case_id, source_kind, source_id, target_case_id,
                         target_artifact_id, link_basis, confidence, created_at_utc)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        [lid, art_cid, "gdoc_document", gdoc_id, art_cid, art_id, basis, conf, now_iso],
                    )
                    cross_links_created += 1

        return {
            "ok": True,
            "candidates_scanned": len(candidates),
            "documents_merged": docs_merged,
            "duplicate_drafts_flagged": dup_drafts,
            "sections_merged": sections_merged,
            "cross_artifact_links": cross_links_created,
            "case_link_counts": case_link_counts,
            "clearance_zone": "PRIVATE_VAULT",
            "zero_cloud_calls": True,
        }
    finally:
        con.close()


__all__ = [
    "PRIORITY_CASE_MATCHERS",
    "init_gdocs_schema",
    "merge_gdocs_legal_documents",
]
