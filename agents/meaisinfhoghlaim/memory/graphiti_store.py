"""Graphiti memory store — the temporal knowledge graph backend.

Per the `2026-08-14-firecrawl-corpus-and-portals` change, this
store wraps Graphiti (the canonical temporal knowledge graph
backend) with a docs_index facade. Use for temporal queries like
"What was the Dagster API in version 1.10?".

Per the `agent-memory-systems` spec, Graphiti is the recommended
default for temporal versioning because of the bi-temporal model
(event time + ingestion time).
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)

PRIVATE_VAULT_LOOPBACK_URL = "http://127.0.0.1:8888/v1"
PRIVATE_VAULT_EMBEDDER_MODEL = "embeddinggemma-2"


@dataclass(frozen=True)
class GraphitiHit:
    """One Graphiti temporal-graph hit."""

    entity_id: str
    entity_name: str
    entity_type: str
    valid_at: str  # event time
    ingested_at: str  # ingestion time
    summary: str
    score: float = 0.0


class GraphitiMemoryStore:
    """The Graphiti temporal knowledge graph backend.

    Uses the canonical `graphiti_core` package with the canonical
    FalkorDB driver (per the `.agents/skills/agent-memory-systems/SKILL.md`).
    """

    def __init__(
        self,
        *,
        group_id: str = "firecrawl_corpus",
        uri: str | None = None,
        clearance_zone: str = "OSINT",
        private_vault: bool = False,
    ) -> None:
        self.group_id = group_id
        self.uri = uri or os.environ.get("FALKORDB_URI", "falkor://localhost:6379")
        self.clearance_zone = (
            "PRIVATE_VAULT" if private_vault else clearance_zone.upper()
        )
        self.private_vault = bool(
            private_vault or self.clearance_zone == "PRIVATE_VAULT"
        )
        self.llm_base_url: str | None = (
            PRIVATE_VAULT_LOOPBACK_URL if self.private_vault else None
        )
        self.embedder_model: str | None = (
            PRIVATE_VAULT_EMBEDDER_MODEL if self.private_vault else None
        )

    def _build_private_vault_clients(self) -> tuple[Any, Any]:
        """Build loopback-only LLM & embedder clients for PRIVATE_VAULT mode.

        Strictly pins both LLM and embedder to ``http://127.0.0.1:8888/v1``
        and ``embeddinggemma-2`` with zero external cloud fallback.
        """
        from graphiti_core.embedder.openai import (  # type: ignore[import-not-found]
            OpenAIEmbedder,
            OpenAIEmbedderConfig,
        )
        from graphiti_core.llm_client.config import (  # type: ignore[import-not-found]
            LLMConfig,
        )
        from graphiti_core.llm_client.openai_generic_client import (  # type: ignore[import-not-found]
            OpenAIGenericClient,
        )

        llm_config = LLMConfig(
            api_key="local-unsloth",
            base_url=PRIVATE_VAULT_LOOPBACK_URL,
            model=os.environ.get(
                "PRIVATE_VAULT_LLM_MODEL", "unsloth/gemma-4-26B-A4B-it-GGUF"
            ),
        )
        embedder_config = OpenAIEmbedderConfig(
            api_key="local-unsloth",
            base_url=PRIVATE_VAULT_LOOPBACK_URL,
            embedding_model=PRIVATE_VAULT_EMBEDDER_MODEL,
        )
        return (
            OpenAIGenericClient(config=llm_config),
            OpenAIEmbedder(config=embedder_config),
        )

    def _get_client(self) -> Any:
        """Lazy-import the Graphiti client (CI-safe)."""
        try:
            from graphiti_core import Graphiti  # type: ignore[import-not-found]

            if self.private_vault:
                llm_client, embedder = self._build_private_vault_clients()
                return Graphiti(
                    uri=self.uri,
                    group_id=self.group_id,
                    llm_client=llm_client,
                    embedder=embedder,
                )

            return Graphiti(
                uri=self.uri,
                group_id=self.group_id,
            )
        except ImportError:  # pragma: no cover — CI fallback
            if self.private_vault:
                logger.warning(
                    "GraphitiMemoryStore.private_vault_runtime_unavailable"
                )
            else:
                logger.warning("GraphitiMemoryStore.runtime_unavailable")
            return None

    async def add_episode(
        self,
        *,
        name: str,
        episode_body: str,
        source_description: str = "cianfhoghlaim_deep_research",
        reference_time: datetime | None = None,
        episode_type: str = "text",
        admission_gate_fn: Any = None,
        noul_no_max: float = 0.30,
        noul_yes_min: float = 0.70,
    ) -> dict[str, Any]:
        """Persist one bi-temporal episode into Graphiti (FalkorDB backend).

        Optional ``admission_gate_fn`` evaluates tri-band ``noul``
        (``contains_durable_fact_or_entity_relation``) before expensive graph
        extraction. Episodes mentioning ``stedding/`` or private vaults route
        strictly to Zone-B local ``:8892``.

        Returns a structured status dict:
        ``{"ok": bool, "status": "pushed" | "skipped_by_system1" | "unavailable" | "error", "error": str | None}``.
        """
        if admission_gate_fn is not None:
            local_s1 = os.environ.get("LOCAL_SYSTEM1_URL", "http://127.0.0.1:8892/v1/systemone")
            is_private = any(
                m in f"{source_description} {name}".lower()
                for m in ("stedding", "private", "vault", "dlithe_vault", "chosaint_vault", "identity")
            )
            gate_raw = admission_gate_fn(
                episode_body,
                question_id="contains_durable_fact_or_entity_relation",
                zone_b=is_private,
                local_system1_url=local_s1 if is_private else None,
                trust_env=False if is_private else None,
            )
            p_admit = float(gate_raw.get("noul", 1.0)) if isinstance(gate_raw, dict) else float(gate_raw)
            if p_admit <= noul_no_max:
                return {
                    "ok": True,
                    "status": "skipped_by_system1",
                    "error": None,
                    "admission_prob": round(p_admit, 4),
                    "zone_b_enforced": is_private,
                    "escalated_to_system2": False,
                }
            _escalate = noul_no_max < p_admit < noul_yes_min
        else:
            _escalate = False

        client = self._get_client()
        if client is None:
            return {
                "ok": False,
                "status": "unavailable",
                "error": "graphiti_runtime_unavailable",
            }
        try:
            from graphiti_core.nodes import EpisodeType  # type: ignore[import-not-found]

            ep_type = getattr(EpisodeType, episode_type, EpisodeType.text)
            ref_ts = reference_time or datetime.now(UTC)
            await client.add_episode(
                name=name,
                episode_body=episode_body,
                source=ep_type,
                source_description=source_description,
                reference_time=ref_ts,
            )
            return {"ok": True, "status": "pushed", "error": None}
        except Exception as exc:
            logger.warning("GraphitiMemoryStore.add_episode_failed: %s", exc)
            return {"ok": False, "status": "error", "error": str(exc)}

    def search(self, query: str, *, k: int = 5) -> list[GraphitiHit]:
        """Search the temporal graph for the top-k entities.

        Args:
            query: The natural-language query (e.g.
                "What was the Dagster API in version 1.10?").
            k: The number of hits to return (default 5).

        Returns:
            A list of `GraphitiHit` ordered by score descending.
        """
        client = self._get_client()
        if client is None:
            return []

        try:
            results = client.search(query, limit=k)
            return [
                GraphitiHit(
                    entity_id=str(r.uuid),
                    entity_name=r.name,
                    entity_type=str(r.labels[0]) if r.labels else "entity",
                    valid_at=str(r.created_at),
                    ingested_at=str(r.created_at),
                    summary=r.summary,
                    score=float(r.score) if hasattr(r, "score") else 0.0,
                )
                for r in results
            ]
        except Exception as exc:
            logger.warning("GraphitiMemoryStore.search_failed: %s", exc)
            return []


__all__ = [
    "GraphitiHit",
    "GraphitiMemoryStore",
    "PRIVATE_VAULT_EMBEDDER_MODEL",
    "PRIVATE_VAULT_LOOPBACK_URL",
]
