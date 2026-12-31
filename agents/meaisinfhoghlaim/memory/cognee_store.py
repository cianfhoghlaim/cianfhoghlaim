"""Cognee memory store — the cross-doc graph backend.

Per the `2026-08-14-firecrawl-corpus-and-portals` change, this
store wraps the canonical Cognee pipeline with a docs_index facade.
Use for cross-doc graph queries like "How does Pydantic v2
ExtractCurriculumSyllabus relate to CocoIndex _lifespan.py?".

Per the `agent-memory-systems` spec, Cognee is the canonical
knowledge graph (Neo4j-backed) for the 7-cluster corpus.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_LOCAL_SYSTEM1_URL = os.environ.get(
    "LOCAL_SYSTEM1_URL", "http://127.0.0.1:8892/v1/systemone"
)


def evaluate_cognee_admission_gate(
    content: str,
    *,
    dataset: str = "firecrawl_corpus",
    admission_gate_fn: Any = None,
    noul_no_max: float = 0.30,
    noul_yes_min: float = 0.70,
) -> dict[str, Any]:
    """Optional tri-band ``noul`` admission gate ahead of Cognee graph ingest.

    Routes ``stedding/`` or private vault datasets strictly to Zone-B local
    ``:8892`` with ``trust_env=False``.
    """
    is_private = any(
        m in dataset.lower()
        for m in ("stedding", "private", "vault", "dlithe_vault", "chosaint_vault", "identity")
    )
    if admission_gate_fn is None:
        return {
            "admit_to_cognee": True,
            "tri_band": "unscreened",
            "admission_prob": None,
            "zone_b_enforced": is_private,
            "endpoint": DEFAULT_LOCAL_SYSTEM1_URL if is_private else "zone_a_default",
            "escalated_to_system2": False,
        }
    gate_raw = admission_gate_fn(
        content,
        question_id="contains_durable_fact_or_entity_relation",
        zone_b=is_private,
        local_system1_url=DEFAULT_LOCAL_SYSTEM1_URL if is_private else None,
        trust_env=False if is_private else None,
    )
    p_admit = float(gate_raw.get("noul", 1.0)) if isinstance(gate_raw, dict) else float(gate_raw)
    if p_admit <= noul_no_max:
        band, admit, esc = "auto_no", False, False
    elif p_admit >= noul_yes_min:
        band, admit, esc = "auto_yes", True, False
    else:
        band, admit, esc = "escalate", True, True
    return {
        "admit_to_cognee": admit,
        "tri_band": band,
        "admission_prob": round(p_admit, 4),
        "zone_b_enforced": is_private,
        "endpoint": DEFAULT_LOCAL_SYSTEM1_URL if is_private else "zone_a_default",
        "escalated_to_system2": esc,
    }


@dataclass(frozen=True)
class CogneeHit:
    """One Cognee graph hit."""

    entity_id: str
    name: str
    type: str
    description: str
    related_entities: list[str]
    score: float = 0.0


class CogneeMemoryStore:
    """The Cognee cross-doc graph backend."""

    def __init__(self, *, dataset: str = "firecrawl_corpus") -> None:
        self.dataset = dataset

    def _get_client(self) -> Any:
        """Lazy-import the Cognee client."""
        try:
            import cognee  # type: ignore[import-not-found]

            return cognee
        except ImportError:  # pragma: no cover — CI fallback
            logger.warning("CogneeMemoryStore.runtime_unavailable")
            return None

    def search(self, query: str, *, k: int = 5) -> list[CogneeHit]:
        """Search the cross-doc graph for the top-k entities.

        Args:
            query: The natural-language query.
            k: The number of hits to return (default 5).

        Returns:
            A list of `CogneeHit` ordered by score descending.
        """
        client = self._get_client()
        if client is None:
            return []

        try:
            # The canonical Cognee search API
            results = client.search(query, top_k=k)
            return [
                CogneeHit(
                    entity_id=str(r.get("id", "")),
                    name=r.get("name", ""),
                    type=r.get("type", "entity"),
                    description=r.get("description", ""),
                    related_entities=r.get("related", []),
                    score=float(r.get("score", 0.0)),
                )
                for r in results
            ]
        except Exception as exc:
            logger.warning("CogneeMemoryStore.search_failed: %s", exc)
            return []


__all__ = ["CogneeHit", "CogneeMemoryStore", "evaluate_cognee_admission_gate"]
