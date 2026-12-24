"""Offline-first DLT source for Instagram public-profile case studies.

Loads verified political-party handles from
``dlt_sources/british_isles/fixtures/allowlist_parties.yaml`` (plus optional
user-provided profile handles), normalises exported/scraped profile manifests
into idempotent merge tables, records collector provenance including login-gated
or partial accessibility states, and validates neutral, source-attributed
political-discourse records grounded strictly in observable attributes.

Conventions:
  - Every ``@dlt.resource`` uses ``write_disposition="merge"`` with an explicit
    ``primary_key``.
  - Completely offline and deterministic: zero network calls are performed by
    this module.
  - Strictly factual and source-attributed: no fictional threat scores,
    propaganda rankings, or biased labels are emitted.
  - Does not touch ``leabharlann/`` or write outside caller-provided paths.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import structlog
import yaml

logger = structlog.get_logger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_ALLOWLIST_PATH = (
    Path(__file__).resolve().parent
    / "british_isles"
    / "fixtures"
    / "allowlist_parties.yaml"
)

ACCESS_STATUSES: frozenset[str] = frozenset(
    {"public_complete", "public_partial", "login_gated"}
)

MEDIA_TYPES: frozenset[str] = frozenset(
    {"image", "carousel", "video", "reel", "unknown"}
)

POLICY_TOPICS: frozenset[str] = frozenset(
    {
        "economy",
        "health",
        "education",
        "energy",
        "constitutional_status",
        "foreign_affairs",
        "election_campaign",
        "other",
    }
)

CONSTITUTIONAL_CLAIM_TYPES: frozenset[str] = frozenset(
    {
        "independence",
        "devolution_expansion",
        "union_maintenance",
        "policy_critique",
        "neutral_info",
        "none",
    }
)

SUPPORTED_LANGUAGES: frozenset[str] = frozenset(
    {"en", "cy", "gd", "ga", "sco", "other"}
)

_SECTION_JURISDICTION_PATTERNS: tuple[tuple[str, str], ...] = (
    ("republic of ireland", "IE"),
    ("northern ireland", "NI"),
    ("scotland", "SC"),
    ("wales", "CY"),
    ("uk-wide", "UK"),
)

_ENTRY_HANDLE_RE = re.compile(r"^\s*-\s*ig_username:\s*['\"]?([^'\"\s#]+)['\"]?")
_SECTION_HEADER_RE = re.compile(r"^\s*#\s*---\s*(.+?)\s*---\s*$")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def normalize_ig_username(handle: str) -> str:
    """Normalise an Instagram handle to lowercase without a leading ``@``."""
    cleaned = handle.strip().lstrip("@").strip("/").lower()
    if not cleaned:
        raise ValueError(f"Invalid empty Instagram handle: {handle!r}")
    return cleaned


def _deterministic_id(*parts: object, length: int = 20) -> str:
    """Return a deterministic truncated SHA-256 hex ID."""
    payload = "\x1f".join("" if p is None else str(p) for p in parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:length]


def _normalize_iso_timestamp(value: Any) -> str | None:
    """Normalise an ISO-8601 string, datetime, or epoch timestamp to UTC ISO."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        dt = value if value.tzinfo is not None else value.replace(tzinfo=UTC)
        return dt.astimezone(UTC).isoformat()
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(int(value), tz=UTC).isoformat()
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return text
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC).isoformat()
    return str(value)


def compute_file_sha256(path: str | Path) -> str:
    """Compute the lowercase hex SHA-256 digest of a local file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_section_jurisdictions(raw_text: str) -> dict[str, str]:
    """Extract jurisdiction codes per handle from section header comments."""
    current_jurisdiction = "unknown"
    mapping: dict[str, str] = {}
    for line in raw_text.splitlines():
        section_match = _SECTION_HEADER_RE.match(line)
        if section_match:
            header = section_match.group(1).lower()
            current_jurisdiction = "unknown"
            for needle, code in _SECTION_JURISDICTION_PATTERNS:
                if needle in header:
                    current_jurisdiction = code
                    break
            continue
        handle_match = _ENTRY_HANDLE_RE.match(line)
        if handle_match:
            mapping[normalize_ig_username(handle_match.group(1))] = current_jurisdiction
    return mapping


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PartyTarget:
    """One political-party or user-provided Instagram target."""

    ig_username: str
    party_name: str
    jurisdiction: str
    source_url: str
    wikipedia_title: str | None = None
    verified_at: str | None = None
    is_allowlisted: bool = True


@dataclass(frozen=True)
class ProfileRecord:
    """Normalised row for the ``profiles`` resource."""

    ig_username: str
    profile_url: str
    display_name: str | None
    party_name: str | None
    jurisdiction: str
    bio_text: str | None
    is_verified: bool | None
    is_allowlisted: bool
    access_status: str
    follower_count: int | None
    post_count_visible: int | None
    observed_at: str | None
    source_manifest_id: str

    def to_dlt_row(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PostRecord:
    """Normalised row for the ``posts`` resource."""

    post_id: str
    ig_username: str
    shortcode: str | None
    source_url: str
    posted_at: str | None
    caption_text: str
    media_type: str
    slide_count: int
    language: str
    observed_at: str | None
    source_manifest_id: str

    def to_dlt_row(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class MediaItemRecord:
    """Normalised per-slide media row for the ``media_items`` resource."""

    media_id: str
    post_id: str
    ig_username: str
    slide_index: int
    posted_at: str | None
    media_type: str
    local_path: str | None
    sha256_hash: str | None
    caption: str
    visual_description: str
    observed_at: str | None

    def to_dlt_row(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class IngestionRunRecord:
    """Collector provenance row for the ``ingestion_runs`` resource."""

    run_id: str
    source_manifest_id: str
    ig_username: str
    collector_tier: str
    access_status: str
    posts_captured: int
    media_items_captured: int
    gate_note: str | None
    observed_at: str | None

    def to_dlt_row(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DiscourseRecord:
    """Neutral, source-attributed political-discourse analysis record."""

    record_id: str
    source_url: str
    ig_username: str
    party_name: str
    posted_at: str | None
    quoted_text: str
    policy_topic: str
    constitutional_claim_type: str
    mentioned_entities: tuple[str, ...]
    language: str
    attribution_note: str

    def to_dlt_row(self) -> dict[str, Any]:
        row = asdict(self)
        row["mentioned_entities_json"] = json.dumps(
            list(row.pop("mentioned_entities")), ensure_ascii=False
        )
        return row


# ---------------------------------------------------------------------------
# Allowlist loading
# ---------------------------------------------------------------------------


def load_party_allowlist(
    allowlist_path: str | Path = DEFAULT_ALLOWLIST_PATH,
    *,
    jurisdictions: Sequence[str] | None = None,
    handles: Sequence[str] | None = None,
    extra_handles: Sequence[str] | None = None,
) -> list[PartyTarget]:
    """Load party targets from ``allowlist_parties.yaml`` with optional filters.

    Args:
        allowlist_path: Path to ``allowlist_parties.yaml``.
        jurisdictions: Optional list of jurisdiction codes to include
            (e.g. ``["SC", "CY", "UK"]``). Case-insensitive.
        handles: Optional list of Instagram handles to include
            (e.g. ``["snp", "@plaid_cymru", "labourparty"]``).
        extra_handles: Optional user-provided handles appended even if not
            present in ``allowlist_parties.yaml`` (flagged
            ``is_allowlisted=False``).

    Returns:
        Deduplicated list of :class:`PartyTarget` entries in deterministic order.
    """
    path = Path(allowlist_path)
    if not path.exists():
        raise FileNotFoundError(f"Party allowlist YAML not found: {path}")

    raw_text = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw_text) or {}
    entries = data.get("entries") or []
    if not isinstance(entries, list):
        raise ValueError(f"Expected 'entries' list in {path}")

    section_jurisdictions = _parse_section_jurisdictions(raw_text)
    jurisdiction_filter = (
        {j.strip().upper() for j in jurisdictions if j.strip()}
        if jurisdictions is not None
        else None
    )
    handle_filter = (
        {normalize_ig_username(h) for h in handles}
        if handles is not None
        else None
    )

    targets: list[PartyTarget] = []
    seen: set[str] = set()

    for entry in entries:
        if not isinstance(entry, dict) or not entry.get("ig_username"):
            continue
        username = normalize_ig_username(str(entry["ig_username"]))
        jurisdiction = str(
            entry.get("jurisdiction") or section_jurisdictions.get(username, "unknown")
        ).upper()
        if jurisdiction_filter is not None and jurisdiction not in jurisdiction_filter:
            continue
        if handle_filter is not None and username not in handle_filter:
            continue
        if username in seen:
            continue
        seen.add(username)
        targets.append(
            PartyTarget(
                ig_username=username,
                party_name=str(entry.get("name") or username),
                jurisdiction=jurisdiction,
                source_url=str(
                    entry.get("source_url") or f"https://www.instagram.com/{username}/"
                ),
                wikipedia_title=(
                    str(entry["wikipedia_title"])
                    if entry.get("wikipedia_title") is not None
                    else None
                ),
                verified_at=(
                    str(entry["verified_at"])
                    if entry.get("verified_at") is not None
                    else None
                ),
                is_allowlisted=True,
            )
        )

    if extra_handles:
        for raw_handle in extra_handles:
            username = normalize_ig_username(raw_handle)
            if username in seen:
                continue
            seen.add(username)
            targets.append(
                PartyTarget(
                    ig_username=username,
                    party_name=username,
                    jurisdiction="unknown",
                    source_url=f"https://www.instagram.com/{username}/",
                    is_allowlisted=False,
                )
            )

    return targets


# ---------------------------------------------------------------------------
# Normalisation & validation
# ---------------------------------------------------------------------------


def validate_discourse_record(
    raw: dict[str, Any],
    *,
    default_ig_username: str | None = None,
    default_party_name: str | None = None,
) -> DiscourseRecord:
    """Validate and normalise a neutral, source-attributed discourse record."""
    source_url = str(raw.get("source_url") or "").strip()
    if not source_url:
        raise ValueError("discourse_record requires a non-empty 'source_url'")

    raw_username = raw.get("ig_username") or default_ig_username
    if not raw_username:
        raise ValueError("discourse_record requires 'ig_username'")
    ig_username = normalize_ig_username(str(raw_username))

    party_name = str(raw.get("party_name") or default_party_name or ig_username).strip()
    posted_at = _normalize_iso_timestamp(raw.get("posted_at"))
    quoted_text = str(raw.get("quoted_text") or "").strip()

    policy_topic = str(raw.get("policy_topic") or "other").strip().lower()
    if policy_topic not in POLICY_TOPICS:
        raise ValueError(
            f"Invalid policy_topic {policy_topic!r}; expected one of {sorted(POLICY_TOPICS)}"
        )

    claim_type = str(raw.get("constitutional_claim_type") or "none").strip().lower()
    if claim_type not in CONSTITUTIONAL_CLAIM_TYPES:
        raise ValueError(
            f"Invalid constitutional_claim_type {claim_type!r}; "
            f"expected one of {sorted(CONSTITUTIONAL_CLAIM_TYPES)}"
        )

    language = str(raw.get("language") or "en").strip().lower()
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(
            f"Invalid language {language!r}; expected one of {sorted(SUPPORTED_LANGUAGES)}"
        )

    attribution_note = str(raw.get("attribution_note") or "").strip()
    if not attribution_note:
        raise ValueError("discourse_record requires a non-empty 'attribution_note'")

    raw_entities = raw.get("mentioned_entities") or []
    if isinstance(raw_entities, str):
        entities = tuple(e.strip() for e in raw_entities.split(",") if e.strip())
    elif isinstance(raw_entities, Sequence):
        entities = tuple(str(e).strip() for e in raw_entities if str(e).strip())
    else:
        raise ValueError("mentioned_entities must be a sequence of strings or comma-separated string")

    record_id = str(
        raw.get("record_id")
        or _deterministic_id(source_url, ig_username, quoted_text)
    )
    return DiscourseRecord(
        record_id=record_id,
        source_url=source_url,
        ig_username=ig_username,
        party_name=party_name,
        posted_at=posted_at,
        quoted_text=quoted_text,
        policy_topic=policy_topic,
        constitutional_claim_type=claim_type,
        mentioned_entities=entities,
        language=language,
        attribution_note=attribution_note,
    )


def _normalize_media_item(
    raw_item: dict[str, Any],
    *,
    post: PostRecord,
    default_index: int,
) -> MediaItemRecord:
    slide_index = int(raw_item.get("slide_index", default_index))
    media_type = str(raw_item.get("media_type") or post.media_type or "unknown").strip().lower()
    if media_type not in MEDIA_TYPES:
        media_type = "unknown"

    local_path_raw = raw_item.get("local_path")
    local_path = str(local_path_raw) if local_path_raw else None

    sha256_hash: str | None = None
    provided_hash = raw_item.get("sha256_hash")
    if provided_hash:
        sha256_hash = str(provided_hash).strip().lower()
    elif local_path:
        candidate = Path(local_path)
        if candidate.is_file():
            sha256_hash = compute_file_sha256(candidate)

    media_id = str(
        raw_item.get("media_id")
        or _deterministic_id(post.post_id, slide_index, sha256_hash or local_path or "")
    )
    return MediaItemRecord(
        media_id=media_id,
        post_id=post.post_id,
        ig_username=post.ig_username,
        slide_index=slide_index,
        posted_at=_normalize_iso_timestamp(raw_item.get("posted_at")) or post.posted_at,
        media_type=media_type,
        local_path=local_path,
        sha256_hash=sha256_hash,
        caption=str(raw_item.get("caption") if raw_item.get("caption") is not None else post.caption_text),
        visual_description=str(raw_item.get("visual_description") or "").strip(),
        observed_at=_normalize_iso_timestamp(raw_item.get("observed_at")) or post.observed_at,
    )


def normalize_profile_manifest(
    manifest: dict[str, Any],
    *,
    allowlist_map: dict[str, PartyTarget] | None = None,
) -> tuple[
    ProfileRecord,
    list[PostRecord],
    list[MediaItemRecord],
    IngestionRunRecord,
    list[DiscourseRecord],
]:
    """Normalise a single Instagram profile manifest dict into typed records."""
    ig_username = normalize_ig_username(str(manifest["ig_username"]))
    target = (allowlist_map or {}).get(ig_username)

    access_status = str(manifest.get("access_status") or "public_partial").strip().lower()
    if access_status not in ACCESS_STATUSES:
        raise ValueError(
            f"Invalid access_status {access_status!r}; expected one of {sorted(ACCESS_STATUSES)}"
        )

    observed_at = _normalize_iso_timestamp(manifest.get("observed_at"))
    source_manifest_id = str(
        manifest.get("source_manifest_id")
        or _deterministic_id(ig_username, manifest.get("collector_tier", "manual_manifest"), observed_at or "")
    )
    collector_tier = str(manifest.get("collector_tier") or "manual_manifest").strip()

    party_name = (
        str(manifest["party_name"])
        if manifest.get("party_name")
        else (target.party_name if target else None)
    )
    jurisdiction = (
        str(manifest["jurisdiction"]).upper()
        if manifest.get("jurisdiction")
        else (target.jurisdiction if target else "unknown")
    )

    profile = ProfileRecord(
        ig_username=ig_username,
        profile_url=str(manifest.get("profile_url") or f"https://www.instagram.com/{ig_username}/"),
        display_name=str(manifest["display_name"]) if manifest.get("display_name") is not None else None,
        party_name=party_name,
        jurisdiction=jurisdiction,
        bio_text=str(manifest["bio_text"]) if manifest.get("bio_text") is not None else None,
        is_verified=bool(manifest["is_verified"]) if manifest.get("is_verified") is not None else None,
        is_allowlisted=bool(manifest["is_allowlisted"]) if "is_allowlisted" in manifest else bool(target and target.is_allowlisted),
        access_status=access_status,
        follower_count=int(manifest["follower_count"]) if manifest.get("follower_count") is not None else None,
        post_count_visible=int(manifest["post_count_visible"]) if manifest.get("post_count_visible") is not None else None,
        observed_at=observed_at,
        source_manifest_id=source_manifest_id,
    )

    posts: list[PostRecord] = []
    media_items: list[MediaItemRecord] = []
    for raw_post in manifest.get("posts") or []:
        shortcode = str(raw_post["shortcode"]).strip() if raw_post.get("shortcode") else None
        source_url = str(
            raw_post.get("source_url")
            or (f"https://www.instagram.com/p/{shortcode}/" if shortcode else profile.profile_url)
        ).strip()
        post_id = str(
            raw_post.get("post_id")
            or _deterministic_id(ig_username, shortcode or source_url)
        )
        media_type = str(raw_post.get("media_type") or "unknown").strip().lower()
        if media_type not in MEDIA_TYPES:
            media_type = "unknown"
        language = str(raw_post.get("language") or "en").strip().lower()
        if language not in SUPPORTED_LANGUAGES:
            language = "other"
        raw_media = raw_post.get("media_items") or []
        post = PostRecord(
            post_id=post_id,
            ig_username=ig_username,
            shortcode=shortcode,
            source_url=source_url,
            posted_at=_normalize_iso_timestamp(raw_post.get("posted_at")),
            caption_text=str(raw_post.get("caption_text") or "").strip(),
            media_type=media_type,
            slide_count=int(raw_post.get("slide_count", len(raw_media) or 1)),
            language=language,
            observed_at=_normalize_iso_timestamp(raw_post.get("observed_at")) or observed_at,
            source_manifest_id=source_manifest_id,
        )
        posts.append(post)
        for idx, raw_item in enumerate(raw_media, start=1):
            media_items.append(_normalize_media_item(raw_item, post=post, default_index=idx))

    discourse_records = [
        validate_discourse_record(
            raw_rec,
            default_ig_username=ig_username,
            default_party_name=party_name or ig_username,
        )
        for raw_rec in (manifest.get("discourse_records") or [])
    ]

    run_id = _deterministic_id(source_manifest_id, ig_username, collector_tier, observed_at or "")
    ingestion_run = IngestionRunRecord(
        run_id=run_id,
        source_manifest_id=source_manifest_id,
        ig_username=ig_username,
        collector_tier=collector_tier,
        access_status=access_status,
        posts_captured=len(posts),
        media_items_captured=len(media_items),
        gate_note=str(manifest["gate_note"]) if manifest.get("gate_note") is not None else None,
        observed_at=observed_at,
    )

    return profile, posts, media_items, ingestion_run, discourse_records


def _load_manifests(
    manifests: Sequence[dict[str, Any] | str | Path] | None = None,
    manifest_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    loaded: list[dict[str, Any]] = []
    for item in manifests or []:
        if isinstance(item, dict):
            loaded.append(item)
        else:
            path = Path(item)
            with path.open(encoding="utf-8") as fh:
                loaded.append(json.load(fh))
    if manifest_dir is not None:
        directory = Path(manifest_dir)
        if not directory.exists():
            raise FileNotFoundError(f"Manifest directory not found: {directory}")
        discovered: dict[Path, Path] = {}
        for json_path in (
            *directory.glob("*.json"),
            *directory.glob("*/manifest.json"),
        ):
            resolved = json_path.resolve()
            if resolved not in discovered and json_path.is_file():
                discovered[resolved] = json_path
        for json_path in sorted(discovered.values(), key=lambda p: str(p)):
            with json_path.open(encoding="utf-8") as fh:
                loaded.append(json.load(fh))
    return loaded


# ---------------------------------------------------------------------------
# DLT source
# ---------------------------------------------------------------------------


@dlt.source(name="instagram_profile_case_study")
def instagram_profile_case_study_source(
    manifests: Sequence[dict[str, Any] | str | Path] | None = None,
    *,
    manifest_dir: str | Path | None = None,
    allowlist_path: str | Path = DEFAULT_ALLOWLIST_PATH,
    jurisdictions: Sequence[str] | None = None,
    handles: Sequence[str] | None = None,
    extra_handles: Sequence[str] | None = None,
):
    """Offline-first DLT source emitting normalised Instagram case-study tables.

    Resources (all ``write_disposition="merge"``):
      - ``profiles`` (primary_key: ``["ig_username"]``)
      - ``posts`` (primary_key: ``["post_id"]``)
      - ``media_items`` (primary_key: ``["media_id"]``)
      - ``ingestion_runs`` (primary_key: ``["run_id"]``)
      - ``discourse_records`` (primary_key: ``["record_id"]``)
    """
    targets = load_party_allowlist(
        allowlist_path,
        jurisdictions=jurisdictions,
        handles=handles,
        extra_handles=extra_handles,
    )
    allowlist_map = {t.ig_username: t for t in targets}
    raw_manifests = _load_manifests(manifests=manifests, manifest_dir=manifest_dir)

    normalized = [
        normalize_profile_manifest(m, allowlist_map=allowlist_map)
        for m in raw_manifests
    ]

    profile_rows = [bundle[0].to_dlt_row() for bundle in normalized]
    post_rows = [p.to_dlt_row() for bundle in normalized for p in bundle[1]]
    media_rows = [m.to_dlt_row() for bundle in normalized for m in bundle[2]]
    run_rows = [bundle[3].to_dlt_row() for bundle in normalized]
    discourse_rows = [d.to_dlt_row() for bundle in normalized for d in bundle[4]]

    @dlt.resource(
        name="profiles",
        write_disposition="merge",
        primary_key=["ig_username"],
    )
    def profiles() -> Iterator[dict[str, Any]]:
        yield from profile_rows

    @dlt.resource(
        name="posts",
        write_disposition="merge",
        primary_key=["post_id"],
    )
    def posts() -> Iterator[dict[str, Any]]:
        yield from post_rows

    @dlt.resource(
        name="media_items",
        write_disposition="merge",
        primary_key=["media_id"],
        columns={
            "local_path": {"data_type": "text", "nullable": True},
            "sha256_hash": {"data_type": "text", "nullable": True},
        },
    )
    def media_items() -> Iterator[dict[str, Any]]:
        yield from media_rows

    @dlt.resource(
        name="ingestion_runs",
        write_disposition="merge",
        primary_key=["run_id"],
    )
    def ingestion_runs() -> Iterator[dict[str, Any]]:
        yield from run_rows

    @dlt.resource(
        name="discourse_records",
        write_disposition="merge",
        primary_key=["record_id"],
    )
    def discourse_records() -> Iterator[dict[str, Any]]:
        yield from discourse_rows

    return (profiles, posts, media_items, ingestion_runs, discourse_records)


__all__ = [
    "ACCESS_STATUSES",
    "CONSTITUTIONAL_CLAIM_TYPES",
    "DEFAULT_ALLOWLIST_PATH",
    "MEDIA_TYPES",
    "POLICY_TOPICS",
    "SUPPORTED_LANGUAGES",
    "DiscourseRecord",
    "IngestionRunRecord",
    "MediaItemRecord",
    "PartyTarget",
    "PostRecord",
    "ProfileRecord",
    "compute_file_sha256",
    "instagram_profile_case_study_source",
    "load_party_allowlist",
    "normalize_ig_username",
    "normalize_profile_manifest",
    "validate_discourse_record",
]
