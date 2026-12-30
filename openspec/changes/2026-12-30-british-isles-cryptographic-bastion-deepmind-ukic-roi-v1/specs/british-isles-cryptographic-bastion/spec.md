## ADDED Requirements

### Requirement: Prime-Field Shamir Threshold Secret Sharing and Hybrid Classical-PQC Combiners
Tier-1 `packages/web3-credentials` SHALL implement $t$-of-$n$ Shamir secret sharing over $GF(2^{521}-1)$ and domain-separated `HKDF-SHA256` hybrid `X25519 + ML-KEM-768` and `Ed25519 + ML-DSA-65` combiners.

#### Scenario: Threshold reconstruction succeeds at t shares and fails below t
- **WHEN** a 32-byte vault secret is split with `threshold_t=3` and `total_shares_n=4`
- **THEN** any 3 distinct shares reconstruct the exact secret while 2 shares raise `ValueError` with zero secret disclosure

#### Scenario: Hybrid key schedule depends on both classical and PQC secrets
- **WHEN** `derive_hybrid_classical_pqc_key` combines an `X25519` secret, an `ML-KEM-768` secret, and a session transcript
- **THEN** mutating any single byte of the classical input, PQC input, or transcript changes the derived 32-byte key

### Requirement: Frontier Model-Context Bastion with Holiday Quorum Elevation and Anti-Distillation Tripwire
Cianchosaint SHALL block single-credential standalone test-platform exports, elevate quorum during holiday/nocturnal windows, seal model context in CBOR `AES-256-GCM` envelopes with HMAC canaries, and detect API distillation bursts.

#### Scenario: Single compromised credential on Christmas Day is rejected
- **WHEN** a standalone test-platform export is requested on `2026-12-25T02:15:00Z` with only 1 employee signature
- **THEN** `evaluate_test_env_quorum_and_holiday_gate` elevates required quorum to `3` and rejects the export

#### Scenario: Sealed context enforces environment isolation and canary attribution
- **WHEN** a `gemini-4-carbon` harness context is sealed for `deepmind-london-sandbox-a`
- **THEN** unsealing in a mismatched environment fails closed and leaked text maps deterministically to `canary_fingerprint_id`

### Requirement: British Isles Bastion Matrix Across DeepMind, UKIC, and Republic of Ireland Partners
Cianchosaint SHALL audit deployments against 5 US breach classes, enforce two-person MDM/5G-MEC fleet circuit breakers, model zero-PII `H3_HEXAGON` subsea corridors with disconnected control-plane checks, and provide 13 stakeholder playbooks.

#### Scenario: Single-admin mass MDM wipe above five endpoints is blocked
- **WHEN** an MDM/Intune or 5G-MEC firmware command targets `4000` endpoints with only 1 custodian signature
- **THEN** `evaluate_two_person_mdm_and_5g_mec_circuit_breaker` blocks execution and emits a Stroom audit alert

#### Scenario: Subsea corridors enforce H3_HEXAGON scope and disconnected control-plane survival
- **WHEN** `evaluate_subsea_and_disconnected_control_plane_bastion` runs under `INTRANET_AIRGAP_MODE=1`
- **THEN** `CeltixConnect`, `Bude`, and `Fastnet` records enforce `entity_scope == "H3_HEXAGON"` with zero cloud heartbeat dependency
