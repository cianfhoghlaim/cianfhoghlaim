"""Subprocess JSON bridge for `/api/ipad-exams/*` Hono routes (`_ipad_exams_bridge.py`)."""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from meaisinfhoghlaim.document_factory.ipad_exam_bridge import (  # noqa: E402
    ANNOTATED_WRITEBACK_DIR,
    EDUCATION_WEBDAV_ROOT,
    parse_exam_metadata_from_path,
    scan_annotated_education_artefacts,
    sync_in_place_webdav_annotations,
)
from meaisinfhoghlaim.document_factory.ipad_exam_processor import (  # noqa: E402
    process_annotated_exam_directory,
)
from meaisinfhoghlaim.document_factory.pdf_ink_writer import (  # noqa: E402
    write_completed_exam_pdf,
)
from observability.run_lineage import resolve_stedding_root  # noqa: E402


def _tcp_open(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def cmd_connection_zone() -> dict[str, Any]:
    webdav_up = _tcp_open("127.0.0.1", 3923)
    unsloth_up = _tcp_open("127.0.0.1", 8888)
    return {
        "ok": True,
        "zone": "pangolin_private_bunchloch",
        "writeback_enabled": True,
        "webdav_url": os.environ.get("IPAD_WEBDAV_URL", "https://files.cianfhoghlaim.ie"),
        "webdav_healthy": webdav_up,
        "unsloth_gemma4_8888_healthy": unsloth_up,
        "zero_egress_enforced": True,
    }


def cmd_catalog(subject: str = "", language: str = "", year: str = "") -> dict[str, Any]:
    db_path = resolve_stedding_root() / "lakehouse" / "education_annotated.duckdb"
    blank_items: list[dict[str, Any]] = []

    if db_path.is_file():
        con = duckdb.connect(str(db_path), read_only=True)
        try:
            tbls = {
                r[0]
                for r in con.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
                ).fetchall()
            }
            if "education_blank_exam_catalog" in tbls:
                cols = [
                    "booklet_id", "subject_slug", "exam_year", "level", "paper_part",
                    "language_code", "sec_code", "bilingual_pair_id", "page_count",
                    "clean_filename", "staged_path", "sha256", "webdav_url",
                ]
                for tup in con.execute(
                    f"SELECT {', '.join(cols)} FROM education_blank_exam_catalog ORDER BY exam_year DESC, subject_slug, language_code"
                ).fetchall():
                    rec = dict(zip(cols, tup, strict=True))
                    if subject and rec["subject_slug"] != subject:
                        continue
                    if language and rec["language_code"] != language:
                        continue
                    if year and str(rec["exam_year"]) != year:
                        continue
                    blank_items.append(rec)
        finally:
            con.close()

    # Link bilingual partner path if present
    by_pair: dict[str, dict[str, dict[str, Any]]] = {}
    for item in blank_items:
        by_pair.setdefault(item["bilingual_pair_id"], {})[item["language_code"]] = item
    for item in blank_items:
        other_lang = "en" if item["language_code"] == "ga" else "ga"
        partner = by_pair.get(item["bilingual_pair_id"], {}).get(other_lang)
        item["partner_booklet"] = (
            {
                "booklet_id": partner["booklet_id"],
                "language_code": partner["language_code"],
                "clean_filename": partner["clean_filename"],
                "staged_path": partner["staged_path"],
            }
            if partner
            else None
        )

    completed = [a.to_dict() for a in scan_annotated_education_artefacts(ANNOTATED_WRITEBACK_DIR)]
    return {
        "ok": True,
        "blank_count": len(blank_items),
        "completed_count": len(completed),
        "blank_booklets": blank_items,
        "completed_artefacts": completed,
    }


def cmd_complete(payload: dict[str, Any]) -> dict[str, Any]:
    blank_path = Path(str(payload.get("blank_path") or "")).resolve()
    allowed_root = resolve_stedding_root().resolve()
    if not str(blank_path).startswith(str(allowed_root)) or not blank_path.is_file():
        return {"ok": False, "error": "Invalid or missing blank_path inside stedding/"}

    strokes = payload.get("strokes") or []
    meta = parse_exam_metadata_from_path(blank_path, blank_path.parts[-5:])
    subject = str(payload.get("subject_slug") or meta["subject"])
    year = int(payload.get("exam_year") or meta["year"])
    ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    out_dir = ANNOTATED_WRITEBACK_DIR / "ie" / "leaving_cert" / subject / str(year)
    out_pdf = out_dir / f"{blank_path.stem}_completed_{ts}.pdf"

    write_res = write_completed_exam_pdf(
        blank_path,
        strokes,
        out_pdf,
        save_stroke_sidecar=True,
        metadata={"subject_slug": subject, "exam_year": year, "language_code": payload.get("language_code", meta["language"])},
    )

    extraction_summary: dict[str, Any] | None = None
    if payload.get("trigger_extract", True):
        extraction_summary = process_annotated_exam_directory(
            out_dir,
            webdav_root=EDUCATION_WEBDAV_ROOT,
        )
        extraction_summary = {
            "scripts_processed": extraction_summary.get("scripts_processed", 0),
            "responses_extracted": extraction_summary.get("responses_extracted", 0),
            "aligned_regions_cropped": extraction_summary.get("aligned_regions_cropped", 0),
        }

    return {
        "ok": True,
        **write_res,
        "extraction": extraction_summary,
    }


def cmd_sync_and_extract() -> dict[str, Any]:
    synced = sync_in_place_webdav_annotations(EDUCATION_WEBDAV_ROOT, ANNOTATED_WRITEBACK_DIR)
    extracted = process_annotated_exam_directory(
        ANNOTATED_WRITEBACK_DIR,
        webdav_root=EDUCATION_WEBDAV_ROOT,
    )
    return {
        "ok": True,
        "webdav_in_place_synced": len(synced),
        "synced_items": synced,
        "scripts_processed": extracted.get("scripts_processed", 0),
        "responses_extracted": extracted.get("responses_extracted", 0),
        "aligned_regions_cropped": extracted.get("aligned_regions_cropped", 0),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["connection-zone", "catalog", "complete", "sync-and-extract"])
    parser.add_argument("--subject", default="")
    parser.add_argument("--language", default="")
    parser.add_argument("--year", default="")
    args = parser.parse_args()

    if args.action == "connection-zone":
        res = cmd_connection_zone()
    elif args.action == "catalog":
        res = cmd_catalog(args.subject, args.language, args.year)
    elif args.action == "complete":
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
        res = cmd_complete(payload)
    else:
        res = cmd_sync_and_extract()

    print(json.dumps(res, ensure_ascii=False))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
