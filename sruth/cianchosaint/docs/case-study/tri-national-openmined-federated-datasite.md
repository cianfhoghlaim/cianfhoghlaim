# Case Study: Tri-National (`IE` · `NI` · `EN`) OpenMined-Inspired Federated Datasites

## Executive Summary

Under the **March 2026 Cork UK–Ireland Summit** cooperation framework and statutory data-protection boundaries (**EU GDPR / LED 2016/680**, **UK Data Protection Act 2018 Part 3**, **Investigatory Powers Act 2016**), policing, intelligence-oversight, and defence partners across Ireland (`ga`, `ncsc_ie`, `idf`), Northern Ireland (`psni`, `nicsc`, `mi5_palace_barracks`), and Great Britain (`met`, `nca`, `mod`) cannot pool raw sensitive datasets into a centralized lakehouse.

This case study demonstrates how `sruth/cianchosaint` rewrites OpenMined's proven architecture (`PySyft`, `SyftBox`, `syft-crypto`, `syft-event`, `syft-flwr`, `FedRAG`) into a **clean-room, zero-external-daemon Python substrate** with zero cloud egress on non-public workloads.

## Operational Workflow

1. **Sovereign Datasite Setup & Ignore Rules (`meaisinfhoghlaim/datasite/`)**
   - Each participating body hosts an isolated `SovereignDatasiteNode` governed by declarative path/extension ACLs (`DatasitePolicy`) and non-overridable local ignore rules (`DatasiteIgnoreFilter`) hard-blocking `stedding/**`, `leabharlann/**`, GGUF weights, keys, and raw restricted files.
   - Store-and-forward **3-way SHA-256 sync** (`NO_OP`, `FAST_FORWARD_PULL`, `PUSH_LOCAL`, `CONFLICT_QUARANTINED`) tolerates air-gapped Cross-Domain Solutions (CDS) without silently overwriting divergent forensic artefacts.

2. **End-to-End Encrypted RPC (`crypto_channel.py` + `event_rpc.py`)**
   - Cross-border requests traverse untrusted relays inside `EncryptedDatasiteEnvelope` objects using **ephemeral `X25519` + static `X25519` ECDH**, **`HKDF-SHA256`** domain separation, **`AES-256-GCM`** over RFC 8949 canonical CBOR, **`Ed25519`** sender signatures, and monotonic nonce/expiry replay protection.

3. **Mock-vs-Private Twins & AST-Verified Remote Data Science (`twin.py` + `rds_governance.py`)**
   - A partner analyst (e.g., `psni`) inspects `ga`'s schema-identical synthetic **Mock Twin** (`inspect_datasite_mock_twin`), submits a declarative aggregate job (`propose_cross_agency_rds_job`) enforcing a **minimum cohort size ($k \ge 5$)** and zero imports/dunders, and awaits owner-side HITL approval (`approve_cross_agency_rds_job`).
   - Execution on `_private_records` consumes a **single-use SHA-256 execution token** and writes a hash-chained **GCHQ Stroom** `event-logging` JSONL entry.

4. **Clearance-Locked Cross-Agency `FedRAG` (`fedrag.py` + `cross_jurisdiction_query.py`)**
   - Calling `cross_jurisdiction_query(..., include_internal_nodes=True)` broadcasts a query across `ga`, `idf`, `psni`, `mi5_palace_barracks`, `met`, and `mod`.
   - Whenever **any** `INTERNAL` or `RESTRICTED` peer participates, effective clearance automatically elevates to `internal` (`allow_cloud_egress = False`) and locks synthesis to **local Tier-3 Unsloth Gemma 4 (`:8888`)**, returning redacted snippets sealed with a sorted-leaf **Merkle custody root**.

5. **Byzantine-Robust Differentially Private Federated Training (`fl_coordinator.py` + `privacy.py`)**
   - `NumpyFederatedCoordinator` runs offline file-synced training rounds across `IE`/`NI`/`EN` shards with L2 gradient norm clipping, calibrated Gaussian DP noise, and a fail-closed $(\varepsilon, \delta)$ `PrivacyBudgetAccountant`.
   - **`multi_krum`** and **`trimmed_mean`** reject poisoned Byzantine updates ($100\times$ adversarial spike) that corrupt plain `fedavg`.
   - Completed exercises emit a **GCHQ Bailo v2 Federated Model Card** and hash-chained **GCHQ Stroom JSONL** audit trail.

## Licence & Scope Boundary

Strictly operates under `sruth/cianchosaint/LICENSE.md` (`BUSL-1.1` British-Isles public-sector OSINT ceiling, zero private-citizen surveillance, zero external relay daemons, zero public cloud egress for `INTERNAL`/`RESTRICTED` tiers).
