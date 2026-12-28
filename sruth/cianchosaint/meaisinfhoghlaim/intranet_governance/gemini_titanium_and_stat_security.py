# CIANCHOSAINT — Google DeepMind Gemini Titanium (Fairwind Beacon, Dec 16, 2026)
# Enterprise Cyber-Defence Governance & Live Statistical Repository Security Audit.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Dual-path Gemini Titanium / Gemma 4 routing and empirical statistical security auditing."""

from __future__ import annotations

import hmac
import os
import secrets
import time
from typing import Any

from cianfhoghlaim.web3_credentials import (
    anova_and_fdr_security_audit,
    audit_byte_entropy_and_uniformity,
    evaluate_peg_collateral_dynamics,
    spectral_centrality_and_sybil_audit,
    verify_constant_time_resistance,
)

# The 7 core security domains announced for Google DeepMind Gemini Titanium (Dec 16, 2026)
GEMINI_TITANIUM_DOMAINS: tuple[str, ...] = (
    "vulnerability_discovery",
    "exploitation_verification",
    "autonomous_pentesting",
    "automated_patching_codemender",
    "malware_reverse_engineering",
    "enterprise_secops",
    "ai_red_teaming",
)

LOCAL_SOVEREIGN_MODEL_ID = "unsloth_studio/gemma-4-26b-a4b-it-gguf"
ZONE_A_FALLBACK_MODEL_ID = "google_ai_ultra/gemini-4-carbon-aistudio"
GEMINI_TITANIUM_MODEL_ID = "google_deepmind_fairwind/gemini-titanium"


def resolve_cyber_defence_routing(
    *,
    security_domain: str,
    contains_pii_or_casework: bool = False,
    clearance_scope: str = "PUBLIC",
    airgap_mode: bool | None = None,
    fairwind_beacon_attested: bool | None = None,
) -> dict[str, Any]:
    """Select the governed cyber-defence model enforcing air-gap, PII, and Fairwind gates.

    Guarantees:
    1. ``INTRANET_AIRGAP_MODE=1`` -> ALWAYS local Sovereign Gemma 4 (zero external egress).
    2. ``contains_pii_or_casework=True`` or non-PUBLIC clearance -> ALWAYS local Sovereign Gemma 4.
    3. Non-PII code/protocol/red-team task with Fairwind Beacon accreditation -> Gemini Titanium.
    4. Otherwise -> Zone-A Gemini 4 Carbon public fallback (accessible to open-source users).
    """
    domain = security_domain.strip().lower()
    if domain not in GEMINI_TITANIUM_DOMAINS:
        raise ValueError(
            f"Unknown security_domain={security_domain!r}; expected one of {GEMINI_TITANIUM_DOMAINS}"
        )

    if airgap_mode is None:
        airgap_mode = os.environ.get("INTRANET_AIRGAP_MODE", "0").strip() == "1"
    if fairwind_beacon_attested is None:
        fairwind_beacon_attested = os.environ.get("FAIRWIND_BEACON_ATTESTED", "0").strip() == "1"

    scope = clearance_scope.strip().upper()

    if airgap_mode:
        return {
            "security_domain": domain,
            "selected_model": LOCAL_SOVEREIGN_MODEL_ID,
            "routing_tier": "airgap_local_sovereign",
            "external_egress": False,
            "fairwind_beacon_used": False,
            "reason": "INTRANET_AIRGAP_MODE=1 blocks all external cloud APIs including Fairwind Beacon.",
        }

    if contains_pii_or_casework or scope in {"INTERNAL", "RESTRICTED"}:
        return {
            "security_domain": domain,
            "selected_model": LOCAL_SOVEREIGN_MODEL_ID,
            "routing_tier": "zero_egress_pii_isolation",
            "external_egress": False,
            "fairwind_beacon_used": False,
            "reason": "Operational PII/casework and INTERNAL/RESTRICTED scopes stay strictly local on Gemma 4.",
        }

    if fairwind_beacon_attested:
        return {
            "security_domain": domain,
            "selected_model": GEMINI_TITANIUM_MODEL_ID,
            "routing_tier": "fairwind_beacon_vetted",
            "external_egress": True,
            "fairwind_beacon_used": True,
            "reason": "Accredited Fairwind Beacon session on sanitized non-PII code/protocol artefacts.",
        }

    return {
        "security_domain": domain,
        "selected_model": ZONE_A_FALLBACK_MODEL_ID,
        "routing_tier": "zone_a_open_source_fallback",
        "external_egress": True,
        "fairwind_beacon_used": False,
        "reason": "Fairwind Beacon not attested; falling back seamlessly to Zone-A Gemini 4 Carbon + math checks.",
    }


def _measure_hmac_compare_timings(iterations: int = 200) -> tuple[list[float], list[float]]:
    digest_a = secrets.token_bytes(32)
    digest_match = bytes(digest_a)
    digest_mismatch = bytes([digest_a[0] ^ 0xFF]) + digest_a[1:]
    match_ns: list[float] = []
    mismatch_ns: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter_ns()
        hmac.compare_digest(digest_a, digest_match)
        match_ns.append(float(time.perf_counter_ns() - t0))

        t1 = time.perf_counter_ns()
        hmac.compare_digest(digest_a, digest_mismatch)
        mismatch_ns.append(float(time.perf_counter_ns() - t1))
    return match_ns, mismatch_ns


def run_repository_statistical_security_audit(
    *,
    nonce_sample_bytes: int = 4096,
    timing_iterations: int = 120,
    fdr_q: float = 0.05,
) -> dict[str, Any]:
    """Execute live statistical & mathematical security diagnostics over Cianchosaint primitives."""
    nonce_sample = secrets.token_bytes(max(512, nonce_sample_bytes))
    entropy_res = audit_byte_entropy_and_uniformity([nonce_sample], alpha=0.01, min_entropy_bits_per_byte=7.8)

    match_ns, mismatch_ns = _measure_hmac_compare_timings(max(40, timing_iterations))
    timing_res = verify_constant_time_resistance(match_ns, mismatch_ns, alpha=0.001)

    fdr_res = anova_and_fdr_security_audit(
        metric_groups={"match_ns": match_ns, "mismatch_ns": mismatch_ns},
        p_values={
            "nonce_chi2_uniformity": entropy_res["chi2_p_value"],
            "hmac_welch_t_timing": timing_res["welch_p_value"],
            "hmac_wilcoxon_timing": timing_res["wilcoxon_p_value"],
        },
        fdr_q=fdr_q,
    )

    peg_stability = evaluate_peg_collateral_dynamics()
    # Benign sparse star+ring baseline vs Sybil check
    graph_res = spectral_centrality_and_sybil_audit(
        num_nodes=6,
        edges=[(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (0, 3)],
    )

    return {
        "audit_kind": "cianchosaint_statistical_security_attestation_v1",
        "nonce_entropy_audit": entropy_res,
        "constant_time_hmac_audit": timing_res,
        "fdr_multi_test_summary": fdr_res,
        "dynamic_stability_reference": peg_stability,
        "network_sybil_baseline": graph_res,
        "entropy_passed": entropy_res["passed"],
        "no_external_cloud_egress": True,
        "human_review_required": True,
    }


__all__ = [
    "GEMINI_TITANIUM_DOMAINS",
    "GEMINI_TITANIUM_MODEL_ID",
    "LOCAL_SOVEREIGN_MODEL_ID",
    "ZONE_A_FALLBACK_MODEL_ID",
    "resolve_cyber_defence_routing",
    "run_repository_statistical_security_audit",
]
