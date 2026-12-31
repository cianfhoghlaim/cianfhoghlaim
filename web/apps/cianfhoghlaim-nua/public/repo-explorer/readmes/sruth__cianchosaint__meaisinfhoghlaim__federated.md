# `meaisinfhoghlaim/federated/` — Cross-Agency `FedRAG` & DP Federated Learning

Clean-room Python rewrites of OpenMined's `FedRAG` and `syft-flwr` offline federated training patterns for `sruth/cianchosaint`:

- **`privacy.py`**: L2 norm clipping, calibrated Gaussian DP noise, and cumulative $(\varepsilon, \delta)$ `PrivacyBudgetAccountant` (fails closed via `PrivacyBudgetExhaustedError`).
- **`fedrag.py`**: `CrossAgencyFedRAGCoordinator` with deterministic offline hashing embeddings, PII redaction, provenance Merkle roots, and automatic `ClearanceScope` elevation locking synthesis to local Tier-3 Unsloth Gemma 4 (`:8888`) whenever any `INTERNAL`/`RESTRICTED` peer participates.
- **`fl_coordinator.py`**: `NumpyFederatedCoordinator` supporting `fedavg`, `trimmed_mean`, and `multi_krum` Byzantine-robust aggregation, outputting GCHQ Bailo v2 Federated Model Cards and Stroom `event-logging` JSONL trails.
