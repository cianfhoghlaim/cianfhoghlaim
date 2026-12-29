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
import html
import mailbox
import re
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from email import policy
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pymupdf as fitz

try:
    from bs4 import BeautifulSoup
except ImportError:  # pragma: no cover - stdlib fallback always available
    BeautifulSoup = None  # type: ignore[assignment]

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
    "tdsnorthernireland.com",
    "mydepositsni.co.uk",
    "lpsni.gov.uk",
    "nihe.gov.uk",
    "housingrights.org.uk",
    "belfastcity.gov.uk",
    "ardsandnorthdown.gov.uk",
    "belfasttrust.hscni.net",
    "hscni.net",
    "sehsct.hscni.net",
    "bso.hscni.net",
    "nimdta.hscni.net",
    "health-ni.gov.uk",
    "gmc-uk.org",
    "rqia.org.uk",
    "equalityni.org",
    "lawcentreni.org",
    "adviceni.net",
    "disabilityaction.org",
    "rtb.ie",
    "threshold.ie",
    "met.police.uk",
    "policeconduct.gov.uk",
)

CASE_REF_REGEX = re.compile(
    r"\b(?:OMB-\d{4,}-[A-Z0-9]+|INT:\d{4}:\d+|QA\d{3}|"
    r"FOI[-/\s]?\d{4}[-/\s]?\d+|SAR[-/\s]?\d{4}[-/\s]?\d+|"
    r"NIPSO[-/\s]?\d{4}[-/\s]?\d+|"
    r"NI\d{7,10}|"
    r"BT\d{1,2}\s?\d[A-Z]{2}|"
    r"[ACDEFHKNPRTVWXY]\d{2}\s?[0-9ACDEFHKNPRTVWXY]{4}|"
    r"PSNI[-/\s]?(?:REF|INC|SERIAL)?[-/\s]?\d{3,10})\b",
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
    (r"deposit protection|no longer protected|tenancy deposit|TDS Northern Ireland|mydeposits", "NI Tenancy Deposit Scheme Protection / Expiry"),
    (r"unlawful eviction|refused to give.{0,20}keys|withhold.{0,20}keys|lockout|Rent \(NI\) Order", "Rent (NI) Order 1978 Art. 54 Unlawful Eviction / Lockout"),
    (r"threat to life|life is in (?:severe|imminent|immediate) (?:risk|danger)|Osman", "PSNI Threat-to-Life / Osman Duty Notice"),
    (r"Royal Victoria Hospital|\bRVH\b|head injury|brain injury|\bTBI\b|concussion|hospitalised|hospitalized", "Medical Incapacity / RVH TBI Recovery Window"),
    (r"Castle Park Medical|S\.?R\.?\s*2004(?:\s*No\.?|/)\s*140|Schedule\s*5\s*Paragraph\s*(?:15|17|20|21|107)|SPPG|Honest Broker|MCHP", "NI GMS Primary Care / SPPG / MCHP Redress"),
    (r"\bEMIS\b|VIEW_ATTACHMENT|audit trail|Sch(?:edule)?\.?\s*2.*para(?:graph)?\.?\s*17|NIMDTA|Performers?\s+List", "EHR Audit Log / DPA 2018 Sch. 2 para. 17 / Performers RO"),
    (r"reflex epilepsy|myoclonus|speech[-\s]?to[-\s]?text|auxiliary aid|34\s*dBA|Southwark\s+LBC\s+v\s+Mills|DARVO", "Neurological Reflex Epilepsy / Acoustic & Auxiliary-Aid Protection"),
    (r"\bUC50\b|\bLCWRA\b|S\.?R\.?\s*1976(?:\s*No\.?|/)\s*175|HSC/R1|\bHS200\b|NHAIS", "CTA Welfare (UC50/LCWRA) & BSO GMS Registration"),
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
    "%A, %B %d, %Y %I:%M:%S %p",
    "%A, %B %d, %Y %I:%M %p",
    "%A, %d %B %Y %H:%M:%S",
    "%A, %d %B %Y %H:%M",
    "%A, %d %B %Y %I:%M:%S %p",
    "%A, %d %B %Y %I:%M %p",
    "%a, %d %b %Y %H:%M:%S",
    "%a, %d %b %Y %H:%M",
    "%a, %b %d, %Y %I:%M %p",
    "%d %B %Y %H:%M:%S",
    "%d %B %Y %H:%M",
    "%d %B %Y %I:%M %p",
    "%d %b %Y %H:%M:%S",
    "%d %b %Y %H:%M",
    "%d %b %Y %I:%M %p",
    "%B %d, %Y %I:%M:%S %p",
    "%B %d, %Y %I:%M %p",
    "%B %d, %Y %H:%M",
    "%b %d, %Y %I:%M %p",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y %I:%M %p",
    "%d-%m-%Y %H:%M:%S",
    "%d-%m-%Y %H:%M",
    "%d-%m-%Y %I:%M %p",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%d %B %Y",
    "%d %b %Y",
    "%B %d, %Y",
    "%b %d, %Y",
)

_HEADER_DATE_PREFIX_RE = re.compile(r"^(?:Sent|Date)\s*:\s*", re.IGNORECASE)
_ON_WROTE_DATE_RE = re.compile(r"^On\s+(?P<inner>.+?)\s+wrote:\s*$", re.IGNORECASE)
_MONTH_NAME_PATTERN = (
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December|"
    r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
)
_NUMERIC_DMY_RE = re.compile(
    r"\b(?P<a>\d{1,2})[/-](?P<b>\d{1,2})[/-](?P<year>20\d{2}|19\d{2})"
    r"(?:[\s,T]+(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?(?:\s*(?P<ampm>AM|PM))?)?\b",
    re.IGNORECASE,
)
_LONG_DMY_RE = re.compile(
    rf"\b(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s+(?P<month>{_MONTH_NAME_PATTERN}),?\s+(?P<year>20\d{{2}}|19\d{{2}})"
    r"(?:(?:\s+at|\s*,)?\s+(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?(?:\s*(?P<ampm>AM|PM))?)?\b",
    re.IGNORECASE,
)
_LONG_MDY_RE = re.compile(
    rf"\b(?P<month>{_MONTH_NAME_PATTERN})\s+(?P<day>\d{{1,2}})(?:st|nd|rd|th)?,?\s+(?P<year>20\d{{2}}|19\d{{2}})"
    r"(?:(?:\s+at|\s*,)?\s+(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?(?:\s*(?P<ampm>AM|PM))?)?\b",
    re.IGNORECASE,
)
_TZ_ABBREV_RE = re.compile(r"\b(?:IST|GMT|BST|UTC|EST|EDT|CST|CDT|PST|PDT)\b", re.IGNORECASE)
_ORDINAL_DAY_RE = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)\b", re.IGNORECASE)
_HTML_BLOCK_TAGS = frozenset(
    {
        "p",
        "div",
        "br",
        "tr",
        "li",
        "ul",
        "ol",
        "table",
        "thead",
        "tbody",
        "tfoot",
        "blockquote",
        "hr",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "section",
        "article",
        "header",
        "footer",
        "pre",
    }
)
_HTML_SKIP_TAGS = frozenset({"script", "style", "noscript", "head", "svg"})


@dataclass
class EmailTurnRecord:
    """Single chronological email turn (from `.mbox`, `.eml`, or printed Outlook/Gmail PDF)."""

    turn_id: str
    source_path: str
    source_file_name: str
    source_format: str  # printed_email_pdf | eml | mbox | html_email_capture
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
    full_body_text: str = ""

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


def _build_utc_iso(
    year: int,
    month: int,
    day: int,
    hour_s: str | None = None,
    minute_s: str | None = None,
    second_s: str | None = None,
    ampm: str | None = None,
) -> str | None:
    hour = int(hour_s) if hour_s is not None else 0
    minute = int(minute_s) if minute_s is not None else 0
    second = int(second_s) if second_s is not None else 0
    if ampm:
        ap = ampm.upper()
        if ap == "PM" and hour < 12:
            hour += 12
        elif ap == "AM" and hour == 12:
            hour = 0
    try:
        dt = datetime(year, month, day, hour, minute, second, tzinfo=UTC)
        return dt.isoformat()
    except ValueError:
        return None


def _parse_month_name(name: str) -> int | None:
    normalized = name.strip().capitalize()
    if normalized == "Sept":
        normalized = "Sep"
    for fmt in ("%B", "%b"):
        try:
            return datetime.strptime(normalized, fmt).month
        except ValueError:
            continue
    return None


def parse_email_date_to_iso(raw_date: str) -> str | None:
    """Normalize email dates to ISO-8601 UTC with UK/IE day-first precedence.

    Handles:
      - RFC 2822 (`Mon, 14 Oct 2024 09:30:12 +0100`)
      - ISO-8601 (`2024-10-14`, `2024-10-14T09:30:12Z`, `2024-10-14T09:30:12+01:00`)
      - UK/IE numeric (`14/10/2024`, `14/10/2024 09:30`, `14-10-2024`)
      - Long/short month (`14 October 2024 at 09:30`, `Monday, 14 October 2024 09:30`)
      - US numeric fallback **only** when the first part is <= 12 and the second part is > 12
        (never flips valid UK/IE `DD/MM/YYYY`)
      - Outlook/Gmail printed header prefixes (`Sent:`, `Date:`, `On ... wrote:`)
    """
    text = re.sub(r"\s+", " ", (raw_date or "").strip())
    if not text:
        return None

    # Strip Outlook/Gmail printed header wrappers
    text = _HEADER_DATE_PREFIX_RE.sub("", text).strip()
    m_on = _ON_WROTE_DATE_RE.match(text)
    if m_on:
        inner = m_on.group("inner").strip()
        # Drop trailing sender (e.g. "14 Oct 2024 at 09:30, Alice <a@b.ie>")
        text = re.sub(r",\s+[^,\d]+(?:<[^>]+>)?$", "", inner).strip()

    # 1. RFC 2822
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC).isoformat()
    except Exception:
        pass

    # 2. Strict ISO-8601
    iso_candidate = text
    if iso_candidate.endswith("Z"):
        iso_candidate = f"{iso_candidate[:-1]}+00:00"
    try:
        dt = datetime.fromisoformat(iso_candidate)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC).isoformat()
    except ValueError:
        pass

    # 3. Clean timezone abbreviations, ordinals, and "at" glue for strptime
    clean = _TZ_ABBREV_RE.sub("", text).strip(" ,")
    clean = _ORDINAL_DAY_RE.sub(r"\1", clean)
    clean = re.sub(r"\bat\b", "", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\bSept\b", "Sep", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\s+", " ", clean).strip(" ,")
    for fmt in _DATE_FORMATS:
        try:
            dt = datetime.strptime(clean, fmt).replace(tzinfo=UTC)
            return dt.isoformat()
        except ValueError:
            continue

    # 4. Embedded ISO-8601 date/datetime anywhere in string
    m_iso = re.search(
        r"\b(20\d{2}|19\d{2})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?(Z|[+-]\d{2}:?\d{2})?)?\b",
        text,
    )
    if m_iso:
        tz_s = m_iso.group(7)
        if tz_s:
            norm = m_iso.group(0)
            if norm.endswith("Z"):
                norm = f"{norm[:-1]}+00:00"
            elif re.match(r".*[+-]\d{4}$", norm):
                norm = f"{norm[:-2]}:{norm[-2:]}"
            try:
                return datetime.fromisoformat(norm).astimezone(UTC).isoformat()
            except ValueError:
                pass
        built = _build_utc_iso(
            int(m_iso.group(1)),
            int(m_iso.group(2)),
            int(m_iso.group(3)),
            m_iso.group(4),
            m_iso.group(5),
            m_iso.group(6),
        )
        if built:
            return built

    # 5. UK/IE numeric DD/MM/YYYY or DD-MM-YYYY (US fallback only when second part > 12)
    m_num = _NUMERIC_DMY_RE.search(text)
    if m_num:
        a, b, year = int(m_num.group("a")), int(m_num.group("b")), int(m_num.group("year"))
        if 1 <= a <= 31 and 1 <= b <= 12:
            day, month = a, b
        elif 1 <= a <= 12 and 13 <= b <= 31:
            # Unambiguously US MM/DD/YYYY
            month, day = a, b
        else:
            day = month = 0
        if day and month:
            built = _build_utc_iso(
                year,
                month,
                day,
                m_num.group("hour"),
                m_num.group("minute"),
                m_num.group("second"),
                m_num.group("ampm"),
            )
            if built:
                return built

    # 6. Embedded long/short month DD Month YYYY or Month DD, YYYY
    for pat in (_LONG_DMY_RE, _LONG_MDY_RE):
        m_mon = pat.search(text)
        if m_mon:
            month = _parse_month_name(m_mon.group("month"))
            if month is not None:
                built = _build_utc_iso(
                    int(m_mon.group("year")),
                    month,
                    int(m_mon.group("day")),
                    m_mon.group("hour"),
                    m_mon.group("minute"),
                    m_mon.group("second"),
                    m_mon.group("ampm"),
                )
                if built:
                    return built

    return None


def parse_flexible_date(raw: str) -> str | None:
    """Best-effort parse of RFC-2822, UK/IE, Outlook, Gmail, or ISO dates to ISO-8601 UTC."""
    return parse_email_date_to_iso(raw)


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
                full_body_text=text,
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
        sent_iso = parse_email_date_to_iso(hdr["date"]) or _date_from_filename(source_file_name)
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
                full_body_text=body,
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
            sent_at_iso=parse_email_date_to_iso(date_raw),
            body_excerpt=re.sub(r"\s+", " ", body_str[:320]).strip(),
            full_body_chars=len(body_str),
            case_references=refs,
            procedural_tags=tags,
            is_institutional=sender_dom in INSTITUTIONAL_LEGAL_DOMAINS,
            page_count=1,
            full_body_text=body_str,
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
                    sent_at_iso=parse_email_date_to_iso(date_raw),
                    body_excerpt=re.sub(r"\s+", " ", body_str[:320]).strip(),
                    full_body_chars=len(body_str),
                    case_references=refs,
                    procedural_tags=tags,
                    is_institutional=sender_dom in INSTITUTIONAL_LEGAL_DOMAINS,
                    page_count=1,
                    full_body_text=body_str,
                )
            )
        except Exception:
            continue
    return turns


class _StdlibHTMLToTextParser(HTMLParser):
    """Dependency-free HTML-to-text extractor stripping script/style noise."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in _HTML_SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth == 0 and t in _HTML_BLOCK_TAGS:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _HTML_SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if self._skip_depth == 0 and t in _HTML_BLOCK_TAGS:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._parts.append(data)

    def get_text(self) -> str:
        return html.unescape("".join(self._parts))


def _html_to_clean_lines_text(raw_html: str) -> str:
    """Convert raw HTML email capture to newline-preserving clean plain text."""
    if BeautifulSoup is not None:
        soup = BeautifulSoup(raw_html, "html.parser")
        for tag in soup(list(_HTML_SKIP_TAGS)):
            tag.decompose()
        text = soup.get_text(separator="\n")
    else:
        parser = _StdlibHTMLToTextParser()
        parser.feed(raw_html)
        parser.close()
        text = parser.get_text()

    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    # Join standalone header labels split across HTML table/div lines (e.g. "From:\nAlice <a@b.ie>")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")]
    lines = [ln for ln in lines if ln]
    joined: list[str] = []
    i = 0
    while i < len(lines):
        cur = lines[i]
        if (
            re.fullmatch(r"(?:From|Sender|Sent|Date|To|Cc|Subject):", cur, re.IGNORECASE)
            and i + 1 < len(lines)
        ):
            joined.append(f"{cur} {lines[i + 1]}")
            i += 2
            continue
        joined.append(cur)
        i += 1
    return "\n".join(joined)


def parse_html_email_capture(
    html_path_or_bytes: Path | str | bytes,
    *,
    default_source_path: str = "",
) -> list[EmailTurnRecord]:
    """Parse a saved `.html` webmail/email capture into chronological `EmailTurnRecord` rows.

    Uses BeautifulSoup when installed, falling back to stdlib `html.parser` with zero
    hard external dependencies. Strips `<script>`/`<style>` noise, splits embedded header
    turns (`From:`/`Sent:`/`To:`/`Subject:` and `On ... wrote:`), normalizes dates via
    `parse_email_date_to_iso()`, and preserves non-truncated `full_body_text`.
    """
    source_path = default_source_path
    if isinstance(html_path_or_bytes, Path):
        source_path = default_source_path or str(html_path_or_bytes)
        source_file_name = html_path_or_bytes.name
        raw_html = html_path_or_bytes.read_bytes().decode("utf-8", errors="replace")
    elif isinstance(html_path_or_bytes, (bytes, bytearray)):
        source_file_name = Path(default_source_path).name if default_source_path else "capture.html"
        raw_html = bytes(html_path_or_bytes).decode("utf-8", errors="replace")
    else:
        maybe_path = Path(html_path_or_bytes) if "<" not in html_path_or_bytes else None
        if maybe_path is not None and maybe_path.is_file():
            source_path = default_source_path or str(maybe_path)
            source_file_name = maybe_path.name
            raw_html = maybe_path.read_bytes().decode("utf-8", errors="replace")
        else:
            source_file_name = Path(default_source_path).name if default_source_path else "capture.html"
            raw_html = html_path_or_bytes

    clean_text = _html_to_clean_lines_text(raw_html)
    turns = split_printed_email_pdf_text(
        clean_text,
        source_path=source_path,
        source_file_name=source_file_name,
        page_count=1,
    )
    for turn in turns:
        turn.source_format = "html_email_capture"
    return turns


__all__ = [
    "CASE_REF_REGEX",
    "INSTITUTIONAL_LEGAL_DOMAINS",
    "STATUTORY_AND_PROCEDURAL_PATTERNS",
    "EmailTurnRecord",
    "normalize_subject",
    "parse_email_date_to_iso",
    "parse_eml_file",
    "parse_flexible_date",
    "parse_html_email_capture",
    "parse_mbox_file",
    "parse_printed_email_pdf",
    "split_printed_email_pdf_text",
]
