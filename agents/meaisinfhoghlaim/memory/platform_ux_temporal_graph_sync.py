"""Bi-Temporal DuckDB + Graphiti (`EpisodeType.json`) Synchronizer & Point-in-Time Query Engine.

Bridges `dlt_sources.platform_ux_temporal_graph` into:
  1. Deterministic DuckDB / DuckLake relational + graph tables supporting:
     - `query_temporal_graph_as_of(as_of_date)` — true `[valid_from, valid_until)` time-travel slices
     - `diff_temporal_graph_windows(early_date, late_date)` — structural era-to-era diffing
     - `query_stock_to_captive_ux_causal_chains()` — joins equity drawdowns & SEC 10-K ARPU pressure
       to euphemistic software-update docs, captive UX dark patterns, and UK/ROI/EU countermeasures.
  2. Graphiti (`graphiti-core 0.32.1`, FalkorDB backend) structured `EpisodeType.json` episodes
     (`group_id="platform_ux_temporal_audit"`), degrading cleanly when FalkorDB is offline.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import duckdb

from dlt_sources.platform_ux_temporal_graph import (
    APPLICATIONS_CATALOG,
    CAPTIVE_UX_CHANGES,
    PUBLIC_ISSUERS,
    REGULATORY_AND_DEFENSIVE_COUNTERMEASURES,
    SOFTWARE_UPDATE_DOCS,
    STOCK_AND_ARPU_REGIMES,
    build_bitemporal_graph_records,
    platform_ux_temporal_graph_source,
)

logger = logging.getLogger(__name__)

DATASET_NAME = "platform_ux_temporal_graph"


def _parse_reference_time(raw: str | None) -> datetime:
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
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def materialize_platform_ux_temporal_duckdb(
    duckdb_path: Path,
    *,
    dataset_name: str = DATASET_NAME,
    use_local_scrapes: bool = True,
) -> dict[str, Any]:
    """Materialize all 6 bi-temporal tables into a DuckDB file via DLT `merge`."""
    if duckdb_path.stem == dataset_name:
        raise ValueError(
            f"DuckDB filename stem ({duckdb_path.stem!r}) must differ from dataset_name ({dataset_name!r}) "
            "to avoid DuckDB catalog-vs-schema binder ambiguity (use e.g. 'platform_ux_temporal_lakehouse.duckdb')."
        )
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    pipelines_dir = duckdb_path.parent / ".dlt_pipelines"
    pipeline = dlt.pipeline(
        pipeline_name=f"cianfhoghlaim_{duckdb_path.stem}",
        pipelines_dir=str(pipelines_dir),
        destination=dlt.destinations.duckdb(str(duckdb_path)),
        dataset_name=dataset_name,
    )
    load_info = pipeline.run(
        platform_ux_temporal_graph_source(use_local_scrapes=use_local_scrapes)
    )
    with duckdb.connect(str(duckdb_path), read_only=True) as con:
        counts = {
            tbl: con.execute(f"SELECT COUNT(*) FROM {dataset_name}.{tbl}").fetchone()[0]
            for tbl in (
                "stock_and_arpu_regimes",
                "software_update_docs",
                "captive_ux_changes",
                "regulatory_and_defensive_countermeasures",
                "temporal_graph_nodes",
                "temporal_graph_edges",
            )
        }
    return {
        "duckdb_path": str(duckdb_path),
        "dataset_name": dataset_name,
        "has_failed_jobs": bool(load_info.has_failed_jobs),
        "table_counts": counts,
    }


def build_in_memory_temporal_graph_duckdb() -> duckdb.DuckDBPyConnection:
    """Create a fast in-memory DuckDB mirror of the bi-temporal tables for SQL & Marimo queries."""
    con = duckdb.connect(":memory:")
    nodes, edges = build_bitemporal_graph_records()

    con.execute(
        """
        CREATE TABLE temporal_graph_nodes (
            node_id VARCHAR PRIMARY KEY,
            node_type VARCHAR,
            platform_slug VARCHAR,
            label VARCHAR,
            valid_from VARCHAR,
            valid_until VARCHAR,
            recorded_at VARCHAR,
            ingested_at VARCHAR,
            source_url VARCHAR,
            attributes_json VARCHAR
        )
        """
    )
    con.executemany(
        "INSERT INTO temporal_graph_nodes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                n["node_id"],
                n["node_type"],
                n["platform_slug"],
                n["label"],
                n["valid_from"],
                n["valid_until"],
                n["recorded_at"],
                n["ingested_at"],
                n["source_url"],
                n["attributes_json"],
            )
            for n in nodes
        ],
    )

    con.execute(
        """
        CREATE TABLE temporal_graph_edges (
            edge_id VARCHAR PRIMARY KEY,
            source_node_id VARCHAR,
            predicate VARCHAR,
            target_node_id VARCHAR,
            valid_from VARCHAR,
            valid_until VARCHAR,
            recorded_at VARCHAR,
            ingested_at VARCHAR,
            lead_lag_days INTEGER,
            doc_euphemism_divergence_score DOUBLE,
            weight DOUBLE,
            evidence_url VARCHAR,
            properties_json VARCHAR
        )
        """
    )
    con.executemany(
        "INSERT INTO temporal_graph_edges VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                e["edge_id"],
                e["source_node_id"],
                e["predicate"],
                e["target_node_id"],
                e["valid_from"],
                e["valid_until"],
                e["recorded_at"],
                e["ingested_at"],
                e["lead_lag_days"],
                e["doc_euphemism_divergence_score"],
                e["weight"],
                e["evidence_url"],
                e["properties_json"],
            )
            for e in edges
        ],
    )
    return con


def _relevant_node_ids_for_platform(platform_slug: str) -> set[str]:
    slug = platform_slug.strip().lower()
    ids: set[str] = {f"app:{slug}", f"era:{slug}:early_bounded_utility"}
    issuer_ids: set[str] = set()
    for app in APPLICATIONS_CATALOG:
        if app["platform_slug"] == slug:
            issuer_ids.add(app["issuer_id"])
            ids.add(app["issuer_id"])
    for iss in PUBLIC_ISSUERS:
        if iss["issuer_id"] in issuer_ids:
            for reg in STOCK_AND_ARPU_REGIMES:
                if reg["issuer_id"] == iss["issuer_id"]:
                    ids.add(reg["regime_id"])
    for doc in SOFTWARE_UPDATE_DOCS:
        if doc["platform_slug"] == slug:
            ids.add(doc["doc_id"])
    ux_ids: set[str] = set()
    for ux in CAPTIVE_UX_CHANGES:
        if ux["platform_slug"] == slug:
            ids.add(ux["change_id"])
            ux_ids.add(ux["change_id"])
    for cm in REGULATORY_AND_DEFENSIVE_COUNTERMEASURES:
        targets = set(json.loads(cm["targets_change_ids_json"]))
        if targets & ux_ids:
            ids.add(cm["countermeasure_id"])
    return ids


def query_temporal_graph_as_of(
    as_of_date: str,
    *,
    platform_slug: str | None = None,
    duckdb_path: Path | None = None,
    dataset_name: str = DATASET_NAME,
) -> dict[str, Any]:
    """Evaluate a bi-temporal `[valid_from, valid_until)` point-in-time slice of the graph."""
    anchor = as_of_date.strip()[:10]
    if duckdb_path is not None and duckdb_path.exists():
        con = duckdb.connect(str(duckdb_path), read_only=True)
        nodes_tbl = f"{dataset_name}.temporal_graph_nodes"
        edges_tbl = f"{dataset_name}.temporal_graph_edges"
    else:
        con = build_in_memory_temporal_graph_duckdb()
        nodes_tbl = "temporal_graph_nodes"
        edges_tbl = "temporal_graph_edges"

    try:
        node_rows = con.execute(
            f"""
            SELECT node_id, node_type, platform_slug, label, valid_from, valid_until, recorded_at, source_url
            FROM {nodes_tbl}
            WHERE valid_from <= ?
              AND (valid_until IS NULL OR valid_until > ?)
            ORDER BY valid_from, node_id
            """,
            [anchor, anchor],
        ).fetchall()

        edge_rows = con.execute(
            f"""
            SELECT edge_id, source_node_id, predicate, target_node_id, valid_from, valid_until,
                   lead_lag_days, doc_euphemism_divergence_score, weight
            FROM {edges_tbl}
            WHERE valid_from <= ?
              AND (valid_until IS NULL OR valid_until > ?)
            ORDER BY valid_from, edge_id
            """,
            [anchor, anchor],
        ).fetchall()
    finally:
        con.close()

    allowed_ids = _relevant_node_ids_for_platform(platform_slug) if platform_slug else None

    active_nodes = [
        {
            "node_id": r[0],
            "node_type": r[1],
            "platform_slug": r[2],
            "label": r[3],
            "valid_from": r[4],
            "valid_until": r[5],
            "recorded_at": r[6],
            "source_url": r[7],
        }
        for r in node_rows
        if allowed_ids is None or r[0] in allowed_ids
    ]
    active_node_set = {n["node_id"] for n in active_nodes}

    active_edges = [
        {
            "edge_id": r[0],
            "source_node_id": r[1],
            "predicate": r[2],
            "target_node_id": r[3],
            "valid_from": r[4],
            "valid_until": r[5],
            "lead_lag_days": int(r[6] or 0),
            "doc_euphemism_divergence_score": float(r[7] or 0.0),
            "weight": float(r[8] or 0.0),
        }
        for r in edge_rows
        if r[1] in active_node_set and r[3] in active_node_set
    ]

    return {
        "as_of_date": anchor,
        "platform_filter": platform_slug,
        "active_node_count": len(active_nodes),
        "active_edge_count": len(active_edges),
        "bounded_utility_era_active": any(
            n["node_type"] == "HistoricalUtilityBaseline" for n in active_nodes
        ),
        "captive_ux_changes_active": [
            n["node_id"] for n in active_nodes if n["node_type"] == "CaptiveUxChange"
        ],
        "active_stock_regimes": [
            n["node_id"] for n in active_nodes if n["node_type"] == "FinancialStockFilingSnapshot"
        ],
        "active_update_docs": [
            n["node_id"] for n in active_nodes if n["node_type"] == "SoftwareUpdateDoc"
        ],
        "active_countermeasures": [
            n["node_id"]
            for n in active_nodes
            if n["node_type"] == "RegulatoryOrDefensiveCountermeasure"
        ],
        "nodes": active_nodes,
        "edges": active_edges,
    }


def diff_temporal_graph_windows(
    early_date: str,
    late_date: str,
    *,
    platform_slug: str | None = None,
    duckdb_path: Path | None = None,
) -> dict[str, Any]:
    """Compare two point-in-time graph slices to surface lost utility, added dark patterns, and doc rewrites."""
    early = query_temporal_graph_as_of(
        early_date, platform_slug=platform_slug, duckdb_path=duckdb_path
    )
    late = query_temporal_graph_as_of(
        late_date, platform_slug=platform_slug, duckdb_path=duckdb_path
    )

    early_ids = {n["node_id"]: n for n in early["nodes"]}
    late_ids = {n["node_id"]: n for n in late["nodes"]}

    expired_nodes = [n for nid, n in early_ids.items() if nid not in late_ids]
    added_nodes = [n for nid, n in late_ids.items() if nid not in early_ids]

    return {
        "early_date": early["as_of_date"],
        "late_date": late["as_of_date"],
        "platform_filter": platform_slug,
        "lost_utility_baselines": [
            n["node_id"] for n in expired_nodes if n["node_type"] == "HistoricalUtilityBaseline"
        ],
        "superseded_or_retired_update_docs": [
            n["node_id"] for n in expired_nodes if n["node_type"] == "SoftwareUpdateDoc"
        ],
        "newly_deployed_captive_ux_changes": [
            n["node_id"] for n in added_nodes if n["node_type"] == "CaptiveUxChange"
        ],
        "new_stock_pressure_regimes": [
            n["node_id"] for n in added_nodes if n["node_type"] == "FinancialStockFilingSnapshot"
        ],
        "triggered_regulatory_or_defensive_countermeasures": [
            n["node_id"]
            for n in added_nodes
            if n["node_type"] == "RegulatoryOrDefensiveCountermeasure"
        ],
        "early_summary": {
            "nodes": early["active_node_count"],
            "edges": early["active_edge_count"],
            "bounded_utility_era_active": early["bounded_utility_era_active"],
        },
        "late_summary": {
            "nodes": late["active_node_count"],
            "edges": late["active_edge_count"],
            "bounded_utility_era_active": late["bounded_utility_era_active"],
        },
    }


def sync_platform_ux_episodes_to_graphiti(
    *,
    push_live_graphiti: bool = False,
    graphiti_group_id: str = "platform_ux_temporal_audit",
    graphiti_store: Any | None = None,
) -> dict[str, Any]:
    """Compile structured `EpisodeType.json` bi-temporal episodes and optionally push to Graphiti/FalkorDB."""
    nodes, edges = build_bitemporal_graph_records()
    episodes: list[dict[str, Any]] = []

    edges_by_target: dict[str, list[dict[str, Any]]] = {}
    for e in edges:
        edges_by_target.setdefault(e["target_node_id"], []).append(e)

    for ux in CAPTIVE_UX_CHANGES:
        inbound = edges_by_target.get(ux["change_id"], [])
        payload = {
            "change_id": ux["change_id"],
            "platform_slug": ux["platform_slug"],
            "issuer_id": ux["issuer_id"],
            "valid_from": ux["valid_from"],
            "recorded_at": ux["recorded_at"],
            "mechanic_title": ux["mechanic_title"],
            "scroll_geometry": ux["scroll_geometry"],
            "captive_monetisation_mechanism": ux["captive_monetisation_mechanism"],
            "linked_regime_id": ux["linked_regime_id"],
            "linked_doc_id": ux["linked_doc_id"],
            "inbound_causal_edges": [
                {
                    "source": e["source_node_id"],
                    "predicate": e["predicate"],
                    "lead_lag_days": e["lead_lag_days"],
                    "doc_euphemism_divergence_score": e["doc_euphemism_divergence_score"],
                }
                for e in inbound
            ],
        }
        episodes.append(
            {
                "name": f"ux-episode-{ux['platform_slug']}-{ux['valid_from']}",
                "valid_at": ux["valid_from"],
                "episode_type": "json",
                "episode_body": json.dumps(payload, sort_keys=True),
            }
        )

    pushed = 0
    failed = 0
    status = "offline_compiled_only"
    if push_live_graphiti:
        store = graphiti_store
        if store is None:
            from .graphiti_store import GraphitiMemoryStore

            store = GraphitiMemoryStore(group_id=graphiti_group_id, clearance_zone="OSINT")

        status = "pushed"
        for ep in episodes:
            ref_time = _parse_reference_time(ep["valid_at"])
            res = store.add_episode(
                name=ep["name"],
                episode_body=ep["episode_body"],
                source_description="platform_ux_temporal_graph",
                reference_time=ref_time,
                episode_type="json",
            )
            if inspect.isawaitable(res):
                res = _run_coro_sync(res)
            if isinstance(res, dict) and res.get("status") == "unavailable":
                status = "falkordb_unavailable_degraded_cleanly"
                break
            if isinstance(res, dict) and res.get("ok"):
                pushed += 1
            else:
                failed += 1
                status = "partial_error"

    return {
        "group_id": graphiti_group_id,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "episode_count": len(episodes),
        "graphiti_status": status,
        "graphiti_pushed": pushed,
        "graphiti_failed": failed,
        "episodes": episodes,
    }


__all__ = [
    "DATASET_NAME",
    "build_in_memory_temporal_graph_duckdb",
    "diff_temporal_graph_windows",
    "materialize_platform_ux_temporal_duckdb",
    "query_temporal_graph_as_of",
    "sync_platform_ux_episodes_to_graphiti",
]
