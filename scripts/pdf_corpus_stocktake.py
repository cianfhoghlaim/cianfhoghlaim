#!/usr/bin/env python3
"""Read-only Jurisdiction PDF Corpus Stocktake & Subject Bundle Auditor.

Scans raw PDF directories and live DuckDB manifests/lakehouse tables without
mutating, moving, copying, or deleting any files. Groups PDFs into Subject
Bundles keyed by `(jurisdiction, stage, subject, level, language, year)`,
classifies each subject into pedagogical/extraction archetypes, tracks truthful
processing states (`raw_only`, `classical_ocr_done`, `vlm_pending`, `vlm_done`,
`structured_extracted`), and reports exact missing bundle slots.

Generalized by `jurisdiction` (default: `"ie"` for Republic of Ireland LC/JC;
extensible to `"ni"`, `"eng"`, `"sct"`, `"wls"`, `"im"`, `"je"`, `"gg"`).

Usage:
    uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --format markdown
    uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --subject chemistry --format table
    uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --check-missing --format json
    uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ni --format table
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from notebooks._shared.pdf_observability import (  # noqa: E402
    CANONICAL_BUNDLE_SLOTS,
    SUBNATION_SUBDIR_MAP,
    build_subject_bundle_matrix,
    classify_subject_archetype,
    find_missing_bundle_slots,
    inspect_manifest_duckdb,
    normalize_bundle_slot,
    scan_jurisdiction_pdfs,
)


class DocumentArchetype(StrEnum):
    """Pedagogical & extraction strategy archetypes for VLM / asset-gen routing."""

    WRITTEN_EXAM = "written_exam"
    EXPERIMENT_LAB = "experiment_lab"
    PRACTICAL_PROJECT = "practical_project"
    ORAL_AURAL = "oral_aural"
    PORTFOLIO_ARTWORK = "portfolio_artwork"
    COMPUTATIONAL = "computational"
    GEOSPATIAL_MAPS = "geospatial_maps"


class ProcessingState(StrEnum):
    """Truthful per-PDF processing state derived only from live DuckDB records."""

    RAW_ONLY = "raw_only"
    CLASSICAL_OCR_DONE = "classical_ocr_done"
    VLM_PENDING = "vlm_pending"
    VLM_DONE = "vlm_done"
    STRUCTURED_EXTRACTED = "structured_extracted"


_VLM_KEYWORDS = ("gemma", "vlm", "molmo", "olmocr", "internvl", "dots-ocr", "dots.ocr", "gemini")
_CLASSICAL_KEYWORDS = ("paddleocr", "docling", "unstract", "tesseract", "pymupdf", "offline_local_cache")

_VLM_PRIORITY_SLOTS = frozenset({"exam_paper", "marking_scheme", "experiment_guide", "practical_brief"})
_VLM_PRIORITY_ARCHETYPES = frozenset(
    {
        DocumentArchetype.GEOSPATIAL_MAPS.value,
        DocumentArchetype.EXPERIMENT_LAB.value,
        DocumentArchetype.PORTFOLIO_ARTWORK.value,
        DocumentArchetype.ORAL_AURAL.value,
    }
)


@dataclass
class SubjectBundleReport:
    """Summary of one `(jurisdiction, stage, subject)` group across years/levels."""

    jurisdiction: str
    stage: str
    subject: str
    archetypes: list[str]
    total_files: int
    slot_counts: dict[str, int]
    processing_states: dict[str, int]
    years: list[int]
    levels: list[str]
    languages: list[str]
    core_completeness_pct: float
    missing_slots: list[str] = field(default_factory=list)
    sample_paths: list[str] = field(default_factory=list)


def _default_stedding_root() -> Path:
    for cand in (
        REPO_ROOT.parent / "stedding",
        Path.home() / "dev" / "stedding",
    ):
        if cand.exists():
            return cand
    return REPO_ROOT.parent / "stedding"


def _load_provenance_and_processing_index(
    jurisdiction_dir: Path,
    stedding_root: Path,
    repo_root: Path,
) -> dict[str, Any]:
    """Read-only scan of all live manifests & extraction tables for truthful status tracking."""
    url_by_key: dict[str, str] = {}
    sha_available: set[str] = set()
    processing_by_key: dict[str, str] = {}
    backend_counts: dict[str, int] = {}
    lakehouse_sources: list[dict[str, Any]] = []

    def _upgrade_state(key: str, new_state: str) -> None:
        order = {
            ProcessingState.RAW_ONLY.value: 0,
            ProcessingState.VLM_PENDING.value: 1,
            ProcessingState.CLASSICAL_OCR_DONE.value: 2,
            ProcessingState.VLM_DONE.value: 3,
            ProcessingState.STRUCTURED_EXTRACTED.value: 4,
        }
        cur = processing_by_key.get(key, ProcessingState.RAW_ONLY.value)
        if order.get(new_state, 0) >= order.get(cur, 0):
            processing_by_key[key] = new_state

    # 1. Jurisdiction scrape_manifest.duckdb (provenance URLs + SHA-256)
    scrape_db = jurisdiction_dir / "scrape_manifest.duckdb"
    if scrape_db.exists():
        con = duckdb.connect(str(scrape_db), read_only=True)
        try:
            ce_rows = con.execute(
                "SELECT relative_path, filename, url FROM curriculum_endpoints WHERE is_pdf = 1"
            ).fetchall()
            for rel_p, fn, url in ce_rows:
                if url:
                    if rel_p:
                        url_by_key[str(rel_p)] = str(url)
                    if fn and str(fn) not in url_by_key:
                        url_by_key[str(fn)] = str(url)
            sf_rows = con.execute(
                "SELECT relative_path, filename, sha256, url FROM scrape_files"
            ).fetchall()
            for rel_p, fn, sha, url in sf_rows:
                if sha:
                    if rel_p:
                        sha_available.add(str(rel_p))
                    if fn:
                        sha_available.add(str(fn))
                if url:
                    if rel_p and str(rel_p) not in url_by_key:
                        url_by_key[str(rel_p)] = str(url)
                    if fn and str(fn) not in url_by_key:
                        url_by_key[str(fn)] = str(url)
            lakehouse_sources.append(
                {
                    "path": str(scrape_db),
                    "tables": {"curriculum_endpoints_pdf": len(ce_rows), "scrape_files": len(sf_rows)},
                }
            )
        except Exception as exc:
            lakehouse_sources.append({"path": str(scrape_db), "error": str(exc)})
        finally:
            con.close()

    # 2. stedding/lakehouse/british_isles_corpus_manifest.duckdb (SHA-256 & S3 URIs)
    corpus_db = stedding_root / "lakehouse" / "british_isles_corpus_manifest.duckdb"
    if corpus_db.exists():
        con = duckdb.connect(str(corpus_db), read_only=True)
        try:
            rows = con.execute(
                "SELECT relative_path, filename, sha256_12 FROM corpus_manifest.british_isles_pdfs"
            ).fetchall()
            for rel_p, fn, sha12 in rows:
                if sha12:
                    if rel_p:
                        sha_available.add(str(rel_p))
                    if fn:
                        sha_available.add(str(fn))
            lakehouse_sources.append(
                {"path": str(corpus_db), "tables": {"corpus_manifest.british_isles_pdfs": len(rows)}}
            )
        except Exception as exc:
            lakehouse_sources.append({"path": str(corpus_db), "error": str(exc)})
        finally:
            con.close()

    # 3. stedding/lakehouse/local_lake.duckdb (extracted_documents)
    local_lake_db = stedding_root / "lakehouse" / "local_lake.duckdb"
    if local_lake_db.exists():
        con = duckdb.connect(str(local_lake_db), read_only=True)
        try:
            ext_rows = con.execute(
                "SELECT filename, local_path, converter_used FROM cianfhoghlaim.extracted_documents"
            ).fetchall()
            for fn, lp, conv in ext_rows:
                conv_low = str(conv or "").lower()
                backend_counts[conv_low or "unknown"] = backend_counts.get(conv_low or "unknown", 0) + 1
                state = (
                    ProcessingState.VLM_DONE.value
                    if any(k in conv_low for k in _VLM_KEYWORDS)
                    else ProcessingState.CLASSICAL_OCR_DONE.value
                )
                if fn:
                    _upgrade_state(str(fn), state)
                if lp:
                    _upgrade_state(Path(str(lp)).name, state)
            ie_cnt = int(con.execute("SELECT COUNT(*) FROM cianfhoghlaim.ie_documents").fetchone()[0])
            ni_cnt = int(con.execute("SELECT COUNT(*) FROM cianfhoghlaim.ni_documents").fetchone()[0])
            subj_cnt = int(con.execute("SELECT COUNT(*) FROM education.subjects").fetchone()[0])
            lakehouse_sources.append(
                {
                    "path": str(local_lake_db),
                    "tables": {
                        "cianfhoghlaim.extracted_documents": len(ext_rows),
                        "cianfhoghlaim.ie_documents": ie_cnt,
                        "cianfhoghlaim.ni_documents": ni_cnt,
                        "education.subjects": subj_cnt,
                    },
                }
            )
        except Exception as exc:
            lakehouse_sources.append({"path": str(local_lake_db), "error": str(exc)})
        finally:
            con.close()

    # 4. data/curriculum_unified.duckdb (pdf_extracted_text)
    unified_db = repo_root / "data" / "curriculum_unified.duckdb"
    if unified_db.exists():
        con = duckdb.connect(str(unified_db), read_only=True)
        try:
            rows = con.execute(
                "SELECT document_id, local_path, backend, model_id FROM curriculum.pdf_extracted_text"
            ).fetchall()
            for doc_id, lp, backend, model_id in rows:
                b_low = f"{backend or ''} {model_id or ''}".strip().lower()
                backend_counts[str(backend or "unknown")] = backend_counts.get(str(backend or "unknown"), 0) + 1
                if any(k in b_low for k in _VLM_KEYWORDS):
                    state = ProcessingState.VLM_DONE.value
                elif any(k in b_low for k in _CLASSICAL_KEYWORDS):
                    state = ProcessingState.CLASSICAL_OCR_DONE.value
                else:
                    state = ProcessingState.CLASSICAL_OCR_DONE.value
                if lp:
                    _upgrade_state(Path(str(lp)).name, state)
                if doc_id:
                    _upgrade_state(str(doc_id), state)
            pdf_cnt = int(con.execute("SELECT COUNT(*) FROM curriculum.curriculum_pdfs").fetchone()[0])
            lakehouse_sources.append(
                {
                    "path": str(unified_db),
                    "tables": {
                        "curriculum.curriculum_pdfs": pdf_cnt,
                        "curriculum.pdf_extracted_text": len(rows),
                    },
                }
            )
        except Exception as exc:
            lakehouse_sources.append({"path": str(unified_db), "error": str(exc)})
        finally:
            con.close()

    # 5. data/ni_roi_secondary_lakehouse.duckdb (document_chunks / ni_secondary_documents / roi_corpus_manifest)
    sec_db = repo_root / "data" / "ni_roi_secondary_lakehouse.duckdb"
    if sec_db.exists():
        con = duckdb.connect(str(sec_db), read_only=True)
        try:
            chunk_cnt = int(con.execute("SELECT COUNT(*) FROM cianfhoghlaim.document_chunks").fetchone()[0])
            ni_sec_cnt = int(con.execute("SELECT COUNT(*) FROM cianfhoghlaim.ni_secondary_documents").fetchone()[0])
            roi_man_cnt = int(con.execute("SELECT COUNT(*) FROM cianfhoghlaim.roi_corpus_manifest").fetchone()[0])
            eng_dd_cnt = int(con.execute("SELECT COUNT(*) FROM cianfhoghlaim.english_deep_dive").fetchone()[0])
            lakehouse_sources.append(
                {
                    "path": str(sec_db),
                    "tables": {
                        "cianfhoghlaim.roi_corpus_manifest": roi_man_cnt,
                        "cianfhoghlaim.ni_secondary_documents": ni_sec_cnt,
                        "cianfhoghlaim.document_chunks": chunk_cnt,
                        "cianfhoghlaim.english_deep_dive": eng_dd_cnt,
                    },
                }
            )
        except Exception as exc:
            lakehouse_sources.append({"path": str(sec_db), "error": str(exc)})
        finally:
            con.close()

    # 6. stedding/lakehouse/education_curricula_public.duckdb (converged Zone-A Markdown & Gemma 4 SubjectSpecs)
    curricula_db = stedding_root / "lakehouse" / "education_curricula_public.duckdb"
    if curricula_db.exists():
        con = duckdb.connect(str(curricula_db), read_only=True)
        try:
            ext_rows = con.execute(
                "SELECT filename, local_path, converter_used FROM cianfhoghlaim.extracted_documents_meta"
            ).fetchall()
            for fn, lp, conv in ext_rows:
                conv_low = str(conv or "").lower()
                backend_counts[conv_low or "unknown"] = backend_counts.get(conv_low or "unknown", 0) + 1
                state = (
                    ProcessingState.VLM_DONE.value
                    if any(k in conv_low for k in _VLM_KEYWORDS)
                    else ProcessingState.CLASSICAL_OCR_DONE.value
                )
                if fn:
                    _upgrade_state(str(fn), state)
                if lp:
                    _upgrade_state(Path(str(lp)).name, state)
            spec_rows = con.execute(
                "SELECT source_pdf FROM cianfhoghlaim.subject_specs"
            ).fetchall()
            for (src_pdf,) in spec_rows:
                if src_pdf:
                    _upgrade_state(str(src_pdf), ProcessingState.STRUCTURED_EXTRACTED.value)
            lakehouse_sources.append(
                {
                    "path": str(curricula_db),
                    "tables": {
                        "cianfhoghlaim.extracted_documents_meta": len(ext_rows),
                        "cianfhoghlaim.subject_specs": len(spec_rows),
                    },
                }
            )
        except Exception as exc:
            lakehouse_sources.append({"path": str(curricula_db), "error": str(exc)})
        finally:
            con.close()

    return {
        "url_by_key": url_by_key,
        "sha_available": sha_available,
        "processing_by_key": processing_by_key,
        "backend_counts": backend_counts,
        "lakehouse_sources": lakehouse_sources,
    }


def _match_processing_state(
    filename: str,
    rel_path: str,
    slot: str,
    archetypes: list[str],
    processing_by_key: dict[str, str],
) -> str:
    """Resolve truthful processing state for a single PDF."""
    stem = Path(filename).stem
    for key in (rel_path, filename, stem):
        if key in processing_by_key:
            return processing_by_key[key]
    # Fuzzy stem prefix match for hash-suffixed extracted IDs (e.g. SCSEC14_English_Syllabus_481f9719c50e)
    for k, st in processing_by_key.items():
        if len(stem) >= 12 and (k.startswith(stem) or stem.startswith(k)):
            return st
    if slot in _VLM_PRIORITY_SLOTS or any(a in _VLM_PRIORITY_ARCHETYPES for a in archetypes):
        return ProcessingState.VLM_PENDING.value
    return ProcessingState.RAW_ONLY.value


@dataclass
class JurisdictionCorpusStocktake:
    """Read-only stocktake runner for a single British Isles jurisdiction."""

    jurisdiction: str = "ie"
    downloads_root: Path | None = None
    stedding_root: Path | None = None
    repo_root: Path = REPO_ROOT
    subject_filter: str | None = None
    stage_filter: str | None = None
    peek_headers: bool = False
    check_missing_only: bool = False

    def run(self) -> dict[str, Any]:
        jur = self.jurisdiction.strip().lower()
        stedding = (self.stedding_root or _default_stedding_root()).expanduser()
        dl_root = (self.downloads_root or (stedding / "downloads" / "british_isles")).expanduser()
        sub_dir_name = SUBNATION_SUBDIR_MAP.get(jur, jur)
        jur_dir = dl_root / sub_dir_name if dl_root.name != sub_dir_name else dl_root

        manifest_summary = inspect_manifest_duckdb(jur_dir) if jur == "ie" else {}
        prov_index = _load_provenance_and_processing_index(jur_dir, stedding, self.repo_root)

        inv_table = scan_jurisdiction_pdfs(
            dl_root,
            subnation=jur,
            sample_page_counts=False,
            enrich_opaque_headers=self.peek_headers,
        )
        raw_rows = inv_table.to_pylist()

        enriched_rows: list[dict[str, Any]] = []
        state_totals: dict[str, int] = {s.value: 0 for s in ProcessingState}
        slot_totals: dict[str, int] = {s: 0 for s in CANONICAL_BUNDLE_SLOTS}
        provenance_url_count = 0
        sha_in_manifest_count = 0
        total_bytes = 0
        sample_paths_by_group: dict[tuple[str, str], list[str]] = {}

        subj_f = self.subject_filter.strip().lower() if self.subject_filter else None
        stg_f = self.stage_filter.strip().lower() if self.stage_filter else None

        for r in raw_rows:
            stage = str(r.get("stage") or "other")
            subject = str(r.get("subject") or "general").lower()
            if subj_f and subject != subj_f:
                continue
            if stg_f and stage.lower() != stg_f:
                continue

            fn = str(r.get("filename") or "")
            rel = str(r.get("rel_path") or "")
            slot = normalize_bundle_slot(str(r.get("doc_type") or "other"), filename=fn)
            archetypes = classify_subject_archetype(subject, filename_hints=[fn])
            pstate = _match_processing_state(
                filename=fn,
                rel_path=rel,
                slot=slot,
                archetypes=archetypes,
                processing_by_key=prov_index["processing_by_key"],
            )
            src_url = prov_index["url_by_key"].get(rel) or prov_index["url_by_key"].get(fn)
            has_manifest_sha = rel in prov_index["sha_available"] or fn in prov_index["sha_available"]
            if src_url:
                provenance_url_count += 1
            if has_manifest_sha or bool(r.get("sha256_prefix")):
                sha_in_manifest_count += 1

            total_bytes += int(r.get("size_bytes") or 0)
            state_totals[pstate] = state_totals.get(pstate, 0) + 1
            slot_totals[slot] = slot_totals.get(slot, 0) + 1

            grp_paths = sample_paths_by_group.setdefault((stage, subject), [])
            if len(grp_paths) < 3:
                grp_paths.append(rel)

            enriched = dict(r)
            enriched["bundle_slot"] = slot
            enriched["processing_state"] = pstate
            enriched["source_url"] = src_url or ""
            enriched["has_manifest_sha256"] = has_manifest_sha
            enriched_rows.append(enriched)

        bundle_matrix = build_subject_bundle_matrix(enriched_rows, jurisdiction=jur)
        missing_slots = find_missing_bundle_slots(bundle_matrix)

        missing_by_subj: dict[tuple[str, str], set[str]] = {}
        for gap in missing_slots:
            if gap["scope"] in ("subject", "subject_archetype"):
                missing_by_subj.setdefault((gap["stage"], gap["subject"]), set()).add(gap["missing_slot"])

        subject_reports: list[SubjectBundleReport] = []
        for s in bundle_matrix["subjects"]:
            key = (s["stage"], s["subject"])
            subject_reports.append(
                SubjectBundleReport(
                    jurisdiction=jur,
                    stage=s["stage"],
                    subject=s["subject"],
                    archetypes=list(s["archetypes"]),
                    total_files=int(s["total_files"]),
                    slot_counts=dict(s["slot_counts"]),
                    processing_states=dict(s["processing_states"]),
                    years=list(s["years"]),
                    levels=list(s["levels"]),
                    languages=list(s["languages"]),
                    core_completeness_pct=float(s["core_completeness_pct"]),
                    missing_slots=sorted(missing_by_subj.get(key, set())),
                    sample_paths=sample_paths_by_group.get(key, []),
                )
            )

        # Summarize missing slots by type
        missing_counts_by_scope: dict[str, int] = {}
        for g in missing_slots:
            sc = g["scope"]
            missing_counts_by_scope[sc] = missing_counts_by_scope.get(sc, 0) + 1

        return {
            "jurisdiction": jur,
            "jurisdiction_dir": str(jur_dir),
            "filters": {"subject": subj_f, "stage": stg_f},
            "totals": {
                "pdf_files": len(enriched_rows),
                "total_mb": round(total_bytes / (1024.0 * 1024.0), 2),
                "subject_groups": len(subject_reports),
                "year_level_bundles": bundle_matrix["total_bundles"],
                "with_source_url": provenance_url_count,
                "with_sha256": sha_in_manifest_count,
                "missing_gap_entries": len(missing_slots),
                "missing_by_scope": missing_counts_by_scope,
            },
            "processing_states": state_totals,
            "slot_totals": slot_totals,
            "recorded_extraction_backends": prov_index["backend_counts"],
            "lakehouse_sources": prov_index["lakehouse_sources"],
            "manifest_summary": manifest_summary,
            "subjects": [asdict(sr) for sr in subject_reports],
            "missing_slots": missing_slots,
        }


def format_table(report: dict[str, Any], *, max_subjects: int = 40, check_missing: bool = False) -> str:
    lines: list[str] = []
    t = report["totals"]
    lines.append(
        f"PDF Corpus Stocktake | jurisdiction={report['jurisdiction']} | dir={report['jurisdiction_dir']}"
    )
    lines.append(
        f"Files: {t['pdf_files']:,} ({t['total_mb']:,.1f} MB) | "
        f"Subjects: {t['subject_groups']} | Year-level bundles: {t['year_level_bundles']} | "
        f"URL provenance: {t['with_source_url']:,} | SHA-256: {t['with_sha256']:,}"
    )
    ps = report["processing_states"]
    lines.append(
        "Processing states (truthful, live DBs only): "
        + ", ".join(f"{k}={v:,}" for k, v in ps.items())
    )
    if check_missing:
        lines.append("")
        lines.append(f"Missing bundle slots ({t['missing_gap_entries']} total):")
        lines.append(f"{'SCOPE':<18} {'STAGE':<16} {'SUBJECT':<28} {'YEAR':<6} {'LVL':<6} {'LANG':<9} MISSING")
        lines.append("-" * 112)
        for g in report["missing_slots"][: max(1, max_subjects)]:
            yr = str(g["year"]) if g["year"] is not None else "-"
            lines.append(
                f"{g['scope']:<18} {g['stage']:<16} {g['subject'][:27]:<28} {yr:<6} "
                f"{g['level'][:5]:<6} {g['language'][:8]:<9} {g['missing_slot']}"
            )
        return "\n".join(lines)

    lines.append("")
    header = (
        f"{'STAGE':<16} {'SUBJECT':<26} {'FILES':>6} {'SYL':>4} {'EXM':>4} {'MS':>4} "
        f"{'ER':>3} {'TG':>3} {'SMP':>4} {'COMP%':>6}  {'ARCHETYPES':<34} MISSING"
    )
    lines.append(header)
    lines.append("-" * len(header) + "-" * 16)
    for s in report["subjects"][: max(1, max_subjects)]:
        sc = s["slot_counts"]
        arch = ",".join(s["archetypes"])[:33]
        miss = ",".join(s["missing_slots"]) or "-"
        lines.append(
            f"{s['stage']:<16} {s['subject'][:25]:<26} {s['total_files']:>6} "
            f"{sc.get('syllabus_spec', 0):>4} {sc.get('exam_paper', 0):>4} {sc.get('marking_scheme', 0):>4} "
            f"{sc.get('chief_examiner', 0):>3} {sc.get('teacher_guidelines', 0):>3} {sc.get('sample_deferred', 0):>4} "
            f"{s['core_completeness_pct']:>5.1f}%  {arch:<34} {miss}"
        )
    if len(report["subjects"]) > max_subjects:
        lines.append(f"... ({len(report['subjects']) - max_subjects} more subject groups; use --max-subjects or --format json)")
    return "\n".join(lines)


def format_markdown(report: dict[str, Any], *, max_subjects: int = 35, check_missing: bool = False) -> str:
    t = report["totals"]
    ps = report["processing_states"]
    lines: list[str] = [
        f"# PDF Corpus Stocktake — `{report['jurisdiction']}`",
        "",
        f"- **Directory:** `{report['jurisdiction_dir']}`",
        f"- **Regular PDF files (symlinks excluded):** `{t['pdf_files']:,}` (`{t['total_mb']:,.1f} MB`)",
        f"- **Subject groups:** `{t['subject_groups']}` | **Year/level bundles:** `{t['year_level_bundles']}`",
        f"- **Provenance URL matched:** `{t['with_source_url']:,}` | **SHA-256 available:** `{t['with_sha256']:,}`",
        f"- **Missing bundle gap entries:** `{t['missing_gap_entries']:,}` (`{t['missing_by_scope']}`)",
        "",
        "## Truthful Processing States (Live Lakehouse Records Only)",
        "",
        "| State | PDFs | Meaning |",
        "| :--- | ---: | :--- |",
        f"| `raw_only` | {ps.get('raw_only', 0):,} | On disk, no extraction record yet (lower VLM priority) |",
        f"| `vlm_pending` | {ps.get('vlm_pending', 0):,} | On disk, exam/lab/map/oral priority — awaiting VLM run |",
        f"| `classical_ocr_done` | {ps.get('classical_ocr_done', 0):,} | Matched in `paddleocr` / `local_lake` extraction table |",
        f"| `vlm_done` | {ps.get('vlm_done', 0):,} | Matched with a VLM backend (`gemma`, `molmo`, `olmocr`, etc.) |",
        f"| `structured_extracted` | {ps.get('structured_extracted', 0):,} | Structured Pydantic v2 extraction recorded in DuckLake |",
        "",
    ]

    if report["lakehouse_sources"]:
        lines.extend(["## Live Manifest & Lakehouse Sources Inspected", ""])
        for src in report["lakehouse_sources"]:
            if "error" in src:
                lines.append(f"- `{src['path']}` — **error:** `{src['error']}`")
            else:
                tbl_str = ", ".join(f"`{k}`={v:,}" for k, v in src.get("tables", {}).items())
                lines.append(f"- `{src['path']}`: {tbl_str}")
        lines.append("")

    if check_missing:
        lines.extend(
            [
                "## Missing Bundle Slots",
                "",
                "| Scope | Stage | Subject | Year | Level | Lang | Missing Slot | Reason |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for g in report["missing_slots"][: max(1, max_subjects)]:
            yr = str(g["year"]) if g["year"] is not None else "—"
            lines.append(
                f"| `{g['scope']}` | `{g['stage']}` | `{g['subject']}` | {yr} | `{g['level']}` | `{g['language']}` | `{g['missing_slot']}` | {g['reason']} |"
            )
        return "\n".join(lines)

    lines.extend(
        [
            "## Subject Bundles (Top by File Count)",
            "",
            "| Stage | Subject | Files | Syllabus | Exam | Marking | Examiner | Teacher | Sample | Core % | Archetypes | Missing |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- |",
        ]
    )
    for s in report["subjects"][: max(1, max_subjects)]:
        sc = s["slot_counts"]
        arch = ", ".join(f"`{a}`" for a in s["archetypes"])
        miss = ", ".join(f"`{m}`" for m in s["missing_slots"]) or "—"
        lines.append(
            f"| `{s['stage']}` | `{s['subject']}` | {s['total_files']} | "
            f"{sc.get('syllabus_spec', 0)} | {sc.get('exam_paper', 0)} | {sc.get('marking_scheme', 0)} | "
            f"{sc.get('chief_examiner', 0)} | {sc.get('teacher_guidelines', 0)} | {sc.get('sample_deferred', 0)} | "
            f"{s['core_completeness_pct']:.0f}% | {arch} | {miss} |"
        )
    if len(report["subjects"]) > max_subjects:
        lines.append(
            f"\n_Showing top {max_subjects} of {len(report['subjects'])} subject groups. Pass `--max-subjects` or `--format json` for all._"
        )

    lines.extend(
        [
            "",
            "## Bundle Slot Totals",
            "",
            "| Bundle Slot | PDFs |",
            "| :--- | ---: |",
        ]
    )
    for slot, cnt in report["slot_totals"].items():
        lines.append(f"| `{slot}` | {cnt:,} |")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only British Isles PDF Corpus Stocktake & Subject Bundle Auditor"
    )
    parser.add_argument(
        "--jurisdiction",
        default="ie",
        help="Jurisdiction code (default: ie; supports ni, eng, sct, wls, im, je, gg)",
    )
    parser.add_argument(
        "--format",
        choices=("table", "json", "markdown"),
        default="table",
        help="Output format (default: table)",
    )
    parser.add_argument("--subject", default=None, help="Filter to a single canonical subject slug")
    parser.add_argument("--stage", default=None, help="Filter to a single stage (e.g. LC, JC, SC, a_level, gcse)")
    parser.add_argument("--output", default=None, help="Optional output file path")
    parser.add_argument(
        "--check-missing",
        action="store_true",
        help="Report exact missing bundle slots (e.g. exam papers without marking scheme or syllabus)",
    )
    parser.add_argument(
        "--downloads-root",
        default=None,
        help="Override path to british_isles downloads root",
    )
    parser.add_argument(
        "--peek-headers",
        action="store_true",
        help="Open opaque examinations.ie PDFs with PyMuPDF for extra header classification (slower)",
    )
    parser.add_argument(
        "--max-subjects",
        type=int,
        default=35,
        help="Max subject/gap rows to render in table or markdown output",
    )
    args = parser.parse_args(argv)

    stocktake = JurisdictionCorpusStocktake(
        jurisdiction=args.jurisdiction,
        downloads_root=Path(args.downloads_root) if args.downloads_root else None,
        subject_filter=args.subject,
        stage_filter=args.stage,
        peek_headers=args.peek_headers,
        check_missing_only=args.check_missing,
    )
    report = stocktake.run()

    if args.format == "json":
        rendered = json.dumps(report, indent=2)
    elif args.format == "markdown":
        rendered = format_markdown(report, max_subjects=args.max_subjects, check_missing=args.check_missing)
    else:
        rendered = format_table(report, max_subjects=args.max_subjects, check_missing=args.check_missing)

    if args.output:
        out_path = Path(args.output).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered + "\n", encoding="utf-8")
        print(f"Wrote stocktake report to {out_path}", file=sys.stderr)
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
