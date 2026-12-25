"""Neutral, read-only Google ADK / DuckDB analytical tools for British Isles party evidence.

Plain typed Python functions are accepted directly by Google ADK ``Agent(tools=...)``.
Import ``PARTY_ANALYTICS_ADK_TOOLS`` into any specialist agent without requiring
``google-adk`` at import time.

Design invariants:
- Strictly read-only DuckDB connections (``read_only=True``).
- All user-supplied filter values use parameterized SQL placeholders (``?``).
- Schema identifier validated against ``^[A-Za-z_][A-Za-z0-9_]*$``.
- Strict political neutrality: factual counts, date ranges, verbatim attributed
  excerpts, and deterministic stopword-filtered term counts only. Every excerpt
  preserves ``source_url``, ``observed_at``, and ``attribution_note``.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

import duckdb

DEFAULT_DATASET_SCHEMA = "party_evidence"
_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_TOKEN_RE = re.compile(r"[a-zA-ZÀ-ÿ']{3,}")

_SUBNATION_ALIASES: dict[str, str] = {
    "CY": "WL",
    "WALES": "WL",
    "SCOTLAND": "SC",
    "IRELAND": "IE",
    "ROI": "IE",
    "NORTHERN_IRELAND": "NI",
    "ENGLAND": "EN",
    "UK": "EN",
}

_STOPWORDS: frozenset[str] = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "that",
        "this",
        "from",
        "have",
        "has",
        "had",
        "are",
        "was",
        "were",
        "will",
        "would",
        "could",
        "should",
        "about",
        "into",
        "over",
        "after",
        "before",
        "more",
        "most",
        "also",
        "our",
        "your",
        "their",
        "them",
        "they",
        "there",
        "where",
        "when",
        "what",
        "which",
        "who",
        "whom",
        "whose",
        "not",
        "but",
        "all",
        "any",
        "can",
        "out",
        "new",
        "now",
        "one",
        "two",
        "per",
        "via",
        "been",
        "being",
        "its",
        "his",
        "her",
        "she",
        "him",
        "you",
        "than",
        "then",
        "only",
        "very",
        "some",
        "such",
        "each",
        "other",
        "may",
        "much",
        "many",
        "those",
        "these",
    }
)


def _validate_schema(dataset_schema: str) -> str:
    if not _IDENTIFIER_RE.match(dataset_schema):
        msg = f"Invalid dataset schema identifier: {dataset_schema!r}"
        raise ValueError(msg)
    return dataset_schema


def _normalize_subnation(subnation: str) -> str:
    cleaned = subnation.strip().upper()
    return _SUBNATION_ALIASES.get(cleaned, cleaned)


def _connect_readonly(duckdb_path: str | Path) -> duckdb.DuckDBPyConnection:
    path = Path(duckdb_path)
    if not path.exists():
        msg = f"DuckDB file not found: {path}"
        raise FileNotFoundError(msg)
    return duckdb.connect(str(path), read_only=True)


def list_parties_by_subnation(
    duckdb_path: str | Path,
    subnation: str | None = None,
    dataset_schema: str = DEFAULT_DATASET_SCHEMA,
) -> list[dict[str, Any]]:
    """List registered British Isles political parties, optionally filtered by subnation."""
    schema = _validate_schema(dataset_schema)
    params: list[Any] = []
    where = ""
    if subnation is not None and subnation.strip():
        where = "WHERE subnation = ?"
        params.append(_normalize_subnation(subnation))

    query = f"""
        SELECT
            party_id,
            subnation,
            party_name,
            ig_username,
            website_url,
            wikipedia_title,
            verified_at,
            is_allowlisted
        FROM "{schema}"."party_registry"
        {where}
        ORDER BY subnation ASC, party_id ASC
    """
    with _connect_readonly(duckdb_path) as conn:
        rows = conn.execute(query, params).fetchall()
        cols = [desc[0] for desc in (conn.description or [])]
    return [dict(zip(cols, row, strict=True)) for row in rows]


def compare_party_coverage(
    duckdb_path: str | Path,
    subnation: str,
    dataset_schema: str = DEFAULT_DATASET_SCHEMA,
) -> dict[str, Any]:
    """Return factual side-by-side channel counts and date ranges per party in a subnation."""
    schema = _validate_schema(dataset_schema)
    norm_sub = _normalize_subnation(subnation)

    query = f"""
        SELECT
            party_id,
            party_name,
            channel,
            language,
            evidence_count,
            min_observed_at,
            max_observed_at
        FROM "{schema}"."v_party_subnation_coverage"
        WHERE subnation = ?
        ORDER BY party_id ASC, channel ASC, language ASC
    """
    with _connect_readonly(duckdb_path) as conn:
        rows = conn.execute(query, [norm_sub]).fetchall()

    by_party: dict[str, dict[str, Any]] = {}
    for party_id, party_name, channel, language, count, min_dt, max_dt in rows:
        entry = by_party.setdefault(
            str(party_id),
            {
                "party_id": str(party_id),
                "party_name": str(party_name),
                "total_evidence_items": 0,
                "channels": {},
                "languages": set(),
                "min_observed_at": None,
                "max_observed_at": None,
            },
        )
        n = int(count)
        entry["total_evidence_items"] += n
        entry["channels"][str(channel)] = entry["channels"].get(str(channel), 0) + n
        if language:
            entry["languages"].add(str(language))
        if min_dt is not None:
            min_str = str(min_dt)
            if entry["min_observed_at"] is None or min_str < entry["min_observed_at"]:
                entry["min_observed_at"] = min_str
        if max_dt is not None:
            max_str = str(max_dt)
            if entry["max_observed_at"] is None or max_str > entry["max_observed_at"]:
                entry["max_observed_at"] = max_str

    parties: list[dict[str, Any]] = []
    for entry in by_party.values():
        parties.append(
            {
                "party_id": entry["party_id"],
                "party_name": entry["party_name"],
                "total_evidence_items": entry["total_evidence_items"],
                "channels": dict(sorted(entry["channels"].items())),
                "languages": sorted(entry["languages"]),
                "min_observed_at": entry["min_observed_at"],
                "max_observed_at": entry["max_observed_at"],
            }
        )

    return {
        "subnation": norm_sub,
        "party_count": len(parties),
        "parties": parties,
    }


def get_party_evidence_samples(
    duckdb_path: str | Path,
    party_id: str,
    channel: str | None = None,
    policy_topic: str | None = None,
    limit: int = 10,
    dataset_schema: str = DEFAULT_DATASET_SCHEMA,
) -> list[dict[str, Any]]:
    """Return verbatim attributed evidence excerpts for a party with provenance metadata."""
    schema = _validate_schema(dataset_schema)
    safe_limit = max(1, min(int(limit), 200))

    clauses = ["party_id = ?"]
    params: list[Any] = [party_id.strip()]
    if channel is not None and channel.strip():
        clauses.append("channel = ?")
        params.append(channel.strip().lower())
    if policy_topic is not None and policy_topic.strip():
        clauses.append("policy_topic = ?")
        params.append(policy_topic.strip())

    params.append(safe_limit)
    where_sql = " AND ".join(clauses)
    query = f"""
        SELECT
            evidence_id,
            party_id,
            subnation,
            party_name,
            channel,
            source_url,
            observed_at,
            language,
            policy_topic,
            constitutional_claim_type,
            verbatim_excerpt,
            attribution_note,
            clearance_scope
        FROM "{schema}"."party_evidence_items"
        WHERE {where_sql}
        ORDER BY observed_at DESC NULLS LAST, evidence_id ASC
        LIMIT ?
    """
    with _connect_readonly(duckdb_path) as conn:
        rows = conn.execute(query, params).fetchall()
        cols = [desc[0] for desc in (conn.description or [])]
    return [dict(zip(cols, row, strict=True)) for row in rows]


def compute_party_term_frequencies(
    duckdb_path: str | Path,
    subnation: str,
    top_n: int = 15,
    dataset_schema: str = DEFAULT_DATASET_SCHEMA,
) -> dict[str, Any]:
    """Compute deterministic stopword-filtered word frequencies per party from verbatim excerpts."""
    schema = _validate_schema(dataset_schema)
    norm_sub = _normalize_subnation(subnation)
    safe_top_n = max(1, min(int(top_n), 100))

    query = f"""
        SELECT party_id, party_name, verbatim_excerpt
        FROM "{schema}"."party_evidence_items"
        WHERE subnation = ?
          AND verbatim_excerpt IS NOT NULL
          AND TRIM(verbatim_excerpt) <> ''
        ORDER BY party_id ASC, evidence_id ASC
    """
    with _connect_readonly(duckdb_path) as conn:
        rows = conn.execute(query, [norm_sub]).fetchall()

    party_names: dict[str, str] = {}
    counters: dict[str, Counter[str]] = {}
    excerpt_counts: Counter[str] = Counter()

    for party_id, party_name, excerpt in rows:
        pid = str(party_id)
        party_names[pid] = str(party_name)
        excerpt_counts[pid] += 1
        counter = counters.setdefault(pid, Counter())
        for raw_token in _TOKEN_RE.findall(str(excerpt)):
            token = raw_token.lower().strip("'")
            if len(token) >= 3 and token not in _STOPWORDS:
                counter[token] += 1

    parties: list[dict[str, Any]] = []
    for pid in sorted(counters):
        counter = counters[pid]
        sorted_terms = sorted(counter.items(), key=lambda item: (-item[1], item[0]))[:safe_top_n]
        parties.append(
            {
                "party_id": pid,
                "party_name": party_names[pid],
                "excerpt_count": excerpt_counts[pid],
                "total_tokens": sum(counter.values()),
                "terms": [{"term": term, "count": count} for term, count in sorted_terms],
            }
        )

    return {
        "subnation": norm_sub,
        "top_n": safe_top_n,
        "parties": parties,
    }


def build_party_analytics_toolset_metadata() -> dict[str, Any]:
    """Return neutral ADK toolset metadata without requiring google-adk at import time."""
    return {
        "toolset_name": "british_isles_party_analytics",
        "read_only": True,
        "neutrality_policy": "factual_counts_and_attributed_excerpts_only",
        "clearance_scope": "PUBLIC",
        "default_dataset_schema": DEFAULT_DATASET_SCHEMA,
        "tools": [
            {
                "name": "list_parties_by_subnation",
                "description": "List registered British Isles political parties, optionally filtered by subnation (IE, NI, SC, WL, EN).",
                "read_only": True,
            },
            {
                "name": "compare_party_coverage",
                "description": "Return factual side-by-side channel counts and observed date ranges per party in a subnation.",
                "read_only": True,
            },
            {
                "name": "get_party_evidence_samples",
                "description": "Return verbatim attributed evidence excerpts with source_url, observed_at, and attribution_note.",
                "read_only": True,
            },
            {
                "name": "compute_party_term_frequencies",
                "description": "Compute deterministic stopword-filtered term frequencies per party grounded in verbatim_excerpt.",
                "read_only": True,
            },
        ],
    }


PARTY_ANALYTICS_ADK_TOOLS = [
    list_parties_by_subnation,
    compare_party_coverage,
    get_party_evidence_samples,
    compute_party_term_frequencies,
]

__all__ = [
    "DEFAULT_DATASET_SCHEMA",
    "PARTY_ANALYTICS_ADK_TOOLS",
    "build_party_analytics_toolset_metadata",
    "compare_party_coverage",
    "compute_party_term_frequencies",
    "get_party_evidence_samples",
    "list_parties_by_subnation",
]
