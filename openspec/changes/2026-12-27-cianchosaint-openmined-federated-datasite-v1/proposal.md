# Proposal: CIANCHOSAINT OpenMined-Inspired Federated Datasites, Cross-Agency `FedRAG` & Byzantine-Robust DP Training (`IE` · `NI` · `EN`)

## Why

Following the March 2026 Cork UK–Ireland Summit and the expansion of `sruth/cianchosaint` into cryptographic custody and tri-jurisdictional (`IE` · `EN` · `NI`) crypto-forensics, British-Isles policing, intelligence-oversight, and defence partners still lack a sovereign, zero-central-honeypot mechanism to **communicate, share governed datasets, run Retrieval-Augmented Generation (`FedRAG`), and collaboratively train risk models** across separate national and departmental security domains.

OpenMined (`PySyft`, `SyftBox`, `syft-crypto`, `syft-event`, `syft-http-bridge`, `syft-flwr`, `FedRAG`) provides proven patterns for sovereign peer-to-peer data collaboration. Because external `syft` / `flwr` packages require relay daemons unsuitable for air-gapped public-sector deployments, this change **rewrites the core working primitives in clean-room, deterministic Python** inside `sruth/cianchosaint/` atop `numpy`, `cryptography`, `pydantic`, `crypto_custody/`, `security.py`, and GCHQ Bailo/Gaffer/Stroom integrations.

## What Changes

- **Sovereign Datasite Layer (`sruth/cianchosaint/meaisinfhoghlaim/datasite/`)**:
  - `policy.py`: Declarative `DatasitePolicy` (`syft.pub.yaml` equivalent) with per-org path/extension ACLs + `DatasiteIgnoreFilter` (`.syftignore` equivalent hard-blocking `stedding/**`, keys, and raw restricted files).
  - `crypto_channel.py`: `DatasiteCryptoChannel` (`syft-crypto` X3DH-style ephemeral `X25519` + static `X25519` + `Ed25519` identity signatures + `HKDF-SHA256` + `AES-256-GCM` over RFC 8949 canonical CBOR, with nonce/expiry replay protection).
  - `twin.py`: `TwinAsset` (`PySyft` Mock-vs-Private Twin) enforcing schema parity, custody sealing, and isolation of `_private_records` behind approved execution tokens.
  - `rds_governance.py`: Remote Data Science (`UserCode` / `MixedInputPolicy` analogue) with AST/declarative operator safety verification (`k >= 5` cohort floor), `RDSApprovalQueue`, single-use SHA-256 execution tokens, and ADK 2.16 HITL confirmation.
  - `node.py` & `event_rpc.py`: `SovereignDatasiteNode` with 3-way content-hash sync (`NO_OP`, `FAST_FORWARD_PULL`, `PUSH_LOCAL`, `CONFLICT_QUARANTINED`) and asynchronous file-based inbox/outbox RPC (`DatasiteEventRouter`).
- **Federated RAG & Privacy-Preserving Training (`sruth/cianchosaint/meaisinfhoghlaim/federated/`)**:
  - `privacy.py`: L2 norm clipping, calibrated Gaussian DP noise mechanism, and cumulative $(\varepsilon, \delta)$ `PrivacyBudgetAccountant` (fail-closed `PrivacyBudgetExhaustedError`).
  - `fedrag.py`: `CrossAgencyFedRAGCoordinator` with deterministic offline vectorized retrieval (pluggable for local `BAAI/bge-m3` / LanceDB), policy/grant enforcement, and automatic `ClearanceScope` elevation locking synthesis to local Tier-3 Unsloth Gemma 4 (`:8888`) whenever any `INTERNAL`/`RESTRICTED` peer participates.
  - `fl_coordinator.py`: Offline file-synced federated training (`fedavg`, `trimmed_mean`, `multi_krum` Byzantine-robust aggregation), optional GCHQ Gaffer subgraph spectral/degree feature updates, and GCHQ Bailo v2 Federated Model Card + Stroom JSONL audit output.
- **Workspace, Tooling, BAML & 6-Agent Integration**:
  - Upgrade `collaboration_workspace.py` (fix stateless singleton bug in `collaboration_workspace_action`, add `ncsc_ie`, `nicsc`, `mi5_palace_barracks`, `idf` hosts, and Datasite/Twin/RDS methods with hash-chained Stroom audit logging).
  - Upgrade `cross_jurisdiction_query.py` from static stub to live `CrossAgencyFedRAGCoordinator` routing while preserving backward-compatible output keys.
  - Add `federated_datasite_tools.py` and wire into all 6 root agents (`ga`, `psni`, `met`, `intel`, `mod`, `idf`).
  - Add `baml_src/sruth/cianchosaint/processing/federated_datasite_governance.baml`.
  - Add case study `sruth/cianchosaint/docs/case-study/tri-national-openmined-federated-datasite.md` and update `sruth/cianchosaint/README.md`.

## Impact & Hard Boundaries

- Strictly zero external relay daemons, zero public cloud egress for `INTERNAL`/`RESTRICTED` workloads, zero cross-`sruth` Python imports, and hard exclusion of `stedding/**` and `leabharlann/`.
- Strictly BUSL-1.1 British-Isles institutional OSINT/public-sector ceiling (zero private-citizen surveillance).
