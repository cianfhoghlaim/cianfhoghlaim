"""Consolidated Crypteolas DLT sources (`dlt_sources.api_sources.crypteolas`: chain, defi, docs)."""
from __future__ import annotations

from . import chain, defi, docs
from .analytics_aggregator import (
    crypteolas_unified_analytics_source,
    funding_and_basis_timeseries_resource,
    liquidity_and_yield_curves_resource,
    protocol_market_snapshots_resource,
    semantic_metric_briefings_resource,
)
from .chain.github.github_source import github_code_search_source, github_source
from .chain.local.file_watcher import code_files_source, local_files_source, workspace_source
from .defi.beaconchain import beaconchain_source
from .defi.binance import binance_source
from .defi.bybit import bybit_source
from .defi.coingecko import coingecko_source
from .defi.defillama import defillama_source
from .defi.okx import okx_source
from .defi.subgraphs import the_graph_source
from .docs.documentation.protocol_docs import (
    all_documentation_source,
    audit_reports_source,
    github_docs_source,
    protocol_docs_source,
    user_urls_source,
)

__all__ = [
    "all_documentation_source",
    "audit_reports_source",
    "beaconchain_source",
    "binance_source",
    "bybit_source",
    "chain",
    "code_files_source",
    "coingecko_source",
    "crypteolas_unified_analytics_source",
    "defi",
    "defillama_source",
    "docs",
    "funding_and_basis_timeseries_resource",
    "github_code_search_source",
    "github_docs_source",
    "github_source",
    "liquidity_and_yield_curves_resource",
    "local_files_source",
    "okx_source",
    "protocol_docs_source",
    "protocol_market_snapshots_resource",
    "semantic_metric_briefings_resource",
    "the_graph_source",
    "user_urls_source",
    "workspace_source",
]
