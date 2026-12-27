# Case Study 3: Post-March 2026 Cork Summit Multi-Agency OSINT Dossier Sharing (`IE` Garda ↔ `NI` PSNI / Palace Barracks Ecosystem ↔ `EN` Met / NCA)

> **Operational Context**: Following the **March 2026 UK–Ireland Summit in Cork** (rebooted Defence & Security MoU, subsea-cable protection, £937M bilateral AI/telecoms investment) and building on the **Belfast Cyber Corridor** (**MI5 Palace Barracks**, **PSNI Centralized Digital Intelligence Team**, **NICSC**, and QUB **CSIT £18.9M Cyber-AI Hub**), lean Irish and UK agencies benefit from sharing *common, cryptographically attested OSINT case studies* without duplicating foundational data-engineering work or exposing sensitive data to external clouds.

---

## 1. End-to-End Cross-Border Sharing Workflow

1. **Ingest & Canonicalize (`IE` — An Garda Síochána)**:
   - Public regulatory/OSINT records are fetched exclusively through `osint_allowlist.yaml`.
   - Serialized with **RFC 8949 Canonical CBOR** (`compute_custody_sha256`) and batched with a **sorted-leaf Merkle root**.
2. **Sign & Version (`CustodyLedger`)**:
   - Agency analyst signs a **`CustodyAttestation`** (Ed25519 or ECDSA P-256, PQC-ready `ml-dsa-65` header, nonce + `<= 1h` expiry).
   - Amendments create immutable chained versions (`v1 -> v2 -> v3`, capped at `50`).
3. **Selective Disclosure (`CollaborationWorkspaceManager` `canAccess` ACL)**:
   - Under `ClearanceScope.INTERNAL` / `RESTRICTED` + ADK 2.16 HITL confirmation, `grant_dossier_access` issues a **time-bounded, revocable grant** naming:
     - `target_org` (e.g. `psni`, `mi5_palace_barracks`, `nca`)
     - `statutory_basis` (e.g. *March 2026 Cork UK–Ireland Summit MoU* / *PSNI–Garda Cross-Border Strategy 2025–2027* / *UK–EU TCA Part III*)
     - `expires_at` (ISO-8601 UTC expiry)
4. **Local Zero-Egress Review & Audit Export (`NI` / `EN`)**:
   - Receiving agency verifies `verify_dossier_access(...)` and inspects the dossier on **local Tier-3 Unsloth Studio Gemma 4 (`:8888`)** with zero cloud egress.
   - Workspace emits a **hash-chained GCHQ Stroom `event-logging` JSONL** audit trail and **GCHQ Bailo v2** Data Card attestation.

---

## 2. Runnable Demonstration

```python
from datetime import UTC, datetime, timedelta
from sruth.cianchosaint.agents.cianchosaint.tools.collaboration_workspace import (
    CollaborationWorkspaceManager,
)

mgr = CollaborationWorkspaceManager()
ws = mgr.create_workspace(
    workspace_id="ws-cork-summit-2026",
    name="IE Garda <-> NI PSNI/Palace Barracks <-> EN NCA OSINT Exchange",
    created_by="analyst@garda.ie",
)
mgr.add_dossier(
    ws.workspace_id,
    dossier_id="crypto-vasp-001",
    cohort="crypto_cyber_forensics",
    source="https://www.centralbank.ie/regulation/anti-money-laundering-and-countering-the-financing-of-terrorism/virtual-asset-service-providers",
    added_by="analyst@garda.ie",
    custody_sha256="a" * 64,
    version=1,
    jurisdiction="ie",
    clearance_scope="internal",
)

expires = (datetime.now(UTC) + timedelta(hours=24)).isoformat()
mgr.grant_dossier_access(
    ws.workspace_id,
    dossier_id="crypto-vasp-001",
    target_org="psni",
    statutory_basis="March 2026 Cork UK-Ireland Summit Defence & Security MoU",
    granted_by="superintendent@garda.ie",
    expires_at=expires,
)
# Verified access succeeds; revoking immediately denies access
mgr.verify_dossier_access(ws.workspace_id, "crypto-vasp-001", "psni")
stroom_jsonl = mgr.export_stroom_audit_jsonl(ws.workspace_id)
print(stroom_jsonl)
```
