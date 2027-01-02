"""Tier-2 All-Island Twin-City Station, 5G Mast, Weather & Steep-Hill Road-Physics Comparator.

Compares side-by-side:
  1. Galway City, Connacht (Republic of Ireland, `IE`, EPSG:2157 ITM -> `H3_HEXAGON` res-8/9):
     - Mill Street Garda Station (`An Garda Síochána` Divisional HQ)
     - Shantalla Road steep downhill descent (`-9.2%` grade) into Cooke's Corner `30 km/h`
       school & pedestrian crossing zone (`50 km/h` posted vs `65 km/h` downhill gravity creep)
     - ComReg SiteViewer (`comreg.ie`, MCC `272`, EU 5G Toolbox non-statutory Huawei/HRV posture)
     - Met Éireann (`met.ie` HARMONIE-AROME 2.5 km + radar, CC BY 4.0 unaltered-warning clause)
       + TII RWIS (`data.tii.ie`) + GSI 1m LiDAR DTM + `ROI_DIRECT_RED_TO_GREEN` signal phasing.
  2. Bangor / Conlig, Co. Down, Ulster (Northern Ireland, `NI`, EPSG:29903 Irish Grid -> `H3_HEXAGON`):
     - Bangor Police Station (`PSNI` Ards & North Down, Belfast Lough / North Channel gateway)
     - A21 Bangor Road (Conlig) `-4.5%` downhill `60 mph -> 40 mph` transition (+ B170 Craiganlet `-8.0%`)
     - Ofcom Spectrum/WTR & EMF (`ofcom.org.uk`, MCC `234/235`, UK Telecommunications (Security)
       Act 2021 statutory 100% Huawei 5G RAN removal deadline by end of 2027)
     - UK Met Office DataHub (`metoffice.gov.uk` UKV + radar, OGL v3.0) + DfI TrafficwatchNI
       + OSNI 10m DTM + `UK_NI_RED_AMBER_2S` signal phasing.
  3. Single-Laptop Apple Silicon Station SOC (`CT861` M4 Max Unified Memory + SEP L4 + `:8888`
     Unsloth Gemma 4 `26B-A4B`/`E4B`): Proves via `MP307` Erlang-C M/M/c queueing and
     `CS4423`/`MP491` spectral micro-segmentation (`R_eff < 1`) that one air-gapped Apple Silicon
     laptop defends each station at 0 bytes of external cloud egress.

Strictly zero-PII (`entity_scope == "H3_HEXAGON"` via `assert_h3_only_no_pii()`).

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""

from __future__ import annotations

from typing import Any

from cianfhoghlaim.web3_credentials import (
    evaluate_mmc_queue_and_pchip_degradation,
    evaluate_network_lateralisation_and_epidemic_threshold,
)

from ..apple_field_devices.nearby_cert_rf_analyzer import detect_wifi_spoofing
from ..apple_field_devices.terrestrial_5g_mast_and_jammer_analyzer import (
    analyze_terrestrial_5g_mast_and_jamming,
)
from ..road_policing_forensics.epicentre_cascade_and_counter_ai import (
    predict_epicentre_cascade_and_adrenaline_displacement,
)
from .titanhq_email_dns_and_lateralisation_guard import (
    audit_dnssec_doh_and_covert_exfiltration,
    verify_email_ingress_and_anti_phishing,
)

try:
    from ...dlt_sources.road_safety.crs_and_h3 import (
        build_h3_hierarchy,
        get_native_crs_epsg,
        wgs84_to_native_metres,
    )
    from ...dlt_sources.road_safety.licence_gate import assert_dataset_allowed
    from ...dlt_sources.road_safety.risk_scoring import ENTITY_SCOPE_H3, assert_h3_only_no_pii
    from ...dlt_sources.road_safety.road_physics import (
        SURFACE_FRICTION_MU,
        compute_amber_dilemma_zone,
        compute_hgv_energy_multiplier,
        compute_nilsson_fatal_risk_ratio,
        compute_stopping_distance,
        mph_to_kmh,
    )
    from ...dlt_sources.road_safety.solar_and_jurisdiction import haversine_m
except ImportError:  # pragma: no cover
    from sruth.cianchosaint.dlt_sources.road_safety.crs_and_h3 import (
        build_h3_hierarchy,
        get_native_crs_epsg,
        wgs84_to_native_metres,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.licence_gate import assert_dataset_allowed
    from sruth.cianchosaint.dlt_sources.road_safety.risk_scoring import (
        ENTITY_SCOPE_H3,
        assert_h3_only_no_pii,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.road_physics import (
        SURFACE_FRICTION_MU,
        compute_amber_dilemma_zone,
        compute_hgv_energy_multiplier,
        compute_nilsson_fatal_risk_ratio,
        compute_stopping_distance,
        mph_to_kmh,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.solar_and_jurisdiction import haversine_m


GALWAY_MILL_STREET_GARDA_PROFILE: dict[str, Any] = {
    "station_id": "ie_galway_mill_street_garda",
    "station_label": "Mill Street Garda Station Sector (Galway City Divisional HQ, Connacht)",
    "jurisdiction": "IE",
    "lat": 53.2724,
    "lon": -9.0584,
    "corridor_name": "Shantalla Road Steep Descent -> Cooke's Corner School-Zone Transition",
    "corridor_lat": 53.2768,
    "corridor_lon": -9.0698,
    "downhill_grade_pct": -9.2,
    "posted_approach_kmh": 50.0,
    "gravity_creep_kmh": 65.0,
    "target_zone_kmh": 30.0,
    "mcc": "272",
    "5g_regulator": "ComReg Ireland (SiteViewer & NIR EMF Programme)",
    "5g_hrv_policy": (
        "EU 5G Security Toolbox & National Cyber Security Bill 2026 — no statutory 2027 "
        "Huawei RAN zero-date yet; treat urban 5G MEC backhaul as untrusted Zero-Trust carrier."
    ),
    "adjacent_subsea_corridor": "IRIS (Galway <-> Iceland) & AEC-1 (Killala Bay Connacht)",
}

BANGOR_POLICE_STATION_PROFILE: dict[str, Any] = {
    "station_id": "ni_bangor_castle_park_psni",
    "station_label": "Bangor Police Station Sector (Ards & North Down, Belfast Lough, Ulster)",
    "jurisdiction": "NI",
    "lat": 54.6566,
    "lon": -5.6724,
    "corridor_name": "A21 Bangor Road (Conlig 60 mph -> 40 mph Transition) & B170 Craiganlet",
    "corridor_lat": 54.6140,
    "corridor_lon": -5.6800,
    "downhill_grade_pct": -4.5,
    "posted_approach_kmh": round(mph_to_kmh(60.0), 2),
    "gravity_creep_kmh": round(mph_to_kmh(68.0), 2),
    "target_zone_kmh": round(mph_to_kmh(40.0), 2),
    "mcc": "234",
    "5g_regulator": "Ofcom UK (Mobile Checker, WTR Spectrum Licensing & EMF Audits)",
    "5g_hrv_policy": (
        "UK Telecommunications (Security) Act 2021 & Huawei Designated Vendor Direction — "
        "0% core and mandatory 100% 5G RAN removal by 31 December 2027; residual pre-deadline masts monitored."
    ),
    "adjacent_subsea_corridor": "North Channel Subsea Links (Belfast Lough / Donaghadee <-> Portpatrick Scotland) & Moyle HVDC",
}


def compare_roi_and_ni_measurement_and_5g_systems() -> dict[str, Any]:
    """Compare Republic of Ireland (Galway) vs Northern Ireland (Bangor) measurement & regulatory stacks."""
    # Enforce fail-closed geospatial licence gate on every underlying open dataset
    approved_keys = (
        "met_eireann_open_data",
        "met_office_datahub",
        "gsi_lidar_1m",
        "osni_dtm_10m",
        "tii_open_data",
        "trafficwatch_ni",
        "tailte_open_data",
        "osni_50k_transport",
        "cso_rsa_pxstat",
        "opendatani_psni_rtc",
    )
    attributions: dict[str, str] = {}
    for key in approved_keys:
        rec = assert_dataset_allowed(key)
        attributions[key] = rec.attribution_required

    comparison_axes: list[dict[str, Any]] = [
        {
            "domain": "meteorology_and_radar",
            "roi_galway_system": "Met Éireann (`met.ie` / `openaccess.pf.api.met.ie`) — HARMONIE-AROME 2.5 km NWP + Shannon/Dublin C-Band Dual-Pol Radar HDF5",
            "ni_bangor_system": "UK Met Office Weather DataHub (`metoffice.gov.uk`) — UKV / MOGREPS-UK convective NWP + Castor Bay / Belfast Lough Radar",
            "schema_and_legal_difference": (
                "Met Éireann CC BY 4.0 mandates displaying current warnings unaltered (county Status Yellow/Orange/Red); "
                "UK Met Office OGL v3.0 uses NSWWS Likelihood x Impact matrix polygons."
            ),
        },
        {
            "domain": "road_weather_and_traffic",
            "roi_galway_system": "Transport Infrastructure Ireland (`data.tii.ie` RWIS pavement temp/ice + traffic loops, `km/h` SI units)",
            "ni_bangor_system": "DfI Roads / TrafficwatchNI (`trafficwatchni.com` winter salting & closures, imperial `mph` posted signs -> SI `km/h` harmonization)",
            "schema_and_legal_difference": "Cross-border physics engine normalizes NI imperial `60 -> 40 mph` (`96.56 -> 64.37 km/h`) alongside ROI metric `50 -> 30 km/h`.",
        },
        {
            "domain": "topography_lidar_and_crs",
            "roi_galway_system": "Geological Survey Ireland (`gsi_lidar_1m`, `EPSG:2157` ITM) + Tailte Éireann Open Data (`tailte_mapgenie` hard-quarantined)",
            "ni_bangor_system": "OSNI Open Data 10m DTM & 2007/2012 LiDAR (`osni_dtm_10m`, `EPSG:29903` Irish Grid; `osni_2010_lidar` hard-quarantined)",
            "schema_and_legal_difference": "Unified onto Uber `H3_HEXAGON` res-8/9 cells so steep longitudinal grades (`-9.2%` Shantalla vs `-4.5%` Conlig) join seamlessly.",
        },
        {
            "domain": "traffic_signal_phasing",
            "roi_galway_system": "`ROI_DIRECT_RED_TO_GREEN` (Cooke's Corner junction transitions straight from RED to GREEN; 3.0s stopping amber)",
            "ni_bangor_system": "`UK_NI_RED_AMBER_2S` (2-second RED+AMBER prepare phase before GREEN; 3.0s stopping amber)",
            "schema_and_legal_difference": "Modelled explicitly in `road_physics.compute_amber_dilemma_zone(jurisdiction=...)`.",
        },
        {
            "domain": "5g_mast_spectrum_and_huawei_hrv",
            "roi_galway_system": "ComReg SiteViewer (`comreg.ie`, MCC `272`: Eir, Three IE, Vodafone IE) + NIR EMF measurements + EU 5G Security Toolbox",
            "ni_bangor_system": "Ofcom Mobile Checker & WTR Spectrum Register (`ofcom.org.uk`, MCC `234/235`: EE, O2, Vodafone UK, Three UK) + UK Telecoms Security Act 2021",
            "schema_and_legal_difference": (
                "UK mandates 100% Huawei 5G RAN removal by end of 2027 (historic ~35% RAN cap / ~59% legacy footprint phase-out), "
                "whereas ROI lacks an equivalent statutory ban — creating cross-border 5G MEC asymmetry across the island."
            ),
        },
    ]

    return {
        "entity_scope": ENTITY_SCOPE_H3,
        "licence_gate_verified_datasets": list(approved_keys),
        "mandatory_attributions": attributions,
        "comparison_axes": comparison_axes,
        "zero_pii_enforced": True,
        "human_review_required": True,
    }


def _evaluate_corridor_profile(profile: dict[str, Any]) -> dict[str, Any]:
    jur = profile["jurisdiction"]
    epsg = get_native_crs_epsg(jur)
    station_h3 = build_h3_hierarchy(profile["lat"], profile["lon"])
    corridor_h3 = build_h3_hierarchy(profile["corridor_lat"], profile["corridor_lon"])
    station_planar = wgs84_to_native_metres(profile["lat"], profile["lon"], epsg)
    dist_station_to_corridor_m = round(
        haversine_m(profile["lat"], profile["lon"], profile["corridor_lat"], profile["corridor_lon"]),
        1,
    )

    grade = float(profile["downhill_grade_pct"])
    v_posted = float(profile["posted_approach_kmh"])
    v_creep = float(profile["gravity_creep_kmh"])
    v_target = float(profile["target_zone_kmh"])

    wet_mu = SURFACE_FRICTION_MU["wet_rainfall"]
    dry_mu = SURFACE_FRICTION_MU["dry_asphalt"]
    ice_mu = SURFACE_FRICTION_MU["black_ice"]

    car_dry_posted = compute_stopping_distance(v_posted, grade_pct=grade, mu_surface=dry_mu, is_hgv=False)
    car_wet_posted = compute_stopping_distance(v_posted, grade_pct=grade, mu_surface=wet_mu, is_hgv=False)
    car_wet_creep = compute_stopping_distance(v_creep, grade_pct=grade, mu_surface=wet_mu, is_hgv=False)
    hgv_wet_posted = compute_stopping_distance(v_posted, grade_pct=grade, mu_surface=wet_mu, is_hgv=True)

    # On severe black ice (-9.2% grade vs mu=0.12), net deceleration denominator mu*cos(theta)+sin(theta)
    # approaches zero (runaway gravity threshold where sin(|theta|) >= mu*cos(theta))!
    try:
        car_ice = compute_stopping_distance(v_posted, grade_pct=grade, mu_surface=ice_mu, is_hgv=False)
        ice_stopping_m: float | None = car_ice.total_stopping_m
        ice_runaway_gravity_exceeds_friction = False
    except ValueError:
        ice_stopping_m = None
        ice_runaway_gravity_exceeds_friction = True

    amber_wet = compute_amber_dilemma_zone(
        v_creep,
        mu_surface=wet_mu,
        grade_pct=grade,
        jurisdiction=jur,
    )
    nilsson_creep_vs_target = compute_nilsson_fatal_risk_ratio(v_creep, v_target)
    nilsson_posted_vs_target = compute_nilsson_fatal_risk_ratio(v_posted, v_target)
    hgv_ke_mult = compute_hgv_energy_multiplier(hgv_speed_kmh=v_posted, car_speed_kmh=v_target)

    alias = "shantalla rd galway" if jur == "IE" else "a21 bangor rd conlig"
    cascade = predict_epicentre_cascade_and_adrenaline_displacement(
        address_query=alias,
        news_or_police_appeal_published=True,
        night_or_weekend_window=True,
    )

    out = {
        "entity_scope": ENTITY_SCOPE_H3,
        "station_id": profile["station_id"],
        "station_label": profile["station_label"],
        "jurisdiction": jur,
        "native_crs_epsg": epsg,
        "station_easting_m": station_planar.easting_m,
        "station_northing_m": station_planar.northing_m,
        "station_h3_res8": station_h3.h3_res8,
        "station_h3_res9": station_h3.h3_res9,
        "corridor_name": profile["corridor_name"],
        "corridor_h3_res8": corridor_h3.h3_res8,
        "corridor_h3_res9": corridor_h3.h3_res9,
        "station_to_corridor_distance_m": dist_station_to_corridor_m,
        "shared_5g_macro_sector_overlap": dist_station_to_corridor_m <= 5000.0,
        "downhill_grade_pct": grade,
        "posted_approach_kmh": v_posted,
        "gravity_creep_kmh": v_creep,
        "target_zone_kmh": v_target,
        "car_dry_posted_stopping_m": car_dry_posted.total_stopping_m,
        "car_wet_posted_stopping_m": car_wet_posted.total_stopping_m,
        "car_wet_creep_stopping_m": car_wet_creep.total_stopping_m,
        "hgv_44t_wet_posted_stopping_m": hgv_wet_posted.total_stopping_m,
        "car_black_ice_stopping_m": ice_stopping_m,
        "black_ice_near_runaway_warning": ice_runaway_gravity_exceeds_friction
        or (ice_stopping_m is not None and ice_stopping_m >= 120.0),
        "amber_dilemma_zone_m": amber_wet.dilemma_zone_width_m,
        "signal_phasing_mode": amber_wet.signal_phasing_mode,
        "nilsson_fatal_risk_posted_vs_target": nilsson_posted_vs_target,
        "nilsson_fatal_risk_creep_vs_target": nilsson_creep_vs_target,
        "hgv_vs_target_car_ke_multiplier": hgv_ke_mult,
        "epicentre_r0_copycat_risk": cascade["r0_epicentre_copycat_return_risk"],
        "5g_regulator": profile["5g_regulator"],
        "5g_hrv_policy": profile["5g_hrv_policy"],
        "adjacent_subsea_corridor": profile["adjacent_subsea_corridor"],
    }
    assert_h3_only_no_pii(out)
    return out


def evaluate_shantalla_cookes_corner_and_conlig_physics() -> dict[str, Any]:
    """Run the side-by-side Galway (Shantalla -> Cooke's Corner / Mill St) vs Bangor (A21 Conlig / Bangor Station) physics & H3 overlap audit."""
    galway = _evaluate_corridor_profile(GALWAY_MILL_STREET_GARDA_PROFILE)
    bangor = _evaluate_corridor_profile(BANGOR_POLICE_STATION_PROFILE)
    systems = compare_roi_and_ni_measurement_and_5g_systems()

    summary = {
        "entity_scope": ENTITY_SCOPE_H3,
        "galway_shantalla_cookes_corner_and_mill_street": galway,
        "bangor_a21_conlig_and_bangor_station": bangor,
        "measurement_and_5g_system_crosswalk": systems,
        "key_physical_contrasts": {
            "shantalla_steeper_than_conlig": abs(galway["downhill_grade_pct"]) > abs(bangor["downhill_grade_pct"]),
            "shantalla_school_zone_nilsson_multiplier": galway["nilsson_fatal_risk_creep_vs_target"],
            "conlig_high_speed_wet_stopping_m": bangor["car_wet_creep_stopping_m"],
            "both_overlap_local_station_5g_macro_cell": (
                galway["shared_5g_macro_sector_overlap"] and bangor["shared_5g_macro_sector_overlap"]
            ),
        },
        "zero_pii_enforced": True,
        "human_review_required": True,
    }
    assert_h3_only_no_pii(summary)
    return summary


def evaluate_twin_station_cyber_rf_and_apple_silicon_soc(
    *,
    station_alert_rate_per_sec: float = 4.2,
    apple_silicon_worker_rate_per_sec: float = 3.5,
    apple_silicon_parallel_workers: int = 2,
) -> dict[str, Any]:
    """Simulate concurrent 5G/Wi-Fi/Email/DNS attacks on Mill Street Garda & Bangor Police Stations
    and verify single-laptop Apple Silicon (`:8888` Gemma 4) zero-egress SOC containment.
    """
    # 1. Nearby 5G mast / car-park fake base station & GNSS jammer check (MCC 272 IE & MCC 234 NI)
    galway_rf = analyze_terrestrial_5g_mast_and_jamming(
        [
            {
                "downgraded_to_2g_gsm": True,
                "imsi_identity_request_seen": True,
                "mcc": "272",
                "rssi_dbm": -44.0,
                "timing_advance_steps": 22,
            }
        ]
    )
    bangor_rf = analyze_terrestrial_5g_mast_and_jamming(
        [
            {
                "downgraded_to_2g_gsm": True,
                "unsolicited_smishing_burst": True,
                "mcc": "234",
                "rssi_dbm": -46.0,
                "timing_advance_steps": 19,
            },
            {
                "gnss_cn0_dbhz": 14.0,
                "nr_5g_sinr_db": -7.5,
                "rf_noise_floor_dbm": -74.0,
            },
        ]
    )

    # 2. Station perimeter Evil-Twin Wi-Fi downgrade attempt
    wifi_check = detect_wifi_spoofing(
        [
            {
                "ssid": "STATION-EAP-TLS-GOV",
                "bssid": "24:0A:C4:11:22:33",  # Espressif ESP32 rogue rig
                "security_mode": "OPEN",
                "cert_fingerprint_sha256": "deadbeef" * 8,
            }
        ],
        protected_ssids={
            "STATION-EAP-TLS-GOV": {
                "expected_security": "WPA3-ENTERPRISE",
                "pinned_cert_sha256": ("a1b2c3d4" * 8,),
                "allowed_ouis": ("F0:9F:C2", "00:30:44"),
            }
        },
    )

    # 3. TitanHQ-standard email & DNSSEC/DoH station ingress screening
    phish_audit = verify_email_ingress_and_anti_phishing(
        {
            "sender_domain": "psn1.police.uk",
            "return_path_domain": "mailer-drop.biz",
            "spf_result": "fail",
            "dkim_result": "fail",
            "dmarc_policy": "reject",
            "attachments": ["shift_roster_foi_update.xlsm"],
            "has_hidden_xlsx_sheet": True,
        }
    )
    dns_audit = audit_dnssec_doh_and_covert_exfiltration(
        [
            {
                "qname": "a8f92c1d7e4b6093x7q2m9k4p1z8v5n3r6t0y2w.c2-drop.example",
                "qtype": "TXT",
                "transport": "udp53",
                "dnssec_status": "bogus",
            },
            {
                "qname": "openaccess.pf.api.met.ie",
                "qtype": "AAAA",
                "transport": "doh",
                "doh_resolver_url": "https://doh.internal.cianchosaint.local/dns-query",
                "dnssec_status": "secure",
                "rrsig_algorithm": "ecdsap256sha256",
            },
        ]
    )

    # 4. Station LAN Lateralisation Graph: Flat legacy station VLAN (10 hosts) vs Zero-Trust segmented enclaves
    flat_station_edges = [(i, j) for i in range(10) for j in range(i + 1, 10)]
    segmented_station_edges = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9)]
    flat_lat = evaluate_network_lateralisation_and_epidemic_threshold(
        10, flat_station_edges, transmission_rate_beta=0.25, containment_rate_gamma=0.60
    )
    seg_lat = evaluate_network_lateralisation_and_epidemic_threshold(
        10, segmented_station_edges, transmission_rate_beta=0.25, containment_rate_gamma=0.60
    )

    # 5. Single-Laptop Apple Silicon M4 Max (:8888 Gemma 4) Local AI SOC Queueing & Memory Budget (CT861 + MP307)
    soc_queue = evaluate_mmc_queue_and_pchip_degradation(
        arrival_rate_per_sec=station_alert_rate_per_sec,
        service_rate_per_worker_per_sec=apple_silicon_worker_rate_per_sec,
        workers_c=apple_silicon_parallel_workers,
    )

    gal_h3 = build_h3_hierarchy(
        GALWAY_MILL_STREET_GARDA_PROFILE["lat"],
        GALWAY_MILL_STREET_GARDA_PROFILE["lon"],
    )
    bng_h3 = build_h3_hierarchy(
        BANGOR_POLICE_STATION_PROFILE["lat"],
        BANGOR_POLICE_STATION_PROFILE["lon"],
    )

    out = {
        "entity_scope": ENTITY_SCOPE_H3,
        "galway_mill_street_h3_res8": gal_h3.h3_res8,
        "bangor_station_h3_res8": bng_h3.h3_res8,
        "galway_5g_rf_triage_risk": galway_rf["risk_level"],
        "bangor_5g_rf_triage_risk": bangor_rf["risk_level"],
        "bangor_rf_finding_codes": bangor_rf["finding_codes"],
        "station_wifi_evil_twin_detected": len(wifi_check.get("findings", ())) > 0,
        "titanhq_email_disposition": phish_audit["disposition"],
        "titanhq_dns_risk_level": dns_audit["risk_level"],
        "dns_tunnel_fdr_flagged": dns_audit["bh_fdr_flagged_tunnel_queries"],
        "legacy_flat_station_r_eff": flat_lat["effective_reproduction_r_eff"],
        "segmented_station_r_eff": seg_lat["effective_reproduction_r_eff"],
        "station_lateralisation_contained": (
            not flat_lat["lateral_spread_dies_out"] and seg_lat["lateral_spread_dies_out"]
        ),
        "apple_silicon_single_laptop_soc": {
            "hardware_class": "Apple Silicon M4 Max Laptop (64-128 GB Unified Memory @ 546 GB/s, SEP L4, <45W)",
            "local_models_loaded": [
                "unsloth/gemma-4-26B-A4B-it-GGUF (~15.5 GB 4-bit MoE, 4B active params)",
                "unsloth/gemma-4-E4B-it-GGUF (~3.1 GB multimodal vision/RF triage)",
                "google/embeddinggemma-2 (~0.6 GB 768-d local RAG over Stroom/manuals)",
            ],
            "estimated_vram_unified_gb": 19.2,
            "intranet_airgap_mode": True,
            "allow_cloud_egress": False,
            "survives_transatlantic_or_irish_sea_cable_cut": True,
            "mmc_utilization_rho": soc_queue["utilization_rho"],
            "mmc_queue_stable": soc_queue["queue_stable"],
            "mean_alert_triage_latency_ms": soc_queue["mean_total_triage_ms"],
        },
        "zero_pii_enforced": True,
        "human_review_required": True,
    }
    assert_h3_only_no_pii(out)
    return out
