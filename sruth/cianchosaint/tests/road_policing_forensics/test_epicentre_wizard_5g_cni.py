"""Tests for Epicentre Cascade, Anti-AI Patrols, Location Wizard, 5G Mast RF & No-Code CNI Atlas."""

from __future__ import annotations

from sruth.cianchosaint.dlt_sources.cianchosaint.critical_infrastructure import (
    build_protective_situational_atlas,
    public_all_island_cni_baseline_resource,
)
from sruth.cianchosaint.meaisinfhoghlaim.apple_field_devices.terrestrial_5g_mast_and_jammer_analyzer import (
    analyze_terrestrial_5g_mast_and_jamming,
)
from sruth.cianchosaint.meaisinfhoghlaim.investigator_workbench.serial_offender_location_wizard import (
    build_low_barrier_location_and_mast_request,
)
from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics.epicentre_cascade_and_counter_ai import (
    generate_counter_ai_stackelberg_patrol_schedule,
    predict_epicentre_cascade_and_adrenaline_displacement,
)


def test_epicentre_cascade_publicity_inversion_and_anti_ai_schedule() -> None:
    pub = predict_epicentre_cascade_and_adrenaline_displacement(
        address_query="Shantalla Rd Galway",
        news_or_police_appeal_published=True,
        night_or_weekend_window=True,
    )
    quiet = predict_epicentre_cascade_and_adrenaline_displacement(
        address_query="Shantalla Rd Galway",
        news_or_police_appeal_published=False,
        night_or_weekend_window=False,
    )
    assert pub["r0_epicentre_copycat_return_risk"] > quiet["r0_epicentre_copycat_return_risk"]
    assert pub["zero_pii_enforced"] is True
    assert len(pub["r1_immediate_bypass_boreens"]) == 4

    sched = generate_counter_ai_stackelberg_patrol_schedule(
        candidate_sites=[
            {"site_id": "s1", "h3_res9": pub["epicentre_h3_res9"], "approach_speed_kmh": 60.0, "available_sightline_m": 220.0},
            {"site_id": "s2", "h3_res9": pub["r1_immediate_bypass_boreens"][0]["h3_res9"], "approach_speed_kmh": 50.0, "available_sightline_m": 210.0},
            {"site_id": "s3", "h3_res9": pub["r1_immediate_bypass_boreens"][1]["h3_res9"], "approach_speed_kmh": 50.0, "available_sightline_m": 210.0},
            {"site_id": "s_unsafe", "h3_res9": "fb_bad", "approach_speed_kmh": 100.0, "available_sightline_m": 50.0},
        ],
        shift_slots=4,
    )
    assert "s_unsafe" in sched["rejected_unsafe_sites"]
    assert sched["unpredictable_to_evasion_ai"] is True


def test_statutory_location_and_mast_request_wizard() -> None:
    minor = build_low_barrier_location_and_mast_request(
        case_ref="PSNI-MINOR-1",
        force="PSNI",
        offence_summary="Isolated minor fog-light infraction",
        serial_or_serious_threshold_met=False,
        urgency="STANDARD",
    )
    assert minor["proportionality_passed"] is False
    assert minor["auto_submitted"] is False

    ie_urgent = build_low_barrier_location_and_mast_request(
        case_ref="GA-SERIAL-2026-014",
        force="GARDA",
        offence_summary="Repeat dangerous driving & hit-and-run",
        serial_or_serious_threshold_met=True,
        urgency="URGENT_8H",
        known_identifiers=["msisdn_phone", "apple_icloud_account", "google_android_account"],
        cross_border_ocg_or_natsec_nexus=True,
    )
    assert ie_urgent["proportionality_passed"] is True
    assert "8 hours" in ie_urgent["compliance_window"]
    assert any("Hollyhill, Cork" in a["provider"] for a in ie_urgent["platform_reality_advisories"])
    assert any("ON-DEVICE" in a["guidance"] for a in ie_urgent["platform_reality_advisories"])

    ni_ok = build_low_barrier_location_and_mast_request(
        case_ref="PSNI-SERIAL-2026-021",
        force="PSNI",
        offence_summary="Serial offender threatening life",
        serial_or_serious_threshold_met=True,
        urgency="IMMEDIATE_THREAT_TO_LIFE",
        known_identifiers=["msisdn_phone", "apple_icloud_account"],
    )
    assert any("s.253 TCN" in a["guidance"] for a in ni_ok["platform_reality_advisories"])


def test_terrestrial_5g_sms_blaster_and_jammer_detection() -> None:
    res = analyze_terrestrial_5g_mast_and_jamming(
        [
            {"downgraded_to_2g_gsm": True, "imsi_identity_request_seen": True, "mcc": "272", "rssi_dbm": -42, "timing_advance_steps": 24},
            {"gnss_cn0_dbhz": 12.0, "nr_5g_sinr_db": -9.0, "rf_noise_floor_dbm": -72.0},
        ]
    )
    assert res["risk_level"] == "CRITICAL"
    assert "SUCI_BIDDING_DOWN_TO_2G_GSM" in res["finding_codes"]
    assert "UNLICENSED_ARFCN_PCI_OR_TAC_SPOOF" in res["finding_codes"]
    assert "TERRESTRIAL_WIDEBAND_5G_AND_GNSS_JAMMING" in res["finding_codes"]


def test_no_code_csv_and_yaml_cni_protective_atlas() -> None:
    baseline = list(public_all_island_cni_baseline_resource(use_local_scrapes=True))
    assert len(baseline) >= 10
    sectors = {b["sector"] for b in baseline}
    assert {"ports", "railways", "electricity", "water", "gas_oil", "telecoms_5g"} <= sectors

    csv_text = "asset_name,lat,lon,sector,jurisdiction\nLocal Substation A,54.6140,-5.6800,electricity,NI\n"
    atlas_csv = build_protective_situational_atlas(dropin_text=csv_text, dropin_format="csv")
    assert atlas_csv["custom_dropin_asset_count"] == 1
    assert atlas_csv["zero_pii_enforced"] is True
    assert atlas_csv["nis2_reporting_clock"]["early_warning_deadline_hours"] == 24

    yaml_text = "assets:\n  - asset_name: Fuel Depot B\n    lat: 53.3472\n    lon: -6.2089\n    sector: gas_oil\n    jurisdiction: IE\n"
    atlas_yaml = build_protective_situational_atlas(dropin_text=yaml_text, dropin_format="yaml")
    assert atlas_yaml["custom_dropin_asset_count"] == 1
