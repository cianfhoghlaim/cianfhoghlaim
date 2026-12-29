# Seismic Epicentre Displacement, Zero-Jargon Statutory Location Wizard, Terrestrial 5G Mast Interference & No-Code CNI Protective Atlas

> **Zero-CS-Degree & Zero-PII Design (`BUSL-1.1 v2`)**:
> - The **Protective Corridor & CNI Situational Atlas** maps road displacement rings (`R0`/`R1`/`R2`), 5G mast health, and **ports / railways / electricity / water / gas / oil** cascading dependencies strictly on physical **`H3_HEXAGON`** cells (`assert_h3_only_no_pii()`).
> - Individual suspect location requests live solely inside the **fail-closed Serious-Crime Statutory Wizard** (`auto_submitted: False`, human SPOC/TLU/judicial review mandatory).

---

## Case Study 1 — Address-to-Epicentre Cascade & Anti-Bad-AI Patrols (`Shantalla Rd Galway` / `A21 Conlig`)

```python
from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics.epicentre_cascade_and_counter_ai import (
    generate_counter_ai_stackelberg_patrol_schedule,
    predict_epicentre_cascade_and_adrenaline_displacement,
)

cascade = predict_epicentre_cascade_and_adrenaline_displacement(
    address_query="Shantalla Rd Galway",
    news_or_police_appeal_published=True,
    night_or_weekend_window=True,
)
assert cascade["zero_pii_enforced"] is True
assert len(cascade["r1_immediate_bypass_boreens"]) == 4
assert len(cascade["r2_substitute_adrenaline_hotspots"]) >= 2

sched = generate_counter_ai_stackelberg_patrol_schedule(
    candidate_sites=[
        {"site_id": "s1", "h3_res9": cascade["epicentre_h3_res9"], "approach_speed_kmh": 60.0, "available_sightline_m": 220.0},
        {"site_id": "s2", "h3_res9": cascade["r1_immediate_bypass_boreens"][0]["h3_res9"], "approach_speed_kmh": 50.0, "available_sightline_m": 200.0},
        {"site_id": "s3", "h3_res9": cascade["r1_immediate_bypass_boreens"][1]["h3_res9"], "approach_speed_kmh": 50.0, "available_sightline_m": 210.0},
        {"site_id": "s_unsafe", "h3_res9": "fb_bad", "approach_speed_kmh": 100.0, "available_sightline_m": 60.0},
    ],
    shift_slots=4,
)
assert "s_unsafe" in sched["rejected_unsafe_sites"]
assert sched["unpredictable_to_evasion_ai"] is True
```

---

## Case Study 2 — 5-Question Serial-Offender Location & 5G Mast Request Wizard (`PSNI` & `Garda`)

```python
from sruth.cianchosaint.meaisinfhoghlaim.investigator_workbench.serial_offender_location_wizard import (
    build_low_barrier_location_and_mast_request,
)

pkt_ie = build_low_barrier_location_and_mast_request(
    case_ref="GA-SERIAL-2026-014",
    force="GARDA",
    offence_summary="Repeat dangerous driving & hit-and-run risk across Galway-Donegal corridor",
    serial_or_serious_threshold_met=True,
    urgency="URGENT_8H",
    known_identifiers=["msisdn_phone", "apple_icloud_account", "google_android_account"],
    cross_border_ocg_or_natsec_nexus=True,
)
assert pkt_ie["proportionality_passed"] is True
assert pkt_ie["auto_submitted"] is False
assert "8 hours" in pkt_ie["compliance_window"]
assert any("Hollyhill, Cork" in a["provider"] for a in pkt_ie["platform_reality_advisories"])
```

---

## Case Study 3 — Car-Boot `SMS Blaster` (`5G NR -> 2G GSM`) & Convoy GNSS-Jammer Detection

```python
from sruth.cianchosaint.meaisinfhoghlaim.apple_field_devices.terrestrial_5g_mast_and_jammer_analyzer import (
    analyze_terrestrial_5g_mast_and_jamming,
)

rf = analyze_terrestrial_5g_mast_and_jamming(
    [
        {"downgraded_to_2g_gsm": True, "imsi_identity_request_seen": True, "mcc": "272", "rssi_dbm": -42, "timing_advance_steps": 24},
        {"gnss_cn0_dbhz": 12.0, "nr_5g_sinr_db": -9.0, "rf_noise_floor_dbm": -72.0},
    ]
)
assert rf["risk_level"] == "CRITICAL"
assert "SUCI_BIDDING_DOWN_TO_2G_GSM" in rf["finding_codes"]
assert "TERRESTRIAL_WIDEBAND_5G_AND_GNSS_JAMMING" in rf["finding_codes"]
```

---

## Case Study 4 — No-Code CSV Drop-In Critical Infrastructure Protective Atlas (`NIS2` / `UK CNI`)

```python
from sruth.cianchosaint.dlt_sources.cianchosaint.critical_infrastructure import (
    build_protective_situational_atlas,
)

csv_dropin = """asset_name,lat,lon,sector,jurisdiction
Local Substation Alpha,54.6140,-5.6800,electricity,NI
Regional Pump Station,53.2850,-9.0550,water,IE
"""
atlas = build_protective_situational_atlas(dropin_text=csv_dropin, dropin_format="csv")
assert atlas["zero_pii_enforced"] is True
assert atlas["custom_dropin_asset_count"] == 2
assert atlas["nis2_reporting_clock"]["early_warning_deadline_hours"] == 24
assert atlas["nis2_reporting_clock"]["incident_notification_deadline_hours"] == 72
```
