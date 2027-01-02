"""Offline-first DLT source merging public British Isles political-party evidence.

Unifies three **PUBLIC-only** input channels per party (``party_id``, ``subnation``
in ``IE|NI|SC|WL|EN``, ``party_name``, ``ig_username``):
  1. ``website`` — official party website metadata from
     ``dlt_sources/british_isles/fixtures/allowlist_parties.yaml`` (plus optional
     caller-supplied website records).
  2. ``instagram`` — normalised public Instagram profile manifests / discourse
     records from ``dlt_sources.instagram_profile_case_study``.
  3. ``deep_research`` — processed Deep Research documents filtered strictly to
     ``clearance_scope == "PUBLIC"`` (private/vault rows are always dropped).

Outputs two idempotent merge tables (``write_disposition="merge"``):
  - ``party_registry`` (primary_key: ``["party_id"]``)
  - ``party_evidence_items`` (primary_key: ``["evidence_id"]``)

And provides :func:`create_party_analytics_views` to materialise two neutral
DuckDB SQL views:
  - ``v_party_subnation_coverage``
  - ``v_party_topic_distribution``

Strict neutrality & boundaries:
  - No rankings, threat/propaganda labels, or party scores/ratings.
  - Zero cross-``sruth`` imports.
  - Zero live network calls; never touches ``leabharlann/`` or private
    ``stedding/`` vaults.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import dlt
import duckdb
import structlog

from dlt_sources.instagram_profile_case_study import (
    CONSTITUTIONAL_CLAIM_TYPES,
    DEFAULT_ALLOWLIST_PATH,
    POLICY_TOPICS,
    SUPPORTED_LANGUAGES,
    PartyTarget,
    load_party_allowlist,
    normalize_ig_username,
    normalize_profile_manifest,
)

logger = structlog.get_logger(__name__)

SUBNATIONS: frozenset[str] = frozenset({"IE", "NI", "SC", "WL", "EN"})
VALID_CHANNELS: frozenset[str] = frozenset(
    {
        "website",
        "instagram",
        "deep_research",
        "legislative_debate",
        "executive_statement",
        "public_opinion_survey",
    }
)
PUBLIC_CLEARANCE_SCOPE = "PUBLIC"

_SUBNATION_NORMALIZATION: dict[str, str] = {
    "IE": "IE",
    "ROI": "IE",
    "IRL": "IE",
    "NI": "NI",
    "NIR": "NI",
    "SC": "SC",
    "SCT": "SC",
    "SCO": "SC",
    "WL": "WL",
    "WLS": "WL",
    "CY": "WL",
    "CYM": "WL",
    "EN": "EN",
    "ENG": "EN",
    "UK": "EN",
    "GB": "EN",
}

# Canonical party_id slugs aligned with British Isles party specs & allowlist handles
# (includes both legacy and updated 2026-12-24 Instagram handles for deterministic joins).
CANONICAL_PARTY_ID_BY_HANDLE: dict[str, str] = {
    "plaidcymruwales": "plaid-cymru",
    "plaid_cymru": "plaid-cymru",
    "thesnp": "snp",
    "snp": "snp",
    "scottishgreens": "scottish-greens",
    "sinnfeinbelfast": "sinn-fein-ni",
    "duponline": "dup",
    "dupofficial": "dup",
    "allianceparty": "alliance-ni",
    "sdlp": "sdlp",
    "uuponline": "uup",
    "tuvni": "tuv",
    "finegael": "fine-gael",
    "fiannafailparty": "fianna-fail",
    "sinnfeinireland": "sinn-fein-roi",
    "socialdemocrats": "social-democrats",
    "labourparty_ie": "labour-roi",
    "greenpartyie": "green-party-ie",
    "independentirelandparty": "independent-ireland",
    "100redress": "100-redress",
    "aontu": "aontu",
    "pbp_solidarity": "pbp-solidarity",
    "uklabour": "labour-uk",
    "labourparty": "labour-uk",
    "reformpartyuk": "reform-uk",
    "ukconservative": "conservative-uk",
    "libdems": "liberal-democrats-uk",
    "thegreenparty": "green-party-ew",
    "liverpoollabour": "liverpool-labour",
    "liverlibdems": "liverpool-lib-dems",
}

_HANDLE_ALIAS_MAP: dict[str, str] = {
    "snp": "thesnp",
    "plaid_cymru": "plaidcymruwales",
}

_SLUG_RE = re.compile(r"[^a-z0-9]+")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def normalize_subnation(code: str | None) -> str:
    """Normalise a jurisdiction/subnation code into ``IE|NI|SC|WL|EN``."""
    cleaned = (code or "").strip().upper()
    if cleaned in _SUBNATION_NORMALIZATION:
        return _SUBNATION_NORMALIZATION[cleaned]
    return "EN" if cleaned == "" else cleaned


def _slugify_party_id(value: str) -> str:
    slug = _SLUG_RE.sub("-", value.strip().lower()).strip("-")
    return slug or "unknown-party"


def resolve_party_id(
    ig_username: str | None = None,
    party_name: str | None = None,
    explicit_party_id: str | None = None,
) -> str:
    """Resolve a canonical ``party_id`` from explicit ID, IG handle, or name."""
    if explicit_party_id and explicit_party_id.strip():
        return _slugify_party_id(explicit_party_id)
    if ig_username and ig_username.strip():
        norm = normalize_ig_username(ig_username)
        if norm in CANONICAL_PARTY_ID_BY_HANDLE:
            return CANONICAL_PARTY_ID_BY_HANDLE[norm]
        return _slugify_party_id(norm)
    if party_name and party_name.strip():
        return _slugify_party_id(party_name)
    raise ValueError("Cannot resolve party_id without explicit_party_id, ig_username, or party_name")


def _deterministic_evidence_id(*parts: object, length: int = 20) -> str:
    payload = "\x1f".join("" if p is None else str(p) for p in parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:length]


def _normalize_topic(value: str | None) -> str:
    topic = (value or "other").strip().lower()
    return topic if topic in POLICY_TOPICS else "other"


def _normalize_claim_type(value: str | None) -> str:
    claim = (value or "none").strip().lower()
    return claim if claim in CONSTITUTIONAL_CLAIM_TYPES else "none"


def _normalize_language(value: str | None) -> str:
    lang = (value or "en").strip().lower()
    return lang if lang in SUPPORTED_LANGUAGES else "other"


def _is_public_clearance(scope: Any) -> bool:
    """Return True iff ``scope`` is strictly ``PUBLIC``."""
    return isinstance(scope, str) and scope.strip().upper() == PUBLIC_CLEARANCE_SCOPE


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PartyRegistryRow:
    """One row of the ``party_registry`` resource."""

    party_id: str
    subnation: str
    party_name: str
    ig_username: str | None
    website_url: str | None
    wikipedia_title: str | None
    verified_at: str | None
    is_allowlisted: bool

    def to_dlt_row(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PartyEvidenceRow:
    """One neutral, source-attributed row of ``party_evidence_items``."""

    evidence_id: str
    channel: str
    party_id: str
    subnation: str
    party_name: str
    source_url: str
    observed_at: str | None
    language: str
    policy_topic: str
    constitutional_claim_type: str
    verbatim_excerpt: str
    attribution_note: str
    clearance_scope: str

    def to_dlt_row(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Channel builders
# ---------------------------------------------------------------------------


def build_party_registry(
    allowlist_path: str | Path = DEFAULT_ALLOWLIST_PATH,
    *,
    subnations: Sequence[str] | None = None,
) -> tuple[list[PartyRegistryRow], dict[str, PartyRegistryRow], dict[str, PartyRegistryRow]]:
    """Build canonical ``party_registry`` rows plus lookup maps by ID and handle."""
    targets: list[PartyTarget] = load_party_allowlist(allowlist_path)
    subnation_filter = (
        {normalize_subnation(s) for s in subnations}
        if subnations is not None
        else None
    )

    rows: list[PartyRegistryRow] = []
    by_id: dict[str, PartyRegistryRow] = {}
    by_handle: dict[str, PartyRegistryRow] = {}

    for target in targets:
        subnation = normalize_subnation(target.jurisdiction)
        if subnation_filter is not None and subnation not in subnation_filter:
            continue
        party_id = resolve_party_id(ig_username=target.ig_username, party_name=target.party_name)
        row = PartyRegistryRow(
            party_id=party_id,
            subnation=subnation,
            party_name=target.party_name,
            ig_username=target.ig_username,
            website_url=target.source_url,
            wikipedia_title=target.wikipedia_title,
            verified_at=target.verified_at,
            is_allowlisted=target.is_allowlisted,
        )
        rows.append(row)
        by_id[party_id] = row
        by_handle[target.ig_username] = row

    # Register legacy IG handle aliases so historical exports still join cleanly.
    for old_handle, new_handle in _HANDLE_ALIAS_MAP.items():
        if new_handle in by_handle and old_handle not in by_handle:
            by_handle[old_handle] = by_handle[new_handle]

    return rows, by_id, by_handle


def _build_website_evidence(
    registry_rows: Sequence[PartyRegistryRow],
    website_records: Sequence[dict[str, Any]] | None,
    by_id: dict[str, PartyRegistryRow],
) -> list[PartyEvidenceRow]:
    evidence: list[PartyEvidenceRow] = []
    if website_records is not None:
        for rec in website_records:
            if not _is_public_clearance(rec.get("clearance_scope", PUBLIC_CLEARANCE_SCOPE)):
                continue
            party_id = resolve_party_id(
                ig_username=rec.get("ig_username"),
                party_name=rec.get("party_name"),
                explicit_party_id=rec.get("party_id"),
            )
            party = by_id.get(party_id)
            if party is None and party_id not in by_id:
                continue
            source_url = str(rec.get("source_url") or (party.website_url if party else "")).strip()
            if not source_url:
                continue
            excerpt = str(rec.get("verbatim_excerpt") or rec.get("summary") or "").strip()
            observed_at = str(rec.get("observed_at") or (party.verified_at if party else "") or "") or None
            attribution = str(
                rec.get("attribution_note")
                or f"Official party website record for {party.party_name if party else party_id}."
            ).strip()
            evidence.append(
                PartyEvidenceRow(
                    evidence_id=_deterministic_evidence_id("website", party_id, source_url, excerpt),
                    channel="website",
                    party_id=party_id,
                    subnation=normalize_subnation(rec.get("subnation") or (party.subnation if party else None)),
                    party_name=str(rec.get("party_name") or (party.party_name if party else party_id)),
                    source_url=source_url,
                    observed_at=observed_at,
                    language=_normalize_language(rec.get("language")),
                    policy_topic=_normalize_topic(rec.get("policy_topic")),
                    constitutional_claim_type=_normalize_claim_type(rec.get("constitutional_claim_type")),
                    verbatim_excerpt=excerpt,
                    attribution_note=attribution,
                    clearance_scope=PUBLIC_CLEARANCE_SCOPE,
                )
            )
        return evidence

    # Default baseline website entry per allowlisted party.
    for party in registry_rows:
        if not party.website_url:
            continue
        excerpt = f"Official contact/home page registered for {party.party_name}."
        evidence.append(
            PartyEvidenceRow(
                evidence_id=_deterministic_evidence_id("website", party.party_id, party.website_url, excerpt),
                channel="website",
                party_id=party.party_id,
                subnation=party.subnation,
                party_name=party.party_name,
                source_url=party.website_url,
                observed_at=party.verified_at,
                language="en",
                policy_topic="other",
                constitutional_claim_type="neutral_info",
                verbatim_excerpt=excerpt,
                attribution_note="Verified from dlt_sources/british_isles/fixtures/allowlist_parties.yaml.",
                clearance_scope=PUBLIC_CLEARANCE_SCOPE,
            )
        )
    return evidence


def _build_instagram_evidence(
    instagram_manifests: Sequence[dict[str, Any]] | None,
    by_handle: dict[str, PartyRegistryRow],
    allowlist_map: dict[str, PartyTarget],
) -> list[PartyEvidenceRow]:
    evidence: list[PartyEvidenceRow] = []
    for manifest in instagram_manifests or []:
        profile, posts, _media_items, _run, discourse_records = normalize_profile_manifest(
            manifest,
            allowlist_map=allowlist_map,
        )
        party = by_handle.get(profile.ig_username)
        if party is None:
            logger.debug("instagram_handle_not_in_party_registry", ig_username=profile.ig_username)
            continue

        # Prefer structured discourse_records where supplied for a source_url; fall back to posts.
        discourse_urls: set[str] = set()
        for rec in discourse_records:
            discourse_urls.add(rec.source_url)
            evidence.append(
                PartyEvidenceRow(
                    evidence_id=_deterministic_evidence_id(
                        "instagram", party.party_id, rec.source_url, rec.quoted_text
                    ),
                    channel="instagram",
                    party_id=party.party_id,
                    subnation=party.subnation,
                    party_name=party.party_name,
                    source_url=rec.source_url,
                    observed_at=rec.posted_at or profile.observed_at,
                    language=_normalize_language(rec.language),
                    policy_topic=_normalize_topic(rec.policy_topic),
                    constitutional_claim_type=_normalize_claim_type(rec.constitutional_claim_type),
                    verbatim_excerpt=rec.quoted_text,
                    attribution_note=rec.attribution_note,
                    clearance_scope=PUBLIC_CLEARANCE_SCOPE,
                )
            )

        for post in posts:
            if post.source_url in discourse_urls:
                continue
            evidence.append(
                PartyEvidenceRow(
                    evidence_id=_deterministic_evidence_id(
                        "instagram", party.party_id, post.source_url, post.caption_text
                    ),
                    channel="instagram",
                    party_id=party.party_id,
                    subnation=party.subnation,
                    party_name=party.party_name,
                    source_url=post.source_url,
                    observed_at=post.posted_at or post.observed_at or profile.observed_at,
                    language=_normalize_language(post.language),
                    policy_topic="other",
                    constitutional_claim_type="none",
                    verbatim_excerpt=post.caption_text,
                    attribution_note=f"Public Instagram post caption from @{profile.ig_username}.",
                    clearance_scope=PUBLIC_CLEARANCE_SCOPE,
                )
            )
    return evidence


def _load_public_deep_research_from_duckdb(duckdb_path: str | Path) -> list[dict[str, Any]]:
    path = Path(duckdb_path)
    if not path.is_file():
        return []
    con = duckdb.connect(str(path), read_only=True)
    try:
        tables = {row[0] for row in con.execute("SHOW TABLES").fetchall()}
        if "deep_research_documents" not in tables:
            return []
        cols = [row[1] for row in con.execute("PRAGMA table_info('deep_research_documents')").fetchall()]
        if "clearance_scope" not in cols:
            logger.warning(
                "deep_research_missing_clearance_scope",
                duckdb_path=str(path),
            )
            return []
        cur = con.execute(
            """
            SELECT *
            FROM deep_research_documents
            WHERE UPPER(TRIM(COALESCE(clearance_scope, ''))) = ?
            """,
            [PUBLIC_CLEARANCE_SCOPE],
        )
        col_names = [desc[0] for desc in cur.description]
        return [dict(zip(col_names, row, strict=True)) for row in cur.fetchall()]
    finally:
        con.close()


def _build_deep_research_evidence(
    deep_research_docs: Sequence[dict[str, Any]] | None,
    deep_research_duckdb: str | Path | None,
    by_id: dict[str, PartyRegistryRow],
    by_handle: dict[str, PartyRegistryRow],
) -> list[PartyEvidenceRow]:
    raw_docs: list[dict[str, Any]] = list(deep_research_docs or [])
    if deep_research_duckdb is not None:
        raw_docs.extend(_load_public_deep_research_from_duckdb(deep_research_duckdb))

    evidence: list[PartyEvidenceRow] = []
    for doc in raw_docs:
        # Strict zero-trust gate: ONLY explicitly PUBLIC rows are admitted.
        if not _is_public_clearance(doc.get("clearance_scope")):
            continue

        raw_handle = doc.get("ig_username")
        party: PartyRegistryRow | None = None
        if doc.get("party_id"):
            party = by_id.get(_slugify_party_id(str(doc["party_id"])))
        if party is None and raw_handle:
            party = by_handle.get(normalize_ig_username(str(raw_handle)))
        if party is None:
            continue

        source_url = str(doc.get("source_url") or doc.get("drive_url") or "").strip()
        if not source_url:
            continue
        excerpt = str(doc.get("verbatim_excerpt") or doc.get("summary") or doc.get("title") or "").strip()
        observed_at = str(doc.get("observed_at") or doc.get("created_at") or doc.get("exported_at") or "") or None
        attribution = str(
            doc.get("attribution_note")
            or f"PUBLIC Deep Research report referencing {party.party_name}."
        ).strip()

        evidence.append(
            PartyEvidenceRow(
                evidence_id=_deterministic_evidence_id(
                    "deep_research", party.party_id, source_url, excerpt
                ),
                channel="deep_research",
                party_id=party.party_id,
                subnation=party.subnation,
                party_name=party.party_name,
                source_url=source_url,
                observed_at=observed_at,
                language=_normalize_language(doc.get("language")),
                policy_topic=_normalize_topic(doc.get("policy_topic")),
                constitutional_claim_type=_normalize_claim_type(doc.get("constitutional_claim_type")),
                verbatim_excerpt=excerpt,
                attribution_note=attribution,
                clearance_scope=PUBLIC_CLEARANCE_SCOPE,
            )
        )
    return evidence


def _build_structured_channel_evidence(
    channel: str,
    records: Sequence[dict[str, Any]] | None,
    by_id: dict[str, PartyRegistryRow],
    by_handle: dict[str, PartyRegistryRow],
) -> list[PartyEvidenceRow]:
    """Build PUBLIC-only evidence rows for legislative, executive, or public-opinion channels."""
    if channel not in VALID_CHANNELS:
        msg = f"Unsupported evidence channel: {channel!r}"
        raise ValueError(msg)

    evidence: list[PartyEvidenceRow] = []
    for rec in records or []:
        if not _is_public_clearance(rec.get("clearance_scope")):
            continue

        party: PartyRegistryRow | None = None
        if rec.get("party_id"):
            party = by_id.get(_slugify_party_id(str(rec["party_id"])))
        if party is None and rec.get("ig_username"):
            party = by_handle.get(normalize_ig_username(str(rec["ig_username"])))
        if party is None:
            continue

        source_url = str(rec.get("source_url") or "").strip()
        if not source_url:
            continue
        excerpt = str(
            rec.get("verbatim_excerpt") or rec.get("perspective_summary") or rec.get("summary") or ""
        ).strip()
        observed_at = str(rec.get("observed_at") or rec.get("fieldwork_window") or "") or None
        attribution = str(
            rec.get("attribution_note")
            or f"PUBLIC {channel} record attributed for {party.party_name}."
        ).strip()

        evidence.append(
            PartyEvidenceRow(
                evidence_id=_deterministic_evidence_id(channel, party.party_id, source_url, excerpt),
                channel=channel,
                party_id=party.party_id,
                subnation=normalize_subnation(rec.get("subnation") or party.subnation),
                party_name=party.party_name,
                source_url=source_url,
                observed_at=observed_at,
                language=_normalize_language(rec.get("language")),
                policy_topic=_normalize_topic(rec.get("policy_topic")),
                constitutional_claim_type=_normalize_claim_type(rec.get("constitutional_claim_type")),
                verbatim_excerpt=excerpt,
                attribution_note=attribution,
                clearance_scope=PUBLIC_CLEARANCE_SCOPE,
            )
        )
    return evidence


# ---------------------------------------------------------------------------
# DuckDB Analytical Views
# ---------------------------------------------------------------------------


def create_party_analytics_views(
    conn: duckdb.DuckDBPyConnection,
    *,
    dataset_schema: str | None = None,
) -> tuple[str, str]:
    """Create neutral analytical SQL views over ``party_evidence_items``.

    Returns the qualified view names ``(v_party_subnation_coverage,
    v_party_topic_distribution)``.
    """
    if dataset_schema is not None and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", dataset_schema):
        raise ValueError(f"Invalid dataset_schema identifier: {dataset_schema!r}")

    prefix = f"{dataset_schema}." if dataset_schema else ""
    table_ref = f"{prefix}party_evidence_items"
    coverage_view = f"{prefix}v_party_subnation_coverage"
    topic_view = f"{prefix}v_party_topic_distribution"

    conn.execute(
        f"""
        CREATE OR REPLACE VIEW {coverage_view} AS
        SELECT
            subnation,
            party_id,
            party_name,
            channel,
            language,
            COUNT(*) AS evidence_count,
            MIN(observed_at) AS min_observed_at,
            MAX(observed_at) AS max_observed_at
        FROM {table_ref}
        GROUP BY subnation, party_id, party_name, channel, language
        ORDER BY subnation, party_id, channel, language
        """
    )

    conn.execute(
        f"""
        CREATE OR REPLACE VIEW {topic_view} AS
        SELECT
            subnation,
            party_id,
            party_name,
            policy_topic,
            constitutional_claim_type,
            COUNT(*) AS evidence_count
        FROM {table_ref}
        GROUP BY subnation, party_id, party_name, policy_topic, constitutional_claim_type
        ORDER BY subnation, party_id, policy_topic, constitutional_claim_type
        """
    )

    return coverage_view, topic_view


# ---------------------------------------------------------------------------
# DLT Source
# ---------------------------------------------------------------------------


@dlt.source(name="unified_party_evidence")
def unified_party_evidence_source(
    *,
    allowlist_path: str | Path = DEFAULT_ALLOWLIST_PATH,
    subnations: Sequence[str] | None = None,
    website_records: Sequence[dict[str, Any]] | None = None,
    instagram_manifests: Sequence[dict[str, Any]] | None = None,
    deep_research_docs: Sequence[dict[str, Any]] | None = None,
    deep_research_duckdb: str | Path | None = None,
    legislative_debate_records: Sequence[dict[str, Any]] | None = None,
    executive_statement_records: Sequence[dict[str, Any]] | None = None,
    public_opinion_records: Sequence[dict[str, Any]] | None = None,
):
    """Offline-first DLT source unifying public party evidence across up to 6 channels.

    Resources (both ``write_disposition="merge"``):
      - ``party_registry`` (primary_key: ``["party_id"]``)
      - ``party_evidence_items`` (primary_key: ``["evidence_id"]``)
    """
    registry_rows, by_id, by_handle = build_party_registry(
        allowlist_path,
        subnations=subnations,
    )
    allowlist_targets = load_party_allowlist(allowlist_path)
    allowlist_map = {t.ig_username: t for t in allowlist_targets}

    evidence_rows: list[PartyEvidenceRow] = []
    evidence_rows.extend(_build_website_evidence(registry_rows, website_records, by_id))
    evidence_rows.extend(_build_instagram_evidence(instagram_manifests, by_handle, allowlist_map))
    evidence_rows.extend(
        _build_deep_research_evidence(deep_research_docs, deep_research_duckdb, by_id, by_handle)
    )
    evidence_rows.extend(
        _build_structured_channel_evidence("legislative_debate", legislative_debate_records, by_id, by_handle)
    )
    evidence_rows.extend(
        _build_structured_channel_evidence("executive_statement", executive_statement_records, by_id, by_handle)
    )
    evidence_rows.extend(
        _build_structured_channel_evidence("public_opinion_survey", public_opinion_records, by_id, by_handle)
    )

    registry_dicts = [r.to_dlt_row() for r in registry_rows]
    evidence_dicts = [r.to_dlt_row() for r in evidence_rows]

    @dlt.resource(
        name="party_registry",
        write_disposition="merge",
        primary_key=["party_id"],
    )
    def party_registry() -> Iterator[dict[str, Any]]:
        yield from registry_dicts

    @dlt.resource(
        name="party_evidence_items",
        write_disposition="merge",
        primary_key=["evidence_id"],
    )
    def party_evidence_items() -> Iterator[dict[str, Any]]:
        yield from evidence_dicts

    return (party_registry, party_evidence_items)


__all__ = [
    "CANONICAL_PARTY_ID_BY_HANDLE",
    "PUBLIC_CLEARANCE_SCOPE",
    "SUBNATIONS",
    "VALID_CHANNELS",
    "PartyEvidenceRow",
    "PartyRegistryRow",
    "build_party_registry",
    "create_party_analytics_views",
    "normalize_subnation",
    "resolve_party_id",
    "unified_party_evidence_source",
]
