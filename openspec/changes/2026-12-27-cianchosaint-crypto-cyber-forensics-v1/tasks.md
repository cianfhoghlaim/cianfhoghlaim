# Tasks: `2026-12-27-cianchosaint-crypto-cyber-forensics-v1`

- [x] Create OpenSpec v2.3 change bundle (`proposal.md`, `tasks.md`, `specs/cianchosaint-crypto-cyber-forensics/spec.md`)
- [x] Implement Pillar A `sruth/cianchosaint/meaisinfhoghlaim/crypto_custody/canonical_cbor.py` (RFC 8949 deterministic CBOR + bounded decoder + Merkle batch proofs)
- [x] Implement Pillar A `sruth/cianchosaint/meaisinfhoghlaim/crypto_custody/structured_attestation.py` (algorithm-agile Ed25519/ECDSA-P256/PQC-ready attestations, replay protection, context-scoped HMAC commitments, versioned ledger capped at 50)
- [x] Upgrade `sruth/cianchosaint/agents/cianchosaint/tools/collaboration_workspace.py` with custody sealing, time-bounded `canAccess` cross-border grants, HITL confirmation, and hash-chained Stroom JSONL export
- [x] Add `baml_src/sruth/cianchosaint/processing/crypto_cyber_forensics_extraction.baml`
- [x] Add official `IE`/`EN`/`NI` crypto-regulatory URLs to `sruth/cianchosaint/dlt_sources/cianchosaint/common/osint_allowlist.yaml`
- [x] Implement `sruth/cianchosaint/dlt_sources/cianchosaint/crypto_forensics/tri_jurisdiction_crypto_osint.py` (offline-first, allowlist-enforced)
- [x] Implement `sruth/cianchosaint/agents/cianchosaint/tools/crypto_cyber_forensics.py` and wire onto `ga`, `psni`, `met`, and `intel` root agents
- [x] Author the 3 reproducible open-source case studies in `sruth/cianchosaint/docs/case-study/`
- [x] Add and run unit tests, RBAC/HITL tests, `openspec validate --strict`, and YAML/BAML checks
