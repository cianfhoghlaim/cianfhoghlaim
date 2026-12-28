# Spec Delta: Cianchosaint Intranet Workbench & Governance

## ADDED Requirements

### Requirement: Investigator-Side Statutory Production & Gag-Order Gate
The system SHALL generate non-auto-submitting statutory platform production dossiers encoding UK (`EN`/`NI`/`SC`: IPA 2016, PACE Sch. 1, COPO 2019) and ROI (`IE`: EU e-Evidence Reg. 2023/1543, *Dwyer*/*Quirke*) proportionality gates, immutable UID checks, 90-day holds, and Non-Disclosure Order flags.

#### Scenario: Minor traffic infraction blocked from invasive production order
- **WHEN** an investigator drafts a production dossier for a standalone minor traffic infraction without indictable or serial risk indicators
- **THEN** the system returns `proportionality_passed: false` and blocks content production escalation.

#### Scenario: Stalking dossier enforces Non-Disclosure Order flag
- **WHEN** an investigator drafts a production dossier involving stalking or coercive control
- **THEN** `non_disclosure_order_required` is `true` and the output states `auto_submitted: false`.

### Requirement: Multi-Locus F.O.U.R. SPO Builder & Two-Stage Group Topology
The system SHALL score multi-locus stalking patterns (`Location_A -> Location_B`) under *Protection from Stalking Act (NI) 2022* s.1 F.O.U.R. criteria with s.14 3-day alias-notification checklists, and stratify Stage-1 group edges into inner-ring organisers versus outer-ring passive bystanders.

#### Scenario: Outer-ring bystanders excluded from Stage-2 warrant scope
- **WHEN** a group topology contains high-degree administrators and single-edge passive members
- **THEN** passive members are classified as `outer_ring_excluded` and withheld from Stage-2 targeted warrant drafts.

### Requirement: Sovereign Bailo v2 Registry & Air-Gap State Machine
The system SHALL remove retired foreign/cloud model entries (`minimax-m3`, `gemini-2.5-pro`) from the Bailo registry, register Sovereign Gemma 4 local models (`26b-a4b`, `e4b`, `e2b`, `embeddinggemma-2`) plus Zone-A Google AI Ultra models, and block cloud models whenever `INTRANET_AIRGAP_MODE=1` or `ClearanceScope != PUBLIC`.

#### Scenario: Cloud model blocked in air-gapped intranet mode
- **WHEN** a workflow requests a `PUBLIC_OSINT_ONLY` model with `INTRANET_AIRGAP_MODE=1`
- **THEN** `BailoApprovalWorkflow` raises or returns a denial enforcing local Gemma 4 execution.

### Requirement: Durable Local Intranet 5x5x5 NIM Store & Live Stroom Sink
The system SHALL persist 5x5x5 NIM intelligence records, shift-handover notes, and structured Stroom events in a durable SQLite WAL store so records survive process restarts offline.

#### Scenario: Shift handover survives store reopen
- **WHEN** an officer stores a 5x5x5 NIM record and reopens the SQLite database path from a new instance
- **THEN** the record, handling code, and handover notes remain intact and queryable.

### Requirement: Sub-Judice Political-Casework Firewall
The Gaffer `BUSL-1.1` gate SHALL reject linking `INTERNAL` or `RESTRICTED` active criminal complainant records to political party or elected-official entities while permitting Zone-A public procurement/donor integrity checks carrying provenance citations.

#### Scenario: Active criminal complainant blocked from political-party edge
- **WHEN** an edge connects an `INTERNAL` complainant entity to a `politician` or `political_party` entity
- **THEN** the firewall denies the edge with `sub_judice_firewall_triggered: true`.

### Requirement: Secure Intranet Private-Clone Bootstrap & Tangent Scaffolder
The repository SHALL provide `sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py` supporting `verify-airgap`, `validate-overlay`, `export-bundle-manifest`, and `scaffold-tangent` offline without mutating public `osint_allowlist.yaml`.

#### Scenario: Agency scaffolds an isolated intranet tangent offline
- **WHEN** an operator invokes `scaffold-tangent` with agency, tangent name, jurisdiction, and clearance scope
- **THEN** the script emits an OpenSpec delta, BAML stub pinned to local Gemma 4, offline DLT loader, HITL-gated tool, example `intranet_sources_overlay.yaml`, and pytest template.
