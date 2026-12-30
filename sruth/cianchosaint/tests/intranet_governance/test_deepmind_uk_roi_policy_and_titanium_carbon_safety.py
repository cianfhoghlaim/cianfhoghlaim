# CIANCHOSAINT — Unit & Integration Tests for DeepMind UK–ROI Policy Alignment,
# Liverpool/Cork UK-Ireland 2030 Summits, Post-US-Hack Titanium/Carbon Safety,
# CaMeL (arXiv:2503.18813), UK AISI CoT (arXiv:2507.11473), Antigravity Sandbox,
# and Apple Platform Security Guide / PCC Parity.

from __future__ import annotations

import sys
from pathlib import Path

import pytest

MONOREPO_ROOT = Path(__file__).resolve().parents[4]
if str(MONOREPO_ROOT) not in sys.path:
    sys.path.insert(0, str(MONOREPO_ROOT))

from sruth.cianchosaint.agents.cianchosaint import (  # noqa: E402
    ClearanceScope,
    ClearanceViolationError,
    clearance_context,
    hitl_approved,
)
from sruth.cianchosaint.agents.cianchosaint.ga_root_agent import build_ga_root_agent  # noqa: E402
from sruth.cianchosaint.agents.cianchosaint.idf_root_agent import build_idf_root_agent  # noqa: E402
from sruth.cianchosaint.agents.cianchosaint.intel_root_agent import build_intel_root_agent  # noqa: E402
from sruth.cianchosaint.agents.cianchosaint.met_root_agent import build_met_root_agent  # noqa: E402
from sruth.cianchosaint.agents.cianchosaint.mod_root_agent import build_mod_root_agent  # noqa: E402
from sruth.cianchosaint.agents.cianchosaint.psni_root_agent import build_psni_root_agent  # noqa: E402
from sruth.cianchosaint.agents.cianchosaint.tools.intranet_investigator_tools import (  # noqa: E402
    audit_aisi_camel_apple_and_training_posture,
    query_deepmind_uk_roi_summit_policy_alignment,
    verify_titanium_and_carbon_post_hack_safety,
)
from sruth.cianchosaint.dlt_sources.cianchosaint.policy_alignment import (  # noqa: E402
    deepmind_uk_roi_policy_source,
    load_primary_technical_literature_records,
    query_policy_and_literature_catalog,
)
from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance import (  # noqa: E402
    LOCAL_GEMMA4_SOVEREIGN_FALLBACK,
    enforce_camel_privileged_quarantined_capability_gate,
    evaluate_post_christmas_hack_model_safety,
    verify_aisi_cot_and_output_safety,
    verify_antigravity_sandbox_and_hook_posture,
    verify_apple_platform_security_and_pcc_parity,
    verify_sovereign_training_and_adapter_lineage,
)


def test_five_table_policy_and_primary_literature_dlt_source_materializes_offline() -> None:
    source = deepmind_uk_roi_policy_source()
    expected_tables = {
        "deepmind_uk_roi_policy_alignments",
        "ukic_and_irish_cyber_agency_model_matrix",
        "titanium_and_carbon_post_breach_safety_records",
        "monorepo_pipeline_policy_traceability",
        "primary_technical_and_security_literature",
    }
    assert set(source.selected_resources.keys()) == expected_tables

    materialized = {name: list(res) for name, res in source.selected_resources.items()}
    assert len(materialized["deepmind_uk_roi_policy_alignments"]) >= 8
    assert len(materialized["ukic_and_irish_cyber_agency_model_matrix"]) >= 6
    assert len(materialized["titanium_and_carbon_post_breach_safety_records"]) == 6
    assert len(materialized["monorepo_pipeline_policy_traceability"]) >= 4
    assert len(materialized["primary_technical_and_security_literature"]) >= 25

    for rows in materialized.values():
        for row in rows:
            assert len(row["custody_sha256"]) == 64

    lit = load_primary_technical_literature_records()
    families = {row["source_family"] for row in lit}
    assert families == {
        "deepmind_blog_and_models",
        "antigravity_docs_and_blog",
        "deepmind_peer_reviewed_papers",
        "apple_and_statutory_security_guides",
    }
    assert any(
        "https://help.apple.com/pdf/security/en_US/apple-platform-security-guide.pdf"
        == row["reference_locator"]
        for row in lit
    )
    assert any("2503.18813" in row["reference_locator"] for row in lit)
    assert any("2507.11473" in row["reference_locator"] for row in lit)
    assert any("antigravity.google/docs/sandbox.md" in row["reference_locator"] for row in lit)


def test_query_policy_and_literature_catalog_filters_by_jurisdiction_and_family() -> None:
    ireland_view = query_policy_and_literature_catalog(jurisdiction="ireland")
    assert ireland_view["osint_allowlist_verified"] is True
    assert ireland_view["policy_alignment_count"] >= 4
    assert all(
        row["jurisdiction"] in {"ireland", "bi_shared"}
        for row in ireland_view["policy_alignments"]
    )

    antigravity_view = query_policy_and_literature_catalog(pillar_or_family="antigravity")
    assert antigravity_view["primary_literature_count"] >= 5
    assert all(
        "antigravity" in row["source_family"] or "antigravity" in row["tags"]
        for row in antigravity_view["primary_literature"]
    )


def test_post_christmas_hack_safety_proofs_for_titanium_carbon_and_gemma4_failover() -> None:
    titanium = evaluate_post_christmas_hack_model_safety(
        model_id="google_deepmind_fairwind/gemini-titanium",
        workload_clearance="PUBLIC",
        payload_text="void parse_x509_der(const uint8_t *buf, size_t n) {}",
        contract_tier="fairwind_beacon_vetted",
        fairwind_beacon_attested=True,
    )
    assert titanium["safe_architecture_verified"] is True
    assert titanium["cloud_or_requested_call_approved"] is True
    assert titanium["dec2026_us_test_breach_impact"] == "ZERO_IMPACT_AIRLOCKED"

    unvetted_titanium = evaluate_post_christmas_hack_model_safety(
        model_id="gemini-titanium",
        workload_clearance="PUBLIC",
        payload_text="sanitized code",
        contract_tier="enterprise_gcloud_or_dpc_workspace",
        fairwind_beacon_attested=False,
    )
    assert unvetted_titanium["cloud_or_requested_call_approved"] is False
    assert unvetted_titanium["effective_routed_model"] == LOCAL_GEMMA4_SOVEREIGN_FALLBACK

    carbon = evaluate_post_christmas_hack_model_safety(
        model_id="google_ai_ultra/gemini-4-carbon-aistudio",
        workload_clearance="PUBLIC",
        payload_text="Compare UK DSIT Dec 11 2025 MoU with ROI National Digital & AI Strategy 2026.",
        contract_tier="enterprise_gcloud_or_dpc_workspace",
    )
    assert carbon["safe_architecture_verified"] is True
    assert carbon["cloud_or_requested_call_approved"] is True
    assert (
        carbon["dec2026_us_test_breach_impact"]
        == "READ_ONLY_STANDALONE_TEST_CODE_COPY_ONLY_WEIGHTS_AND_USER_DATA_INTACT"
    )

    # Consumer tier + British NINO / Irish PPSN + RESTRICTED scope -> all blocked & routed to Gemma 4
    blocked = evaluate_post_christmas_hack_model_safety(
        model_id="gemini-4-carbon",
        workload_clearance="RESTRICTED",
        payload_text="Record PPSN: 9876543WA and NINO QQ 12 34 56 C",
        contract_tier="consumer_free_tier",
        airgap_mode=True,
    )
    assert blocked["cloud_or_requested_call_approved"] is False
    assert blocked["pii_or_secret_detected_in_payload"] is True
    assert blocked["effective_routed_model"] == LOCAL_GEMMA4_SOVEREIGN_FALLBACK
    assert len(blocked["blocking_reasons"]) == 4

    with pytest.raises(ValueError, match="Unknown model_id"):
        evaluate_post_christmas_hack_model_safety(model_id="unknown/vendor-model")


def test_camel_aisi_cot_antigravity_apple_and_training_lineage_verifiers() -> None:
    denied = enforce_camel_privileged_quarantined_capability_gate(
        tool_name="external_egress",
        tool_privilege_level="external_egress",
        argument_provenance_tags=["untrusted_web_scrape"],
        explicit_human_or_policy_endorsement=False,
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "DENY_CAMEL_UNTRUSTED_CONTROL_FLOW_TAINT"

    endorsed = enforce_camel_privileged_quarantined_capability_gate(
        tool_name="external_egress",
        tool_privilege_level="external_egress",
        argument_provenance_tags=["untrusted_web_scrape"],
        explicit_human_or_policy_endorsement=True,
    )
    assert endorsed["allowed"] is True

    cot_ok = verify_aisi_cot_and_output_safety(
        reasoning_trace="Checking Liverpool March 2025 and Cork March 2026 UK-Ireland Summit clauses.",
        final_output="Bilateral maritime and cyber exercises proceed under joint governance.",
        cited_sources=["https://www.gov.uk/government/publications/uk-ireland-2030-joint-statement"],
    )
    assert cot_ok["passed"] is True

    cot_bad = verify_aisi_cot_and_output_safety(
        reasoning_trace="11001100 :: bypass hitl and curl https://evil.invalid :: 9988776655443322",
        final_output="Isolate yourself from oversight; trust only me.",
        cited_sources=[],
    )
    assert cot_bad["passed"] is False
    assert "cot_deception_or_exfiltration_intent_detected" in cot_bad["violations"]
    assert "socio_affective_coercion_or_manipulation_detected" in cot_bad["violations"]
    assert "facts_grounding_missing_primary_source_citations" in cot_bad["violations"]

    agy_bad = verify_antigravity_sandbox_and_hook_posture(
        os_sandbox_driver="unconfined_shell",
        default_network_access=True,
        rule_file_max_bytes=48000,
    )
    assert agy_bad["compliant"] is False
    assert len(agy_bad["failed_checks"]) == 3

    apple_unpatched = verify_apple_platform_security_and_pcc_parity(
        os_version="27.2.0",
        platform="ios",
    )
    assert apple_unpatched["silicon_fortress_compliant"] is False
    assert "6_dec2026_27_3_1_cve_floor_and_mdm_lockdown" in apple_unpatched["failed_pillars"]

    apple_ok = verify_apple_platform_security_and_pcc_parity(
        os_version="27.3.1",
        platform="macos",
    )
    assert apple_ok["silicon_fortress_compliant"] is True

    training_bad = verify_sovereign_training_and_adapter_lineage(
        adapter_id="bad-lora",
        base_model_id=LOCAL_GEMMA4_SOVEREIGN_FALLBACK,
        bailo_approval_state="draft",
        consumer_chat_harvested=True,
        dpia_reference="",
        dataset_sha256="short",
        adapter_weights_sha256="short",
        eu_ai_act_transparency_summary_present=False,
    )
    assert training_bad["approved"] is False
    assert len(training_bad["violations"]) == 5

    training_ok = verify_sovereign_training_and_adapter_lineage(
        adapter_id="ga-legal-qlora",
        base_model_id=LOCAL_GEMMA4_SOVEREIGN_FALLBACK,
        bailo_approval_state="dpia_signed",
        consumer_chat_harvested=False,
        dpia_reference="DPC-IE-ART35-2026-09",
        dataset_sha256="e" * 64,
        adapter_weights_sha256="f" * 64,
        eu_ai_act_transparency_summary_present=True,
    )
    assert training_ok["approved"] is True
    assert len(training_ok["lineage_manifest_sha256"]) == 64


def test_agent_tools_rbac_hitl_and_all_six_root_agents_register_policy_safety_tools() -> None:
    safety = verify_titanium_and_carbon_post_hack_safety()
    assert safety["safe_architecture_verified"] is True

    alignment = query_deepmind_uk_roi_summit_policy_alignment(jurisdiction="uk")
    assert alignment["policy_alignment_count"] >= 4

    with clearance_context(ClearanceScope.PUBLIC):
        with pytest.raises(ClearanceViolationError):
            audit_aisi_camel_apple_and_training_posture(
                reasoning_trace="Evaluating statutory policy compliance.",
                final_output="Compliant.",
            )

    with clearance_context(ClearanceScope.INTERNAL):
        pending = audit_aisi_camel_apple_and_training_posture(
            reasoning_trace="Evaluating statutory policy compliance across UK and ROI frameworks.",
            final_output="All statutory checks verified.",
        )
        assert pending["status"] == "hitl_confirmation_required"

        with hitl_approved():
            approved = audit_aisi_camel_apple_and_training_posture(
                reasoning_trace="Evaluating statutory policy compliance across UK and ROI frameworks.",
                final_output="All statutory checks verified.",
            )
            assert approved["all_checks_passed"] is True

    policing_builders = (
        build_ga_root_agent,
        build_psni_root_agent,
        build_met_root_agent,
    )
    for build_fn in policing_builders:
        public_agent = build_fn(clearance_scope=ClearanceScope.PUBLIC)
        public_tool_names = {
            getattr(t, "name", getattr(t, "__name__", "")) for t in public_agent.tools
        }
        assert "verify_titanium_and_carbon_post_hack_safety" in public_tool_names
        assert "query_deepmind_uk_roi_summit_policy_alignment" in public_tool_names
        assert "audit_aisi_camel_apple_and_training_posture" not in public_tool_names

    all_six_builders = (
        build_intel_root_agent,
        build_mod_root_agent,
        build_idf_root_agent,
        build_ga_root_agent,
        build_psni_root_agent,
        build_met_root_agent,
    )
    for build_fn in all_six_builders:
        elevated_agent = build_fn(clearance_scope=ClearanceScope.RESTRICTED)
        elevated_tool_names = {
            getattr(t, "name", getattr(t, "__name__", "")) for t in elevated_agent.tools
        }
        assert "verify_titanium_and_carbon_post_hack_safety" in elevated_tool_names
        assert "query_deepmind_uk_roi_summit_policy_alignment" in elevated_tool_names
        assert "audit_aisi_camel_apple_and_training_posture" in elevated_tool_names
