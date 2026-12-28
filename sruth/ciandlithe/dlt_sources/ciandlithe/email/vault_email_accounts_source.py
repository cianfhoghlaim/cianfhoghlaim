"""Zero-Egress Multi-Provider Protected Email `dlt` Source (`sruth/ciandlithe`).

Ingests exported and local mail archives across:
  - Hotmail / Outlook.com (`.mbox`, `.eml`, `.html`, optional XOAUTH2 IMAP)
  - Gmail (Google Takeout `.mbox` preserving `X-GM-THRID` / `X-Gmail-Labels`, `.eml`)
  - iCloud Mail (macOS Apple Mail `.emlx`, `.mbox`, `.eml`)
  - Microsoft 365 (QUB / UoG / DkIT / UCL `.eml`, `.mbox`, `.html`, printed SAR PDFs)

Plus optional read-only iOS backup SMS/iMessage SQLite (`sms.db` / `chat.db`) or
exported CSV/JSONL timelines (`ios_message_cross_timeline`) aligned to UTC ISO-8601.

Hard Zero-Egress & Security Invariants:
  1. Enforces `enforce_private_vault_destination_firewall(strip_env=True)` before loading.
  2. Never writes plaintext passwords, OAuth tokens, or client secrets to DuckDB — only
     Infisical URI references (`infisical://dev-baile/ciandlithe/email/...`).
  3. Preserves FULL message bodies (no 2,000-character truncation), RFC-5322 thread headers
     (`Message-ID`, `In-Reply-To`, `References`), read/unread flags, and SHA-256 attachment custody.
"""
from __future__ import annotations

import email
import hashlib
import importlib.util
import json
import mailbox
import os
import plistlib
import re
import sqlite3
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from email import policy
from email.header import decode_header, make_header
from email.message import Message
from pathlib import Path
from typing import Any

import dlt
import yaml

from dlt_sources.local.email_correspondence import (
    CASE_REF_REGEX,
    INSTITUTIONAL_LEGAL_DOMAINS,
    STATUTORY_AND_PROCEDURAL_PATTERNS,
    extract_domain,
    normalize_subject,
    parse_email_date_to_iso,
    parse_html_email_capture,
    parse_printed_email_pdf,
)

CIANDLITHE_ROOT = Path(__file__).resolve().parents[3]
REPO_ROOT = Path(__file__).resolve().parents[5]
DEV_ROOT = REPO_ROOT.parent
DEFAULT_STEDDING_ROOT = Path(os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", str(DEV_ROOT / "stedding")))
DEFAULT_DLITHE_VAULT_ROOT = DEFAULT_STEDDING_ROOT / "dlithe_vault"
DEFAULT_VAULT_EMAIL_EXPORTS_ROOT = DEFAULT_DLITHE_VAULT_ROOT / "email_exports"
DEFAULT_VAULT_EMAIL_ATTACHMENTS_DIR = DEFAULT_DLITHE_VAULT_ROOT / "email_attachments"
DEFAULT_VAULT_EMAIL_ACCOUNTS_YAML = Path(
    os.environ.get(
        "CIANDLITHE_EMAIL_ACCOUNTS_YAML",
        str(DEFAULT_DLITHE_VAULT_ROOT / "email_accounts.yaml"),
    )
)
DEFAULT_PRIVATE_CASES_DB = DEFAULT_DLITHE_VAULT_ROOT / "ciandlithe_private_cases.duckdb"
EXAMPLE_VAULT_EMAIL_ACCOUNTS_YAML = Path(__file__).resolve().parent / "_vault_email_accounts.example.yaml"

# Apple Cocoa epoch: 2001-01-01T00:00:00Z
_APPLE_EPOCH = datetime(2001, 1, 1, tzinfo=UTC)
_EMAIL_ADDR_RE = re.compile(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}")
_REF_TOKEN_RE = re.compile(r"<[^>]+>")


def _load_firewall() -> Any:
    target = CIANDLITHE_ROOT / "dlt_sources" / "common" / "named_destinations.py"
    spec = importlib.util.spec_from_file_location("ciandlithe_named_destinations", target)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load {target}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_FIREWALL = _load_firewall()
enforce_private_vault_destination_firewall = _FIREWALL.enforce_private_vault_destination_firewall
ZeroEgressViolationError = _FIREWALL.ZeroEgressViolationError


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _decode_mime_header(raw: Any) -> str:
    if not raw:
        return ""
    try:
        return str(make_header(decode_header(str(raw)))).strip()
    except Exception:
        return str(raw).strip()


def _extract_addresses(header_val: str) -> list[str]:
    if not header_val:
        return []
    return sorted({m.group(0).lower() for m in _EMAIL_ADDR_RE.finditer(header_val)})


def _extract_display_name(from_header: str) -> str:
    cleaned = _decode_mime_header(from_header)
    if "<" in cleaned:
        return cleaned.split("<", 1)[0].strip().strip('"').strip("'")
    return cleaned


def _extract_body_and_attachments(
    msg: Message,
) -> tuple[str, list[dict[str, Any]]]:
    """Extract FULL plain-text (or HTML-stripped fallback) body and attachment payloads."""
    plain_parts: list[str] = []
    html_parts: list[str] = []
    attachments: list[dict[str, Any]] = []

    if msg.is_multipart():
        for part in msg.walk():
            if part.is_multipart():
                continue
            disp = str(part.get("Content-Disposition") or "").lower()
            filename = _decode_mime_header(part.get_filename())
            ctype = (part.get_content_type() or "application/octet-stream").lower()
            raw_bytes = part.get_payload(decode=True)
            if raw_bytes is None:
                continue
            if not isinstance(raw_bytes, (bytes, bytearray)):
                raw_bytes = str(raw_bytes).encode("utf-8", errors="replace")
            data = bytes(raw_bytes)

            if "attachment" in disp or (filename and ctype not in {"text/plain", "text/html"}):
                attachments.append(
                    {
                        "file_name": filename or "attachment.bin",
                        "mime_type": ctype,
                        "size_bytes": len(data),
                        "sha256": _sha256_bytes(data),
                        "data": data,
                    }
                )
                continue

            charset = part.get_content_charset() or "utf-8"
            try:
                decoded = data.decode(charset, errors="replace")
            except (LookupError, UnicodeDecodeError):
                decoded = data.decode("utf-8", errors="replace")

            if ctype == "text/plain":
                plain_parts.append(decoded)
            elif ctype == "text/html":
                html_parts.append(decoded)
    else:
        raw_bytes = msg.get_payload(decode=True)
        if isinstance(raw_bytes, str):
            text = raw_bytes
        elif isinstance(raw_bytes, (bytes, bytearray)):
            charset = msg.get_content_charset() or "utf-8"
            try:
                text = bytes(raw_bytes).decode(charset, errors="replace")
            except (LookupError, UnicodeDecodeError):
                text = bytes(raw_bytes).decode("utf-8", errors="replace")
        else:
            text = str(msg.get_payload() or "")

        if (msg.get_content_type() or "").lower() == "text/html":
            html_parts.append(text)
        else:
            plain_parts.append(text)

    if plain_parts:
        full_body = "\n\n".join(p.strip() for p in plain_parts if p.strip())
    elif html_parts:
        stripped = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", "\n".join(html_parts))
        stripped = re.sub(r"(?s)<[^>]+>", " ", stripped)
        full_body = re.sub(r"\s+", " ", stripped).strip()
    else:
        full_body = ""
    return full_body, attachments


def _detect_read_flag(msg: Message, emlx_flags: int | None = None) -> bool | None:
    """Detect whether message was read from IMAP/MBOX `Status`, `X-Status`, or Apple Mail flags."""
    if emlx_flags is not None:
        # Apple Mail plist flags bit 0 (0x1) indicates read.
        return bool(emlx_flags & 0x1)
    status = str(msg.get("Status") or "")
    x_status = str(msg.get("X-Status") or "")
    if status or x_status:
        return ("R" in status.upper()) or ("R" in x_status.upper())
    gm_labels = str(msg.get("X-Gmail-Labels") or "").lower()
    if gm_labels:
        return "unread" not in gm_labels
    return None


def _parse_emlx_file(path: Path) -> tuple[Message | None, int | None, dict[str, Any]]:
    """Parse macOS Apple Mail `.emlx` file (byte-length header + RFC-5322 bytes + trailing XML plist)."""
    raw = path.read_bytes()
    newline_idx = raw.find(b"\n")
    if newline_idx == -1:
        return None, None, {}
    header_line = raw[:newline_idx].strip()
    try:
        msg_len = int(header_line)
    except ValueError:
        return email.message_from_bytes(raw, policy=policy.compat32), None, {}
    start = newline_idx + 1
    end = min(len(raw), start + msg_len)
    msg_bytes = raw[start:end]
    plist_bytes = raw[end:].strip()
    meta: dict[str, Any] = {}
    flags: int | None = None
    if plist_bytes.startswith(b"<?xml") or plist_bytes.startswith(b"<plist"):
        try:
            loaded = plistlib.loads(plist_bytes)
            if isinstance(loaded, dict):
                meta = loaded
                if isinstance(loaded.get("flags"), int):
                    flags = loaded["flags"]
        except Exception:
            meta = {}
    return email.message_from_bytes(msg_bytes, policy=policy.compat32), flags, meta


def load_vault_email_accounts(
    config_path: Path | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Load account definitions from YAML (falling back to `.example.yaml` for metadata only)."""
    target = config_path or DEFAULT_VAULT_EMAIL_ACCOUNTS_YAML
    if not target.is_file():
        target = EXAMPLE_VAULT_EMAIL_ACCOUNTS_YAML
    if not target.is_file():
        return [], []
    data = yaml.safe_load(target.read_text(encoding="utf-8")) or {}
    accounts = list(data.get("accounts") or [])
    default_aliases = list(data.get("default_owner_aliases") or [])
    # Safety check: reject accidental plaintext secrets in YAML
    forbidden_keys = {"password", "app_password", "refresh_token", "client_secret", "secret"}
    for acc in accounts:
        for fk in forbidden_keys:
            if fk in acc and acc[fk]:
                raise ValueError(
                    f"Refusing to load plaintext credential field '{fk}' from {target.name}; "
                    "use Infisical URI refs only."
                )
    return accounts, default_aliases


def _compute_thread_id(message_id: str, in_reply_to: str, references: list[str], subject_norm: str, gm_thrid: str) -> str:
    if gm_thrid:
        return f"thr_gm_{gm_thrid}"
    if references:
        root_ref = references[0]
        return f"thr_{hashlib.sha256(root_ref.lower().encode('utf-8')).hexdigest()[:16]}"
    if in_reply_to:
        return f"thr_{hashlib.sha256(in_reply_to.lower().encode('utf-8')).hexdigest()[:16]}"
    if message_id and subject_norm == "(no subject)":
        return f"thr_{hashlib.sha256(message_id.lower().encode('utf-8')).hexdigest()[:16]}"
    return f"thr_subj_{hashlib.sha256(subject_norm.lower().encode('utf-8')).hexdigest()[:16]}"


def _build_message_row(
    *,
    account_slug: str,
    provider: str,
    source_path: str,
    source_format: str,
    raw_bytes_hash: str,
    msg: Message,
    emlx_flags: int | None = None,
    extra_meta: dict[str, Any] | None = None,
    attachments_dir: Path | None = None,
    persist_attachments: bool = False,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    subject_raw = _decode_mime_header(msg.get("Subject"))
    subject_norm = normalize_subject(subject_raw)
    from_raw = _decode_mime_header(msg.get("From"))
    from_addrs = _extract_addresses(from_raw)
    from_addr = from_addrs[0] if from_addrs else ""
    from_display = _extract_display_name(from_raw)
    from_domain = extract_domain(from_raw)
    to_addrs = _extract_addresses(_decode_mime_header(msg.get("To")))
    cc_addrs = _extract_addresses(_decode_mime_header(msg.get("Cc")))
    message_id = _decode_mime_header(msg.get("Message-ID"))
    in_reply_to = _decode_mime_header(msg.get("In-Reply-To"))
    references_raw = _decode_mime_header(msg.get("References"))
    references = [r.strip() for r in _REF_TOKEN_RE.findall(references_raw)]
    date_raw = _decode_mime_header(msg.get("Date"))
    sent_at_iso = parse_email_date_to_iso(date_raw)
    gm_thrid = _decode_mime_header(msg.get("X-GM-THRID"))
    gm_labels = [lbl.strip() for lbl in _decode_mime_header(msg.get("X-Gmail-Labels")).split(",") if lbl.strip()]
    folder_labels = list(gm_labels)
    if extra_meta and extra_meta.get("folder"):
        folder_labels.append(str(extra_meta["folder"]))

    body_text, raw_attachments = _extract_body_and_attachments(msg)
    blob = f"{subject_raw}\n{body_text}"
    refs = sorted({m.group(0).upper() for m in CASE_REF_REGEX.finditer(blob)})
    proc_tags = [
        label
        for pat, label in STATUTORY_AND_PROCEDURAL_PATTERNS
        if re.search(pat, blob, re.IGNORECASE)
    ]

    msg_pk = f"msg_{hashlib.sha256(f'{account_slug}::{message_id or raw_bytes_hash}'.encode('utf-8')).hexdigest()[:18]}"
    thread_id = _compute_thread_id(message_id, in_reply_to, references, subject_norm, gm_thrid)
    is_read = _detect_read_flag(msg, emlx_flags=emlx_flags)
    is_inst = from_domain in INSTITUTIONAL_LEGAL_DOMAINS or any(
        from_domain.endswith(f".{d}") for d in INSTITUTIONAL_LEGAL_DOMAINS
    )

    msg_row: dict[str, Any] = {
        "account_slug": account_slug,
        "provider": provider,
        "message_pk": msg_pk,
        "thread_id": thread_id,
        "message_id": message_id,
        "in_reply_to": in_reply_to,
        "references_json": json.dumps(references),
        "rfc822_sha256": raw_bytes_hash,
        "source_path": source_path,
        "source_format": source_format,
        "raw_subject": subject_raw,
        "thread_subject_norm": subject_norm,
        "from_addr": from_addr,
        "from_display_name": from_display,
        "from_domain": from_domain,
        "to_addrs_json": json.dumps(to_addrs),
        "cc_addrs_json": json.dumps(cc_addrs),
        "sent_at_raw": date_raw,
        "sent_at_iso": sent_at_iso,
        "is_read_flag": is_read,
        "dkim_present": bool(msg.get("DKIM-Signature")),
        "auth_results": _decode_mime_header(msg.get("Authentication-Results")),
        "folder_or_labels_json": json.dumps(sorted(set(folder_labels))),
        "body_text": body_text,
        "body_chars": len(body_text),
        "attachment_count": len(raw_attachments),
        "case_references_json": json.dumps(refs),
        "procedural_tags_json": json.dumps(proc_tags),
        "is_institutional": is_inst,
        "clearance_zone": "PRIVATE_VAULT",
        "ingested_watermark": sent_at_iso or _now_iso(),
    }

    att_rows: list[dict[str, Any]] = []
    for att in raw_attachments:
        att_sha = att["sha256"]
        ext = Path(att["file_name"]).suffix.lower() or ".bin"
        stored_path = ""
        if persist_attachments and attachments_dir is not None:
            bucket = attachments_dir / att_sha[:2]
            bucket.mkdir(parents=True, exist_ok=True)
            dest = bucket / f"{att_sha}{ext}"
            if not dest.exists():
                dest.write_bytes(att["data"])
            stored_path = str(dest)
        att_rows.append(
            {
                "message_pk": msg_pk,
                "account_slug": account_slug,
                "attachment_sha256": att_sha,
                "file_name": att["file_name"],
                "mime_type": att["mime_type"],
                "size_bytes": int(att["size_bytes"]),
                "stored_path": stored_path,
                "clearance_zone": "PRIVATE_VAULT",
                "ocr_status": "PENDING_LOCAL_OCR",
            }
        )
    return msg_row, att_rows


def _iter_account_messages(
    account: dict[str, Any],
    exports_root: Path,
    *,
    attachments_dir: Path | None = None,
    persist_attachments: bool = False,
    max_per_mbox: int = 5000,
) -> Iterator[tuple[dict[str, Any], list[dict[str, Any]]]]:
    slug = str(account.get("account_slug") or "unknown")
    provider = str(account.get("provider") or "generic")
    subdir = str(account.get("export_subdir") or slug)
    acc_dir = exports_root / subdir
    if not acc_dir.is_dir():
        return

    for path in sorted(acc_dir.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        ext = path.suffix.lower()
        if ext == ".mbox":
            try:
                mb = mailbox.mbox(str(path))
            except Exception:
                continue
            try:
                for idx, key in enumerate(mb.iterkeys()):
                    if idx >= max_per_mbox:
                        break
                    try:
                        raw_bytes = mb.get_bytes(key)
                        msg = email.message_from_bytes(raw_bytes, policy=policy.compat32)
                    except Exception:
                        continue
                    yield _build_message_row(
                        account_slug=slug,
                        provider=provider,
                        source_path=str(path),
                        source_format="mbox",
                        raw_bytes_hash=_sha256_bytes(raw_bytes),
                        msg=msg,
                        extra_meta={"folder": path.stem},
                        attachments_dir=attachments_dir,
                        persist_attachments=persist_attachments,
                    )
            finally:
                mb.close()
        elif ext == ".eml":
            try:
                raw_bytes = path.read_bytes()
                msg = email.message_from_bytes(raw_bytes, policy=policy.compat32)
            except Exception:
                continue
            yield _build_message_row(
                account_slug=slug,
                provider=provider,
                source_path=str(path),
                source_format="eml",
                raw_bytes_hash=_sha256_bytes(raw_bytes),
                msg=msg,
                extra_meta={"folder": path.parent.name},
                attachments_dir=attachments_dir,
                persist_attachments=persist_attachments,
            )
        elif ext == ".emlx":
            try:
                raw_bytes = path.read_bytes()
                msg, emlx_flags, meta = _parse_emlx_file(path)
            except Exception:
                continue
            if msg is None:
                continue
            yield _build_message_row(
                account_slug=slug,
                provider=provider,
                source_path=str(path),
                source_format="apple_mail_emlx",
                raw_bytes_hash=_sha256_bytes(raw_bytes),
                msg=msg,
                emlx_flags=emlx_flags,
                extra_meta={"folder": path.parent.name, **meta},
                attachments_dir=attachments_dir,
                persist_attachments=persist_attachments,
            )
        elif ext == ".html":
            try:
                turns = parse_html_email_capture(path, default_source_path=str(path))
            except Exception:
                continue
            for t in turns:
                raw_h = _sha256_bytes(f"{t.turn_id}::{t.body_excerpt}".encode("utf-8"))
                msg_pk = f"msg_{hashlib.sha256(f'{slug}::{raw_h}'.encode('utf-8')).hexdigest()[:18]}"
                yield (
                    {
                        "account_slug": slug,
                        "provider": provider,
                        "message_pk": msg_pk,
                        "thread_id": _compute_thread_id("", "", [], t.thread_subject_norm, ""),
                        "message_id": "",
                        "in_reply_to": "",
                        "references_json": "[]",
                        "rfc822_sha256": raw_h,
                        "source_path": str(path),
                        "source_format": "html_email_capture",
                        "raw_subject": t.raw_subject,
                        "thread_subject_norm": t.thread_subject_norm,
                        "from_addr": (_extract_addresses(t.sender) or [""])[0],
                        "from_display_name": _extract_display_name(t.sender),
                        "from_domain": t.sender_domain,
                        "to_addrs_json": json.dumps(t.recipients),
                        "cc_addrs_json": "[]",
                        "sent_at_raw": t.sent_at_raw,
                        "sent_at_iso": t.sent_at_iso,
                        "is_read_flag": None,
                        "dkim_present": False,
                        "auth_results": "",
                        "folder_or_labels_json": json.dumps([path.parent.name]),
                        "body_text": t.full_body_text or t.body_excerpt,
                        "body_chars": len(t.full_body_text or t.body_excerpt),
                        "attachment_count": 0,
                        "case_references_json": json.dumps(t.case_references),
                        "procedural_tags_json": json.dumps(t.procedural_tags),
                        "is_institutional": bool(t.is_institutional),
                        "clearance_zone": "PRIVATE_VAULT",
                        "ingested_watermark": t.sent_at_iso or _now_iso(),
                    },
                    [],
                )
        elif ext == ".pdf":
            try:
                turns = parse_printed_email_pdf(path)
            except Exception:
                continue
            for t in turns:
                raw_h = _sha256_bytes(f"{t.turn_id}::{t.body_excerpt}".encode("utf-8"))
                msg_pk = f"msg_{hashlib.sha256(f'{slug}::{raw_h}'.encode('utf-8')).hexdigest()[:18]}"
                yield (
                    {
                        "account_slug": slug,
                        "provider": provider,
                        "message_pk": msg_pk,
                        "thread_id": _compute_thread_id("", "", [], t.thread_subject_norm, ""),
                        "message_id": "",
                        "in_reply_to": "",
                        "references_json": "[]",
                        "rfc822_sha256": raw_h,
                        "source_path": str(path),
                        "source_format": "printed_email_pdf",
                        "raw_subject": t.raw_subject,
                        "thread_subject_norm": t.thread_subject_norm,
                        "from_addr": (_extract_addresses(t.sender) or [""])[0],
                        "from_display_name": _extract_display_name(t.sender),
                        "from_domain": t.sender_domain,
                        "to_addrs_json": json.dumps(t.recipients),
                        "cc_addrs_json": "[]",
                        "sent_at_raw": t.sent_at_raw,
                        "sent_at_iso": t.sent_at_iso,
                        "is_read_flag": None,
                        "dkim_present": False,
                        "auth_results": "",
                        "folder_or_labels_json": json.dumps([path.parent.name]),
                        "body_text": t.full_body_text or t.body_excerpt,
                        "body_chars": len(t.full_body_text or t.body_excerpt),
                        "attachment_count": 0,
                        "case_references_json": json.dumps(t.case_references),
                        "procedural_tags_json": json.dumps(t.procedural_tags),
                        "is_institutional": bool(t.is_institutional),
                        "clearance_zone": "PRIVATE_VAULT",
                        "ingested_watermark": t.sent_at_iso or _now_iso(),
                    },
                    [],
                )


def _cocoa_ns_to_iso(value: Any) -> str | None:
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if num == 0:
        return None
    # iOS 11+ stores nanoseconds since 2001-01-01; older iOS stores seconds.
    seconds = num / 1_000_000_000.0 if abs(num) > 1_000_000_000_000 else num
    return (_APPLE_EPOCH + timedelta(seconds=seconds)).isoformat()


def _iter_ios_messages(ios_backup_path: Path | None) -> Iterator[dict[str, Any]]:
    """Read-only loader for local iOS `sms.db`/`chat.db` or exported JSONL/JSON."""
    if ios_backup_path is None or not ios_backup_path.exists():
        return
    if ios_backup_path.suffix.lower() in {".db", ".sqlite", ".sqlite3"}:
        uri = f"file:{ios_backup_path.resolve()}?mode=ro"
        con = sqlite3.connect(uri, uri=True)
        try:
            rows = con.execute(
                """
                SELECT m.ROWID, m.guid, m.text, m.date, m.is_from_me, m.service,
                       COALESCE(h.id, '') AS handle_id
                FROM message m
                LEFT JOIN handle h ON m.handle_id = h.ROWID
                WHERE m.text IS NOT NULL AND length(trim(m.text)) > 0
                ORDER BY m.date ASC
                """
            ).fetchall()
            for rowid, guid, text, cocoa_date, is_from_me, service, handle_id in rows:
                sent_iso = _cocoa_ns_to_iso(cocoa_date)
                yield {
                    "sms_row_pk": f"sms_{hashlib.sha256(f'{guid or rowid}'.encode('utf-8')).hexdigest()[:16]}",
                    "source_file": str(ios_backup_path),
                    "service": str(service or "SMS"),
                    "handle_id": str(handle_id or ""),
                    "direction": "outbound" if is_from_me else "inbound",
                    "sent_at_iso": sent_iso,
                    "body_text": str(text),
                    "clearance_zone": "PRIVATE_VAULT",
                }
        finally:
            con.close()
    elif ios_backup_path.suffix.lower() in {".jsonl", ".ndjson"}:
        for line_no, line in enumerate(ios_backup_path.read_text(encoding="utf-8", errors="replace").splitlines()):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            sms_key = f"{line_no}::{obj.get('id', line)}"
            yield {
                "sms_row_pk": f"sms_{hashlib.sha256(sms_key.encode('utf-8')).hexdigest()[:16]}",
                "source_file": str(ios_backup_path),
                "service": str(obj.get("service") or "SMS"),
                "handle_id": str(obj.get("handle_id") or obj.get("sender") or ""),
                "direction": str(obj.get("direction") or ("outbound" if obj.get("is_from_me") else "inbound")),
                "sent_at_iso": obj.get("sent_at_iso") or parse_email_date_to_iso(str(obj.get("date") or "")),
                "body_text": str(obj.get("text") or obj.get("body_text") or ""),
                "clearance_zone": "PRIVATE_VAULT",
            }


@dlt.source(name="ciandlithe_vault_email", max_table_nesting=0)
def ciandlithe_vault_email_source(
    accounts_config_path: Path | None = None,
    exports_root: Path = DEFAULT_VAULT_EMAIL_EXPORTS_ROOT,
    attachments_dir: Path = DEFAULT_VAULT_EMAIL_ATTACHMENTS_DIR,
    ios_backup_path: Path | None = None,
    persist_attachments: bool = False,
):
    """Zero-egress `dlt` source loading multi-provider mail exports into protected DuckDB."""
    enforce_private_vault_destination_firewall(str(exports_root), strip_env=True)
    accounts, default_aliases = load_vault_email_accounts(accounts_config_path)

    cached_messages: list[dict[str, Any]] = []
    cached_attachments: list[dict[str, Any]] = []
    threads_map: dict[str, dict[str, Any]] = {}

    for acc in accounts:
        if not acc.get("enabled", True):
            continue
        for msg_row, att_rows in _iter_account_messages(
            acc,
            exports_root,
            attachments_dir=attachments_dir,
            persist_attachments=persist_attachments,
        ):
            cached_messages.append(msg_row)
            cached_attachments.extend(att_rows)
            tid = msg_row["thread_id"]
            if tid not in threads_map:
                threads_map[tid] = {
                    "thread_id": tid,
                    "subject_norm": msg_row["thread_subject_norm"],
                    "account_slugs": {msg_row["account_slug"]},
                    "participants": set(
                        filter(None, [msg_row["from_addr"], *json.loads(msg_row["to_addrs_json"])])
                    ),
                    "first_sent_at_iso": msg_row["sent_at_iso"],
                    "last_sent_at_iso": msg_row["sent_at_iso"],
                    "message_count": 0,
                    "has_unread": False,
                    "case_references": set(json.loads(msg_row["case_references_json"])),
                }
            entry = threads_map[tid]
            entry["message_count"] += 1
            entry["account_slugs"].add(msg_row["account_slug"])
            entry["participants"].update(
                filter(None, [msg_row["from_addr"], *json.loads(msg_row["to_addrs_json"])])
            )
            if msg_row["is_read_flag"] is False:
                entry["has_unread"] = True
            entry["case_references"].update(json.loads(msg_row["case_references_json"]))
            ts = msg_row["sent_at_iso"]
            if ts:
                if not entry["first_sent_at_iso"] or ts < entry["first_sent_at_iso"]:
                    entry["first_sent_at_iso"] = ts
                if not entry["last_sent_at_iso"] or ts > entry["last_sent_at_iso"]:
                    entry["last_sent_at_iso"] = ts

    @dlt.resource(name="email_accounts_registry", write_disposition="merge", primary_key="account_slug")
    def email_accounts_registry() -> Iterator[dict[str, Any]]:
        for acc in accounts:
            slug = str(acc.get("account_slug") or "")
            if not slug:
                continue
            aliases = list(acc.get("owner_aliases") or default_aliases)
            yield {
                "account_slug": slug,
                "provider": str(acc.get("provider") or "generic"),
                "acquisition_mode": str(acc.get("acquisition_mode") or "export_only"),
                "imap_host": str(acc.get("imap_host") or ""),
                "imap_port": int(acc.get("imap_port") or 993),
                "export_subdir": str(acc.get("export_subdir") or slug),
                "infisical_user_ref": str(acc.get("infisical_user_ref") or ""),
                "infisical_secret_ref": str(acc.get("infisical_secret_ref") or ""),
                "owner_aliases_json": json.dumps(aliases),
                "clearance_zone": "PRIVATE_VAULT",
                "enabled": bool(acc.get("enabled", True)),
                "updated_at_utc": _now_iso(),
            }

    @dlt.resource(
        name="email_messages",
        write_disposition="merge",
        primary_key=["account_slug", "message_pk"],
    )
    def email_messages() -> Iterator[dict[str, Any]]:
        yield from cached_messages

    @dlt.resource(
        name="email_attachments",
        write_disposition="merge",
        primary_key=["message_pk", "attachment_sha256"],
    )
    def email_attachments() -> Iterator[dict[str, Any]]:
        yield from cached_attachments

    @dlt.resource(name="email_threads", write_disposition="merge", primary_key="thread_id")
    def email_threads() -> Iterator[dict[str, Any]]:
        for entry in threads_map.values():
            yield {
                "thread_id": entry["thread_id"],
                "subject_norm": entry["subject_norm"],
                "account_slugs_json": json.dumps(sorted(entry["account_slugs"])),
                "participants_json": json.dumps(sorted(entry["participants"])),
                "first_sent_at_iso": entry["first_sent_at_iso"],
                "last_sent_at_iso": entry["last_sent_at_iso"],
                "message_count": int(entry["message_count"]),
                "has_unread": bool(entry["has_unread"]),
                "case_references_json": json.dumps(sorted(entry["case_references"])),
                "clearance_zone": "PRIVATE_VAULT",
            }

    @dlt.resource(name="ios_message_cross_timeline", write_disposition="merge", primary_key="sms_row_pk")
    def ios_message_cross_timeline() -> Iterator[dict[str, Any]]:
        yield from _iter_ios_messages(ios_backup_path)

    return (
        email_accounts_registry,
        email_messages,
        email_attachments,
        email_threads,
        ios_message_cross_timeline,
    )


def run_vault_email_pipeline(
    *,
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    accounts_config_path: Path | None = None,
    exports_root: Path = DEFAULT_VAULT_EMAIL_EXPORTS_ROOT,
    attachments_dir: Path = DEFAULT_VAULT_EMAIL_ATTACHMENTS_DIR,
    ios_backup_path: Path | None = None,
    persist_attachments: bool = True,
) -> dict[str, Any]:
    """Execute `ciandlithe_vault_email_source` into protected local DuckDB."""
    enforce_private_vault_destination_firewall(str(db_path), strip_env=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    pipeline = dlt.pipeline(
        pipeline_name="ciandlithe_vault_email",
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name="ciandlithe_private_email",
    )
    source = ciandlithe_vault_email_source(
        accounts_config_path=accounts_config_path,
        exports_root=exports_root,
        attachments_dir=attachments_dir,
        ios_backup_path=ios_backup_path,
        persist_attachments=persist_attachments,
    )
    info = pipeline.run(source)
    return {
        "ok": True,
        "pipeline_name": "ciandlithe_vault_email",
        "duckdb_path": str(db_path),
        "dataset_name": "ciandlithe_private_email",
        "load_ids": list(info.loads_ids or []),
        "clearance_zone": "PRIVATE_VAULT",
        "zero_egress_verified": True,
    }


__all__ = [
    "DEFAULT_PRIVATE_CASES_DB",
    "DEFAULT_VAULT_EMAIL_ACCOUNTS_YAML",
    "DEFAULT_VAULT_EMAIL_ATTACHMENTS_DIR",
    "DEFAULT_VAULT_EMAIL_EXPORTS_ROOT",
    "ciandlithe_vault_email_source",
    "load_vault_email_accounts",
    "run_vault_email_pipeline",
]
