# CIANDLITHE — `agents/memory/vault_graphiti.py`
#
# Per openspec/changes/2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1/
# tasks.md Task 4.3:
#   Wraps `GraphitiMemoryStore(clearance_zone="PRIVATE_VAULT", private_vault=True)`
#   with `VaultGraphitiClient` and bi-temporal contradiction query helpers
#   (`record_event_fact(...)`, `detect_date_contradictions(events)`).
#
# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
#
# ZERO-EGRESS INVARIANT:
#   - Always instantiates `GraphitiMemoryStore` with
#     `clearance_zone="PRIVATE_VAULT", private_vault=True`.
#   - Rejects non-loopback FalkorDB / Bolt URIs.
#   - `detect_date_contradictions(events)` is pure-Python and deterministic.
"""Local Graphiti bi-temporal contradiction store for CIANDLITHE private vault."""

from __future__ import annotations

import logging
import re
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from typing import Any
from urllib.parse import urlparse

try:
    from agents.meaisinfhoghlaim.memory.graphiti_store import (
        PRIVATE_VAULT_EMBEDDER_MODEL,
        PRIVATE_VAULT_LOOPBACK_URL,
        GraphitiHit,
        GraphitiMemoryStore,
    )
except ImportError:  # pragma: no cover — fallback when sruth/ciandlithe is standalone on sys.path
    GraphitiMemoryStore = None  # type: ignore[assignment,misc]
    GraphitiHit = Any  # type: ignore[assignment,misc]
    PRIVATE_VAULT_LOOPBACK_URL = "http://127.0.0.1:8888/v1"
    PRIVATE_VAULT_EMBEDDER_MODEL = "embeddinggemma-2"

logger = logging.getLogger(__name__)

DEFAULT_VAULT_GROUP_ID = "ciandlithe_private_vault"
DEFAULT_VAULT_FALKOR_URI = "falkor://127.0.0.1:6379"
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_UK_DATE_RE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_ISO_DATE_PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


class ZeroEgressGraphError(ValueError):
    """Raised when a Graphiti vault store is pointed at a non-loopback host."""


def _assert_loopback_graph_uri(uri: str) -> str:
    parsed = urlparse(uri.strip())
    host = (parsed.hostname or "").lower()
    if host not in _LOOPBACK_HOSTS:
        raise ZeroEgressGraphError(
            f"Zero-egress violation: Graphiti vault URI '{uri}' must use a loopback host ({sorted(_LOOPBACK_HOSTS)})."
        )
    return uri.strip()


def _parse_event_date(raw: str) -> date | None:
    """Parse ISO-8601 date/timestamp or UK/IE ``DD/MM/YYYY`` into a ``date``."""
    text = (raw or "").strip()
    if not text:
        return None
    iso_match = _ISO_DATE_PREFIX_RE.match(text)
    if iso_match:
        try:
            return date.fromisoformat(iso_match.group(1))
        except ValueError:
            return None
    uk_match = _UK_DATE_RE.match(text)
    if uk_match:
        day, month, year = (int(uk_match.group(1)), int(uk_match.group(2)), int(uk_match.group(3)))
        try:
            return date(year, month, day)
        except ValueError:
            return None
    return None


def _normalize_key(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower())


@dataclass(frozen=True)
class TemporalEventFact:
    """One bi-temporal fact recorded from a private vault exhibit."""

    event_id: str
    entity_name: str
    claim_key: str
    event_date: str
    source_exhibit_id: str
    summary: str
    valid_at: str = ""
    ingested_at: str = ""
    track_tag: str = "CIVIL_PART_I"
    asserted_by: str = ""


@dataclass(frozen=True)
class DateContradiction:
    """A deterministic date conflict between two facts for the same entity + claim."""

    entity_name: str
    claim_key: str
    event_a_id: str
    event_b_id: str
    date_a: str
    date_b: str
    day_delta: int
    source_a: str
    source_b: str
    severity: str
    explanation: str


def _coerce_event_fact(item: TemporalEventFact | Mapping[str, Any], index: int) -> TemporalEventFact:
    if isinstance(item, TemporalEventFact):
        return item
    return TemporalEventFact(
        event_id=str(item.get("event_id") or f"evt-{index}"),
        entity_name=str(item.get("entity_name") or ""),
        claim_key=str(item.get("claim_key") or ""),
        event_date=str(item.get("event_date") or item.get("valid_at") or ""),
        source_exhibit_id=str(item.get("source_exhibit_id") or item.get("source") or ""),
        summary=str(item.get("summary") or ""),
        valid_at=str(item.get("valid_at") or item.get("event_date") or ""),
        ingested_at=str(item.get("ingested_at") or ""),
        track_tag=str(item.get("track_tag") or "CIVIL_PART_I"),
        asserted_by=str(item.get("asserted_by") or ""),
    )


def detect_date_contradictions(
    events: Sequence[TemporalEventFact | Mapping[str, Any]],
    *,
    min_day_delta: int = 1,
) -> list[DateContradiction]:
    """Pure-Python deterministic detector for conflicting event dates.

    Groups facts by ``(entity_name, claim_key)`` (case- and whitespace-normalized)
    and reports every unique pair whose parsed dates differ by at least
    ``min_day_delta`` days. Zero cloud egress; safe in CI/offline mode.
    """
    grouped: dict[tuple[str, str], list[tuple[TemporalEventFact, date]]] = defaultdict(list)

    for idx, raw_item in enumerate(events):
        fact = _coerce_event_fact(raw_item, idx)
        parsed = _parse_event_date(fact.event_date)
        if parsed is None:
            continue
        key = (_normalize_key(fact.entity_name), _normalize_key(fact.claim_key))
        if not key[0] or not key[1]:
            continue
        grouped[key].append((fact, parsed))

    contradictions: list[DateContradiction] = []
    for key in sorted(grouped):
        entries = sorted(grouped[key], key=lambda pair: (pair[1], pair[0].event_id))
        for i in range(len(entries)):
            fact_a, date_a = entries[i]
            for j in range(i + 1, len(entries)):
                fact_b, date_b = entries[j]
                delta = abs((date_b - date_a).days)
                if delta < min_day_delta:
                    continue
                if delta <= 7:
                    severity = "minor"
                elif delta <= 30:
                    severity = "material"
                else:
                    severity = "critical"
                contradictions.append(
                    DateContradiction(
                        entity_name=fact_a.entity_name,
                        claim_key=fact_a.claim_key,
                        event_a_id=fact_a.event_id,
                        event_b_id=fact_b.event_id,
                        date_a=date_a.isoformat(),
                        date_b=date_b.isoformat(),
                        day_delta=delta,
                        source_a=fact_a.source_exhibit_id,
                        source_b=fact_b.source_exhibit_id,
                        severity=severity,
                        explanation=(
                            f"Date conflict ({delta} days) for '{fact_a.entity_name}' / "
                            f"'{fact_a.claim_key}': {date_a.isoformat()} ({fact_a.source_exhibit_id}) "
                            f"vs {date_b.isoformat()} ({fact_b.source_exhibit_id})."
                        ),
                    )
                )

    return contradictions


class VaultGraphitiClient:
    """Zero-egress wrapper around ``GraphitiMemoryStore(clearance_zone="PRIVATE_VAULT", private_vault=True)``."""

    def __init__(
        self,
        *,
        group_id: str = DEFAULT_VAULT_GROUP_ID,
        uri: str | None = None,
        store: Any = None,
    ) -> None:
        safe_uri = _assert_loopback_graph_uri(uri or DEFAULT_VAULT_FALKOR_URI)
        self.group_id = group_id
        self.uri = safe_uri
        self.clearance_zone = "PRIVATE_VAULT"
        self.private_vault = True
        self.llm_base_url = PRIVATE_VAULT_LOOPBACK_URL
        self.embedder_model = PRIVATE_VAULT_EMBEDDER_MODEL
        self._recorded_facts: list[TemporalEventFact] = []

        if store is not None:
            self.store = store
        elif GraphitiMemoryStore is not None:
            self.store = GraphitiMemoryStore(
                group_id=self.group_id,
                uri=self.uri,
                clearance_zone="PRIVATE_VAULT",
                private_vault=True,
            )
        else:  # pragma: no cover
            self.store = None

    @property
    def recorded_facts(self) -> tuple[TemporalEventFact, ...]:
        """Return all locally buffered facts recorded during this client session."""
        return tuple(self._recorded_facts)

    async def record_event_fact(
        self,
        *,
        event_id: str,
        entity_name: str,
        claim_key: str,
        event_date: str,
        summary: str,
        source_exhibit_id: str,
        track_tag: str = "CIVIL_PART_I",
        asserted_by: str = "",
        persist: bool = True,
    ) -> dict[str, Any]:
        """Record a bi-temporal event fact locally and optionally persist to Graphiti."""
        now_iso = datetime.now(UTC).isoformat()
        parsed_date = _parse_event_date(event_date)
        valid_at = parsed_date.isoformat() if parsed_date is not None else event_date
        fact = TemporalEventFact(
            event_id=event_id,
            entity_name=entity_name,
            claim_key=claim_key,
            event_date=valid_at,
            source_exhibit_id=source_exhibit_id,
            summary=summary,
            valid_at=valid_at,
            ingested_at=now_iso,
            track_tag=track_tag,
            asserted_by=asserted_by,
        )
        self._recorded_facts.append(fact)

        persist_result: dict[str, Any] = {
            "ok": True,
            "status": "buffered_only",
            "error": None,
        }
        if persist and self.store is not None:
            ref_ts = (
                datetime(parsed_date.year, parsed_date.month, parsed_date.day, tzinfo=UTC)
                if parsed_date is not None
                else datetime.now(UTC)
            )
            episode_body = (
                f"entity={entity_name}\n"
                f"claim_key={claim_key}\n"
                f"event_date={valid_at}\n"
                f"source_exhibit_id={source_exhibit_id}\n"
                f"track_tag={track_tag}\n"
                f"asserted_by={asserted_by}\n"
                f"summary={summary}"
            )
            persist_result = await self.store.add_episode(
                name=f"ciandlithe_vault:{event_id}",
                episode_body=episode_body,
                source_description=f"private_vault:{source_exhibit_id}",
                reference_time=ref_ts,
                episode_type="text",
            )

        return {
            "fact": asdict(fact),
            "clearance_zone": self.clearance_zone,
            "private_vault": True,
            "graphiti": persist_result,
        }

    def detect_contradictions(
        self,
        events: Sequence[TemporalEventFact | Mapping[str, Any]] | None = None,
        *,
        min_day_delta: int = 1,
    ) -> list[DateContradiction]:
        """Run deterministic date-contradiction detection over given or buffered facts."""
        target = self._recorded_facts if events is None else events
        return detect_date_contradictions(target, min_day_delta=min_day_delta)

    def search_temporal(self, query: str, *, k: int = 5) -> list[GraphitiHit]:
        """Query the local PRIVATE_VAULT Graphiti store (returns ``[]`` if unavailable)."""
        if self.store is None:
            return []
        return list(self.store.search(query, k=k))


__all__ = [
    "DEFAULT_VAULT_FALKOR_URI",
    "DEFAULT_VAULT_GROUP_ID",
    "PRIVATE_VAULT_EMBEDDER_MODEL",
    "PRIVATE_VAULT_LOOPBACK_URL",
    "DateContradiction",
    "TemporalEventFact",
    "VaultGraphitiClient",
    "ZeroEgressGraphError",
    "detect_date_contradictions",
]
