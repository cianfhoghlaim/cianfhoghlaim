"""Pure-Python deduplication, Drive Docs <-> Takeout matching, and privacy classification.

All helpers are deterministic, stdlib-only, and offline (zero external API calls).
Privacy classification is fail-closed: any ambiguity or sensitive marker defaults
to ``"zero_egress_stedding"``.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

DEFAULT_PRIVACY_TIER = "zero_egress_stedding"

ALLOWED_PRIVACY_TIERS: frozenset[str] = frozenset(
    {
        "zero_egress_stedding",
        "internal_sensitive",
        "cleared_planning",
        "public_edu",
    }
)

# Sensitive vault, legal, personal-identity, and casework markers.
# Matching any marker forces `zero_egress_stedding` even if an explicit
# non-private tier was requested.
SENSITIVE_MARKERS: tuple[str, ...] = (
    "dlithe_vault",
    "chosaint_vault",
    "ciandlithe",
    "cianchosaint",
    "stedding",
    "identity/",
    "identity\\",
    "garda",
    "malpractice",
    "tenancy",
    "eviction",
    "hate_crime",
    "hate crime",
    "passport",
    "ppsn",
    "solicitor",
    "barrister",
    "medical_record",
    "medical record",
    "gdpr_erasure",
    "article 17",
    "echr",
    "high court",
    "district court",
    "circuit court",
    "data subject access",
    "dsar",
)

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_NON_WORD_RE = re.compile(r"[^\w\s]+", flags=re.UNICODE)
_WHITESPACE_RE = re.compile(r"\s+")


def _normalize_text(text: str) -> str:
    """Strip HTML tags, lowercase, remove punctuation, and collapse whitespace."""
    if not text:
        return ""
    stripped = _HTML_TAG_RE.sub(" ", text)
    lowered = stripped.lower()
    cleaned = _NON_WORD_RE.sub(" ", lowered)
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


def _word_shingles(text: str, k: int = 3) -> set[str]:
    """Return a set of k-word shingles from normalized text."""
    normalized = _normalize_text(text)
    if not normalized:
        return set()
    words = normalized.split(" ")
    if len(words) < k:
        return {" ".join(words)}
    return {" ".join(words[i : i + k]) for i in range(len(words) - k + 1)}


def jaccard_similarity(left: set[str], right: set[str]) -> float:
    """Compute Jaccard similarity in [0.0, 1.0] between two sets."""
    if not left or not right:
        return 0.0
    union = left | right
    if not union:
        return 0.0
    return len(left & right) / len(union)


def _parse_iso_utc(value: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp string or datetime into UTC-aware datetime."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(raw)
        except ValueError:
            return None
        return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)
    return None


def _extract_message_text(msg: Mapping[str, Any] | str) -> str:
    """Extract plain text from a message dict or raw string."""
    if isinstance(msg, str):
        return msg
    for key in ("text", "content", "title", "body"):
        val = msg.get(key)
        if isinstance(val, str) and val.strip():
            return val
    return ""


def _is_user_turn(msg: Mapping[str, Any] | str) -> bool:
    """Return True if a message represents a user turn (or has no role field)."""
    if isinstance(msg, str):
        return True
    role = str(msg.get("role") or msg.get("author_role") or msg.get("sender") or "").lower()
    if not role:
        return True
    return role in {"user", "human"}


def compute_conversation_fingerprint(messages: Sequence[Mapping[str, Any] | str]) -> str:
    """Compute a deterministic SHA-256 fingerprint for cross-account dedup clustering.

    Prefers normalized user-turn texts so formatting differences in model responses
    or timestamps across accounts still group into the same ``dedup_cluster_id``.
    Falls back to all turns if no user turns carry text.
    """
    user_texts = [
        norm
        for msg in messages
        if _is_user_turn(msg) and (norm := _normalize_text(_extract_message_text(msg)))
    ]
    if not user_texts:
        user_texts = [
            norm
            for msg in messages
            if (norm := _normalize_text(_extract_message_text(msg)))
        ]
    canonical = "\n".join(user_texts)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def match_drive_doc_to_takeout(
    docs: Sequence[Mapping[str, Any]],
    takeout_messages: Sequence[Mapping[str, Any]],
    *,
    min_jaccard: float = 0.35,
    shingle_size: int = 3,
) -> list[dict[str, Any]]:
    """Match exported Google Docs to Gemini Takeout messages.

    Matches on normalized word-shingle Jaccard overlap AND strictly enforces
    ``doc.created_time >= msg.valid_at`` (never ``±5 min``), because Google Drive
    ``createdTime`` records when the user clicked *Export to Docs*, not when the
    original chat turn occurred.

    Missing or unparseable timestamps fail safely (no match emitted).
    """
    if not (0.0 <= min_jaccard <= 1.0):
        raise ValueError(f"min_jaccard must be in [0.0, 1.0], got {min_jaccard!r}")
    if shingle_size < 1:
        raise ValueError(f"shingle_size must be >= 1, got {shingle_size!r}")

    prepared_msgs: list[tuple[Mapping[str, Any], datetime, set[str]]] = []
    for msg in takeout_messages:
        msg_dt = _parse_iso_utc(msg.get("valid_at") or msg.get("time"))
        if msg_dt is None:
            continue
        text = _extract_message_text(msg)
        shingles = _word_shingles(text, k=shingle_size)
        if not shingles:
            continue
        prepared_msgs.append((msg, msg_dt, shingles))

    matches: list[dict[str, Any]] = []
    for doc in docs:
        doc_dt = _parse_iso_utc(doc.get("created_time") or doc.get("createdTime"))
        if doc_dt is None:
            continue
        doc_shingles = _word_shingles(_extract_message_text(doc), k=shingle_size)
        if not doc_shingles:
            continue

        best: tuple[float, float, Mapping[str, Any], datetime] | None = None
        for msg, msg_dt, msg_shingles in prepared_msgs:
            # Strict causality check: Drive Doc cannot have been exported before the turn.
            if doc_dt < msg_dt:
                continue
            sim = jaccard_similarity(doc_shingles, msg_shingles)
            if sim < min_jaccard:
                continue
            delta_s = (doc_dt - msg_dt).total_seconds()
            if best is None or sim > best[0] or (sim == best[0] and delta_s < best[1]):
                best = (sim, delta_s, msg, msg_dt)

        if best is not None:
            sim, _, msg, msg_dt = best
            matches.append(
                {
                    "doc_id": doc.get("doc_id") or doc.get("id"),
                    "conversation_id": msg.get("conversation_id"),
                    "message_id": msg.get("message_id") or msg.get("id"),
                    "jaccard": round(sim, 6),
                    "doc_created_time": doc_dt.isoformat(),
                    "msg_valid_at": msg_dt.isoformat(),
                    "match_reason": "shingle_jaccard_and_export_after_turn",
                }
            )

    return matches


def assign_privacy_tier(
    text: str,
    path_hint: str = "",
    explicit_tier: str | None = None,
) -> str:
    """Fail-closed privacy classifier defaulting to ``"zero_egress_stedding"``.

    Rules:
    1. If any sensitive marker appears in ``text`` or ``path_hint`` (case-insensitive),
       ALWAYS returns ``"zero_egress_stedding"`` regardless of ``explicit_tier``.
    2. If ``explicit_tier`` is provided and is in ``ALLOWED_PRIVACY_TIERS``, returns it.
    3. Otherwise (missing, empty, unknown, or ambiguous), returns ``"zero_egress_stedding"``.
    """
    haystack = f"{path_hint}\n{text}".lower()
    if any(marker in haystack for marker in SENSITIVE_MARKERS):
        return DEFAULT_PRIVACY_TIER

    if explicit_tier is not None:
        normalized_tier = explicit_tier.strip().lower()
        if normalized_tier in ALLOWED_PRIVACY_TIERS:
            return normalized_tier

    return DEFAULT_PRIVACY_TIER
