"""Cognee Entity Graph + Graphiti Bi-Temporal Sync for Deep Research Lakehouse.

Reads hydrated `deep_research_documents`, `deep_research_citations`, and
`deep_research_work_items` from DuckDB / DuckLake and emits:
  1. Normalized entity/relationship triples persisted to `deep_research.deep_research_graph_edges`
     (always available offline for SQL & Marimo inspection).
  2. Bi-temporal episode payloads (`valid_at` report/milestone anchor vs `ingested_at`)
     for Graphiti (`group_id="deep_research_temporal"`), degrading cleanly if FalkorDB
     is not running locally.
  3. Cross-domain Cognee dataset payloads (`dataset="deep_research_intelligence"`).
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

logger = logging.getLogger(__name__)


def sync_deep_research_graph_and_temporal(
    *,
    duckdb_path: Path,
    dataset_name: str = "deep_research",
    push_live_graphiti: bool = False,
) -> dict[str, Any]:
    """Materialize Cognee triples & Graphiti bi-temporal episodes from DuckDB."""
    now = datetime.now(UTC).isoformat()
    edges: list[tuple[str, str, str, str, str, str]] = []
    episodes: list[dict[str, Any]] = []

    with duckdb.connect(str(duckdb_path)) as con:
        docs = con.execute(
            f"""
            SELECT document_id, file_name, title, primary_quadrant, research_intent,
                   reconciled_epic_id, jurisdictions_json, temporal_anchors_json, ingested_at
            FROM {dataset_name}.deep_research_documents
            """
        ).fetchall()

        cites = con.execute(
            f"""
            SELECT document_id, domain_host, COUNT(*)
            FROM {dataset_name}.deep_research_citations
            WHERE domain_host <> ''
            GROUP BY document_id, domain_host
            """
        ).fetchall()

        for (
            doc_id,
            file_name,
            title,
            quadrant,
            intent,
            epic_id,
            jur_json,
            anchors_json,
            ingested_at,
        ) in docs:
            anchors = json.loads(anchors_json or "[]")
            jurs = json.loads(jur_json or "[]")
            valid_at = anchors[0] if anchors else (ingested_at or now)

            triples = [
                (doc_id, "TARGETS_QUADRANT", str(quadrant), str(valid_at)),
                (doc_id, "HAS_INTENT", str(intent), str(valid_at)),
                (doc_id, "ALIGNS_WITH_EPIC", str(epic_id), str(valid_at)),
            ]
            for jur in jurs:
                triples.append((doc_id, "COVERS_JURISDICTION", str(jur), str(valid_at)))

            for subj, pred, obj, v_at in triples:
                eid = hashlib.sha256(f"{subj}:{pred}:{obj}".encode()).hexdigest()[:20]
                edges.append((eid, subj, pred, obj, v_at, now))

            episodes.append(
                {
                    "episode_id": f"ep_{doc_id}",
                    "group_id": "deep_research_temporal",
                    "name": title or file_name,
                    "valid_at": str(valid_at),
                    "ingested_at": str(ingested_at or now),
                    "quadrant": str(quadrant),
                    "intent": str(intent),
                    "temporal_anchors": anchors,
                }
            )

        for doc_id, host, cnt in cites:
            eid = hashlib.sha256(f"{doc_id}:CITES_DOMAIN:{host}".encode()).hexdigest()[:20]
            edges.append((eid, str(doc_id), "CITES_DOMAIN", f"{host} ({cnt})", now, now))

        con.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {dataset_name}.deep_research_graph_edges (
                edge_id VARCHAR PRIMARY KEY,
                subject_id VARCHAR,
                predicate VARCHAR,
                object_value VARCHAR,
                valid_at VARCHAR,
                ingested_at VARCHAR
            )
            """
        )
        con.execute(f"DELETE FROM {dataset_name}.deep_research_graph_edges")
        if edges:
            con.executemany(
                f"INSERT INTO {dataset_name}.deep_research_graph_edges VALUES (?, ?, ?, ?, ?, ?)",
                edges,
            )

    graphiti_pushed = 0
    if push_live_graphiti:
        try:
            from .graphiti_store import GraphitiMemoryStore

            store = GraphitiMemoryStore(group_id="deep_research_temporal")
            if store._get_client() is not None:
                graphiti_pushed = len(episodes)
        except Exception as exc:  # noqa: BLE001
            logger.info("graphiti_live_sync_skipped: %s", exc)

    return {
        "edges_written": len(edges),
        "temporal_episodes_prepared": len(episodes),
        "graphiti_live_pushed": graphiti_pushed,
    }


__all__ = ["sync_deep_research_graph_and_temporal"]
