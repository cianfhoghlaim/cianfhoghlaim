# `crypto_custody` — Sovereign Cryptographic Custody for `sruth/cianchosaint`

Pure-Python, zero-external-chain cryptographic chain-of-custody primitives for British Isles public-sector OSINT file processing and cross-border (`IE` · `EN` · `NI`) dossier sharing. Strictly non-financial (no economic tokens or public blockchain writes).

## Modules

- **`canonical_cbor.py`**: Zero-dependency **RFC 8949 Core Deterministic CBOR** encoder, strict bounded decoder (`MAX_CBOR_BYTES = 1 MiB`, `MAX_CBOR_DEPTH = 16`, canonical key-order & trailing-byte checks), SHA-256 custody digests, and sorted-leaf Merkle batch inclusion proofs (`MAX_BATCH_SIZE = 50`).
- **`structured_attestation.py`**: Algorithm-agile **`CustodyAttestation`** (`ed25519`, `ecdsa-p256`, reserved `ml-dsa-65` PQC hint), replay protection (`nonce`, used-signature registry, `<= 1h` expiry window), fail-closed context-scoped `HMAC-SHA256` pseudonymous commitments (`CIANCHOSAINT_CUSTODY_HMAC_KEY`), and append-only `CustodyLedger` (`MAX_VERSIONS_PER_RECORD = 50`, paginated reads only).

## Remediated Audit Classes

Directly addresses all 7 vulnerability classes from commercial smart-contract security reviews: missing RBAC/ACL, signature replay, custom-assembly `ecrecover` malleability, unbounded loop DoS, hardcoded keys/seeds, unvalidated CBOR deserialization, and opaque external control-plane/TEE trust assumptions.

## Related Docs

- [Case Study 1 — `IE`/`EN`/`NI` Crypto VASP Arbitrage & Seizure Chain](../../docs/case-study/crypto-vasp-arbitrage-and-seizure-chain-ie-en-ni.md)
- [Case Study 2 — Commercial DLT Cryptography to Sovereign Cyber Defence](../../docs/case-study/commercial-dlt-cryptography-to-sovereign-cyber-defence.md)
- [Case Study 3 — Post-March 2026 Cork Summit Attested OSINT Sharing](../../docs/case-study/cork-summit-palace-barracks-attested-osint-sharing.md)
- [OpenSpec `2026-12-27-cianchosaint-crypto-cyber-forensics-v1`](../../../../openspec/changes/2026-12-27-cianchosaint-crypto-cyber-forensics-v1/proposal.md)
