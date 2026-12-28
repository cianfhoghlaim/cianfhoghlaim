"""Quantitative protocol risk, yield attribution & semantic verification workbench.

Combines Tier-1 mathematical primitives from ``cianfhoghlaim.web3_credentials``:
- Organic base yield vs funding carry vs token-emission attribution
- Collateral Health Factor & depeg buffer stress calculation
- Nonlinear 2D ODE peg-collateral equilibrium stability
- Percentile bootstrap confidence intervals on return/drawdown samples
- Three-primitive semantic coordination proofs (non-advisory guardrails)
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from cianfhoghlaim.web3_credentials import (
    BoundaryConstraint,
    ContentDeclaration,
    bootstrap_confidence_interval,
    evaluate_peg_collateral_dynamics,
    logistic_risk_probability,
    pchip_monotone_interp,
    verify_semantic_coordination,
)


def evaluate_protocol_risk_and_stability(
    *,
    protocol_id: str,
    collateral_usd: float,
    debt_usd: float,
    liquidation_threshold: float,
    base_apy_pct: float,
    funding_carry_apy_pct: float,
    emission_reward_apy_pct: float,
    observed_drawdown_bps: Sequence[float] = (12.0, 18.0, 9.0, 27.0, 15.0, 22.0, 11.0, 31.0),
    leverage_multiple: float = 1.0,
) -> dict[str, Any]:
    """Produce a semantically attested protocol risk & yield-attribution report."""
    if collateral_usd <= 0 or debt_usd <= 0:
        raise ValueError("collateral_usd and debt_usd must be > 0")
    if not (0.0 < liquidation_threshold <= 1.0):
        raise ValueError("liquidation_threshold must be in (0, 1]")

    health_factor = (collateral_usd * liquidation_threshold) / debt_usd
    depeg_buffer_pct = max(0.0, (1.0 - (1.0 / health_factor)) * 100.0) if health_factor > 0 else 0.0

    total_apy = base_apy_pct + funding_carry_apy_pct + emission_reward_apy_pct
    organic_share = base_apy_pct / total_apy if total_apy > 0 else 0.0
    negative_funding_regime = funding_carry_apy_pct < 0.0

    stability = evaluate_peg_collateral_dynamics()
    dd_ci = bootstrap_confidence_interval(observed_drawdown_bps, n_boot=500, ci=0.95, seed=42)
    risk_prob = logistic_risk_probability(
        features=[max(0.0, 2.0 - health_factor), 1.0 if negative_funding_regime else 0.0, max(0.0, leverage_multiple - 1.0)],
        weights=[1.8, 1.4, 0.7],
        intercept=-2.2,
    )

    report = {
        "protocol_id": protocol_id,
        "health_factor": round(health_factor, 4),
        "depeg_buffer_pct": round(depeg_buffer_pct, 2),
        "total_apy_pct": round(total_apy, 3),
        "organic_yield_share": round(organic_share, 4),
        "negative_funding_regime": negative_funding_regime,
        "stress_probability": round(risk_prob, 4),
        "drawdown_bootstrap_ci_bps": dd_ci,
        "peg_ode_stability": stability,
        "human_review_required": True,
        "is_financial_advice": False,
    }

    proof = verify_analytical_briefing_coordination(
        source_id=f"crypteolas_risk:{protocol_id}",
        source_inputs={
            "collateral_usd": collateral_usd,
            "debt_usd": debt_usd,
            "liquidation_threshold": liquidation_threshold,
        },
        report=report,
    )
    report["semantic_proof"] = proof
    return report


def interpolate_liquidity_slippage_pchip(
    notional_knots: Sequence[float],
    slippage_bps_knots: Sequence[float],
    query_notionals: Sequence[float],
) -> dict[str, Any]:
    """Evaluate monotone Fritsch-Carlson PCHIP slippage across trade notionals."""
    values = pchip_monotone_interp(notional_knots, slippage_bps_knots, query_notionals)
    return {
        "method": "fritsch_carlson_pchip_monotone",
        "query_notionals": [float(x) for x in query_notionals],
        "interpolated_slippage_bps": [round(v, 4) for v in values],
        "monotone_non_decreasing": all(values[i] <= values[i + 1] + 1e-12 for i in range(len(values) - 1)),
    }


def verify_analytical_briefing_coordination(
    *,
    source_id: str,
    source_inputs: dict[str, Any],
    report: dict[str, Any],
) -> dict[str, Any]:
    """Wrap an analytical briefing in a 3-primitive SemanticVerificationProof."""
    declaration = ContentDeclaration.from_payload(
        declaration_id=source_id,
        payload=source_inputs,
        modality="protocol_analytics",
        schema_uri="urn:cianfhoghlaim:crypteolas:risk-report:v1",
        clearance_scope="PUBLIC",
        jurisdiction="BI_SHARED",
    )
    constraint = BoundaryConstraint(
        constraint_id="crypteolas-non-advisory-risk-v1",
        required_fields=["protocol_id", "health_factor", "stress_probability"],
        numeric_bounds={"health_factor": (0.0, None), "stress_probability": (0.0, 1.0)},
        allowed_clearance_scopes=["PUBLIC"],
        require_human_review=True,
        forbid_financial_advice_flag=True,
    )
    return verify_semantic_coordination(declaration, report, constraint).model_dump()


__all__ = [
    "evaluate_protocol_risk_and_stability",
    "interpolate_liquidity_slippage_pchip",
    "verify_analytical_briefing_coordination",
]
