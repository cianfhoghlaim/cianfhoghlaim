# CIANCHOSAINT — Architecture Diagrams & Core Pipelines

> **Licence:** `BUSL-1.1 v2` (British-Isles public-sector bodies only — see [`../LICENSE.md`](../LICENSE.md))  
> **Scope:** Authoritative visual architecture reference for `sruth/cianchosaint`, covering monorepo modularity, the seven operational & governance pipelines, clearance-tiered Gemini vs. Sovereign Gemma 4 routing, and the air-gapped data-diode private-clone workflow.  
> **Companion Docs:** [`architecture.md`](architecture.md) · [`SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md`](SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md) · [`case-study/plate-to-social-media-statutory-chain-uk-ni-roi.md`](case-study/plate-to-social-media-statutory-chain-uk-ni-roi.md)

---

## 1. Modularity Architecture — Horizontal Layers, Bounded `sruth/*` Verticals & Private Intranet Clones

`cianfhoghlaim` separates **shared horizontal infrastructure** at the monorepo root from **bounded domain verticals** under `sruth/*`. Verticals may consume root horizontal packages, but **cross-`sruth` imports are strictly forbidden** (for example, `sruth/cianchosaint` never imports from `sruth/tuatha`, `sruth/ciandlithe`, or `sruth/crypteolas`).

Agency-owned **secure intranet private clones** extend `sruth/cianchosaint` inside an accredited zero-egress network by supplying a gitignored `intranet_sources_overlay.yaml` alongside local storage and local Tier-3 Sovereign Gemma 4 weights — without ever touching the public [`osint_allowlist.yaml`](../dlt_sources/cianchosaint/common/osint_allowlist.yaml).

```mermaid
flowchart TD
    subgraph ROOT["Monorepo Root Horizontal Substrate (cianfhoghlaim)"]
        R_PKG["packages/ (shared Python substrate and model registry)"]
        R_INFRA["bonneagar/ (self-hosted IaC stacks: Unsloth, LiteLLM, Garage, Bailo, Gaffer, Stroom)"]
        R_PROC["meaisinfhoghlaim/ (shared file processing and model routing)"]
        R_DATA["dlt_sources/ + orchestration/ + cocoindex_flows/ + schemas_src/"]
        R_WEB["web/ + notebooks/ + observability/ + openspec/"]
    end

    subgraph VERTICALS["Bounded Domain Verticals (sruth/* — ZERO cross-sruth imports)"]
        V_CS["sruth/cianchosaint/ (BI policing, defence, oversight, BUSL-1.1 v2)"]
        V_TU["sruth/tuatha/ (BI formative assessment MMO)"]
        V_CD["sruth/ciandlithe/ (BI legal, courts, tribunals, regulators)"]
        V_CC["sruth/ciancheiltis/ (Celtic-language datasets)"]
        V_CR["sruth/crypteolas/ (bounded domain vertical)"]
    end

    subgraph INTRANET["Agency-Owned Secure Intranet Private Clone (INTRANET_AIRGAP_MODE=1)"]
        OV["intranet_sources_overlay.yaml (gitignored internal endpoints and DPIA refs)"]
        DB["DurableIntranetCaseStore (SQLite WAL on local encrypted vault)"]
        G4["Local Sovereign Gemma 4 (26B-A4B, E4B, E2B, embeddinggemma-2)"]
        TG["Self-Directed Agency Tangents (OpenSpec + Pydantic v2 + HF Transformers + DLT + Tool + Test)"]
    end

    ROOT --> V_CS
    ROOT --> V_TU
    ROOT --> V_CD
    ROOT --> V_CC
    ROOT --> V_CR

    V_CS -. "git bundle + data diode transfer" .-> INTRANET
    OV --> TG
    DB --> TG
    G4 --> TG

    V_CS x--x V_TU
    V_CS x--x V_CD
    V_TU x--x V_CD
```

| Boundary | Rule | Primary Anchor |
| :--- | :--- | :--- |
| **Root → Vertical** | Allowed; verticals import shared substrate (`MODEL_REGISTRY`, routing, IaC conventions). | [`../meaisinfhoghlaim/models/routing.py`](../meaisinfhoghlaim/models/routing.py) |
| **Vertical ↔ Vertical** | Strictly prohibited (`zero cross-sruth imports`). Each vertical owns its own DLT sources, tools, tests, and licence posture. | [`architecture.md`](architecture.md) |
| **Public OSINT → Private Intranet** | One-way git bundle + wheelhouse + SHA-256 GGUF manifest across accredited data diode. | [`../scripts/intranet_airgap_bootstrap.py`](../scripts/intranet_airgap_bootstrap.py) |
| **Private Endpoints** | Isolated in gitignored `intranet_sources_overlay.yaml` with `external_egress_allowed: false`; never merged into public allowlist. | [`../dlt_sources/cianchosaint/common/osint_allowlist.yaml`](../dlt_sources/cianchosaint/common/osint_allowlist.yaml) |

---

## 2. Seven Key Cianchosaint Pipelines

### 2.1 Stage-0 Citizen Intake → Investigator Statutory Platform Production

**Modules:** [`../scripts/road_safety_intake.py`](../scripts/road_safety_intake.py) · [`../meaisinfhoghlaim/investigator_workbench/platform_production_and_spo.py`](../meaisinfhoghlaim/investigator_workbench/platform_production_and_spo.py) · [`../dlt_sources/cianchosaint/oversight_and_devolved/british_isles_oversight_and_devolved_sources.py`](../dlt_sources/cianchosaint/oversight_and_devolved/british_isles_oversight_and_devolved_sources.py)

Public citizen mode strictly terminates at **Stage 0** (evidence preservation, SHA-256 chain of custody, and non-auto-submitting portal draft). Police-only statutory gateways handle VRM → keeper lookup, seriousness/proportionality gating, jurisdiction-specific production orders, and mandatory Non-Disclosure Orders (gag orders). Every dossier produced by `draft_lawful_platform_production_dossier()` sets `auto_submitted: False`, `human_review_required: True`, and `clearance_scope: "RESTRICTED"`.

```mermaid
flowchart LR
    C0["Stage 0: Public Citizen Intake (EXIF, GPS, SHA-256 hash)"] --> P0["Portal Draft (RoadSafe London / PSNI Op Snap / Garda Traffic Watch)"]
    P0 -->|"Sworn officer boundary"| S1["Stage 1-2: VRM to Keeper and Driver Notice (s.172 RTA / Art.177 / s.107)"]
    S1 --> UID["Validate Immutable Numeric UID (meta / tiktok / discord / telegram)"]
    UID --> GATE{"Proportionality Gate (serious offence, >=12m, or group risk)"}
    GATE -->|"No (minor summary only)"| BLK["Block Invasive Content Production (Art. 8 ECHR warning)"]
    GATE -->|"Yes"| JUR{"Jurisdiction Branch"}
    JUR -->|"IE (ROI)"| IE_OUT["EU e-Evidence Reg. 2023/1543 EPO (8h emergency / 10d standard) + Dwyer/Quirke"]
    JUR -->|"EN / NI / SC / WL / CDs"| UK_OUT["IPA 2016 Part 3 + PACE Sch. 1 + COPO 2019 (>=12m, excl. telegram)"]
    IE_OUT --> NDO["Mandatory NDO / Gag Order Check (anti-tip-off)"]
    UK_OUT --> NDO
    NDO --> CASE["CASE/UCO JSON-LD PlatformProductionDossier (auto_submitted: False)"]
```

---

### 2.2 Multi-Locus F.O.U.R. Stalking Protection Order (SPO) Pipeline

**Module:** [`../meaisinfhoghlaim/investigator_workbench/platform_production_and_spo.py`](../meaisinfhoghlaim/investigator_workbench/platform_production_and_spo.py) (`build_multi_locus_spo_dossier`)

Scores incident sequences against the **Protection from Stalking Act (NI) 2022** s.1 **F.O.U.R.** framework (`Fixated`, `Obsessive`, `Unwanted`, `Repeated`), detecting `Location_A -> Location_B` multi-locus transitions, particular-knowledge vulnerability flags (`s.1(1)(b)(ii)`), hostility aggravators, and the s.14 **3-day alias-notification checklist** when the suspect is identified in `NI`. It also maps statutory citations for `IE` (*Criminal Justice (Miscellaneous Provisions) Act 2023 Part 5*) and `EN`/`WL`/`SC` (*Protection from Harassment Act 1997* + *Stalking Protection Act 2019* + *Crime and Policing Act 2026 c. 20 Part 6*).

```mermaid
flowchart TD
    INC["Incident List (location_id, channel, unwanted)"] --> LOC["Extract Distinct Locations and Channels"]
    LOC --> F["Fixated: following / watching / acoustic / proxy / online / vrm_sighting"]
    LOC --> O["Obsessive: repeated AND (multi-locus OR >=2 channels)"]
    LOC --> U["Unwanted: any incident marked unwanted=True"]
    LOC --> R["Repeated: incident_count >= 2"]
    F --> SUM["Compute four_score (0..4)"]
    O --> SUM
    U --> SUM
    R --> SUM
    SUM --> RDY{"repeated AND unwanted AND four_score >= 3"}
    RDY -->|"True"| SPO_OK["spo_application_ready = True (NDO required, human review)"]
    RDY -->|"False"| SPO_NO["spo_application_ready = False (continue evidence capture)"]
    SPO_OK --> ALIAS{"suspect_identified AND jurisdiction == NI"}
    ALIAS -->|"Yes"| S14["Attach s.14 3-Day Legal Name / Alias / Address Checklist"]
    ALIAS -->|"No"| PEND["Flag Pending DVA/DVLA VRM Lookup or Digital Order"]
```

---

### 2.3 Two-Stage Group-Topology Ring Stratification

**Module:** [`../meaisinfhoghlaim/investigator_workbench/platform_production_and_spo.py`](../meaisinfhoghlaim/investigator_workbench/platform_production_and_spo.py) (`stratify_group_topology_rings`)

Implements an **Article 8 ECHR proportionality filter** separating core organisers from passive or unwitting group members before Stage-2 targeted warrants are considered.

$$\text{centrality\_score} = w_{\text{role}} + 0.5 \times \text{degree} + 1.0 \times \text{cross\_group\_count}$$

Role weights: `owner=4.0`, `admin=3.0`, `bot_operator=2.5`, `moderator=2.0`, `relay=1.5`, `member=0.0`. Default inner-ring threshold: `min_inner_ring_score=2.5`.

```mermaid
flowchart LR
    MEM["Group Members (uid, role, cross_group_count)"] --> SCORE["Compute Centrality Score (role weight + 0.5*degree + 1.0*cross_group)"]
    EDG["Interaction Edges (source_uid, target_uid)"] --> SCORE
    SCORE --> SPLIT{"centrality_score >= 2.5"}
    SPLIT -->|"Yes"| INNER["inner_ring_targets (stage2_scope: inner_ring_target_eligible)"]
    SPLIT -->|"No"| OUTER["outer_ring_excluded (stage2_scope: outer_ring_excluded)"]
    INNER --> OUT["Sorted Topology Report (art8_proportionality_filter_applied: True, human_review_required: True)"]
    OUTER --> OUT
```

---

### 2.4 Chat-Export XSS/`CVE-2026-107181` Sanitizer & Counterfeit/`BADBOX 2.0` Device Triage

**Module:** [`../meaisinfhoghlaim/investigator_workbench/chat_and_device_sanitizer.py`](../meaisinfhoghlaim/investigator_workbench/chat_and_device_sanitizer.py) (`sanitize_suspect_chat_export`, `triage_counterfeit_or_implanted_device`)

Both utilities run **100% offline in pure Python** inside an isolated analyst environment. The chat sanitizer hashes the untouched exhibit (`original_sha256`), strips active HTML blocks (`<script>`, `<iframe>`, `<object>`, `<embed>`, `<svg>`), self-closing dangerous tags, inline `on*=` handlers, and `javascript:`/`vbscript:`/`data:text/html:` URIs, and flags suspicious `tg://` / `CVE-2026-107181` session-takeover URIs. The hardware triage helper detects Huaqiangbei Apple clones and `BADBOX 2.0`-class firmware backdoors.

```mermaid
flowchart TD
    subgraph CHAT["Chat-Export Sanitizer (sanitize_suspect_chat_export)"]
        RAW["Raw HTML / Text Export (Telegram, Discord, WhatsApp)"] --> H1["Compute original_sha256 (unmodified exhibit)"]
        H1 --> STRIP["Strip script/iframe/object/embed/svg, on*= handlers, script URIs"]
        STRIP --> CVE["Detect tg://login, tg://proxy, CVE-2026-107181, session_takeover"]
        CVE --> DEF["Defang external URLs (hxxp://, hxxps://) + html.escape preview"]
        DEF --> CRISK["Emit Risk Level (HIGH / MEDIUM / LOW) + safe_for_direct_browser_open: False"]
    end

    subgraph DEV["Hardware & Firmware Triage (triage_counterfeit_or_implanted_device)"]
        TEL["Device Telemetry (claimed_brand, soc_vendor, SEP, haptic, audio latency, firmware IoC)"] --> CHK["Evaluate Clone & Backdoor Indicators (CLONE_SOC_MISMATCH, MISSING_SEP_ATTESTATION, ERM_HAPTIC_SUBSTITUTE, DUMMY_OPTICS, FIRMWARE_BACKDOOR_RISK)"]
        CHK --> VER{"Verdict Gate"}
        VER -->|"CRITICAL or >=2 HIGH"| LIK["LIKELY_COUNTERFEIT_OR_COMPROMISED (Faraday bag + HMGCC X-ray teardown)"]
        VER -->|"Any remaining indicator"| SUS["SUSPICIOUS_FURTHER_XRAY_REQUIRED"]
        VER -->|"No indicators"| OKD["NO_OBVIOUS_CLONE_INDICATORS (standard MDM / NCSC baseline)"]
    end
```

---

### 2.5 Durable SQLite WAL 5x5x5 NIM Shift-Handover & Offline Stroom Event Sink

**Modules:** [`../meaisinfhoghlaim/intranet_governance/shift_handover_and_nim.py`](../meaisinfhoghlaim/intranet_governance/shift_handover_and_nim.py) · [`../agents/cianchosaint/tools/stroom_query.py`](../agents/cianchosaint/tools/stroom_query.py)

Replaces volatile in-memory dictionaries with a thread-safe **SQLite WAL** database (`PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;`) pointed to by `CIANCHOSAINT_INTRANET_DB_PATH` (for example, `stedding/chosaint_vault/intranet_cases.sqlite3`) so 5x5x5 NIM intelligence records and Stroom structured events survive process restarts across 12-hour policing shifts.

```mermaid
flowchart LR
    OBS["Shift Officer / Pipeline Event (craw4ai, langfuse, changedetection, unsloth_studio, litellm, cianchosaint_agent)"] --> NIM_IN["record_nim_entry() — validate A..E, 1..5, 1..5 + SHA-256 manifest"]
    OBS --> STR_IN["ingest_stroom_event() — JSON payload + event_sha256"]

    subgraph WAL["DurableIntranetCaseStore (SQLite WAL)"]
        T_NIM["Table: nim_records (indexed on case_ref, assigned_shift)"]
        T_STR["Table: stroom_events (indexed on source_id, event_type)"]
    end

    NIM_IN --> T_NIM
    STR_IN --> T_STR
    T_NIM --> HAND["list_shift_handover() (parameterized SQL, LIMIT <= 500)"]
    T_STR --> QRY["stroom_query() (RESTRICTED + ADK HITL gate, MAX_QUERY_LENGTH=4096)"]
    QRY --> ANALYST["Analyst Review (local-only, zero external exfiltration)"]
```

---

### 2.6 Sovereign Bailo v2 Approval State Machine & Gaffer `BUSL-1.1` / Sub-Judice Firewall

**Module:** [`../meaisinfhoghlaim/intranet_governance/bailo_gaffer_intranet_gates.py`](../meaisinfhoghlaim/intranet_governance/bailo_gaffer_intranet_gates.py) (`BailoApprovalState`, `BailoApprovalWorkflow`, `GafferBuslAndSubJudiceGate`)

Enforces two independent governance gates before any model runs or any graph edge is written:
1. **Bailo v2 Lifecycle:** External cloud models (`google_ai_ultra/gemini-4-*`) are strictly barred from entering `INTRANET_APPROVED` and are hard-blocked whenever `INTRANET_AIRGAP_MODE=1`. Only local Apache-2.0 Sovereign Gemma 4 models (`26B-A4B`, `E4B`, `E2B`, and `embeddinggemma-2`) hold `INTRANET_APPROVED` status.
2. **Gaffer `BUSL-1.1` & Sub-Judice Firewall:** Rejects jurisdictions outside British Isles scope (`IE`, `NI`, `EN`, `SC`, `WL`, `IM`, `JE`, `GG`, `BI_SHARED`), blocks `INTERNAL`/`RESTRICTED` criminal casework/complainant nodes from linking to political or funder nodes, and requires explicit `PoliticalSourceProvenance` citations on political edges.

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> security_review : "reviewer + justification"
    draft --> revoked : "revoke"
    security_review --> dpia_signed : "DPIA completed"
    security_review --> revoked : "revoke"
    dpia_signed --> intranet_approved : "local_only models ONLY"
    dpia_signed --> public_osint_only : "external_cloud Zone-A models"
    dpia_signed --> revoked : "revoke"
    intranet_approved --> revoked : "security revocation"
    public_osint_only --> revoked : "security revocation"
    revoked --> [*]
```

```mermaid
flowchart TD
    EDGE["Candidate Gaffer / PoliticalGraphStore Edge (source_type, target_type, jurisdiction, clearance_scope)"] --> JCHK{"jurisdiction in BRITISH_ISLES_JURISDICTIONS"}
    JCHK -->|"No"| DENY_J["DENY: outside BUSL-1.1 v2 British Isles grant"]
    JCHK -->|"Yes"| SJ{"political AND criminal_casework AND scope in INTERNAL/RESTRICTED"}
    SJ -->|"Yes"| DENY_SJ["DENY: Sub-Judice Firewall triggered"]
    SJ -->|"No"| PROV{"touches_political AND provenance_sources empty"}
    PROV -->|"Yes"| DENY_P["DENY: PoliticalSourceProvenance citation required"]
    PROV -->|"No"| ALLOW["ALLOW (BUSL-1.1 v2 compliant)"]
```

---

### 2.7 OpenMined-Inspired E2EE Datasites, `FedRAG` & DP/Byzantine FL

**Modules:** [`../meaisinfhoghlaim/datasite/README.md`](../meaisinfhoghlaim/datasite/README.md) (`policy.py`, `crypto_channel.py`, `twin.py`, `rds_governance.py`, `node.py`, `event_rpc.py`) · [`../meaisinfhoghlaim/federated/README.md`](../meaisinfhoghlaim/federated/README.md) (`privacy.py`, `fedrag.py`, `fl_coordinator.py`)

Enables cross-national (`IE` ↔ `NI` ↔ `EN`) and cross-agency (`ga`, `psni`, `met`, `mi5_palace_barracks`, `mod`, `idf`) collaboration without pooling raw `RESTRICTED` records.

```mermaid
flowchart LR
    subgraph NODE_A["Agency Datasite A (e.g. PSNI)"]
        POL_A["policy.py (syft.pub.yaml ACL + local ignore rules)"]
        TWIN_A["twin.py (TwinAsset: synthetic mock vs private records)"]
        RDS_A["rds_governance.py (AST check, k >= 5 cohort floor, single-use token)"]
    end

    subgraph E2EE["Encrypted Transport (crypto_channel.py + event_rpc.py)"]
        ENV["X25519 + Ed25519 + HKDF-SHA256 + AES-256-GCM over RFC 8949 CBOR"]
    end

    subgraph NODE_B["Agency Datasite B (e.g. An Garda Siochana)"]
        SYNC_B["node.py (3-way hash sync: NO_OP / FAST_FORWARD_PULL / PUSH_LOCAL / CONFLICT_QUARANTINED)"]
    end

    subgraph FED["Federated Intelligence Layer (federated/)"]
        DP["privacy.py (L2 clip + Gaussian DP noise + PrivacyBudgetAccountant)"]
        FRAG["fedrag.py (CrossAgencyFedRAGCoordinator, PII redaction, Merkle root, auto-elevate to local Gemma 4)"]
        FL["fl_coordinator.py (NumpyFederatedCoordinator: fedavg / trimmed_mean / multi_krum)"]
        OUT["Bailo v2 Federated Model Card + Stroom event-logging JSONL"]
    end

    NODE_A --> E2EE --> NODE_B
    NODE_A --> DP --> FL --> OUT
    NODE_B --> DP
    NODE_A --> FRAG
    NODE_B --> FRAG
```

---

## 3. Clearance-Tiered Gemini vs. Local Sovereign Gemma 4 Routing

**Modules:** [`../agents/cianchosaint/security.py`](../agents/cianchosaint/security.py) · [`../meaisinfhoghlaim/intranet_governance/bailo_gaffer_intranet_gates.py`](../meaisinfhoghlaim/intranet_governance/bailo_gaffer_intranet_gates.py)

Every agent invocation resolves its effective `ClearanceScope` (`PUBLIC` < `INTERNAL` < `RESTRICTED`), checks `BailoApprovalWorkflow.check_model_allowed()`, validates that `INTERNAL`/`RESTRICTED` endpoints resolve strictly to loopback/private hosts (`is_local_unsloth_endpoint`), and wraps sensitive tools with ADK 2.16 `@require_hitl_confirmation`.

```mermaid
sequenceDiagram
    autonumber
    actor Op as "Operator / Analyst"
    participant Agent as "Cianchosaint Agent (Agno 3.x / ADK 2.16)"
    participant Sec as "security.py (ClearanceScope + HITL Guard)"
    participant Bailo as "BailoApprovalWorkflow"
    participant Cloud as "Zone-A Google AI Ultra (gemini-4-carbon / neon / hydrogen)"
    participant Local as "Zone-B Local Sovereign Gemma 4 (26B-A4B / E4B / E2B)"
    participant Tool as "HITL-Protected Tool (e.g. stroom_query)"

    Op->>Agent: "Submit request with active ClearanceScope"
    Agent->>Sec: "resolve_effective_clearance_scope() + pre_hook"

    alt "Zone-A: PUBLIC AND INTRANET_AIRGAP_MODE == 0"
        Sec->>Bailo: "check_model_allowed(gemini-4-*, PUBLIC, airgap=False)"
        Bailo-->>Sec: "allowed=True (PUBLIC_OSINT_ONLY)"
        Agent->>Cloud: "Route public OSINT reasoning / extraction / fan-out"
        Cloud-->>Agent: "Public-tier structured response"
    else "Zone-B: INTERNAL / RESTRICTED OR INTRANET_AIRGAP_MODE == 1"
        Sec->>Bailo: "check_model_allowed(model_id, scope, airgap)"
        alt "Attempted cloud model"
            Bailo-->>Sec: "allowed=False (ClearanceViolationError / air-gap block)"
            Sec-->>Op: "Reject request (ZERO cloud egress)"
        else "Local Tier-3 Gemma 4 + loopback/private base_url"
            Bailo-->>Sec: "allowed=True (INTRANET_APPROVED, local_only)"
            Agent->>Local: "Inference on local Unsloth Studio / Apple MLX / CoreML"
            Local-->>Agent: "Air-gapped structured response"
        end
    end

    Agent->>Sec: "Invoke sensitive tool"
    Sec-->>Op: "hitl_confirmation_required (checkpoint_id, action_label)"
    Op->>Sec: "Explicit confirmation (hitl_confirmed=True)"
    Sec->>Tool: "Execute tool within clearance_context + hitl_approved"
    Tool-->>Agent: "Audited result (auto_submitted=False, local-only)"
    Agent-->>Op: "Final dossier / findings"
```

---

## 4. Data-Diode Private Clone & Self-Directed Agency Tangent Flow

**Module:** [`../scripts/intranet_airgap_bootstrap.py`](../scripts/intranet_airgap_bootstrap.py) · **Playbook:** [`SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md`](SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md)

Illustrates how a British Isles agency transfers `sruth/cianchosaint` across an accredited data diode onto an isolated intranet, validates zero-egress readiness, isolates private endpoints in `intranet_sources_overlay.yaml`, and scaffolds agency-specific improvement tangents.

```mermaid
flowchart TD
    subgraph STAGE["Connected Staging Environment (Zone A)"]
        BOM["export-bundle-manifest (BoM JSON + 9 air-gap stacks, excludes motherduck & SaaS)"]
        GITB["git bundle create cianchosaint-intranet.bundle main"]
        WHL["uv export --no-hashes + pip download ./wheelhouse/"]
        GGUF["Sovereign Gemma 4 Weights (26B-A4B, E4B, E2B, embeddinggemma-2) + SHA-256 manifest"]
    end

    DIODE["Accredited One-Way Data Diode / Media Transfer"]

    subgraph SECURE["Agency Secure Intranet (Zone B, INTRANET_AIRGAP_MODE=1)"]
        CLONE["Clone git bundle into internal Forgejo / GitLab mirror"]
        ENV["Set INTRANET_AIRGAP_MODE=1, SSL_CERT_FILE, CIANCHOSAINT_INTRANET_DB_PATH, unset MOTHERDUCK_TOKEN"]
        VER["verify-airgap --wheelhouse ./wheelhouse --models-manifest manifest.json"]
        OVL["validate-overlay --overlay ./intranet_sources_overlay.yaml (gitignored, BUSL-1.1-v2, egress=false)"]
        SCAF["scaffold-tangent --agency SLUG --tangent-name NAME --jurisdiction JUR --clearance CLR"]
        KIT["Generated Tangent Kit: openspec/, schemas_src/ (UnslothGemma4), dlt_sources/, tools/ (no auto-submit), tests/"]
    end

    BOM --> DIODE
    GITB --> DIODE
    WHL --> DIODE
    GGUF --> DIODE

    DIODE --> CLONE --> ENV --> VER --> OVL --> SCAF --> KIT
```

| CLI Subcommand | Purpose | Key Guarantee |
| :--- | :--- | :--- |
| `export-bundle-manifest` | Generates deterministic data-diode transfer BoM JSON | Lists 9 air-gap stacks (`infisical`, `lakehouse-garage`, `unsloth-serve-gemma4`, `litellm-local-only`, `bailo`, `gaffer`, `stroom`, `crawl4ai-intranet`, `pangolin-internal`) and excludes SaaS (`motherduck`, external Gemini API, hosted CI, external PyPI). |
| `verify-airgap` | Checks zero-egress readiness offline | Verifies `INTRANET_AIRGAP_MODE=1`, `MOTHERDUCK_TOKEN` unset, Bailo allows local Gemma 4 & blocks cloud Gemini, optional wheelhouse & GGUF SHA-256s. |
| `validate-overlay` | Validates private `intranet_sources_overlay.yaml` | Enforces `BUSL-1.1-v2-british-isles`, `external_egress_allowed: false`, valid British Isles jurisdiction, `https://` (or loopback) URLs, and mandatory `dpia_ref`. |
| `scaffold-tangent` | Generates a self-directed agency tangent kit | Emits OpenSpec delta, Pydantic v2 + HF Transformers pinned to `UnslothGemma4`, overlay-reading DLT loader, HITL-ready tool (`auto_submitted: False`, `allow_cloud_egress: False`), pytest smoke test, and example overlay. |
