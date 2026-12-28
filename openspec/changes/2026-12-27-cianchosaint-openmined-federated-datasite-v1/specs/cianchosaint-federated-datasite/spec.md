# CIANCHOSAINT OpenMined Federated Datasite Specification

## Purpose

Adds clean-room, air-gap-safe OpenMined-inspired primitives (`SyftBox` Datasite 3-way hash sync, `syft-crypto` X25519+Ed25519+AES-256-GCM envelopes, `PySyft` Mock/Private Twins, AST-verified Remote Data Science HITL governance, cross-agency `FedRAG`, and Byzantine-robust differentially private federated training) to `sruth/cianchosaint/`.

## ADDED Requirements

### Requirement: Declarative Datasite ACLs, Ignore Rules, and 3-Way Hash Sync
Each sovereign agency node (`SovereignDatasiteNode`) SHALL enforce declarative per-peer path and file-extension ACLs (`DatasitePolicy`), apply non-overridable ignore patterns blocking `stedding/**`, private keys, and raw restricted files (`DatasiteIgnoreFilter`), and synchronize artefacts using deterministic 3-way SHA-256 state (`NO_OP`, `FAST_FORWARD_PULL`, `PUSH_LOCAL`, `CONFLICT_QUARANTINED`).

#### Scenario: Private vault path blocked from publishing
- **WHEN** an operator or automated task attempts to publish a path matching `stedding/chosaint_vault/secret.parquet`
- **THEN** `DatasiteIgnoreFilter` SHALL reject the path with `DatasitePolicyError`

#### Scenario: Divergent local and remote hashes quarantined
- **WHEN** both `local_sha256` and `remote_sha256` differ from `last_synced_sha256`
- **THEN** the sync engine SHALL return `CONFLICT_QUARANTINED` without silently overwriting either copy

### Requirement: End-to-End Encrypted Store-and-Forward RPC Envelopes
Cross-agency Datasite RPC messages SHALL be sealed using ephemeral `X25519` + static `X25519` key agreement (`HKDF-SHA256` domain separation), `AES-256-GCM` authenticated encryption over RFC 8949 canonical CBOR, and `Ed25519` sender signatures with monotonic nonce and expiry replay protection.

#### Scenario: Tampered or replayed envelope rejected
- **WHEN** an envelope ciphertext is modified, decrypted by the wrong recipient keypair, or replayed with an already-seen nonce
- **THEN** `open_datasite_envelope` SHALL reject the message with `DatasiteCryptoError`

### Requirement: Mock-vs-Private Twin Isolation and AST-Verified Remote Data Science
Every governed dataset (`TwinAsset`) SHALL expose schema-identical synthetic `mock_records` separately from encapsulated `_private_records`. External computation proposals (`RemoteExecutionProposal`) SHALL pass static AST/declarative safety verification with a minimum aggregation cohort size (`k >= 5`) and receive explicit owner approval issuing a single-use SHA-256 execution token before executing on `_private_records`.

#### Scenario: Unsafe code or small-cohort dump rejected
- **WHEN** a proposal requests raw row exfiltration, prohibited imports/dunders, or an aggregate cohort smaller than `5`
- **THEN** `inspect_query_plan_safety` SHALL reject the proposal before queueing for approval

#### Scenario: Single-use token prevents unauthorized re-execution
- **WHEN** an approved `RemoteExecutionProposal` is executed a second time on `_private_records`
- **THEN** execution SHALL fail closed because the single-use execution token was consumed

### Requirement: Clearance-Locked Cross-Agency `FedRAG`
`CrossAgencyFedRAGCoordinator` SHALL broadcast queries to authorized agency Datasites, execute local retrieval per peer, compute the most restrictive `ClearanceScope` across all contributing peers, and enforce local Tier-3 Unsloth Gemma 4 (`:8888`) routing (`allow_cloud_egress = False`) whenever any `INTERNAL` or `RESTRICTED` Datasite participates.

#### Scenario: Non-public peer elevates synthesis clearance to local-only
- **WHEN** a `FedRAG` query retrieves context from both a `PUBLIC` Datasite and an `INTERNAL` Datasite
- **THEN** the coordinator SHALL set `effective_clearance_scope = "internal"` and `allow_cloud_egress = False`

### Requirement: Byzantine-Robust Differentially Private Federated Training
`NumpyFederatedCoordinator` SHALL execute offline file-synced federated rounds supporting `fedavg`, `trimmed_mean`, and `multi_krum` aggregation, L2 gradient norm clipping, calibrated Gaussian DP noise, cumulative $(\varepsilon, \delta)$ privacy-budget accounting (`PrivacyBudgetExhaustedError` on cap breach), and GCHQ Bailo v2 Federated Model Card + Stroom JSONL export.

#### Scenario: Poisoned Byzantine update rejected by Multi-Krum and Trimmed Mean
- **WHEN** one participating agency submits a corrupted update scaled by `100x`
- **THEN** `multi_krum` and `trimmed_mean` SHALL suppress the outlier update and keep global model parameters bounded relative to honest updates

#### Scenario: Exhausted privacy budget halts further training
- **WHEN** cumulative epsilon expenditure exceeds the Datasite's configured `max_epsilon`
- **THEN** `PrivacyBudgetAccountant` SHALL raise `PrivacyBudgetExhaustedError`
