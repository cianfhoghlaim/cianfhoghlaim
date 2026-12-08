"""BIEP v3 England full-coverage Flight runner (DuckDB / DuckLake / Lance NS)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from cianfhoghlaim.dlt_common.duckdb_lance import lakehouse_connection

SQL_PATH = Path(__file__).with_suffix(".sql")


def build_england_full_coverage_flight() -> dict[str, Any]:
    """Return executable Flight spec for England full coverage."""
    return {
        "name": "england_full_coverage_flight",
        "sql_path": str(SQL_PATH),
        "sql": SQL_PATH.read_text(encoding="utf-8"),
        "cron": "0 3 * * *",
    }


def run_england_full_coverage_flight(*, attach_lake: bool = False) -> list[dict[str, Any]]:
    """Execute the England coverage query against local DuckDB/DuckLake."""
    spec = build_england_full_coverage_flight()
    with lakehouse_connection(attach_lance=False, attach_lake=attach_lake) as con:
        rel = con.sql(spec["sql"])
        cols = [d[0] for d in rel.description]
        return [dict(zip(cols, row, strict=False)) for row in rel.fetchall()]


__all__ = ["build_england_full_coverage_flight", "run_england_full_coverage_flight"]
