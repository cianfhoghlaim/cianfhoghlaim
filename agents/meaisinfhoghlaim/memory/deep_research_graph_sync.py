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

import asyncio
import hashlib
import inspect
import json
import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

logger = logging.getLogger(__name__)


def _parse_reference_time(raw: str | None) -> datetime:
    """Parse an ISO/date anchor string into a timezone-aware UTC datetime."""
    if not raw:
        return datetime.now(UTC)
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    for candidate in (text, f"{text}T00:00:00+00:00"):
        try:
            dt = datetime.fromisoformat(candidate)
            return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)
        except ValueError:
            continue
    return datetime.now(UTC)


def _run_coro_sync(coro: Any) -> Any:
    """Execute an async coroutine safely whether or not an event loop is active."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _build_episode_body(ep: dict[str, Any], *, local_only_verified: bool) -> str:
    """Build a metadata-safe Graphiti/Cognee episode body honoring zero-egress."""
    lines = [
        f"Title: {ep['name']}",
        f"Document ID: {ep['document_id']}",
        f"Quadrant: {ep['quadrant']}",
        f"Intent: {ep['intent']}",
        f"Epic: {ep['epic_id']}",
        f"Jurisdictions: {', '.join(ep['jurisdictions']) or 'unspecified'}",
        f"Temporal anchors: {', '.join(ep['temporal_anchors']) or 'none'}",
        f"Privacy tier: {ep['privacy_tier']}",
    ]
    if ep.get("cited_domains"):
        lines.append(f"Cited domains: {', '.join(ep['cited_domains'][:10])}")
    if ep["privacy_tier"] != "zero_egress_stedding" or local_only_verified:
        if ep.get("summary_hint"):
            lines.append(f"Summary: {ep['summary_hint']}")
    return "\n".join(lines)


def sync_deep_research_graph_and_temporal(
    *,
    duckdb_path: Path,
    dataset_name: str = "deep_research",
    push_live_graphiti: bool = False,
    push_live_cognee: bool = False,
    graphiti_group_id: str = "deep_research_temporal",
    cognee_dataset_name: str = "deep_research_intelligence",
    graphiti_store: Any | None = None,
) -> dict[str, Any]:
    """Materialize Cognee triples & Graphiti bi-temporal episodes from DuckDB."""
    now = datetime.now(UTC).isoformat()
    edges: list[tuple[str, str, str, str, str, str]] = []
    episodes: list[dict[str, Any]] = []
    local_only_verified = os.environ.get("CIANFHOGHLAIM_GRAPH_LOCAL_ONLY", "true").lower() in {
        "1",
        "true",
        "yes",
    }

    with duckdb.connect(str(duckdb_path)) as con:
        cols = {
            r[0]
            for r in con.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = ? AND table_name = 'deep_research_documents'",
                [dataset_name],
            ).fetchall()
        }
        privacy_expr = "privacy_tier" if "privacy_tier" in cols else "'zero_egress_stedding'"

        docs = con.execute(
            f"""
            SELECT document_id, file_name, title, primary_quadrant, research_intent,
                   reconciled_epic_id, jurisdictions_json, temporal_anchors_json,
                   ingested_at, {privacy_expr}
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

        domains_by_doc: dict[str, list[str]] = {}
        for doc_id, host, cnt in cites:
            domains_by_doc.setdefault(str(doc_id), []).append(f"{host} ({cnt})")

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
            privacy_tier,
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
                    "document_id": str(doc_id),
                    "group_id": graphiti_group_id,
                    "name": title or file_name,
                    "valid_at": str(valid_at),
                    "ingested_at": str(ingested_at or now),
                    "quadrant": str(quadrant),
                    "intent": str(intent),
                    "epic_id": str(epic_id),
                    "jurisdictions": jurs,
                    "temporal_anchors": anchors,
                    "cited_domains": domains_by_doc.get(str(doc_id), []),
                    "privacy_tier": str(privacy_tier or "zero_egress_stedding"),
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
    graphiti_failed = 0
    graphiti_status = "disabled"
    if push_live_graphiti:
        try:
            store = graphiti_store
            if store is None:
                from .graphiti_store import GraphitiMemoryStore

                store = GraphitiMemoryStore(group_id=graphiti_group_id)

            if not hasattr(store, "add_episode"):
                graphiti_status = "unavailable"
            else:
                unavailable = False
                for ep in episodes:
                    body = _build_episode_body(ep, local_only_verified=local_only_verified)
                    ref_time = _parse_reference_time(ep["valid_at"])
                    call_res = store.add_episode(
                        name=ep["name"],
                        episode_body=body,
                        source_description="cianfhoghlaim_deep_research",
                        reference_time=ref_time,
                    )
                    if inspect.isawaitable(call_res):
                        call_res = _run_coro_sync(call_res)
                    if isinstance(call_res, dict):
                        status = call_res.get("status")
                        if call_res.get("ok"):
                            graphiti_pushed += 1
                        elif status == "unavailable":
                            unavailable = True
                            break
                        else:
                            graphiti_failed += 1
                    elif call_res:
                        graphiti_pushed += 1
                    else:
                        graphiti_failed += 1

                if unavailable and graphiti_pushed == 0:
                    graphiti_status = "unavailable"
                elif graphiti_failed > 0 and graphiti_pushed > 0:
                    graphiti_status = "partial_error"
                elif graphiti_failed > 0:
                    graphiti_status = "error"
                else:
                    graphiti_status = "pushed"
        except Exception as exc:  # noqa: BLE001
            logger.info("graphiti_live_sync_skipped: %s", exc)
            graphiti_status = "unavailable"

    cognee_added = 0
    cognee_status = "disabled"
    if push_live_cognee:
        try:
            import cognee  # type: ignore[import-not-found]

            payloads = [
                _build_episode_body(ep, local_only_verified=local_only_verified)
                for ep in episodes
            ]
            if payloads:
                async def _push_cognee() -> None:
                    await cognee.add(payloads, dataset_name=cognee_dataset_name)
                    await cognee.cognify(datasets=[cognee_dataset_name])

                _run_coro_sync(_push_cognee())
                cognee_added = len(payloads)
            cognee_status = "cognified"
        except Exception as exc:  # noqa: BLE001
            logger.info("cognee_live_sync_skipped: %s", exc)
            cognee_status = "unavailable"

    return {
        "edges_written": len(edges),
        "temporal_episodes_prepared": len(episodes),
        "graphiti_live_pushed": graphiti_pushed,
        "graphiti_failed": graphiti_failed,
        "graphiti_status": graphiti_status,
        "cognee_added": cognee_added,
        "cognee_status": cognee_status,
    }


__all__ = ["sync_deep_research_graph_and_temporal"]
