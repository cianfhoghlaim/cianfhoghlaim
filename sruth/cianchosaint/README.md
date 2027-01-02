# `sruth/cianchosaint/` — British Isles Cyber Defence, Policing Forensics & Neutral Multi-Source OSINT

> **Wordplay:** *Cianchosaint* = Irish *cian* (distant/enduring) + *chosaint* (defence/protection).
> Strictly isolated bounded vertical (`sruth/cianchosaint/`, zero cross-`sruth` imports) providing fail-closed public OSINT, non-partisan electoral & multi-channel discourse analytics, and air-gapped (`INTRANET_AIRGAP_MODE=1`) roads-policing, CNI, and cryptographic-bastion workflows for British & Irish public bodies under [`LICENSE.md`](../../LICENSE.md) (`BUSL-1.1`).

![Cianchosaint and Ciandlithe Dual-Zone OSINT Ceiling and Air-Gap Split](../../docs/assets/architecture/cianchosaint-ciandlithe-airgap-split.svg)

| Liverpool May 2027 (`64` Wards / `85` Seats) | Northern Ireland May 2027 (`18` Const / `90` MLAs) | 12-Party 4-Channel Verbatim Evidence |
| :---: | :---: | :---: |
| ![Liverpool 2027 Choropleth & Cartogram](../../docs/assets/elections-2027/liverpool-2027-map.png) | ![Northern Ireland 2027 PR-STV Simulator](../../docs/assets/elections-2027/ni-2027-assembly.png) | ![12-Party 4-Channel Evidence Matrix](../../docs/assets/elections-2027/12-party-evidence.png) |

### Formal `CT537` · `CT511` · `CT861` & UoG Honours Mathematics 3-Tier Cyber & CNI Schematics

> Deterministic schematics generated via [`scripts/docs/generate_cianchosaint_3tier_schematics_svgs.py`](../../scripts/docs/generate_cianchosaint_3tier_schematics_svgs.py) — uniting **2022 TitanHQ Email/`DNSSEC`/`DoH` anti-lateralisation engineering**, the **Galway City (`Mill Street Garda` / `Shantalla Rd → Cooke's Corner`) ↔ Bangor (`Bangor Police Station` / `A21 Conlig`)** twin cyber-physical comparator, the **UK–Ireland Subsea / Electrical / `PSN`→Zero-Trust Grid**, and UoG Mathematics (`CS402`, `CS4423`, `ST311/312`, `MA378`, `MP491/307`). Full worked study: [`docs/case-study/three-tier-uk-ireland-subsea-energy-5g-galway-bangor-case-study.md`](docs/case-study/three-tier-uk-ireland-subsea-energy-5g-galway-bangor-case-study.md).

| 1. 3-Tier Topology & `CT861` Apple Silicon Station SOC (`:8888`) | 2. Formal `CT537` UML 2.5 Classes & `CT511` `H3` CNI EERD |
| :---: | :---: |
| ![Cianchosaint 3-Tier Architecture and CT861 Apple Silicon SOC](../../docs/assets/schematics/cianchosaint/01-cianchosaint-3tier-architecture-and-ct861-apple-silicon-soc.svg) | ![Cianchosaint Formal UML Class Diagram and CT511 Geospatial CNI EERD](../../docs/assets/schematics/cianchosaint/02-cianchosaint-uml-class-and-ct511-cni-geospatial-eerd.svg) |

| 3. `CT537` 5-Swimlane Incident Pipeline & Orthogonal State Machine | 4. UoG Applied Mathematics (`CS402`–`MP491`) → 3-Tier Security Proofs |
| :---: | :---: |
| ![Cianchosaint 5-Swimlane Pipeline and Orthogonal State Machine](../../docs/assets/schematics/cianchosaint/03-cianchosaint-uml-swimlane-and-state-machine-subsea-lateralisation.svg) | ![Cianchosaint UoG Mathematics and Cryptographic Security Proofs](../../docs/assets/schematics/cianchosaint/04-cianchosaint-uog-mathematics-crypto-security-bridge.svg) |

| Defence Tier | Operational Scope & Geospatial Anchor (`H3_HEXAGON` Zero-PII) | Cryptographic, TitanHQ & Mathematical Controls |
|:--|:--|:--|
| **Tier 1 — Individual Field Device** (`8` British Isles Subnations + `UKIC`) | `PSNI` Supervised iOS/iPadOS + TETRA; `Garda` Samsung Knox + iOS; `EN`/`WL`/`SC` ESN Cradlepoint + Axon BWV; `IM`/`JE`/`GG`; `Palace Barracks` SEP L4 (`titanhq_email_dns_and_lateralisation_guard.py`) | TitanHQ-grade `SPF`+`DKIM`(`Ed25519`/`RSA≥2048`)+`DMARC`(`p=reject`), IDN Punycode guard, `DNSSEC`+sovereign `DoH`, Shannon+`BH-FDR` DNS-tunnel check, `allow_intranet_smb_or_ad_pivot=False`, `SUCI→2G` SMS-blaster & Evil-Twin triage. |
| **Tier 2 — Twin Station Perimeter & Local Apple Silicon SOC** (`Galway IE` ↔ `Bangor NI`) | **Mill St Garda Station** (`Shantalla Rd -9.2% → Cooke's Corner 30 km/h`, `ComReg MCC 272`, `met.ie` + `GSI 1m LiDAR`) ↔ **Bangor Police Station** (`A21 Conlig 60→40 mph`, `Ofcom MCC 234/235` 2027 0-Huawei Act, `UK Met Office` + `OSNI 10m DTM`) | `CS4423`/`MP491` micro-segmentation ($R_{\text{eff}} < 1$), single-laptop **Apple Silicon M4 Max (`:8888` Gemma 4 `26B-A4B`/`E4B`, `19.2 GB` unified RAM)** `MP307` Erlang-C $M/M/c$ SOC ($\rho = 0.60 < 1$) at `0` bytes cloud egress. |
| **Tier 3 — UK–Ireland Subsea, Electrical, `PSN` & 5G HRV Grid** | **9 Subsea Corridors** (`Kelvin` Ulster, North Channel, `CeltixConnect-1/2`, `Fastnet`, `AEC-1`, `IRIS` Galway, `Bude`, Northern Britain) + **6 Interconnectors** (`Moyle`, `North–South`, `EWIC`, `Greenlink`, `Celtic`, ~£1B Summit / Doncaster HVDC) | 4-Layer Subsea Defence (`Ed25519` `OptiBarrier` DFOS, Hybrid `X25519+ML-KEM-768`, `DNSSEC`/RPKI, disconnected local control plane), `MA378` monotone `PCHIP` outage curves, Cameron-era `PSN` → Zero-Trust Datasites, & Phase-2 Google UK / Apple UK hooks. |

---

## 1. Why Cianchosaint's Software Stack & Pipeline Combination Works (4 Axes)

| Axis | Key Third-Party Packages Combined | Compounding Architectural Benefit |
|:--|:--|:--|
| **1. Data Engineering & Geospatial OSINT** | **`dlt 1.33+`** (`osint_allowlist.yaml`) + **`Uber H3`** (res-8/9 hexagons) + **`DuckDB 1.5.5` / `DuckLake`** + **`SQLite WAL`** (`5x5x5` NIM store) + **`CocoIndex 1.4` (`EmbeddingGemma-2`)** + **`LanceDB`** + **`GCHQ Stroom` JSONL** + **`Bailo v2`** | Every public ingest URL is fail-closed against `osint_allowlist.yaml`. Geospatial patrol and cross-border Garda ↔ PSNI PSI operate strictly on privacy-preserving **`H3` hexagons** (`HMAC-SHA256` epoch tokens, zero PII), while 12-party discourse tables enforce `?`-parameterized DuckDB SQL, Shannon entropy channel-diversity checks, and verbatim `source_url` attribution. |
| **2. Web & Edge Simulation** | **14-Library `TanStack Start 1.0`** (`/cianchosaint`, `/elections`) + **`Cloudflare Workers` V8 Isolates** + **`Hono 4.13` / `oRPC`** + **Self-Hosted `Convex`** + **`BetterAuth ^1.7.30`** + **`CopilotKit v2` / `AG-UI 1.0`** | Public OGL v3.0 electoral boundaries (`ONS`, `OSNI`, `LGBCE`) and PR-STV Droop / FPTP swing simulations execute in `0–8 ms` inside `$0` Cloudflare Workers isolates, while internal clearance workbenches run behind self-hosted `Pangolin` + `Pocket ID` passkeys. |
| **3. Infra, Hardware & Cryptographic Bastion** | **`Apple SEP` (`27.3.1` CVE gates)** + **`Unsloth Gemma 4` (`:8888` & iPad `E4B`)** + **`packages/web3-credentials`** ($GF(2^{521}-1)$ Shamir + Hybrid `X25519+ML-KEM-768` & `Ed25519+ML-DSA-65`) + **`Pangolin EE 1.29.1`** + **Multi-Provider `Locket v0.4.0`** (`Infisical` + `OpenBao 2.4.1`) | Internal/restricted workloads (`INTRANET_AIRGAP_MODE=1`) run **100% air-gapped** with zero external cloud egress. Crown-jewel test platforms and context windows use holiday-elevated (`2 -> 3` signers) Shamir quorums, hybrid post-quantum RFC 8949 CBOR sealing, HMAC canaries, and BH-FDR anti-distillation monitors. |
| **4. Dev Stack, Safety & Verification** | **`Google ADK 2.16+`** (HITL tool confirmations) + **`DeepMind CaMeL` / `CodeMender` / `FACTS` / `SynthID`** + **`RAGAS` / `GEPA`** + **`OpenSpec v2.3`** + **`GCHQ CyberChef`** (`hmgcc-poc`) | Separates privileged control flow from untrusted scraped payloads (`CaMeL`), requires `auto_submitted: False` human sign-off on all statutory telecom/location packets, and evaluates extraction faithfulness against deterministic `RAGAS` gold sets. |

---

## 2. End-to-End 7-Pipeline & Clearance-Routing Architecture

```mermaid
flowchart TD
    subgraph PublicZoneA["Zone-A: Fail-Closed Allowlisted Public OSINT"]
        AL["osint_allowlist.yaml\nStatutes · NAO/C&AG · ONS/OSNI · Electoral Comm"] --> DLT["dlt 1.33+ + Crawl4AI 0.9.6\n(USE_LOCAL_SCRAPES=true)"]
        DLT --> EXT["Pydantic v2 @structured_extractor\nTier-1 Gemini 4 -> DuckLake + LanceDB"]
        EXT --> PUBUI["Public /elections & Neutral 12-Party Evidence\n(Shannon Entropy + Verbatim Citations)"]
    end

    subgraph AirGapZoneB["Zone-B: Agency Intranet Air-Gap (INTRANET_AIRGAP_MODE=1)"]
        BUNDLE["Offline Git Bundle + SHA-256 BOM\n+ gitignored intranet_sources_overlay.yaml"] --> LOCALG4["100% Local Unsloth Gemma 4 (:8888 / iPad E4B)\nZero Cloud / Zero OTEL Egress"]
        LOCALG4 --> RPU["H3 Epicentre Cascade & Anti-Spotter Patrols\n+ Warrant-Gated [-15m,+5m] Phone/5G Checks"]
        LOCALG4 --> WIZ["5-Question Mast, Google On-Device Timeline\n& Apple ADP/TCN Statutory Wizard (auto_submitted=False)"]
        LOCALG4 --> CNI["Zero-Code 5-Column CSV CNI NIS2 Atlas\n+ Shamir GF(2^521-1) / ML-KEM-768 Bastion"]
    end
```

---

## 3. Ready-to-Run Practitioner Workflows (Zero Cloud Egress, No CS Degree Required)

| Workflow | Operational Users | Canonical Callable & Module | Built-In Statutory & Safety Guardrail |
|:--|:--|:--|:--|
| **1. H3 Collision & Spotter-Group Epicentre Cascade** | `An Garda Síochána` & `PSNI` Roads Policing | `predict_epicentre_cascade_and_adrenaline_displacement()` (`meaisinfhoghlaim/road_policing_forensics/`) | Outputs `H3` hexagons only (`assert_h3_only_no_pii()`); models `0–6h` boreen bypasses (`R1`), `24–96h` adrenaline corridors (`R2`), and wet-44t-HGV braking sightlines. |
| **2. 5-Question Location & 5G Mast Statutory Wizard** | `PSNI SPOC/OCDA/COPO`, `Garda TLU/GNCCB`, `NCA` | `build_low_barrier_location_and_mast_request()` (`meaisinfhoghlaim/investigator_workbench/`) | Navigates Google On-Device Timeline encryption, Apple iCloud ADP (`IE` vs `UK/NI` IPA s.253 TCN), and 5G Timing-Advance; enforces `auto_submitted: False`. |
| **3. Zero-Code 5-Column CSV CNI NIS2 Atlas** | `NCSC-IE`, `NICSC`, `CRU`, `ComReg`, `Ofcom` | `build_protective_situational_atlas()` (`dlt_sources/cianchosaint/critical_infrastructure/`) | Drop `asset_name,lat,lon,sector,jurisdiction` CSV of electricity, water, rail, port, or 5G sites for cross-sector cascade & `24h`/`72h` NIS2 clocks. |
| **4. Roadside Phone, 5G SMS-Blaster & FOI Leak Triage** | Digital Forensics, `TSG`, FOI Teams, `HMGCC` | `verify_seized_driver_phone_software_and_activity()`, `analyze_terrestrial_5g_mast_and_jamming()`, `audit_spreadsheet_or_csv_for_hidden_pii()` | Fails closed without warrant & `[-15m, +5m]` window; catches `5G NR -> 2G` car-boot SMS blasters, HTML chat XSS, and PSNI-2023-style hidden Excel sheets. |
| **5. Cross-Border Trajectory PSI & Cryptographic Bastion** | `Garda ↔ PSNI`, `MI5 Palace Barracks`, `GCHQ`, `DeepMind` | `compute_cross_border_h3_trajectory_psi()`, `model_context_bastion.py` | Keyed `HMAC-SHA256(H3_res8, 15m_epoch)` reveals only shared border-corridor hits; holiday `t=3` Shamir quorum + `X25519+ML-KEM-768` CBOR sealing. |

### 15-Second Offline Verification & 4-Step Intranet Air-Gap Clone

```bash
# Run Epicentre Cascade, 5-Question Statutory Wizard & CSV CNI Atlas offline
uv run --no-sync python -c "
from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import predict_epicentre_cascade_and_adrenaline_displacement
from sruth.cianchosaint.meaisinfhoghlaim.investigator_workbench import build_low_barrier_location_and_mast_request
from sruth.cianchosaint.dlt_sources.cianchosaint.critical_infrastructure import build_protective_situational_atlas

c = predict_epicentre_cascade_and_adrenaline_displacement(address_query='A1 Moyry Pass Newry', news_or_police_appeal_published=True, night_or_weekend_window=True)
p = build_low_barrier_location_and_mast_request(case_ref='PSNI-RPU-2026-0412', force='psni', offence_summary='Cross-border cloned-plate convoy', serial_or_serious_threshold_met=True, urgency='URGENT_8H', known_identifiers=['msisdn_phone', 'icloud_apple_id'], cross_border_ocg_or_natsec_nexus=True)
a = build_protective_situational_atlas(dropin_text='asset_name,lat,lon,sector,jurisdiction\nBallylumford Corridor,54.8439,-5.7881,electricity,ni', dropin_format='csv')
print('H3:', c['epicentre_h3_res9'], '| AutoSubmit:', p['auto_submitted'], '| CNI:', a['total_cni_assets'])
"

# Air-gapped force intranet bundle + custom tangent scaffolder (< 30 min)
git bundle create cianchosaint-intranet.bundle HEAD
INTRANET_AIRGAP_MODE=1 USE_LOCAL_SCRAPES=true uv run --no-sync python sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py verify-airgap
```

---

## 4. Compact 11-Persona Routing Matrix

Full per-persona walkthroughs live in [`docs/HOW-BRITISH-ISLES-INTELLIGENCE-DEFENCE-POLICING-ENTITIES-USE-CIANCHOSAINT.md`](docs/HOW-BRITISH-ISLES-INTELLIGENCE-DEFENCE-POLICING-ENTITIES-USE-CIANCHOSAINT.md):

| Route Tag | Persona | Root Agent / Primary Entrypoint | Clearance & Model Route |
|:--|:--|:--|:--|
| `CIANCHOSAINT-GA` | An Garda Síochána Detective / RPU | `agents/cianchosaint/ga_root_agent.py` · `dlt_sources/cianchosaint/ireland/garda/` | `PUBLIC` → Tier 1; `INTERNAL` → `:8888` Gemma 4 |
| `CIANCHOSAINT-PSNI` | PSNI Officer / SPOC / RPU | `agents/cianchosaint/psni_root_agent.py` · `dlt_sources/cianchosaint/ni/` | `PUBLIC` → Tier 1; `INTERNAL` → `:8888` Gemma 4 |
| `CIANCHOSAINT-POLICING` | EN / WL / SC Police & NCA Analyst | `agents/cianchosaint/met_root_agent.py` · `dlt_sources/cianchosaint/uk/policing/` | `PUBLIC` → Tier 1; `INTERNAL` → `:8888` Gemma 4 |
| `CIANCHOSAINT-IDF` | Irish Defence Forces Analyst | `agents/cianchosaint/idf_root_agent.py` | `INTERNAL`/`RESTRICTED` → `:8888` Gemma 4 + HITL |
| `CIANCHOSAINT-MOD` | UK MoD Policy & Doctrine Analyst | `agents/cianchosaint/mod_root_agent.py` | `INTERNAL`/`RESTRICTED` → `:8888` Gemma 4 + HITL |
| `CIANCHOSAINT-INTEL` | MI5 (Palace Barracks) · SIS · GCHQ · HMGCC | `agents/cianchosaint/intel_root_agent.py` · `meaisinfhoghlaim/crypto_custody/` | `RESTRICTED` → `:8888` Gemma 4 + Shamir/PQ CBOR |
| `CIANCHOSAINT-NI-JUSTICE` | NI Justice & Oversight Practitioner | `dlt_sources/cianchosaint/ni/justice_ni.py` | `PUBLIC` OSINT (`osint_allowlist.yaml`) |
| `CIANCHOSAINT-PARLIAMENT` | Oireachtas / Westminster / Stormont Researcher | `agents/cianchosaint/workflows/politician_resolver_graph.py` · `funder_network_graph.py` | `PUBLIC` OSINT + Electoral Commission |
| `CIANCHOSAINT-OSINT` | Investigative Journalist | `docs/SELF_DIRECTED_POLITICAL_RESEARCH.md` · `unified_party_evidence.py` | `PUBLIC` ≥ 3-channel verbatim attribution |
| `CIANCHOSAINT-EVAL` | Academic RAGAS & Safety Researcher | `tests/evals/politician/world.py` · `scripts/politician_optimize.py` | Deterministic `RAGAS` + `GEPA` judge suite |
| `CIANCHOSAINT-CITIZEN` | Self-Hosting Citizen & Device Auditor | `meaisinfhoghlaim/apple_field_devices/` · `scripts/setup_ncsc_device_security.sh` | Local NCSC & Apple `27.3.1` CVE posture audit |

---

## 5. Deep-Dive Handbooks & Worked Case Studies (`docs/`)

- **Architecture & Intranet Deployment:** [`docs/ARCHITECTURE-DIAGRAMS-AND-PIPELINES.md`](docs/ARCHITECTURE-DIAGRAMS-AND-PIPELINES.md) · [`docs/SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md`](docs/SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md) · [`docs/TANGENT-FORK-PROMPT-TEMPLATE.md`](docs/TANGENT-FORK-PROMPT-TEMPLATE.md) · [`docs/USAGE-GUIDELINES.md`](docs/USAGE-GUIDELINES.md)
- **Policy, Cryptographic Bastion & Sovereign Hardware:** [`docs/BRITISH-ISLES-1972-2027-CRITICAL-EVENTS-AND-FOUR-ELECTIONS-DATA-ENGINEERING.md`](docs/BRITISH-ISLES-1972-2027-CRITICAL-EVENTS-AND-FOUR-ELECTIONS-DATA-ENGINEERING.md) · [`docs/GOOGLE-UK-APPLE-UK-CORK-WHITEPAPER-BOTTLENECK-STUDY.md`](docs/GOOGLE-UK-APPLE-UK-CORK-WHITEPAPER-BOTTLENECK-STUDY.md) · [`docs/BRITISH-ISLES-CRYPTOGRAPHIC-BASTION-DEEPMIND-UKIC-ROI.md`](docs/BRITISH-ISLES-CRYPTOGRAPHIC-BASTION-DEEPMIND-UKIC-ROI.md) · [`docs/DEEPMIND-UK-ROI-POLICY-SUMMIT-AND-TITANIUM-CARBON-SAFETY.md`](docs/DEEPMIND-UK-ROI-POLICY-SUMMIT-AND-TITANIUM-CARBON-SAFETY.md) · [`docs/UK-ROI-NI-ENGLAND-CYBER-GEMINI-CONTRAST-CONVERGE.md`](docs/UK-ROI-NI-ENGLAND-CYBER-GEMINI-CONTRAST-CONVERGE.md) · [`docs/GEMINI-APPLE-SOVEREIGN-DEFENCE-JUSTIFICATION.md`](docs/GEMINI-APPLE-SOVEREIGN-DEFENCE-JUSTIFICATION.md) · [`docs/SELF_DIRECTED_POLITICAL_RESEARCH.md`](docs/SELF_DIRECTED_POLITICAL_RESEARCH.md)
- **Worked Case Studies (`docs/case-study/`):**
  - [`three-tier-uk-ireland-subsea-energy-5g-galway-bangor-case-study.md`](docs/case-study/three-tier-uk-ireland-subsea-energy-5g-galway-bangor-case-study.md)
  - [`garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md`](docs/case-study/garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md)
  - [`epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md`](docs/case-study/epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md)
  - [`gemini-context-theft-and-british-isles-bastion-case-studies.md`](docs/case-study/gemini-context-theft-and-british-isles-bastion-case-studies.md)
  - [`deepmind-uk-roi-summit-titanium-carbon-safety-case-studies.md`](docs/case-study/deepmind-uk-roi-summit-titanium-carbon-safety-case-studies.md)
  - [`cork-summit-palace-barracks-attested-osint-sharing.md`](docs/case-study/cork-summit-palace-barracks-attested-osint-sharing.md)
  - [`modularity-and-tri-jurisdiction-intranet-case-studies.md`](docs/case-study/modularity-and-tri-jurisdiction-intranet-case-studies.md)
  - [`british-isles-apple-field-cyber-and-multimodal-verification.md`](docs/case-study/british-isles-apple-field-cyber-and-multimodal-verification.md)
  - [`crypto-vasp-arbitrage-and-seizure-chain-ie-en-ni.md`](docs/case-study/crypto-vasp-arbitrage-and-seizure-chain-ie-en-ni.md)
