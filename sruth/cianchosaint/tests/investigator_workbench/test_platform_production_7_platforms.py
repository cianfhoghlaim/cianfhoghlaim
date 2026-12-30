"""Tests for 7-platform statutory production controller parity in sruth/cianchosaint."""

from __future__ import annotations

from sruth.cianchosaint.meaisinfhoghlaim.investigator_workbench import (
    PLATFORM_CONTROLLERS,
    draft_lawful_platform_production_dossier,
)


def test_all_seven_platforms_registered_in_controllers() -> None:
    for plat in ("meta", "instagram", "discord", "telegram", "signal", "whatsapp", "imessage"):
        assert plat in PLATFORM_CONTROLLERS


def test_signal_zero_knowledge_blocks_content_production_and_warns_device_seizure() -> None:
    dossier = draft_lawful_platform_production_dossier(
        case_ref="PSNI-2026-SIG-01",
        jurisdiction="NI",
        platform="signal",
        target_uid="+447700900123",
        offence_category="cyber_extortion",
        max_custodial_months=84,
    )
    assert dossier["proportionality_passed"] is True
    assert dossier["metadata_production_allowed"] is True
    assert dossier["content_production_allowed"] is False
    assert dossier["e2ee_wire_content_inaccessible"] is True
    assert dossier["non_disclosure_order_required"] is True
    assert dossier["auto_submitted"] is False
    assert any("Signal servers cannot decrypt message bodies" in w for w in dossier["warnings"])


def test_whatsapp_group_metadata_vs_e2ee_wire_content_roi() -> None:
    dossier = draft_lawful_platform_production_dossier(
        case_ref="GA-2026-WA-02",
        jurisdiction="IE",
        platform="whatsapp",
        target_uid="+353871234567",
        offence_category="coercive_control",
        max_custodial_months=60,
        facts_summary="Coordinated coercive harassment across localized WhatsApp group.",
    )
    assert "WhatsApp Ireland Limited" in dossier["target_controller"]
    assert dossier["supports_stage1_structural_group_order"] is True
    assert dossier["metadata_production_allowed"] is True
    assert dossier["content_production_allowed"] is False
    assert "unencrypted_group_membership_and_admin_roster" in dossier["retained_server_metadata"]


def test_imessage_icloud_adp_vs_standard_backup_split() -> None:
    adp_on = draft_lawful_platform_production_dossier(
        case_ref="GA-2026-IM-ADP-ON",
        jurisdiction="IE",
        platform="apple_imessage",
        target_uid="+353861112233",
        offence_category="stalking",
        max_custodial_months=60,
        facts_summary="Repeated stalking messages tied to Apple Account.",
        icloud_adp_enabled=True,
    )
    assert "Apple Distribution International" in adp_on["target_controller"]
    assert adp_on["metadata_production_allowed"] is True
    assert adp_on["content_production_allowed"] is False
    assert any("zero Apple key custody" in w for w in adp_on["warnings"])

    adp_off = draft_lawful_platform_production_dossier(
        case_ref="GA-2026-IM-ADP-OFF",
        jurisdiction="IE",
        platform="imessage",
        target_uid="suspect.synthetic@example.org",
        offence_category="stalking",
        max_custodial_months=60,
        facts_summary="Target synced Messages to standard iCloud Backup without ADP.",
        icloud_adp_enabled=False,
    )
    assert adp_off["content_production_allowed"] is True
    assert adp_off["auto_submitted"] is False


def test_instagram_defamatory_vigilante_harassment_ndo_and_controller() -> None:
    dossier = draft_lawful_platform_production_dossier(
        case_ref="PSNI-2026-IG-77",
        jurisdiction="NI",
        platform="instagram",
        target_uid="17841405793187218",
        offence_category="defamatory_vigilante_harassment",
        max_custodial_months=24,
    )
    assert dossier["proportionality_passed"] is True
    assert dossier["content_production_allowed"] is True
    assert dossier["non_disclosure_order_required"] is True
    assert dossier["auto_submitted"] is False
