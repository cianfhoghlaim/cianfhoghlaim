"""Tests for Tier-1 mathematical security verification & 3-primitive semantic coordination."""

from __future__ import annotations

import math
import secrets

import numpy as np
import pytest

from cianfhoghlaim.web3_credentials import (
    BoundaryConstraint,
    ContentDeclaration,
    analyze_2d_equilibrium_stability,
    anova_and_fdr_security_audit,
    audit_byte_entropy_and_uniformity,
    bootstrap_confidence_interval,
    chebyshev_nodes_and_barycentric_interp,
    chinese_remainder_solve,
    evaluate_educational_token_sink_faucet_stability,
    evaluate_peg_collateral_dynamics,
    extended_gcd,
    logistic_risk_probability,
    miller_rabin_primality,
    mod_inverse,
    newton_raphson_verified,
    pchip_monotone_interp,
    spectral_centrality_and_sybil_audit,
    verify_constant_time_resistance,
    verify_semantic_coordination,
)


def test_number_theory_and_entropy_uniformity() -> None:
    g, x, y = extended_gcd(240, 46)
    assert g == 2 and 240 * x + 46 * y == 2
    assert (3 * mod_inverse(3, 11)) % 11 == 1
    sol, mod = chinese_remainder_solve([2, 3, 2], [3, 5, 7])
    assert (sol, mod) == (23, 105)
    assert miller_rabin_primality(104729) is True
    assert miller_rabin_primality(104730) is False

    entropy = audit_byte_entropy_and_uniformity([secrets.token_bytes(4096)], alpha=0.001)
    assert entropy["shannon_entropy_bits_per_byte"] > 7.85
    assert entropy["passed"] is True


def test_statistical_timing_anova_fdr_logistic_and_bootstrap() -> None:
    rng = np.random.default_rng(7)
    same_a = rng.normal(120.0, 5.0, size=100)
    same_b = rng.normal(120.2, 5.0, size=100)
    ct = verify_constant_time_resistance(same_a, same_b, alpha=0.01)
    assert ct["constant_time_verified"] is True

    leaky_b = rng.normal(180.0, 5.0, size=100)
    leaked = verify_constant_time_resistance(same_a, leaky_b, alpha=0.01)
    assert leaked["timing_leak_detected"] is True

    fdr = anova_and_fdr_security_audit(
        metric_groups={"g1": same_a, "g2": same_b, "g3": leaky_b},
        p_values={"entropy": 0.42, "timing_ok": 0.65, "timing_bad": 0.0001},
        fdr_q=0.05,
    )
    assert fdr["groups_differ_at_005"] is True
    assert fdr["fdr_flagged_anomalies"] == ["timing_bad"]

    p_high = logistic_risk_probability([2.0, 1.0], [1.5, 1.0], -1.0)
    assert 0.9 < p_high < 1.0

    ci = bootstrap_confidence_interval([10.0, 12.0, 11.0, 13.0, 9.0], n_boot=300, seed=42)
    assert ci["lower"] <= ci["point_estimate"] <= ci["upper"]


def test_numerical_analysis_chebyshev_pchip_and_newton() -> None:
    cheb = chebyshev_nodes_and_barycentric_interp(
        lambda x: math.exp(math.cos(x / 2.0)), -5.0, 5.0, 24, [-3.3, -1.1, 0.2, 2.7, 4.5]
    )
    assert cheb["max_abs_error"] < 1e-4

    knots_x = [1_000.0, 25_000.0, 100_000.0, 500_000.0, 2_000_000.0]
    knots_y = [0.8, 3.2, 8.5, 29.0, 94.0]
    vals = pchip_monotone_interp(knots_x, knots_y, [10_000.0, 50_000.0, 250_000.0, 1_000_000.0])
    assert all(vals[i] <= vals[i + 1] for i in range(len(vals) - 1))

    nr = newton_raphson_verified(lambda x: x * x - 2.0, lambda x: 2.0 * x, 1.5)
    assert nr["converged"] is True
    assert abs(nr["root"] - math.sqrt(2.0)) < 1e-10


def test_nonlinear_stability_and_sybil_graph_detection() -> None:
    assert evaluate_peg_collateral_dynamics()["asymptotically_stable"] is True
    assert evaluate_educational_token_sink_faucet_stability()["asymptotically_stable"] is True
    assert analyze_2d_equilibrium_stability([[0.0, 1.0], [-1.0, 0.0]])["classification"] == "center_or_hopf_boundary"

    # Complete K4 clique (nodes 0..3) attached to node 4
    edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3), (3, 4), (4, 5)]
    sybil = spectral_centrality_and_sybil_audit(6, edges, clustering_threshold=0.85)
    assert sybil["sybil_risk_detected"] is True
    assert 0 in sybil["sybil_clique_suspect_nodes"]


def test_three_primitive_semantic_coordination() -> None:
    decl = ContentDeclaration.from_payload(
        "d-1", {"raw_metric": 1.25}, clearance_scope="PUBLIC", jurisdiction="IE"
    )
    constraint = BoundaryConstraint(
        constraint_id="c-1",
        required_fields=["summary", "score"],
        numeric_bounds={"score": (0.0, 1.0)},
        allowed_clearance_scopes=["PUBLIC"],
        forbid_financial_advice_flag=True,
    )
    ok = verify_semantic_coordination(
        decl, {"summary": "OK", "score": 0.8, "is_financial_advice": False}, constraint
    )
    assert ok.valid is True

    bad = verify_semantic_coordination(
        decl, {"summary": "Bad", "score": 1.5, "is_financial_advice": True}, constraint
    )
    assert bad.valid is False
    assert "above_upper_bound:score=1.5>1.0" in bad.violations
    assert "financial_advice_forbidden" in bad.violations
    with pytest.raises(ValueError):
        audit_byte_entropy_and_uniformity([b"too short"])
