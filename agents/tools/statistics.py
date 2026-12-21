"""Unified Education Statistics Query Tools (`agents.tools.statistics`).

Queries canonical DuckLake (`lake.education.statistics`, `lake.education.subjects`,
`lake.cianfhoghlaim.*_curriculum_cohorts`) via `cianfhoghlaim.dlt_common.lakehouse_connection`
with clean graceful fallback when statistical mart tables are not materialized locally.
"""
from __future__ import annotations

import logging
from typing import Any, Literal

from pydantic import BaseModel

logger = logging.getLogger(__name__)

try:
    from google.adk.tools import ToolContext
except ImportError:
    ToolContext = Any  # type: ignore[assignment,misc]


class StatisticsResult(BaseModel):
    """Result from an education statistics query."""

    metric: str
    value: float | None
    unit: str
    nation: str
    year: str
    breakdown: dict[str, float] | None = None


class NationComparison(BaseModel):
    """Comparison of an education metric across British Isles nations."""

    metric: str
    year: str
    values: dict[str, float]
    highest: str
    lowest: str
    uk_average: float | None = None


class TrendData(BaseModel):
    """Historical trend data for an education metric."""

    metric: str
    nation: str
    data_points: list[dict[str, Any]]
    trend_direction: Literal["increasing", "decreasing", "stable"]
    average_change: float


async def query_statistics(
    metric: str,
    nation: str,
    year: str = "2024-25",
    aggregation_level: str = "national",
    breakdown_by: str | None = None,
    tool_context: ToolContext = None,
) -> StatisticsResult:
    """Query British Isles education statistics from DuckLake (`lake.education.statistics`)."""
    _ = tool_context
    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            if aggregation_level == "national" and not breakdown_by:
                row = conn.execute(
                    """
                    SELECT metric_name, metric_value, unit, nation, academic_year
                    FROM lake.education.statistics
                    WHERE metric_name = ? AND LOWER(nation) = LOWER(?)
                      AND academic_year = ? AND aggregation_level = 'national'
                    LIMIT 1
                    """,
                    [metric, nation, year],
                ).fetchone()
                if row:
                    return StatisticsResult(
                        metric=str(row[0]),
                        value=float(row[1]) if row[1] is not None else None,
                        unit=str(row[2] or ""),
                        nation=str(row[3]),
                        year=str(row[4]),
                    )
            if breakdown_by:
                rows = conn.execute(
                    """
                    SELECT breakdown_category, metric_value
                    FROM lake.education.statistics_breakdowns
                    WHERE metric_name = ? AND LOWER(nation) = LOWER(?)
                      AND academic_year = ? AND breakdown_dimension = ?
                    """,
                    [metric, nation, year, breakdown_by],
                ).fetchall()
                return StatisticsResult(
                    metric=metric,
                    value=None,
                    unit="",
                    nation=nation,
                    year=year,
                    breakdown={str(r[0]): float(r[1]) for r in rows if r[1] is not None},
                )
    except Exception as exc:
        logger.debug("query_statistics DuckLake table unavailable: %s", exc)

    # Fallback check: subject count metric from `lake.education.subjects`
    if metric in {"subject_count", "curriculum_subjects"}:
        try:
            from cianfhoghlaim.dlt_common import lakehouse_connection

            nation_to_iso = {
                "ireland": "ie",
                "republic_of_ireland": "ie",
                "roi": "ie",
                "northern_ireland": "ni",
                "england": "eng",
                "en": "eng",
                "scotland": "sct",
                "sc": "sct",
                "wales": "wls",
                "wl": "wls",
                "isle_of_man": "im",
                "jersey": "je",
                "guernsey": "gg",
            }
            nat_clean = nation.strip().lower()
            iso = nation_to_iso.get(nat_clean, nat_clean)
            with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
                cnt = conn.execute(
                    "SELECT COUNT(*) FROM lake.education.subjects WHERE LOWER(subnation_slug) IN (LOWER(?), LOWER(?))",
                    [nat_clean, iso],
                ).fetchone()
                if cnt:
                    return StatisticsResult(
                        metric=metric,
                        value=float(cnt[0]),
                        unit="subjects",
                        nation=nation,
                        year=year,
                    )
        except Exception:
            pass

    return StatisticsResult(metric=metric, value=None, unit="", nation=nation, year=year)


async def compare_nations(
    metric: str,
    year: str = "2024-25",
    nations: list[str] | None = None,
    tool_context: ToolContext = None,
) -> NationComparison:
    """Compare an education metric across British Isles nations."""
    _ = tool_context
    target_nations = nations or [
        "england",
        "scotland",
        "wales",
        "northern_ireland",
        "ireland",
    ]
    values: dict[str, float] = {}
    for nat in target_nations:
        res = await query_statistics(metric=metric, nation=nat, year=year)
        if res.value is not None:
            values[nat] = res.value

    if not values:
        return NationComparison(
            metric=metric,
            year=year,
            values={},
            highest="",
            lowest="",
        )

    highest = max(values, key=lambda k: values[k])
    lowest = min(values, key=lambda k: values[k])
    uk_nations = {"england", "scotland", "wales", "northern_ireland"}
    uk_vals = [v for n, v in values.items() if n in uk_nations]
    uk_avg = (sum(uk_vals) / len(uk_vals)) if uk_vals else None
    return NationComparison(
        metric=metric,
        year=year,
        values=values,
        highest=highest,
        lowest=lowest,
        uk_average=uk_avg,
    )


async def get_trend(
    metric: str,
    nation: str,
    start_year: str = "2019-20",
    end_year: str = "2024-25",
    tool_context: ToolContext = None,
) -> TrendData:
    """Retrieve historical trend data for an education metric from DuckLake."""
    _ = tool_context
    data_points: list[dict[str, Any]] = []
    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            rows = conn.execute(
                """
                SELECT academic_year, metric_value
                FROM lake.education.statistics
                WHERE metric_name = ? AND LOWER(nation) = LOWER(?)
                  AND academic_year >= ? AND academic_year <= ?
                  AND aggregation_level = 'national'
                ORDER BY academic_year
                """,
                [metric, nation, start_year, end_year],
            ).fetchall()
            data_points = [{"year": str(r[0]), "value": float(r[1])} for r in rows if r[1] is not None]
    except Exception as exc:
        logger.debug("get_trend DuckLake table unavailable: %s", exc)

    vals = [float(dp["value"]) for dp in data_points if dp.get("value") is not None]
    if len(vals) >= 2:
        changes = [vals[i + 1] - vals[i] for i in range(len(vals) - 1)]
        avg_change = sum(changes) / len(changes)
        direction: Literal["increasing", "decreasing", "stable"] = (
            "increasing" if avg_change > 0.5 else ("decreasing" if avg_change < -0.5 else "stable")
        )
    else:
        avg_change = 0.0
        direction = "stable"

    return TrendData(
        metric=metric,
        nation=nation,
        data_points=data_points,
        trend_direction=direction,
        average_change=avg_change,
    )


async def list_available_metrics(
    nation: str | None = None,
    category: str | None = None,
    tool_context: ToolContext = None,
) -> list[dict[str, Any]]:
    """List available education statistics metrics in DuckLake."""
    _ = tool_context
    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            conds = ["1=1"]
            params: list[Any] = []
            if nation:
                conds.append("LOWER(nation) = LOWER(?)")
                params.append(nation)
            if category:
                conds.append("LOWER(metric_category) = LOWER(?)")
                params.append(category)
            rows = conn.execute(
                f"""
                SELECT DISTINCT metric_name, metric_category, unit, nation
                FROM lake.education.statistics
                WHERE {' AND '.join(conds)}
                ORDER BY metric_category, metric_name
                """,
                params,
            ).fetchall()
            if rows:
                return [
                    {
                        "metric": str(r[0]),
                        "category": str(r[1]),
                        "unit": str(r[2]),
                        "nation": str(r[3]),
                    }
                    for r in rows
                ]
    except Exception:
        pass

    return [
        {"metric": "subject_count", "category": "curriculum", "unit": "subjects", "nation": nation or "all"},
    ]


async def query_education_statistics_async(
    *,
    nation: str | None = None,
    metric: str = "subject_count",
) -> dict[str, Any]:
    """Async dict-returning statistics helper for API routes and orchestrators."""
    rows = await list_available_metrics(nation=nation)
    return {"metric": metric, "nation": nation or "all", "total_rows": len(rows), "rows": rows}


try:
    from agno.tools import Toolkit as _AgnoToolkit
except ImportError:

    class _AgnoToolkit:  # type: ignore[no-redef]
        def __init__(self, name: str = "toolkit", **_kwargs: Any) -> None:
            self.name = name

        def register(self, _fn: Any) -> None:
            pass


class StatisticsTools(_AgnoToolkit):
    """Agno toolkit wrapping canonical DuckLake education statistics queries."""

    def __init__(self, default_year: str = "2024-25", **_ignored: Any) -> None:
        super().__init__(name="statistics_tools")
        self.default_year = default_year
        self.register(self.query_metric)
        self.register(self.compare_across_nations)
        self.register(self.get_metric_trend)
        self.register(self.list_metrics)

    def query_metric(
        self,
        metric: str = "subject_count",
        nation: str = "ireland",
        year: str | None = None,
        breakdown_by: str | None = None,
    ) -> str:
        import json

        from ._sync import run_async

        res = run_async(
            query_statistics(
                metric=metric,
                nation=nation,
                year=year or self.default_year,
                breakdown_by=breakdown_by,
            )
        )
        return json.dumps(res.model_dump(), indent=2, ensure_ascii=False)

    def compare_across_nations(
        self,
        metric: str = "subject_count",
        year: str | None = None,
        nations: list[str] | None = None,
    ) -> str:
        import json

        from ._sync import run_async

        res = run_async(
            compare_nations(
                metric=metric,
                year=year or self.default_year,
                nations=nations,
            )
        )
        return json.dumps(res.model_dump(), indent=2, ensure_ascii=False)

    def get_metric_trend(
        self,
        metric: str,
        nation: str = "ireland",
        start_year: str = "2019-20",
        end_year: str | None = None,
    ) -> str:
        import json

        from ._sync import run_async

        res = run_async(
            get_trend(
                metric=metric,
                nation=nation,
                start_year=start_year,
                end_year=end_year or self.default_year,
            )
        )
        return json.dumps(res.model_dump(), indent=2, ensure_ascii=False)

    def list_metrics(self, nation: str | None = None, category: str | None = None) -> str:
        import json

        from ._sync import run_async

        rows = run_async(list_available_metrics(nation=nation, category=category))
        return json.dumps({"metrics": rows}, indent=2, ensure_ascii=False)


__all__ = [
    "NationComparison",
    "StatisticsResult",
    "StatisticsTools",
    "TrendData",
    "compare_nations",
    "get_trend",
    "list_available_metrics",
    "query_education_statistics_async",
    "query_statistics",
]
