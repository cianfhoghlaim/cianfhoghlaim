"""Backward-compatibility re-export shim — merged into `agents.tools.statistics`."""
from __future__ import annotations

from .statistics import (
    NationComparison,
    StatisticsResult,
    TrendData,
    compare_nations,
    get_trend,
    list_available_metrics,
    query_statistics,
)

__all__ = [
    "NationComparison",
    "StatisticsResult",
    "TrendData",
    "compare_nations",
    "get_trend",
    "list_available_metrics",
    "query_statistics",
]
