"""Verifiable Email Chronology ISO-8601 Backfill (`sruth/ciandlithe`).

Resolves undated `ciandlithe_private.case_email_chronology` rows ONLY from verifiable
date tokens in `sent_at_raw`, `body_excerpt`, or `source_file_name`. Never fabricates
dates; records provenance counts (`header_reparse`, `body_date_token`, `filename_token`,
`remains_undated`).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import duckdb

from dlt_sources.local.email_correspondence import parse_email_date_to_iso

_FILENAME_DATE_RE = re.compile(
    r"(?<!\d)(20[12]\d)[-_](0[1-9]|1[0-2])[-_](0[1-9]|[12]\d|3[01])(?!\d)"
)
_BODY_DATE_LINE_RE = re.compile(
    r"(?:Sent|Date|Received)\s*:\s*([^\n\r]{6,60})",
    re.IGNORECASE,
)


def backfill_email_iso_dates(db_path: Path) -> dict[str, Any]:
    """Re-parse undated rows in `ciandlithe_private.case_email_chronology` without fabrication."""
    con = duckdb.connect(str(db_path))
    try:
        exists = con.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema = 'ciandlithe_private' AND table_name = 'case_email_chronology'"
        ).fetchone()[0]
        if not exists:
            return {"ok": True, "undated_before": 0, "backfilled_count": 0, "undated_after": 0}

        total_rows = int(con.execute("SELECT COUNT(*) FROM ciandlithe_private.case_email_chronology").fetchone()[0] or 0)
        undated_rows = con.execute(
            """
            SELECT turn_id, sent_at_raw, body_excerpt, source_file_name
            FROM ciandlithe_private.case_email_chronology
            WHERE sent_at_iso IS NULL OR length(trim(sent_at_iso)) < 10
            """
        ).fetchall()

        sources = {
            "header_reparse": 0,
            "body_date_token": 0,
            "filename_token": 0,
            "remains_undated": 0,
        }
        updates: list[tuple[str, str]] = []

        for turn_id, sent_raw, body_excerpt, file_name in undated_rows:
            resolved: str | None = None
            origin = ""

            if sent_raw:
                resolved = parse_email_date_to_iso(str(sent_raw))
                if resolved:
                    origin = "header_reparse"

            if not resolved and body_excerpt:
                for m in _BODY_DATE_LINE_RE.finditer(str(body_excerpt)):
                    cand = parse_email_date_to_iso(m.group(1))
                    if cand:
                        resolved = cand
                        origin = "body_date_token"
                        break

            if not resolved and file_name:
                fm = _FILENAME_DATE_RE.search(str(file_name))
                if fm:
                    resolved = f"{fm.group(1)}-{fm.group(2)}-{fm.group(3)}T00:00:00+00:00"
                    origin = "filename_token"

            if resolved:
                updates.append((resolved, str(turn_id)))
                sources[origin] += 1
            else:
                sources["remains_undated"] += 1

        if updates:
            con.executemany(
                "UPDATE ciandlithe_private.case_email_chronology SET sent_at_iso = ? WHERE turn_id = ?",
                updates,
            )

        undated_after = int(
            con.execute(
                "SELECT COUNT(*) FROM ciandlithe_private.case_email_chronology "
                "WHERE sent_at_iso IS NULL OR length(trim(sent_at_iso)) < 10"
            ).fetchone()[0]
            or 0
        )
        iso_ok_after = total_rows - undated_after
        fill_pct = round((iso_ok_after / total_rows * 100.0), 1) if total_rows > 0 else 100.0
        return {
            "ok": True,
            "total_rows": total_rows,
            "undated_before": len(undated_rows),
            "backfilled_count": len(updates),
            "undated_after": undated_after,
            "iso_fill_pct_after": fill_pct,
            "provenance_breakdown": sources,
            "zero_fabricated_dates": True,
        }
    finally:
        con.close()


__all__ = ["backfill_email_iso_dates"]
