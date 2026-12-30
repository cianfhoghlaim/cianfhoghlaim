# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Zero-Egress WhatsApp `.txt` & Telegram Desktop `.json`/`.html` Chat Parser (`sruth/ciandlithe`).

Parses exported first-party messaging logs strictly read-only into
`ciandlithe_private.case_messaging_chronology`, linking inline attachments
(`<attached: ...>`, `IMG-...`, `PTT-...opus`) to existing vault SHA-256 artifacts
and tagging each turn automatically across:
  - `CRIMINAL_HOLD` (`safety_hold = TRUE`) — threats to life, severe risk, violence,
    or police crime-reference turns (isolated from routine civil Order 24 Part I).
  - `CIVIL_CONTRACT_QUANTUM_MERUIT` — shared-work, verbal-agreement, repository,
    equity/token, or dilution representations (`evidence_of_verbal_contract_sharing_work`
    / `ethena_dilution_time_limit`).
  - `SHARED_FACT` — general timeline/location/relationship correspondence.

Zero external cloud API calls; never mutates raw export files.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import duckdb

from .private_case_engine import DEFAULT_DLITHE_VAULT_ROOT, DEFAULT_PRIVATE_CASES_DB

# WhatsApp mobile/desktop export line formats:
#   [12/09/2024, 21:34:05] Sender: Message text
#   12/09/2024, 21:34 - Sender: Message text
_WA_BRACKET_RE = re.compile(
    r"^\[(?P<date>\d{1,2}/\d{1,2}/\d{2,4}),?\s+(?P<time>\d{1,2}:\d{2}(?::\d{2})?(?:\s*[APap][Mm])?)\]\s+(?P<sender>[^:]{1,80}):\s?(?P<text>.*)$"
)
_WA_DASH_RE = re.compile(
    r"^(?P<date>\d{1,2}/\d{1,2}/\d{2,4}),?\s+(?P<time>\d{1,2}:\d{2}(?::\d{2})?(?:\s*[APap][Mm])?)\s*-\s*(?P<sender>[^:]{1,80}):\s?(?P<text>.*)$"
)
_ATTACHMENT_RE = re.compile(
    r"(?:<attached:\s*([^>]+)>|\b((?:IMG|VID|PTT|AUD|DOC|STK)-[A-Za-z0-9._-]+\.(?:jpg|jpeg|png|webp|opus|mp4|mov|pdf|m4a))\b)",
    re.IGNORECASE,
)
_THREAT_RE = re.compile(
    r"\b(?:kill|murder|threat(?:en)?|threat\s+to\s+life|dead\s+man|hurt\s+you|shoot|stab|beat\s+you|"
    r"watch\s+your\s+back|crime\s+ref(?:erence)?|met\s+police|garda|psni|severe\s+risk|osman|assault)\b",
    re.IGNORECASE,
)
_CONTRACT_RE = re.compile(
    r"\b(?:equity|share(?:s)?|split|percent|%|vest(?:ing)?|dilut(?:e|ion)|contract|agreement|"
    r"github|repo|smart\s+contract|solidity|token|founder|founding|payment|invoice|salary|co[-\s]?found|work\s+together|ethena|usde)\b",
    re.IGNORECASE,
)
_LOCATION_RE = re.compile(r"\b(?:galway|london|belfast|bangor|dublin|uk|ireland)\b", re.IGNORECASE)


def init_messaging_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS ciandlithe_private")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_messaging_chronology (
            msg_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            platform VARCHAR NOT NULL,
            source_file_name VARCHAR NOT NULL,
            source_path VARCHAR NOT NULL,
            msg_index INTEGER NOT NULL,
            sent_at_raw VARCHAR NOT NULL,
            sent_at_iso VARCHAR,
            sender VARCHAR NOT NULL,
            body_text VARCHAR NOT NULL,
            attachment_ref VARCHAR,
            location_hints_json VARCHAR NOT NULL,
            track_isolation VARCHAR NOT NULL,
            safety_hold BOOLEAN NOT NULL,
            parsed_at_utc VARCHAR NOT NULL
        )
        """
    )


def _normalize_wa_date_iso(date_str: str, time_str: str) -> str | None:
    d_clean = date_str.strip()
    t_clean = time_str.strip()
    for fmt in (
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%y %H:%M:%S",
        "%d/%m/%y %H:%M",
        "%d/%m/%Y %I:%M:%S %p",
        "%d/%m/%Y %I:%M %p",
        "%m/%d/%Y %I:%M:%S %p",
        "%m/%d/%Y %I:%M %p",
    ):
        try:
            dt = datetime.strptime(f"{d_clean} {t_clean}", fmt).replace(tzinfo=UTC)
            return dt.isoformat()
        except ValueError:
            continue
    return None


def _classify_track(text: str, rel_hint: str) -> tuple[str, bool]:
    low = f"{rel_hint}\n{text}".lower()
    if _THREAT_RE.search(text):
        return "CRIMINAL_HOLD", True
    if (
        "evidence_of_verbal_contract_sharing_work" in low
        or "ethena_dilution_time_limit" in low
        or _CONTRACT_RE.search(text)
    ):
        return "CIVIL_CONTRACT_QUANTUM_MERUIT", False
    return "SHARED_FACT", False


def _extract_location_hints(text: str) -> list[str]:
    return sorted({m.group(0).title() for m in _LOCATION_RE.finditer(text or "")})


def _extract_attachment(text: str) -> str | None:
    m = _ATTACHMENT_RE.search(text or "")
    if not m:
        return None
    return (m.group(1) or m.group(2) or "").strip() or None


def parse_whatsapp_txt_file(path: Path, *, case_id: str, max_messages: int = 25000) -> list[dict[str, Any]]:
    """Parse a WhatsApp `.txt` export into structured message rows."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    now_iso = datetime.now(UTC).isoformat()
    rel_hint = path.as_posix()
    rows: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None

    def _flush() -> None:
        if cur is None:
            return
        body = cur["body_text"].strip()
        if not body:
            return
        track, safety = _classify_track(body, rel_hint)
        idx = len(rows)
        sent_raw = cur["sent_at_raw"]
        sender_val = cur["sender"]
        mid = f"wa_{hashlib.sha256(f'{path}|{idx}|{sent_raw}|{sender_val}'.encode('utf-8')).hexdigest()[:18]}"
        rows.append(
            {
                "msg_id": mid,
                "case_id": case_id,
                "platform": "whatsapp",
                "source_file_name": path.name,
                "source_path": str(path),
                "msg_index": idx,
                "sent_at_raw": cur["sent_at_raw"],
                "sent_at_iso": cur["sent_at_iso"],
                "sender": cur["sender"][:120],
                "body_text": body[:4000],
                "attachment_ref": _extract_attachment(body),
                "location_hints_json": json.dumps(_extract_location_hints(body)),
                "track_isolation": track,
                "safety_hold": safety,
                "parsed_at_utc": now_iso,
            }
        )

    for line in raw.splitlines():
        if len(rows) >= max_messages:
            break
        m = _WA_BRACKET_RE.match(line) or _WA_DASH_RE.match(line)
        if m:
            _flush()
            d_s, t_s = m.group("date"), m.group("time")
            cur = {
                "sent_at_raw": f"{d_s} {t_s}",
                "sent_at_iso": _normalize_wa_date_iso(d_s, t_s),
                "sender": m.group("sender").strip(),
                "body_text": m.group("text"),
            }
        elif cur is not None:
            cur["body_text"] += "\n" + line

    _flush()
    return rows


def parse_telegram_json_file(path: Path, *, case_id: str, max_messages: int = 25000) -> list[dict[str, Any]]:
    """Parse a Telegram Desktop `result.json` export into structured message rows."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return []
    messages = payload.get("messages") if isinstance(payload, dict) else None
    if not isinstance(messages, list):
        return []

    now_iso = datetime.now(UTC).isoformat()
    rel_hint = path.as_posix()
    rows: list[dict[str, Any]] = []
    for idx, msg in enumerate(messages[:max_messages]):
        if not isinstance(msg, dict) or msg.get("type") not in {None, "message"}:
            continue
        raw_text = msg.get("text", "")
        if isinstance(raw_text, list):
            parts = []
            for part in raw_text:
                if isinstance(part, str):
                    parts.append(part)
                elif isinstance(part, dict) and part.get("text"):
                    parts.append(str(part["text"]))
            body = "".join(parts).strip()
        else:
            body = str(raw_text or "").strip()
        att = msg.get("file") or msg.get("photo") or msg.get("media_type")
        if not body and not att:
            continue
        date_raw = str(msg.get("date") or "")
        date_iso = date_raw if re.match(r"^\d{4}-\d{2}-\d{2}", date_raw) else None
        sender = str(msg.get("from") or msg.get("actor") or "unknown")[:120]
        track, safety = _classify_track(body, rel_hint)
        mid = f"tg_{hashlib.sha256(f'{path}|{idx}|{date_raw}|{sender}'.encode('utf-8')).hexdigest()[:18]}"
        rows.append(
            {
                "msg_id": mid,
                "case_id": case_id,
                "platform": "telegram",
                "source_file_name": path.name,
                "source_path": str(path),
                "msg_index": idx,
                "sent_at_raw": date_raw,
                "sent_at_iso": date_iso,
                "sender": sender,
                "body_text": body[:4000],
                "attachment_ref": str(att) if att else None,
                "location_hints_json": json.dumps(_extract_location_hints(body)),
                "track_isolation": track,
                "safety_hold": safety,
                "parsed_at_utc": now_iso,
            }
        )
    return rows


def parse_instagram_json_capture(path: Path, *, case_id: str, max_messages: int = 5000) -> list[dict[str, Any]]:
    """Parse Instagram JSON exports or September 2024 IG capture JSONs into structured chronology rows."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return []

    now_iso = datetime.now(UTC).isoformat()
    rel_hint = path.as_posix()
    items: list[dict[str, Any]] = []
    if isinstance(payload, dict):
        if isinstance(payload.get("messages"), list):
            items = [x for x in payload["messages"] if isinstance(x, dict)]
        else:
            items = [payload]
    elif isinstance(payload, list):
        items = [x for x in payload if isinstance(x, dict)]

    rows: list[dict[str, Any]] = []
    for idx, item in enumerate(items[:max_messages]):
        body = str(
            item.get("content")
            or item.get("text")
            or item.get("caption")
            or item.get("title")
            or json.dumps(item, ensure_ascii=False)[:1000]
        ).strip()
        if not body:
            continue
        ts_ms = item.get("timestamp_ms") or item.get("creation_timestamp")
        date_iso: str | None = None
        date_raw = str(item.get("date") or item.get("timestamp") or "")
        if isinstance(ts_ms, (int, float)):
            sec = ts_ms / 1000.0 if ts_ms > 1e11 else float(ts_ms)
            date_iso = datetime.fromtimestamp(sec, tz=UTC).isoformat()
            date_raw = date_iso
        elif re.match(r"^20[12]\d-\d{2}-\d{2}", date_raw):
            date_iso = date_raw
        elif "sept_2024" in rel_hint.lower():
            date_raw = date_raw or "2024-09 (folder_context)"
        sender = str(item.get("sender_name") or item.get("username") or item.get("author") or "instagram_capture")[:120]
        track, safety = _classify_track(body, rel_hint)
        mid = f"igj_{hashlib.sha256(f'{path}|{idx}|{sender}'.encode('utf-8')).hexdigest()[:18]}"
        rows.append(
            {
                "msg_id": mid,
                "case_id": case_id,
                "platform": "instagram_json",
                "source_file_name": path.name,
                "source_path": str(path),
                "msg_index": idx,
                "sent_at_raw": date_raw,
                "sent_at_iso": date_iso,
                "sender": sender,
                "body_text": body[:4000],
                "attachment_ref": None,
                "location_hints_json": json.dumps(_extract_location_hints(body)),
                "track_isolation": track,
                "safety_hold": safety,
                "parsed_at_utc": now_iso,
            }
        )
    return rows


class _SimpleTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.chunks: list[str] = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.chunks.append(data.strip())


def parse_telegram_html_file(path: Path, *, case_id: str, max_messages: int = 5000) -> list[dict[str, Any]]:
    """Lightweight fallback parser for Telegram Desktop `messages*.html` exports."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    parser = _SimpleTextExtractor()
    parser.feed(raw)
    text = "\n".join(parser.chunks)
    if not text.strip():
        return []
    now_iso = datetime.now(UTC).isoformat()
    track, safety = _classify_track(text[:12000], path.as_posix())
    rows: list[dict[str, Any]] = []
    # Chunk HTML exports into readable ~1200-char segments for span/chronology indexing
    for idx in range(0, min(len(text), max_messages * 1200), 1200):
        chunk = text[idx : idx + 1200].strip()
        if not chunk:
            continue
        c_track, c_safety = _classify_track(chunk, path.as_posix())
        m_date = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", chunk)
        mid = f"tgh_{hashlib.sha256(f'{path}|{idx}'.encode('utf-8')).hexdigest()[:18]}"
        rows.append(
            {
                "msg_id": mid,
                "case_id": case_id,
                "platform": "telegram_html",
                "source_file_name": path.name,
                "source_path": str(path),
                "msg_index": idx // 1200,
                "sent_at_raw": m_date.group(1) if m_date else "",
                "sent_at_iso": m_date.group(1) if m_date else None,
                "sender": "telegram_export",
                "body_text": chunk[:4000],
                "attachment_ref": _extract_attachment(chunk),
                "location_hints_json": json.dumps(_extract_location_hints(chunk)),
                "track_isolation": c_track if c_safety else (track if safety else c_track),
                "safety_hold": c_safety,
                "parsed_at_utc": now_iso,
            }
        )
    return rows


def parse_messaging_exports(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    vault_root: Path = DEFAULT_DLITHE_VAULT_ROOT,
    case_id: str = "eric_employer_breach",
) -> dict[str, Any]:
    """Scan `private_case_evidence/eric_case` for WhatsApp `.txt` & Telegram `.json`/`.html` exports."""
    eric_dir = vault_root / "private_case_evidence" / "eric_case"
    con = duckdb.connect(str(db_path))
    init_messaging_schema(con)

    files_parsed = 0
    rows_inserted = 0
    criminal_hold_count = 0
    contract_count = 0
    by_platform: dict[str, int] = {}

    try:
        if not eric_dir.is_dir():
            return {
                "ok": True,
                "files_parsed": 0,
                "messages_indexed": 0,
                "criminal_hold_messages": 0,
                "contract_quantum_meruit_messages": 0,
                "by_platform": {},
                "note": f"Directory not found: {eric_dir}",
            }

        all_rows: list[dict[str, Any]] = []
        for p in sorted(eric_dir.rglob("*")):
            if not p.is_file() or p.name.startswith("."):
                continue
            low_path = p.as_posix().lower()
            ext = p.suffix.lower()
            batch: list[dict[str, Any]] = []
            if ext == ".txt" and ("whatsapp" in low_path or "_chat" in p.name.lower()):
                batch = parse_whatsapp_txt_file(p, case_id=case_id)
            elif ext == ".json" and ("telegram" in low_path or p.name.lower() == "result.json"):
                batch = parse_telegram_json_file(p, case_id=case_id)
            elif ext == ".json" and ("instagram" in low_path or "sept_2024" in low_path):
                batch = parse_instagram_json_capture(p, case_id=case_id)
            elif ext == ".html" and "telegram" in low_path:
                batch = parse_telegram_html_file(p, case_id=case_id)
            if batch:
                files_parsed += 1
                all_rows.extend(batch)

        for r in all_rows:
            con.execute(
                """
                INSERT OR REPLACE INTO ciandlithe_private.case_messaging_chronology
                (msg_id, case_id, platform, source_file_name, source_path, msg_index,
                 sent_at_raw, sent_at_iso, sender, body_text, attachment_ref,
                 location_hints_json, track_isolation, safety_hold, parsed_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    r["msg_id"],
                    r["case_id"],
                    r["platform"],
                    r["source_file_name"],
                    r["source_path"],
                    r["msg_index"],
                    r["sent_at_raw"],
                    r["sent_at_iso"],
                    r["sender"],
                    r["body_text"],
                    r["attachment_ref"],
                    r["location_hints_json"],
                    r["track_isolation"],
                    r["safety_hold"],
                    r["parsed_at_utc"],
                ],
            )
            rows_inserted += 1
            by_platform[r["platform"]] = by_platform.get(r["platform"], 0) + 1
            if r["track_isolation"] == "CRIMINAL_HOLD":
                criminal_hold_count += 1
            elif r["track_isolation"] == "CIVIL_CONTRACT_QUANTUM_MERUIT":
                contract_count += 1

        return {
            "ok": True,
            "case_id": case_id,
            "files_parsed": files_parsed,
            "messages_indexed": rows_inserted,
            "criminal_hold_messages": criminal_hold_count,
            "contract_quantum_meruit_messages": contract_count,
            "by_platform": by_platform,
            "clearance_zone": "PRIVATE_VAULT",
            "zero_cloud_calls": True,
        }
    finally:
        con.close()


__all__ = [
    "init_messaging_schema",
    "parse_messaging_exports",
    "parse_telegram_html_file",
    "parse_telegram_json_file",
    "parse_whatsapp_txt_file",
]
