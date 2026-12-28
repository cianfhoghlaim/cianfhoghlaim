# Case Study: Intranational British Isles Cyber Defence, Apple Field Devices & Multimodal Verification

> **Operational Scope**: Strictly intranational across the 8 British Isles subnations (`IE`, `NI`, `EN`, `SC`, `WL`, `IM`, `JE`, `GG`) under `BUSL-1.1` (`osint_allowlist.yaml`). Zero external cloud egress for `INTERNAL`/`RESTRICTED` tiers; spectral/statistical AI-media checks are triage indicators (`analyst_review_required = True`), not standalone courtroom proof.

## 1. Preventing Repeat British Isles Cyber Incidents

- **PSNI August 2023 FOI Hidden-Worksheet Breach & Sept 2025 McCullough Review** -> Enforced via `audit_spreadsheet_or_csv_for_hidden_pii()` (`dlt_sources/cianchosaint/cyber_defence/british_isles_cyber_incidents.py`), deterministically blocking `.xlsx` `hidden`/`veryHidden` worksheets, embedded XML comments, and personnel roster headers prior to release.
- **HSE Ireland Conti Ransomware & NCSC-IE / NICSC / Scottish Cyber Resilience** -> Store-and-forward `SovereignDatasiteNode` sync, least-privilege ACLs, and hash-chained **GCHQ Stroom** audit trails.

## 2. On-the-Ground Apple Police Devices (`meaisinfhoghlaim/apple_field_devices/`)

Grounded in actual frontline hardware (Supervised **iPhone 15/16/17 Pro / 16e** running local **`gemma-4-e2b`**, **iPad Pro** running **`gemma-4-e4b`**, Samsung Knox peers, **Axon Body 3/4 BWV**, **Motorola TETRA**, and **Cradlepoint/Peplink ESN** vehicle routers):

1. **NCSC MDM Baseline**: `evaluate_apple_police_device_posture()` and `render_police_mobileconfig_plist()` close the iOS/iPadOS gap in [`docs/source-catalogue/16-uk-ncsc-device-security.md`](../source-catalogue/16-uk-ncsc-device-security.md).
2. **Nearby X.509 Cert, Wi-Fi Evil-Twin & BLE/MAC Spoofing**: `analyze_peer_x509_certificate()`, `detect_wifi_spoofing()`, and `detect_ble_and_mac_anomalies()` catch self-signed/weak-RSA AP certs, `EAP-TLS` -> Open/PSK downgrades, locally-administered MACs (`U/L = 1`) impersonating fixed fleet gear, Espressif/Flipper BLE spam, and implausible RSSI/TX deltas.

## 3. AI-Generated Image/Audio Triage & Regulated Cryptographic Sharing (`meaisinfhoghlaim/multimodal_forensics/`)

- **Provenance + Signal Triage**: `verify_image_authenticity()` (C2PA JUMBF + Secure Enclave `ECDSA P-256` + 2D-FFT + JPEG ELA) and `verify_audio_authenticity()` (WAV/PCM STFT vocoder high-frequency cutoff + digital-zero silence ratio).
- **Regulated Sharing**: `share_regulated_multimodal_package()` splits media into 64 KiB Merkle-hashed chunks, validates one of 8 British Isles statutory gateways (`cork_summit_2026_mou`, `psni_garda_strategy_2025_2027`, `pace_1984_ew`, `pace_ni_1989`, `ie_criminal_evidence_1992`, `uk_ipa_2016`, `ie_recording_devices_2023`, `uk_eu_tca_part_3`), seals with `X25519`+`Ed25519`+`AES-256-GCM`, and emits **GCHQ Bailo v2** Data Card + **Stroom JSONL** audit entries.
