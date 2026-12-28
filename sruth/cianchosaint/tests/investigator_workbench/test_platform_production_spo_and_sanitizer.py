"""Tests for investigator-side statutory production, F.O.U.R. SPO, topology & sanitizers."""

from __future__ import annotations

from sruth.cianchosaint.meaisinfhoghlaim.investigator_workbench import (
    build_multi_locus_spo_dossier,
    draft_lawful_platform_production_dossier,
    sanitize_suspect_chat_export,
    stratify_group_topology_rings,
    triage_counterfeit_or_implanted_device,
)


def test_minor_traffic_infraction_blocked_from_invasive_production() -> None:
    dossier = draft_lawful_platform_production_dossier(
        case_ref="MET-2026-001",
        jurisdiction="EN",
        platform="discord",
        target_uid="123456789012345678",
        offence_category="minor_fog_light",
        max_custodial_months=0,
    )
    assert dossier["proportionality_passed"] is False
    assert dossier["content_production_allowed"] is False
    assert dossier["auto_submitted"] is False


def test_roi_eu_evidence_epo_and_mandatory_gag_order_for_stalking() -> None:
    dossier = draft_lawful_platform_production_dossier(
        case_ref="GA-2026-042",
        jurisdiction="IE",
        platform="meta",
        target_uid="1000456789123",
        offence_category="stalking",
        max_custodial_months=120,
        emergency=True,
        facts_summary="Repeated multi-locus harassment tied to Meta UID across 3 dates.",
    )
    assert dossier["proportionality_passed"] is True
    assert dossier["content_production_allowed"] is True
    assert dossier["non_disclosure_order_required"] is True
    assert "8 hours" in dossier["compliance_deadline"]
    assert "Meta Platforms Ireland" in dossier["target_controller"]
    assert dossier["auto_submitted"] is False


def test_uk_copo_2019_eligible_and_invalid_handle_rejected() -> None:
    dossier = draft_lawful_platform_production_dossier(
        case_ref="PSNI-2026-099",
        jurisdiction="NI",
        platform="discord",
        target_uid="@mutable_handle",
        offence_category="coercive_control",
        max_custodial_months=60,
    )
    assert dossier["copo_2019_eligible"] is True
    assert dossier["uid_format_valid"] is False
    assert dossier["content_production_allowed"] is False
    assert dossier["non_disclosure_order_required"] is True


def test_multi_locus_four_spo_dossier_ni() -> None:
    dossier = build_multi_locus_spo_dossier(
        case_ref="PSNI-SPO-17",
        jurisdiction="NI",
        incidents=[
            {"location_id": "Location_A", "channel": "acoustic_targeted", "unwanted": True},
            {"location_id": "Location_B", "channel": "following", "unwanted": True},
        ],
        victim_vulnerability_known_to_suspect=True,
        hostility_aggravators=["racial", "disability"],
        suspect_identified=True,
    )
    assert dossier["multi_locus_transition"] is True
    assert dossier["four_score"] == 4
    assert dossier["spo_application_ready"] is True
    assert dossier["non_disclosure_order_required"] is True
    assert any("3 days" in item for item in dossier["alias_notification_checklist"])


def test_two_stage_group_topology_excludes_passive_bystanders() -> None:
    members = [
        {"uid": "u_admin", "role": "admin", "cross_group_count": 2},
        {"uid": "u_passive", "role": "member", "cross_group_count": 0},
    ]
    edges = [{"source_uid": "u_admin", "target_uid": "u_passive"}]
    res = stratify_group_topology_rings(members, edges)
    assert [m["uid"] for m in res["inner_ring_targets"]] == ["u_admin"]
    assert [m["uid"] for m in res["outer_ring_excluded"]] == ["u_passive"]


def test_chat_export_xss_and_cve_2026_107181_sanitization() -> None:
    raw = '<div onclick="alert(1)"><script>steal()</script><a href="tg://login?token=abc">x</a></div>'
    res = sanitize_suspect_chat_export(raw, filename="tg_export.html")
    assert res["risk_level"] == "HIGH"
    assert res["safe_for_direct_browser_open"] is False
    assert "stripped_active_html_tag_block" in res["findings"]
    assert "flagged_suspicious_telegram_or_session_uri_cve_2026_107181" in res["findings"]
    assert "<script>" not in res["sanitized_text_preview"]


def test_counterfeit_and_badbox_device_triage() -> None:
    clone = triage_counterfeit_or_implanted_device(
        {
            "claimed_brand": "apple",
            "soc_vendor": "mediatek",
            "secure_enclave_attested": False,
            "haptic_actuator": "erm",
            "unexpected_play_store_on_ios_skin": True,
            "spatial_audio_latency_ms": 400,
        }
    )
    assert clone["verdict"] == "LIKELY_COUNTERFEIT_OR_COMPROMISED"
    assert clone["offline_local_triage"] is True

    clean = triage_counterfeit_or_implanted_device(
        {
            "claimed_brand": "apple",
            "soc_vendor": "apple",
            "secure_enclave_attested": True,
            "haptic_actuator": "lra",
            "spatial_audio_latency_ms": 14,
        }
    )
    assert clean["verdict"] == "NO_OBVIOUS_CLONE_INDICATORS"
