# CIANCHOSAINT Crypto & Cyber Forensics Specification

## Purpose

Adds sovereign cryptographic chain-of-custody primitives, cross-border selective-disclosure dossier sharing, and tri-jurisdictional (`IE` · `EN` · `NI`) cryptocurrency-forensics OSINT pipelines to `sruth/cianchosaint/` without introducing financial tokens or public-chain writes.

## ADDED Requirements

### Requirement: Deterministic RFC 8949 Canonical CBOR Custody
The system SHALL serialize OSINT dossier payloads, file metadata, and attestation bodies using RFC 8949 Core Deterministic CBOR with sorted map keys, bounded decoding limits (max bytes and max nesting depth), and SHA-256 content digests.

#### Scenario: Identical canonical digest across key orderings
- **WHEN** two logically identical dossier dicts are passed with keys inserted in different orders
- **THEN** `compute_custody_sha256` SHALL return the exact same 64-character lowercase hex digest

#### Scenario: Malformed or oversized CBOR rejected before decode
- **WHEN** a truncated, deeply nested, or oversized CBOR payload is passed to the bounded decoder
- **THEN** the decoder SHALL raise a `ValueError` fail-closed before materializing objects

### Requirement: Replay-Proof Algorithm-Agile Custody Attestations
The system SHALL support signing and verifying structured `CustodyAttestation` envelopes with an explicit algorithm agility header (`ed25519`, `ecdsa-p256`, and reserved `ml-dsa-65` PQC metadata), per-signer nonces, bounded expiry windows (`<= 1 hour`), used-signature replay rejection, and context-scoped `HMAC-SHA256` pseudonymous identifiers.

#### Scenario: Replayed or expired attestation rejected
- **WHEN** a verifier receives an attestation whose expiry has elapsed or whose signature digest was already recorded
- **THEN** verification SHALL reject the attestation with an explicit error

### Requirement: Versioned Dossier Ledger and Time-Bounded Cross-Border ACL
`CollaborationWorkspaceManager` SHALL support append-only versioned dossier histories capped at 50 versions per dossier with paginated reads, time-bounded revocable `canAccess` grants citing a statutory basis (`IE`/`EN`/`NI` cross-border instruments), ADK 2.16 HITL confirmation for ACL changes, and hash-chained GCHQ Stroom `event-logging` JSONL audit export.

#### Scenario: Expired or revoked cross-border access grant denied
- **WHEN** an external agency queries a dossier after its `canAccess` grant expires or is revoked
- **THEN** access SHALL be denied with `PermissionError`

### Requirement: Tri-Jurisdictional (`IE`, `EN`, `NI`) Crypto-Forensics OSINT & Tooling
The system SHALL provide allowlisted `IE`/`EN`/`NI` crypto-regulatory DLT ingestion, typed BAML extractors enforcing `osint_ceiling_enforced = true` and `analyst_review_required = true`, and deterministic zero-egress tools for smart-contract vulnerability auditing (7 vulnerability classes), offline GCHQ CyberChef recipe generation, DeFi liquidation Health Factor calculation, GCHQ Gaffer v2 cluster export, and statutory gateway lookup.

#### Scenario: Smart-contract static audit flags critical patterns
- **WHEN** `audit_smart_contract_patterns` inspects Solidity containing raw assembly `ecrecover` splitting, unbounded key loops, hardcoded private keys, or missing access control
- **THEN** it SHALL report each matching vulnerability class with severity and remediation guidance

#### Scenario: ClearanceScope and zero-egress enforcement
- **WHEN** active crypto-forensics or workspace ACL tools are executed under `ClearanceScope.INTERNAL` or `ClearanceScope.RESTRICTED`
- **THEN** they SHALL remain strictly local/zero-cloud-egress and require ADK 2.16 HITL confirmation
