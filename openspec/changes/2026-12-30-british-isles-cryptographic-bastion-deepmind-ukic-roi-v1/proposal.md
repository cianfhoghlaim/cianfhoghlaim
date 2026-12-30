# Change: British Isles Cryptographic Bastion for Google DeepMind, UKIC & Republic of Ireland Infrastructure

## Why
Following the December 24–25, 2026 Google Gemini standalone cloud testing-platform breach (BBC `cw3dd82971jgo`, single compromised employee credential during a holiday skeleton-crew window), GTIG warnings on model-distillation and reasoning-trace coercion, and systemic US cyber compromises (*Salt Typhoon* wiretap backdoors, *Volt Typhoon* IT/OT pre-positioning, *BeyondTrust/Treasury* & *Stryker Cork* single-admin mass-wipe pivots), British-Isles frontier AI labs (`Google DeepMind` London & `Google Ireland` Dublin GSEC), UK intelligence/cyber bodies (`GCHQ`, `NCSC-UK`, `MI5` incl. Palace Barracks NI, `SIS/MI6`, `HMGCC`, `DI/NCF`, `NCA`, `JIO/IPCO`), and Republic of Ireland partners (`NCSC-IE`, `Garda GNCCB/SDU`, `Defence Forces J2/CIS/Naval`, `DPC/ComReg/CRU/AI Office`) need deterministic, zero-backdoor cryptographic countermeasures runnable offline inside air-gapped sovereign control planes.

## What Changes
- **Tier-1 Threshold & Hybrid PQC (`packages/web3-credentials`)**: Prime-field $GF(2^{521}-1)$ Shamir $t$-of-$n$ secret sharing and GCHQ/NCSC-aligned `X25519 + ML-KEM-768` / `Ed25519 + ML-DSA-65` hybrid dual-combiners.
- **Model-Context Bastion (`sruth/cianchosaint/meaisinfhoghlaim/crypto_custody/model_context_bastion.py`)**: Holiday/nocturnal quorum elevation (`2-of-3 -> 3-of-4`), RFC 8949 Canonical CBOR `AES-256-GCM` context sealing, HMAC canary watermarking, and statistical anti-distillation tripwires.
- **British Isles Bastion Matrix (`sruth/cianchosaint/meaisinfhoghlaim/intranet_governance/british_isles_bastion_matrix.py`)**: 5-vector US breach-class countermeasure auditor, anti-*Salt Typhoon* zero-backdoor split-custody verifier, two-person MDM/5G-MEC mass-wipe circuit breaker, `CeltixConnect`/`Bude`/`Fastnet` zero-PII `H3_HEXAGON` subsea & disconnected control-plane checks, and 13 DeepMind/UKIC/ROI stakeholder playbooks.
- **Agent Tools, Handbook & Case Studies**: Wired into all 6 Cianchosaint root agents with HITL + clearance gates, full handbook, 4 runnable case studies, README links, and pytest coverage.

## Impact
- Affected specs: `british-isles-cryptographic-bastion`
- Affected code: `packages/web3-credentials/`, `sruth/cianchosaint/meaisinfhoghlaim/{crypto_custody,intranet_governance}/`, `sruth/cianchosaint/agents/cianchosaint/`, `sruth/cianchosaint/docs/`, `sruth/cianchosaint/tests/crypto_custody/`, `README.md`, `sruth/cianchosaint/README.md`
- Strict invariants: `BUSL-1.1 v2`, zero cross-`sruth` imports, `leabharlann/` read-only, zero private vault leakage, `entity_scope == "H3_HEXAGON"` on spatial records, `auto_submitted: False`, and `allow_cloud_egress: False` on `INTERNAL`/`RESTRICTED` tiers.
