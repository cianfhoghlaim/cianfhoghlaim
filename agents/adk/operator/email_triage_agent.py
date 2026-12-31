"""Email Triage Agent for the leabharlann email-inbox pipeline (`agents.adk.operator.email_triage_agent`).

Exposes 4 read-only tools against DuckLake + LanceDB + Pydantic v2 (`ClassifyEmail`,
`ExtractEmailThread`, `LinkEmailToResearch`) routed strictly via `MODEL_REGISTRY`.
"""
from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool
from pydantic import BaseModel, Field

from cianfhoghlaim.dlt_common import lakehouse_connection, open_lance_store
from cianfhoghlaim.model_registry import MODEL_REGISTRY

from ..litellm_agent import litellm_model

logger = logging.getLogger(__name__)


def _email_triage_model() -> str:
    """Resolve the email-triage LLM with Zone-B zero-egress default.

    Private/legal/medical email defaults to Tier-3 local Gemma 4 (:8888) unless
    ``EMAIL_TRIAGE_ALLOW_CLOUD=1`` is explicitly set (or ``EMAIL_TRIAGE_MODEL`` overrides).
    """
    override = os.environ.get("EMAIL_TRIAGE_MODEL")
    if override:
        return override
    if os.environ.get("EMAIL_TRIAGE_ALLOW_CLOUD", "").strip() == "1":
        for role in ("default", "fast"):
            try:
                return MODEL_REGISTRY.resolve("text_llm", role)
            except Exception:
                continue
        return "gemini-4-neon-aistudio"
    for role in ("local", "offline"):
        try:
            return MODEL_REGISTRY.resolve("text_llm", role)
        except Exception:
            continue
    return os.environ.get("UNSLOTH_MODEL", "unsloth/gemma-4-26B-A4B-it-GGUF")


class EmailClassificationResult(BaseModel):
    """Pydantic v2 `ClassifyEmail` result — 9-label enum + confidence + urgency."""

    class_label: str = Field(
        description=(
            "One of the 9 EmailClass labels: legal_case, medical_access, "
            "academic_admin, personal_correspondence, institutional_correspondence, "
            "spam_or_marketing, newsletter, automated_notification, other"
        )
    )
    confidence: float = Field(description="LLM self-rated confidence 0.0-1.0")
    urgency_score: float = Field(description="Reply urgency 0.0-1.0")
    summary_5_words: str = Field(description="<=5 word summary of the email")
    suggested_action: str = Field(description="1-sentence suggested next step")


class EmailThreadSummary(BaseModel):
    """Pydantic v2 `ExtractEmailThread` result — typed thread metadata."""

    participants: list[str] = Field(description="Distinct human participants")
    topic_summary: str = Field(description="1-2 sentence topic summary")
    action_items: list[str] = Field(description="Ordered action items")
    decision_points: list[str] = Field(description="Ordered decisions taken")
    dates_mentioned: list[str] = Field(description="ISO 8601 dates mentioned")
    key_quotes: list[str] = Field(description="3-5 verbatim quotes (max 200 chars)")


class ResearchLink(BaseModel):
    """Pydantic v2 `LinkEmailToResearch` result — a single Gemini PDF link."""

    linked_pdf_id: str = Field(description="The `pdf_id` of the linked Gemini PDF")
    link_reason: str = Field(description="1-sentence reason for the link")
    link_confidence: float = Field(description="LLM confidence 0.0-1.0")
    snippet: str = Field(description="<=200 char quote from the email body")


class ThreadSummary(BaseModel):
    """A single thread row for the loose-threads table."""

    thread_id: str = Field(description="Canonical thread id (account/thread-...)")
    account: str = Field(description="Email account key (dkit_ie, gmail_personal, ...)")
    subject: str = Field(description="Thread subject (normalised)")
    structured_class: str = Field(description="Pydantic v2 `class_label` from ClassifyEmail")
    urgency_score: float = Field(description="Max urgency across thread messages")
    last_message_at: str = Field(description="ISO 8601 timestamp of last message")
    days_idle: int = Field(description="Days since the user last replied")
    participant_count: int = Field(description="Distinct participants in the thread")
    message_count: int = Field(description="Total messages in the thread")


try:
    from schemas_src import extractors as structured_extractors

    HAS_STRUCTURED_SCHEMAS = True
except ImportError:
    structured = None  # type: ignore[assignment]
    HAS_STRUCTURED_SCHEMAS = False


def _open_duckdb(read_only: bool = True) -> Any:
    """Open DuckDB/DuckLake handle via `DUCKDB_PATH` or `lakehouse_connection` fallback."""
    explicit = os.getenv("DUCKDB_PATH")
    if explicit and Path(explicit).exists():
        try:
            import duckdb

            return duckdb.connect(str(explicit), read_only=read_only)
        except Exception as exc:
            logger.debug("Explicit DUCKDB_PATH connect failed: %s", exc)
    try:
        ctx = lakehouse_connection(attach_lance=False, attach_lake=True, read_only=read_only)
        return ctx.__enter__()
    except Exception as exc:
        logger.debug("lakehouse_connection unavailable for email_triage: %s", exc)
        return None


def _load_thread_rows(conn: Any, thread_id: str) -> list[dict[str, Any]]:
    if conn is None:
        return []
    cols = (
        "account",
        "thread_id",
        "message_id",
        "sender",
        "recipients",
        "subject",
        "date_iso",
        "body_excerpt",
        "structured_class",
        "structured_urgency",
    )
    for table in ("ducklake_cianfhoghlaim.inbox_index", "lake.cianfhoghlaim.inbox_index", "inbox_index"):
        sql = (
            "SELECT account, thread_id, message_id, sender, recipients, "
            "       subject, date_iso, body_excerpt, structured_class, structured_urgency "
            f"FROM {table} WHERE thread_id = ? ORDER BY date_iso ASC"
        )
        try:
            rows = conn.execute(sql, [thread_id]).fetchall()
            return [dict(zip(cols, r, strict=False)) for r in rows]
        except Exception:
            continue
    return []


async def classify_email_thread(thread_id: str) -> EmailClassificationResult:
    """Classify a single email thread into 1 of 9 `EmailClass` labels."""
    conn = _open_duckdb()
    rows = _load_thread_rows(conn, thread_id)
    if not rows:
        return EmailClassificationResult(
            class_label="other",
            confidence=0.0,
            urgency_score=0.0,
            summary_5_words="no data",
            suggested_action="Run leabharlann_inbox_raw first",
        )
    first = rows[0]
    sender_domain = (first.get("sender") or "").split("@")[-1] or "unknown"
    recipient_domain = (first.get("recipients") or "").split("@")[-1] or "unknown"
    if not HAS_STRUCTURED_SCHEMAS or structured is None:
        return EmailClassificationResult(
            class_label=first.get("structured_class") or "other",
            confidence=0.5,
            urgency_score=float(first.get("structured_urgency") or 0.0),
            summary_5_words="(structured offline)",
            suggested_action="Run `uv run python -m schemas_src.cli lint` to enable Pydantic v2 classification",
        )
    try:
        result = structured_extractors.ClassifyEmail(
            email_subject=first.get("subject") or "",
            email_body=first.get("body_excerpt") or "",
            sender_domain=sender_domain,
            recipient_domain=recipient_domain,
        )
    except Exception as exc:
        logger.warning("Pydantic v2 ClassifyEmail failed for %s: %s", thread_id, exc)
        return EmailClassificationResult(
            class_label="other",
            confidence=0.0,
            urgency_score=0.0,
            summary_5_words="structured error",
            suggested_action=str(exc)[:200],
        )
    label = getattr(result, "class_label", "other")
    if hasattr(label, "value"):
        label = label.value
    return EmailClassificationResult(
        class_label=str(label),
        confidence=float(getattr(result, "confidence", 0.0) or 0.0),
        urgency_score=float(getattr(result, "urgency_score", 0.0) or 0.0),
        summary_5_words=getattr(result, "summary_5_words", "") or "",
        suggested_action=getattr(result, "suggested_action", "") or "",
    )


EMAIL_SYSTEM1_LOCAL_URL = os.environ.get(
    "LOCAL_SYSTEM1_URL", "http://127.0.0.1:8892/v1/systemone"
)
EMAIL_SYSTEM2_LOCAL_URL = os.environ.get(
    "UNSLOTH_BASE_URL", "http://127.0.0.1:8888/v1"
)
EMAIL_CLASSES: tuple[str, ...] = (
    "legal_case",
    "medical_access",
    "academic_admin",
    "personal_correspondence",
    "institutional_correspondence",
    "spam_or_marketing",
    "newsletter",
    "automated_notification",
    "other",
)
_NON_ACTIONABLE_CLASSES = frozenset(
    {"spam_or_marketing", "newsletter", "automated_notification"}
)


def system1_prefilter_email_thread(
    subject: str,
    body_excerpt: str,
    *,
    local_system1_url: str = EMAIL_SYSTEM1_LOCAL_URL,
    local_escalation_url: str = EMAIL_SYSTEM2_LOCAL_URL,
    noul_no_max: float = 0.30,
    noul_yes_min: float = 0.70,
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Zone-B air-gapped tri-band System-1 pre-filter for personal/legal/medical mail.

    Calls ONLY the local ``:8892/v1/systemone`` endpoint with ``trust_env=False``
    (zero cloud egress). Uncertain or sensitive threads escalate ONLY to local
    Unsloth Studio Gemma 4 (``:8888/v1``).
    """
    state = f"Subject: {subject}\nBody: {(body_excerpt or '')[:2000]}"
    questions = {
        "is_actionable_human_correspondence": {
            "type": "noul",
            "instructions": (
                "Is this email actionable human correspondence (rather than a "
                "newsletter, marketing blast, or automated notification)?"
            ),
        },
        "email_class": {
            "type": "choice",
            "instructions": "Classify this email thread.",
            "criteria": {label: label.replace("_", " ") for label in EMAIL_CLASSES},
        },
        "urgency": {
            "type": "score",
            "instructions": "Rate reply urgency.",
            "criteria": [
                "No reply or low urgency",
                "Routine follow-up within a week",
                "Time-sensitive legal, medical, or academic deadline",
            ],
        },
    }
    try:
        import httpx

        with httpx.Client(timeout=timeout, trust_env=False) as client:
            resp = client.post(
                local_system1_url,
                json={
                    "model": "pplx-decider-flash",
                    "state": state,
                    "questions": questions,
                },
            )
            resp.raise_for_status()
            answers = resp.json().get("answers", {})
        p_actionable = float(
            (answers.get("is_actionable_human_correspondence") or {}).get("noul", 0.5)
        )
        email_class = str((answers.get("email_class") or {}).get("choice", "other"))
        urgency = float((answers.get("urgency") or {}).get("score", 0.0))
        is_sensitive = email_class in ("legal_case", "medical_access")
        in_uncertain_band = noul_no_max < p_actionable < noul_yes_min
        skipped = (
            not is_sensitive
            and p_actionable <= noul_no_max
            and email_class in _NON_ACTIONABLE_CLASSES
        )
        return {
            "is_actionable_human_correspondence": p_actionable >= noul_yes_min,
            "p_actionable": p_actionable,
            "email_class": email_class,
            "urgency": urgency,
            "jev_backend": "local_systemone_zone_b",
            "local_system1_url": local_system1_url,
            "local_escalation_url": local_escalation_url,
            "escalate_to_local_gemma4": is_sensitive or in_uncertain_band,
            "skipped_by_system1": skipped,
        }
    except Exception as exc:
        logger.debug("Zone-B local System-1 email prefilter unavailable: %s", exc)
        return {
            "is_actionable_human_correspondence": True,
            "p_actionable": 0.5,
            "email_class": "other",
            "urgency": 0.0,
            "jev_backend": "offline_zone_b_fallback",
            "local_system1_url": local_system1_url,
            "local_escalation_url": local_escalation_url,
            "escalate_to_local_gemma4": True,
            "skipped_by_system1": False,
        }


async def summarise_thread(
    thread_id: str,
    max_chars: int = 500,
    *,
    use_system1_prefilter: bool = False,
) -> str:
    """Summarise an email thread via Pydantic v2 `ExtractEmailThread`."""
    conn = _open_duckdb()
    rows = _load_thread_rows(conn, thread_id)
    if not rows:
        return f"(no messages for thread {thread_id})"
    if use_system1_prefilter:
        gate = system1_prefilter_email_thread(
            subject=str(rows[0].get("subject") or ""),
            body_excerpt=str(rows[0].get("body_excerpt") or ""),
        )
        if gate["skipped_by_system1"]:
            return (
                f"(skipped non-actionable thread {thread_id}: "
                f"class={gate['email_class']}, p={gate['p_actionable']:.2f}, "
                f"backend={gate['jev_backend']})"
            )
    if not HAS_STRUCTURED_SCHEMAS or structured is None:
        return f"Thread {thread_id}: {len(rows)} message(s); Pydantic v2 ExtractEmailThread offline."
    messages = [
        f"From: {r.get('sender', '')}\nDate: {r.get('date_iso', '')}\nBody: {str(r.get('body_excerpt', ''))[:2000]}"
        for r in rows
    ]
    try:
        thread = structured_extractors.ExtractEmailThread(
            thread_messages=messages,
            thread_subject=rows[0].get("subject") or "",
        )
    except Exception as exc:
        logger.warning("Pydantic v2 ExtractEmailThread failed for %s: %s", thread_id, exc)
        return f"(Pydantic v2 error: {exc})"
    topic = getattr(thread, "topic_summary", "") or ""
    actions = getattr(thread, "action_items", []) or []
    action_str = "; ".join(actions[:3]) if actions else ""
    summary = f"{topic} Actions: {action_str}".strip() if action_str else topic
    return summary[:max_chars]


async def link_thread_to_research(thread_id: str, k: int = 5) -> list[ResearchLink]:
    """Link an email thread to the top-k Gemini Deep Research PDFs via LanceDB + Pydantic v2."""
    conn = _open_duckdb()
    rows = _load_thread_rows(conn, thread_id)
    if not rows or not HAS_STRUCTURED_SCHEMAS or structured is None:
        return []
    body_excerpt = str(rows[0].get("body_excerpt") or "").strip()
    if not body_excerpt:
        return []

    candidates: list[dict[str, str]] = []
    try:
        db = open_lance_store()
        names = set(db.table_names())
        target_tbl = (
            "cianfhoghlaim_gemini_deep_research"
            if "cianfhoghlaim_gemini_deep_research" in names
            else ("cianfhoghlaim_extracted_chunks" if "cianfhoghlaim_extracted_chunks" in names else "")
        )
        if target_tbl:
            tbl = db.open_table(target_tbl)
            from cocoindex_flows._shared.embedder import EmbeddingGemma2Embedder

            vec = [float(x) for x in EmbeddingGemma2Embedder().embed(body_excerpt[:512])]
            cols = set(tbl.schema.names)
            vec_col = "vector" if "vector" in cols else "embedding"
            rs = tbl.search(vec, vector_column_name=vec_col).limit(k).to_list()
            for hit in rs:
                candidates.append(
                    {
                        "pdf_id": str(hit.get("pdf_id") or hit.get("doc_id") or hit.get("id") or ""),
                        "pdf_title": str(hit.get("title") or hit.get("pdf_title") or ""),
                        "pdf_summary": str(hit.get("summary") or hit.get("chunk_text") or hit.get("content") or "")[:500],
                    }
                )
    except Exception as exc:
        logger.debug("LanceDB candidate read skipped: %s", exc)

    if not candidates:
        return []
    try:
        results = structured_extractors.LinkEmailToResearch(
            email_body=body_excerpt[:8000],
            candidate_pdfs=candidates,
        )
    except Exception as exc:
        logger.warning("Pydantic v2 LinkEmailToResearch failed for %s: %s", thread_id, exc)
        return []
    return [
        ResearchLink(
            linked_pdf_id=str(getattr(r, "linked_pdf_id", "")),
            link_reason=str(getattr(r, "link_reason", "")),
            link_confidence=float(getattr(r, "link_confidence", 0.0) or 0.0),
            snippet=str(getattr(r, "snippet", "")),
        )
        for r in (results or [])
    ]


async def find_loose_threads(account: str, days_idle_min: int = 7) -> list[ThreadSummary]:
    """Find threads where the user has not replied in >= `days_idle_min` days."""
    conn = _open_duckdb()
    if conn is None:
        return []
    cols = (
        "thread_id",
        "account",
        "subject",
        "structured_class",
        "urgency_score",
        "last_message_at",
        "message_count",
    )
    rows: list[Any] = []
    for prefix in ("ducklake_cianfhoghlaim", "lake.cianfhoghlaim"):
        sql = (
            "SELECT t.thread_id, t.account, t.subject, "
            "       MAX(i.structured_class) AS structured_class, "
            "       MAX(i.structured_urgency) AS urgency_score, "
            "       MAX(i.date_iso) AS last_message_at, "
            "       COUNT(DISTINCT i.message_id) AS message_count "
            f"FROM {prefix}.inbox_threads t "
            f"JOIN {prefix}.inbox_index i ON i.thread_id = t.thread_id "
            "WHERE t.account = ? "
            "  AND t.last_user_reply_at IS NOT NULL "
            "  AND DATE_DIFF('day', CAST(t.last_user_reply_at AS DATE), CAST(CURRENT_DATE AS DATE)) >= ? "
            "GROUP BY t.thread_id, t.account, t.subject "
            "ORDER BY urgency_score DESC, last_message_at ASC"
        )
        try:
            rows = conn.execute(sql, [account, int(days_idle_min)]).fetchall()
            break
        except Exception:
            continue

    out: list[ThreadSummary] = []
    today = datetime.now(tz=UTC).date()
    for r in rows:
        d = dict(zip(cols, r, strict=False))
        last_iso = str(d.get("last_message_at") or "")
        try:
            last_date = datetime.fromisoformat(last_iso.replace("Z", "+00:00")).date()
        except (TypeError, ValueError):
            last_date = today
        out.append(
            ThreadSummary(
                thread_id=str(d.get("thread_id") or ""),
                account=str(d.get("account") or account),
                subject=str(d.get("subject") or ""),
                structured_class=str(d.get("structured_class") or "other"),
                urgency_score=float(d.get("urgency_score") or 0.0),
                last_message_at=last_iso,
                days_idle=(today - last_date).days,
                participant_count=0,
                message_count=int(d.get("message_count") or 0),
            )
        )
    return out


classify_email_thread_tool = FunctionTool(func=classify_email_thread)
summarise_thread_tool = FunctionTool(func=summarise_thread)
link_thread_to_research_tool = FunctionTool(func=link_thread_to_research)
find_loose_threads_tool = FunctionTool(func=find_loose_threads)

email_triage_agent = LlmAgent(
    name="email_triage",
    model=litellm_model(_email_triage_model()),
    description=(
        "Triage a personal inbox across 4 accounts (DKIT.ie Microsoft 365, 2 Gmail, Hotmail). "
        "Classifies each thread into 1 of 9 EmailClass labels, summarises loose threads, and "
        "links legal / medical threads to Gemini Deep Research PDFs."
    ),
    instruction=(
        "You are the `email_triage` agent on the Cianfhoghlaim stack. Use "
        "`find_loose_threads`, `summarise_thread`, `classify_email_thread`, and "
        "`link_thread_to_research` (all read-only; traced via Langfuse). "
        "CRITICAL ZONE-B PRIVACY RULE: Personal, legal, and medical emails are "
        "zero-egress vault material — NEVER send raw email bodies, sender PII, or "
        "`stedding/` vault contents to external cloud LLMs; default to Tier-3 local "
        "Gemma 4 (:8888) and local System-1 (:8892) unless cloud egress is explicitly opted in."
    ),
    tools=[
        classify_email_thread_tool,
        summarise_thread_tool,
        link_thread_to_research_tool,
        find_loose_threads_tool,
    ],
    output_key="email_triage_response",
)

try:
    from ..callbacks.citation_callbacks import (
        collect_education_sources_callback,
        format_education_citations_callback,
    )

    if hasattr(email_triage_agent, "after_tool_callback"):
        email_triage_agent.after_tool_callback = collect_education_sources_callback
    if hasattr(email_triage_agent, "before_model_callback"):
        email_triage_agent.before_model_callback = format_education_citations_callback
except ImportError:
    pass

__all__ = [
    "EMAIL_CLASSES",
    "EMAIL_SYSTEM1_LOCAL_URL",
    "EMAIL_SYSTEM2_LOCAL_URL",
    "HAS_STRUCTURED_SCHEMAS",
    "EmailClassificationResult",
    "EmailThreadSummary",
    "ResearchLink",
    "ThreadSummary",
    "classify_email_thread",
    "classify_email_thread_tool",
    "email_triage_agent",
    "find_loose_threads",
    "find_loose_threads_tool",
    "link_thread_to_research",
    "link_thread_to_research_tool",
    "summarise_thread",
    "summarise_thread_tool",
    "system1_prefilter_email_thread",
]
