"""Unified Zero-Egress Private Vault Pipeline CLI (`sruth/ciandlithe`).

Orchestrates the local `PRIVATE_VAULT` pipeline end-to-end across:
  - Stage `intake`:          Custody ledger, SHA-256 dedup & stale reconciliation (`private_case_engine.py`)
  - Stage `emails`:          HTML/EML/MBOX correspondence parsing (`dlt_sources/local/email_correspondence.py`)
  - Stage `ocr`:             PDF & image multimodal span extraction (`multimodal_extractor.py`)
  - Stage `asr`:             Local audio/video ASR & diarization (`meaisinfhoghlaim/speech/local_vault_asr.py`)
  - Stage `label`:           Zero-egress Tier-3 Pydantic v2 exhibit labeling (`vault_labeler.py`)
  - Stage `export-order24`:  NI RCJ 1980 Order 24 bundle exporter (`bundle_exporters.py`)
  - Stage `export-criminal`: One-way sealed criminal-referral pack exporter (`bundle_exporters.py`)

Hard Security & Privacy Invariants:
  1. Enforces `enforce_private_vault_destination_firewall()` (loaded via `importlib` from
     `sruth/ciandlithe/dlt_sources/common/named_destinations.py` to avoid `REPO_ROOT` vs
     `CIANDLITHE_ROOT` `dlt_sources` namespace collisions).
  2. Strips cloud credential environment variables (`MOTHERDUCK_TOKEN`,
     `PLANETSCALE_DATABASE_URL`, `CLOUDFLARE_API_TOKEN`) before executing any stage.
  3. `--dry-run` returns a structured JSON summary without modifying any database,
     creating output directories, writing files, or calling any network service.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
from collections.abc import Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

CIANDLITHE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _load_named_destinations_firewall() -> Any:
    """Load `sruth/ciandlithe/dlt_sources/common/named_destinations.py` safely via importlib."""
    target = CIANDLITHE_ROOT / "dlt_sources" / "common" / "named_destinations.py"
    spec = importlib.util.spec_from_file_location("ciandlithe_named_destinations", target)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load named_destinations firewall module from {target}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_FIREWALL_MOD = _load_named_destinations_firewall()
enforce_private_vault_destination_firewall = _FIREWALL_MOD.enforce_private_vault_destination_firewall
ZeroEgressViolationError = _FIREWALL_MOD.ZeroEgressViolationError

from dlt_sources.local.email_correspondence import (  # noqa: E402
    parse_email_date_to_iso,
    parse_eml_file,
    parse_html_email_capture,
    parse_mbox_file,
)
from meaisinfhoghlaim.speech.local_vault_asr import (  # noqa: E402
    SUPPORTED_AUDIO_VIDEO_EXTS,
    segments_to_multimodal_spans,
    transcribe_vault_media,
)
from sruth.ciandlithe.case_studies.bundle_exporters import (  # noqa: E402
    export_ni_order24_bundle,
    export_sealed_criminal_referral_pack,
)
from sruth.ciandlithe.case_studies.case_statistical_planner import (  # noqa: E402
    compute_case_statistical_estimates,
)
from sruth.ciandlithe.case_studies.ciandlithe_duck_triad import (  # noqa: E402
    run_private_self_healing_flight,
)
from sruth.ciandlithe.case_studies.crypto_threat_preservation import (  # noqa: E402
    extract_crypto_threat_iocs,
)
from sruth.ciandlithe.case_studies.email_iso_backfill import (  # noqa: E402
    backfill_email_iso_dates,
)
from sruth.ciandlithe.case_studies.gdocs_legal_merger import (  # noqa: E402
    merge_gdocs_legal_documents,
)
from sruth.ciandlithe.case_studies.priority6_representation_builder import (  # noqa: E402
    build_priority6_representation_packs,
)
from sruth.ciandlithe.case_studies.bangor_clinical_forensics import (  # noqa: E402
    run_bangor_clinical_forensics,
)
from sruth.ciandlithe.case_studies.av_forensic_prober import (  # noqa: E402
    probe_vault_av_exhibits,
)
from sruth.ciandlithe.case_studies.bangor_cluster_pipeline import (  # noqa: E402
    build_bangor_cluster_representation_packs,
)
from sruth.ciandlithe.case_studies.five_domain_dossier_builder import (  # noqa: E402
    build_five_domain_master_dossiers,
)
from sruth.ciandlithe.case_studies.five_domain_forensics_engine import (  # noqa: E402
    run_five_domain_forensics,
)
from sruth.ciandlithe.case_studies.messaging_chat_parser import (  # noqa: E402
    parse_messaging_exports,
)
from sruth.ciandlithe.case_studies.email_evidence_loop import (  # noqa: E402
    run_email_evidence_discovery_loop,
)
from sruth.ciandlithe.case_studies.evidence_nlp_lexicon import (  # noqa: E402
    build_case_search_lexicon,
)
from sruth.ciandlithe.case_studies.multimodal_extractor import (  # noqa: E402
    SUPPORTED_IMAGE_EXTS,
    extract_docx_multimodal_spans,
    extract_image_multimodal_spans,
    extract_pdf_local_fast_spans,
    extract_pdf_multimodal_spans,
    extract_structured_file_spans,
    extract_text_note_multimodal_spans,
)
from sruth.ciandlithe.case_studies.private_case_engine import (  # noqa: E402
    DEFAULT_DLITHE_VAULT_ROOT,
    DEFAULT_PRIVATE_CASES_DB,
    PRUNED_DIR_NAMES,
    _init_schema,
    hydrate_private_case_studies,
    upsert_multimodal_spans,
)
from sruth.ciandlithe.case_studies.vault_labeler import (  # noqa: E402
    STRUCTURED_VAULT_CLIENT_NAME,
    label_vault_exhibits_batch,
)

STAGES: tuple[str, ...] = (
    "intake",
    "email-sync",
    "emails",
    "ocr",
    "asr",
    "extract-lexicon",
    "discover-emails",
    "case-stats",
    "self-heal",
    "ig-export-plan",
    "ig-sync",
    "merge-gdocs",
    "backfill-email-iso",
    "extract-crypto-iocs",
    "build-priority6-packs",
    "sync-gdoc",
    "bangor-forensics",
    "mchp-lint",
    "build-bangor-packs",
    "extract-docs",
    "extract-pdfs-local",
    "probe-av",
    "parse-chats",
    "domain-forensics",
    "build-domain-dossiers",
    "label",
    "export-order24",
    "export-criminal",
)
EMAIL_CAPTURE_EXTS: frozenset[str] = frozenset({".html", ".eml", ".mbox"})
PDF_EXTS: frozenset[str] = frozenset({".pdf"})
_SKIP_DIRS: frozenset[str] = PRUNED_DIR_NAMES | frozenset({"website_backup_showing_allowed_applicants", "case_pipeline"})


def _scan_vault_files(vault_root: Path) -> list[Path]:
    """Read-only filesystem scan under `vault_root` pruning dev/legacy dirs."""
    if not vault_root.is_dir():
        return []
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(vault_root):
        dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DIRS)
        cur = Path(dirpath)
        for fname in sorted(filenames):
            if fname.startswith("."):
                continue
            found.append(cur / fname)
    return found


def _apply_limit(items: list[Any], limit: int | None) -> list[Any]:
    if limit is None or limit < 0:
        return items
    return items[:limit]


def _compute_sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _fetch_artifact_rows(
    con: Any,
    *,
    case_id: str | None = None,
    exts: frozenset[str] | None = None,
) -> list[tuple[str, str, str, str, str]]:
    """Return `(artifact_id, case_id, sub_folder, source_path, sha256)` rows from DuckDB."""
    where: list[str] = []
    params: list[Any] = []
    if case_id:
        where.append("case_id = ?")
        params.append(case_id)
    if exts:
        placeholders = ", ".join("?" for _ in exts)
        where.append(f"lower(file_ext) IN ({placeholders})")
        params.extend(sorted(exts))
    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    rows = con.execute(
        f"""
        SELECT artifact_id, case_id, sub_folder, source_path, sha256
        FROM ciandlithe_private.case_evidence_artifacts
        {where_sql}
        ORDER BY case_id, sub_folder, source_path
        """,
        params,
    ).fetchall()
    return [(str(r[0]), str(r[1]), str(r[2]), str(r[3]), str(r[4])) for r in rows]


def _resolve_case_ids(con: Any | None, requested_case_id: str | None) -> list[str]:
    if requested_case_id:
        return [requested_case_id]
    if con is None:
        return []
    try:
        rows = con.execute(
            "SELECT case_id FROM ciandlithe_private.case_studies_catalog ORDER BY case_id"
        ).fetchall()
        return [str(r[0]) for r in rows]
    except Exception:
        return []


def _run_intake(
    *,
    vault_root: Path,
    db_path: Path,
    dry_run: bool,
    scanned_files: list[Path],
) -> dict[str, Any]:
    if dry_run:
        return {
            "stage": "intake",
            "status": "dry_run",
            "vault_root_exists": vault_root.is_dir(),
            "candidate_files": len(scanned_files),
            "db_path": str(db_path),
            "db_exists": db_path.is_file(),
            "would_modify_db": False,
        }
    return {
        "stage": "intake",
        "status": "ok",
        **hydrate_private_case_studies(vault_root=vault_root, db_path=db_path),
    }


def _run_emails(
    *,
    vault_root: Path,
    db_path: Path,
    case_id: str | None,
    limit: int | None,
    dry_run: bool,
    scanned_files: list[Path],
) -> dict[str, Any]:
    if dry_run:
        candidates = [p for p in scanned_files if p.suffix.lower() in EMAIL_CAPTURE_EXTS]
        selected = _apply_limit(candidates, limit)
        return {
            "stage": "emails",
            "status": "dry_run",
            "candidate_email_files": len(candidates),
            "selected_email_files": len(selected),
            "html_count": sum(1 for p in selected if p.suffix.lower() == ".html"),
            "eml_count": sum(1 for p in selected if p.suffix.lower() == ".eml"),
            "mbox_count": sum(1 for p in selected if p.suffix.lower() == ".mbox"),
            "sample_files": [p.name for p in selected[:10]],
        }

    import duckdb

    if not db_path.is_file():
        return {"stage": "emails", "status": "skipped_no_db", "turns_upserted": 0}

    con = duckdb.connect(str(db_path))
    try:
        _init_schema(con)
        rows = _apply_limit(
            _fetch_artifact_rows(con, case_id=case_id, exts=EMAIL_CAPTURE_EXTS),
            limit,
        )
        files_parsed = 0
        turns_upserted = 0
        for artifact_id, row_case_id, sub_folder, source_path, _sha in rows:
            path = Path(source_path)
            if not path.is_file():
                continue
            ext = path.suffix.lower()
            if ext == ".html":
                turns = parse_html_email_capture(path, default_source_path=str(path))
            elif ext == ".eml":
                turns = parse_eml_file(path)
            elif ext == ".mbox":
                turns = parse_mbox_file(path, limit=200)
            else:
                continue
            files_parsed += 1
            for t in turns:
                sent_iso = t.sent_at_iso or parse_email_date_to_iso(t.sent_at_raw)
                con.execute(
                    """
                    INSERT OR REPLACE INTO ciandlithe_private.case_email_chronology
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        f"{row_case_id}::{t.turn_id}",
                        row_case_id,
                        artifact_id,
                        sub_folder,
                        t.source_path,
                        t.source_file_name,
                        t.source_format,
                        int(t.turn_index),
                        t.thread_subject_norm,
                        t.raw_subject,
                        t.sender,
                        t.sender_domain,
                        json.dumps(t.recipients),
                        t.sent_at_raw,
                        sent_iso,
                        t.body_excerpt,
                        int(t.full_body_chars),
                        json.dumps(t.case_references),
                        json.dumps(t.procedural_tags),
                        bool(t.is_institutional),
                    ],
                )
                turns_upserted += 1
        return {
            "stage": "emails",
            "status": "ok",
            "files_considered": len(rows),
            "files_parsed": files_parsed,
            "turns_upserted": turns_upserted,
        }
    finally:
        con.close()


def _run_ocr(
    *,
    db_path: Path,
    case_id: str | None,
    limit: int | None,
    max_pdfs: int | None,
    dry_run: bool,
    scanned_files: list[Path],
) -> dict[str, Any]:
    if dry_run:
        pdfs = [p for p in scanned_files if p.suffix.lower() in PDF_EXTS]
        images = [p for p in scanned_files if p.suffix.lower() in SUPPORTED_IMAGE_EXTS]
        selected_pdfs = _apply_limit(pdfs, max_pdfs)
        selected_combined = _apply_limit([*selected_pdfs, *images], limit)
        return {
            "stage": "ocr",
            "status": "dry_run",
            "candidate_pdfs": len(pdfs),
            "selected_pdfs": len(selected_pdfs),
            "candidate_images": len(images),
            "selected_total": len(selected_combined),
        }

    import duckdb

    if not db_path.is_file():
        return {"stage": "ocr", "status": "skipped_no_db", "spans_upserted": 0}

    con = duckdb.connect(str(db_path))
    try:
        _init_schema(con)
        pdf_rows = _apply_limit(
            _fetch_artifact_rows(con, case_id=case_id, exts=PDF_EXTS),
            max_pdfs,
        )
        img_rows = _fetch_artifact_rows(con, case_id=case_id, exts=SUPPORTED_IMAGE_EXTS)
        rows = _apply_limit([*pdf_rows, *img_rows], limit)

        pdfs_processed = 0
        images_processed = 0
        spans_upserted = 0
        for artifact_id, row_case_id, _sub_folder, source_path, sha in rows:
            path = Path(source_path)
            if not path.is_file():
                continue
            resolved_sha = sha or _compute_sha256_file(path)
            ext = path.suffix.lower()
            if ext in PDF_EXTS:
                spans = extract_pdf_multimodal_spans(path, artifact_id, row_case_id, resolved_sha)
                pdfs_processed += 1
            elif ext in SUPPORTED_IMAGE_EXTS:
                spans = extract_image_multimodal_spans(path, artifact_id, row_case_id, resolved_sha)
                images_processed += 1
            else:
                continue
            spans_upserted += upsert_multimodal_spans(con, spans)

        return {
            "stage": "ocr",
            "status": "ok",
            "pdfs_processed": pdfs_processed,
            "images_processed": images_processed,
            "spans_upserted": spans_upserted,
        }
    finally:
        con.close()


def _run_asr(
    *,
    db_path: Path,
    case_id: str | None,
    limit: int | None,
    no_diarization: bool,
    dry_run: bool,
    scanned_files: list[Path],
) -> dict[str, Any]:
    enable_diarization = not no_diarization
    if dry_run:
        media = [p for p in scanned_files if p.suffix.lower() in SUPPORTED_AUDIO_VIDEO_EXTS]
        selected = _apply_limit(media, limit)
        return {
            "stage": "asr",
            "status": "dry_run",
            "candidate_media_files": len(media),
            "selected_media_files": len(selected),
            "diarization_enabled": enable_diarization,
            "sample_files": [p.name for p in selected[:10]],
        }

    import duckdb

    if not db_path.is_file():
        return {"stage": "asr", "status": "skipped_no_db", "spans_upserted": 0}

    con = duckdb.connect(str(db_path))
    try:
        _init_schema(con)
        rows = _apply_limit(
            _fetch_artifact_rows(con, case_id=case_id, exts=SUPPORTED_AUDIO_VIDEO_EXTS),
            limit,
        )
        media_processed = 0
        offline_deferred = 0
        spans_upserted = 0
        for artifact_id, row_case_id, _sub_folder, source_path, sha in rows:
            path = Path(source_path)
            if not path.is_file():
                continue
            res = transcribe_vault_media(
                path,
                sha256=sha,
                enable_diarization=enable_diarization,
            )
            media_processed += 1
            if res.backend_status == "offline_deferred":
                offline_deferred += 1
            spans = segments_to_multimodal_spans(res, artifact_id=artifact_id, case_id=row_case_id)
            spans_upserted += upsert_multimodal_spans(con, spans)

        return {
            "stage": "asr",
            "status": "ok",
            "media_processed": media_processed,
            "offline_deferred": offline_deferred,
            "diarization_enabled": enable_diarization,
            "spans_upserted": spans_upserted,
        }
    finally:
        con.close()


def _run_label(
    *,
    db_path: Path,
    case_id: str | None,
    limit: int | None,
    dry_run: bool,
    scanned_files: list[Path],
) -> dict[str, Any]:
    if dry_run:
        return {
            "stage": "label",
            "status": "dry_run",
            "client_name": STRUCTURED_VAULT_CLIENT_NAME,
            "zero_egress": True,
            "candidate_files": len(_apply_limit(scanned_files, limit)),
            "case_id_filter": case_id,
            "would_modify_db": False,
        }

    import duckdb

    if not db_path.is_file():
        return {"stage": "label", "status": "skipped_no_db", "total": 0}

    con = duckdb.connect(str(db_path))
    try:
        _init_schema(con)
        rows = _apply_limit(
            _fetch_artifact_rows(con, case_id=case_id),
            limit,
        )
        exhibits: list[dict[str, Any]] = []
        for artifact_id, row_case_id, sub_folder, source_path, sha in rows:
            span_rows = con.execute(
                """
                SELECT text_content
                FROM ciandlithe_private.case_multimodal_spans
                WHERE artifact_id = ?
                ORDER BY COALESCE(page_number, 0), COALESCE(start_ms, 0), span_id
                LIMIT 50
                """,
                [artifact_id],
            ).fetchall()
            joined_text = "\n".join(str(sr[0] or "") for sr in span_rows if sr[0]).strip()
            exhibits.append(
                {
                    "artifact_id": artifact_id,
                    "case_id": row_case_id,
                    "sub_folder": sub_folder,
                    "file_name": Path(source_path).name,
                    "sha256": sha,
                    "extracted_spans_text": joined_text,
                    "metadata_json": json.dumps({"sub_folder": sub_folder, "file_name": Path(source_path).name}),
                }
            )
        summary = label_vault_exhibits_batch(con, exhibits, write_to_db=True)
        summary.pop("results", None)
        return {
            "stage": "label",
            "status": "ok",
            **summary,
        }
    finally:
        con.close()


def _run_export(
    *,
    export_kind: str,
    db_path: Path,
    case_id: str | None,
    out_dir: Path,
    dry_run: bool,
) -> dict[str, Any]:
    bundle_subdir = "order24" if export_kind == "export-order24" else "criminal_referral"
    if dry_run:
        target_label = str(out_dir / bundle_subdir / (case_id or "<each_case_id>"))
        return {
            "stage": export_kind,
            "status": "dry_run",
            "case_id_filter": case_id,
            "planned_out_dir": target_label,
            "auto_submitted": False,
            "analyst_review_required": True,
            "would_write_files": False,
        }

    import duckdb

    if not db_path.is_file():
        return {"stage": export_kind, "status": "skipped_no_db", "receipts": []}

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        case_ids = _resolve_case_ids(con, case_id)
        receipts: list[dict[str, Any]] = []
        for cid in case_ids:
            target_dir = out_dir / bundle_subdir / cid
            if export_kind == "export-order24":
                receipt = export_ni_order24_bundle(con, cid, target_dir)
            else:
                receipt = export_sealed_criminal_referral_pack(con, cid, target_dir)
            receipts.append(asdict(receipt))
        return {
            "stage": export_kind,
            "status": "ok",
            "cases_exported": len(receipts),
            "receipts": receipts,
        }
    finally:
        con.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vault_cli",
        description="Unified Zero-Egress Private Vault Pipeline CLI (sruth/ciandlithe).",
    )
    parser.add_argument(
        "--stage",
        choices=("all", *STAGES),
        default="all",
        help="Pipeline stage to execute (default: all).",
    )
    parser.add_argument(
        "--vault-root",
        type=Path,
        default=DEFAULT_DLITHE_VAULT_ROOT,
        help="Root directory of the local PRIVATE_VAULT evidence tree.",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_PRIVATE_CASES_DB,
        help="Path to the local DuckDB vault database.",
    )
    parser.add_argument(
        "--case-id",
        default=None,
        help="Optional case_id filter (default: all cases).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Output directory for exported bundles (default: <db-dir>/bundles).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Return a structured JSON plan without modifying any DB, writing files, or calling network services.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional maximum number of items to process per stage.",
    )
    parser.add_argument(
        "--max-pdfs",
        type=int,
        default=None,
        help="Optional maximum number of PDFs to process in the OCR stage.",
    )
    parser.add_argument(
        "--no-diarization",
        action="store_true",
        help="Disable speaker diarization during the local ASR stage.",
    )
    parser.add_argument(
        "--gdoc-url",
        action="append",
        default=None,
        help="Google Doc URL or ID to export via gdrive-cli in --stage sync-gdoc (repeatable).",
    )
    parser.add_argument(
        "--draft-file",
        type=Path,
        default=None,
        help="Path to outbound Compartment B draft file for --stage mchp-lint.",
    )
    parser.add_argument(
        "--forum",
        default="FORUM_PRACTICE_MCHP_STAGE1_2",
        help="Target forum for --stage mchp-lint.",
    )
    return parser


def run_pipeline(args: argparse.Namespace) -> dict[str, Any]:
    """Execute the requested pipeline stage(s) with zero-egress firewall enforcement."""
    fw_receipt = enforce_private_vault_destination_firewall(str(args.db_path), strip_env=True)
    vault_root: Path = Path(args.vault_root)
    db_path: Path = Path(args.db_path)
    out_dir: Path = Path(args.out_dir) if args.out_dir is not None else (db_path.parent / "bundles")
    selected_stages = STAGES if args.stage == "all" else (args.stage,)

    scanned_files = _scan_vault_files(vault_root) if args.dry_run else []
    stage_results: dict[str, dict[str, Any]] = {}

    for stage in selected_stages:
        if stage == "intake":
            stage_results[stage] = _run_intake(
                vault_root=vault_root,
                db_path=db_path,
                dry_run=args.dry_run,
                scanned_files=scanned_files,
            )
        elif stage == "email-sync":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "email-sync",
                    "status": "dry_run",
                    "exports_root": str(vault_root / "email_exports"),
                    "exports_root_exists": (vault_root / "email_exports").is_dir(),
                    "would_modify_db": False,
                }
            else:
                from sruth.ciandlithe.dlt_sources.ciandlithe.email.vault_email_accounts_source import (
                    run_vault_email_pipeline,
                )

                stage_results[stage] = {
                    "stage": "email-sync",
                    **run_vault_email_pipeline(
                        db_path=db_path,
                        exports_root=vault_root / "email_exports",
                        attachments_dir=vault_root / "email_attachments",
                    ),
                }
        elif stage == "extract-lexicon":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "extract-lexicon",
                    "status": "dry_run",
                    "db_path": str(db_path),
                    "case_id": args.case_id,
                    "would_modify_db": False,
                }
            else:
                stage_results[stage] = {
                    "stage": "extract-lexicon",
                    **build_case_search_lexicon(db_path, case_id=args.case_id),
                }
        elif stage == "discover-emails":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "discover-emails",
                    "status": "dry_run",
                    "db_path": str(db_path),
                    "case_id": args.case_id,
                    "max_passes": 3,
                    "would_modify_db": False,
                }
            else:
                stage_results[stage] = {
                    "stage": "discover-emails",
                    **run_email_evidence_discovery_loop(db_path, case_id=args.case_id, max_passes=3),
                }
        elif stage == "case-stats":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "case-stats",
                    "status": "dry_run",
                    "db_path": str(db_path),
                    "case_id": args.case_id,
                    "would_modify_db": False,
                }
            else:
                stage_results[stage] = {
                    "stage": "case-stats",
                    **compute_case_statistical_estimates(db_path, case_id=args.case_id),
                }
        elif stage == "self-heal":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "self-heal",
                    "status": "dry_run",
                    "db_path": str(db_path),
                    "checks_planned": 12,
                    "would_modify_db": False,
                }
            else:
                stage_results[stage] = {
                    "stage": "self-heal",
                    **run_private_self_healing_flight(db_path, heal=True, export_private_snapshots=True),
                }
        elif stage == "ig-export-plan":
            from sruth.ciandlithe.dlt_sources.ciandlithe.instagram.instagram_browser_exporter import (
                build_instagram_export_plan,
                scan_downloads_for_instagram_zips,
            )

            stage_results[stage] = {
                "stage": "ig-export-plan",
                **build_instagram_export_plan(exports_root=vault_root / "instagram_exports"),
                "downloads_zips_found": scan_downloads_for_instagram_zips(),
            }
        elif stage == "ig-sync":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "ig-sync",
                    "status": "dry_run",
                    "media_dir": str(vault_root / "instagram_output"),
                    "exports_root": str(vault_root / "instagram_exports"),
                    "would_modify_db": False,
                }
            else:
                from sruth.ciandlithe.dlt_sources.ciandlithe.instagram.vault_instagram_export_source import (
                    run_vault_instagram_pipeline,
                )

                stage_results[stage] = {
                    "stage": "ig-sync",
                    **run_vault_instagram_pipeline(
                        db_path=db_path,
                        media_dir=vault_root / "instagram_output",
                        exports_root=vault_root / "instagram_exports",
                    ),
                }
        elif stage == "merge-gdocs":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "merge-gdocs",
                    "status": "dry_run",
                    "db_path": str(db_path),
                    "would_modify_db": False,
                }
            else:
                stage_results[stage] = {
                    "stage": "merge-gdocs",
                    **merge_gdocs_legal_documents(db_path=db_path),
                }
        elif stage == "sync-gdoc":
            doc_urls = list(args.gdoc_url or ["1-NZ8PLdUXeZ3FgMrmrAWK6iKIl2IeQYd6SY4OKEULSg"])
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "sync-gdoc",
                    "status": "dry_run",
                    "doc_urls": doc_urls,
                    "would_modify_db": False,
                }
            else:
                from scripts.deep_research.gdrive_sync import sync_gdrive_deep_research

                gdoc_out_dir = vault_root.parent / "deep_research" / "gdrive_exports"
                sync_res = sync_gdrive_deep_research(
                    output_dir=gdoc_out_dir,
                    doc_urls=doc_urls,
                    export_format="md",
                    force=True,
                )
                stage_results[stage] = {"stage": "sync-gdoc", **sync_res.to_dict()}
        elif stage == "bangor-forensics":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "bangor-forensics",
                    "status": "dry_run",
                    "spec_id": "BLIP-NI-2026-014",
                    "would_modify_db": False,
                }
            else:
                stage_results[stage] = {
                    "stage": "bangor-forensics",
                    **run_bangor_clinical_forensics(db_path=db_path),
                }
        elif stage == "mchp-lint":
            from sruth.ciandlithe.agents.verifiers.mchp_lexical_firewall import deterministic_mchp_lint

            if args.draft_file and Path(args.draft_file).is_file():
                draft_text = Path(args.draft_file).read_text(encoding="utf-8", errors="replace")
            else:
                draft_text = ""
            hits = deterministic_mchp_lint(draft_text, str(args.forum))
            stage_results[stage] = {
                "stage": "mchp-lint",
                "forum": str(args.forum),
                "safe_to_dispatch": len(hits) == 0,
                "forbidden_tokens": hits,
            }
        elif stage == "build-bangor-packs":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "build-bangor-packs",
                    "status": "dry_run",
                    "umbrella_group": "bangor_ni_umbrella",
                    "would_modify_db": False,
                }
            else:
                stage_results[stage] = {
                    "stage": "build-bangor-packs",
                    **build_bangor_cluster_representation_packs(db_path=db_path),
                }
        elif stage == "extract-docs":
            if args.dry_run:
                stage_results[stage] = {"stage": "extract-docs", "status": "dry_run", "would_modify_db": False}
            else:
                import duckdb as _duckdb

                con = _duckdb.connect(str(db_path))
                docs_done = 0
                spans_written = 0
                try:
                    _init_schema(con)
                    q = (
                        "SELECT artifact_id, case_id, source_path, sha256, lower(file_ext) "
                        "FROM ciandlithe_private.case_evidence_artifacts "
                        "WHERE lower(file_ext) IN ('.docx', '.md', '.txt', '', '.json', '.csv', '.xlsx')"
                    )
                    params: list[Any] = []
                    if args.case_id:
                        q += " AND case_id = ?"
                        params.append(args.case_id)
                    rows = con.execute(q, params).fetchall()
                    for aid, cid, spath, sha, fext in _apply_limit(rows, args.limit):
                        p = Path(spath)
                        if not p.is_file():
                            continue
                        if fext == ".docx":
                            sp_rows = extract_docx_multimodal_spans(p, artifact_id=aid, case_id=cid, sha256=sha)
                        elif fext in {".json", ".csv", ".xlsx"}:
                            sp_rows = extract_structured_file_spans(p, artifact_id=aid, case_id=cid, sha256=sha)
                        else:
                            sp_rows = extract_text_note_multimodal_spans(p, artifact_id=aid, case_id=cid, sha256=sha)
                        if sp_rows:
                            upsert_multimodal_spans(con, sp_rows)
                            spans_written += len(sp_rows)
                            docs_done += 1
                    stage_results[stage] = {
                        "stage": "extract-docs",
                        "ok": True,
                        "documents_extracted": docs_done,
                        "spans_written": spans_written,
                    }
                finally:
                    con.close()
        elif stage == "extract-pdfs-local":
            if args.dry_run:
                stage_results[stage] = {"stage": "extract-pdfs-local", "status": "dry_run", "would_modify_db": False}
            else:
                import duckdb as _duckdb

                con = _duckdb.connect(str(db_path))
                pdfs_done = 0
                spans_written = 0
                try:
                    _init_schema(con)
                    q = (
                        "SELECT a.artifact_id, a.case_id, a.source_path, a.sha256 "
                        "FROM ciandlithe_private.case_evidence_artifacts a "
                        "LEFT JOIN (SELECT DISTINCT artifact_id FROM ciandlithe_private.case_multimodal_spans "
                        "           WHERE length(trim(text_content)) > 0) s USING (artifact_id) "
                        "WHERE lower(a.file_ext) = '.pdf' AND s.artifact_id IS NULL"
                    )
                    params = []
                    if args.case_id:
                        q += " AND a.case_id = ?"
                        params.append(args.case_id)
                    rows = con.execute(q, params).fetchall()
                    max_items = args.max_pdfs if args.max_pdfs is not None else args.limit
                    for aid, cid, spath, sha in _apply_limit(rows, max_items):
                        p = Path(spath)
                        if not p.is_file():
                            continue
                        sp_rows = extract_pdf_local_fast_spans(
                            p,
                            artifact_id=aid,
                            case_id=cid,
                            sha256=sha,
                            max_ocr_pages=4,
                        )
                        if sp_rows:
                            upsert_multimodal_spans(con, sp_rows)
                            spans_written += len(sp_rows)
                            pdfs_done += 1
                    stage_results[stage] = {
                        "stage": "extract-pdfs-local",
                        "ok": True,
                        "missing_pdfs_candidates": len(rows),
                        "pdfs_extracted": pdfs_done,
                        "spans_written": spans_written,
                    }
                finally:
                    con.close()
        elif stage == "probe-av":
            if args.dry_run:
                stage_results[stage] = {"stage": "probe-av", "status": "dry_run", "would_modify_db": False}
            else:
                stage_results[stage] = {
                    "stage": "probe-av",
                    **probe_vault_av_exhibits(db_path=db_path, case_id=args.case_id),
                }
        elif stage == "parse-chats":
            if args.dry_run:
                stage_results[stage] = {"stage": "parse-chats", "status": "dry_run", "would_modify_db": False}
            else:
                stage_results[stage] = {
                    "stage": "parse-chats",
                    **parse_messaging_exports(db_path=db_path, vault_root=vault_root),
                }
        elif stage == "domain-forensics":
            if args.dry_run:
                stage_results[stage] = {"stage": "domain-forensics", "status": "dry_run", "would_modify_db": False}
            else:
                stage_results[stage] = {
                    "stage": "domain-forensics",
                    **run_five_domain_forensics(db_path=db_path),
                }
        elif stage == "build-domain-dossiers":
            if args.dry_run:
                stage_results[stage] = {"stage": "build-domain-dossiers", "status": "dry_run", "would_modify_db": False}
            else:
                stage_results[stage] = {
                    "stage": "build-domain-dossiers",
                    **build_five_domain_master_dossiers(db_path=db_path),
                }
        elif stage == "backfill-email-iso":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "backfill-email-iso",
                    "status": "dry_run",
                    "db_path": str(db_path),
                    "would_modify_db": False,
                }
            else:
                stage_results[stage] = {
                    "stage": "backfill-email-iso",
                    **backfill_email_iso_dates(db_path),
                }
        elif stage == "extract-crypto-iocs":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "extract-crypto-iocs",
                    "status": "dry_run",
                    "db_path": str(db_path),
                    "would_modify_db": False,
                }
            else:
                stage_results[stage] = {
                    "stage": "extract-crypto-iocs",
                    **extract_crypto_threat_iocs(db_path),
                }
        elif stage == "build-priority6-packs":
            if args.dry_run:
                stage_results[stage] = {
                    "stage": "build-priority6-packs",
                    "status": "dry_run",
                    "output_root": str(vault_root / "representation_packs"),
                    "would_modify_db": False,
                }
            else:
                stage_results[stage] = {
                    "stage": "build-priority6-packs",
                    **build_priority6_representation_packs(
                        db_path=db_path,
                        output_root=vault_root / "representation_packs",
                    ),
                }
        elif stage == "emails":
            stage_results[stage] = _run_emails(
                vault_root=vault_root,
                db_path=db_path,
                case_id=args.case_id,
                limit=args.limit,
                dry_run=args.dry_run,
                scanned_files=scanned_files,
            )
        elif stage == "ocr":
            stage_results[stage] = _run_ocr(
                db_path=db_path,
                case_id=args.case_id,
                limit=args.limit,
                max_pdfs=args.max_pdfs,
                dry_run=args.dry_run,
                scanned_files=scanned_files,
            )
        elif stage == "asr":
            stage_results[stage] = _run_asr(
                db_path=db_path,
                case_id=args.case_id,
                limit=args.limit,
                no_diarization=args.no_diarization,
                dry_run=args.dry_run,
                scanned_files=scanned_files,
            )
        elif stage == "label":
            stage_results[stage] = _run_label(
                db_path=db_path,
                case_id=args.case_id,
                limit=args.limit,
                dry_run=args.dry_run,
                scanned_files=scanned_files,
            )
        elif stage in {"export-order24", "export-criminal"}:
            stage_results[stage] = _run_export(
                export_kind=stage,
                db_path=db_path,
                case_id=args.case_id,
                out_dir=out_dir,
                dry_run=args.dry_run,
            )

    return {
        "ok": True,
        "clearance_zone": "PRIVATE_VAULT",
        "zero_egress_firewall_active": True,
        "stripped_cloud_env_keys": fw_receipt["stripped_keys"],
        "dry_run": bool(args.dry_run),
        "requested_stage": args.stage,
        "stages_executed": list(selected_stages),
        "vault_root": str(vault_root),
        "db_path": str(db_path),
        "out_dir": str(out_dir),
        "case_id": args.case_id,
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "results": stage_results,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    summary = run_pipeline(args)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


__all__ = [
    "STAGES",
    "ZeroEgressViolationError",
    "build_parser",
    "enforce_private_vault_destination_firewall",
    "main",
    "run_pipeline",
]


if __name__ == "__main__":
    raise SystemExit(main())
