# Case Study 2: Extracting Defensive Cryptography & Vulnerability Lessons from Commercial Blockchain Stacks

> **Purpose**: Demonstrates how `sruth/cianchosaint/` adopts **defensive cryptographic primitives** from commercial distributed-ledger engineering (illustrated by the donated `havona` reference repository) **without** adopting commercial tokens, economic incentives, or public blockchain writes.

---

## 1. Clean-Room Architectural Translation

| Commercial Blockchain Pattern (`havona`) | Flaw Identified in Audit (`SECURITY_ANALYSIS.md`) | Sovereign `sruth/cianchosaint/` Replacement |
| :--- | :--- | :--- |
| `CBOREncoding.sol` / `CBORDecoding.sol` | Unvalidated CBOR decode (§4.1) | Pure-Python **RFC 8949 Core Deterministic CBOR** with bounded `MAX_CBOR_BYTES`, `MAX_CBOR_DEPTH`, and canonical key-order checks (`canonical_cbor.py`). |
| `HavonaPersistor.setSignedBlob` (EIP-712) | Replay without nonce/expiry (§2.1) | Pure-Python algorithm-agile **`CustodyAttestation`** (`ed25519` / `ecdsa-p256` / reserved `ml-dsa-65` PQC slot) with nonce, `<= 1h` expiry, and used-signature rejection. |
| `HavonaPersistor.blobVersions` | Unbounded `getAllKeys()` loop (§3.1) | Append-only **`CustodyLedger`** capped at `MAX_VERSIONS_PER_RECORD = 50` with strictly paginated `get_history_paginated(offset, limit)`. |
| `HavonaPersistor.canAccess` (TEE logs) | External control-plane / TEE trust assumptions | Time-bounded, revocable cross-border **`DossierAccessGrant`** inside `CollaborationWorkspaceManager` + hash-chained **GCHQ Stroom** JSONL logs + local Gemma 4 (`:8888`) zero-egress execution. |
| `HavonaMemberManager.splitSignature` | Raw assembly `ecrecover` malleability (§5.1) | Standard `cryptography` library verification only; zero custom assembly. |
| `member_blockchain.py` (`SHA256(seed:id)`) | Hardcoded default seed & cross-context correlation | Context-scoped **`HMAC-SHA256(infisical_secret, domain_sep \|\| agency_context \|\| ref_id)`** that fails closed outside explicit dev/test mode. |

---

## 2. Sovereign Control Plane & Post-Quantum Agility

Workspace deep research (`cybersecurity_strategy_for_british_isles.pdf`, `us_tech_infiltration_and_uk_ireland_defense.pdf`) highlights three risks relevant to British Isles defence and policing:
1. **Control-Plane Lock-Out**: Relying on foreign cloud control planes (e.g. CLOUD Act exposure or heartbeat revocation) breaks operational continuity. CIANCHOSAINT runs disconnected local **Unsloth Studio Gemma 4 (`:8888`)** and **Infisical/Locket `tmpfs`** key mounts.
2. **E2EE Backdoor Paradox**: Weakening end-to-end encryption (as analysed in the Feb 2025 UK ADP withdrawal) exposes domestic traffic on subsea corridors (e.g. CeltixConnect / Fastnet).
3. **Algorithm Agility & PQC**: Lessons from `Dual_EC_DRBG` motivate explicit algorithm-agility headers (`alg`, `pqc_alg_hint="ml-dsa-65"`) inside every signed `CustodyAttestation` envelope.

---

## 3. Runnable Offline Example

```python
from cryptography.hazmat.primitives.asymmetric import ed25519
from sruth.cianchosaint.meaisinfhoghlaim.crypto_custody import (
    CustodyAttestation,
    CustodyLedger,
    compute_custody_sha256,
    sign_attestation_ed25519,
)

ledger = CustodyLedger()
key = ed25519.Ed25519PrivateKey.generate()
payload = {"dossier_id": "ie-en-ni-001", "summary": "Allowlisted OSINT snapshot", "jurisdiction": "ie"}
sha = compute_custody_sha256(payload)
allowlist_sha = compute_custody_sha256({"allowlist_version": 1})

att = CustodyAttestation(
    dossier_id="ie-en-ni-001",
    jurisdiction="ie",
    clearance_scope="internal",
    custody_sha256=sha,
    source_allowlist_sha256=allowlist_sha,
    version=1,
    previous_version_sha256=CustodyLedger.ZERO_HASH,
    signer_org="garda_gnccb",
    nonce=ledger.next_nonce("garda_gnccb"),
    issued_at=1_766_800_000,
    expires_at=1_766_800_900,
    alg="ed25519",
    pqc_alg_hint="ml-dsa-65",
)
signed = sign_attestation_ed25519(att, key)
rec = ledger.append_version("ie-en-ni-001", payload, actor="gnccb@garda.ie", attestation=signed, now_ts=1_766_800_100)
print(rec.version, rec.custody_sha256)
```
