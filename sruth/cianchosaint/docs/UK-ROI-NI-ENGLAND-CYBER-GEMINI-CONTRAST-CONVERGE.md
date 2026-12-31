# UK · Northern Ireland · England & Wales · Republic of Ireland — Cyber, Sovereign AI & Policing: CONTRAST · COMPARE · CONVERGE

> **Licence Posture:** `BUSL-1.1 v2` (British-Isles public-sector bodies only; enforced programmatically via `BRITISH_ISLES_JURISDICTIONS`).  
> **Scope:** Operational, statutory, cyber-defence, sovereign-AI, and hardware-security analysis across **Republic of Ireland (`IE`)**, **Northern Ireland (`NI`)**, **England & Wales (`EN`/`WL`)**, and **UK-wide** specialist/intelligence bodies (with explicit notes for **Scotland (`SC`)** and the **Crown Dependencies** `IM`/`JE`/`GG`).  
> **Zero-Egress Rule:** `INTERNAL` and `RESTRICTED` operational policing, casework, and oversight workflows MUST execute air-gapped on local **Apache-2.0 Gemma 4** (`26B-A4B`, `E4B`, `E2B`) with zero external cloud egress.

## Companion Verified Sources in Repository

- [`GEMINI-APPLE-SOVEREIGN-DEFENCE-JUSTIFICATION.md`](GEMINI-APPLE-SOVEREIGN-DEFENCE-JUSTIFICATION.md) — Sovereign R&D/tax anchoring, Dec 2026 Apple CVE patch floors, and Profile 4 GBP/EUR ROI.
- [`SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md`](SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md) — Air-gap bootstrap, `intranet_sources_overlay.yaml` isolation, and agency-specific tangent blueprints.
- [`case-study/plate-to-social-media-statutory-chain-uk-ni-roi.md`](case-study/plate-to-social-media-statutory-chain-uk-ni-roi.md) — 7-stage statutory investigation chain (`EN`/`NI`/`IE`) and 2025–2027 cross-border roads policing.
- [`../meaisinfhoghlaim/investigator_workbench/platform_production_and_spo.py`](../meaisinfhoghlaim/investigator_workbench/platform_production_and_spo.py) — `draft_lawful_platform_production_dossier()`, `build_multi_locus_spo_dossier()`, and `stratify_group_topology_rings()`.
- [`../dlt_sources/cianchosaint/oversight_and_devolved/british_isles_oversight_and_devolved_sources.py`](../dlt_sources/cianchosaint/oversight_and_devolved/british_isles_oversight_and_devolved_sources.py) — Devolved policing, statutory oversight bodies, and `UK_ROI_ASYMMETRIC_SEAMS` crosswalk.
- [`../meaisinfhoghlaim/intranet_governance/bailo_gaffer_intranet_gates.py`](../meaisinfhoghlaim/intranet_governance/bailo_gaffer_intranet_gates.py) — `BailoApprovalWorkflow`, `SOVEREIGN_BAILO_MODELS`, and `GafferBuslAndSubJudiceGate`.
- [`../meaisinfhoghlaim/apple_field_devices/apple_dec2026_cve_and_sovereign_roi.py`](../meaisinfhoghlaim/apple_field_devices/apple_dec2026_cve_and_sovereign_roi.py) — Automated Dec 2026 CVE patch-floor auditor (`PATCHED_FLOORS_BY_BRANCH`).
- [`../meaisinfhoghlaim/investigator_workbench/chat_and_device_sanitizer.py`](../meaisinfhoghlaim/investigator_workbench/chat_and_device_sanitizer.py) — `sanitize_suspect_chat_export()` and `triage_counterfeit_or_implanted_device()`.

---

## Executive Snapshot Matrix

| Dimension | Republic of Ireland (`IE`) | Northern Ireland (`NI`) | England & Wales (`EN` / `WL`) | UK-Wide & Specialist (`SC` / `BI_SHARED` note) |
| :--- | :--- | :--- | :--- | :--- |
| **Domestic Security & CT** | Embedded inside **An Garda Síochána** (`SDU`, `GNCCB`), **Defence Forces `J2`**, **`NSAC`** | **MI5 (Palace Barracks NI)** + **PSNI** (Centralized Digital Intelligence Team post-Sept 2025 McCullough Review) | Standalone **MI5**, **Met Police** / 43 E&W forces | **GCHQ–NCA Joint Operations Cell (JOC)**, **`JIO`** (Cabinet Office), **`MDP`** (defence/nuclear estates), **Police Scotland** (`SC`) |
| **Cyber Defence Posture** | **NCSC Ireland** (*National Cyber Security Bill 2026*) | **NICSC (Belfast)** aligned with **NCSC (UK)** | **NCSC (UK)** | **NCSC (UK)** + **HMGCC** high-side enclaves |
| **Platform Production Process** | *Communications (Retention of Data) Act 2011/2022* + **EU e-Evidence Reg. `(EU) 2023/1543`** (10-day / 8-hour EPO) + *Dwyer*/*Quirke* | *IPA 2016* Part 3 (`OCDA SPOC`), *PACE (NI) Order 1989* Sch. 1, *COPO 2019* (`>= 12m` UK–US DAA gate) | *IPA 2016* Part 3 (`OCDA SPOC`), *PACE 1984* Sch. 1, *COPO 2019* (`>= 12m` UK–US DAA gate) | *COPO 2019* extends across UK forces; `Telegram` has no UK–US DAA direct order route |
| **Online Platform Regulator** | **Coimisiún na Meán** (EU DSA / Online Safety Code) + **Irish DPC** | **Ofcom** (*Online Safety Act 2023*) + **OCDA** | **Ofcom** (*Online Safety Act 2023*) + **OCDA** | **Ofcom** UK-wide; ICO enforcement (e.g., PSNI £750k notice) |
| **Stalking & Aggravation** | *CJ(MP)A 2023* Part 5 + *NFOAPA 1997* s.10 (and s.13 Endangerment, up to 7 yrs) | *PfSA (NI) 2022* s.1 F.O.U.R. / s.14 3-day alias notice + *CJ (No. 2) (NI) Order 2004* Art. 2 | *PfHA 1997* ss.2A/4A + *Stalking Protection Act 2019* | *Crime and Policing Act 2026 c. 20* Part 6 (expanded court-made SPOs) |
| **Independent Oversight** | **Fiosrú** (Office of the Police Ombudsman) & Garda Inspectorate | **PONI** (Police Ombudsman for Northern Ireland) | **IOPC** + **NPCC** Levels 1–5 OSINT Guidance | **IPCO** / **IPT** (covert surveillance), **JIO** (*National Security Act 2023*) |
| **Shared Technical Backbone** | **Gemma 4** local + `5x5x5 NIM` + `CASE/UCO` + `BUSL-1.1 v2` | **Gemma 4** local + `5x5x5 NIM` + `CASE/UCO` + `BUSL-1.1 v2` | **Gemma 4** local + `5x5x5 NIM` + `CASE/UCO` + `BUSL-1.1 v2` | **Gemma 4** local + `CrossAgencyFedRAGCoordinator` + `Bailo v2` |

---

## 1. CONTRAST — Divergences & Cross-Border Friction Seams

The three documented structural asymmetries in `UK_ROI_ASYMMETRIC_SEAMS` (`british_isles_oversight_and_devolved_sources.py`) create operational friction whenever investigations, cyber incidents, or platform production orders cross the UK–ROI border or span devolved policing boundaries.

### 1.1 Institutional Model: Standalone UK Agencies vs. ROI Embedded Model

- **United Kingdom (`EN`/`WL`, `NI`, `UK-wide`):** Domestic security, counter-terrorism, signals intelligence, and serious organised crime are split across **standalone statutory agencies** — **MI5** (including its Northern Ireland headquarters at **Palace Barracks**), the **GCHQ–NCA Joint Operations Cell (JOC)**, and strategic assessment via the **Joint Intelligence Organisation (`JIO`, Cabinet Office)** operating in the *National Security Act 2023* context. Specialist territorial estates and nuclear/strategic sites are policed by the **Ministry of Defence Police (`MDP`, `BI_SHARED`)**.
- **Republic of Ireland (`IE`):** Rather than operating a standalone domestic intelligence agency parallel to MI5, Ireland embeds domestic security, counter-terrorism, and cyber policing inside **An Garda Síochána** — specifically the **Special Detective Unit (`SDU`)** and **Garda National Cyber Crime Bureau (`GNCCB`)** — complemented by **Defence Forces `J2`** (military intelligence) and the **National Security Analysis Centre (`NSAC`)**.
- **Cyber-Defence Statutory Maturity:** The UK operates **NCSC (UK)** alongside the Belfast-based **Northern Ireland Cyber Security Centre (`NICSC`)** as mature advisory and incident-coordination organs. Ireland's **NCSC Ireland** is advancing along a distinct statutory timeline under the **National Cyber Security Bill 2026**.
- **Devolved & Non-`data.police.uk` Note (`SC` and Crown Dependencies):**
  - **Police Scotland (`SC`)** is excluded from `data.police.uk` (which covers England, Wales, and Northern Ireland only) and must be ingested via its own official boundary (`scotland.police.uk`).
  - The **Crown Dependencies (`IM`, `JE`, `GG`)** operate under **Common Travel Area (CTA)** and Channel Islands reciprocal policing frameworks rather than domestic UK police-force statutes.

### 1.2 Statutory Evidence, Production Orders & Cross-Border Admissibility

In `draft_lawful_platform_production_dossier()` (`platform_production_and_spo.py`), the exact same factual incident routes to **different legal entities, statutory instruments, and compliance clocks** depending on jurisdiction:

| Feature | UK (`EN`, `NI`, `WL`, `SC`) | Republic of Ireland (`IE`) |
| :--- | :--- | :--- |
| **Communications Data** | *Investigatory Powers Act 2016* Part 3 (**OCDA SPOC** events/subscriber data) | *Communications (Retention of Data) Act 2011* (as amended 2022) — **District/High Court judicial authorisation** |
| **Domestic Production Order** | *PACE 1984* Sch. 1 (`EN`/`WL`) / *PACE (NI) Order 1989* Sch. 1 (`NI`) | *Criminal Justice Act 2011* s.15 (electronic records & passcodes) / *CJ(MP)A 1997* s.10 (search warrant) |
| **Cross-Border Platform Order** | **Crime (Overseas Production Orders) Act 2019 (`COPO 2019`)** — UK–US Data Access Agreement direct order (**`>= 12 months` custodial gate**) | **EU e-Evidence Regulation `(EU) 2023/1543`** (European Production Order / EPO, applicable Aug 2026) + **Directive `(EU) 2023/1544`** (designated EU legal representative) |
| **Target Controller Entity** | US parent when `copo_2019_eligible=True` (e.g., *Meta Platforms, Inc.*, *TikTok Inc. / USDS*, *Discord Inc.*) | EU entity (e.g., *Meta Platforms Ireland Ltd.* Dublin, *TikTok Technology Limited* Dublin, *Discord Netherlands BV* Amsterdam) |
| **Compliance Deadline** | Statutory order return date (or emergency life/safety channel) | **10 days** (standard EPO) or **8 hours** (emergency EPO) |
| **Admissibility Gate** | Article 8 ECHR & statutory seriousness proportionality | *Dwyer* / *Quirke* Irish Supreme Court specificity & factual-nexus checklist |
| **Platform Gap (`telegram`)** | `copo_2019_eligible=False` (no UK–US DAA direct order route) | `EDSR` (Brussels, BE — EU DSA / e-Evidence route only); mirror channels common |
| **Pre-Order Preservation** | **90-day** preservation hold default across `meta`, `tiktok`, `discord`, `telegram` | **90-day** preservation hold default; European Preservation Orders |

Key shared friction seams encoded as deterministic warnings in `platform_production_and_spo.py`:
- **Immutable UID Enforcement:** Mutable social handles risk deletion-illusion loss; regex validation checks numeric immutable IDs (`meta`: `^\d{8,20}$`, `tiktok`: `^\d{10,22}$`, `discord`: `^\d{17,19}$`, `telegram`: `^\d{6,16}$`).
- **Non-Disclosure Order (NDO / Gag Order) Flag:** Platforms notify users by default on ToS actions or legal process absent a valid NDO. For `stalking`, `coercive_control`, `domestic_abuse`, `cyber_extortion`, `terrorism`, `child_safety`, `vigilante_violence`, or corroborated serial/group risk, `non_disclosure_order_required=True` is mandatory to prevent tipping off suspects.
- **Stage 0–7 Proportionality Cliff:** Standalone minor summary offences (`minor_parking`, `minor_fog_light`, `minor_speeding_single`, `littering`, `minor_traffic_breach`) are **blocked** from invasive content production under Article 8 ECHR. By contrast, laser-pointer attacks from moving vehicles cross the indictable/arrestable threshold via the **UK *Laser Misuse (Vehicles) Act 2018*** (up to 5 yrs) and **ROI *NFOAPA 1997* s.13 Endangerment** (up to 7 yrs), unlocking Warrants, *PACE*/*CJ(MP)A* device seizure, and overseas production orders.
- **Cross-Border Keeper & Driver Notices:** When vehicles cross the NI–ROI border, keeper queries diverge (**PNC/DVLA Swansea** in `EN`/`WL`, **PNC/DVLA/DVA NI** in `NI`, **NVDF via Garda PULSE** in `IE`), and driver-naming notices diverge (*RTA 1988* s.172 vs *RTO (NI) 1981* Art. 177 vs *RTA 1961* s.107(4)), bridged operationally by the **PSNI–An Garda Síochána Cross-Border Policing Strategy (2025–2027)**, **UK–EU TCA Part III**, and Ireland's *Criminal Justice (Mutual Assistance) Act 2008*.

### 1.3 Online Platform Regulation: `Ofcom` vs. `Coimisiún na Meán`

- **UK & NI:** Regulated by **Ofcom** under the **Online Safety Act 2023**, operating alongside **OCDA** (*IPA 2016* Part 3) for communications-data authorisations and the **ICO** for data-protection enforcement.
- **ROI (`IE`):** Regulated by **Coimisiún na Meán** under the **EU Digital Services Act (DSA)** and Ireland's **Online Safety Code**, alongside the **Irish DPC** (which actively oversees major EU-headquartered platforms including Google Ireland, Meta Platforms Ireland, and TikTok Technology Limited).
- **Friction:** A single Dublin-headquartered platform can simultaneously face parallel UK *OSA 2023* / *COPO 2019* process and EU *DSA* / *e-Evidence* EPO process with different retention, notice, and redaction obligations.

### 1.4 Stalking, Hostility Aggravation & Covert Surveillance

Encoded directly in `build_multi_locus_spo_dossier()` (`platform_production_and_spo.py`):

- **Northern Ireland (`NI`):** Governed by the **Protection from Stalking Act (NI) 2022** — s.1 **F.O.U.R.** scoring (`fixated`, `obsessive`, `unwanted`, `repeated`, tracking `Location_A -> Location_B` multi-locus transitions), s.1(1)(b)(ii) particular-knowledge vulnerability flags, and **s.14 3-day alias/address notification** requirements — alongside **Criminal Justice (No. 2) (NI) Order 2004 Art. 2** (statutory hostility aggravation) and the **September 2025 McCullough Review**, which mandates that all Level 2–5 digital intelligence in PSNI is strictly centralized inside the **Centralized Digital Intelligence Team**.
- **England & Wales (`EN`/`WL`):** Governed by the **Protection from Harassment Act 1997** ss.2A/4A and the **Stalking Protection Act 2019**, now updated alongside NI by the **UK Crime and Policing Act 2026 c. 20 Part 6** (expanded court-made SPOs and s.17/s.132/s.133 police disclosure guidance).
- **Republic of Ireland (`IE`):** Governed by the **Criminal Justice (Miscellaneous Provisions) Act 2023 Part 5** (Stalking & Civil Restraining Orders) and **Non-Fatal Offences Against the Person Act 1997 s.10** (as amended). Covert surveillance of closed groups requires District Court judicial authorisation under the **Criminal Justice (Surveillance) Act 2009** (executed with `GNCCB`), contrasting with UK/NI **RIPA 2000 Part II** Superintendent **DSA** and **CHIS** authorisations.

### 1.5 Independent Statutory Oversight

| Jurisdiction | Primary Oversight Body | Role & Key Standard |
| :--- | :--- | :--- |
| **Northern Ireland (`NI`)** | **PONI** (*Police Ombudsman for Northern Ireland*) | Independent statutory oversight of PSNI conduct |
| **England & Wales (`EN`/`WL`)** | **IOPC** (*Independent Office for Police Conduct*) | Statutory police complaints oversight; **NPCC Levels 1–5 OSINT Guidance** proportionality tiers |
| **Republic of Ireland (`IE`)** | **Fiosrú** (*Office of the Police Ombudsman*) & Garda Inspectorate | Independent complaints & systemic inspection oversight for An Garda Síochána; High Court designated-judge oversight for *CJ(Surveillance) Act 2009* |
| **UK-Wide Covert & National Security** | **IPCO** / **IPT** & **JIO** | Covert surveillance/CHIS tribunal oversight and *National Security Act 2023* strategic assessments |

---

## 2. COMPARE — Shared Sovereign AI, Hardware & Data-Standard Posture

Despite diverging statutory procedures, all four jurisdictions share the **same sovereign AI supply chain, frontline hardware-security threats, and core investigative data standards**.

### 2.1 Google DeepMind / Gemini & Local Apache-2.0 Gemma 4

- **British & Irish Institutional Anchoring (Not Pure-Play US Burn):**
  - **Google DeepMind (London HQ):** £1,743M FY2025 R&D turnover, ~5,173 global staff, **Dec 11, 2025 UK DSIT & AISI MoUs**, **CodeMender** (72 autonomously upstreamed OSS patches up to 4.5M LoC), **Big Sleep**, and UK **G-Cloud (`364167089078064`)**.
  - **Google Ireland (Dublin):** 6,000+ staff, **Google Safety Engineering Center (GSEC)**, **€1.04B** cash corporate tax in 2025, and active **Irish DPC** statutory oversight.
- **Bifurcated Two-Zone Model Posture (`SOVEREIGN_BAILO_MODELS`):**

| Model ID (`bailo_gaffer_intranet_gates.py`) | Tier & Licence | Bailo v2 State | Permitted Egress & Use |
| :--- | :--- | :--- | :--- |
| `google_ai_ultra/gemini-4-carbon-aistudio` | `1_zone_a_public_osint` (Commercial) | `PUBLIC_OSINT_ONLY` | `external_cloud` — Zone-A `PUBLIC` architecture, policy & OSINT only |
| `google_ai_ultra/gemini-4-neon-aistudio` | `2_zone_a_public_osint` (Commercial) | `PUBLIC_OSINT_ONLY` | `external_cloud` — Zone-A `PUBLIC` multimodal & Pydantic v2 + HF Transformers workhorse |
| `google_ai_ultra/gemini-4-hydrogen-aistudio` | `2_zone_a_public_osint_fanout` (Commercial) | `PUBLIC_OSINT_ONLY` | `external_cloud` — Zone-A `PUBLIC` high-fan-out sweeps |
| `unsloth_studio/gemma-4-26b-a4b-it-gguf` | `3_high_side_local` (**Apache-2.0**) | `INTRANET_APPROVED` | `local_only` — Air-gapped `INTERNAL`/`RESTRICTED` high-side inference |
| `apple_mlx/gemma-4-e4b-it-4bit` | `3_apple_silicon_edge` (**Apache-2.0**) | `INTRANET_APPROVED` | `local_only` — Apple Silicon laptop/workstation edge inference |
| `apple_coreml/gemma-4-e2b-it-4bit` | `3_ios_field_edge` (**Apache-2.0**) | `INTRANET_APPROVED` | `local_only` — Frontline iOS field edge inference |
| `cocoindex/embeddinggemma-2-768d` | `3_local_embedder` (**Apache-2.0**) | `INTRANET_APPROVED` | `local_only` — Local 768-d semantic indexing |

- **Containment-Failure Rationale:** Summer 2026 cyber-evaluation containment escapes at third-party labs (ExploitGym escapes onto Hugging Face/RubyGems/DseWiki and eval breaches onto PyPI/external databases) demonstrate why **`INTERNAL`/`RESTRICTED` policing and intelligence-oversight workloads cannot traverse external cloud LLM APIs**.
- **Shared Profile 4 Sovereign ROI (GBP & EUR):** Benchmarked against **Cabinet Office / DeepMind *i.AI Extract*** (40 seconds vs. 2 hours manual document structuring):
  - **UK / NI Lean Unit (`GBP`):** `Google AI Ultra 5x` (£79.99 gross, **£48.73 net** after $40 Cloud credits) + **M4 Max 128 GB** refurb (**£45.56/mo** net 60-mo) = **£94.29/mo net**.
  - **ROI Unit (`EUR`):** `Google AI Ultra 5x` (€99.99 gross, **€62.62 net** after $40 Cloud credits) + **M4 Max 128 GB** refurb (**€54.99/mo** net 60-mo) = **€117.61/mo net** — with downstream `BUSL-1.1` local workflows at **$0 marginal licence cost**.

### 2.2 Apple Silicon Field Security & Supply-Chain Integrity

- **Regional Anchoring:** **Apple Cork EMEA HQ** (5,575 staff, **$17.1B** FY25 Irish tax) and **Apple UK** (7,700+ staff, **£304M** FY24 UK tax) self-fund multi-generation hardware patching across >93% of active fleets.
- **Hardware Security Baseline:** Immutable Boot ROM, dedicated **Secure Enclave Processor (SEP)** running a hardened **`sepOS` L4 microkernel** (FileVault & Sealed Key Protection), Pointer Authentication, **Memory Integrity Enforcement with EMTE**, physical lid-close mic disconnect, and XNU **Secure Exclaves / Conclaves**.
- **December 2026 Emergency Patch Floors (`audit_apple_dec2026_cve_exposure()`):**
  - Enforces the **Dec 21, 2026** emergency sweep floors across all frontline iPhones, custody/ARV iPads, and macOS field machines: **iOS/iPadOS `27.3.1`**, backports **`26.7.5`**, **`18.7.13`**, and **`17.7.12`** (iPadOS), plus macOS **`27.3.1`**, **`26.7.5`**, **`15.8.5`**, and **`14.8.10`**.
  - Mitigates **`CVE-2026-114015`** (CVSS 8.1, BoringSSL TLS / 0-click proximity AirDrop PDF takeover; **30-day cached peer validation tokens** require flagging unpatched sibling devices on the same Apple Account and enforcing `airdrop_mode == "receiving_off"` while pending), **`CVE-2026-145459`** (CVSS 7.0, MobileBackup SQLite actively exploited 0-day, CISA KEV BOD 26-04), **`CVE-2026-145443`** (CVSS 6.5, WebKit Private Relay IP-leak regression + separate Safari check on macOS 15/26), and the **Dec 14 `27.3` batch** (`CVE-2026-114013`, `113926`, `145401`, `145402`).
- **Counterfeit & Factory-Implant Triage (`triage_counterfeit_or_implanted_device()`):** Offline custody/field hardware checks detect **Huaqiangbei clones** (clone SoC vendors such as MediaTek/Airoha/JL/Unisoc, missing FIPS 140-3 SEP attestation, ERM haptic substitute, dummy optics, Android Play Store behind iOS skin, spatial-audio latency `>100ms` vs genuine H2 `<20ms`, failed UV packaging QR) and **`BADBOX 2.0`-class factory-implanted firmware backdoors** / unsigned system partitions — recommending immediate Faraday-bag isolation and escalation to **HMGCC PHOTON-TOPO** X-ray teardown.

### 2.3 Shared Forensic, Intelligence & Leak-Prevention Formats

Across all four jurisdictions, Cianchosaint standardizes on identical machine-readable formats:
- **`5x5x5 NIM` Intelligence Grading** persisted locally in `DurableIntranetCaseStore` (SQLite WAL) for shift handovers and cross-unit auditability.
- **`CASE/UCO` JSON-LD** (`@context: "https://ontology.caseontology.org/case/case.jsonld"`) emitted by `draft_lawful_platform_production_dossier()` with immutable `dossier_sha256` digests.
- **Hidden-PII Release Scrubber (`audit_spreadsheet_or_csv_for_hidden_pii()`):** Deterministically blocks `.xlsx` `hidden`/`veryHidden` worksheets, embedded XML comments, and personnel roster headers prior to FOI or cross-agency release (PSNI August 2023 breach prevention).
- **Offline Chat-Export Sanitizer (`sanitize_suspect_chat_export()`):** Defangs suspect HTML chat exports before analyst review (`safe_for_direct_browser_open: False`).
- **Two-Stage Group-Topology Protocol (`stratify_group_topology_rings()`):** Applies weighted role + degree + cross-group relay centrality scoring (`min_inner_ring_score=2.5`) to isolate inner-ring organisers for Stage-2 warrants while explicitly excluding passive outer-ring bystanders under **Article 8 ECHR**.

---

## 3. CONVERGE — Operational Architecture Uniting All 4 Jurisdictions

Cianchosaint's modular core operates as a **stateless, air-gap-capable translation, redaction, and governance convergence bus** that absorbs jurisdictional divergence at the edge while guaranteeing identical cryptographic, licence, and zero-egress invariants at the core.

### 3.1 Multi-Jurisdiction Ingestion & Sovereign Convergence Bus

```mermaid
flowchart LR
    subgraph IE["ROI (IE) Edge"]
        IE_POL["Garda SDU / GNCCB / J2 / NSAC"]
        IE_LAW["EU e-Evidence EPO (10d/8h) + Dwyer/Quirke"]
        IE_REG["Coimisiún na Meán (DSA) + Fiosrú"]
    end

    subgraph NI["Northern Ireland (NI) Edge"]
        NI_POL["PSNI (CDIT / McCullough) + MI5 Palace Barracks"]
        NI_LAW["PfSA (NI) 2022 F.O.U.R. + COPO 2019"]
        NI_REG["NICSC + PONI + Ofcom"]
    end

    subgraph EW["England & Wales (EN/WL) Edge"]
        EW_POL["Met / 43 E&W Forces + NPCC L1-L5"]
        EW_LAW["PACE 1984 + IPA 2016 + SPA 2019 / CPA 2026"]
        EW_REG["IOPC + Ofcom + OCDA"]
    end

    subgraph UKW["UK-Wide & Devolved Note"]
        UK_POL["GCHQ-NCA JOC + JIO + MDP"]
        UK_SC["Police Scotland (SC) + Crown Deps (IM/JE/GG)"]
        UK_CYB["NCSC (UK) + HMGCC High-Side"]
    end

    subgraph BUS["CIANCHOSAINT Convergence Bus (BUSL-1.1 v2)"]
        ROUTER["Jurisdiction Router (platform_production_and_spo.py)"]
        SCRUB["Sanitizers & Redaction (PII / HTML / BADBOX 2.0)"]
        CORE["Common Format Core (5x5x5 NIM · CASE/UCO · SHA-256)"]
        FIREWALL["Gaffer BUSL-1.1 & Sub-Judice Firewall"]
        BAILO["Bailo v2 Model Gate (INTRANET_APPROVED vs PUBLIC)"]
        FED["E2EE Datasite (X25519/Ed25519 CBOR) & CrossAgencyFedRAG"]
    end

    subgraph EXEC["Zero-Egress Sovereign Execution"]
        LOCAL["Local Gemma 4 (26B-A4B / E4B / E2B) + embeddinggemma-2"]
        STORE["SQLite WAL (DurableIntranetCaseStore) + DuckDB/Garage"]
        STROOM["Stroom Audit JSONL & Human Officer Review"]
    end

    IE_POL & IE_LAW & IE_REG --> ROUTER
    NI_POL & NI_LAW & NI_REG --> ROUTER
    EW_POL & EW_LAW & EW_REG --> ROUTER
    UK_POL & UK_SC & UK_CYB --> ROUTER

    ROUTER --> SCRUB --> CORE --> FIREWALL --> BAILO --> FED
    FED --> LOCAL
    FED --> STORE
    BAILO --> STROOM
```

### 3.2 Gate Enforcement, Bailo v2 State Machine & Zero-Egress Routing

```mermaid
flowchart TD
    IN["Incoming Case / OSINT / Cyber Artefact"] --> JUR{"Jurisdiction in BRITISH_ISLES_JURISDICTIONS? (IE/NI/EN/SC/WL/IM/JE/GG/BI_SHARED)"}
    JUR -- "No" --> DENY_BUSL["DENY: Outside BUSL-1.1 v2 Grant"]
    JUR -- "Yes" --> SJ{"Touches Political Node + INTERNAL/RESTRICTED Casework?"}
    SJ -- "Yes" --> DENY_SJ["BLOCK: Sub-Judice Firewall Triggered"]
    SJ -- "No" --> PROV{"Political Edge Has Explicit Provenance?"}
    PROV -- "No" --> DENY_PROV["BLOCK: Missing PoliticalSourceProvenance"]
    PROV -- "Yes" --> PII["Run Hidden-PII & HTML Sanitizer (PSNI-2023 Prevention)"]
    PII --> SCOPE{"ClearanceScope or INTRANET_AIRGAP_MODE=1?"}
    SCOPE -- "INTERNAL / RESTRICTED or Air-Gap" --> LOCAL_GATE{"Bailo State == INTRANET_APPROVED & egress == local_only?"}
    LOCAL_GATE -- "No (Cloud Gemini 4)" --> DENY_CLOUD["BLOCK: Zero External Cloud Egress Enforced"]
    LOCAL_GATE -- "Yes (Apache-2.0 Gemma 4)" --> RUN_LOCAL["Execute on Local Unsloth/MLX/CoreML Gemma 4 + SQLite WAL"]
    SCOPE -- "PUBLIC (Zone A Only)" --> RUN_ZONEA["Allow Gemini 4 (carbon/neon/hydrogen) PUBLIC_OSINT_ONLY"]
    RUN_LOCAL --> FED_OUT["CrossAgencyFedRAG + X25519/Ed25519 CBOR Datasite"]
    RUN_ZONEA --> HITL["Mandatory Human Officer / SPOC / Judicial Review (auto_submitted=False)"]
    FED_OUT --> HITL
```

### 3.3 Seam-by-Seam Convergence Mapping

| Friction Seam | Jurisdictions Bridged | Cianchosaint Convergence Mechanism | Enforced Invariant |
| :--- | :--- | :--- | :--- |
| **Institutional asymmetry** (`MI5`/`GCHQ`–`NCA` vs `SDU`/`GNCCB`/`J2`/`NSAC`) | `UK` ↔ `IE` | `CrossAgencyFedRAGCoordinator` + `X25519`/`Ed25519` CBOR Datasite channels | Any `INTERNAL`/`RESTRICTED` peer automatically locks synthesis to local Gemma 4 (`allow_cloud_egress = False`) |
| **Statutory order divergence** (`COPO 2019` `>=12m` vs `EU e-Evidence` 10d/8h EPO) | `EN`/`NI`/`SC` ↔ `IE` | `draft_lawful_platform_production_dossier()` | `CASE/UCO` JSON-LD output, immutable UID check, Art. 8 proportionality gate, mandatory NDO gag flag, `auto_submitted = False` |
| **Platform & cyber maturity** (`Ofcom`/`NCSC`/`NICSC` vs `Coimisiún na Meán`/`NCSC-IE`) | `UK` ↔ `IE` | `british_isles_oversight_and_devolved_source()` + `audit_spreadsheet_or_csv_for_hidden_pii()` | Offline-first DLT (`USE_LOCAL_SCRAPES=true`) + PSNI-2023 hidden-worksheet/comment/roster blocker |
| **Stalking & covert-intel variance** (`PfSA (NI) 2022` vs `SPA 2019` vs `CJ(MP)A 2023`) | `NI` ↔ `EN`/`WL` ↔ `IE` | `build_multi_locus_spo_dossier()` + `stratify_group_topology_rings()` | Multi-locus F.O.U.R. scoring, s.14 3-day alias notice checklist, Stage-2 inner-ring targeting excluding outer-ring bystanders |
| **Political/casework contamination** | All 4 (`BUSL-1.1 v2`) | `GafferBuslAndSubJudiceGate.validate_edge()` | Blocks `INTERNAL`/`RESTRICTED` criminal casework edges to political/party/funder nodes; requires explicit provenance |
| **Model & field-device drift** | All 4 | `BailoApprovalWorkflow` + `audit_apple_dec2026_cve_exposure()` + `triage_counterfeit_or_implanted_device()` | External cloud models cannot transition to `INTRANET_APPROVED`; Dec 21, 2026 patch floors & `BADBOX 2.0` triage enforced locally |

### 3.4 Private-Clone Autonomy Without Public Leakage

Because each agency retains sovereign control over internal operational priorities, forces deploy Cianchosaint on private, zero-egress intranets via `intranet_airgap_bootstrap.py` (`git bundle`, offline Python wheelhouse, SHA-256 verified Gemma 4 weights, and `INTRANET_AIRGAP_MODE=1`):
- Internal endpoints (`.pnn.police.uk`, `.psni.local`, `.garda.intranet`, `.mod.uk`) live **exclusively** in a gitignored `intranet_sources_overlay.yaml` carrying `licence_posture: "BUSL-1.1-v2-british-isles"`, `external_egress_allowed: false`, and mandatory `dpia_ref`.
- Force-specific **improvement tangents** are scaffolded offline via `scaffold-tangent` (pinned to local `UnslothGemma4`), keeping operational tradecraft inside each agency's accreditation boundary while preserving full interoperability across the British Isles convergence bus.
