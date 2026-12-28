"""Tests for Gemini Titanium Fairwind Beacon routing & live statistical security audit."""

from __future__ import annotations

from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance.bailo_gaffer_intranet_gates import (
    BailoApprovalState,
    BailoApprovalWorkflow,
)
from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance.gemini_titanium_and_stat_security import (
    GEMINI_TITANIUM_DOMAINS,
    GEMINI_TITANIUM_MODEL_ID,
    LOCAL_SOVEREIGN_MODEL_ID,
    ZONE_A_FALLBACK_MODEL_ID,
    resolve_cyber_defence_routing,
    run_repository_statistical_security_audit,
)


def test_gemini_titanium_routing_enforces_airgap_pii_and_fallback() -> None:
    assert len(GEMINI_TITANIUM_DOMAINS) == 7

    # Air-gap supremacy
    airgap = resolve_cyber_defence_routing(
        security_domain="vulnerability_discovery",
        airgap_mode=True,
        fairwind_beacon_attested=True,
    )
    assert airgap["selected_model"] == LOCAL_SOVEREIGN_MODEL_ID
    assert airgap["external_egress"] is False

    # PII / casework isolation
    pii = resolve_cyber_defence_routing(
        security_domain="enterprise_secops",
        contains_pii_or_casework=True,
        airgap_mode=False,
        fairwind_beacon_attested=True,
    )
    assert pii["selected_model"] == LOCAL_SOVEREIGN_MODEL_ID
    assert pii["external_egress"] is False

    # Accredited Fairwind Beacon on sanitized non-PII code
    vetted = resolve_cyber_defence_routing(
        security_domain="automated_patching_codemender",
        contains_pii_or_casework=False,
        clearance_scope="PUBLIC",
        airgap_mode=False,
        fairwind_beacon_attested=True,
    )
    assert vetted["selected_model"] == GEMINI_TITANIUM_MODEL_ID
    assert vetted["fairwind_beacon_used"] is True

    # Open-source / citizen fallback without Fairwind Beacon
    fallback = resolve_cyber_defence_routing(
        security_domain="ai_red_teaming",
        contains_pii_or_casework=False,
        clearance_scope="PUBLIC",
        airgap_mode=False,
        fairwind_beacon_attested=False,
    )
    assert fallback["selected_model"] == ZONE_A_FALLBACK_MODEL_ID
    assert fallback["fairwind_beacon_used"] is False


def test_bailo_blocks_gemini_titanium_in_airgap_mode() -> None:
    wf = BailoApprovalWorkflow()
    assert wf.check_model_allowed(
        GEMINI_TITANIUM_MODEL_ID, clearance_scope="PUBLIC", airgap_mode=True
    )["allowed"] is False
    assert BailoApprovalState.FAIRWIND_BEACON_VETTED.value == "fairwind_beacon_vetted"


def test_live_repository_statistical_security_audit() -> None:
    res = run_repository_statistical_security_audit(nonce_sample_bytes=4096, timing_iterations=80)
    assert res["entropy_passed"] is True
    assert res["no_external_cloud_egress"] is True
    assert res["dynamic_stability_reference"]["asymptotically_stable"] is True
    assert "fdr_table" in res["fdr_multi_test_summary"]
