#!/usr/bin/env python3
"""Generate 4 formal CT537 / CT511 / CT861 & UoG Mathematics SVG schematics for Cianchosaint.

Grounded directly in Cian Mac an Déisigh / Cian Mac Liatháin's University of Galway
Honours Mathematics (`CS402`, `CS4423`, `ST311/312`, `MA378`, `MP491/307`), Higher Diploma
in Software Design & Development (`CT537`, `CT511`, `CT861`), and 2022 TitanHQ Email/DNSSEC/DoH
security engineering lineage.

Outputs 4 deterministic, zero-external-dependency SVGs under `docs/assets/schematics/cianchosaint/`:
  1. `01-cianchosaint-3tier-architecture-and-ct861-apple-silicon-soc.svg`
  2. `02-cianchosaint-uml-class-and-ct511-cni-geospatial-eerd.svg`
  3. `03-cianchosaint-uml-swimlane-and-state-machine-subsea-lateralisation.svg`
  4. `04-cianchosaint-uog-mathematics-crypto-security-bridge.svg`
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "docs" / "assets" / "schematics" / "cianchosaint"

FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"


def _hdr(w: int, h: int, title: str, subtitle: str, badge: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(title)}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#071921"/>
      <stop offset="55%" stop-color="#0b2530"/>
      <stop offset="100%" stop-color="#112f3b"/>
    </linearGradient>
    <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#0f766e"/>
      <stop offset="50%" stop-color="#14b8a6"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
    <marker id="arrT" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2dd4bf"/>
    </marker>
    <marker id="arrG" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#f59e0b"/>
    </marker>
    <marker id="arrB" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/>
    </marker>
  </defs>
  <rect width="{w}" height="{h}" rx="16" fill="url(#bg)" stroke="#1e4e5f" stroke-width="2"/>
  <rect x="24" y="16" width="{w - 48}" height="4" rx="2" fill="url(#bar)"/>
  <text x="32" y="46" fill="#f8fafc" font-family="{FONT}" font-size="18.5" font-weight="800">{escape(title)}</text>
  <text x="32" y="66" fill="#94a3b8" font-family="{FONT}" font-size="12">{escape(subtitle)}</text>
  <rect x="{w - 274}" y="28" width="246" height="24" rx="6" fill="#162e39" stroke="#f59e0b" stroke-width="1.2"/>
  <text x="{w - 151}" y="44" text-anchor="middle" fill="#fbbf24" font-family="{MONO}" font-size="10.5" font-weight="700">{escape(badge)}</text>
"""


def _box(
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    lines: list[str],
    *,
    accent: str = "#14b8a6",
    bg: str = "#0d2b36",
    mono_body: bool = False,
) -> str:
    body_font = MONO if mono_body else FONT
    body_size = "10.2" if mono_body else "11"
    parts = [
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{bg}" stroke="{accent}" stroke-width="1.5"/>',
        f'  <rect x="{x}" y="{y}" width="{w}" height="26" rx="9" fill="{accent}" fill-opacity="0.22"/>',
        f'  <text x="{x + 10}" y="{y + 18}" fill="#f8fafc" font-family="{FONT}" font-size="12.2" font-weight="700">{escape(title)}</text>',
    ]
    cy = y + 43
    for ln in lines:
        parts.append(
            f'  <text x="{x + 10}" y="{cy}" fill="#cbd5e1" font-family="{body_font}" font-size="{body_size}">{escape(ln)}</text>'
        )
        cy += 16
    return "\n".join(parts)


def build_01_three_tier_and_ct861_soc() -> str:
    w, h = 1260, 720
    out = [
        _hdr(
            w,
            h,
            "1. Cianchosaint 3-Tier British Isles Cyber Architecture & CT861 Apple Silicon Local AI SOC",
            "Tier 1 Field Device (8 Subnations) -> Tier 2 Twin Stations (Galway Mill St <-> Bangor NI) -> Tier 3 UK-Ireland Subsea/Energy/PSN Grid",
            "CT537 · CT861 · 3-TIER BASTION",
        ),
        f'  <text x="32" y="94" fill="#2dd4bf" font-family="{FONT}" font-size="12" font-weight="800">A. THREE-TIER DEFENSIVE TOPOLOGY (TITANHQ ANTI-LATERALISATION + COARSE-H3 ZERO-PII CNI ATLAS)</text>',
        _box(
            32,
            106,
            378,
            262,
            "Tier 1: Individual Field Device (8 BI Subnations)",
            [
                "Fleets: PSNI Supervised iPhone/iPad + TETRA Airwave;",
                "  Garda Samsung Knox Mobility + iOS; GB ESN Cradlepoint",
                "  + Axon BWV; CDs (IM/JE/GG); Palace Barracks SEP L4.",
                "TitanHQ-Standard Ingress & DNS Guard:",
                "  • SPF + DKIM (Ed25519 / RSA>=2048) + DMARC(p=reject)",
                "  • IDN Punycode (xn--) & homoglyph agency-domain guard",
                "  • DNSSEC (ECDSAP256/Ed25519) + pinned sovereign DoH",
                "  • Shannon entropy + BH-FDR (q=0.05) DNS-tunnel check",
                "Hardware & RF Defences:",
                "  • Apple SEP L4 + Lockdown Mode + USB Restricted Mode",
                "  • SUCI->2G car-boot SMS blaster & Evil-Twin AP triage",
                "  • Zero-pivot sandbox (allow_intranet_smb_pivot=False)",
            ],
            accent="#14b8a6",
        ),
        _box(
            440,
            106,
            382,
            262,
            "Tier 2: Twin Station Perimeters (Galway <-> Bangor)",
            [
                "ROI (Connacht): Mill St Garda Station (EPSG:2157 / H3)",
                "  • Shantalla Rd (-9.2%) -> Cooke's Corner 30 km/h school",
                "  • ComReg SiteViewer (MCC 272, EU 5G Toolbox HRV gap)",
                "  • Met Eireann (met.ie HARMONIE + TII RWIS, CC BY 4.0)",
                "  • GSI 1m LiDAR + ROI_DIRECT_RED_TO_GREEN phasing",
                "NI (Ulster): Bangor Police Station (EPSG:29903 / H3)",
                "  • A21 Bangor Rd Conlig (-4.5%, 60->40 mph) & Craiganlet",
                "  • Ofcom WTR/EMF (MCC 234/235, 2027 0-Huawei Act)",
                "  • UK Met Office DataHub (UKV + DfI TrafficwatchNI, OGL)",
                "  • OSNI 10m DTM + UK_NI_RED_AMBER_2S + North Channel",
                "Micro-Segmentation Proof: R_eff = (beta/gamma)*lambda < 1",
            ],
            accent="#f59e0b",
        ),
        _box(
            852,
            106,
            376,
            262,
            "Tier 3: UK-Ireland Subsea, Energy, PSN & 5G Grid",
            [
                "Subsea Corridors (4-Layer Cyber-Physical Defence):",
                "  • Ulster: Project Kelvin (Portrush) & North Channel",
                "  • Irish Sea: CeltixConnect-1 (Holyhead) & CC-2 (IoM)",
                "  • Atlantic/North Sea: Fastnet, AEC-1, IRIS, Bude, Scot",
                "Electrical Interconnectors (~£1B UK-IE Summit + SEM):",
                "  • Moyle (500MW) · North-South (1500MW) · EWIC (500MW)",
                "  • Greenlink (500MW) · Celtic (700MW) · Doncaster HVDC",
                "Gov VPN & National Risk Evolution:",
                "  • 2011 Cameron PSN -> NCSC Zero-Trust + Hybrid PQC",
                "  • CTA Cross-Border Cyber Vetting / Remote SCIF Model",
                "  • Dublin/Cork 21%+ DC Grid & 5G HRV Percolation Atlas",
            ],
            accent="#38bdf8",
        ),
        '  <line x1="410" y1="236" x2="437" y2="236" stroke="#2dd4bf" stroke-width="2.2" marker-end="url(#arrT)"/>',
        '  <line x1="822" y1="236" x2="849" y2="236" stroke="#f59e0b" stroke-width="2.2" marker-end="url(#arrG)"/>',
        f'  <text x="32" y="402" fill="#fbbf24" font-family="{FONT}" font-size="12" font-weight="800">B. CT861 COMPUTER ARCHITECTURE &amp; MEMORY HIERARCHY: SINGLE-LAPTOP APPLE SILICON STATION SOC (:8888)</text>',
        _box(
            32,
            414,
            584,
            274,
            "CT861 6-Tier Memory & Hardware Root of Trust (M4 Max Station Node)",
            [
                "L0 Hardware Root: Apple SEP (sepOS L4 microkernel) + UID TRNG + EMTE tagging",
                "L1/L2 On-Die SRAM + Neural Engine: Constant-time AES-GCM / SHA3 / Ed25519",
                "L3 Unified LPDDR5X (64-128 GB @ 546 GB/s, <45W laptop thermal envelope):",
                "  • unsloth/gemma-4-26B-A4B-it-GGUF  (~15.5 GB 4-bit MoE, 4B active)",
                "  • unsloth/gemma-4-E4B-it-GGUF      (~3.1 GB multimodal RF/vision)",
                "  • google/embeddinggemma-2          (~0.6 GB 768-d Stroom/manual RAG)",
                "  => Total Unified Footprint = 19.2 GB (zero PCIe bottleneck, zero cloud API)",
                "L4 Volatile Secret Plane: Locket v0.4.0 0400 RAM-only tmpfs (<=900s lease)",
                "L5 Durable Local Store: SQLite WAL (5x5x5 NIM + GCHQ Stroom JSONL chain)",
                "L6 Air-Gap Boundary: INTRANET_AIRGAP_MODE=1 survives total WAN/subsea cut",
            ],
            accent="#a78bfa",
            mono_body=True,
        ),
        _box(
            644,
            414,
            584,
            274,
            "MP307 Queueing Headroom & Phase-2 Google UK / Apple UK Hooks",
            [
                "Station Alert Stream (Mill St Garda or Bangor PSNI): lambda = 4.2 alerts/s",
                "Dual Local Gemma 4 Workers (:8888): c = 2, mu = 3.5 alerts/s -> c*mu = 7.0/s",
                "Erlang-C Utilization: rho = lambda/(c*mu) = 0.60 < 1.0 (asymptotically stable)",
                "",
                "Pre-Wired Phase-2 Security Whitepaper Bottleneck Hooks:",
                "  1. BN_01 Subsea SLTE/HNDL -> DeepMind Gemini Titanium / CodeMender + Apple PQ3",
                "  2. BN_02 5G MEC HRV & UK TCN/ADP -> DeepMind CaMeL + Apple PCC / SEP L4",
                "  3. BN_03 Headless Cloud & CTA DV Gap -> Apache-2.0 Gemma 4 + Apple Silicon",
                "",
                "Guardrail: osint_ceiling_enforced=True · assert_h3_only_no_pii() · HITL required",
            ],
            accent="#14b8a6",
            mono_body=True,
        ),
        "</svg>",
    ]
    return "\n".join(out)


def build_02_uml_class_and_ct511_eerd() -> str:
    w, h = 1260, 720
    out = [
        _hdr(
            w,
            h,
            "2. Formal CT537 UML 2.5 Class Hierarchy & CT511 Crow's-Foot Geospatial CNI EERD",
            "Typed Domain Models across TitanHQ Guards, Galway/Bangor Twin Corridors, Subsea 4-Layer Threats & Electrical Interconnectors",
            "CT537 UML · CT511 EERD",
        ),
        f'  <text x="32" y="94" fill="#2dd4bf" font-family="{FONT}" font-size="12" font-weight="800">A. CT537 FORMAL UML 2.5 DOMAIN CLASS DIAGRAM (ZERO CROSS-SRUTH IMPORTS -> PACKAGES/WEB3-CREDENTIALS)</text>',
        _box(
            32,
            106,
            378,
            262,
            "<<module>> TitanHQIngressAndDnsGuard",
            [
                "+ protected_agency_domains: tuple[str, ...]",
                "+ approved_doh_resolvers: tuple[str, ...]",
                "--------------------------------------------",
                "+ verify_email_ingress_and_anti_phishing()",
                "    -> checks SPF, DKIM(Ed25519/RSA2048), DMARC",
                "    -> blocks xn-- Punycode, .xlsm, hidden tabs",
                "    -> sets allow_intranet_smb_or_ad_pivot=False",
                "+ audit_dnssec_doh_and_covert_exfiltration()",
                "    -> blocks plaintext UDP/53 & bogus RRSIG",
                "    -> runs Shannon H + BH-FDR (q=0.05) tunnel test",
                "+ evaluate_tier1_british_isles_field_device_matrix()",
            ],
            accent="#14b8a6",
            mono_body=True,
        ),
        _box(
            440,
            106,
            382,
            262,
            "<<module>> GalwayBangorTwinComparator",
            [
                "+ GALWAY_MILL_STREET_GARDA_PROFILE (EPSG:2157)",
                "+ BANGOR_POLICE_STATION_PROFILE (EPSG:29903)",
                "--------------------------------------------",
                "+ compare_roi_and_ni_measurement_and_5g_systems()",
                "    -> assert_dataset_allowed() quarantine gate",
                "    -> met.ie vs Met Office · ComReg vs Ofcom",
                "+ evaluate_shantalla_cookes_corner_and_conlig_physics()",
                "    -> compute_stopping_distance(-9.2% vs -4.5%)",
                "    -> compute_amber_dilemma_zone(IE vs NI)",
                "+ evaluate_twin_station_cyber_rf_and_apple_silicon_soc()",
                "    -> R_eff < 1 + Erlang-C M/M/c (:8888 Gemma 4)",
            ],
            accent="#f59e0b",
            mono_body=True,
        ),
        _box(
            852,
            106,
            376,
            262,
            "<<dlt.source>> UkIrelandSubseaEnergy5gGrid",
            [
                "+ FOUR_LAYER_SUBSEA_THREAT_TAXONOMY (L1..L4)",
                "+ PUBLIC_SUBSEA_CABLE_CORRIDORS (9 corridors)",
                "+ UK_IRELAND_ELECTRICAL_INTERCONNECTORS (6 links)",
                "--------------------------------------------",
                "+ subsea_cable_corridors_resource()",
                "+ uk_ireland_electrical_interconnectors_resource()",
                "+ gov_network_and_geospatial_risk_resource()",
                "+ tech_sovereign_whitepaper_hooks_resource()",
                "+ evaluate_uk_ireland_tier3_grid_resilience()",
                "    -> assert_british_isles_url_allowlisted()",
                "    -> assert_h3_only_no_pii() + custody_sha256",
            ],
            accent="#38bdf8",
            mono_body=True,
        ),
        f'  <text x="32" y="402" fill="#fbbf24" font-family="{FONT}" font-size="12" font-weight="800">B. CT511 ENHANCED ENTITY-RELATIONSHIP DIAGRAM (CROW&apos;S-FOOT EERD — H3_HEXAGON SPATIAL JOIN KEY)</text>',
        _box(
            32,
            414,
            280,
            274,
            "H3_HEXAGON_CELL (Strong Entity)",
            [
                "PK  h3_res8 : VARCHAR(16)",
                "    h3_res7 : VARCHAR(16)",
                "    h3_res9 : VARCHAR(16)",
                "    jurisdiction : ENUM(8 BI)",
                "    native_crs_epsg : INT",
                "    easting_m / northing_m",
                "-------------------------------",
                "Invariant: ZERO PII columns;",
                "joins Road, 5G, Weather & CNI",
                "across EPSG:2157 & EPSG:29903.",
            ],
            accent="#14b8a6",
            mono_body=True,
        ),
        _box(
            344,
            414,
            284,
            274,
            "STATION_AND_CORRIDOR (1:N)",
            [
                "PK  station_id : VARCHAR",
                "FK  station_h3_res8 -> H3",
                "FK  corridor_h3_res9 -> H3",
                "    downhill_grade_pct : FLOAT",
                "    signal_phasing_mode : ENUM",
                "    mcc : CHAR(3) (272|234|235)",
                "    wet_creep_stopping_m : FLOAT",
                "    nilsson_fatal_ratio : FLOAT",
                "    segmented_r_eff : FLOAT (<1)",
                "    soc_mmc_rho : FLOAT (<1)",
            ],
            accent="#f59e0b",
            mono_body=True,
        ),
        _box(
            660,
            414,
            284,
            274,
            "CNI_GRID_ASSET (Disjoint Subtypes)",
            [
                "PK  asset_id : VARCHAR",
                "FK  h3_res8 -> H3_HEXAGON_CELL",
                "    asset_subtype : {d}",
                "      |- SUBSEA_CABLE (L1..L4)",
                "      |- HVDC_INTERCONNECTOR (MW)",
                "      |- DATACENTRE_CLUSTER (21%)",
                "      |- 5G_MEC_HRV_ZONE (2027)",
                "    source_url : ALLOWLIST_URI",
                "    custody_sha256 : CHAR(64)",
                "    nis2_warning_hours : INT(24)",
            ],
            accent="#38bdf8",
            mono_body=True,
        ),
        _box(
            976,
            414,
            252,
            274,
            "WHITEPAPER_HOOK (Weak Entity)",
            [
                "PK,FK bottleneck_id : VARCHAR",
                "      tier_affected : VARCHAR",
                "      google_uk_hook : TEXT",
                "      apple_uk_cork_hook : TEXT",
                "      codeolas_catalog_ref",
                "---------------------------",
                "Feeds Phase-2 DeepMind UK",
                "& Apple Cork/UK security",
                "whitepaper synthesis.",
            ],
            accent="#a78bfa",
            mono_body=True,
        ),
        '  <line x1="312" y1="550" x2="341" y2="550" stroke="#2dd4bf" stroke-width="2" marker-end="url(#arrT)"/>',
        '  <line x1="628" y1="550" x2="657" y2="550" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrG)"/>',
        '  <line x1="944" y1="550" x2="973" y2="550" stroke="#38bdf8" stroke-width="2" marker-end="url(#arrB)"/>',
        "</svg>",
    ]
    return "\n".join(out)


def build_03_swimlane_and_state_machine() -> str:
    w, h = 1260, 720
    out = [
        _hdr(
            w,
            h,
            "3. Formal CT537 5-Swimlane Incident Response Activity & Orthogonal Air-Gap State Machine",
            "4-Layer Subsea / 5G RF / TitanHQ Email-DNS Attack Detection -> Zero-Pivot Quarantine -> Cork Summit Cross-Border Attestation",
            "CT537 SWIMLANE · STATE MACHINE",
        ),
        f'  <text x="32" y="94" fill="#2dd4bf" font-family="{FONT}" font-size="12" font-weight="800">A. CT537 5-SWIMLANE DEFENSIVE ACTIVITY PIPELINE (FORK / JOIN ACROSS TIERS 1, 2 &amp; 3)</text>',
        _box(
            32,
            106,
            228,
            268,
            "Lane 1: Field Edge (Tier 1)",
            [
                "1. Officer handset / vehicle",
                "   router observes:",
                "   • Phishing / .xlsm email",
                "   • UDP/53 or high-H DNS",
                "   • 5G NR -> 2G SMS blaster",
                "   • Evil-Twin EAP-TLS AP",
                "2. Local SEP + Gemma 4 E2B",
                "   blocks pivot offline.",
            ],
            accent="#14b8a6",
        ),
        _box(
            274,
            106,
            232,
            268,
            "Lane 2: TitanHQ & RF Guard",
            [
                "3. Cryptographic Triage:",
                "   • SPF/DKIM(Ed25519)/DMARC",
                "   • Punycode homoglyph gate",
                "   • DNSSEC RRSIG + DoH pin",
                "   • BH-FDR (q=0.05) tunnel",
                "4. Enforces:",
                "   allow_intranet_pivot=False",
                "   R_eff < 1 enclave lock.",
            ],
            accent="#f59e0b",
        ),
        _box(
            520,
            106,
            236,
            268,
            "Lane 3: Station M4 SOC (:8888)",
            [
                "5. Mill St Garda / Bangor",
                "   Apple Silicon Laptop:",
                "   • Fuses met.ie / Met Office",
                "   • Shantalla / Conlig physics",
                "   • ComReg / Ofcom 5G H3",
                "6. Logs hash-chained GCHQ",
                "   Stroom JSONL + SQLite WAL",
                "   (0 bytes cloud egress).",
            ],
            accent="#a78bfa",
        ),
        _box(
            770,
            106,
            228,
            268,
            "Lane 4: Shamir & PQC Bastion",
            [
                "7. High-impact action gate:",
                "   • Holiday 3-of-4 Shamir",
                "     over GF(2^521-1)",
                "   • 2-Person MDM/5G-MEC",
                "     circuit breaker (>5 hosts)",
                "   • Hybrid X25519+ML-KEM-768",
                "     RFC 8949 CBOR envelope",
                "   • Ed25519 DFOS H3 sign.",
            ],
            accent="#38bdf8",
        ),
        _box(
            1012,
            106,
            216,
            268,
            "Lane 5: UK-IE Joint Response",
            [
                "8. Statutory & Bilateral:",
                "   • auto_submitted = False",
                "   • NIS2 / CAF 24h & 72h",
                "   • Cork Mar 2026 Summit",
                "     Garda <-> PSNI <->",
                "     Palace Barracks / NCSC",
                "     keyed HMAC-SHA256 H3",
                "     PSI & Datasite sync.",
            ],
            accent="#14b8a6",
        ),
        '  <line x1="260" y1="240" x2="271" y2="240" stroke="#2dd4bf" stroke-width="2" marker-end="url(#arrT)"/>',
        '  <line x1="506" y1="240" x2="517" y2="240" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrG)"/>',
        '  <line x1="756" y1="240" x2="767" y2="240" stroke="#38bdf8" stroke-width="2" marker-end="url(#arrB)"/>',
        '  <line x1="998" y1="240" x2="1009" y2="240" stroke="#2dd4bf" stroke-width="2" marker-end="url(#arrT)"/>',
        f'  <text x="32" y="406" fill="#fbbf24" font-family="{FONT}" font-size="12" font-weight="800">B. CT537 ORTHOGONAL BEHAVIORAL STATE MACHINE (SUBSEA / WAN CONNECTIVITY x LATERALISATION CONTAINMENT)</text>',
        _box(
            32,
            418,
            584,
            268,
            "Region 1: Subsea & Transatlantic Control-Plane State",
            [
                "[*] --> CONNECTED_DUAL_PATH",
                "CONNECTED_DUAL_PATH --> DEGRADED_PCHIP_REROUTE :",
                "    when [DFOS L1 loiter OR single cable/HVDC trip]",
                "    / compute MA378 PCHIP capacity & shift CeltixConnect-2 / Kelvin / Greenlink",
                "DEGRADED_PCHIP_REROUTE --> DISCONNECTED_SOVEREIGN_FORTRESS :",
                "    when [Bude + Holyhead cut OR foreign us-east-1 IAM unreachable]",
                "    / engage INTRANET_AIRGAP_MODE=1 + local Gemma 4 (:8888) + Locket RAM tmpfs",
                "DISCONNECTED_SOVEREIGN_FORTRESS --> CONNECTED_DUAL_PATH :",
                "    when [3-of-4 Shamir quorum + Bailo SHA-256 parity verified]",
            ],
            accent="#38bdf8",
            mono_body=True,
        ),
        _box(
            644,
            418,
            584,
            268,
            "Region 2: Station & Endpoint Lateralisation State",
            [
                "[*] --> ENCLAVE_NOMINAL (R_eff = 0.42 < 1.0)",
                "ENCLAVE_NOMINAL --> INGRESS_QUARANTINED :",
                "    when [DMARC/DKIM fail OR xn-- Punycode OR BH-FDR DNS tunnel]",
                "    / sandbox payload; block SMB/AD/PSN lateral bridge",
                "ENCLAVE_NOMINAL --> RF_DOWNGRADE_SHIELDED :",
                "    when [SUCI->2G SMS blaster OR EAP-TLS Evil-Twin detected]",
                "    / lock Per-App WireGuard + Hybrid X25519+ML-KEM-768 tunnel",
                "INGRESS_QUARANTINED --> ATTESTED_STROOM_EVIDENCE :",
                "    when [Human analyst HITL review == True] / emit RFC 8949 CBOR receipt",
            ],
            accent="#f59e0b",
            mono_body=True,
        ),
        "</svg>",
    ]
    return "\n".join(out)


def build_04_uog_math_bridge() -> str:
    w, h = 1260, 720
    out = [
        _hdr(
            w,
            h,
            "4. UoG Honours Mathematics (CS402 · CS4423 · ST311/312 · MA378 · MP491/307) -> 3-Tier Cyber Proofs",
            "How Pure Mathematical & Statistical Verification Hardens Field Devices, Galway/Bangor Stations & UK-Ireland Subsea/Energy CNI",
            "UOG MATHS · 6-PILLAR PROOFS",
        ),
        _box(
            32,
            96,
            382,
            282,
            "1. CS402 Cryptography & Number Theory",
            [
                "Mathematical Primitives:",
                "  • Shamir over Mersenne GF(2^521 - 1):",
                "    f(x) = a_0 + sum_{k=1}^{t-1} a_k x^k mod p",
                "  • Dual-PRF X25519 + ML-KEM-768 & Ed25519 + ML-DSA-65",
                "  • Miller-Rabin (<=4^-16), Shannon H & chi^2 (df=255)",
                "3-Tier Cyber Realisation:",
                "  • Blocks Dec 2026 single-credential test-env theft",
                "    via auto-elevated 3-of-4 holiday quorum (0 bits leak)",
                "  • Protects transatlantic/Irish Sea fibres against",
                "    Harvest-Now-Decrypt-Later & Dual_EC trapdoors",
                "  • Validates Ed25519 DKIM, DNSSEC RRSIG & DFOS alerts",
            ],
            accent="#14b8a6",
        ),
        _box(
            438,
            96,
            384,
            282,
            "2. CS4423 Complex Networks & Graph Percolation",
            [
                "Mathematical Primitives:",
                "  • Adjacency spectral radius lambda_max(A)",
                "  • Power-iteration eigenvector centrality Av = lambda v",
                "  • BFS connected-component blast-radius fraction",
                "3-Tier Cyber Realisation:",
                "  • Replaces flat Cameron-era PSN VPNs & flat station",
                "    VLANs (blast radius = 100%) with isolated brokered",
                "    Zero-Trust micro-enclaves (blast radius <= 11%)",
                "  • Quantifies cross-border 5G HRV percolation across",
                "    Irish Sea links & stratifies Art. 8 ECHR inner rings",
            ],
            accent="#38bdf8",
        ),
        _box(
            846,
            96,
            382,
            282,
            "3. ST311 / ST312 Applied Statistics & BH-FDR",
            [
                "Mathematical Primitives:",
                "  • Welch two-sample t & Mann-Whitney U timing tests",
                "  • One-Way ANOVA F-test across query entropy groups",
                "  • Benjamini-Hochberg FDR: p_(k) <= (k/m) * q (q=0.05)",
                "3-Tier Cyber Realisation:",
                "  • Catches covert DNS-tunneling exfiltration & GTIG",
                "    API model-distillation without false-alarm fatigue",
                "  • Verifies constant-time cryptographic comparisons",
                "    against remote timing side-channels on field gear",
            ],
            accent="#f59e0b",
        ),
        _box(
            32,
            404,
            382,
            282,
            "4. MA378 Numerical Analysis (Anailis Uimhriuil)",
            [
                "Mathematical Primitives:",
                "  • Fritsch-Carlson Monotone PCHIP interpolation",
                "  • Chebyshev nodes & quadratic Newton-Raphson",
                "  • 4-bit GGUF quantization conditioning bounds",
                "3-Tier Cyber Realisation:",
                "  • Models UK-Ireland subsea (Bude/Holyhead/Kelvin) &",
                "    HVDC interconnector (EWIC/Moyle/Greenlink/Celtic)",
                "    multi-cut capacity degradation monotonically with",
                "    zero Runge cubic-spline overshoot",
                "  • Bounds local Gemma 4 4-bit MoE numerical drift",
            ],
            accent="#a78bfa",
        ),
        _box(
            438,
            404,
            384,
            282,
            "5. MP491 Nonlinear ODEs & MP307 Queueing",
            [
                "Mathematical Primitives:",
                "  • Lateralisation Jacobian threshold:",
                "    R_eff = (beta / gamma) * lambda_max(A) < 1",
                "  • Erlang-C M/M/c utilization rho = lambda / (c * mu)",
                "3-Tier Cyber Realisation:",
                "  • Proves HSE-Conti / Stryker-Intune lateral worms",
                "    decay exponentially inside segmented stations",
                "  • Proves 1 Apple Silicon M4 Max laptop (c=2, rho=0.60)",
                "    triages Mill St Garda & Bangor station RF/DNS/Stroom",
                "    streams in <380 ms mean latency with 0 cloud egress",
            ],
            accent="#14b8a6",
        ),
        _box(
            846,
            404,
            382,
            282,
            "6. Deterministic SI Road-Harm Kinematics",
            [
                "Physical Equations (road_physics.py):",
                "  • d_stop = v*(t_r + t_lag) + v^2 / (2g*(mu*cos + sin))",
                "  • Nilsson fatal risk = (v / v_target)^4",
                "  • 44t HGV vs 1.4t car KE & 3.0s amber dilemma zone",
                "Galway (Shantalla) <-> Bangor (A21 Conlig) Twin Proof:",
                "  • Shantalla (-9.2% -> 30 km/h Cooke's Corner school):",
                "    65 km/h wet creep -> 22.0x Nilsson fatal risk &",
                "    near-runaway gravity on black ice (mu=0.12)",
                "  • A21 Conlig (-4.5%, 60->40 mph): harmonized across",
                "    met.ie/GSI/ComReg vs Met Office/OSNI/Ofcom in H3",
            ],
            accent="#f59e0b",
        ),
        "</svg>",
    ]
    return "\n".join(out)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    builders = {
        "01-cianchosaint-3tier-architecture-and-ct861-apple-silicon-soc.svg": build_01_three_tier_and_ct861_soc,
        "02-cianchosaint-uml-class-and-ct511-cni-geospatial-eerd.svg": build_02_uml_class_and_ct511_eerd,
        "03-cianchosaint-uml-swimlane-and-state-machine-subsea-lateralisation.svg": build_03_swimlane_and_state_machine,
        "04-cianchosaint-uog-mathematics-crypto-security-bridge.svg": build_04_uog_math_bridge,
    }
    for filename, fn in builders.items():
        svg_text = fn()
        # Deterministic XML well-formedness gate
        ET.fromstring(svg_text)
        target = OUT_DIR / filename
        target.write_text(svg_text, encoding="utf-8")
        print(f"Wrote {target.relative_to(REPO_ROOT)} ({len(svg_text)} bytes)")


if __name__ == "__main__":
    main()
