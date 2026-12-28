"""Offline-first unified multi-source crypto & DeFi analytics DLT source.

Normalizes REST market/peg feeds, perpetual funding/basis feeds, lending/yield
curves (with monotone PCHIP slippage estimates), and structured-numeric-to-
semantic briefings ready for DuckDB, LanceDB, and CocoIndex 1.4 indexing.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt
from cianfhoghlaim.web3_credentials import (
    evaluate_peg_collateral_dynamics,
    pchip_monotone_interp,
)

# Deterministic offline fixtures representing protocol-agnostic categories:
# synthetic/collateralized dollar peg, lending market, yield-tokenization AMM, and consensus staking.
_OFFLINE_MARKET_FIXTURES: tuple[dict[str, Any], ...] = (
    {
        "protocol_id": "synthetic_dollar_pool",
        "category": "delta_neutral_synthetic",
        "asset_symbol": "sUSD-REF",
        "spot_price_usd": 0.9994,
        "tvl_usd": 2_450_000_000.0,
        "tvl_change_7d_pct": 1.8,
        "source_tier": "rest_market_fixture",
    },
    {
        "protocol_id": "lending_core_v3",
        "category": "overcollateralized_lending",
        "asset_symbol": "USDC-POOL",
        "spot_price_usd": 1.0001,
        "tvl_usd": 9_800_000_000.0,
        "tvl_change_7d_pct": 0.9,
        "source_tier": "graphql_subgraph_fixture",
    },
    {
        "protocol_id": "yield_token_amm",
        "category": "yield_tokenization",
        "asset_symbol": "PT-FIXED",
        "spot_price_usd": 0.9625,
        "tvl_usd": 3_120_000_000.0,
        "tvl_change_7d_pct": 2.4,
        "source_tier": "rest_protocol_fixture",
    },
    {
        "protocol_id": "consensus_staking_layer",
        "category": "proof_of_stake_validator",
        "asset_symbol": "ETH-STAKE",
        "spot_price_usd": 1.0840,
        "tvl_usd": 42_000_000_000.0,
        "tvl_change_7d_pct": 0.4,
        "source_tier": "beacon_validator_fixture",
    },
)

_OFFLINE_FUNDING_FIXTURES: tuple[dict[str, Any], ...] = (
    {
        "venue": "cex_perp_a",
        "pair": "ETH-PERP",
        "funding_rate_8h_bps": 1.2,
        "annualized_funding_pct": 13.14,
        "spot_perp_basis_bps": 14.5,
        "open_interest_share": 0.44,
    },
    {
        "venue": "cex_perp_b",
        "pair": "ETH-PERP",
        "funding_rate_8h_bps": 0.95,
        "annualized_funding_pct": 10.40,
        "spot_perp_basis_bps": 11.2,
        "open_interest_share": 0.34,
    },
    {
        "venue": "cex_perp_c",
        "pair": "ETH-PERP",
        "funding_rate_8h_bps": -0.15,
        "annualized_funding_pct": -1.64,
        "spot_perp_basis_bps": -3.1,
        "open_interest_share": 0.22,
    },
)

_SLIPPAGE_NOTIONAL_KNOTS = [1_000.0, 25_000.0, 100_000.0, 500_000.0, 2_000_000.0]
_SLIPPAGE_BPS_KNOTS = [0.8, 3.2, 8.5, 29.0, 94.0]


@dlt.resource(name="protocol_market_snapshots", write_disposition="replace")
def protocol_market_snapshots_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield normalized spot, peg-deviation, and TVL snapshots."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for row in _OFFLINE_MARKET_FIXTURES:
        peg_dev_bps = round((row["spot_price_usd"] - 1.0) * 10_000.0, 2)
        yield {
            **row,
            "peg_deviation_bps": peg_dev_bps,
            "observed_at_utc": now,
            "is_financial_advice": False,
        }


@dlt.resource(name="funding_and_basis_timeseries", write_disposition="replace")
def funding_and_basis_timeseries_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield cross-venue perpetual funding, basis spread, and regime flags."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for row in _OFFLINE_FUNDING_FIXTURES:
        yield {
            **row,
            "negative_funding_regime": row["annualized_funding_pct"] < 0.0,
            "observed_at_utc": now,
        }


@dlt.resource(name="liquidity_and_yield_curves", write_disposition="replace")
def liquidity_and_yield_curves_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield protocol utilization, organic vs reward APY, and PCHIP-interpolated slippage."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    eval_notionals = [10_000.0, 100_000.0, 1_000_000.0]
    slippage_bps = pchip_monotone_interp(_SLIPPAGE_NOTIONAL_KNOTS, _SLIPPAGE_BPS_KNOTS, eval_notionals)
    for row in _OFFLINE_MARKET_FIXTURES:
        base_apy = 3.4 if row["category"] == "proof_of_stake_validator" else 4.8
        reward_apy = 1.9 if row["category"] == "overcollateralized_lending" else 0.6
        yield {
            "protocol_id": row["protocol_id"],
            "utilization_ratio": 0.72,
            "base_apy_pct": base_apy,
            "reward_apy_pct": reward_apy,
            "net_organic_share": round(base_apy / (base_apy + reward_apy), 4),
            "slippage_10k_bps": round(slippage_bps[0], 3),
            "slippage_100k_bps": round(slippage_bps[1], 3),
            "slippage_1m_bps": round(slippage_bps[2], 3),
            "interpolation_method": "fritsch_carlson_pchip_monotone",
            "observed_at_utc": now,
        }


@dlt.resource(name="semantic_metric_briefings", write_disposition="replace")
def semantic_metric_briefings_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Transform numeric protocol snapshots + ODE stability into structured semantic briefings."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    stability = evaluate_peg_collateral_dynamics()
    for row in _OFFLINE_MARKET_FIXTURES:
        peg_dev_bps = round((row["spot_price_usd"] - 1.0) * 10_000.0, 2)
        summary = (
            f"Protocol '{row['protocol_id']}' ({row['category']}) holds TVL "
            f"${row['tvl_usd'] / 1e9:.2f}B (7d change: {row['tvl_change_7d_pct']:+.1f}%). "
            f"Reference asset {row['asset_symbol']} trades at ${row['spot_price_usd']:.4f} "
            f"({peg_dev_bps:+.1f} bps vs 1.0000 par). Dynamic equilibrium status: "
            f"{stability['classification']} (max Re(lambda)={stability['max_real_part']})."
        )
        yield {
            "protocol_id": row["protocol_id"],
            "source_tier": row["source_tier"],
            "briefing_markdown": summary,
            "equilibrium_classification": stability["classification"],
            "asymptotically_stable": stability["asymptotically_stable"],
            "is_financial_advice": False,
            "observed_at_utc": now,
        }


@dlt.source(name="crypteolas_unified_analytics")
def crypteolas_unified_analytics_source(*, use_local_scrapes: bool = True) -> list[Any]:
    """Unified multi-source DeFi & protocol analytics DLT source (offline-first)."""
    return [
        protocol_market_snapshots_resource(use_local_scrapes=use_local_scrapes),
        funding_and_basis_timeseries_resource(use_local_scrapes=use_local_scrapes),
        liquidity_and_yield_curves_resource(use_local_scrapes=use_local_scrapes),
        semantic_metric_briefings_resource(use_local_scrapes=use_local_scrapes),
    ]


__all__ = [
    "crypteolas_unified_analytics_source",
    "funding_and_basis_timeseries_resource",
    "liquidity_and_yield_curves_resource",
    "protocol_market_snapshots_resource",
    "semantic_metric_briefings_resource",
]
