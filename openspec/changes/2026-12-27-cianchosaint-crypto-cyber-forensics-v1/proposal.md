# Proposal: CIANCHOSAINT Cryptography, Cross-Border Custody & Cryptocurrency Forensics (`IE` · `EN` · `NI`)

## Why

The `sruth/cianchosaint` vertical already provides open-source data engineering, file processing, HMGCC/GCHQ integrations (Bailo, Gaffer, Stroom, CyberChef, NCSC Device Security), and zero-egress local Gemma 4 (`:8888`) inference for British Isles policing, defence, and intelligence-oversight bodies. However, it has no dedicated **cryptographic custody** or **cryptocurrency-forensics** capability.

Drawing defensive cryptographic patterns (RFC 8949 canonical CBOR, typed replay-proof attestations, auto-versioned audit chains, per-record `canAccess` selective disclosure ACLs, and 7 audited smart-contract vulnerability classes) from the donated `havona` reference repository—and grounding them in workspace deep research on the **March 2026 Cork UK–Ireland Summit**, **MI5 Palace Barracks / Belfast Cyber-AI Hub (CSIT/NICSC)**, **sovereign control planes / PQC agility**, and **cryptocurrency VASP arbitrage / signal-network / DeFi forensics**—lowers the barrier of entry and eliminates duplicated foundational engineering for lean `IE`, `EN`, and `NI` public-sector teams.

## What Changes

- **Pillar A — Sovereign Cryptographic Custody & Cross-Border Sharing (`sruth/cianchosaint/meaisinfhoghlaim/crypto_custody/`)**:
  - Pure-Python, zero-external-chain **RFC 8949 Core Deterministic CBOR** encoder, strict bounded decoder (size/depth/canonical-order validation), `SHA-256` custody digest, and sorted-leaf Merkle batch inclusion proofs.
  - Algorithm-agile **`CustodyAttestation`** (`ed25519`, `ecdsa-p256`, `eip712-secp256k1` envelope metadata, reserved `ml-dsa-65` PQC slot) with replay protection (`nonce` + used-digest registry + bounded expiry), context-scoped `HMAC-SHA256` pseudonymous identifiers (fail-closed outside dev/test), and append-only versioned custody ledger (`MAX_VERSIONS_PER_RECORD = 50`, paginated reads only).
  - Upgraded `CollaborationWorkspaceManager` with optional cryptographic custody sealing, **time-bounded, revocable cross-border `canAccess` grants** (with statutory basis metadata and HITL confirmation), and hash-chained **GCHQ Stroom** `event-logging` JSONL audit export.
- **Pillar B — Tri-Jurisdictional (`IE` · `EN` · `NI`) Regulatory OSINT & Forensics Tools**:
  - New BAML extraction schemas (`baml_src/sruth/cianchosaint/processing/crypto_cyber_forensics_extraction.baml`) with `osint_ceiling_enforced = true`, `licence_posture = "BUSL-1.1 (British-Isles-only)"`, and `analyst_review_required = true`.
  - Allowlisted public-sector regulatory URLs (`centralbank.ie`, `fca.org.uk`, `nationalcrimeagency.gov.uk`, `electoralcommission.org.uk`, `octf.gov.uk`) added to `osint_allowlist.yaml` and an offline-first DLT source (`tri_jurisdiction_crypto_osint.py`).
  - Deterministic zero-egress forensic tools (`crypto_cyber_forensics.py`): static smart-contract vulnerability auditor (7 Havona-derived classes), offline GCHQ CyberChef recipe builder, DeFi liquidation Health Factor calculator, GCHQ Gaffer v2 cluster element exporter + Bailo Data Card, and tri-jurisdictional (`IE`/`EN`/`NI`) statutory gateway lookup.
  - Wired into `ga_root_agent` (`IE`), `psni_root_agent` (`NI`), `met_root_agent` (`EN`), and `intel_root_agent` (`NI` Palace Barracks / UKIC oversight) enforcing `ClearanceScope` and ADK 2.16 HITL confirmation.
- **Three Reproducible Open-Source Case Studies (`sruth/cianchosaint/docs/case-study/`)**:
  1. `crypto-vasp-arbitrage-and-seizure-chain-ie-en-ni.md`
  2. `commercial-dlt-cryptography-to-sovereign-cyber-defence.md`
  3. `cork-summit-palace-barracks-attested-osint-sharing.md`

## Impact & Hard Boundaries

- Strictly non-financial / zero economic tokens / zero public blockchain writes inside `sruth/cianchosaint/`.
- Zero cross-`sruth` Python imports and zero imports/copies from `stedding/`. `leabharlann/` stays strictly read-only.
- All `INTERNAL` / `RESTRICTED` clearance workflows execute exclusively on local Tier-3 Unsloth Studio Gemma 4 (`:8888`) with ADK 2.16 HITL confirmation.
