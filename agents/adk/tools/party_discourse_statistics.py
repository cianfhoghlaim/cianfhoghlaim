"""Neutral, read-only statistical discourse & source-balance tools for British Isles parties.

Extends the Unified British Isles Party Evidence DuckDB schema
(``party_registry``, ``party_evidence_items``, default schema ``party_evidence``)
with deterministic, pure-Python + DuckDB metrics designed to reduce single-feed
sampling bias (echo chambers / recursive radicalisation):

- :func:`compute_source_diversity_metrics`: Shannon entropy (nats & normalised)
  and effective number of channels/parties (``exp(H)``) across ``website``,
  ``instagram``, and ``deep_research``. Flags *single-channel* or
  *single-party* corpus imbalance as a factual data-coverage indicator — never
  rating or ranking any political party.
- :func:`compare_party_pair_discourse`: Jaccard term overlap, shared-term
  frequency contrast table, and side-by-side verbatim attributed excerpts
  (preserving ``source_url``, ``observed_at``, and ``attribution_note``).
- :data:`ELECTION_COMPARISON_EXAMPLES`: strictly neutral sample research plans
  for **England (``EN``)**, **Republic of Ireland (``IE``)**, and
  **Northern Ireland (``NI``)** ahead of their next major elections using ONLY
  verified handles from ``dlt_sources/british_isles/fixtures/allowlist_parties.yaml``.

Zero ``sruth/`` imports; zero hard ``google-adk`` dependency at import time.
"""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path
from typing import Any

from agents.adk.tools.british_isles_party_analytics import (
    _STOPWORDS,
    _TOKEN_RE,
    DEFAULT_DATASET_SCHEMA,
    _connect_readonly,
    _normalize_subnation,
    _validate_schema,
)

EXPECTED_CHANNELS: tuple[str, ...] = ("website", "instagram", "deep_research")
ALL_SIX_PUBLIC_CHANNELS: tuple[str, ...] = (
    "website",
    "instagram",
    "deep_research",
    "legislative_debate",
    "executive_statement",
    "public_opinion_survey",
)
CRITICAL_EVENT_LENSES: tuple[str, ...] = (
    "legislative_debate",
    "executive_statement",
    "party_position",
    "oversight_or_civic_body",
)


def _shannon_entropy(counts: dict[str, int]) -> float:
    """Compute Shannon entropy in nats over positive integer counts."""
    total = sum(v for v in counts.values() if v > 0)
    if total <= 0:
        return 0.0
    entropy = 0.0
    for value in counts.values():
        if value > 0:
            p = value / total
            entropy -= p * math.log(p)
    return entropy


def _tokenize(text: str) -> list[str]:
    """Deterministic stopword-filtered tokenizer aligned with party analytics."""
    return [
        token
        for raw in _TOKEN_RE.findall(text)
        if len(token := raw.lower().strip("'")) >= 3 and token not in _STOPWORDS
    ]


def compute_source_diversity_metrics(
    duckdb_path: str | Path,
    subnation: str,
    dataset_schema: str = DEFAULT_DATASET_SCHEMA,
) -> dict[str, Any]:
    """Compute per-party and per-subnation Shannon entropy & effective source counts.

    Flags factual *sampling imbalance* (single-channel or single-party corpora)
    to support multi-source verification and counter echo-chamber sampling.
    Never scores, ranks, or labels any political party.
    """
    schema = _validate_schema(dataset_schema)
    norm_sub = _normalize_subnation(subnation)

    query = f"""
        SELECT
            party_id,
            party_name,
            channel,
            COUNT(*) AS item_count
        FROM "{schema}"."party_evidence_items"
        WHERE subnation = ?
        GROUP BY party_id, party_name, channel
        ORDER BY party_id ASC, channel ASC
    """
    with _connect_readonly(duckdb_path) as conn:
        rows = conn.execute(query, [norm_sub]).fetchall()

    party_channels: dict[str, dict[str, int]] = {}
    party_names: dict[str, str] = {}
    subnation_party_totals: Counter[str] = Counter()
    subnation_channel_totals: Counter[str] = Counter()

    for party_id, party_name, channel, count in rows:
        pid = str(party_id)
        ch = str(channel)
        n = int(count)
        party_names[pid] = str(party_name)
        party_channels.setdefault(pid, {})[ch] = party_channels.get(pid, {}).get(ch, 0) + n
        subnation_party_totals[pid] += n
        subnation_channel_totals[ch] += n

    max_channel_entropy = math.log(len(EXPECTED_CHANNELS))
    per_party: list[dict[str, Any]] = []
    for pid in sorted(party_channels):
        ch_counts = dict(sorted(party_channels[pid].items()))
        h = _shannon_entropy(ch_counts)
        effective_channels = math.exp(h) if h > 0 else (1.0 if ch_counts else 0.0)
        present_channels = sorted(ch_counts)
        missing_channels = [c for c in EXPECTED_CHANNELS if c not in ch_counts]
        per_party.append(
            {
                "party_id": pid,
                "party_name": party_names[pid],
                "total_items": sum(ch_counts.values()),
                "channels": ch_counts,
                "present_channels": present_channels,
                "missing_channels": missing_channels,
                "channel_entropy_nats": round(h, 4),
                "channel_entropy_normalized": round(h / max_channel_entropy, 4)
                if max_channel_entropy > 0
                else 0.0,
                "effective_channels": round(effective_channels, 4),
                "single_channel_imbalance": len(present_channels) <= 1,
            }
        )

    sub_party_h = _shannon_entropy(dict(subnation_party_totals))
    sub_channel_h = _shannon_entropy(dict(subnation_channel_totals))
    total_items = sum(subnation_party_totals.values())
    active_party_count = len(subnation_party_totals)
    active_channel_count = len(subnation_channel_totals)

    imbalance_flags: list[str] = []
    if total_items == 0:
        imbalance_flags.append("no_evidence_items")
    else:
        if active_party_count <= 1:
            imbalance_flags.append("single_party_corpus")
        if active_channel_count <= 1:
            imbalance_flags.append("single_channel_corpus")
        if len(subnation_channel_totals) < len(EXPECTED_CHANNELS):
            imbalance_flags.append("incomplete_three_channel_coverage")

    return {
        "subnation": norm_sub,
        "total_items": total_items,
        "expected_channels": list(EXPECTED_CHANNELS),
        "subnation_channel_counts": dict(sorted(subnation_channel_totals.items())),
        "subnation_channel_entropy_nats": round(sub_channel_h, 4),
        "subnation_effective_channels": round(
            math.exp(sub_channel_h) if sub_channel_h > 0 else (1.0 if total_items > 0 else 0.0),
            4,
        ),
        "subnation_party_entropy_nats": round(sub_party_h, 4),
        "subnation_effective_parties": round(
            math.exp(sub_party_h) if sub_party_h > 0 else (1.0 if total_items > 0 else 0.0),
            4,
        ),
        "single_party_imbalance": active_party_count <= 1 and total_items > 0,
        "single_channel_imbalance": active_channel_count <= 1 and total_items > 0,
        "imbalance_flags": imbalance_flags,
        "parties": per_party,
    }


def compare_party_pair_discourse(
    duckdb_path: str | Path,
    party_id_a: str,
    party_id_b: str,
    top_n: int = 15,
    dataset_schema: str = DEFAULT_DATASET_SCHEMA,
) -> dict[str, Any]:
    """Compare term overlap, shared-term contrast, and attributed excerpts for two parties.

    Strictly descriptive and factual: no rankings, scores, or evaluative labels.
    Every excerpt carries ``source_url``, ``observed_at``, and ``attribution_note``.
    """
    schema = _validate_schema(dataset_schema)
    pid_a = party_id_a.strip()
    pid_b = party_id_b.strip()
    safe_top_n = max(1, min(int(top_n), 100))

    query = f"""
        SELECT
            evidence_id,
            party_id,
            party_name,
            channel,
            source_url,
            observed_at,
            language,
            policy_topic,
            constitutional_claim_type,
            verbatim_excerpt,
            attribution_note
        FROM "{schema}"."party_evidence_items"
        WHERE party_id IN (?, ?)
        ORDER BY party_id ASC, observed_at DESC NULLS LAST, evidence_id ASC
    """
    with _connect_readonly(duckdb_path) as conn:
        rows = conn.execute(query, [pid_a, pid_b]).fetchall()
        cols = [desc[0] for desc in (conn.description or [])]

    grouped: dict[str, list[dict[str, Any]]] = {pid_a: [], pid_b: []}
    party_names: dict[str, str] = {pid_a: pid_a, pid_b: pid_b}
    counters: dict[str, Counter[str]] = {pid_a: Counter(), pid_b: Counter()}

    for row in rows:
        record = dict(zip(cols, row, strict=True))
        pid = str(record["party_id"])
        if pid not in grouped:
            continue
        party_names[pid] = str(record["party_name"])
        grouped[pid].append(record)
        excerpt = record.get("verbatim_excerpt") or ""
        if isinstance(excerpt, str) and excerpt.strip():
            counters[pid].update(_tokenize(excerpt))

    vocab_a = set(counters[pid_a])
    vocab_b = set(counters[pid_b])
    intersection = vocab_a & vocab_b
    union = vocab_a | vocab_b
    jaccard = len(intersection) / len(union) if union else 0.0

    shared_terms = sorted(
        (
            {
                "term": term,
                "count_a": counters[pid_a][term],
                "count_b": counters[pid_b][term],
                "combined_count": counters[pid_a][term] + counters[pid_b][term],
            }
            for term in intersection
        ),
        key=lambda item: (-item["combined_count"], item["term"]),
    )[:safe_top_n]

    def _format_excerpts(pid: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for rec in grouped[pid][:safe_top_n]:
            out.append(
                {
                    "evidence_id": rec["evidence_id"],
                    "channel": rec["channel"],
                    "policy_topic": rec["policy_topic"],
                    "constitutional_claim_type": rec["constitutional_claim_type"],
                    "language": rec["language"],
                    "source_url": rec["source_url"],
                    "observed_at": rec["observed_at"],
                    "verbatim_excerpt": rec["verbatim_excerpt"],
                    "attribution_note": rec["attribution_note"],
                }
            )
        return out

    return {
        "party_a": {
            "party_id": pid_a,
            "party_name": party_names[pid_a],
            "item_count": len(grouped[pid_a]),
            "unique_terms": len(vocab_a),
            "total_tokens": sum(counters[pid_a].values()),
            "excerpts": _format_excerpts(pid_a),
        },
        "party_b": {
            "party_id": pid_b,
            "party_name": party_names[pid_b],
            "item_count": len(grouped[pid_b]),
            "unique_terms": len(vocab_b),
            "total_tokens": sum(counters[pid_b].values()),
            "excerpts": _format_excerpts(pid_b),
        },
        "jaccard_term_overlap": round(jaccard, 4),
        "shared_term_count": len(intersection),
        "union_term_count": len(union),
        "shared_term_contrast": shared_terms,
    }


# Strictly neutral sample research designs using ONLY verified handles from
# dlt_sources/british_isles/fixtures/allowlist_parties.yaml.
ELECTION_COMPARISON_EXAMPLES: tuple[dict[str, Any], ...] = (
    {
        "subnation": "EN",
        "election_context": "Next UK General Election (Westminster / England, FPTP)",
        "paired_related_parties": [
            {
                "party_a": {"party_id": "labour-uk", "ig_username": "labourparty"},
                "party_b": {"party_id": "lib-dems", "ig_username": "libdems"},
                "shared_theme": "Public services & healthcare access",
            },
            {
                "party_a": {"party_id": "conservative-uk", "ig_username": "ukconservative"},
                "party_b": {"party_id": "reform-uk", "ig_username": "reformpartyuk"},
                "shared_theme": "Taxation, growth & border management",
            },
        ],
        "paired_contrasting_parties": [
            {
                "party_a": {"party_id": "labour-uk", "ig_username": "labourparty"},
                "party_b": {"party_id": "conservative-uk", "ig_username": "ukconservative"},
                "shared_theme": "Fiscal policy & NHS reform",
            },
            {
                "party_a": {"party_id": "green-party-ew", "ig_username": "thegreenparty"},
                "party_b": {"party_id": "reform-uk", "ig_username": "reformpartyuk"},
                "shared_theme": "Energy transition & industrial policy",
            },
        ],
        "shared_policy_themes": [
            "health",
            "economy",
            "energy",
            "education",
            "election_campaign",
        ],
        "verification_steps": [
            "Collect >=3 public channels per party: official website, public Instagram profile, and PUBLIC Deep Research reports.",
            "Run compute_source_diversity_metrics(db, 'EN') and resolve any single_channel_imbalance flag before drawing comparisons.",
            "Run compare_party_pair_discourse() on both related and contrasting pairs and verify source_url, observed_at, and attribution_note on every excerpt.",
        ],
    },
    {
        "subnation": "IE",
        "election_context": "Next Dáil Éireann General Election (Republic of Ireland, PR-STV)",
        "paired_related_parties": [
            {
                "party_a": {"party_id": "fianna-fail", "ig_username": "fiannafailparty"},
                "party_b": {"party_id": "fine-gael", "ig_username": "finegael"},
                "shared_theme": "Housing supply, enterprise & coalition governance",
            },
            {
                "party_a": {"party_id": "social-democrats", "ig_username": "socialdemocrats"},
                "party_b": {"party_id": "labour-roi", "ig_username": "labourparty_ie"},
                "shared_theme": "Public housing, childcare & worker protections",
            },
        ],
        "paired_contrasting_parties": [
            {
                "party_a": {"party_id": "fine-gael", "ig_username": "finegael"},
                "party_b": {"party_id": "sinn-fein-roi", "ig_username": "sinnfeinireland"},
                "shared_theme": "Housing delivery models & public expenditure",
            },
            {
                "party_a": {"party_id": "green-party-ie", "ig_username": "greenpartyie"},
                "party_b": {"party_id": "aontu", "ig_username": "aontu"},
                "shared_theme": "Climate policy, rural transport & cost of living",
            },
            {
                "party_a": {"party_id": "pbp-solidarity", "ig_username": "pbp_solidarity"},
                "party_b": {"party_id": "fianna-fail", "ig_username": "fiannafailparty"},
                "shared_theme": "Taxation & public ownership",
            },
        ],
        "shared_policy_themes": [
            "economy",
            "health",
            "energy",
            "education",
            "constitutional_status",
        ],
        "verification_steps": [
            "Collect >=3 public channels per party including Irish-language (ga) and English-language (en) statements where published.",
            "Check compute_source_diversity_metrics(db, 'IE') to confirm balanced channel coverage across government and opposition parties.",
            "Compare verbatim excerpts side by side via compare_party_pair_discourse() without collapsing differing policy definitions.",
        ],
    },
    {
        "subnation": "NI",
        "election_context": "Next Northern Ireland Assembly Election (Stormont, PR-STV)",
        "paired_related_parties": [
            {
                "party_a": {"party_id": "dup", "ig_username": "dupofficial"},
                "party_b": {"party_id": "uup", "ig_username": "uuponline"},
                "shared_theme": "Unionist constitutional perspective & public finance",
            },
            {
                "party_a": {"party_id": "sinn-fein-ni", "ig_username": "sinnfeinbelfast"},
                "party_b": {"party_id": "sdlp", "ig_username": "sdlp"},
                "shared_theme": "Cross-border cooperation & public services",
            },
        ],
        "paired_contrasting_parties": [
            {
                "party_a": {"party_id": "dup", "ig_username": "dupofficial"},
                "party_b": {"party_id": "sinn-fein-ni", "ig_username": "sinnfeinbelfast"},
                "shared_theme": "Executive priorities, health waiting lists & constitutional status",
            },
            {
                "party_a": {"party_id": "alliance-ni", "ig_username": "allianceparty"},
                "party_b": {"party_id": "tuv", "ig_username": "tuvni"},
                "shared_theme": "Power-sharing institutions & trading arrangements",
            },
        ],
        "shared_policy_themes": [
            "constitutional_status",
            "health",
            "education",
            "economy",
            "energy",
        ],
        "verification_steps": [
            "Keep Stormont party accounts distinct from executive/civil-service accounts (same rule as keeping @welshgovernment separate from Welsh parties).",
            "Verify >=3 public channels per party and inspect compute_source_diversity_metrics(db, 'NI') for single-channel imbalance.",
            "Pair unionist, nationalist, and cross-community accounts using compare_party_pair_discourse() with full source_url & observed_at attribution.",
        ],
    },
)


PRIORITY_2027_COMPARISON_PRESETS: dict[str, dict[str, Any]] = {
    "liverpool_2027_labour_vs_libdems": {
        "contest_id": "liverpool_2027",
        "election_date": "2027-05-06",
        "subnation": "EN",
        "title": "Liverpool City Council All-Out Election (64 Wards / 85 Seats, FPTP)",
        "focal_parties": [
            {"party_id": "liverpool-labour", "ig_username": "liverpoollabour", "national_parent": "labour-uk"},
            {"party_id": "liverpool-lib-dems", "ig_username": "liverlibdems", "national_parent": "liberal-democrats-uk"},
        ],
        "shared_policy_themes": [
            "housing_planning",
            "council_tax_finance",
            "transport_roads",
            "waste_neighbourhoods",
            "social_care",
            "local_economy",
        ],
        "official_sources": [
            "https://councillors.liverpool.gov.uk/mgMemberIndex.aspx",
            "https://councillors.liverpool.gov.uk/mgElectionResults.aspx",
            "https://search.electoralcommission.org.uk/api",
        ],
    },
    "ni_2027_six_party_stv": {
        "contest_id": "ni_2027",
        "election_date": "2027-05-06",
        "subnation": "NI",
        "title": "Northern Ireland Combined Polls (18 Assembly Constituencies / 90 MLAs + 11 Councils / 80 DEAs / 462 Seats, PR-STV)",
        "focal_parties": [
            {"party_id": "sinn-fein-ni", "ig_username": "sinnfeinbelfast", "ec_id": "PP39"},
            {"party_id": "dup", "ig_username": "dupofficial", "ec_id": "PP70"},
            {"party_id": "alliance-ni", "ig_username": "allianceparty", "ec_id": "PP103"},
            {"party_id": "uup", "ig_username": "uuponline", "ec_id": "PP83"},
            {"party_id": "sdlp", "ig_username": "sdlp", "ec_id": "PP55"},
            {"party_id": "tuv", "ig_username": "tuvni", "ec_id": "PP727"},
        ],
        "shared_policy_themes": [
            "health",
            "economy",
            "education",
            "constitutional_status",
            "energy",
        ],
        "official_sources": [
            "https://www.eoni.org.uk/",
            "https://data.niassembly.gov.uk/members.asmx/GetAllCurrentMembers",
            "https://search.electoralcommission.org.uk/api",
        ],
    },
}


def compute_critical_event_perspective_balance(event_id: str | None = None) -> dict[str, Any]:
    """Compute non-partisan Shannon source-lens diversity over 1972-2027 critical-event statements.

    Measures representation across ``legislative_debate``, ``executive_statement``,
    ``party_position``, and ``oversight_or_civic_body``, verifying that executive
    civil-service statements stay separated from political-party campaign positions.
    Never applies partisan scores, ratings, or rankings.
    """
    from dlt_sources.british_isles.critical_events_1972_2027_and_elections_source import (
        CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS,
        evaluate_all_perspective_event_and_election_balance,
    )

    clean_event_id = event_id.strip() if isinstance(event_id, str) and event_id.strip() else None
    statements = [
        stmt
        for stmt in CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS
        if clean_event_id is None or stmt["event_id"] == clean_event_id
    ]

    lens_counts: Counter[str] = Counter()
    actor_kind_counts: Counter[str] = Counter()
    contested_count = 0
    for stmt in statements:
        lens_counts[str(stmt["source_lens"])] += 1
        actor_kind_counts[str(stmt["actor_kind"])] += 1
        if stmt.get("contested_claim") is True:
            contested_count += 1

    h = _shannon_entropy(dict(lens_counts))
    max_h = math.log(len(CRITICAL_EVENT_LENSES))
    global_summary = evaluate_all_perspective_event_and_election_balance()

    return {
        "event_id_filter": clean_event_id,
        "expected_lenses": list(CRITICAL_EVENT_LENSES),
        "all_six_public_channels": list(ALL_SIX_PUBLIC_CHANNELS),
        "statement_count": len(statements),
        "lens_counts": dict(sorted(lens_counts.items())),
        "actor_kind_counts": dict(sorted(actor_kind_counts.items())),
        "contested_statement_count": contested_count,
        "lens_entropy_nats": round(h, 4),
        "lens_entropy_normalized": round(h / max_h, 4) if max_h > 0 and len(statements) > 0 else 0.0,
        "effective_lenses": round(math.exp(h) if h > 0 else (1.0 if statements else 0.0), 4),
        "executive_separated_from_parties": all(
            stmt["actor_kind"] in {"executive_civil_service", "political_party"}
            for stmt in statements
        ),
        "partisan_ranking_or_scoring_applied": False,
        "global_1972_2027_summary": global_summary,
    }


PARTY_DISCOURSE_STATS_ADK_TOOLS = [
    compute_source_diversity_metrics,
    compare_party_pair_discourse,
]

__all__ = [
    "ALL_SIX_PUBLIC_CHANNELS",
    "CRITICAL_EVENT_LENSES",
    "ELECTION_COMPARISON_EXAMPLES",
    "EXPECTED_CHANNELS",
    "PARTY_DISCOURSE_STATS_ADK_TOOLS",
    "PRIORITY_2027_COMPARISON_PRESETS",
    "compare_party_pair_discourse",
    "compute_critical_event_perspective_balance",
    "compute_source_diversity_metrics",
]
