"""Offline test suite for the Cianchosaint 3-Tier Cyber, TitanHQ Guard, Galway-Bangor
Twin Comparator, UK-Ireland Subsea/Electrical/PSN Grid, and CT537/CT511/CT861 SVGs.

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from cianfhoghlaim.web3_credentials import (
    evaluate_mmc_queue_and_pchip_degradation,
    evaluate_network_lateralisation_and_epidemic_threshold,
)
from sruth.cianchosaint.dlt_sources.cianchosaint.critical_infrastructure import (
    FOUR_LAYER_SUBSEA_THREAT_TAXONOMY,
    PUBLIC_SUBSEA_CABLE_CORRIDORS,
    TECH_SOVEREIGN_WHITEPAPER_BOTTLENECK_HOOKS,
    UK_IRELAND_ELECTRICAL_INTERCONNECTORS,
    evaluate_uk_ireland_tier3_grid_resilience,
    gov_network_and_geospatial_risk_resource,
    subsea_cable_corridors_resource,
    tech_sovereign_whitepaper_hooks_resource,
    uk_ireland_electrical_interconnectors_resource,
)
from sruth.cianchosaint.meaisinfhoghlaim.cyber_lateralisation import (
    FIVE_TIERED_BOTTLENECK_RESOLUTIONS,
    GOOGLE_APPLE_BRITISH_ISLES_HUBS,
    audit_dnssec_doh_and_covert_exfiltration,
    compare_roi_and_ni_measurement_and_5g_systems,
    evaluate_google_apple_whitepaper_bottleneck_resolutions,
    evaluate_shantalla_cookes_corner_and_conlig_physics,
    evaluate_tier1_british_isles_field_device_matrix,
    evaluate_twin_station_cyber_rf_and_apple_silicon_soc,
    verify_email_ingress_and_anti_phishing,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_uog_math_lateralisation_and_mmc_pchip_invariants() -> None:
    flat = [(i, j) for i in range(8) for j in range(i + 1, 8)]
    seg = [(0, 1), (2, 3), (4, 5), (6, 7)]
    r_flat = evaluate_network_lateralisation_and_epidemic_threshold(8, flat)
    r_seg = evaluate_network_lateralisation_and_epidemic_threshold(8, seg)
    assert r_flat["effective_reproduction_r_eff"] > 1.0
    assert r_flat["lateral_spread_dies_out"] is False
    assert r_seg["effective_reproduction_r_eff"] < 1.0
    assert r_seg["lateral_spread_dies_out"] is True
    assert r_seg["max_lateral_blast_radius_fraction"] < r_flat["max_lateral_blast_radius_fraction"]

    q = evaluate_mmc_queue_and_pchip_degradation(
        arrival_rate_per_sec=4.2,
        service_rate_per_worker_per_sec=3.5,
        workers_c=2,
    )
    assert q["queue_stable"] is True
    assert q["utilization_rho"] == 0.6
    assert q["pchip_monotone_preserved"] is True


def test_tier1_titanhq_email_dnssec_doh_and_8_subnation_devices() -> None:
    spoof = verify_email_ingress_and_anti_phishing(
        {
            "sender_domain": "garda-ie.xn--p1ai",
            "return_path_domain": "drop.bad.org",
            "spf_result": "fail",
            "dkim_result": "pass",
            "dkim_algorithm": "rsa-sha256",
            "dkim_key_bits": 1024,
            "dmarc_policy": "none",
            "attachments": ["invoice.pdf.xlsm"],
            "has_hidden_xlsx_sheet": True,
            "embedded_urls": ["tg://login?token=steal"],
        }
    )
    assert spoof["disposition"] == "QUARANTINE_BLOCK"
    assert spoof["allow_intranet_smb_or_ad_pivot"] is False
    assert "IDN_PUNYCODE_OR_NON_ASCII_HOMOGRAPH" in spoof["finding_codes"]
    assert "WEAK_DKIM_RSA_KEY" in spoof["finding_codes"]
    assert "DOUBLE_EXTENSION_PAYLOAD" in spoof["finding_codes"]
    assert "HIDDEN_SPREADSHEET_WORKSHEET_DETECTED" in spoof["finding_codes"]

    clean = verify_email_ingress_and_anti_phishing(
        {
            "sender_domain": "garda.ie",
            "return_path_domain": "mail.garda.ie",
            "spf_result": "pass",
            "dkim_result": "pass",
            "dkim_algorithm": "ed25519-sha256",
            "dkim_key_bits": 256,
            "dmarc_policy": "reject",
            "attachments": ["briefing.pdf"],
        }
    )
    assert clean["disposition"] == "DELIVER_SANDBOXED"
    assert clean["dkim_ed25519_or_rsa2048_verified"] is True

    dns = audit_dnssec_doh_and_covert_exfiltration(
        [
            {
                "qname": "z9x8c7v6b5n4m3l2k1j0h9g8f7d6s5a4p3o2i1u0y.tunnel.bad",
                "qtype": "TXT",
                "transport": "udp53",
                "dnssec_status": "bogus",
            },
            {
                "qname": "www.met.ie",
                "qtype": "A",
                "transport": "doh",
                "doh_resolver_url": "https://dns.ncsc.gov.uk/dns-query",
                "dnssec_status": "secure",
                "rrsig_algorithm": "ed25519",
            },
        ]
    )
    assert dns["risk_level"] == "CRITICAL"
    assert "PLAINTEXT_DNS_DOWNGRADE_DETECTED" in dns["finding_codes"]
    assert "DNSSEC_BOGUS_OR_BROKEN_CHAIN" in dns["finding_codes"]
    assert "HIGH_ENTROPY_DNS_TUNNEL_CANDIDATE" in dns["finding_codes"]
    assert len(dns["bh_fdr_flagged_tunnel_queries"]) >= 1

    matrix = evaluate_tier1_british_isles_field_device_matrix()
    assert matrix["subnation_count"] == 8
    assert matrix["lateralisation_suppressed"] is True


def test_tier2_galway_shantalla_mill_st_vs_bangor_conlig_and_apple_silicon_soc() -> None:
    systems = compare_roi_and_ni_measurement_and_5g_systems()
    assert systems["zero_pii_enforced"] is True
    assert "met_eireann_open_data" in systems["licence_gate_verified_datasets"]
    assert "met_office_datahub" in systems["licence_gate_verified_datasets"]
    assert len(systems["comparison_axes"]) == 5

    phys = evaluate_shantalla_cookes_corner_and_conlig_physics()
    gal = phys["galway_shantalla_cookes_corner_and_mill_street"]
    bng = phys["bangor_a21_conlig_and_bangor_station"]
    assert gal["native_crs_epsg"] == 2157
    assert bng["native_crs_epsg"] == 29903
    assert gal["signal_phasing_mode"] == "ROI_DIRECT_RED_TO_GREEN"
    assert bng["signal_phasing_mode"] == "UK_NI_RED_AMBER_2S"
    assert gal["black_ice_near_runaway_warning"] is True
    assert gal["nilsson_fatal_risk_creep_vs_target"] > 20.0
    assert phys["key_physical_contrasts"]["both_overlap_local_station_5g_macro_cell"] is True

    soc = evaluate_twin_station_cyber_rf_and_apple_silicon_soc()
    assert soc["station_lateralisation_contained"] is True
    assert soc["station_wifi_evil_twin_detected"] is True
    assert soc["titanhq_email_disposition"] == "QUARANTINE_BLOCK"
    assert soc["apple_silicon_single_laptop_soc"]["allow_cloud_egress"] is False
    assert soc["apple_silicon_single_laptop_soc"]["mmc_queue_stable"] is True


def test_tier3_uk_ireland_subsea_4layer_electrical_psn_and_whitepaper_hooks() -> None:
    assert len(FOUR_LAYER_SUBSEA_THREAT_TAXONOMY) == 4
    assert len(PUBLIC_SUBSEA_CABLE_CORRIDORS) >= 9
    assert len(UK_IRELAND_ELECTRICAL_INTERCONNECTORS) >= 6
    assert len(TECH_SOVEREIGN_WHITEPAPER_BOTTLENECK_HOOKS) == 5

    subsea_rows = list(subsea_cable_corridors_resource(use_local_scrapes=True))
    elec_rows = list(uk_ireland_electrical_interconnectors_resource(use_local_scrapes=True))
    gov_rows = list(gov_network_and_geospatial_risk_resource(use_local_scrapes=True))
    hook_rows = list(tech_sovereign_whitepaper_hooks_resource(use_local_scrapes=True))

    assert len(subsea_rows) == len(PUBLIC_SUBSEA_CABLE_CORRIDORS)
    assert len(elec_rows) == len(UK_IRELAND_ELECTRICAL_INTERCONNECTORS)
    assert len(gov_rows) == 3
    assert len(hook_rows) == 5
    assert all(r["entity_scope"] == "H3_HEXAGON" for r in subsea_rows + elec_rows + gov_rows)

    res = evaluate_uk_ireland_tier3_grid_resilience()
    assert res["cross_border_vpn_lateralisation_eliminated"] is True
    assert res["pchip_monotone_preserved"] is True
    assert res["total_interconnector_capacity_mw"] >= 4450


def test_phase2_google_uk_and_apple_uk_cork_whitepaper_bottleneck_resolver() -> None:
    assert len(GOOGLE_APPLE_BRITISH_ISLES_HUBS) == 7
    assert len(FIVE_TIERED_BOTTLENECK_RESOLUTIONS) == 5

    audit = evaluate_google_apple_whitepaper_bottleneck_resolutions()
    assert audit["british_isles_rd_hub_count"] == 7
    assert audit["bottleneck_count"] == 5
    assert audit["aggregate_relative_risk_reduction_pct"] > 85.0
    assert audit["uk_tcn_vs_apple_adp_resolution"]["standing_carrier_or_cloud_backdoor_keys"] == 0
    assert audit["uk_tcn_vs_apple_adp_resolution"]["salt_typhoon_golden_key_eliminated"] is True
    assert audit["allow_cloud_egress"] is False
    assert audit["zero_pii_enforced"] is True
    assert (REPO_ROOT / "sruth" / "cianchosaint" / "docs" / "GOOGLE-UK-APPLE-UK-CORK-WHITEPAPER-BOTTLENECK-STUDY.md").is_file()


def test_ct537_ct511_ct861_svg_schematics_exist_and_link_in_readme() -> None:
    svg_dir = REPO_ROOT / "docs" / "assets" / "schematics" / "cianchosaint"
    readme_text = (REPO_ROOT / "sruth" / "cianchosaint" / "README.md").read_text(encoding="utf-8")
    expected = (
        "01-cianchosaint-3tier-architecture-and-ct861-apple-silicon-soc.svg",
        "02-cianchosaint-uml-class-and-ct511-cni-geospatial-eerd.svg",
        "03-cianchosaint-uml-swimlane-and-state-machine-subsea-lateralisation.svg",
        "04-cianchosaint-uog-mathematics-crypto-security-bridge.svg",
    )
    for name in expected:
        fp = svg_dir / name
        assert fp.is_file(), f"Missing SVG schematic {fp}"
        ET.fromstring(fp.read_text(encoding="utf-8"))
        assert name in readme_text, f"SVG {name} not embedded in sruth/cianchosaint/README.md"
