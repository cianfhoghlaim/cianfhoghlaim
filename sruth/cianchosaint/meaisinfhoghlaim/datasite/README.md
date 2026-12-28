# `meaisinfhoghlaim/datasite/` — Sovereign Agency Datasites

Clean-room, zero-external-daemon Python rewrites of OpenMined's core data-sovereignty primitives tailored for cross-national (`IE` ↔ `NI` ↔ `EN`) and cross-departmental (`ga`, `psni`, `met`, `mi5_palace_barracks`, `mod`, `idf`) collaboration in `sruth/cianchosaint`:

| Module | OpenMined Upstream Pattern | Purpose |
| :--- | :--- | :--- |
| `policy.py` | `syft.pub.yaml` + `.syftignore` + `syft-http-bridge` | Declarative per-org path/extension ACLs + non-overridable local ignore rules blocking `stedding/**`, keys, and raw restricted files. |
| `crypto_channel.py` | `syft-crypto` (X3DH) | Ephemeral `X25519` + static `X25519` + `Ed25519` + `HKDF-SHA256` + `AES-256-GCM` envelopes over RFC 8949 canonical CBOR with nonce/expiry replay protection. |
| `twin.py` | `PySyft` `TwinAPIEndpoint` / `ActionObject` | Encapsulated `TwinAsset` enforcing schema parity between synthetic `mock_records` and air-gapped `_private_records`. |
| `rds_governance.py` | `PySyft` `@syft_function` / `UserCode` | Static AST & declarative safety verifier (`k >= 5` cohort floor), approval queue, and single-use SHA-256 execution tokens. |
| `node.py` | `SyftBox` 3-way hash sync | `SovereignDatasiteNode` with deterministic `NO_OP` / `FAST_FORWARD_PULL` / `PUSH_LOCAL` / `CONFLICT_QUARANTINED` sync. |
| `event_rpc.py` | `syft-event` / `FastSyftBox` | Asynchronous encrypted inbox/outbox RPC router. |
