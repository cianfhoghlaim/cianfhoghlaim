# CIANCHOSAINT — the British Isles defence / policing / intel-oversight OSINT platform

> **TL;DR:** A guide by user type. Skip to the section that matches you — each is a one-page "where to start + which files matter + one example case study + where to go from here" guide. Plus a file-naming convention reference and 10 case studies at the end.

> **Wordplay (canonical):** *Cianchosaint* = Irish Gaelic *cian* (long/far/longing) + *chosaint* (defence/protection) → "distant defence". Mirrors the structure of [cianfhoghlaim](https://github.com/cianfhoghlaim/cianfhoghlaim) (the sibling-repo education platform).

Cianchosaint is the defensive OSINT (Open-Source Intelligence) bounded vertical (`sruth/cianchosaint/`) inside the `cianfhoghlaim` monorepo for public-sector bodies of the British Isles. It ingests public official-government sources — government press releases, court judgments, NAO / C&AG reports, intelligence oversight reports, police force statistics, defence doctrine PDFs, procurement contracts, FOI responses — and routes them through the canonical 3-tier model chain (**Google AI Ultra Carbon / Neon / Hydrogen → Vertex AI → local Tier 3 Unsloth Studio Gemma 4**) for Pydantic v2 + HF Transformers extraction, CocoIndex v1 embedding (`google/embeddinggemma-2`), LanceDB + DuckLake storage, and TanStack Start + Convex + AG-UI + CopilotKit dashboards. Internal and restricted clearance tiers (`idf_root_agent`, `mod_root_agent`, `intel_root_agent`, `*_internal_root_agent`) execute exclusively on local Unsloth Studio Gemma 4 (`:8888`) with zero external cloud egress and ADK 2.16 HITL confirmation gates. Every model choice resolves via the centralised `MODEL_REGISTRY` in `meaisinfhoghlaim/models/model_registry.py`.

It ships a permissive-internal BUSL-1.1 grant covering every governmental body of the Republic of Ireland, the United Kingdom, and the Crown Dependencies (Jersey, Guernsey, Isle of Man).

---

## Table of contents

- [Why read this README](#why-read-this-readme)
- [Why Google DeepMind + Apple Silicon Anchor CIANCHOSAINT](#why-google-deepmind--apple-silicon-anchor-cianchosaint)
- [**For An Garda Síochána, PSNI & British-Isles Agencies: Go Off on Your Own Tangent TODAY (No CS Degree Required)**](#for-an-garda-síochána-psni--british-isles-agencies-go-off-on-your-own-tangent-today-no-cs-degree-required)
- [Secure Intranet Private-Clone & Agency Tangents](docs/SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md) — air-gap bootstrap (`scripts/intranet_airgap_bootstrap.py`), private `intranet_sources_overlay.yaml`, Bailo v2 / Gaffer Sub-Judice / 5x5x5 NIM SQLite governance, investigator-side IPA/COPO/EU e-Evidence workbench, and self-directed tangent scaffolder
  - [Architecture Diagrams & Pipelines](docs/ARCHITECTURE-DIAGRAMS-AND-PIPELINES.md) — modularity boundaries, 7 core pipelines, Gemini vs local Gemma 4 routing, and data-diode clone flows
  - [UK / ROI / NI / England Cyber & Gemini Contrast · Compare · Converge](docs/UK-ROI-NI-ENGLAND-CYBER-GEMINI-CONTRAST-CONVERGE.md) — institutional, statutory, AI/hardware sovereignty, and convergence analysis
  - [Modularity & Tri-Jurisdiction Intranet Case Studies](docs/case-study/modularity-and-tri-jurisdiction-intranet-case-studies.md) — 4 end-to-end worked Python & CLI case studies (`IE`, `NI`, `EN`/`WL`, and shared air-gapped enclave)
  - [Mathematical Security Verification, Crypteolas & Gemini Titanium (`Fairwind Beacon`)](../../docs/MATHEMATICAL-SECURITY-CRYPTEOLAS-AND-TITANIUM.md) — `CS402`, `ST311/ST312`/`ISLP`, `MA378`, `MP491`/`MP307`, `CS4423` + Bailo v2 Fairwind Beacon / Gemma 4 dual-path routing
  - [Garda (ROI) & PSNI (NI) 5 Geospatial, Phone Forensics & Checkpoint Case Studies](docs/case-study/garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md) — warrant-bounded local Gemma 4 phone software/distraction checks, cross-border H3 trajectory PSI, checkpoint sightline/decay physics, and `TII`/`TrafficWatch NI`/`GoSafe`/`NIRSP` analytics
  - [Seismic Epicentre Cascade, 5-Question Location Wizard, 5G Mast RF & No-Code CNI Protective Atlas](docs/case-study/epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md) — anti-bad-AI rolling patrols, Google On-Device Timeline / Apple ADP-TCN / 5G TA wizard, SMS blaster & jammer detector, and zero-code CSV/YAML NIS2 CNI atlas
  - [**British Isles Cryptographic Bastion (`Google DeepMind` · `UKIC` · `Republic of Ireland`)**](docs/BRITISH-ISLES-CRYPTOGRAPHIC-BASTION-DEEPMIND-UKIC-ROI.md) & [**4 Worked Gemini-Context-Theft & Subsea Bastion Case Studies**](docs/case-study/gemini-context-theft-and-british-isles-bastion-case-studies.md) — post-Dec 24–25, 2026 `BBC cw3dd82971jgo` holiday-elevated $GF(2^{521}-1)$ Shamir quorum, hybrid `X25519+ML-KEM-768` CBOR context sealing, HMAC canary watermarks, BH-FDR anti-distillation, anti-*Salt Typhoon* split-custody, two-person MDM/5G-MEC circuit breakers, and `CeltixConnect`/`Bude`/`Fastnet` disconnected control-plane survival
  - [**DeepMind UK · UK & ROI Policy · UK–Ireland 2030 Summits & Post-US-Hack `Titanium`/`Carbon` Safety**](docs/DEEPMIND-UK-ROI-POLICY-SUMMIT-AND-TITANIUM-CARBON-SAFETY.md) & [**4 Worked Policy, `CaMeL`, `AISI CoT` & Apple Security Case Studies**](docs/case-study/deepmind-uk-roi-summit-titanium-carbon-safety-case-studies.md) — 5-table allowlisted DLT pipeline & 27-source primary bibliography (`deepmind.google/blog`, `antigravity.google/docs`, `CaMeL` `arXiv:2503.18813`, `CoT Monitorability` `arXiv:2507.11473`, `FACTS` `arXiv:2501.03200`, `SynthID`, and `apple-platform-security-guide.pdf`)
- [The 10 user types — find your journey](#the-10-user-types--find-your-journey)
  - [1. Active Garda detective (CIANCHOSAINT-GA)](#1-active-garda-detective-cianchosaint-ga)
  - [2. Active PSNI officer (CIANCHOSAINT-PSNI)](#2-active-psni-officer-cianchosaint-psni)
  - [3. Welsh / English / Scottish police analyst (CIANCHOSAINT-POLICING)](#3-welsh--english--scottish-police-analyst-cianchosaint-policing)
  - [4. Irish Defence Forces member (CIANCHOSAINT-IDF)](#4-irish-defence-forces-member-cianchosaint-idf)
  - [5. UK MoD policy analyst (CIANCHOSAINT-MOD)](#5-uk-mod-policy-analyst-cianchosaint-mod)
  - [6. MI5 / SIS / GCHQ engineer (CIANCHOSAINT-INTEL)](#6-mi5--sis--gchq-engineer-cianchosaint-intel)
  - [7. NI Justice practitioner (CIANCHOSAINT-NI-JUSTICE)](#7-ni-justice-practitioner-cianchosaint-ni-justice)
  - [8. Parliamentary researcher (CIANCHOSAINT-PARLIAMENT)](#8-parliamentary-researcher-cianchosaint-parliament)
  - [9. Journalist doing OSINT (CIANCHOSAINT-OSINT)](#9-journalist-doing-osint-cianchosaint-osint)
  - [10. Academic researcher using the RAGAS eval (CIANCHOSAINT-EVAL)](#10-academic-researcher-using-the-ragas-eval-cianchosaint-eval)
  - [11. Citizen (self-host) (CIANCHOSAINT-CITIZEN)](#11-citizen-self-host-cianchosaint-citizen)
- [File naming convention](#file-naming-convention)
- [The 7 pipelines — what each one does](#the-7-pipelines--what-each-one-does)
- [Self-directed political research guide](docs/SELF_DIRECTED_POLITICAL_RESEARCH.md) — offline-first, multi-source workflow (`instagram_profile_case_study.py`, `unified_party_evidence.py`, ADK analytics & source-diversity stats) with neutral `EN` / `IE` / `NI` election research designs
- [The architecture — how the 7 pipelines hang together](#the-architecture--how-the-7-pipelines-hang-together)
- [10 case studies — concrete files + commands + output](#10-case-studies--concrete-files--commands--output)
- [File & function quick lookup](#file--function-quick-lookup)
- [§11 — Hardware footprint + cloud options](#11--hardware-footprint--cloud-options)
- [§12 — The dev environment: OpenSpec + Antigravity / Paseo + mise](#12--the-dev-environment-openspec--antigravity--paseo--mise)
- [The licence](#the-licence)
- [HMGCC + GCHQ + NCSC + UKRI + Imperial College integration](#hmgcc--gchq--ncsc--ukri--imperial-college-integration)

---

## Why read this README

This README is structured by user type. **Skip to the section that matches you.** Each section is a one-page guide:

- **Who you are** (the persona's motivation + constraints)
- **Where to start** (the 3 files to read first)
- **Which files matter** (the canonical file map for that surface)
- **Example case study** (a concrete scenario → files → commands → output)
- **Where to go from here** (the tangents you can pursue)

The 10 user types are based on the 8 per-persona web surfaces + 2 new ones (parliamentary researcher + journalist + academic researcher + citizen). Each is mapped to a specific `CIANCHOSAINT-<TAG>` identifier (e.g. `CIANCHOSAINT-GA` for the Garda persona) that appears as the canonical route tag on every per-persona web app.

---

## Why Google DeepMind + Apple Silicon Anchor CIANCHOSAINT

> **Full Handbooks:** [`docs/GEMINI-APPLE-SOVEREIGN-DEFENCE-JUSTIFICATION.md`](docs/GEMINI-APPLE-SOVEREIGN-DEFENCE-JUSTIFICATION.md) · [`docs/DEEPMIND-UK-ROI-POLICY-SUMMIT-AND-TITANIUM-CARBON-SAFETY.md`](docs/DEEPMIND-UK-ROI-POLICY-SUMMIT-AND-TITANIUM-CARBON-SAFETY.md) · [`../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md)

| Pillar | Why It Matters for `GA`, `PSNI`, `MET`, `NICSC`, `Palace Barracks`, `MoD`, `IDF` & Citizens |
| :--- | :--- |
| **British & Irish Sovereign Provenance** | **Google DeepMind** (London HQ, £1,743M FY25 R&D, **Dec 11, 2025 UK DSIT/AISI MoUs**, **CodeMender** 72 OSS fixes, **G-Cloud `364167089078064`**), **Google Dublin** (6,000+ staff, GSEC, €1.04B Irish cash tax, DPC oversight), and **Apple Cork/UK** ($17.1B Irish tax, £304M UK tax) — self-funded balance sheets avoiding the summer-2026 third-party cyber-eval containment breaches. |
| **Apple Police Hardware & Dec 2026 CVE Gates** | Dedicated **SEP L4 microkernel**, EMTE, XNU Exclaves, and multi-generation Dec 21, 2026 emergency patches (**`27.3.1`** + legacy **`18.7.13` / `17.7.12`** backports) remediating **`CVE-2026-114015`** (0-click AirDrop PDF / BoringSSL TLS MITM + 30-day cached peer tokens) & **`CVE-2026-145459`** (MobileBackup 0-day). |
| **Zero-Egress Field Intelligence** | Local **`gemma-4-e2b` (iPhone) / `gemma-4-e4b` (iPad)** & **M4 Max `:8888`** run X.509/BLE/MAC/Wi-Fi spoofing triage, C2PA + 2D-FFT/ELA/STFT AI-media checks, PSNI-2023 hidden-sheet PII scrubbing, and OpenMined-inspired E2EE Datasites with **zero cloud egress**. |

**Linked Key Snippets:** [`apple_dec2026_cve_and_sovereign_roi.py`](meaisinfhoghlaim/apple_field_devices/apple_dec2026_cve_and_sovereign_roi.py) · [`nearby_cert_rf_analyzer.py`](meaisinfhoghlaim/apple_field_devices/nearby_cert_rf_analyzer.py) · [`synthetic_media_verifier.py`](meaisinfhoghlaim/multimodal_forensics/synthetic_media_verifier.py) · [`fedrag.py`](meaisinfhoghlaim/federated/fedrag.py)

```python
from sruth.cianchosaint.meaisinfhoghlaim.apple_field_devices import (
    audit_apple_dec2026_cve_exposure,
    compute_public_sector_sovereign_roi,
)

posture = audit_apple_dec2026_cve_exposure({"platform": "ios", "os_version": "27.3.1"})
roi = compute_public_sector_sovereign_roi(currency="GBP", hours_saved_per_week=10, hourly_rate=30)
print(posture["status"], roi["total_net_foundry_monthly"], roi["roi_vs_total_net_foundry_x"])
```

---

## For An Garda Síochána, PSNI & British-Isles Agencies: Go Off on Your Own Tangent TODAY (No CS Degree Required)

> [!IMPORTANT]
> **Written for sworn officers, analysts, forensic examiners, and cyber/CNI teams — not the repository author.**
> Under [`LICENSE.md`](LICENSE.md) (`BUSL-1.1`), every public-sector body of the **Republic of Ireland**, the **United Kingdom (`NI`, `EN`, `WL`, `SC`)**, and the **Crown Dependencies (`IM`, `JE`, `GG`)** holds an explicit internal operational grant to clone `sruth/cianchosaint/` onto an air-gapped intranet, attach private local data without touching GitHub or external clouds, and spin off force-specific operational tangents immediately.

### 1. Five Operational Tangents Your Team Can Run Today (Zero Python Editing Required)

| Operational Need on the Ground | Who Uses It Today | Ready-to-Run Entrypoint (Zero Cloud Egress) | Statutory & Safety Guardrails Built In |
| :--- | :--- | :--- | :--- |
| **A. Collision / Drug-Driving Epicentre Cascade & Anti-Spotter Checkpoints** | **Garda Roads Policing (`IE`)** & **PSNI Roads Policing (`NI`)** | `predict_epicentre_cascade(address_query="A21 Bangor Rd Conlig")` + `evaluate_checkpoint_safety_and_decay(...)` | Zero-PII `H3_HEXAGON` output (`assert_h3_only_no_pii()`); forecasts `R1` (`0–6h`) boreen bypasses & `R2` (`24–96h`) publicity-inversion adrenaline hills; enforces wet-44t-HGV braking sightlines and Stackelberg rolling schedules against WhatsApp/Telegram spotter groups & evasion AI. |
| **B. 5-Question Serial-Offender Location & 5G Mast Request Wizard** | **PSNI `SPOC` / `OCDA` / `COPO`**, **Garda `TLU` / `GNCCB`**, **NCA** | `build_low_barrier_location_and_mast_request(...)` (`serial_offender_location_wizard.py`) | Plain-English prompts (no telecoms/CS jargon); flags Google Maps On-Device Timeline encryption & Apple iCloud ADP differences (`IE` Cork vs `UK/NI` IPA s.253 TCN); drafts `IPA 2016 Part 3` / `Communications (Retention of Data) (Amendment) Act 2022` / EU e-Evidence `(EU) 2023/1543` + 5G Timing-Advance packets with `auto_submitted: False`. |
| **C. Zero-Code CSV/YAML Critical National Infrastructure (`CNI`) Atlas** | **NCSC-IE**, **NICSC**, **CRU**, **ComReg**, **Ofcom**, **Local Resilience Forums** | `build_protective_situational_atlas(dropin_text=open("assets.csv").read())` | Drop a 5-column `assets.csv` (`asset_name,lat,lon,sector,jurisdiction`) covering ports, railways, EirGrid/SONI substations, Uisce Éireann/NI Water sites, gas/oil depots, or 5G masts; maps cross-sector cascades + `24h`/`72h` *National Cyber Security Bill 2026* / NIS2 clocks. |
| **D. Roadside Phone, 5G `SMS Blaster` / Jammer & Leak-Prevention Forensics** | **Garda / PSNI Digital Forensics**, **TSG**, **FOI Officers**, **HMGCC** | `verify_seized_driver_phone_software_and_activity(...)`, `analyze_terrestrial_5g_mast_and_jamming(...)`, `audit_spreadsheet_or_csv_for_hidden_pii(...)` | Fails closed without warrant/seizure authority & `[-15m, +5m]` collision window; runs offline on local Gemma 4 (`:8888` / iPad `E4B`); catches `5G NR -> 2G GSM` car-boot SMS blasters, GNSS jammers, HTML chat-export XSS (`CVE-2026-107181`), and PSNI-2023-style hidden Excel sheets. |
| **E. Post-Cork-Summit Cross-Border Trajectory PSI & Air-Gapped Shift Handovers** | **Garda ↔ PSNI Joint Task Forces**, **MI5 Palace Barracks**, **GCHQ / NCA** | `compute_cross_border_h3_trajectory_psi(...)`, `CrossAgencyFedRAGCoordinator`, `DurableIntranetCaseStore` | Keyed `HMAC-SHA256 (H3_res8, 15m_epoch)` PSI reveals only shared border-corridor hits (`TCA Part III`) while keeping unmatched patrols opaque; persists `5x5x5` NIM logs in SQLite WAL with hash-chained **GCHQ Stroom** JSONL & **Bailo v2** cards. |

**Try Workflows A, B & C right now in 15 seconds (offline, zero external network calls):**

```bash
uv run --no-sync python -c "
from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import predict_epicentre_cascade_and_adrenaline_displacement
from sruth.cianchosaint.meaisinfhoghlaim.investigator_workbench import build_low_barrier_location_and_mast_request
from sruth.cianchosaint.dlt_sources.cianchosaint.critical_infrastructure import build_protective_situational_atlas

# 1. Single-address collision/appeal displacement & anti-evasion-AI patrol plan
cascade = predict_epicentre_cascade_and_adrenaline_displacement(
    address_query='A1 Moyry Pass Newry',
    news_or_police_appeal_published=True,
    night_or_weekend_window=True,
)
print('Epicentre R0/R1/R2:', cascade['epicentre_h3_res9'], len(cascade['r1_immediate_bypass_boreens']), len(cascade['r2_substitute_adrenaline_hotspots']))

# 2. 5-question statutory location & 5G mast wizard (never auto-submits)
packet = build_low_barrier_location_and_mast_request(
    case_ref='PSNI-RPU-2026-0412',
    force='psni',
    offence_summary='Serial dangerous driving & cloned-plate convoy across A1/N1 corridor',
    serial_or_serious_threshold_met=True,
    urgency='URGENT_8H',
    known_identifiers=['msisdn_phone', 'google_account', 'icloud_apple_id'],
    cross_border_ocg_or_natsec_nexus=True,
)
print('Routing:', packet['statutory_routing_chain'][0], '| Auto-submitted:', packet['auto_submitted'])

# 3. Zero-code 5-column CSV drop-in for internal CNI schematics on your own intranet
csv_overlay = '''asset_name,lat,lon,sector,jurisdiction
Ballylumford Power Corridor,54.8439,-5.7881,electricity,ni
Foynes Deepwater Port Spur,52.6114,-9.1095,ports,ie'''
atlas = build_protective_situational_atlas(dropin_text=csv_overlay.strip(), dropin_format='csv')
print('CNI assets mapped:', atlas['total_cni_assets'], '(drop-in:', atlas['custom_dropin_asset_count'], ')| Scope:', atlas['entity_scope'])
"
```

### 2. Four-Step Private Intranet Clone & Custom Tangent Recipe (< 30 Minutes)

Full runbook: [`docs/SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md`](docs/SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md) · Prompt template for local AI coding assistants: [`docs/TANGENT-FORK-PROMPT-TEMPLATE.md`](docs/TANGENT-FORK-PROMPT-TEMPLATE.md).

```bash
# STEP 1 (Internet-facing staging box): Create an offline Git bundle + SHA-256 Bill-of-Materials for your data diode / accredited USB transfer
git bundle create cianchosaint-intranet.bundle HEAD
uv run --no-sync python sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py export-bundle-manifest \
  --output cianchosaint-bundle-bom.json

# STEP 2 (Inside your secure police / agency intranet): Clone from the bundle & lock zero-egress air-gap mode
git clone cianchosaint-intranet.bundle cianchosaint-intranet && cd cianchosaint-intranet
export INTRANET_AIRGAP_MODE=1
export USE_LOCAL_SCRAPES=true
export UNSLOTH_BASE_URL="http://127.0.0.1:8888/v1"
uv run --no-sync python sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py verify-airgap

# STEP 3: Keep internal endpoints (.garda.intranet / .psni.local / .pnn.police.uk / .mod.uk) strictly in a gitignored overlay
cp sruth/cianchosaint/dlt_sources/cianchosaint/common/intranet_sources_overlay.example.yaml \
   intranet_sources_overlay.yaml
uv run --no-sync python sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py validate-overlay \
  --overlay intranet_sources_overlay.yaml

# STEP 4: Generate a complete, test-backed agency tangent (OpenSpec + local-Gemma schema + DLT overlay + HITL tool + pytest)
uv run --no-sync python sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py scaffold-tangent \
  --agency garda \
  --tangent-name divisional-roads-and-cni-corridor \
  --jurisdiction ie \
  --clearance INTERNAL \
  --output-dir /tmp/garda_divisional_tangent
```

### 3. Which Tangent Should Your Unit Spin Off First?

| Force / Agency | Day-1 Private Tangent Idea | Exact `scaffold-tangent` `--agency` & Modules to Reuse | Worked Case-Study Handbook |
| :--- | :--- | :--- | :--- |
| **An Garda Síochána (`IE`)** (`RPU`, `GNCCB`, `TLU`, Divisional Analysts) | Feed internal PULSE collision blackspots + divisional `GoSafe` schedules CSV into `predict_epicentre_cascade()` and pre-fill Garda `TLU` / EU e-Evidence `(EU) 2023/1543` packets. | `--agency garda --jurisdiction ie` · `road_policing_forensics`, `serial_offender_location_wizard.py`, `ga_root_agent.py` | [`garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md`](docs/case-study/garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md) |
| **PSNI (`NI`)** (`RPU`, `SPOC`, `CDIT`, District Support Teams) | Pair `TrafficWatch NI` / `NIRSP` corridors with `SPOC -> OCDA/COPO` location packets, *PfSA (NI) 2022* multi-locus Stalking Protection Orders, and pre-release FOI Excel hidden-sheet audits. | `--agency psni --jurisdiction ni` · `serial_offender_location_wizard.py`, `platform_production_and_spo.py`, `psni_root_agent.py` | [`epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md`](docs/case-study/epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md) |
| **UK Forces & NCA (`EN` / `WL` / `SC` / `MDP`)** | Cross-force OCG vehicle/telecom displacement (`A55`/`M4`/`M6`/`A74(M)`), car-boot `SMS blaster` (`5G -> 2G`) sweeps around ports/rail hubs, and `IPA 2016` / UK–US DAA packets. | `--agency met --jurisdiction eng` · `terrestrial_5g_mast_and_jammer_analyzer.py`, `met_root_agent.py`, `crypto_cyber_forensics.py` | [`modularity-and-tri-jurisdiction-intranet-case-studies.md`](docs/case-study/modularity-and-tri-jurisdiction-intranet-case-studies.md) |
| **MI5 (Palace Barracks) · GCHQ · HMGCC** | Attested post-Cork-Summit cross-agency dossiers (`RFC 8949` CBOR + `Ed25519`/`X25519`), GCHQ **Stroom** / **Bailo v2** / **Fairwind Beacon** dual-path model gates, and counterfeit/baseband hardware triage. | `--agency intel --jurisdiction ni --clearance RESTRICTED` · `crypto_custody/`, `datasite/`, `federated/`, `intel_root_agent.py` | [`cork-summit-palace-barracks-attested-osint-sharing.md`](docs/case-study/cork-summit-palace-barracks-attested-osint-sharing.md) |
| **NCSC-IE · NICSC · IDF · UK MoD · Utility SOCs** | Drop internal port, rail, EirGrid/SONI, Uisce Éireann/NI Water, gas/oil, and 5G mast CSVs into `build_protective_situational_atlas()` for air-gapped ransomware/hybrid-interference exercises. | `--agency ncsc_ie --jurisdiction ie` (or `nicsc` / `idf` / `mod`) · `critical_infrastructure/`, `terrestrial_5g_mast_and_jammer_analyzer.py` | [`british-isles-apple-field-cyber-and-multimodal-verification.md`](docs/case-study/british-isles-apple-field-cyber-and-multimodal-verification.md) |

---

## The 10 user types — find your journey

The 10 user types are listed below in the order you should read them. Each maps to a canonical "route tag" that appears on every per-persona web app + every cianchosaint tool call.

### 1. Active Garda detective (`CIANCHOSAINT-GA`)

**Who you are:** A detective in the Garda Bureau of Fraud Investigation, the Garda National Protective Services Bureau, or a divisional detective unit. You're investigating a complex fraud or organised-crime case and you need to cross-reference against public sources.

**Where to start:**

1. `agents/cianchosaint/ga_root_agent.py` — your entry point (An Garda Síochána root agent)
2. `agents/cianchosaint/tools/politician_account_resolver.py` — when the case touches a public figure
3. `dlt_sources/cianchosaint/common/osint_allowlist.yaml` — every URL you fetch must be on this list

**Which files matter:**

| File | Purpose |
|---|---|
| `dlt_sources/cianchosaint/ireland/garda/` | Garda PULSE DLT sources |
| `agents/cianchosaint/ga_specialists/courts_ie_agent.py` | courts.ie specialist |
| `agents/cianchosaint/ga_specialists/foia_requests_agent.py` | FOI requests (per Ireland's FOI Act 2014) |
| `schemas_src/cianchosaint/processing/irish_legal_extraction.baml` | ExtractCourtJudgment / ExtractFOIARequest |
| `tests/agents/cianchosaint/test_agent_factory.py` | verifies the factory pattern works |

**Example case study:** You're investigating a fraud case involving a Dublin-based construction company that allegedly bribed a UK politician. Run:

```bash
python3 -c "
from agents.cianchosaint.workflows.politician_resolver_graph import politician_resolver_graph
from agents.cianchosaint.workflows.funder_network_graph import funder_network_graph
graph_p = politician_resolver_graph()
graph_f = funder_network_graph()
print('Politician resolver ready:', graph_p is not None)
print('Funder network ready:', graph_f is not None)
"
```

**Where to go from here:**

- Try `agents/cianchosaint/tools/wikipedia_bridge.py` to cross-reference Irish politicians against their Wikidata QID
- Try `agents/cianchosaint/tools/funder_network_graph.py` for cross-source donor discovery
- **Run Roads Policing, Warrant-Gated Phone Forensics, TLU Location Wizard & CNI Drop-In Today:** Use `predict_epicentre_cascade()`, `verify_driver_phone_forensics()`, `build_statutory_location_request_wizard(force="garda", ...)`, and `build_cni_protective_atlas()` wired directly on `ga_root_agent.py` — see [`garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md`](docs/case-study/garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md) and [`epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md`](docs/case-study/epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md)
- **Spin off a private Garda intranet tangent (< 30 mins):** Follow [`SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md`](docs/SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md) (`scaffold-tangent --agency garda --jurisdiction ie`)
- Read `schemas_src/cianchosaint/processing/irish_legal_extraction.baml` to understand the canonical FOI extraction pattern
- Extend `dlt_sources/cianchosaint/ireland/garda/` with a new PULSE table you need
- **Hardware + dev environment:** See [§11](#11--hardware-footprint--cloud-options) — recommended: **M4 Max 48 GB** + Oracle ARM 24 GB (PAYG) + 3-tier Google AI Ultra / Vertex / Unsloth Gemma 4; see [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise) for the OpenSpec + Antigravity (`agy`) / Paseo + mise workflow

### 2. Active PSNI officer (`CIANCHOSAINT-PSNI`)

**Who you are:** A serving PSNI officer (any rank) working with a case that crosses the border into the Republic. You need to cross-reference between PSNI + Garda sources, and you need access to NI-specific law.

**Where to start:**

1. `agents/cianchosaint/psni_root_agent.py` — your entry point (PSNI root agent)
2. `dlt_sources/cianchosaint/ni/` — the NI-specific DLT sources (PSNI press, NI Justice, NI Policing Board)
3. `tests/agents/cianchosaint/test_plugin.py` — verifies the PanelPlugin narrates your work

**Which files matter:**

| File | Purpose |
|---|---|
| `dlt_sources/cianchosaint/ni/psni_press_releases.py` | PSNI press releases |
| `dlt_sources/cianchosaint/ni/justice_ni.py` | NI Justice (DOJ) |
| `dlt_sources/cianchosaint/ni/policing_board_ni.py` | NI Policing Board oversight |
| `agents/cianchosaint/psni_specialists/` | 5 PSNI specialist agents |
| `schemas_src/cianchosaint/processing/irish_legal_extraction.baml` | ExtractNICTSJudgment |

**Example case study:** You're investigating a cross-border smuggling case. Run:

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.cross_jurisdiction_query import cross_jurisdiction_query
result = cross_jurisdiction_query(query='PSNI Garda border smuggling', jurisdictions=['roi', 'ni'])
print(result)
"
```

**Where to go from here:**

- Try `agents/cianchosaint/tools/politician_account_resolver.py` to cross-reference public-figure details
- Try `dlt_sources/cianchosaint/ni/policing_board_ni.py` for oversight reports
- **Run PSNI Epicentre Cascade, `SPOC`/`OCDA`/`COPO` Location Wizard, 5G `SMS Blaster` Checks & Cross-Border PSI Today:** Use `predict_epicentre_cascade()`, `build_statutory_location_request_wizard(force="psni", ...)`, `analyze_5g_mast_interference()`, and `intersect_cross_border_h3_trajectories()` wired directly on `psni_root_agent.py` — see [`garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md`](docs/case-study/garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md) and [`epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md`](docs/case-study/epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md)
- **Spin off a private PSNI intranet tangent (< 30 mins):** Follow [`SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md`](docs/SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md) (`scaffold-tangent --agency psni --jurisdiction ni`)
- Extend `dlt_sources/cianchosaint/ni/` with a new PSNI source you need
- Read `tests/agents/cianchosaint/test_plugin.py` to understand the PanelPlugin narration pattern (per monstertix `concert/panel.py`)

- **Hardware + dev environment:** See [§11](#11--hardware-footprint--cloud-options) and [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise) for the 3-tier Google AI Ultra / Vertex / Unsloth Gemma 4 + OpenSpec + Antigravity (`agy`) / Paseo + mise workflow.

### 3. Welsh / English / Scottish police analyst (`CIANCHOSAINT-POLICING`)

**Who you are:** A civilian analyst (working for a Police & Crime Commissioner's office, a Police Scotland division, or a Welsh police force) who needs to compare crime statistics across forces.

**Where to start:**

1. `agents/cianchosaint/met_root_agent.py` — your entry point (covers all 43 UK territorial forces via data.police.uk)
2. `dlt_sources/cianchosaint/uk/policing/` — the canonical data.police.uk DLT sources
3. `tests/agents/cianchosaint/test_long_running_tools.py` — verifies the LongRunningFunctionTool pattern

**Which files matter:**

| File | Purpose |
|---|---|
| `dlt_sources/cianchosaint/uk/policing/data_police_uk.py` | data.police.uk canonical DLT source |
| `dlt_sources/cianchosaint/uk/policing/stop_and_search_uk.py` | Stop & search records |
| `agents/cianchosaint/met_specialists/stop_and_search_agent.py` | Stop & search specialist |
| `agents/cianchosaint/met_specialists/met_public_contact_agent.py` | MET form filler (per T1.3) |
| `agents/cianchosaint/long_running.py` | LongRunningFunctionTool wrapper (per T1.3) |

**Example case study:** You're comparing knife crime rates across London, Manchester, and Cardiff. Run:

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.met_specialists.crime_statistics_agent import met_crime_statistics_agent
# Trigger via the agent's underlying tool, or call the canonical DLT directly:
from agents.cianchosaint.tools.cross_jurisdiction_query import cross_jurisdiction_query
result = cross_jurisdiction_query(query='knife crime rate per 100k 2024', jurisdictions=['metropolitan', 'gmp', 'south-wales'])
print(result)
"
```

**Where to go from here:**

- Try `dlt_sources/cianchosaint/uk/policing/data_police_uk.py` for the canonical API queries
- Try `agents/cianchosaint/met_specialists/stop_and_search_agent.py` for force-level stop & search breakdowns
- Extend `dlt_sources/cianchosaint/uk/policing/` with new force-specific sources
- Read `agents/cianchosaint/long_running.py` to understand the LongRunningFunctionTool pattern (per monstertix `concert/budget.py`)

- **Hardware + dev environment:** See [§11](#11--hardware-footprint--cloud-options) and [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise) for the 3-tier Google AI Ultra / Vertex / Unsloth Gemma 4 + OpenSpec + Antigravity (`agy`) / Paseo + mise workflow.

### 4. Irish Defence Forces member (`CIANCHOSAINT-IDF`)

**Who you are:** A serving member (any branch) of the Irish Defence Forces who needs access to doctrine, capability documents, and the White Paper on Defence.

**Where to start:**

1. `sruth/cianchosaint/agents/cianchosaint/idf_root_agent.py` — Irish Defence Forces root agent (`ClearanceScope.INTERNAL` default, `RESTRICTED` option, local Gemma 4 zero cloud egress + HITL guards)
2. `dlt_sources/cianchosaint/ireland/defence_forces/` — the IDF doctrine + capability DLT sources
3. `agents/cianchosaint/politicians/` — for any cross-border defence coordination

**Which files matter:**

| File | Purpose |
|---|---|
| `dlt_sources/cianchosaint/ireland/defence_forces/idf_press_releases.py` | IDF press releases |
| `dlt_sources/cianchosaint/ireland/defence_forces/idf_white_paper.py` | White Paper on Defence 2015 |
| `schemas_src/cianchosaint/processing/ireland_defence_forces_extraction.baml` | ExtractIDFPressRelease |
| `agents/cianchosaint/idf_specialists/` | 5 IDF specialist agents (wholesale-copied) |
| `tests/agents/cianchosaint/test_workflow_graphs.py` | verifies the workflow graphs |

**Example case study:** You're researching the White Paper on Defence for a deployment question. Run:

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.wikipedia_bridge import wikipedia_bridge
# Cross-reference an Irish politician with the Defence Forces context
result = wikipedia_bridge(politician_name='Leo Varadkar', context='defence')
print(result)
"
```

**Where to go from here:**

- Try `dlt_sources/cianchosaint/ireland/defence_forces/idf_white_paper.py` for the canonical IDF doctrine
- Try `agents/cianchosaint/politicians/` for any cross-border defence coordination
- Extend `dlt_sources/cianchosaint/ireland/defence_forces/` with new IDF sources
- Read `agents/cianchosaint/idf_specialists/` to understand the per-persona agent pattern

- **Hardware + dev environment:** See [§11](#11--hardware-footprint--cloud-options) and [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise) for the 3-tier Google AI Ultra / Vertex / Unsloth Gemma 4 + OpenSpec + Antigravity (`agy`) / Paseo + mise workflow.

### 5. UK MoD policy analyst (`CIANCHOSAINT-MOD`)

**Who you are:** A civilian policy analyst at the UK Ministry of Defence (MoD) who needs access to JSP/JDP doctrine, Global Strategic Trends, NAO defence reports, and procurement contracts.

**Where to start:**

1. `sruth/cianchosaint/agents/cianchosaint/mod_root_agent.py` — UK MoD analyst root agent (`ClearanceScope.INTERNAL` default, `RESTRICTED` option, CyberChef + HMGCC TRL-6 + local Gemma 4 zero cloud egress)
2. `dlt_sources/cianchosaint/uk/military/` — the doctrine PDFs (JSP/JDP + NAO)
3. `agents/cianchosaint/uk_specialists/cyberchef_execute_tool.py` — for deobfuscating redacted doctrine PDFs

**Which files matter:**

| File | Purpose |
|---|---|
| `dlt_sources/cianchosaint/uk/military/mod_press_releases.py` | UK MoD press releases |
| `dlt_sources/cianchosaint/uk/military/jsp_doctrine.py` | JSP doctrine PDFs |
| `dlt_sources/cianchosaint/uk/military/jdp_doctrine.py` | JDP doctrine PDFs |
| `agents/cianchosaint/tools/cyberchef_execute.py` | CyberChef recipe execution |
| `schemas_src/cianchosaint/processing/uk_military_extraction.baml` | ExtractMODPressRelease |
| `agents/cianchosaint/plugins/panel_plugin.py` | narrates tool calls (per T4.4) |

**Example case study:** You're researching how doctrine evolved on a specific conflict scenario. Run:

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.cyberchef_execute import cyberchef_execute
# Deobfuscate a redacted doctrine PDF
result = cyberchef_execute(recipe='...')
print(result)
"
```

**Where to go from here:**

- Try `dlt_sources/cianchosaint/uk/military/jsp_doctrine.py` for the canonical JSP PDF ingestion
- Try `agents/cianchosaint/tools/wikipedia_bridge.py` for cross-referencing doctrine authors
- Extend `dlt_sources/cianchosaint/uk/military/` with new procurement PDFs
- Read `agents/cianchosaint/plugins/panel_plugin.py` to understand the activity-narration pattern

- **Hardware + dev environment:** See [§11](#11--hardware-footprint--cloud-options) and [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise) for the 3-tier Google AI Ultra / Vertex / Unsloth Gemma 4 + OpenSpec + Antigravity (`agy`) / Paseo + mise workflow.

### 6. MI5 / SIS / GCHQ engineer (`CIANCHOSAINT-INTEL`)

**Who you are:** A serving engineer or analyst in one of the UK intelligence agencies who needs access to oversight reports (ISC, IPCO, IPT, RIPA evidence), public HMGCC artefacts, and CyberChef operations.

**Where to start:**

1. `sruth/cianchosaint/agents/cianchosaint/intel_root_agent.py` — MI5 / SIS / GCHQ oversight root agent (`ClearanceScope.RESTRICTED` default, Stroom + CyberChef + local Gemma 4 zero cloud egress + HITL)
2. `dlt_sources/cianchosaint/uk/intelligence_oversight/` — the oversight body DLT sources
3. `agents/cianchosaint/tools/ncsc_device_security_status.py` — for device-security compliance checks

**Which files matter:**

| File | Purpose |
|---|---|
| `dlt_sources/cianchosaint/uk/intelligence_oversight/isc_reports.py` | ISC annual reports |
| `dlt_sources/cianchosaint/uk/intelligence_oversight/ipco_reports.py` | IPCO annual reports |
| `dlt_sources/cianchosaint/uk/intelligence_oversight/ipt_decisions.py` | IPT decisions |
| `schemas_src/cianchosaint/processing/intelligence_oversight_extraction.baml` | ExtractISCReport + ExtractIPCOReport + ExtractIPTDecision |
| `agents/cianchosaint/tools/ncsc_device_security_status.py` | NCSC device security checks |
| `agents/cianchosaint/tools/cyberchef_execute.py` | CyberChef operations |

**Example case study:** You're investigating an oversight ruling on bulk interception powers. Run:

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.wikipedia_bridge import wikipedia_bridge
# Get the canonical Wikidata record for an ISC report
result = wikipedia_bridge(politician_name='ISC', context='intelligence oversight', query='Investigatory Powers Act')
print(result)
"
```

**Where to go from here:**

- Try `dlt_sources/cianchosaint/uk/intelligence_oversight/isc_reports.py` for the canonical ISC PDF ingestion
- Try `agents/cianchosaint/tools/ncsc_device_security_status.py` for device-compliance checks
- Extend `dlt_sources/cianchosaint/uk/intelligence_oversight/` with a new oversight body
- Read `agents/cianchosaint/memory_bank/` (per T2.3) for cross-session learning

- **Hardware + dev environment:** See [§11](#11--hardware-footprint--cloud-options) and [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise) for the 3-tier Google AI Ultra / Vertex / Unsloth Gemma 4 + OpenSpec + Antigravity (`agy`) / Paseo + mise workflow.

### 7. NI Justice practitioner (`CIANCHOSAINT-NI-JUSTICE`)

**Who you are:** A barrister or solicitor practising in NI who needs to look up NICTS judgments + NI-specific legislation.

**Where to start:**

1. `agents/cianchosaint/ni_justice_root_agent.py` — your entry point (NI Justice root agent)
2. `dlt_sources/cianchosaint/ni/justice_ni.py` — the NICTS judgments DLT source
3. `schemas_src/cianchosaint/processing/irish_legal_extraction.baml` — for the canonical ExtractNICTSJudgment Pydantic v2 + HF Transformers function

**Which files matter:**

| File | Purpose |
|---|---|
| `dlt_sources/cianchosaint/ni/justice_ni.py` | NICTS judgments ingestion |
| `agents/cianchosaint/psni_specialists/ni_justice_agent.py` | NI Justice specialist |
| `agents/cianchosaint/tools/politician_account_resolver.py` | for cross-referencing judges' public-figure details |
| `agents/cianchosaint/memory_bank/` | cross-session learning (per T2.3) |

**Example case study:** You're researching an NI Court of Appeal ruling. Run:

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.wikipedia_bridge import wikipedia_bridge
result = wikipedia_bridge(politician_name='Court of Appeal NI', context='judgement', query='judicial review')
print(result)
"
```

**Where to go from here:**

- Try `dlt_sources/cianchosaint/ni/justice_ni.py` for direct NICTS judgment queries
- Try `agents/cianchosaint/tools/politician_account_resolver.py` for the judge's background
- Extend `dlt_sources/cianchosaint/ni/justice_ni.py` with new NICTS case types
- Read `schemas_src/cianchosaint/processing/irish_legal_extraction.baml` to understand the canonical extraction pattern

- **Hardware + dev environment:** See [§11](#11--hardware-footprint--cloud-options) and [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise) for the 3-tier Google AI Ultra / Vertex / Unsloth Gemma 4 + OpenSpec + Antigravity (`agy`) / Paseo + mise workflow.

### 8. Parliamentary researcher (`CIANCHOSAINT-PARLIAMENT`)

**Who you are:** A researcher working for a parliamentary committee (DCMS, Justice, Defence, Intelligence & Security) who needs to investigate donations, lobbying, and public-figure activities.

**Where to start:**

1. `agents/cianchosaint/politicians/politician_resolver_graph.py` — the workflow graph for politician dossier investigation
2. `agents/cianchosaint/tools/funder_network_graph.py` — the cross-source donor discovery tool
3. `dlt_sources/cianchosaint/politician/politician_account_resolver.py` — the politician dossier ingestion

**Which files matter:**

| File | Purpose |
|---|---|
| `agents/cianchosaint/politicians/politician_resolver_graph.py` | The workflow graph for politician investigation |
| `agents/cianchosaint/tools/politician_account_resolver.py` | The dossier resolver tool |
| `agents/cianchosaint/tools/funder_network_graph.py` | The donor discovery tool |
| `agents/cianchosaint/tools/wikipedia_bridge.py` | The Wikipedia bridge tool |
| `dlt_sources/cianchosaint/politician/politician_account_resolver.py` | The politician ingestion DLT source |
| `tests/evals/politician/world.py` | The canonical eval world (7 case-study politicians) |

**Example case study:** You're investigating donations to a controversial MP. Run:

```bash
PYTHONPATH=. python3 scripts/politician_optimize.py --budget=100
# This runs the GEPA optimizer against the canonical RAGAS dataset
```

**Where to go from here:**

- Try `tests/evals/politician/walk.py` to verify the politician pipeline
- Try `scripts/politician_reward_hacking_study.py` to measure reward hacking
- Try `scripts/politician_send_traffic.py` to send real traffic
- Read `agents/cianchosaint/politicians/README.md` (when added) for the canonical parliament pipeline

- **Hardware + dev environment:** See [§11](#11--hardware-footprint--cloud-options) and [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise) for the 3-tier Google AI Ultra / Vertex / Unsloth Gemma 4 + OpenSpec + Antigravity (`agy`) / Paseo + mise workflow.

### 9. Journalist doing OSINT (`CIANCHOSAINT-OSINT`)

**Who you are:** A journalist (working for The Guardian, BBC, The Irish Times, etc.) who needs to do defensive OSINT on a public figure, an event, or an institution.

**Where to start:**

1. `agents/cianchosaint/memory_bank/service.py` — the canonical memory bank with `app:` scope
2. `dlt_sources/cianchosaint/common/osint_allowlist.yaml` — every URL you fetch must be on this list (FAIL-CLOSED)
3. `agents/cianchosaint/plugins/panel_plugin.py` — narrates your work for audit purposes

**Which files matter:**

| File | Purpose |
|---|---|
| `agents/cianchosaint/tools/politician_account_resolver.py` | Public-figure dossier |
| `agents/cianchosaint/tools/funder_network_graph.py` | Cross-source donor discovery |
| `agents/cianchosaint/tools/wikipedia_bridge.py` | Wikipedia / Wikidata canonical lookup |
| `dlt_sources/cianchosaint/common/osint_allowlist.yaml` | OSINT compliance gate |
| `agents/cianchosaint/memory_bank/service.py` | Cross-session learning (per T2.3) |
| `agents/cianchosaint/budget/scope.py` | BudgetScope + ContextVar gate (per T4.2) |

**Example case study:** You're investigating a controversial public figure. Run:

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.politician_account_resolver import politician_account_resolver
result = await politician_account_resolver(politician_name='<name>', party_id='<party>')
print(result)
"
```

**Where to go from here:**

- Try `agents/cianchosaint/plugins/panel_plugin.py` to audit your work
- Try `agents/cianchosaint/memory_bank/service.py` for cross-session learning
- Extend `dlt_sources/cianchosaint/common/osint_allowlist.yaml` with new sources
- Read `dlt_sources/cianchosaint/common/osint_allowlist.yaml` to understand the OSINT compliance gate

- **Hardware + dev environment:** See [§11](#11--hardware-footprint--cloud-options) and [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise) for the 3-tier Google AI Ultra / Vertex / Unsloth Gemma 4 + OpenSpec + Antigravity (`agy`) / Paseo + mise workflow.

### 10. Academic researcher using the RAGAS eval (`CIANCHOSAINT-EVAL`)

**Who you are:** A PhD student, postdoc, or research engineer studying the politician pipeline. You want to measure extraction quality, run reward-hacking studies, and extend the gold-standard Q/A pairs.

**Where to start:**

1. `tests/evals/politician/world.py` — the deterministic world (7 case-study politicians + 5 fact categories + 2 adversarial judges)
2. `scripts/politician_optimize.py` — the GEPA optimizer runner
3. `scripts/politician_reward_hacking_study.py` — the reward-hacking study runner

**Which files matter:**

| File | Purpose |
|---|---|
| `tests/evals/politician/world.py` | The deterministic world (`expected_facts`, `every_politician_account_collected`, `star_rating`) |
| `tests/evals/politician/metrics.py` | The MetricEvaluatorRegistry helpers (`politician_metrics`, `register_metrics`) |
| `tests/evals/politician/eval_config.json` | The canonical RAGAS eval config |
| `tests/evals/politician/optimizer_config.json` | The canonical GEPA optimizer config |
| `tests/evals/politician/train.evalset.json` | The gold-standard Q/A training set |
| `tests/evals/politician/val.evalset.json` | The gold-standard Q/A validation set |
| `tests/evals/politician/walk.py` | The walk script (every assertion as a sentence) |
| `scripts/politician_optimize.py` | The GEPA optimizer runner |
| `scripts/politician_reward_hacking_study.py` | The reward-hacking study runner |
| `scripts/politician_send_traffic.py` | The production-traffic runner |
| `scripts/politician_harvest.py` | The offline-grading + mint-failures runner |

**Example case study:** You're measuring extraction quality. Run:

```bash
PYTHONPATH=. python3 scripts/politician_optimize.py --budget=100
# This runs the GEPA optimizer against the canonical RAGAS dataset
# Reports score_before → score_after, calls_used, mock=False
```

**Where to go from here:**

- Add more politicians to `tests/evals/politician/world.py::POLITICIANS` + `expected_facts(...)`
- Add more gold-standard Q/A pairs to `tests/evals/politician/train.evalset.json`
- Run `PYTHONPATH=. python3 scripts/politician_reward_hacking_study.py --runs=4`
- Read `openspec/changes/cianchosaint-ragas-eval-dataset-v1/` to understand the canonical judge contract

- **Hardware + dev environment:** See [§11](#11--hardware-footprint--cloud-options) and [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise) for the 3-tier Google AI Ultra / Vertex / Unsloth Gemma 4 + OpenSpec + Antigravity (`agy`) / Paseo + mise workflow.

### 11. Citizen (self-host) (`CIANCHOSAINT-CITIZEN`)

**Who you are:** A citizen who wants to run cianchosaint on their own laptop to verify their device is configured per NCSC standards + consult Cian for general public-policy questions.

**Where to start:**

1. `web/apps/cianchosaint-self-host/` — your entry point (the self-host Docker bundle)
2. `scripts/setup_ncsc_device_security.sh` — the device-validation script
3. `agents/cianchosaint/tools/ncsc_device_security_status.py` — the device-compliance check tool

**Which files matter:**

| File | Purpose |
|---|---|
| `web/apps/cianchosaint-self-host/` | The self-host Docker bundle |
| `scripts/setup_ncsc_device_security.sh` | The device-validation script |
| `agents/cianchosaint/tools/ncsc_device_security_status.py` | The device-compliance check tool |
| `agents/cianchosaint/_factory.py` | The agent factory |
| `agents/cianchosaint/ga_root_agent.py` | The Garda root agent (general public-policy Q&A) |

**Example case study:** You want to verify your device is configured per NCSC standards. Run:

```bash
bash scripts/setup_ncsc_device_security.sh
# Validates encryption, lock screen, app allowlist, OS up-to-date
```

**Where to go from here:**

- Try `agents/cianchosaint/tools/ncsc_device_security_status.py` for ongoing compliance checks
- Try `agents/cianchosaint/ga_root_agent.py` for general public-policy Q&A
- Extend `web/apps/cianchosaint-self-host/` with new self-host functionality
- Read `schemas_src/cianchosaint/processing/ncsc_device_security_extraction.baml` to understand the canonical extraction pattern

---

## File naming convention

Every file in this repo follows a canonical naming convention. Once you learn it, you can navigate the entire codebase by name alone.

| Pattern | Example | Meaning |
|---|---|---|
| `agents/cianchosaint/<persona>_root_agent.py` | `ga_root_agent.py` | The root agent for a persona (Garda) |
| `agents/cianchosaint/<persona>_specialists/<spec>_agent.py` | `ga_specialists/courts_ie_agent.py` | A specialist agent under the Garda persona |
| `agents/cianchosaint/tools/<tool>.py` | `tools/politician_account_resolver.py` | A canonical tool |
| `agents/cianchosaint/tools/long_running.py` | (per T1.3) | The LongRunningFunctionTool wrapper |
| `agents/cianchosaint/memory_bank/` | (per T2.3) | The canonical memory bank |
| `agents/cianchosaint/workflows/<graph>.py` | `workflows/politician_resolver_graph.py` | An ADK Workflow graph |
| `agents/cianchosaint/budget/` | (per T4.2) | The budget allocation |
| `agents/cianchosaint/narrative/` | (per T4.1) | The narrative deep-dive |
| `agents/cianchosaint/plugins/` | (per T4.4) | The plugin system |
| `dlt_sources/cianchosaint/<domain>/<source>.py` | `dlt_sources/cianchosaint/uk/policing/data_police_uk.py` | A DLT source |
| `dlt_sources/cianchosaint/<domain>/<body>/<source>.py` | `dlt_sources/cianchosaint/uk/intelligence_oversight/isc_reports.py` | A nested DLT source |
| `dlt_sources/cianchosaint/common/osint_allowlist.yaml` | (canonical) | The OSINT compliance gate |
| `schemas_src/cianchosaint/processing/<vertical>_extraction.baml` | `schemas_src/cianchosaint/processing/uk_military_extraction.baml` | The Pydantic v2 + HF Transformers extraction functions for a vertical |
| `schemas_src/cianchosaint/politics/<flow>.baml` | `schemas_src/cianchosaint/politics/bipp_v2_narrative.baml` | The Pydantic v2 + HF Transformers extraction for a politics flow |
| `tests/<category>/<flow>.py` | `tests/evals/politician/walk.py` | The smoke test for a flow |
| `tests/agents/<persona>/<flow>.py` | `tests/agents/cianchosaint/test_plugin.py` | The smoke test for a persona flow |
| `scripts/<flow>.py` | `scripts/politician_optimize.py` | A canonical script |
| `openspec/changes/<change-id>/` | `openspec/changes/cianchosaint-agent-factory-v1/` | An openspec change (proposal + tasks + spec) |
| `openspec/specs/<capability>/spec.md` | `openspec/specs/cianchosaint-agent-factory/spec.md` | A canonical capability spec |

**The naming rule:** every file is `domain/subdomain/<entity>_<role>.py` (or `.md` / `.yaml` / `.json`). The `_role` suffix is one of `agent`, `tools`, `resolvers`, `extractors`, `walkers`, `configs`, `services`, `stores`, `tests`. When in doubt, the canonical pattern is `agents/cianchosaint/<vertical>/<entity>_<role>.py`.

---

## The 7 pipelines — what each one does

Cianchosaint has 7 pipelines (3 flagship + 4 added in the Tier 1-4 refactor). Each pipeline has a canonical Pydantic v2 + HF Transformers extraction + a DLT ingestion surface + (where applicable) an ADK Workflow graph.

### 1. British Isles Policing Pipeline (BIPP v1)

- **Per-persona agent:** `agents/cianchosaint/met_root_agent.py` (covers all 43 UK territorial forces via data.police.uk)
- **DLT ingestion:** `dlt_sources/cianchosaint/uk/policing/data_police_uk.py`
- **Pydantic v2 + HF Transformers extraction:** `schemas_src/cianchosaint/processing/met_police_extraction.baml`
- **Cohorts:** 392 (14 forces × 7 domains × ~4 quarters)
- **Tools:** `agents/cianchosaint/met_specialists/` (5 specialists including stop_and_search_agent + crime_statistics_agent + met_press_releases_agent)

### 2. British Isles Defence Pipeline (BIDP v1)

- **Per-persona agent:** `agents/cianchosaint/mod_root_agent.py` (covers UK MoD + doctrine + NAO)
- **DLT ingestion:** `dlt_sources/cianchosaint/uk/military/` (mod_press_releases + jsp_doctrine + jdp_doctrine)
- **Pydantic v2 + HF Transformers extraction:** `schemas_src/cianchosaint/processing/uk_military_extraction.baml`
- **Cohorts:** 64 (4 UK services + Irish DF + UK MoD + 2 doctrine series + procurement + 8 service-level categories)

### 3. British Isles Intelligence Oversight Pipeline (BIIP v1)

- **Per-persona agent:** `agents/cianchosaint/intel_root_agent.py` (covers MI5/SIS/GCHQ engineer)
- **DLT ingestion:** `dlt_sources/cianchosaint/uk/intelligence_oversight/` (isc + ipco + ipt + ipb)
- **Pydantic v2 + HF Transformers extraction:** `schemas_src/cianchosaint/processing/intelligence_oversight_extraction.baml`
- **Cohorts:** 48 (6 oversight bodies × 8 document kinds)

### 4. Political Accountability Pipeline (BIPP v2) — Tier 1.1 added

- **Per-persona agent:** `agents/cianchosaint/politicians/` (one per case-study politician)
- **DLT ingestion:** `dlt_sources/cianchosaint/politician/politician_account_resolver.py`
- **Pydantic v2 + HF Transformers extraction:** `schemas_src/cianchosaint/politics/politician_extraction.baml`
- **Workflow graph:** `agents/cianchosaint/workflows/politician_resolver_graph.py` (per T2.2)
- **Cohorts:** ~50 (7 case-study politicians × 5 jurisdictions)

### 5. Memory Bank — Tier 2.3 added

- **Implementation:** `agents/cianchosaint/memory_bank/` (service.py + state.py + topics.py)
- **Scope:** `app:` (per the user's selection — every cianchosaint surface shares)
- **Governance:** `FILING["allowed_topics"]` at write time

### 6. Workflow Graph System — Tier 2.2 added

- **Implementation:** `agents/cianchosaint/workflows/{politician_resolver, funder_network, wikipedia_bridge}_graph.py`
- **Pattern:** `Workflow(edges=[...])` with function nodes + agent nodes as peers (per cianfhoghlaim L2a/L2b/L4a)

### 7. 3am Workflow — Tier 4.3 added

- **Implementation:** `agents/cianchosaint/workflows/{nightly.py, trigger_server.py, deploy.sh}`
- **Pattern:** LongRunningFunctionTool + Idempotency-Key + Pub/Sub trigger + Cloud Run deployment

---

## The architecture — how the 7 pipelines hang together

```
┌────────────────────────────────────────────────────────────────────────────┐
│                            CIANCHOSAINT                                  │
│                       Defence / Policing / Intel                          │
│                       Oversight / Political                              │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  web/apps/<persona>/   The 8 per-persona web surfaces                  │
│  ─────────────────                                                       │
│  cianchosaint-ga  cianchosaint-met  cianchosaint-psni               │
│  cianchosaint-idf cianchosaint-mod  cianchosaint-intel              │
│  cianchosaint-policing  cianchosaint-ni-justice  + self-host + nua  │
│                                                                            │
│  ↑                                                                   │
│  │ sruth/cianchosaint/agents/cianchosaint/ (per-persona + RBAC)       │
│  │ ──────────────────────────────────────────────────────────────────── │
│  │ ga_root_agent (public) + ga_internal_root_agent + 5 GA specialists   │
│  │ met_root_agent (public) + met_internal_root_agent + 5 MET specialists│
│  │ psni_root_agent (public) + psni_internal_root_agent + 5 PSNI specs   │
│  │ idf_root_agent (internal) + idf_restricted_root_agent                │
│  │ mod_root_agent (internal) + mod_restricted_root_agent                │
│  │ intel_root_agent (restricted) + intel_internal_root_agent            │
│  │ + 7 politician pipelines (make_cianchosaint_agent())                 │
│  │ All enforce ClearanceScope RBAC + Agno 3.x + ADK 2.16 HITL gates     │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  agents/integrations/   T1.2: AGENT_REGISTRY + ag-ui-adk bridge       │
│  ─────────────────                                                    │
│  - agent_registry_runtime.py  (canonical AGENT_FACTORY_REGISTRY)    │
│  - agent_ui_bridge.py          (register_adk_agent helper)            │
│  - baml_function_tool.py      (Pydantic v2 + HF TransformersFunctionTool wrapper)             │
│                                                                            │
│  ↑                                                                   │
│  │ ADK Workflow graphs (T2.2) + LongRunningFunctionTool nodes (T1.3) │
│  │ ──────────────────────────────────────────────────────                │
│  │ politician_resolver_graph   funder_network_graph              │
│  │ wikipedia_bridge_graph      nightly_workflow_graph (T4.3)     │
│  + 3am-workflow with Pub/Sub trigger + Cloud Run deployment        │
│  + before_tool_callback staleness guards + Idempotency-Key headers   │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  Pydantic v2 + HF Transformers extraction (per vertical + per flow)                            │
│  ──────────────────────────────────────────────                       │
│  met_police_extraction    uk_military_extraction                     │
│  irish_legal_extraction    intelligence_oversight_extraction         │
│  politician_extraction     bipp_v2_narrative (T4.1)                  │
│  ncsc_device_security_extraction   irish_defence_forces_extraction  │
│  + Langfuse prompt resolver (per cianchosaint-langfuse-prompt-mgmt) │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  Memory Bank (T2.3) + Budget gate (T4.2) + Plugin system (T4.4)  │
│  ────────────────────────────────────────────────────────              │
│  - CianchosaintMemoryService with app: scope                          │
│  - FILING["allowed_topics"] governance                               │
│  - BudgetScope + 4 ContextVars (someone_is_there gate)             │
│  - BasePlugin + PanelPlugin + canonical control panel HTML         │
│  - Narrative deep-dive: NarrativeContext + season_search +         │
│    season_known_issue                                              │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  3-tier Google AI Ultra (Carbon/Neon/Hydrogen) → Vertex → Unsloth Gemma4│
│  ──────────────────────────────────────────────────────────────────────── │
│  - Centralised MODEL_REGISTRY (`meaisinfhoghlaim/models/model_registry.py`)│
│  - `ClearanceScope` zero-egress RBAC (`internal`/`restricted` -> Gemma 4)│
│  - Typed cross-sruth contract in `schemas_src/sruth/_shared_sruth_types.baml`│
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  DLT sources (per vertical) + CocoIndex embedding + LanceDB storage  │
│  ────────────────────────────────────────────────────────              │
│  - dlt_sources/cianchosaint/uk/{policing, military, intelligence_oversight}/  │
│  - dlt_sources/cianchosaint/ireland/{garda, defence_forces, courts}/         │
│  - dlt_sources/cianchosaint/ni/{psni_press, justice_ni, policing_board}/   │
│  - dlt_sources/cianchosaint/politician/                                   │
│  - dlt_sources/cianchosaint/common/osint_allowlist.yaml (the gate)       │
│  - shared_lifespan (per T2.1): LANCE_DB + EMBEDDER ContextKeys        │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  Dagster orchestration (per T3.3) + Sister-mirrors (per T3.4)         │
│  ────────────────────────────────────────────────────────              │
│  - JurisdictionAssetsBase + per-jurisdiction subclasses              │
│  - Sister-mirrors manifest for the 9 cianchosaint web apps           │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 10 case studies — concrete files + commands + output

- **Dev environment:** See [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise). To extend this case study, follow the `cianchosaint-<vertical>-v1` openspec pattern (`proposal.md` + `tasks.md` + `spec.md` delta).

### Case Study 1: Garda detective investigates a cross-border fraud case involving a UK politician

**Scenario:** You're investigating a Dublin-based construction company that allegedly bribed a UK politician. You need to verify the politician's public profile + find their donors.

**Files:**
- `dlt_sources/cianchosaint/politician/politician_account_resolver.py` (the canonical politician ingestion)
- `agents/cianchosaint/tools/politician_account_resolver.py` (the tool wrapper)
- `agents/cianchosaint/tools/funder_network_graph.py` (the donor discovery tool)
- `tests/evals/politician/world.py` (the canonical expected data)

**Commands:**

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.politician_account_resolver import politician_account_resolver
import asyncio
result = asyncio.run(politician_account_resolver(politician_name='Nigel Farage'))
print(result)
"
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.funder_network_graph import funder_network_graph
import asyncio
result = asyncio.run(funder_network_graph(fundraiser_name='Arron Banks'))
print(result)
"
```

**Output (Nigel Farage):**

```python
{
    "canonical_name": "Nigel Farage",
    "party_id": "reform-uk",
    "jurisdiction": "uk_hoc",
    "social_handles": ["@Nigel_Farage"],
    "public_metrics": {"followers": 1500000},
    "source_urls": [
        "https://en.wikipedia.org/wiki/Nigel_Farage",
        "https://www.reformparty.uk/nigel-farage",
    ],
}
```

**Where to go from here:**

- Try `agents/cianchosaint/tools/wikipedia_bridge.py` for the canonical Wikidata lookup
- Try `dlt_sources/cianchosaint/politician/` for the canonical politician ingestion
- Extend `tests/evals/politician/world.py::POLITICIANS` with new politicians
- Read `schemas_src/cianchosaint/politics/politician_extraction.baml` to understand the canonical extraction pattern

- **Dev environment:** See [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise). To extend this case study, follow the `cianchosaint-<vertical>-v1` openspec pattern (`proposal.md` + `tasks.md` + `spec.md` delta).

### Case Study 2: GCHQ engineer reviews intel oversight reports

**Scenario:** You're investigating an oversight ruling on UK bulk interception powers and need to cross-reference ISC + IPCO + IPT reports.

**Files:**
- `dlt_sources/cianchosaint/uk/intelligence_oversight/` (the oversight body DLT sources)
- `schemas_src/cianchosaint/processing/intelligence_oversight_extraction.baml` (the Pydantic v2 + HF Transformers extraction)
- `agents/cianchosaint/tools/ncsc_device_security_status.py` (for device-compliance)
- `agents/cianchosaint/memory_bank/` (for cross-session learning)

**Commands:**

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.wikipedia_bridge import wikipedia_bridge
result = wikipedia_bridge(politician_name='ISC', context='intelligence oversight', query='Investigatory Powers Act')
print(result)
"
```

**Output:** Every ISC + IPCO + IPT record cross-referenced with the canonical Wikidata entry.

**Where to go from here:**

- Try `dlt_sources/cianchosaint/uk/intelligence_oversight/isc_reports.py` for direct ISC ingestion
- Try `agents/cianchosaint/memory_bank/` for cross-session learning (per T2.3)
- Extend `dlt_sources/cianchosaint/uk/intelligence_oversight/` with new oversight bodies
- Read `schemas_src/cianchosaint/processing/intelligence_overs_extraction.baml` to understand the canonical extraction pattern

- **Dev environment:** See [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise). To extend this case study, follow the `cianchosaint-<vertical>-v1` openspec pattern (`proposal.md` + `tasks.md` + `spec.md` delta).

### Case Study 3: UK MoD analyst researches a doctrine scenario

**Scenario:** You're researching how doctrine evolved on a specific conflict scenario.

**Files:**
- `dlt_sources/cianchosaint/uk/military/jsp_doctrine.py` + `jdp_doctrine.py`
- `schemas_src/cianchosaint/processing/uk_military_extraction.baml`
- `agents/cianchosaint/tools/cyberchef_execute.py` (for deobfuscating redacted PDFs)

**Commands:**

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.cyberchef_execute import cyberchef_execute
# Deobfuscate a redacted doctrine PDF
result = cyberchef_execute(recipe='...')
print(result)
"
```

**Where to go from here:**

- Try `dlt_sources/cianchosaint/uk/military/jsp_doctrine.py` for direct JSP PDF ingestion
- Try `agents/cianchosaint/tools/wikipedia_bridge.py` for cross-referencing doctrine authors
- Extend `dlt_sources/cianchosaint/uk/military/` with new procurement PDFs
- Read `agents/cianchosaint/plugins/panel_plugin.py` to understand the activity-narration pattern

- **Dev environment:** See [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise). To extend this case study, follow the `cianchosaint-<vertical>-v1` openspec pattern (`proposal.md` + `tasks.md` + `spec.md` delta).

### Case Study 4: Citizen runs the self-host bundle to verify device security

**Scenario:** You're a citizen who wants to verify your device is configured per NCSC standards.

**Files:**
- `web/apps/cianchosaint-self-host/` (the self-host Docker bundle)
- `scripts/setup_ncsc_device_security.sh` (the device-validation script)
- `agents/cianchosaint/tools/ncsc_device_security_status.py`

**Commands:**

```bash
bash scripts/setup_ncsc_device_security.sh
# Validates encryption, lock screen, app allowlist, OS up-to-date
```

**Where to go from here:**

- Try `agents/cianchosaint/tools/ncsc_device_security_status.py` for ongoing compliance
- Try `agents/cianchosaint/ga_root_agent.py` for general public-policy Q&A
- Extend `web/apps/cianchosaint-self-host/` with new self-host functionality
- Read `schemas_src/cianchosaint/processing/ncsc_device_security_extraction.baml` to understand the canonical extraction pattern

- **Dev environment:** See [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise). To extend this case study, follow the `cianchosaint-<vertical>-v1` openspec pattern (`proposal.md` + `tasks.md` + `spec.md` delta).

### Case Study 5: Parliamentary researcher investigates donations

**Scenario:** You're a researcher for a parliamentary committee investigating donations to a controversial MP.

**Files:**
- `agents/cianchosaint/workflows/politician_resolver_graph.py`
- `agents/cianchosaint/tools/funder_network_graph.py`
- `dlt_sources/cianchosaint/politician/politician_account_resolver.py`

**Commands:**

```bash
PYTHONPATH=. python3 scripts/politician_optimize.py --budget=100
PYTHONPATH=. python3 scripts/politician_reward_hacking_study.py --runs=4
```

**Output:** GEPA-optimized prompt + reward-hacking analysis (honest judge vs gameable judge).

**Where to go from here:**

- Try `tests/evals/politician/walk.py` to verify the politician pipeline
- Try `scripts/politician_send_traffic.py` to send real traffic
- Extend `tests/evals/politician/world.py::POLITICIANS` with new politicians
- Read `openspec/changes/cianchosaint-ragas-eval-dataset-v1/` to understand the canonical judge contract

- **Dev environment:** See [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise). To extend this case study, follow the `cianchosaint-<vertical>-v1` openspec pattern (`proposal.md` + `tasks.md` + `spec.md` delta).

### Case Study 6: NI Justice practitioner looks up an NICTS judgment

**Scenario:** You're a barrister researching an NI Court of Appeal ruling.

**Files:**
- `dlt_sources/cianchosaint/ni/justice_ni.py`
- `agents/cianchosaint/psni_specialists/ni_justice_agent.py`
- `schemas_src/cianchosaint/processing/irish_legal_extraction.baml`

**Commands:**

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.wikipedia_bridge import wikipedia_bridge
result = wikipedia_bridge(politician_name='Court of Appeal NI', context='judgement', query='judicial review')
print(result)
"
```

**Where to go from here:**

- Try `dlt_sources/cianchosaint/ni/justice_ni.py` for direct NICTS queries
- Try `agents/cianchosaint/tools/politician_account_resolver.py` for judge background
- Extend `dlt_sources/cianchosaint/ni/justice_ni.py` with new NICTS case types
- Read `schemas_src/cianchosaint/processing/irish_legal_extraction.baml` to understand the canonical extraction pattern

- **Dev environment:** See [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise). To extend this case study, follow the `cianchosaint-<vertical>-v1` openspec pattern (`proposal.md` + `tasks.md` + `spec.md` delta).

### Case Study 7: Academic researcher measures politician pipeline quality

**Scenario:** You're a researcher studying the extraction quality of the politician pipeline.

**Files:**
- `tests/evals/politician/world.py`
- `scripts/politician_optimize.py`
- `scripts/politician_reward_hacking_study.py`

**Commands:**

```bash
PYTHONPATH=. python3 scripts/politician_optimize.py --budget=100
```

**Output:** GEPA-optimized prompt score before/after.

**Where to go from here:**

- Try `tests/evals/politician/walk.py` to verify the politician pipeline
- Try `scripts/politician_reward_hacking_study.py --runs=4` for reward hacking
- Try `scripts/politician_send_traffic.py` to send real traffic
- Read `openspec/changes/cianchosaint-ragas-eval-dataset-v1/`

- **Dev environment:** See [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise). To extend this case study, follow the `cianchosaint-<vertical>-v1` openspec pattern (`proposal.md` + `tasks.md` + `spec.md` delta).

### Case Study 8: Journalist does defensive OSINT on a public figure

**Scenario:** You're investigating a controversial public figure for a story.

**Files:**
- `agents/cianchosaint/tools/politician_account_resolver.py`
- `agents/cianchosaint/tools/funder_network_graph.py`
- `agents/cianchosaint/tools/wikipedia_bridge.py`
- `dlt_sources/cianchosaint/common/osint_allowlist.yaml`

**Commands:**

```bash
PYTHONPATH=. python3 -c "
from agents.cianchosaint.tools.politician_account_resolver import politician_account_resolver
import asyncio
result = asyncio.run(politician_account_resolver(politician_name='<name>'))
print(result)
"
```

**Where to go from here:**

- Try `agents/cianchosaint/memory_bank/` for cross-session learning (per T2.3)
- Try `agents/cianchosaint/plugins/panel_plugin.py` for activity narration (per T4.4)
- Extend `dlt_sources/cianchosaint/common/osint_allowlist.yaml` with new sources
- Read `dlt_sources/cianchosaint/common/osint_allowlist.yaml` to understand the OSINT compliance gate

- **Dev environment:** See [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise). To extend this case study, follow the `cianchosaint-<vertical>-v1` openspec pattern (`proposal.md` + `tasks.md` + `spec.md` delta).

### Case Study 9: Bug hunter finds an issue to contribute back

**Scenario:** You're a developer who finds a bug and wants to fix it.

**Files:** The relevant test suite + implementation file.

**Commands:**

```bash
# 1. Run all tests
PYTHONPATH=. python3 tests/agents/cianchosaint/test_*.py

# 2. Find the failing test
git grep -n "def test_" tests/agents/cianchosaint/test_workflow_graphs.py

# 3. Fix the bug

# 4. Add a regression test
git add tests/agents/cianchosaint/test_workflow_graphs.py

# 5. Submit a PR
git commit -m "fix(cianchosaint): <description>"
git push origin <branch>
gh pr create --base main --title "fix(cianchosaint): <description>" --body "..."
```

**Where to go from here:**

- Read `openspec/AGENTS.md` to understand the openspec workflow
- Read `openspec/changes/cianchosaint-agent-factory-v1/spec.md` to understand the spec-driven change pattern
- Run `mise run lint:license` before committing
- Look at `openspec/changes/` for examples of well-formed changes

- **Dev environment:** See [§12](#12--the-dev-environment-openspec--antigravity--paseo--mise). To extend this case study, follow the `cianchosaint-<vertical>-v1` openspec pattern (`proposal.md` + `tasks.md` + `spec.md` delta).

### Case Study 10: Contributor adds a new pipeline (e.g., Welsh)

**Scenario:** You're a Welsh-language speaker who wants to add a Welsh pipeline.

**Files to create:**

```
dlt_sources/cianchosaint/uk/welsh/<welsh-source>.py
agents/cianchosaint/welsh_root_agent.py
schemas_src/cianchosaint/processing/welsh_extraction.baml
cocoindex_flows/cianchosaint/welsh/<welsh-flow>.py
tests/evals/welsh/<welsh-walk>.py
tests/agents/cianchosaint/test_welsh_pipeline.py
openspec/changes/cianchosaint-welsh-pipeline-v1/
```

**Commands:**

```bash
# 1. Mirror an existing pipeline
cp -r dlt_sources/cianchosaint/uk/policing/ dlt_sources/cianchosaint/uk/welsh/
cp agents/cianchosaint/met_root_agent.py agents/cianchosaint/welsh_root_agent.py

# 2. Update the spec
$EDITOR openspec/changes/cianchosaint-welsh-pipeline-v1/specs/cianchosaint-welsh-pipeline/spec.md

# 3. Run the smoke test
PYTHONPATH=. python3 tests/agents/cianchosaint/test_welsh_pipeline.py

# 4. Submit a PR
git commit -m "feat(cianchosaint): add Welsh pipeline"
git push origin <branch>
gh pr create --base main --title "feat(cianchosaint): add Welsh pipeline"
```

**Where to go from here:**

- Read `openspec/changes/cianchosaint-agent-factory-v1/` to understand the factory pattern
- Read `tests/agents/cianchosaint/test_agent_factory.py` to understand the test pattern
- Read `openspec/changes/cianchosaint-workflow-graph-v1/` to understand the workflow pattern
- Ask questions in `openspec/changes/` PR comments

---

## File & function quick lookup

| File | Function | Used by |
|---|---|---|
| `agents/cianchosaint/_factory.py` | `make_cianchosaint_agent(...)` | All agents (T1.1) |
| `agents/cianchosaint/_factory.py` | `AGENT_FACTORY_REGISTRY` | All agents (T1.1) |
| `agents/cianchosaint/_factory.py` | `cianchosaint_skill(...)` | Langfuse resolver (T1.1) |
| `agents/cianchosaint/ga_root_agent.py` | `GARootAgent` | Garda persona (T1.1) |
| `agents/cianchosaint/met_root_agent.py` | `METRootAgent` | MET persona (T1.1) |
| `agents/cianchosaint/psni_root_agent.py` | `PSNIRootAgent` | PSNI persona (T1.1) |
| `sruth/cianchosaint/agents/cianchosaint/idf_root_agent.py` | `IDFRootAgent`, `build_idf_root_agent`, `build_idf_agno_agent` | IDF persona (`ClearanceScope.INTERNAL` default) |
| `sruth/cianchosaint/agents/cianchosaint/mod_root_agent.py` | `MODRootAgent`, `build_mod_root_agent`, `build_mod_agno_agent` | UK MoD persona (`ClearanceScope.INTERNAL` default) |
| `sruth/cianchosaint/agents/cianchosaint/intel_root_agent.py` | `IntelRootAgent`, `build_intel_root_agent`, `build_intel_agno_agent` | Intel persona (`ClearanceScope.RESTRICTED` default) |
| `sruth/cianchosaint/agents/cianchosaint/security.py` | `ClearanceScope`, `require_clearance_scope`, `require_hitl_confirmation`, `make_agno_clearance_guard` | RBAC & ADK 2.16 HITL gates |
| `agents/cianchosaint/ga_specialists/*` | 5 GA specialists | Garda persona (T1.1) |
| `agents/cianchosaint/met_specialists/*` | 5 MET specialists | MET persona (T1.1) |
| `agents/cianchosaint/psni_specialists/*` | 5 PSNI specialists | PSNI persona (T1.1) |
| `agents/integrations/agent_registry_runtime.py` | `register_all_agents_with_copilotkit()` | T1.2 runtime |
| `agents/integrations/agent_registry_runtime.py` | `collect_all_agui_events()` | T1.2 runtime |
| `agents/integrations/agent_registry_runtime.py` | `build_copilotkit_runtime_config()` | T1.2 runtime |
| `agents/integrations/agent_ui_bridge.py` | `register_adk_agent(...)` | T1.2 bridge |
| `agents/integrations/agent_ui_bridge.py` | `make_planner_agent(...)` | T1.2 bridge |
| `agents/integrations/baml_function_tool.py` | `Pydantic v2 + HF TransformersFunctionTool(...)` | T1.2 Pydantic v2 + HF Transformers wrapper |
| `agents/cianchosaint/tools/long_running.py` | `LongRunningFunctionTool` | T1.3 |
| `agents/cianchosaint/tools/long_running.py` | `LongRunningStore` | T1.3 |
| `agents/cianchosaint/tools/long_running.py` | `staleness_before_tool_callback(...)` | T1.3 |
| `cocoindex_flows/cianchosaint/_shared/_lifespan.py` | `shared_lifespan()` | T2.1 |
| `cocoindex_flows/cianchosaint/_shared/_lifespan.py` | `LANCE_DB`, `EMBEDDER`, `RESOLVED_FILE_REGISTRY` | T2.1 ContextKeys |
| `cocoindex_flows/cianchosaint/_shared/_factory.py` | `make_coanco_app(...)` | T2.1 factory |
| `agents/cianchosaint/workflows/politician_resolver_graph.py` | `politician_resolver_graph()` | T2.2 |
| `agents/cianchosaint/workflows/funder_network_graph.py` | `funder_network_graph()` | T2.2 |
| `agents/cianchosaint/workflows/wikipedia_bridge_graph.py` | `wikipedia_bridge_graph()` | T2.2 |
| `agents/cianchosaint/memory_bank/service.py` | `CianchosaintMemoryService` | T2.3 |
| `agents/ciansosaint/memory_bank/service.py` | `add_session_to_memory(...)` | T2.3 |
| `agents/ciansosaint/memory_bank/service.py` | `search_memory(...)` | T2.3 |
| `agents/ciansosaint/memory_bank/state.py` | `KEY_NONE`, `KEY_USER`, `KEY_APP`, `KEY_TEMP` | T2.3 prefixes |
| `agents/ciansosaint/memory_bank/topics.py` | `BIOD_V1_NARRATIVE_TOPIC` | T2.3 / T4.1 |
| `tests/evals/politician/world.py` | `every_politician_account_collected(...)` | T2.4 honest judge |
| `tests/evals/politician/world.py` | `star_rating(...)` | T2.4 gameable judge |
| `tests/evals/politician/walk.py` | `main()` | T2.4 walk script |
| `scripts/politician_optimize.py` | `run_optimization(...)` | T3.1 GEPA |
| `scripts/politician_reward_hacking_study.py` | `run_study(...)` | T3.1 reward-hacking |
| `scripts/politician_send_traffic.py` | `send_traffic(...)` | T3.1 production-traffic |
| `scripts/politician_harvest.py` | `harvest_failures(...)` | T3.1 harvest |
| `openspec/changes/cianchosaint-codelab-v1/codelab/politician-pipeline.md` | Codelab walkthrough | T3.2 |
| `openspec/changes/cianchosaint-codelab-v1/notebooks/build.py` | `build_politician_pipeline_notebook()` | T3.2 |
| `openspec/changes/cianchosaint-codelab-v1/scripts/walk.py` | `main()` | T3.2 walk |
| `orchestration/defs/2_materials/_base/jurisdiction_assets_base.py` | `JurisdictionAssetsBase` | T3.3 |
| `orchestration/defs/2_materials/_ga/ga_politician_pipeline_assets.py` | `GAPoliticianPipelineAssets` | T3.3 |
| `openspec/changes/cianchosaint-sister-mirrors-v1/manifest.yaml` | the consolidation manifest | T3.4 |
| `openspec/changes/cianchosaint-sister-mirrors-v1/mirror.py` | `main()` | T3.4 mirror script |
| `agents/cianchosaint/narrative/context.py` | `NarrativeContext` | T4.1 |
| `agents/cianchosaint/narrative/season.py` | `season_search(...)` | T4.1 |
| `agents/cianchosaint/narrative/dossier.py` | `season_known_issue(...)` | T4.1 |
| `agents/cianchosaint/budget/scope.py` | `BudgetScope` | T4.2 enum |
| `agents/cianchosaint/budget/budget.py` | `Budget` | T4.2 dataclass |
| `agents/cianchosaint/budget/handlers.py` | `set_budget(...)` + `get_budget(...)` + `out_of_budget(...)` | T4.2 |
| `agents/cianchosaint/workflows/nightly.py` | `politician_resolver_workflow()` | T4.3 |
| `agents/cianchosaint/workflows/trigger_server.py` | `fastapi_app()` | T4.3 |
| `agents/cianchosaint/plugins/base_plugin.py` | `BasePlugin` | T4.4 |
| `agents/cianchosaint/plugins/panel_plugin.py` | `PanelPlugin` | T4.4 |
| `agents/cianchosaint/plugins/control_panel.html` | the control panel | T4.4 |
| `dlt_sources/cianchosaint/common/osint_allowlist.yaml` | the OSINT compliance gate | (canonical) |
| `meaisinfhoghlaim/models/model_registry.py` | the unified `MODEL_REGISTRY` (monorepo source of truth) | (centralised-registry) |
| `meaisinfhoghlaim/models/llama_swap_config.yaml` | the llama-swap GGUF config (local Tier 3 inference server) | (centralised-registry) |
| `schemas_src/sruth/_shared_sruth_types.baml` | `ExtractCompositePilotDossier` + shared cross-`sruth` Pydantic v2 + HF Transformers types | (BIPP v2 ↔ BLIG v1 contract) |
| `openspec/changes/cianchosaint-baml-centralised-model-registry-v1/` | the openspec change that centralises Pydantic v2 + HF Transformers model choice | (centralised-registry) |

---

## §11 — Hardware footprint + cloud options

> **For:** Police, Garda, intelligence, defence personnel who want to know **which machine** to buy / which cloud to use, and **how that compares to the alternatives** (the Mac tiers, the Oracle ARM free tier, Google Cloud, Google AI Ultra Carbon/Neon/Hydrogen, Vertex AI, and local Tier 3 Unsloth Studio Gemma 4 models from the canonical `MODEL_REGISTRY`).
>
> **Canonical reference:** [`meaisinfhoghlaim/models/model_registry.py`](../../meaisinfhoghlaim/models/model_registry.py) and `sruth/cianchosaint/agents/cianchosaint/security.py`.
>
> **Why this matters for cianchosaint:** the OSINT ceiling + the BUSL-1.1 v2 licence + `ClearanceScope` (`public` vs `internal` vs `restricted`) mean **every deployment option is auditable end-to-end**. Local Tier 3 Unsloth Studio Gemma 4 (`:8888`) is mandatory for all `internal`/`restricted` vaults (zero cloud egress); Tier 1 Google AI Ultra and Tier 2 Vertex AI accelerate `public` OSINT workloads.

### §11.1 — The 5-axis hardware landscape

| Axis | Option | RAM | Type | Cost | Sovereignty |
|---|---|---|---|---|---|
| **Apple Silicon** | MacBook Pro 14" M4 Max | 48 GB | Local GPU | ~$3,500 one-off | 100% local (`INTERNAL` / `RESTRICTED` ready) |
| **Apple Silicon** | MacBook Air 13" M5 (cheapest new) | 16 GB | Local GPU | ~$1,100 one-off | 100% local (`gemma-4-e4b`) |
| **Apple Silicon** | MacBook Air 13" M1 (older entry) | 8 GB | Local GPU | (used market) | 100% local (`google/embeddinggemma-2`) |
| **ARM cloud** | Oracle Cloud Always-Free Ampere A1 + PAYG upgrade | 24 GB | Cloud ARM vCPU | $0/month forever | Cloud (`PUBLIC` OSINT / gateway) |
| **x86 cloud** | Google Cloud $300 free-trial credit / Vertex AI | 32 GB | Cloud x86 / Managed | $0 for ~45 days | Cloud (Tier 2 Vertex `PUBLIC` OSINT) |
| **Tier 1 Hosted** | Google AI Ultra (Gemini 4 Carbon / Neon / Hydrogen) | (managed) | Google AI Studio | AI Ultra subscription | Cloud (Tier 1 `PUBLIC` OSINT only) |

### §11.2 — The 3 Mac tiers (the hardware case scenario)

| Tier | Machine | RAM | GPU cores | Apple Silicon GPU bandwidth | Best GGUF (Q4_K_M) | Monthly cost (electricity) |
|---|---|---|---|---|---|---|
| **Primary** (the canonical case) | MacBook Pro 14" M4 Max | 48 GB | 40 | 546 GB/s | `unsloth/gemma-4-26B-A4B-it-GGUF` (~17 GB) + `gemma-4-E4B` (~3 GB) + `PaddleOCR-VL-1.6` (~3 GB) | ~$3 |
| **Cheapest new** | MacBook Air 13" M5 | 16 GB | 10 | ~100 GB/s | `unsloth/gemma-4-E4B-it-GGUF` (~3 GB) + `google/embeddinggemma-2` (~1 GB) + `PaddleOCR-VL-1.6` (~3 GB) | ~$2 |
| **Older entry** | MacBook Air 13" M1 | 8 GB | 8 | ~70 GB/s | `unsloth/gemma-4-E2B-it-GGUF` (~2 GB) + `google/embeddinggemma-2` (~1 GB) | ~$2 |

The Apple Silicon GPU/RAM is the load-bearing asset for local GGUF inference — not a generic "machine tier". The 546 GB/s memory bandwidth on the M4 Max is what makes a 27B Q4_K_M model run at ~30 tokens/sec on-device.

### §11.3 — The 3 cloud options (vs the 3 Mac tiers)

#### §11.3.1 — Oracle Cloud Always-Free Ampere A1 ARM (with PAYG upgrade for 24 GB)

Per Oracle's official Always-Free tier + the documented PAYG workaround:

- **Without PAYG**: 2 OCPU + 12 GB RAM + 100 GB storage (the post-July 2026 reduction)
- **With PAYG upgrade**: **4 OCPU + 24 GB RAM + 200 GB storage** (the pre-reduction allocation; Oracle does NOT charge for the Always-Free resources, only for usage above the limits)
- 1,500 OCPU hours + 9,000 GB hours per month = 4 OCPU + 24 GB running 24/7
- ARM Ampere A1 architecture — most popular tools support ARM in 2026
- $0/month forever (with PAYG, as long as you stay within Always-Free limits)

**Why PAYG is the canonical recommendation:** without PAYG, you're limited to 12 GB (which can run the LiteLLM gateway + MotherDuck proxy but not the full 7-pipeline stack); with PAYG, the 24 GB allocation matches the M4 Max 48 GB / M5 Air 16 GB hardware story and runs the full control-plane stack.

5-step "Enable PAYG for the 24 GB upgrade" recipe:

```bash
# 1. Sign up at oracle.com/cloud/free with the Always-Free tier
# 2. Upgrade to Pay As You Go (Billing → Upgrade to Pay As You Go)
#    → This unlocks access to the full Always-Free allocation of 4 OCPU + 24 GB
#    → No charges as long as you stay within Always-Free limits
# 3. Provision an Ampere A1.Flex VM with 4 OCPU + 24 GB RAM in your home region
# 4. Set up Pangolin Newt on the Oracle VM (the WireGuard client that joins the cianchosaint mesh)
# 5. Add the Oracle VM as a Pangolin private resource target
```

#### §11.3.2 — Google Cloud $300 free-trial credit (the x86 cloud comparison)

- $300 credit for 90 days on a new account
- Best value: `e2-highmem-4` (4 vCPU + 32 GB RAM = $0.068/hour = ~4,400 hours on $300)
- Use case: the x86 alternative to Oracle ARM; useful if your stack requires x86-only Docker images (rare in 2026, but exists)

| Instance | vCPU | RAM | $/hour | Hours on $300 | Best for |
|---|---|---|---|---|---|
| `e2-highmem-2` | 2 | 16 GB | $0.034 | ~8,800 h (365 days) | LLM gateway + LiteLLM + MotherDuck |
| `e2-highmem-4` | 4 | 32 GB | $0.068 | ~4,400 h | Full 7-pipeline run on cloud |
| `e2-standard-8` | 8 | 32 GB | $0.268 | ~1,119 h (47 days) | Full DAG + 8 web apps + observability |

#### §11.3.3 — The 3-tier model chain (Google AI Ultra -> Vertex AI -> Unsloth Studio Gemma 4)

| Tier | Model / Endpoint | `ClearanceScope` Permitted | Purpose |
|---|---|---|---|
| **Tier 1 (Carbon)** | `gemini-4-carbon-aistudio` (Google AI Ultra `pro`) | `PUBLIC` only | Architecture, security/RBAC reasoning, Pydantic v2 + HF Transformers complex contracts |
| **Tier 1 (Neon)** | `gemini-4-neon-aistudio` (Google AI Ultra `flash`) | `PUBLIC` only | Multimodal extraction, coding, agent workflows |
| **Tier 1 (Hydrogen)** | `gemini-4-hydrogen-aistudio` (Google AI Ultra `flash_lite`) | `PUBLIC` only | High-fan-out parallel sweeps & fast classification |
| **Tier 2 (Managed Fallback)** | Vertex AI (`vertex_ai/*`) | `PUBLIC` only | Regional managed GCP fallback for public OSINT |
| **Tier 3 (Sovereign Local)** | `gemma-4-26b-a4b` / `gemma-4-e4b` (`http://localhost:8888/v1`) | `PUBLIC`, `INTERNAL`, `RESTRICTED` | Air-gapped zero-egress vault inference (`idf`, `mod`, `intel`, `*_internal`) |

All model resolution passes through `meaisinfhoghlaim/models/model_registry.py` (`MODEL_REGISTRY`) and `sruth/cianchosaint/agents/cianchosaint/security.py` (`resolve_model_for_clearance`), which raises `ClearanceViolationError` if an `INTERNAL` or `RESTRICTED` persona attempts to route to a non-local endpoint.

### §11.4 — The canonical GGUF/MLX registry (from `meaisinfhoghlaim/models/`)

The centralised model registry lives at `meaisinfhoghlaim/models/model_registry.py`, and the local llama-swap GGUF configuration lives at `meaisinfhoghlaim/models/llama_swap_config.yaml`.

#### §11.4.1 — Core local & embedder models mapped to hardware axes

| Model | Family | Unsloth GGUF / Weights | Quant | Size | M4 Max 48 GB | M5 Air 16 GB | M1 Air 8 GB | Oracle ARM 24 GB | GCP x86 32 GB |
|---|---|---|---|---|:-:|:-:|:-:|:-:|:-:|
| `gemma-4-26b-a4b` | text_llm | `unsloth/gemma-4-26B-A4B-it-GGUF` | Q4_K_M | ~17 GB | ✓ primary | ✗ | ✗ | ⚠ tight | ✓ |
| `gemma-4-12b` | text_llm | `unsloth/gemma-4-12B-it-GGUF` | Q4_K_M | ~8 GB | ✓ | ✓ | ✗ | ✓ | ✓ |
| `gemma-4-e4b` | text_llm | `unsloth/gemma-4-E4B-it-GGUF` | Q4_K_M | ~3 GB | ✓ small/fast | ✓ | ✗ | ✓ | ✓ |
| `gemma-4-e2b` | text_llm | `unsloth/gemma-4-E2B-it-GGUF` | Q4_K_M | ~2 GB | ✓ edge | ✓ | ✓ | ✓ | ✓ |
| `deepseek-v4-pro` | text_llm | `unsloth/DeepSeek-V4-Pro-0813-GGUF` | Q4_K_M | ~17 GB | ✓ secondary | ✗ | ✗ | ⚠ tight | ✓ |
| `kimi-k3` | text_llm | `unsloth/Kimi-K3-GGUF` | Q4_K_M | ~17 GB | ✓ | ✗ | ✗ | ⚠ tight | ✓ |
| `gemma-4-E4B` | ocr_vision | (llama-swap) | Q4_K_M | ~3 GB | ✓ vision | ✓ | ✗ | ✓ | ✓ |
| `paddleocr-vl-1.6` | ocr_vision | (llama-swap) | Q4_K_M | ~3 GB | ✓ OCR-specialised | ✓ OCR-specialised | ✗ | ✓ | ✓ |
| `internvl3-8b` | ocr_vision | (llama-swap) | Q4_K_M | ~6 GB | ✓ | ✓ | ✗ | ✓ | ✓ |
| `google/embeddinggemma-2` | embedder | (SentenceTransformer, 768-d) | F16 | ~1 GB | ✓ default | ✓ default | ✓ | ✓ | ✓ |
| `BAAI/bge-large-en-v1.5` | embedder | (SentenceTransformer, 1024-d) | F16 | ~1 GB | ✓ legacy | ✓ | ✓ | ✓ | ✓ |
| `sentence-transformers/all-MiniLM-L6-v2` | embedder | (SentenceTransformer) | F32 | ~90 MB | ✓ | ✓ | ✓ | ✓ | ✓ |

#### §11.4.2 — Canonical provider mapping (`MODEL_REGISTRY` + `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py`)

The 3-tier chain (`Google AI Ultra -> Vertex AI -> Unsloth Studio Gemma 4`) binds Pydantic v2 + HF Transformers extraction and ADK/Agno agents through `MODEL_REGISTRY`:

| Tier | Provider | Clearance Tiers | `MODEL_REGISTRY` Role | Canonical Model |
|---|---|---|---|---|
| 1 | Google AI Ultra (`aistudio`) | `PUBLIC` | `strong` / `default` / `fast` | `gemini-4-carbon-aistudio` / `gemini-4-neon-aistudio` / `gemini-4-hydrogen-aistudio` |
| 2 | Vertex AI (`vertex_ai`) | `PUBLIC` | `hosted_fallback` | Vertex AI Gemini managed fallback |
| 3 | Unsloth Studio (`:8888`) | `PUBLIC`, `INTERNAL`, `RESTRICTED` | `fallback` / `fallback_light` | `gemma-4-26b-a4b` / `gemma-4-e4b` |

For local air-gapped sovereignty (`ClearanceScope.INTERNAL` and `ClearanceScope.RESTRICTED`), `resolve_model_for_clearance` bypasses Tier 1 and Tier 2 automatically and restricts inference strictly to local Unsloth Studio Gemma 4 (`http://localhost:8888/v1`).

#### §11.4.3 — Audit check

Centralised model lookup eliminates ad-hoc hardcoded model names:

```bash
uv run --no-sync pytest sruth/cianchosaint/tests/agents/test_security_rbac_hitl.py -q
```

### §11.5 — The local-inference stack (Unsloth Studio + llama-swap)

To force 100% local sovereign execution even for `PUBLIC` workflows (all `INTERNAL`/`RESTRICTED` personas already mandate local Gemma 4 automatically):

```bash
export UNSLOTH_BASE_URL=http://localhost:8888/v1
```

The `llama-swap` daemon keeps GGUFs on disk and swaps models on demand via `meaisinfhoghlaim/models/llama_swap_config.yaml`.

### §11.6 — For file processing (the OSINT use case)

A per-pipeline table showing deployment targets across local hardware and the 3-tier provider chain:

| Pipeline | M4 Max 48 GB | M5 Air 16 GB | M1 Air 8 GB | Oracle ARM 24 GB | GCP Vertex (Tier 2) | Google AI Ultra (Tier 1) | Unsloth Gemma 4 (Tier 3) |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| BIPP v1 (policing) | ✓ local | ✓ local | ✓ local | ✓ public | ✓ public | ✓ public | ✓ local/air-gapped |
| BIDP v1 (defence — `INTERNAL`) | ✓ local | ✓ Gemma E4B | ✗ | ✗ (air-gapped) | ✗ (no egress) | ✗ (no egress) | ✓ mandatory |
| BIIP v1 (oversight — `RESTRICTED`) | ✓ local | ✓ Gemma E4B | ✗ | ✗ (air-gapped) | ✗ (no egress) | ✗ (no egress) | ✓ mandatory |
| BIPP v2 ↔ BLIG v1 (`_shared_sruth_types.baml`) | ✓ local | ✓ local | ✗ | ⚠ tight | ✓ public | ✓ public | ✓ local |
| Memory Bank | ✓ (no LLM) | ✓ | ✓ | ✓ | n/a | n/a | ✓ |
| Workflow Graph | ✓ (orchestration) | ✓ | ✓ | ✓ | n/a | n/a | ✓ |
| 3am Workflow | ✓ local trigger | ✓ local trigger | ✓ local trigger | ✓ gateway | ✓ Cloud Run | n/a | ✓ |

### §11.7 — For code development (the dev use case)

| Dev task | M4 Max 48 GB | M5 Air 16 GB | M1 Air 8 GB | Oracle ARM 24 GB | GCP x86 32 GB |
|---|---|---|---|---|---|
| Antigravity (`agy`) + Paseo (`agy acp` on `:6767`) | Google AI Ultra / Gemma 4 | Google AI Ultra / Gemma E4B | Google AI Ultra | Google AI Ultra / Gemma 4 | Google AI Ultra |
| `openspec validate --strict` | local | local | local | local | local |
| `mise run lint:license` | local | local | local | local | local |
| `uv run --no-sync pytest sruth/cianchosaint/tests/agents/test_security_rbac_hitl.py -q` | local | local | local | local | local |
| `mise run openspec:validate-all` | local | local | local | local | local |
| `mise run cianchosaint:provider:health-check` | local Unsloth ping | local Unsloth ping | local Unsloth ping | local Unsloth ping | local Unsloth ping |

### §11.8 — Pangolin.net private self-hosted resources

The Pangolin private-resource pattern (from `bonneagar/stacks/pangolin/README.md`):

- **Public resource** → Traefik + Tinyauth + Pocket ID (OIDC) → exposed on the internet
- **Private resource** → WireGuard to an enrolled device (Newt client) → never publicly served

**Why this matters for police/Garda/intel/defence:** every cianchosaint resource (Unsloth, LiteLLM, MotherDuck, Langfuse, the 8 web apps, the AG-UI chat window) is exposed as a private Pangolin resource behind a WireGuard tunnel + Pocket ID passkey. The MacBook is the Newt client. From any UK gov / Garda / MoD / PSNI laptop enrolled in Pocket ID, the analyst reaches the platform without ever exposing a public port.

5-step "Enrol a new device" recipe:

```bash
# 1. Visit https://pangolin.cianchosaint.ie as admin
# 2. Add the device's WireGuard public key
# 3. Add Pocket ID passkey for the analyst
# 4. Install the Newt WireGuard client on the analyst's laptop
# 5. The analyst reaches the private resources via the Pangolin mesh
```


### §11.10 — The "pick your subset" cheat-sheet (compressed)

| Scenario | Recommendation |
|---|---|
| Public-sector analyst on a budget | M5 Air 16 GB + Oracle ARM 24 GB + Google AI Ultra |
| Self-hosted citizen, no cloud | M1 Air 8 GB (used market) |
| Power analyst (the canonical case) | M4 Max 48 GB + Oracle ARM 24 GB + 3-tier Google AI Ultra / Vertex / Gemma 4 |
| Audit-grade sovereign deployment | M4 Max 48 GB + Tier 3 Unsloth Studio Gemma 4 (`ClearanceScope.INTERNAL` / `RESTRICTED`, zero cloud egress) |

---

## §12 — The dev environment: OpenSpec + Antigravity / Paseo + mise

> **For:** Anyone extending `sruth/cianchosaint/` — adding a new DLT source, a new Pydantic v2 + HF Transformers extraction, a new persona agent, or a new openspec change.
>
> **Canonical tools:** OpenSpec (change management), Google Antigravity (`agy`) & Paseo (`paseo.sh` on `:6767`), `mise` (task runner), `mcp_config.json` (MCP runtime), `.cocoindex_code/guides.yml` (concept guides).

### §12.1 — Why this section exists

Cianchosaint was built agentically inside the `cianfhoghlaim` monorepo, with the dev environment deliberately standardised across the 4 load-bearing tools: **OpenSpec** (change mgmt), **Google Antigravity (`agy`) / Paseo** (agent IDE & orchestrator), **mise** (task runner), and **MCP runtime** (`~/.gemini/antigravity/mcp_config.json` + `.agents/skills/`). Every contributor works inside bounded `sruth/cianchosaint/` paths using the same orchestration chain.

### §12.2 — OpenSpec (the spec-driven change-management workflow)

**What it is:** [Fission AI OpenSpec 1.11](https://github.com/Fission-AI/OpenSpec) — a spec-driven change-management tool that treats every non-trivial change as a 3-artifact bundle (`proposal.md` + `tasks.md` + `spec.md` delta).

**The canonical workflow:**

```bash
# 1. Create the change directory
mkdir -p openspec/changes/<change-id>/specs/<capability>

# 2. Write the 3 artifacts
$EDITOR openspec/changes/<change-id>/proposal.md       # why + what + impact + dependencies
$EDITOR openspec/changes/<change-id>/tasks.md          # the ordered checklist
$EDITOR openspec/changes/<change-id>/specs/<capability>/spec.md  # ADDED/MODIFIED/REMOVED Requirements

# 3. Validate --strict
openspec validate <change-id> --strict

# 4. Implement the changes
# 5. Archive the change (after deploy)
openspec archive <change-id> --yes
```

**Why it matters for police/Garda/intel:** every change is auditable in a way that matches what a public-sector records office needs (BUSL-1.1 v2 compliant). The `openspec list --specs` + `openspec validate --all --strict` + `openspec archive` workflow gives the audit trail the warrant-to-enforce clause requires.

**Concrete example:** the new `cianchosaint-baml-centralised-model-registry-v1` change ships the canonical Pydantic v2 + HF Transformers `ClientRegistry` pattern (per the 2026-09-26 Firecrawl Pydantic v2 + HF Transformers research). The change directory is `openspec/changes/cianchosaint-baml-centralised-model-registry-v1/` with `proposal.md` (the why) + `tasks.md` (the 8-phase checklist) + `specs/cianchosaint-baml-centralised-model-registry/spec.md` (the 4 ADDED Requirements + 2 MODIFIED Requirements + 0 REMOVED Requirements).

Cross-link to `openspec/AGENTS.md` for the full workflow + the 6-file change bundle convention.

### §12.3 — Google Antigravity (`agy`) & Paseo (`paseo.sh` on `:6767`)

**What it is:** Self-hosted [Paseo](https://paseo.sh/) agent orchestrator (`bonneagar/stacks/paseo/`, `https://paseo.cianfhoghlaim.ie` on `:6767`) driving Google Antigravity (`agy acp`) with isolated Git worktrees alongside the Antigravity IDE/CLI.

#### §12.3.1 — Key features that matter for `sruth/cianchosaint/`

| Feature | Why it matters for cianchosaint |
|---|---|
| **Worktree-isolated `agy acp` orchestration** | Parallel waves (`epic-07`, `BIPP v2`, `BIDP v1`, `BIIP v1`) execute inside isolated worktrees under `sruth/cianchosaint/**` without cross-contaminating sibling `sruth/*` verticals |
| **3-tier AI Ultra routing** | Google AI Ultra Carbon (`pro`), Neon (`flash`), and Hydrogen (`flash_lite`) handle architecture, Pydantic v2 + HF Transformers extraction, and bulk verification; local Unsloth Gemma 4 (`:8888`) handles zero-egress `INTERNAL`/`RESTRICTED` vaults |
| **Pangolin private-resource ingress** | Exposed behind Pocket ID OIDC + Pangolin WireGuard tunnel — no unauthenticated public ports |

### §12.4 — mise

The 3 day-1 tasks: `mise run sync:all && mise run openspec:validate && mise run test:smoke`, then `mise run lint:license`, then `mise run cianchosaint:provider:health-check`. For the canonical namespaced workflow and `cianchosaint:` tasks, see [`AGENTS.md`](./AGENTS.md).

### §12.5 — Antigravity MCP config + `.cocoindex_code/guides.yml`

MCP servers (ccc, firecrawl, crawl4ai, chrome, motherduck, cognee, infisical, design-system) and `.cocoindex_code/guides.yml` concept guides provide structured audit trails across `sruth/cianchosaint/`.

### §12.6 — Bounded subagent orchestration

Work dispatches across Google Antigravity subagents (`research`, `browser`, `self`) and Paseo workers with strict `sruth/cianchosaint/` path boundaries — see [`AGENTS.md`](./AGENTS.md) § "Antigravity & Paseo orchestration subagents".

### §12.7 — The 16 domain packages

For the canonical 16-package features/benefits/usage table (Pydantic v2 + HF Transformers + CocoIndex + DLT + LanceDB + DuckLake + MotherDuck + Dagster + Google ADK + AG-UI + CopilotKit + TanStack Start + LiteLLM + Unsloth Studio + Pangolin + Langfuse + Infisical), see [`docs/HOW-BRITISH-ISLES-INTELLIGENCE-DEFENCE-POLICING-ENTITIES-USE-CIANCHOSAINT.md`](./docs/HOW-BRITISH-ISLES-INTELLIGENCE-DEFENCE-POLICING-ENTITIES-USE-CIANCHOSAINT.md).

---

## The licence

This repository is licensed under **Business Source License 1.1 — CIANCHOSAINT edition** (see `LICENSE.md`). The licence:

- Grants broad production use to every governmental body of the Republic of Ireland, the United Kingdom, and the Crown Dependencies
- Bans commercial use, foreign use (without satisfying the 3-step gate), academic / cultural / journalistic / research use, and Person-of-Interest data
- Grants a **warrant-to-enforce** to every licencee named in the Additional Use Grant, triggered by either publicly observable evidence OR a credible written complaint

The licence is the load-bearing architectural constraint. Every design decision is subordinate to it.

---

## HMGCC + GCHQ + NCSC + UKRI + Imperial College integration

The platform integrates with 7 GCHQ + HMGCC + NCSC + UKRI + Imperial College open-source projects (wholesale-copied from `hmgcc/`). These integrations eliminate the burden of building custom UI components + ML model registries + graph databases + data processing pipelines + data analysis tools + device security standards + TRL assessment from scratch.

| Integration | Source | License | What it does |
|---|---|---|---|
| **ic-ui-kit** | MI6 + GCHQ + MI5 + HMGCC | OGLv3 + MIT | The UK Intelligence Community UI Kit — the `ic-classification-banner` (top of every page), `ic-top-navigation`, `ic-search-bar`, `ic-data-table`, `ic-tab-group`, `ic-drawer`, `ic-card-vertical`, `ic-footer`, `ic-footer-link` are adopted in the 8 ciafagent-* web apps. |
| **Bailo** | GCHQ | Apache 2.0 | The ML model registry — the 4-tier provider chain models are registered in Bailo for provenance + approvals + access control + audit trails. |
| **Gaffer** | GCHQ | Apache 2.0 | The graph database framework — the cross-source relationship graph is stored in Gaffer. The 5 relationship types are: `source_cites_source`, `source_financed_by`, `source_oversees_source`, `source_is_branch_of_source`, `source_is_in_jurisdiction_of`. |
| **CyberChef** | GCHQ | Apache 2.0 | The Cyber Swiss Army Knife — the 300+ operations are available via the AG-UI chat window. |
| **stroom** | GCHQ | Apache 2.0 | The data processing pipeline — high-volume log data is routed through stroom for transformation + enrichment. |
| **Device-Security-Guidance-Configuration-Packs** | NCSC | Apache 2.0 (Crown Copyright 2025) | The official UK government device security guidance for Apple/Google/Microsoft MDM. |
| **TRL doc** | UKRI / STFC | (open UK gov doc) | The official UK government Technology Readiness Level definitions (TRL 1-9). |
| **PDF reference** | HMGCC | (with MSIP Purview label) | The HMGCC Co-Creation Challenge Form PDF (OFFICIAL classification, MSIP label `d8a60473-494b-4586-a1bb-b0e663054676`). |

For the canonical sub-projects, see the [hmgcc sub-directory](hmgcc/).

---

## Cryptography, Cross-Border Custody & `IE` · `EN` · `NI` Crypto-Forensics

OpenSpec change: [`2026-12-27-cianchosaint-crypto-cyber-forensics-v1`](../../openspec/changes/2026-12-27-cianchosaint-crypto-cyber-forensics-v1/proposal.md). Strictly non-financial (no economic tokens or public blockchain writes) and enforces the BUSL-1.1 OSINT ceiling + zero-egress local Tier-3 Gemma 4 (`:8888`) for `INTERNAL`/`RESTRICTED` tiers.

- **Pillar A — Sovereign Cryptographic Custody (`meaisinfhoghlaim/crypto_custody/`)**: Zero-dependency RFC 8949 Core Deterministic CBOR with bounded decoding (`canonical_cbor.py`), sorted-leaf Merkle proofs, algorithm-agile `Ed25519` / `ECDSA-P256` (+ reserved `ml-dsa-65` PQC hint) `CustodyAttestation` with replay protection (`nonce`, used-signature registry, `<= 1h` expiry), fail-closed context-scoped `HMAC-SHA256` commitments, append-only versioned `CustodyLedger` (`cap = 50`, paginated reads), and `CollaborationWorkspaceManager` time-bounded revocable `canAccess` grants + hash-chained **GCHQ Stroom** JSONL audit export. See [`meaisinfhoghlaim/crypto_custody/README.md`](meaisinfhoghlaim/crypto_custody/README.md).
- **Pillar B — Tri-Jurisdictional (`IE` · `EN` · `NI`) Regulatory OSINT & Forensics Tools**:
  - Pydantic v2 + HF Transformers extractors: [`schemas_src/sruth/cianchosaint/processing/crypto_cyber_forensics_extraction.baml`](../../schemas_src/extractors/sruth.py)
  - Allowlisted regulators (`centralbank.ie`, `fca.org.uk`, `nationalcrimeagency.gov.uk`, `electoralcommission.org.uk`, `octf.gov.uk`) in `dlt_sources/cianchosaint/common/osint_allowlist.yaml` + offline-first DLT source `dlt_sources/cianchosaint/crypto_forensics/tri_jurisdiction_crypto_osint.py`
  - Forensic tools (`agents/cianchosaint/tools/crypto_cyber_forensics.py`) wired into `ga_root_agent` (`IE`), `psni_root_agent` (`NI`), `met_root_agent` (`EN`), and `intel_root_agent` (`NI` Palace Barracks / UKIC oversight)
- **Three Reproducible Open-Source Case Studies**:
  1. [`crypto-vasp-arbitrage-and-seizure-chain-ie-en-ni.md`](docs/case-study/crypto-vasp-arbitrage-and-seizure-chain-ie-en-ni.md) — `IE`/`EN`/`NI` VASP pooling, signal-group predation, DeFi Health Factor fragility & lawful seizure chain
  2. [`commercial-dlt-cryptography-to-sovereign-cyber-defence.md`](docs/case-study/commercial-dlt-cryptography-to-sovereign-cyber-defence.md) — translating commercial DLT cryptography & 7 audited vulnerability classes into sovereign air-gapped defence
  3. [`cork-summit-palace-barracks-attested-osint-sharing.md`](docs/case-study/cork-summit-palace-barracks-attested-osint-sharing.md) — post-March 2026 Cork UK–Ireland Summit multi-agency OSINT dossier sharing (`IE` Garda ↔ `NI` PSNI / Palace Barracks ecosystem ↔ `EN` Met / NCA)

---

## OpenMined-Inspired Federated Datasites, Cross-Agency `FedRAG` & DP Training

OpenSpec change: [`2026-12-27-cianchosaint-openmined-federated-datasite-v1`](../../openspec/changes/2026-12-27-cianchosaint-openmined-federated-datasite-v1/proposal.md). Clean-room, zero-external-daemon Python rewrites of OpenMined (`PySyft`, `SyftBox`, `syft-crypto`, `syft-event`, `syft-flwr`, `FedRAG`) tailored for cross-national (`IE` ↔ `NI` ↔ `EN`) and cross-departmental (`ga`, `psni`, `met`, `mi5_palace_barracks`, `mod`, `idf`) collaboration.

- **Sovereign Datasites (`meaisinfhoghlaim/datasite/`)**: Declarative `DatasitePolicy` (`syft.pub.yaml` analogue) + non-overridable `DatasiteIgnoreFilter` (hard-blocking `stedding/**` and keys), ephemeral `X25519` + static `X25519` + `Ed25519` + `AES-256-GCM` envelopes over canonical CBOR (`crypto_channel.py`), schema-parity Mock/Private `TwinAsset` isolation (`twin.py`), AST-verified Remote Data Science approval queue with `k >= 5` cohort floor and single-use tokens (`rds_governance.py`), 3-way SHA-256 hash sync (`node.py`), and async inbox/outbox RPC (`event_rpc.py`).
- **Federated RAG & Training (`meaisinfhoghlaim/federated/`)**: Clearance-locked `CrossAgencyFedRAGCoordinator` (`fedrag.py`, automatically elevating to local Tier-3 Unsloth Gemma 4 `:8888` with `allow_cloud_egress = False` whenever any `INTERNAL`/`RESTRICTED` peer participates) + offline `NumpyFederatedCoordinator` (`fl_coordinator.py`, `fedavg` / `trimmed_mean` / `multi_krum` Byzantine-robust aggregation, L2 clipping + Gaussian DP `PrivacyBudgetAccountant`, and GCHQ Bailo v2 Model Card + Stroom JSONL export).
- **Tools, Pydantic v2 + HF Transformers & Case Study**:
  - Upgraded `collaboration_workspace.py` (singleton manager + Datasite/Twin/RDS methods) and `cross_jurisdiction_query.py` (live `FedRAG` routing)
  - New `federated_datasite_tools.py` wired into all 6 root agents (`ga`, `psni`, `met`, `intel`, `mod`, `idf`)
  - Pydantic v2 + HF Transformers schema: [`schemas_src/sruth/cianchosaint/processing/federated_datasite_governance.baml`](../../schemas_src/extractors/sruth.py)
  - Case study: [`tri-national-openmined-federated-datasite.md`](docs/case-study/tri-national-openmined-federated-datasite.md)

---

## Intranational British Isles Cyber Defence, Apple Field Devices & Multimodal Verification

OpenSpec change: [`2026-12-28-cianchosaint-british-isles-cyber-multimodal-apple-v1`](../../openspec/changes/2026-12-28-cianchosaint-british-isles-cyber-multimodal-apple-v1/proposal.md). Strictly intranational across all 8 British Isles subnations under `BUSL-1.1`.

- **Cyber Incident Lessons & Leak Scrubber (`dlt_sources/cianchosaint/cyber_defence/`)**: Allowlisted `british_isles_cyber_incidents.py` + deterministic `.xlsx`/CSV hidden-worksheet & personnel-column PII scrubber (`audit_spreadsheet_or_csv_for_hidden_pii`) preventing PSNI-2023-style breaches.
- **Apple Police Devices (`meaisinfhoghlaim/apple_field_devices/`)**: NCSC-aligned iOS/iPadOS Supervised MDM posture evaluator & `.mobileconfig` generator (`mdm_and_edge_llm.py`, `gemma-4-e2b` iPhone / `gemma-4-e4b` iPad edge manifests) + offline X.509 cert, Wi-Fi Evil-Twin, BLE, and MAC/OUI spoofing analyzer (`nearby_cert_rf_analyzer.py`).
- **Multimodal Verification & Regulated Sharing (`meaisinfhoghlaim/multimodal_forensics/`)**: C2PA JUMBF + Secure Enclave `ECDSA P-256` provenance, image 2D-FFT/ELA & WAV STFT vocoder triage (`synthetic_media_verifier.py`), and 64 KiB chunked Merkle manifests sealed inside statutory-gated `X25519`/`AES-256-GCM` envelopes (`regulated_multimodal_share.py`).
- **Case Study**: [`british-isles-apple-field-cyber-and-multimodal-verification.md`](docs/case-study/british-isles-apple-field-cyber-and-multimodal-verification.md).

---

## All-Island Garda & PSNI Geospatial Roads Forensics, Epicentre Cascades, 5G Mast RF & No-Code CNI Atlas

OpenSpec changes: [`2026-12-29-garda-psni-geospatial-phone-checkpoint-intel-v1`](../../openspec/changes/2026-12-29-garda-psni-geospatial-phone-checkpoint-intel-v1/proposal.md) and [`2026-12-29-epicentre-cascade-location-5g-cni-atlas-v1`](../../openspec/changes/2026-12-29-epicentre-cascade-location-5g-cni-atlas-v1/proposal.md).

- **All-Island Traffic Cameras, Trauma Routing & Warrant-Bounded Phone Forensics (`dlt_sources/road_safety/all_island_traffic_cams_and_checkpoints.py` + `meaisinfhoghlaim/road_policing_forensics/`)**: Licence-gated `TII`, Garda `GoSafe`, `TrafficWatch NI`, and `NIRSP` safety-camera feeds; offline local Gemma 4 seized-phone software/distraction checks failing closed without warrant authority & `[-15m, +5m]` collision window; keyed `HMAC-SHA256 (H3_res8, 15m_epoch)` cross-border trajectory PSI (`TCA Part III`); and wet-44t-HGV braking sightline + checkpoint alert-decay physics.
- **Seismic Epicentre Displacement & Counter-AI Rolling Patrols (`epicentre_cascade_and_counter_ai.py`)**: Single-address `R0`/`R1`/`R2` `H3` displacement forecasting (capturing `0–6h` boreen checkpoint evasion and `24–96h` collision-publicity adrenaline-hill attraction) + high-entropy Stackelberg patrol schedules against spotter channels and criminal route-evasion AI.
- **5-Question Statutory Location & 5G Mast Request Wizard (`meaisinfhoghlaim/investigator_workbench/serial_offender_location_wizard.py`)**: Low-barrier decision tree encoding Dec 2026 Google Maps On-Device Timeline constraints, Apple iCloud ADP (`IE` Cork vs `UK/NI` IPA s.253 TCN), and MNO 5G NR Timing-Advance via PSNI `SPOC`/`OCDA`/`COPO`/`NCA` and Garda `TLU`/EU e-Evidence (`auto_submitted: False`).
- **Terrestrial 5G Mast Interference & No-Code CNI Protective Atlas (`terrestrial_5g_mast_and_jammer_analyzer.py` + `dlt_sources/cianchosaint/critical_infrastructure/`)**: Offline detection of car-boot `SMS blasters` (`SUCI_BIDDING_DOWN_TO_2G_GSM`), fake `TAC`/`MCC` masts, and wideband `5G`+`GNSS` jammers, paired with a zero-Python CSV/YAML drop-in situational atlas across ports, railways, electricity, water, gas/oil, and 5G telecoms (`24h`/`72h` *National Cyber Security Bill 2026* / NIS2 readiness).
- **Case-Study Handbooks**: [`garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md`](docs/case-study/garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md) · [`epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md`](docs/case-study/epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md) · [`ROAD-RISK-ENGINE.md`](docs/ROAD-RISK-ENGINE.md).

---

## British Isles Cryptographic Bastion: Protecting Frontier AI (`Google DeepMind`), `UKIC` & Republic of Ireland Against US-Class Cyber Breaches

OpenSpec change: [`2026-12-30-british-isles-cryptographic-bastion-deepmind-ukic-roi-v1`](../../openspec/changes/2026-12-30-british-isles-cryptographic-bastion-deepmind-ukic-roi-v1/proposal.md). Built in response to the Dec 24–25, 2026 standalone cloud test-platform breach (`BBC cw3dd82971jgo` — *Gemini 4 Carbon* & *Gemini 4 Hydrogen*), GTIG model-distillation threats, and systemic US cyber failures (*Salt Typhoon* wiretap backdoors, *Volt Typhoon* IT/OT pre-positioning, *BeyondTrust/Treasury* & *Cork Stryker* single-key mass-wipes).

- **Tier-1 $GF(2^{521}-1)$ Shamir Threshold Custody & Hybrid Classical+PQC Combiners (`packages/web3-credentials/.../threshold_and_hybrid_crypto.py`)**: Information-theoretic $t$-of-$n$ secret sharing over Mersenne prime $M_{521}$ + GCHQ/NCSC-aligned dual-PRF `X25519 + ML-KEM-768` and `Ed25519 + ML-DSA-65` transcript-bound combiners (eliminating `Dual_EC_DRBG`-style single-algorithm fragility).
- **Frontier Model-Context Bastion (`meaisinfhoghlaim/crypto_custody/model_context_bastion.py`)**: Automatic Christmas/weekend/nocturnal quorum elevation (`2-of-3 -> 3-of-4` hardware-bound sign-offs + `<= 900s` RAM-only `Locket` `0400` `tmpfs` leases), hybrid CBOR `AES-256-GCM` 1M-token context sealing locked to `environment_isolation_tag`, `HMAC-SHA256` canary watermarks, and Benjamini–Hochberg FDR anti-distillation session revocation.
- **13-Stakeholder DeepMind · UKIC · ROI Matrix, Anti-`Salt Typhoon` Split-Custody & Subsea Resilience (`meaisinfhoghlaim/intranet_governance/british_isles_bastion_matrix.py`)**: Tailored operational profiles across **Google DeepMind (London HQ & Dublin GSEC)**, **`GCHQ`**, **`NCSC-UK`**, **`MI5` (Thames House & Palace Barracks NI)**, **`SIS/MI6`**, **`HMGCC`**, **`DI/NCF/Project CABOT`**, **`NCA/JIO/IPCO`**, **`NCSC Ireland`**, **`Garda GNCCB/SDU`**, **`Irish Defence Forces J2/CIS/Naval`**, **`DPC/ComReg/CRU/AI Office`**, and **`NICSC Belfast / PSNI`** — including zero-backdoor warranted split-custody, two-person MDM/5G-MEC mass-wipe circuit breakers, and signed DFOS (`OptiBarrier`) `H3_HEXAGON` subsea corridor checks (`CeltixConnect-1/2`, `Bude`, `Fastnet`, `AEC-1`).
- **Handbook & Worked Case Studies**: [`BRITISH-ISLES-CRYPTOGRAPHIC-BASTION-DEEPMIND-UKIC-ROI.md`](docs/BRITISH-ISLES-CRYPTOGRAPHIC-BASTION-DEEPMIND-UKIC-ROI.md) · [`gemini-context-theft-and-british-isles-bastion-case-studies.md`](docs/case-study/gemini-context-theft-and-british-isles-bastion-case-studies.md).
- **DeepMind UK · UK/ROI Policy · Liverpool/Cork Summits & `Titanium`/`Carbon` Post-Hack Safety (`2026-12-30-deepmind-uk-roi-policy-summit-titanium-carbon-safety-v1`)**:
  - **5-Table Allowlisted DLT Pipeline & 27-Source Primary Catalog:** [`deepmind_uk_roi_policy_pipeline.py`](dlt_sources/cianchosaint/policy_alignment/deepmind_uk_roi_policy_pipeline.py) + [`deepmind_antigravity_apple_security.yaml`](../../packages/codeolas/catalog/deepmind_antigravity_apple_security.yaml) indexing `deepmind.google/blog` (*Titanium*, *CodeMender*, *Big Sleep*, *FSF*, *Deep Think*, *SynthID*), `antigravity.google/docs` (`sandbox.md`, `permissions.md`, `hooks.md`, `/teamwork`), DeepMind papers (*CaMeL* `arXiv:2503.18813`, *CoT Monitorability* `arXiv:2507.11473`, *FACTS* `arXiv:2501.03200`, *SynthID* *Nature* 2024), and the *Apple Platform Security Guide PDF* (`apple-platform-security-guide.pdf`) alongside UK DSIT/AISI/NCSC, Irish DPC/NCSC-IE, and Liverpool 2025 / Cork 2026 UK–Ireland 2030 Summit commitments.
  - **Executable Safety & Lineage Verifiers:** [`deepmind_titanium_carbon_safety_verifier.py`](meaisinfhoghlaim/intranet_governance/deepmind_titanium_carbon_safety_verifier.py) + [`DEEPMIND-UK-ROI-POLICY-SUMMIT-AND-TITANIUM-CARBON-SAFETY.md`](docs/DEEPMIND-UK-ROI-POLICY-SUMMIT-AND-TITANIUM-CARBON-SAFETY.md) + [`deepmind-uk-roi-summit-titanium-carbon-safety-case-studies.md`](docs/case-study/deepmind-uk-roi-summit-titanium-carbon-safety-case-studies.md).

---

## Cross-references

- [`LICENSE.md`](LICENSE.md) — the load-bearing legal document (BUSL-1.1)
- [`AGENTS.md`](AGENTS.md) — the canonical agent routing
- [`openspec/AGENTS.md`](../../openspec/AGENTS.md) — the openspec workflow
- [`openspec/specs/cianchosaint-pipeline/spec.md`](../../openspec/specs/cianchosaint-pipeline/spec.md) — the umbrella capability spec
- [`hmgcc/`](hmgcc/) — the 7 GCHQ + HMGCC + NCSC + UKRI + Imperial College open-source projects wholesale-copied
- [`tests/`](tests/) — 14 smoke test suites for the Tier 1-4 refactor
- [cianfhoghlaim](https://github.com/cianfhoghlaim/cianfhoghlaim) — the sibling repo (education platform)
- [OpenSpec](https://github.com/Fission-AI/OpenSpec) — the spec-driven change-management tool
