"""Additive dlt helper wrapping System1DecisionTriage with caching & Zone-B isolation.

Provides a lightweight, backward-compatible pre-filter and annotation layer for
`dlt` resources feeding DuckLake 1.0 + LanceDB tables without modifying
`dlt_sources/common/source_adapters.py` (`NormalizedPage`).

Features:
- Content-addressed cache key: ``(sha256(trim(text)), jev_prompt_hash)``
- Strict Zone-B (``stedding/``, ``dlithe_vault``, ``chosaint_vault``, ``identity``)
  symlink-resolved zero-egress guard via ``is_zone_b_private()``
- Additive System-1 metadata columns:
  ``jev_confidence``, ``jev_backend``, ``jev_model_version``,
  ``jev_prompt_hash``, ``escalated_to_system2``
- DuckLake 1.0 inlining flush hint helper reusing ``DEFAULT_DATA_INLINING_ROW_LIMIT``
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dlt_sources.common.ducklake_options import DEFAULT_DATA_INLINING_ROW_LIMIT

try:
    from cianfhoghlaim.model_registry.offline_registry import (
        is_zone_b_private as _registry_is_zone_b_private,
    )
except ImportError:  # pragma: no cover - fallback when model_registry unavailable
    _registry_is_zone_b_private = None

_ZONE_B_MARKERS = ("stedding", "dlithe_vault", "chosaint_vault", "identity")

SYSTEM1_METADATA_COLUMNS: tuple[str, ...] = (
    "jev_confidence",
    "jev_backend",
    "jev_model_version",
    "jev_prompt_hash",
    "escalated_to_system2",
)


def is_zone_b_private(source_path: str | Path | None) -> bool:
    """Resolve symlinks and return True if path lies inside any Zone-B vault."""
    if _registry_is_zone_b_private is not None:
        return bool(_registry_is_zone_b_private(source_path))
    if not source_path:
        return False
    resolved_parts = {p.lower() for p in Path(source_path).expanduser().resolve().parts}
    return any(marker in resolved_parts for marker in _ZONE_B_MARKERS)


def compute_content_sha256(text: str) -> str:
    """Compute canonical SHA-256 over stripped text (matches SQL ``sha256(trim(text))``)."""
    return hashlib.sha256((text or "").strip().encode("utf-8")).hexdigest()


def compute_jev_prompt_hash(model_id: str, question_spec: Mapping[str, Any]) -> str:
    """Hash pinned model version + normalized question schema (16 hex chars)."""
    payload = json.dumps(
        {"model": model_id, "spec": dict(question_spec)},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def ducklake_flush_hint_sql(
    catalog: str = "oideachais",
    *,
    schema_name: str = "system1_cache",
    table_name: str = "chunk_judgments",
    delta_count: int = 0,
    inlining_row_limit: int = DEFAULT_DATA_INLINING_ROW_LIMIT,
) -> str | None:
    """Return a DuckLake ``ducklake_flush_inlined_data`` SQL statement when delta exceeds limit."""
    if delta_count < inlining_row_limit:
        return None
    return (
        f"CALL ducklake_flush_inlined_data('{catalog}', "
        f"schema_name => '{schema_name}', table_name => '{table_name}');"
    )


@dataclass
class System1CacheStore:
    """In-memory content-addressed cache keyed by ``(content_sha256, jev_prompt_hash)``."""

    _entries: dict[tuple[str, str], dict[str, Any]] = field(default_factory=dict)

    def get(self, content_sha256: str, jev_prompt_hash: str) -> dict[str, Any] | None:
        return self._entries.get((content_sha256, jev_prompt_hash))

    def put(
        self,
        content_sha256: str,
        jev_prompt_hash: str,
        metadata: dict[str, Any],
    ) -> None:
        self._entries[(content_sha256, jev_prompt_hash)] = dict(metadata)

    def __len__(self) -> int:
        return len(self._entries)


def _extract_decision_metadata(
    decision: Any,
    *,
    default_model_version: str,
    jev_prompt_hash: str,
) -> dict[str, Any]:
    """Normalize either legacy ``TriageDecision`` or expanded ``TriageDecisionRecord``."""
    confidence = getattr(decision, "jev_confidence", None)
    if confidence is None:
        confidence = getattr(decision, "confidence", 0.0)
    backend = getattr(decision, "jev_backend", None) or getattr(
        decision, "backend", "offline_heuristic"
    )
    model_version = getattr(decision, "jev_model_version", None) or default_model_version
    escalated = getattr(decision, "escalated_to_system2", None)
    if escalated is None:
        escalated = bool(getattr(decision, "escalate_to_system2", False))
    prompt_hash = getattr(decision, "jev_prompt_hash", None) or jev_prompt_hash
    return {
        "jev_confidence": float(confidence),
        "jev_backend": str(backend),
        "jev_model_version": str(model_version),
        "jev_prompt_hash": str(prompt_hash),
        "escalated_to_system2": bool(escalated),
    }


def filter_and_annotate_rows(
    rows: Iterable[dict[str, Any]],
    *,
    text_field: str = "text",
    id_field: str = "id",
    path_field: str | None = "source_path",
    prompt: str = "Does this chunk contain substantive domain content rather than boilerplate?",
    model_id: str = "jev-1.16.0",
    question_kind: str = "noul",
    min_confidence_to_keep: float = 0.0,
    keep_escalated: bool = True,
    cache: System1CacheStore | None = None,
    triage: Any | None = None,
    dry_run: bool = False,
    inlining_row_limit: int = DEFAULT_DATA_INLINING_ROW_LIMIT,
) -> Iterator[dict[str, Any]]:
    """Evaluate uncached rows via ``System1DecisionTriage`` and yield annotated copies.

    - Strictly enforces ``is_zone_b_private()`` so Zone-B rows never route to cloud APIs.
    - Preserves all original row fields and adds only optional ``SYSTEM1_METADATA_COLUMNS``.
    - Uses ``DEFAULT_DATA_INLINING_ROW_LIMIT`` as the default flush-hint threshold.
    """
    _ = inlining_row_limit  # documented default for callers checking flush_hint_sql
    question_spec = {"type": question_kind, "instructions": prompt}
    prompt_hash = compute_jev_prompt_hash(model_id, question_spec)
    cache_store = cache if cache is not None else System1CacheStore()

    if triage is None:
        from cianfhoghlaim.dlt_common.system1_decision_triage import (
            System1DecisionTriage,
        )

        triage = System1DecisionTriage()

    for idx, row in enumerate(rows):
        out = dict(row)
        text = str(out.get(text_field) or "")
        if not text.strip():
            continue
        content_hash = compute_content_sha256(text)
        source_path = out.get(path_field) if path_field else None
        zone_b = is_zone_b_private(source_path)

        cached = cache_store.get(content_hash, prompt_hash)
        if cached is not None:
            meta = dict(cached)
        else:
            row_id = str(out.get(id_field) or f"row_{idx}")
            decisions = triage.triage_rows(
                [out],
                id_field=id_field if id_field in out else text_field,
                text_field=text_field,
                prompt=prompt,
                mode=question_kind if question_kind in ("noul", "choice", "score") else "noul",
                source_path=source_path,
                dry_run=dry_run,
            )
            if decisions:
                meta = _extract_decision_metadata(
                    decisions[0],
                    default_model_version=model_id if not zone_b else "local_systemone",
                    jev_prompt_hash=prompt_hash,
                )
            else:
                meta = {
                    "jev_confidence": 0.0,
                    "jev_backend": "offline_heuristic",
                    "jev_model_version": model_id if not zone_b else "local_systemone",
                    "jev_prompt_hash": prompt_hash,
                    "escalated_to_system2": True,
                }
            # Enforce hard zero-egress metadata assertion on Zone-B rows
            if zone_b and meta["jev_backend"] in {
                "typesafe_jev",
                "motherduck_jev",
                "gemini_decisions",
                "gemini_decisions_v2",
            }:
                raise PermissionError(
                    f"ZERO-EGRESS VIOLATION: Zone-B row '{row_id}' routed to cloud backend '{meta['jev_backend']}'"
                )
            cache_store.put(content_hash, prompt_hash, meta)

        out.update(meta)
        keep = meta["jev_confidence"] >= min_confidence_to_keep or (
            keep_escalated and meta["escalated_to_system2"]
        )
        if keep:
            yield out


__all__ = [
    "DEFAULT_DATA_INLINING_ROW_LIMIT",
    "SYSTEM1_METADATA_COLUMNS",
    "System1CacheStore",
    "compute_content_sha256",
    "compute_jev_prompt_hash",
    "ducklake_flush_hint_sql",
    "filter_and_annotate_rows",
    "is_zone_b_private",
]
