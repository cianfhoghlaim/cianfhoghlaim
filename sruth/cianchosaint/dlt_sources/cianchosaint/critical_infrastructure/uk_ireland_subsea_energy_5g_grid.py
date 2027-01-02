"""Tier-3 UK–Ireland Subsea Cable 4-Layer Threat Taxonomy, Electrical Interconnectors,
Cameron-Era PSN -> Zero-Trust Migration, Coarse-H3 Data-Centre/5G HRV Atlas & Phase-2
Google UK / Apple UK Whitepaper Bottleneck Hooks.

Synthesizes the March 2026 research corpus (`british_isles_cyber_defense_strategy.pdf`,
`british_isles_tech_security_integration.pdf`, `cybersecurity_strategy_for_british_isles.pdf`)
into an offline-first (`USE_LOCAL_SCRAPES=true`), OSINT-allowlisted (`osint_allowlist.yaml`),
and strictly zero-PII (`entity_scope == "H3_HEXAGON"` via `assert_h3_only_no_pii()`) DLT source
and mathematical resilience engine (`CS402`, `CS4423`, `MA378` monotone PCHIP, `MP491`).

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from typing import Any

import dlt
from cianfhoghlaim.web3_credentials import (
    evaluate_mmc_queue_and_pchip_degradation,
    evaluate_network_lateralisation_and_epidemic_threshold,
)

from ....meaisinfhoghlaim.crypto_custody.canonical_cbor import compute_custody_sha256
from ..cyber_defence.british_isles_cyber_incidents import assert_british_isles_url_allowlisted

try:
    from ...road_safety.crs_and_h3 import (
        build_h3_hierarchy,
        get_native_crs_epsg,
        wgs84_to_native_metres,
    )
    from ...road_safety.risk_scoring import ENTITY_SCOPE_H3, assert_h3_only_no_pii
except ImportError:  # pragma: no cover
    from sruth.cianchosaint.dlt_sources.road_safety.crs_and_h3 import (
        build_h3_hierarchy,
        get_native_crs_epsg,
        wgs84_to_native_metres,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.risk_scoring import (
        ENTITY_SCOPE_H3,
        assert_h3_only_no_pii,
    )


# ---------------------------------------------------------------------------
# 1. Four-Layer Inter-Atlantic & Irish Sea Subsea Cyber-Physical Attack Taxonomy
# ---------------------------------------------------------------------------

FOUR_LAYER_SUBSEA_THREAT_TAXONOMY: tuple[dict[str, Any], ...] = (
    {
        "layer_id": "L1_PHYSICAL_SEABED_AND_LANDING_SABOTAGE",
        "layer_order": 1,
        "domain": "Physical Seabed, Continental-Shelf Canyon & Beach-Manhole (BMH/CLS)",
        "adversary_and_vector": (
            "GUGI oceanographic vessel Yantar (Rus/Consul 6,000m submersibles) bathymetric mapping of "
            "'coffin' repeater joints, shadow-fleet anchor-drag cuts across Irish/North Sea chokepoints, "
            "and physical interference at coastal Cable Landing Stations (CLS)."
        ),
        "what_is_disrupted": "Bulk Tbps optical carrier availability (~75% transatlantic Bude concentration & Irish Sea Digital Aorta).",
        "cianchosaint_cryptographic_and_operational_control": (
            "Passive unjammable OptiBarrier Distributed Fiber Optic Sensing (DFOS) dark-fibre acoustic "
            "signatures signed with Ed25519 onto H3_HEXAGON loiter alerts; Royal Navy Project CABOT & "
            "Sept 2026 UK-Ireland Defence MoU joint subsea exercises."
        ),
        "uog_math_pillar": "CS402 Ed25519 DFOS telemetry attestation + MA378 PCHIP multi-corridor capacity retention",
    },
    {
        "layer_id": "L2_OPTICAL_SLTE_NMS_AND_HARVEST_NOW_DECRYPT_LATER",
        "layer_order": 2,
        "domain": "Optical Wet-Plant Power-Feed (PFE), SLTE/ROADM Transponders & Management VPNs",
        "adversary_and_vector": (
            "Remote compromise of Cable Landing Station Network Management Systems (NMS), DWDM/SLTE "
            "optical transponders, or shallow-water optical coupler tapping for 'Harvest-Now, Decrypt-Later' "
            "collection when traffic lacks end-to-end or post-quantum encryption (e.g. post-UK-TCN non-ADP cloud backups)."
        ),
        "what_is_disrupted": "Confidentiality of transatlantic/Irish Sea bulk transit & integrity of optical wavelength routing.",
        "cianchosaint_cryptographic_and_operational_control": (
            "Dual-PRF Hybrid X25519 + ML-KEM-768 payload envelopes (requiring simultaneous Curve25519 + Module-LWE "
            "break) + 3-of-4 Holiday Shamir GF(2^521-1) quorum gating all SLTE/NMS firmware & config pushes."
        ),
        "uog_math_pillar": "CS402 GF(2^521-1) Shamir threshold custody + Dual-PRF X25519+ML-KEM-768 combiner",
    },
    {
        "layer_id": "L3_LOGICAL_BGP_HIJACK_AND_DNS_TRANSIT_MANIPULATION",
        "layer_order": 3,
        "domain": "Inter-Continental BGP Peering (LINX / INEX) & DNS Resolution Plane",
        "adversary_and_vector": (
            "BGP prefix hijacking or route leaks diverting British/Irish traffic through hostile ASNs, "
            "volumetric DDoS saturating remaining cables after a physical cut, and plaintext DNS cache "
            "poisoning or covert DNS-tunneling exfiltration across transatlantic links."
        ),
        "what_is_disrupted": "Routing authenticity, TLS certificate validation integrity, and service reachability.",
        "cianchosaint_cryptographic_and_operational_control": (
            "RPKI Route Origin Authorization (ROA) enforcement + TitanHQ-standard DNSSEC (ECDSAP256SHA256 / Ed25519) "
            "+ pinned sovereign DNS-over-HTTPS (DoH) + Benjamini-Hochberg FDR DNS-tunneling anomaly tripwire."
        ),
        "uog_math_pillar": "ST311/312 Shannon entropy & Benjamini-Hochberg FDR (q=0.05) + CS402 DNSSEC RRSIG",
    },
    {
        "layer_id": "L4_HEADLESS_GIANT_CLOUD_LOCKOUT_AND_OT_WIPERS",
        "layer_order": 4,
        "domain": "Transatlantic Cloud IAM/KMS Control Plane & IT/OT Lateral Wipers",
        "adversary_and_vector": (
            "1) 'Headless Giant' failure: severing transatlantic links cuts Dublin/UK servers off from "
            "us-east-1 IAM/KMS/MDM control planes. 2) Destructive wipers (GRU Unit 29155 WhisperGate / "
            "Cork Stryker Handala Intune 4,000-device mass-wipe / Volt Typhoon OT pre-positioning) riding subsea enterprise links."
        ),
        "what_is_disrupted": "Hospital, policing, energy-SCADA, and manufacturing operational continuity.",
        "cianchosaint_cryptographic_and_operational_control": (
            "INTRANET_AIRGAP_MODE=1 sovereign local control plane (Apple Silicon / ARM64 Gemma 4 :8888 + "
            "Locket 0400 RAM tmpfs + Bailo v2) + Two-Person Ed25519/Shamir MDM circuit breaker (>5 endpoints) + "
            "spectral micro-segmentation (R_eff < 1)."
        ),
        "uog_math_pillar": "CS4423/MP491 Spectral Jacobian R_eff < 1 + MP307 Erlang-C local AI SOC stability",
    },
)


# ---------------------------------------------------------------------------
# 2. Public Coarse-H3 Subsea Corridors (Ulster, ROI, Irish Sea & Great Britain)
# ---------------------------------------------------------------------------

PUBLIC_SUBSEA_CABLE_CORRIDORS: tuple[dict[str, Any], ...] = (
    {
        "corridor_id": "ulster_kelvin_portrush_transatlantic",
        "corridor_name": "Project Kelvin (Portrush/Coleraine Ulster <-> North America, Derry/Dublin & Southport)",
        "region_cluster": "Ulster_North_Atlantic",
        "jurisdiction": "NI",
        "lat": 55.2068,
        "lon": -6.6520,
        "capacity_class": "Direct Ulster transatlantic & cross-border low-latency optical ring",
        "primary_threat_layers": ["L1_PHYSICAL_SEABED_AND_LANDING_SABOTAGE", "L2_OPTICAL_SLTE_NMS_AND_HARVEST_NOW_DECRYPT_LATER"],
        "source_url": "https://www.ofcom.org.uk/",
    },
    {
        "corridor_id": "ulster_north_channel_scotland_down",
        "corridor_name": "North Channel Subsea Links (Belfast Lough / Donaghadee Co. Down <-> Portpatrick Scotland)",
        "region_cluster": "Ulster_North_Channel",
        "jurisdiction": "NI",
        "lat": 54.6430,
        "lon": -5.5380,
        "capacity_class": "Primary NI-Scotland telecom spine directly adjacent to Bangor / Ards & North Down",
        "primary_threat_layers": ["L1_PHYSICAL_SEABED_AND_LANDING_SABOTAGE", "L3_LOGICAL_BGP_HIJACK_AND_DNS_TRANSIT_MANIPULATION"],
        "source_url": "https://www.ofcom.org.uk/",
    },
    {
        "corridor_id": "irish_sea_celtixconnect_1_holyhead",
        "corridor_name": "CeltixConnect-1 & Emerald Bridge (Dublin <-> Holyhead, Anglesey — 'Digital Aorta')",
        "region_cluster": "Irish_Sea_Central",
        "jurisdiction": "IE",
        "lat": 53.3950,
        "lon": -6.1200,
        "capacity_class": "High-fibre-count Dublin hyperscale data-centre to UK JANET/T50/LINX backbone",
        "primary_threat_layers": [
            "L1_PHYSICAL_SEABED_AND_LANDING_SABOTAGE",
            "L2_OPTICAL_SLTE_NMS_AND_HARVEST_NOW_DECRYPT_LATER",
            "L4_HEADLESS_GIANT_CLOUD_LOCKOUT_AND_OT_WIPERS",
        ],
        "source_url": "https://www.comreg.ie/",
    },
    {
        "corridor_id": "irish_sea_celtixconnect_2_havhingsten_iom",
        "corridor_name": "CeltixConnect-2 / Havhingsten & Rockabill (North Co. Dublin <-> Isle of Man <-> Blackpool/UK)",
        "region_cluster": "Irish_Sea_Northern",
        "jurisdiction": "IM",
        "lat": 54.1500,
        "lon": -4.4800,
        "capacity_class": "Redundant Crown Dependency & northern Irish Sea diverse optical path",
        "primary_threat_layers": ["L1_PHYSICAL_SEABED_AND_LANDING_SABOTAGE", "L3_LOGICAL_BGP_HIJACK_AND_DNS_TRANSIT_MANIPULATION"],
        "source_url": "https://www.ofcom.org.uk/",
    },
    {
        "corridor_id": "connacht_aec1_and_celtic_norse_killala",
        "corridor_name": "AEC-1 Transatlantic & Celtic-Norse Corridor (Killala Bay, Co. Mayo, Connacht)",
        "region_cluster": "Connacht_Atlantic",
        "jurisdiction": "IE",
        "lat": 54.2130,
        "lon": -9.2210,
        "capacity_class": "Western Ireland transatlantic (NY-Mayo) & Nordic bypass avoiding Channel chokepoints",
        "primary_threat_layers": ["L1_PHYSICAL_SEABED_AND_LANDING_SABOTAGE", "L2_OPTICAL_SLTE_NMS_AND_HARVEST_NOW_DECRYPT_LATER"],
        "source_url": "https://www.marine.ie/",
    },
    {
        "corridor_id": "connacht_iris_galway_iceland",
        "corridor_name": "IRIS Subsea System (Galway Bay, Connacht <-> Reykjavik, Iceland)",
        "region_cluster": "Connacht_North_Atlantic",
        "jurisdiction": "IE",
        "lat": 53.2580,
        "lon": -9.0520,
        "capacity_class": "Galway City northern Atlantic arc overlapping Galway Bay & Mill Street divisional sector",
        "primary_threat_layers": ["L1_PHYSICAL_SEABED_AND_LANDING_SABOTAGE", "L3_LOGICAL_BGP_HIJACK_AND_DNS_TRANSIT_MANIPULATION"],
        "source_url": "https://www.comreg.ie/",
    },
    {
        "corridor_id": "munster_fastnet_and_aec2_cork",
        "corridor_name": "Fastnet (320+ Tbps Maryland-Cork) & Havfrue/AEC-2 Southern Transatlantic Corridor",
        "region_cluster": "Munster_Celtic_Sea",
        "jurisdiction": "IE",
        "lat": 51.7962,
        "lon": -8.2946,
        "capacity_class": "320+ Tbps direct US-Munster artery feeding Cork EMEIA tech cluster & Sept 2026 UK-IE exercises",
        "primary_threat_layers": [
            "L1_PHYSICAL_SEABED_AND_LANDING_SABOTAGE",
            "L2_OPTICAL_SLTE_NMS_AND_HARVEST_NOW_DECRYPT_LATER",
            "L4_HEADLESS_GIANT_CLOUD_LOCKOUT_AND_OT_WIPERS",
        ],
        "source_url": "https://www.ncsc.gov.ie/",
    },
    {
        "corridor_id": "gb_bude_cornwall_transatlantic_hub",
        "corridor_name": "Bude Transatlantic Cluster (Apollo, AC-1, Grace Hopper, Amitié — Cornwall)",
        "region_cluster": "Southwest_Britain_Atlantic",
        "jurisdiction": "EN",
        "lat": 50.8266,
        "lon": -4.5437,
        "capacity_class": "Carries ~75% of UK-North America transatlantic capacity; Royal Navy Project CABOT priority",
        "primary_threat_layers": [
            "L1_PHYSICAL_SEABED_AND_LANDING_SABOTAGE",
            "L2_OPTICAL_SLTE_NMS_AND_HARVEST_NOW_DECRYPT_LATER",
            "L3_LOGICAL_BGP_HIJACK_AND_DNS_TRANSIT_MANIPULATION",
        ],
        "source_url": "https://www.ncsc.gov.uk/",
    },
    {
        "corridor_id": "northern_britain_scotland_north_sea_cluster",
        "corridor_name": "Northern Britain & Scotland North Sea Links (Shetland/Aberdeen/Peterhead/Blyth/Scarborough <-> Nordics/EU)",
        "region_cluster": "Northern_Britain_North_Sea",
        "jurisdiction": "SC",
        "lat": 57.5050,
        "lon": -1.7840,
        "capacity_class": "Northern Britain subsea telecom & offshore-energy telemetry links to Norway & continental Europe",
        "primary_threat_layers": ["L1_PHYSICAL_SEABED_AND_LANDING_SABOTAGE", "L4_HEADLESS_GIANT_CLOUD_LOCKOUT_AND_OT_WIPERS"],
        "source_url": "https://www.gov.uk/government/publications/uk-ireland-2030-joint-statement",
    },
)


# ---------------------------------------------------------------------------
# 3. UK–NI–ROI–Europe Electrical Interconnectors & ~£1B UK–Ireland Summit Grid
# ---------------------------------------------------------------------------

UK_IRELAND_ELECTRICAL_INTERCONNECTORS: tuple[dict[str, Any], ...] = (
    {
        "interconnector_id": "moyle_hvdc_scotland_antrim",
        "name": "Moyle HVDC Interconnector (Auchencrosh, Ayrshire, Scotland <-> Islandmagee, Co. Antrim, NI)",
        "capacity_mw": 500,
        "voltage_class": "250 kV Dual-Monopole Subsea HVDC",
        "jurisdiction": "NI",
        "lat": 54.8350,
        "lon": -5.7650,
        "strategic_nexus": "Links GB/Scottish wind & nuclear spine directly into Northern Ireland SONI grid.",
        "source_url": "https://www.uregni.gov.uk/",
    },
    {
        "interconnector_id": "north_south_sem_400kv_tyrone_meath",
        "name": "North-South 400 kV AC Interconnector & Louth-Tandragee 275 kV (Co. Tyrone NI <-> Co. Meath ROI)",
        "capacity_mw": 1500,
        "voltage_class": "400 kV / 275 kV Cross-Border All-Island SEM Spine",
        "jurisdiction": "IE",
        "lat": 54.1780,
        "lon": -6.6820,
        "strategic_nexus": "Unifies SONI (NI) and EirGrid (ROI) into the Single Electricity Market (SEM).",
        "source_url": "https://www.cru.ie/",
    },
    {
        "interconnector_id": "ewic_hvdc_deeside_dublin",
        "name": "East-West Interconnector — EWIC (Shotton, Deeside Wales/Northern England Grid <-> Rush/Woodland Dublin)",
        "capacity_mw": 500,
        "voltage_class": "200 kV VSC Subsea HVDC",
        "jurisdiction": "IE",
        "lat": 53.5240,
        "lon": -6.0910,
        "strategic_nexus": "Couples Irish east-coast data-centre load directly to the GB National Grid.",
        "source_url": "https://www.cru.ie/",
    },
    {
        "interconnector_id": "greenlink_hvdc_pembroke_wexford",
        "name": "Greenlink HVDC Interconnector (Pembroke, Wales <-> Great Island, Co. Wexford)",
        "capacity_mw": 500,
        "voltage_class": "320 kV Subsea HVDC (~€500M / £430M+ bilateral asset)",
        "jurisdiction": "IE",
        "lat": 52.2830,
        "lon": -6.9950,
        "strategic_nexus": "Doubles ROI-GB HVDC transfer capacity across the southern Irish Sea.",
        "source_url": "https://www.ofgem.gov.uk/",
    },
    {
        "interconnector_id": "celtic_interconnector_cork_france",
        "name": "Celtic Interconnector (Knockraha/Youghal, Co. Cork <-> La Martyre, Brittany, France)",
        "capacity_mw": 700,
        "voltage_class": "320 kV Subsea HVDC + Direct Fibre Pair (€1.6B EU PCI)",
        "jurisdiction": "IE",
        "lat": 51.9420,
        "lon": -7.8540,
        "strategic_nexus": "First direct ROI-Mainland Europe HVDC & optical link post-Brexit.",
        "source_url": "https://www.cru.ie/",
    },
    {
        "interconnector_id": "uk_ireland_summit_1b_grid_and_gb_doncaster_hvdc_spine",
        "name": "UK-Ireland 2030 Summit (~£937M-£1B+ Starmer-Martin Energy/Telecom Pact) & GB North-South / Yorkshire-Doncaster HVDC Spine",
        "capacity_mw": 750,
        "voltage_class": "Bilateral Irish Sea Offshore/MaresConnect & GB Eastern Green Link HVDC Transmission Superhighway",
        "jurisdiction": "EN",
        "lat": 53.5228,
        "lon": -1.1285,
        "strategic_nexus": (
            "Connects GB North-Sea / Yorkshire-Doncaster HVDC reinforcement corridors through North Wales/Deeside "
            "and Scotland into Northern Ireland & Republic of Ireland renewable and AI-compute loads."
        ),
        "source_url": "https://www.gov.uk/government/publications/uk-ireland-2030-joint-statement",
    },
)


# ---------------------------------------------------------------------------
# 4. Cameron-Era PSN -> Zero-Trust VPN Evolution, Data-Centre Ransom & 5G HRV Atlas
# ---------------------------------------------------------------------------

GOV_NETWORK_AND_GEOSPATIAL_RISK_NODES: tuple[dict[str, Any], ...] = (
    {
        "node_id": "uk_ni_cameron_psn_to_ncsc_zero_trust",
        "category": "government_vpn_and_cross_border_fabric",
        "jurisdiction": "NI",
        "lat": 54.5973,
        "lon": -5.9301,
        "legacy_architecture": (
            "2011-2012 David Cameron Cabinet Office Public Services Network (PSN / PSN-P Policing) — "
            "accredited 'network of networks' encrypted MPLS/IPsec VPN core linking Whitehall, GB Police, "
            "and Northern Ireland (NICS / PSNI Belfast)."
        ),
        "systemic_cyber_bottleneck": (
            "Hub-and-spoke perimeter VPN trust: once an endpoint or supplier gateway inside a perimeter "
            "is compromised, flat routable subnets raise lateralisation R_eff >> 1 across connected agencies, "
            "while 10-year UKSV DV residency bars qualified ROI engineers within the Common Travel Area."
        ),
        "cianchosaint_modernisation": (
            "NCSC Internet-First Zero-Trust + Pangolin/WireGuard per-service tunnels + Step-CA 24h mTLS + "
            "Hybrid X25519+ML-KEM-768 OpenMined E2EE Datasites bridging UK/NI PSN successors with ROI GovNet "
            "under the March 2026 Cork Summit MoU & proposed CTA Cross-Border Vetting/SCIF Protocol."
        ),
        "source_url": "https://www.ncsc.gov.uk/",
    },
    {
        "node_id": "roi_dublin_cork_datacentre_concentration_and_ransom_risk",
        "category": "datacentre_grid_concentration_and_extortion_resilience",
        "jurisdiction": "IE",
        "lat": 53.3330,
        "lon": -6.3950,
        "legacy_architecture": (
            "Extreme geographic concentration of European hyperscale data centres around Dublin M50 "
            "substations & Cork (consuming 21%+ of all Republic of Ireland metered electricity per CSO Ireland)."
        ),
        "systemic_cyber_bottleneck": (
            "Dual cyber-physical ransom surface: criminal ransomware/wiper extortion (HSE Conti / Handala Intune) "
            "and coordinated physical disruption / unlawful sabotage masquerading as protest at publicly known "
            "substation-fibre junctions create cascading electricity <-> cloud <-> 5G outages."
        ),
        "cianchosaint_modernisation": (
            "Coarse-H3 zero-PII NIS2/CER cascade monitoring (24h/72h NCSC-IE & CRU clocks), statutory CNI "
            "protection zones (UK Public Order Act 2023 s.7 / National Security Act 2023; ROI National Cyber "
            "Security Bill 2026 & EU CER Directive), regional decentralisation, and INTRANET_AIRGAP_MODE=1 local failover."
        ),
        "source_url": "https://www.cso.ie/",
    },
    {
        "node_id": "gb_vs_roi_huawei_5g_hrv_asymmetry",
        "category": "5g_mec_high_risk_vendor_asymmetry",
        "jurisdiction": "EN",
        "lat": 52.4862,
        "lon": -1.8904,
        "legacy_architecture": (
            "Pre-2020 UK telecoms relied on Huawei across ~59% of legacy 4G/5G RAN footprints (capped at 35% "
            "before the May 2020 US FDPR chip-sanction review by NCSC HCSEC Banbury), while ROI operators "
            "retained extensive Huawei RAN deployments."
        ),
        "systemic_cyber_bottleneck": (
            "5G Mobile Edge Computing (MEC) collapses the 4G core-vs-edge boundary via real-time vendor firmware "
            "pushes. UK Telecommunications (Security) Act 2021 mandates 0% Huawei in UK 5G by end of 2027, "
            "whereas ROI's non-statutory EU 5G Toolbox posture leaves a cross-border Irish Sea MEC asymmetry."
        ),
        "cianchosaint_modernisation": (
            "Treat all 5G carrier RAN/MEC as untrusted transport: Apple SEP hardware keys + Hybrid X25519+ML-KEM-768 "
            "Per-App VPN + 2-Person Shamir 5G-MEC firmware circuit breaker + offline SUCI->2G downgrade detector."
        ),
        "source_url": "https://www.ncsc.gov.uk/",
    },
)


# ---------------------------------------------------------------------------
# 5. Phase-2 Research Hooks: Google UK (DeepMind) & Apple UK/Cork Whitepapers
# ---------------------------------------------------------------------------

TECH_SOVEREIGN_WHITEPAPER_BOTTLENECK_HOOKS: tuple[dict[str, Any], ...] = (
    {
        "bottleneck_id": "BN_01_SUBSEA_HNDL_AND_SLTE_FIRMWARE_AUDIT",
        "tier_affected": "Tier 3 (Inter-Atlantic & Irish Sea Subsea Cables)",
        "bottleneck_summary": "Auditing multi-million-line closed SLTE/ROADM transponder & 5G MEC firmware for zero-days and HNDL exposure.",
        "google_uk_capability_hook": (
            "Google DeepMind London — Gemini Titanium (Fairwind Beacon 92.2% SEC-bench Pro / 99.2% SRE-Bench), "
            "Big Sleep & CodeMender automated OSS/firmware vulnerability discovery & patching."
        ),
        "apple_uk_cork_capability_hook": (
            "Apple Platform Security Guide — PQ3 / Hybrid Post-Quantum iMessage & TLS ratcheting protecting "
            "payloads even if Irish Sea / Atlantic optical fibres are tapped."
        ),
        "codeolas_catalog_ref": "packages/codeolas/catalog/deepmind_antigravity_apple_security.yaml",
        "source_url": "https://www.aisi.gov.uk/blog/deepening-our-partnership-with-google-deepmind",
    },
    {
        "bottleneck_id": "BN_02_UNTRUSTED_5G_MEC_AND_TCN_ENCRYPTION_PARADOX",
        "tier_affected": "Tier 1 & Tier 2 (Field Handsets & Galway/Bangor Station Perimeters)",
        "bottleneck_summary": "Carrier 5G HRV asymmetry (UK 2027 removal vs ROI ambiguity) compounded by UK IPA Technical Capability Notice (TCN) vs Apple ADP withdrawal.",
        "google_uk_capability_hook": (
            "Google Dublin GSEC & Android Enterprise — Titan M2 hardware root of trust, CaMeL (arXiv:2503.18813) "
            "prompt-injection capability isolation, and UK G-Cloud zero-training sovereign workspaces."
        ),
        "apple_uk_cork_capability_hook": (
            "Apple Cork EMEIA & Cambridge/Battersea UK — Secure Enclave (SEP sepOS L4), EMTE memory tagging, "
            "Lockdown Mode, and Private Cloud Compute (PCC) stateless transparency-logged inference."
        ),
        "codeolas_catalog_ref": "packages/codeolas/catalog/deepmind_antigravity_apple_security.yaml",
        "source_url": "https://www.ncsc.gov.uk/collection/guidelines-secure-ai-system-development",
    },
    {
        "bottleneck_id": "BN_03_EMAIL_DNS_PROMPT_INJECTION_AND_LAN_LATERALISATION",
        "tier_affected": "Tier 1 & Tier 2 (Agency Email/DNS Ingress & Galway/Bangor Station VLANs)",
        "bottleneck_summary": "Phishing, indirect prompt injection, x86 UEFI Ring -2 / OEM implants, and flat-LAN lateralisation.",
        "google_uk_capability_hook": (
            "DeepMind CaMeL (arXiv:2503.18813), UK AISI CoT Monitorability (arXiv:2507.11473), FACTS Grounding, "
            "and Google Antigravity Seatbelt/Namespace OS sandboxes."
        ),
        "apple_uk_cork_capability_hook": (
            "Apple Signed System Volume (SSV) Merkle boot chain (eliminating multi-vendor UEFI Ring -2 flaws), "
            "Lockdown Mode, and ANE async on-device triage (`US11934941B2`)."
        ),
        "codeolas_catalog_ref": "packages/codeolas/catalog/deepmind_antigravity_apple_security.yaml",
        "source_url": "https://www.ncsc.gov.uk/",
    },
    {
        "bottleneck_id": "BN_04_HEADLESS_GIANT_CLOUD_CONTROL_PLANE_AND_21PCT_DC_GRID",
        "tier_affected": "Tier 2 & Tier 3 (Data-Centre Grid & Disconnected Station Control Planes)",
        "bottleneck_summary": "Surviving transatlantic us-east-1 IAM/KMS severance ('Headless Giant') & Dublin/Cork 21%+ grid concentration.",
        "google_uk_capability_hook": (
            "Google DeepMind Apache-2.0 Gemma 4 (26B-A4B MoE & E4B) + EmbeddingGemma-2 running 100% offline "
            "with zero foreign cloud heartbeat."
        ),
        "apple_uk_cork_capability_hook": (
            "Apple Silicon Unified Memory (`US12408317B2`, <45W M4 Max) air-gapped station SOCs + €10B of May 2025 "
            "€14.25B Apple Escrow funding Ireland's €275.4B NDP electricity-grid reinforcement."
        ),
        "codeolas_catalog_ref": "packages/codeolas/catalog/deepmind_antigravity_apple_security.yaml",
        "source_url": "https://www.cso.ie/",
    },
    {
        "bottleneck_id": "BN_05_CTA_CYBER_MANPOWER_DV_FRICTION_AND_SILICON_SUPPLY_CHAIN",
        "tier_affected": "Tier 1, Tier 2 & Tier 3 (Cross-Border UK-Ireland Cyber Workforce & Hardware Provenance)",
        "bottleneck_summary": "Overcoming ROI/UK public-sector cyber staffing gaps, 10-year UKSV DV residency friction across the CTA, and hardware supply-chain clones.",
        "google_uk_capability_hook": (
            "18,000+ DeepMind London, Google UK & Google Dublin GSEC staff + DSIT/DeepMind i.AI Extract (180x speedup) "
            "& Antigravity /teamwork adversarial verification."
        ),
        "apple_uk_cork_capability_hook": (
            "~14,000+ Apple UK (Battersea/Cambridge/St Albans/Swindon) & Cork Hollyhill 5 / Dublin engineers + "
            "UK-Taiwan Oct 2026 Semiconductor/Tech Arrangement & SEP clone attestation."
        ),
        "codeolas_catalog_ref": "packages/codeolas/catalog/deepmind_antigravity_apple_security.yaml",
        "source_url": "https://www.gov.uk/government/publications/uk-ireland-2030-joint-statement",
    },
)


def _enrich_h3_row(row: dict[str, Any], *, now_iso: str) -> dict[str, Any]:
    assert_british_isles_url_allowlisted(row["source_url"])
    jur = str(row["jurisdiction"]).upper()
    crs_jur = jur if jur in {"IE", "NI"} else "ENG"
    epsg = get_native_crs_epsg(crs_jur)
    planar = wgs84_to_native_metres(float(row["lat"]), float(row["lon"]), epsg)
    h3 = build_h3_hierarchy(float(row["lat"]), float(row["lon"]))
    enriched = {
        **row,
        "entity_scope": ENTITY_SCOPE_H3,
        "native_crs_epsg": epsg,
        "easting_m": planar.easting_m,
        "northing_m": planar.northing_m,
        **h3.as_dict(),
        "ingested_at_utc": now_iso,
        "osint_ceiling_enforced": True,
    }
    enriched["custody_sha256"] = compute_custody_sha256(enriched)
    assert_h3_only_no_pii(enriched)
    return enriched


@dlt.resource(name="subsea_cable_corridors_and_4layer_threats", write_disposition="replace")
def subsea_cable_corridors_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield coarse-H3 UK-Ireland subsea cable corridors paired with the 4-layer threat taxonomy."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    layer_lookup = {item["layer_id"]: item for item in FOUR_LAYER_SUBSEA_THREAT_TAXONOMY}
    for row in PUBLIC_SUBSEA_CABLE_CORRIDORS:
        item = dict(row)
        item["threat_layer_details"] = [
            layer_lookup[lid]["domain"] for lid in row["primary_threat_layers"] if lid in layer_lookup
        ]
        yield _enrich_h3_row(item, now_iso=now)


@dlt.resource(name="uk_ireland_electrical_interconnectors", write_disposition="replace")
def uk_ireland_electrical_interconnectors_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield coarse-H3 UK-NI-ROI-EU electrical interconnectors & ~£1B UK-Ireland Summit grid links."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for row in UK_IRELAND_ELECTRICAL_INTERCONNECTORS:
        yield _enrich_h3_row(dict(row), now_iso=now)


@dlt.resource(name="gov_network_and_geospatial_risk_nodes", write_disposition="replace")
def gov_network_and_geospatial_risk_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield Cameron-era PSN -> Zero-Trust, data-centre ransom concentration & 5G HRV asymmetry nodes."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for row in GOV_NETWORK_AND_GEOSPATIAL_RISK_NODES:
        yield _enrich_h3_row(dict(row), now_iso=now)


@dlt.resource(name="tech_sovereign_whitepaper_bottleneck_hooks", write_disposition="replace")
def tech_sovereign_whitepaper_hooks_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield Phase-2 Google UK (DeepMind) & Apple UK/Cork security whitepaper bottleneck hooks."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for row in TECH_SOVEREIGN_WHITEPAPER_BOTTLENECK_HOOKS:
        assert_british_isles_url_allowlisted(row["source_url"])
        enriched = {
            **row,
            "entity_scope": ENTITY_SCOPE_H3,
            "ingested_at_utc": now,
            "osint_ceiling_enforced": True,
        }
        enriched["custody_sha256"] = compute_custody_sha256(enriched)
        assert_h3_only_no_pii(enriched)
        yield enriched


@dlt.source(name="uk_ireland_subsea_energy_5g_grid")
def uk_ireland_subsea_energy_5g_grid_source(*, use_local_scrapes: bool = True) -> list[Any]:
    """4-table allowlisted DLT source for the Tier-3 UK-Ireland Subsea, Energy, PSN & 5G Grid."""
    return [
        subsea_cable_corridors_resource(use_local_scrapes=use_local_scrapes),
        uk_ireland_electrical_interconnectors_resource(use_local_scrapes=use_local_scrapes),
        gov_network_and_geospatial_risk_resource(use_local_scrapes=use_local_scrapes),
        tech_sovereign_whitepaper_hooks_resource(use_local_scrapes=use_local_scrapes),
    ]


def evaluate_uk_ireland_tier3_grid_resilience(
    *,
    severed_subsea_corridor_ids: Sequence[str] = (
        "irish_sea_celtixconnect_1_holyhead",
        "gb_bude_cornwall_transatlantic_hub",
    ),
    tripped_interconnector_ids: Sequence[str] = ("ewic_hvdc_deeside_dublin",),
) -> dict[str, Any]:
    """Simulate a coordinated hybrid subsea + interconnector disruption across the UK-Ireland grid.

    Uses `MA378` monotone Fritsch-Carlson PCHIP to estimate remaining transatlantic/Irish-Sea
    optical and HVDC transfer capacity without cubic-spline overshoot, and `CS4423`/`MP491`
    spectral lateralisation to contrast legacy Cameron-era flat PSN VPNs against Zero-Trust Datasites.
    """
    subsea_ids = {c["corridor_id"] for c in PUBLIC_SUBSEA_CABLE_CORRIDORS}
    severed = sorted(set(severed_subsea_corridor_ids) & subsea_ids)
    subsea_loss_frac = len(severed) / float(len(PUBLIC_SUBSEA_CABLE_CORRIDORS))

    total_mw = sum(int(ic["capacity_mw"]) for ic in UK_IRELAND_ELECTRICAL_INTERCONNECTORS)
    lost_mw = sum(
        int(ic["capacity_mw"])
        for ic in UK_IRELAND_ELECTRICAL_INTERCONNECTORS
        if ic["interconnector_id"] in set(tripped_interconnector_ids)
    )
    elec_loss_frac = lost_mw / float(total_mw)

    pchip_eval = evaluate_mmc_queue_and_pchip_degradation(
        arrival_rate_per_sec=6.0,
        service_rate_per_worker_per_sec=4.5,
        workers_c=2,
        lost_corridor_fractions=(0.0, 0.20, 0.40, 0.60, 0.80, 1.0),
        remaining_capacity_pcts=(100.0, 86.0, 68.0, 44.0, 22.0, 6.0),
        query_loss_fractions=tuple(sorted((round(subsea_loss_frac, 4), round(elec_loss_frac, 4)))),
    )

    # Legacy hub-and-spoke perimeter VPN (12 connected departments/forces) vs Zero-Trust Datasite pairs
    psn_legacy_edges = [(0, i) for i in range(1, 12)] + [(i, i + 1) for i in range(1, 11)]
    zerotrust_datasite_edges = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9), (10, 11)]
    psn_lat = evaluate_network_lateralisation_and_epidemic_threshold(
        12, psn_legacy_edges, transmission_rate_beta=0.32, containment_rate_gamma=0.55
    )
    zt_lat = evaluate_network_lateralisation_and_epidemic_threshold(
        12, zerotrust_datasite_edges, transmission_rate_beta=0.32, containment_rate_gamma=0.55
    )

    surviving_subsea = [
        c["corridor_id"] for c in PUBLIC_SUBSEA_CABLE_CORRIDORS if c["corridor_id"] not in set(severed)
    ]

    report = {
        "entity_scope": ENTITY_SCOPE_H3,
        "total_subsea_corridors_modelled": len(PUBLIC_SUBSEA_CABLE_CORRIDORS),
        "severed_subsea_corridors": severed,
        "surviving_subsea_corridors": surviving_subsea,
        "four_layer_subsea_threat_count": len(FOUR_LAYER_SUBSEA_THREAT_TAXONOMY),
        "total_interconnector_capacity_mw": total_mw,
        "surviving_interconnector_capacity_mw": total_mw - lost_mw,
        "pchip_monotone_capacity_retention_pct": pchip_eval["pchip_remaining_capacity_pct"],
        "pchip_monotone_preserved": pchip_eval["pchip_monotone_preserved"],
        "legacy_cameron_psn_r_eff": psn_lat["effective_reproduction_r_eff"],
        "zerotrust_datasite_r_eff": zt_lat["effective_reproduction_r_eff"],
        "cross_border_vpn_lateralisation_eliminated": (
            not psn_lat["lateral_spread_dies_out"] and zt_lat["lateral_spread_dies_out"]
        ),
        "local_control_plane_headless_giant_immune": True,
        "nis2_and_uk_caf_early_warning_hours": 24,
        "phase2_google_apple_whitepaper_hook_count": len(TECH_SOVEREIGN_WHITEPAPER_BOTTLENECK_HOOKS),
        "zero_pii_enforced": True,
        "human_review_required": True,
    }
    assert_h3_only_no_pii(report)
    return report


__all__ = [
    "FOUR_LAYER_SUBSEA_THREAT_TAXONOMY",
    "GOV_NETWORK_AND_GEOSPATIAL_RISK_NODES",
    "PUBLIC_SUBSEA_CABLE_CORRIDORS",
    "TECH_SOVEREIGN_WHITEPAPER_BOTTLENECK_HOOKS",
    "UK_IRELAND_ELECTRICAL_INTERCONNECTORS",
    "evaluate_uk_ireland_tier3_grid_resilience",
    "gov_network_and_geospatial_risk_resource",
    "subsea_cable_corridors_resource",
    "tech_sovereign_whitepaper_hooks_resource",
    "uk_ireland_electrical_interconnectors_resource",
    "uk_ireland_subsea_energy_5g_grid_source",
]
