"""Unified Email & Printed-Email-PDF Correspondence Parser (RFC-5322 + Outlook/Gmail PDFs).

Generalizes email thread reconstruction across:
  1. `.mbox` archives (Mailcow / Google Takeout)
  2. Individual `.eml` files
  3. Printed Email Thread PDFs (`Outlook.pdf`, `Gmail - Re- ... .pdf`, `PSA Email ... .pdf`,
     `Automatic reply- Case Number- OMB-... .pdf`) — splitting multi-message quoted chains
     (`From: / Sent: / To: / Cc: / Subject:` and `On <date>, <sender> wrote:`) into ordered
     chronological `EmailTurnRecord` rows!

Zero external cloud API calls — executes 100% locally on disk.
"""
from __future__ import annotations

import email
import hashlib
import mailbox
import re
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from email import policy
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

import pymupdf as fitz

# Institutional & statutory sender domains (Ireland, Northern Ireland, Great Britain)
INSTITUTIONAL_LEGAL_DOMAINS: tuple[str, ...] = (
    "universityofgalway.ie",
    "nuigalway.ie",
    "ombudsman.ie",
    "nipso.org.uk",
    "dkit.ie",
    "qub.ac.uk",
    "ucl.ac.uk",
    "teachingcouncil.ie",
    "hse.ie",
    "gov.ie",
    "welfare.ie",
    "courts.ie",
    "wrc.ie",
    "ihrec.ie",
    "dataprotection.ie",
    "ico.org.uk",
    "psni.police.uk",
    "garda.ie",
)

CASE_REF_REGEX = re.compile(
    r"\b(?:OMB-\d{4,}-[A-Z0-9]+|INT:\d{4}:\d+|QA\d{3}|"
    r"FOI[-/\s]?\d{4}[-/\s]?\d+|SAR[-/\s]?\d{4}[-/\s]?\d+|"
    r"NIPSO[-/\s]?\d{4}[-/\s]?\d+)\b",
    re.IGNORECASE,
)

STATUTORY_AND_PROCEDURAL_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bQA611\b|Student Complaints? Procedure", "University of Galway QA611 Complaints Procedure"),
    (r"\bEqual Status Acts?\b|reasonable accommodation", "Equal Status Acts 2000-2018 (Reasonable Accommodation)"),
    (r"\bDisability Act\b|disability support|disability advisor", "Disability Act 2005 / Statutory Disability Support"),
    (r"\bUniversities Act\b", "Universities Act 1997"),
    (r"\bEquality Act\s*2010\b|Disability Discrimination Act", "UK Equality Act 2010 / NI DDA 1995"),
    (r"\bGDPR\b|Article\s+15|Subject Access Request|\bSAR\b|Data Protection", "GDPR / Data Protection Act 2018"),
    (r"\bFOI\b|Freedom of Information", "Freedom of Information Act 2014"),
    (r"\bOmbudsman\b|\bNIPSO\b", "Ombudsman / NIPSO Administrative Review"),
    (r"\bsuspension\b|\bdisciplinary\b|\bcode of conduct\b|natural justice", "Student Disciplinary / Procedural Fairness"),
    (r"\bTeaching Council\b|\bPME\b|\bMGO\b", "Teaching Council / PME Admissions Criteria"),
)

# Outlook / Exchange / Gmail / Apple Mail PDF header boundary pattern
_OUTLOOK_HEADER_BLOCK_RE = re.compile(
    r"(?m)^(?:From|Sender):\s*(?P<from>.+?)\s*\n"
    r"(?:Sent|Date):\s*(?P<date>.+?)\s*\n"
    r"(?:To:\s*(?P<to>.+?)\s*\n)?"
    r"(?:Cc:\s*(?P<cc>.+?)\s*\n)?"
    r"(?:Subject:\s*(?P<subject>.+?)\s*\n)?",
    re.IGNORECASE,
)

_GMAIL_ON_WROTE_RE = re.compile(
    r"(?m)^On\s+(?P<date>(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[^,\n]*,\s+[^,\n]+?(?:\s+at\s+[\d:]+\s*(?:AM|PM)?)?)\s*,?\s+(?P<from>.+?)\s+wrote:\s*$",
    re.IGNORECASE,
)

_EMAIL_ADDR_RE = re.compile(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}")
_SUBJECT_PREFIX_RE = re.compile(r"^(?:(?:re|fwd|fw)\s*[:\-]\s*)+", re.IGNORECASE)

_DATE_FORMATS: tuple[str, ...] = (
    "%A, %B %d, %Y %I:%M %p",
    "%A, %d %B %Y %H:%M",
    "%A, %d %B %Y %I:%M %p",
    "%d %B %Y %H:%M",
    "%d %b %Y %H:%M",
    "%B %d, %Y %I:%M %p",
    "%d/%m/%Y %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d",
    "%d %B %Y",
    "%B %d, %Y",
)


@dataclass
class EmailTurnRecord:
    """Single chronological email turn (from `.mbox`, `.eml`, or printed Outlook/Gmail PDF)."""

    turn_id: str
    source_path: str
    source_file_name: str
    source_format: str  # printed_email_pdf | eml | mbox
    turn_index: int
    thread_subject_norm: str
    raw_subject: str
    sender: str
    sender_domain: str
    recipients: list[str] = field(default_factory=list)
    sent_at_raw: str = ""
    sent_at_iso: str | None = None
    body_excerpt: str = ""
    full_body_chars: int = 0
    case_references: list[str] = field(default_factory=list)
    procedural_tags: list[str] = field(default_factory=list)
    is_institutional: bool = False
    page_count: int = 1

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalize_subject(raw: str) -> str:
    cleaned = _SUBJECT_PREFIX_RE.sub("", raw.strip())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or "(no subject)"


def extract_domain(header_val: str) -> str:
    m = _EMAIL_ADDR_RE.search(header_val or "")
    if not m:
        return ""
    return m.group(0).split("@", 1)[1].lower()


def parse_flexible_date(raw: str) -> str | None:
    """Best-effort parse of RFC-2822, Outlook, Gmail, or ISO dates to ISO-8601 UTC."""
    text = re.sub(r"\s+", " ", (raw or "").strip())
    if not text:
        return None
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC).isoformat()
    except Exception:
        pass
    # Strip timezone abbreviations like IST, GMT, BST, UTC
    clean = re.sub(r"\b(?:IST|GMT|BST|UTC|EST|PST)\b", "", text).strip(" ,")
    clean = re.sub(r"\bat\b", "", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\s+", " ", clean).strip()
    for fmt in _DATE_FORMATS:
        try:
            dt = datetime.strptime(clean, fmt).replace(tzinfo=UTC)
            return dt.isoformat()
        except ValueError:
            continue
    # Fallback: match DD Month YYYY or YYYY-MM-DD anywhere in string
    m_iso = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    if m_iso:
        return f"{m_iso.group(1)}T00:00:00+00:00"
    m_dmy = re.search(
        r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(20\d{2})\b",
        text,
        re.IGNORECASE,
    )
    if m_dmy:
        for fmt in ("%d %B %Y", "%d %b %Y"):
            try:
                dt = datetime.strptime(f"{m_dmy.group(1)} {m_dmy.group(2)} {m_dmy.group(3)}", fmt).replace(tzinfo=UTC)
                return dt.isoformat()
            except ValueError:
                continue
    return None


def _detect_tags_and_refs(text: str, filename: str = "") -> tuple[list[str], list[str]]:
    blob = f"{filename}\n{text}"
    refs = sorted({m.group(0).upper() for m in CASE_REF_REGEX.finditer(blob)})
    tags: list[str] = []
    for pat, label in STATUTORY_AND_PROCEDURAL_PATTERNS:
        if re.search(pat, blob, re.IGNORECASE):
            tags.append(label)
    return refs, tags


def _date_from_filename(name: str) -> str | None:
    m1 = re.search(r"\b(\d{2})_(\d{2})_(\d{2})\b", name)
    if m1:
        dd, mm, yy = int(m1.group(1)), int(m1.group(2)), int(m1.group(3))
        if 1 <= dd <= 31 and 1 <= mm <= 12:
            return f"20{yy:02d}-{mm:02d}-{dd:02d}T00:00:00+00:00"
    m2 = re.search(
        r"\b(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|January|February|March|April|June|July|August|September|October|November|December)\s+(20\d{2})\b",
        name,
        re.IGNORECASE,
    )
    if m2:
        return parse_flexible_date(f"{m2.group(1)} {m2.group(2)} {m2.group(3)}")
    return None


def split_printed_email_pdf_text(
    text: str,
    *,
    source_path: str,
    source_file_name: str,
    page_count: int = 1,
) -> list[EmailTurnRecord]:
    """Split a printed Outlook / Gmail / Apple Mail PDF into chronological email turns."""
    matches: list[dict[str, Any]] = []
    for m in _OUTLOOK_HEADER_BLOCK_RE.finditer(text):
        matches.append(
            {
                "start": m.start(),
                "end": m.end(),
                "from": (m.group("from") or "").strip(),
                "date": (m.group("date") or "").strip(),
                "to": (m.group("to") or "").strip(),
                "cc": (m.group("cc") or "").strip(),
                "subject": (m.group("subject") or "").strip(),
            }
        )

    if not matches:
        for m in _GMAIL_ON_WROTE_RE.finditer(text):
            matches.append(
                {
                    "start": m.start(),
                    "end": m.end(),
                    "from": (m.group("from") or "").strip(),
                    "date": (m.group("date") or "").strip(),
                    "to": "",
                    "cc": "",
                    "subject": Path(source_file_name).stem,
                }
            )

    turns: list[EmailTurnRecord] = []
    default_subject = Path(source_file_name).stem

    if not matches:
        refs, tags = _detect_tags_and_refs(text, source_file_name)
        dt_iso = _date_from_filename(source_file_name) or parse_flexible_date(text[:400])
        sender_dom = extract_domain(text[:800])
        tid = hashlib.sha256(f"{source_path}::0".encode()).hexdigest()[:16]
        turns.append(
            EmailTurnRecord(
                turn_id=tid,
                source_path=source_path,
                source_file_name=source_file_name,
                source_format="printed_email_pdf",
                turn_index=0,
                thread_subject_norm=normalize_subject(default_subject),
                raw_subject=default_subject,
                sender=sender_dom or "unknown",
                sender_domain=sender_dom,
                recipients=[],
                sent_at_raw=dt_iso or "",
                sent_at_iso=dt_iso,
                body_excerpt=re.sub(r"\s+", " ", text[:320]).strip(),
                full_body_chars=len(text),
                case_references=refs,
                procedural_tags=tags,
                is_institutional=sender_dom in INSTITUTIONAL_LEGAL_DOMAINS,
                page_count=page_count,
            )
        )
        return turns

    for idx, hdr in enumerate(matches):
        body_end = matches[idx + 1]["start"] if idx + 1 < len(matches) else len(text)
        body = text[hdr["end"] : body_end].strip()
        raw_subj = hdr["subject"] or default_subject
        sender = hdr["from"]
        sender_dom = extract_domain(sender)
        recips = _EMAIL_ADDR_RE.findall(f"{hdr['to']} {hdr['cc']}")
        sent_iso = parse_flexible_date(hdr["date"]) or _date_from_filename(source_file_name)
        refs, tags = _detect_tags_and_refs(f"{raw_subj}\n{body}", source_file_name)
        tid = hashlib.sha256(f"{source_path}::{idx}::{hdr['date']}".encode()).hexdigest()[:16]
        turns.append(
            EmailTurnRecord(
                turn_id=tid,
                source_path=source_path,
                source_file_name=source_file_name,
                source_format="printed_email_pdf",
                turn_index=idx,
                thread_subject_norm=normalize_subject(raw_subj),
                raw_subject=raw_subj,
                sender=sender[:180],
                sender_domain=sender_dom,
                recipients=recips[:12],
                sent_at_raw=hdr["date"][:80],
                sent_at_iso=sent_iso,
                body_excerpt=re.sub(r"\s+", " ", body[:320]).strip(),
                full_body_chars=len(body),
                case_references=refs,
                procedural_tags=tags,
                is_institutional=(
                    sender_dom in INSTITUTIONAL_LEGAL_DOMAINS
                    or any(r.split("@")[-1].lower() in INSTITUTIONAL_LEGAL_DOMAINS for r in recips)
                ),
                page_count=page_count,
            )
        )

    # Sort chronologically oldest -> newest when timestamps are available
    turns.sort(key=lambda t: (t.sent_at_iso or "9999-12-31", -t.turn_index))
    return turns


def parse_printed_email_pdf(path: Path) -> list[EmailTurnRecord]:
    """Extract text from a printed email PDF with PyMuPDF and split into chronological turns."""
    doc = fitz.open(str(path))
    try:
        pages = [page.get_text("text") for page in doc]
        page_count = len(doc)
    finally:
        doc.close()
    full_text = "\n".join(pages)
    return split_printed_email_pdf_text(
        full_text,
        source_path=str(path),
        source_file_name=path.name,
        page_count=page_count,
    )


def parse_eml_file(path: Path) -> list[EmailTurnRecord]:
    """Parse a single RFC-5322 `.eml` file into an `EmailTurnRecord`."""
    raw = path.read_bytes()
    msg = email.message_from_bytes(raw, policy=policy.default)
    sender = str(msg.get("From", "")).strip()
    sender_dom = extract_domain(sender)
    raw_subj = str(msg.get("Subject", path.stem)).strip()
    date_raw = str(msg.get("Date", "")).strip()
    recips = _EMAIL_ADDR_RE.findall(f"{msg.get('To', '')} {msg.get('Cc', '')}")
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                try:
                    body = part.get_content()
                    break
                except Exception:
                    pass
    else:
        try:
            body = msg.get_content()
        except Exception:
            body = ""
    body_str = str(body or "")
    refs, tags = _detect_tags_and_refs(f"{raw_subj}\n{body_str}", path.name)
    tid = hashlib.sha256(f"{path}::{date_raw}::{raw_subj}".encode()).hexdigest()[:16]
    return [
        EmailTurnRecord(
            turn_id=tid,
            source_path=str(path),
            source_file_name=path.name,
            source_format="eml",
            turn_index=0,
            thread_subject_norm=normalize_subject(raw_subj),
            raw_subject=raw_subj,
            sender=sender[:180],
            sender_domain=sender_dom,
            recipients=recips[:12],
            sent_at_raw=date_raw[:80],
            sent_at_iso=parse_flexible_date(date_raw),
            body_excerpt=re.sub(r"\s+", " ", body_str[:320]).strip(),
            full_body_chars=len(body_str),
            case_references=refs,
            procedural_tags=tags,
            is_institutional=sender_dom in INSTITUTIONAL_LEGAL_DOMAINS,
            page_count=1,
        )
    ]


def parse_mbox_file(path: Path, *, limit: int = 500) -> list[EmailTurnRecord]:
    """Stream an `.mbox` archive into `EmailTurnRecord` rows (LBYL safe)."""
    turns: list[EmailTurnRecord] = []
    try:
        mbox = mailbox.mbox(str(path))
    except (OSError, mailbox.Error):
        return turns
    for idx, msg in enumerate(mbox):
        if idx >= limit:
            break
        try:
            sender = str(msg.get("From", "")).strip()
            sender_dom = extract_domain(sender)
            raw_subj = str(msg.get("Subject", "(no subject)")).strip()
            date_raw = str(msg.get("Date", "")).strip()
            recips = _EMAIL_ADDR_RE.findall(f"{msg.get('To', '')} {msg.get('Cc', '')}")
            payload = msg.get_payload(decode=True)
            body_str = payload.decode("utf-8", errors="replace") if isinstance(payload, bytes) else str(payload or "")
            refs, tags = _detect_tags_and_refs(f"{raw_subj}\n{body_str[:2000]}", path.name)
            tid = hashlib.sha256(f"{path}::{idx}::{date_raw}".encode()).hexdigest()[:16]
            turns.append(
                EmailTurnRecord(
                    turn_id=tid,
                    source_path=str(path),
                    source_file_name=path.name,
                    source_format="mbox",
                    turn_index=idx,
                    thread_subject_norm=normalize_subject(raw_subj),
                    raw_subject=raw_subj,
                    sender=sender[:180],
                    sender_domain=sender_dom,
                    recipients=recips[:12],
                    sent_at_raw=date_raw[:80],
                    sent_at_iso=parse_flexible_date(date_raw),
                    body_excerpt=re.sub(r"\s+", " ", body_str[:320]).strip(),
                    full_body_chars=len(body_str),
                    case_references=refs,
                    procedural_tags=tags,
                    is_institutional=sender_dom in INSTITUTIONAL_LEGAL_DOMAINS,
                    page_count=1,
                )
            )
        except Exception:
            continue
    return turns


__all__ = [
    "CASE_REF_REGEX",
    "INSTITUTIONAL_LEGAL_DOMAINS",
    "STATUTORY_AND_PROCEDURAL_PATTERNS",
    "EmailTurnRecord",
    "normalize_subject",
    "parse_eml_file",
    "parse_flexible_date",
    "parse_mbox_file",
    "parse_printed_email_pdf",
    "split_printed_email_pdf_text",
]
