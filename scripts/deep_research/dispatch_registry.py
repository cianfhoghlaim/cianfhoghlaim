"""Local DuckDB dispatch registry, TTL deduplication, and tier budget tracker
for Gemini Deep Research IaC prompts.

Defaults to the local zero-egress DuckDB lakehouse
(`stedding/lakehouse/cianfhoghlaim_research.duckdb`) so prompt tracking never
writes unredacted data to MotherDuck.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

import duckdb

from dlt_sources.local.gemini_deep_research import DEFAULT_DEEP_RESEARCH_DUCKDB

DEFAULT_TIER_MONTHLY_ALLOCATIONS: dict[str, int] = {
    "tier0_local": 500,
    "tier1_web_ultra": 120,
    "tier2_interactions_api": 40,
}

OVER_BUDGET_RATIO = 1.5

_CREATE_REGISTRY_SQL = """
CREATE TABLE IF NOT EXISTS deep_research_dispatch_registry (
    prompt_id VARCHAR NOT NULL,
    prompt_sha256 VARCHAR NOT NULL,
    upstream_content_sha256 VARCHAR NOT NULL DEFAULT '',
    target_surface VARCHAR NOT NULL,
    tier VARCHAR NOT NULL,
    status VARCHAR NOT NULL,
    ttl_days INTEGER NOT NULL DEFAULT 14,
    gdrive_doc_id VARCHAR,
    created_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP,
    PRIMARY KEY (prompt_sha256, created_at)
)
"""


def open_registry_con(duckdb_path: str | Path = DEFAULT_DEEP_RESEARCH_DUCKDB) -> duckdb.DuckDBPyConnection:
    """Open the local Deep Research DuckDB database and ensure schema exists."""
    target = Path(duckdb_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(target))
    ensure_dispatch_registry_schema(con)
    return con


def ensure_dispatch_registry_schema(con: duckdb.DuckDBPyConnection) -> None:
    """Create the dispatch registry table if it does not already exist."""
    con.execute(_CREATE_REGISTRY_SQL)


def should_dispatch(
    con: duckdb.DuckDBPyConnection,
    *,
    prompt_sha256: str,
    upstream_content_sha256: str = "",
    ttl_days: int = 14,
    now: dt.datetime | None = None,
) -> bool:
    """Return True if no matching prompt ran inside `ttl_days`."""
    ensure_dispatch_registry_schema(con)
    ref_time = (now or dt.datetime.now(dt.UTC)).replace(tzinfo=None)
    cutoff = ref_time - dt.timedelta(days=ttl_days)
    row = con.execute(
        """
        SELECT COUNT(*)
        FROM deep_research_dispatch_registry
        WHERE prompt_sha256 = ?
          AND upstream_content_sha256 = ?
          AND status IN ('queued', 'running', 'completed')
          AND created_at >= ?
        """,
        [prompt_sha256, upstream_content_sha256, cutoff],
    ).fetchone()
    return (row[0] if row else 0) == 0


def record_dispatch(
    con: duckdb.DuckDBPyConnection,
    *,
    prompt_id: str,
    prompt_sha256: str,
    target_surface: str,
    tier: str,
    status: str = "queued",
    upstream_content_sha256: str = "",
    ttl_days: int = 14,
    gdrive_doc_id: str | None = None,
    now: dt.datetime | None = None,
) -> None:
    """Insert one dispatch event into `deep_research_dispatch_registry`."""
    ensure_dispatch_registry_schema(con)
    ts = (now or dt.datetime.now(dt.UTC)).replace(tzinfo=None)
    completed_at = ts if status == "completed" else None
    con.execute(
        """
        INSERT INTO deep_research_dispatch_registry (
            prompt_id, prompt_sha256, upstream_content_sha256,
            target_surface, tier, status, ttl_days, gdrive_doc_id,
            created_at, completed_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            prompt_id,
            prompt_sha256,
            upstream_content_sha256,
            target_surface,
            tier,
            status,
            ttl_days,
            gdrive_doc_id,
            ts,
            completed_at,
        ],
    )


def compute_budget_summary(
    con: duckdb.DuckDBPyConnection,
    *,
    allocations: dict[str, int] | None = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Summarize 24h & 30d dispatch counts per tier and flag >150% overages."""
    ensure_dispatch_registry_schema(con)
    caps = allocations or DEFAULT_TIER_MONTHLY_ALLOCATIONS
    ref_time = (now or dt.datetime.now(dt.UTC)).replace(tzinfo=None)
    since_24h = ref_time - dt.timedelta(hours=24)
    since_30d = ref_time - dt.timedelta(days=30)

    rows = con.execute(
        """
        SELECT
            tier,
            SUM(CASE WHEN created_at >= ? THEN 1 ELSE 0 END) AS runs_24h,
            SUM(CASE WHEN created_at >= ? THEN 1 ELSE 0 END) AS runs_30d
        FROM deep_research_dispatch_registry
        WHERE status IN ('queued', 'running', 'completed')
        GROUP BY tier
        """,
        [since_24h, since_30d],
    ).fetchall()

    counts = {tier: (int(r24 or 0), int(r30 or 0)) for tier, r24, r30 in rows}
    tiers: dict[str, dict[str, Any]] = {}
    violations: list[str] = []

    for tier in sorted(set(caps) | set(counts)):
        r24, r30 = counts.get(tier, (0, 0))
        alloc = caps.get(tier, 0)
        ratio = (r30 / alloc) if alloc > 0 else 0.0
        over = alloc > 0 and ratio > OVER_BUDGET_RATIO
        if over:
            violations.append(tier)
        tiers[tier] = {
            "runs_24h": r24,
            "runs_30d": r30,
            "monthly_allocation": alloc,
            "utilization_ratio": round(ratio, 3),
            "over_budget": over,
        }

    return {
        "as_of": ref_time.isoformat() + "Z",
        "tiers": tiers,
        "over_budget_tiers": violations,
    }
