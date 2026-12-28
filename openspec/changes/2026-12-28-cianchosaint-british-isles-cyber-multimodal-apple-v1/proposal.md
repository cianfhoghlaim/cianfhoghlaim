# Proposal: CIANCHOSAINT Intranational British Isles Cyber Defence, Regulated Multimodal Sharing & Apple Field Device Cert/RF Spoofing Analysis

## Why

Recent cyber and data-governance incidents across the 8 British Isles subnations — notably the **PSNI August 2023 FOI hidden-worksheet breach** (followed by the September 2025 McCullough Review), **HSE Ireland Conti ransomware**, **UK Electoral Commission intrusion**, and third-party supplier compromises affecting NHS, British Library, TfL, and MoD contractors — highlight the need for:
1. Shared, **intranational (`BUSL-1.1`) preventive controls** and post-incident lessons across `IE`, `NI`, `EN`, `SC`, `WL`, `IM`, `JE`, and `GG`.
2. **Regulated, cryptographically attested multimodal sharing** (images, audio, BWV clips, and RF/X.509 telemetry) between policing and intelligence agencies, paired with offline triage for **AI-generated images and audio**.
3. **On-the-ground Apple police device assurance** closing the iOS/iPadOS MDM gap in `16-uk-ncsc-device-security.md` with local **Gemma 4 `E2B`/`E4B`** edge manifests and deterministic **nearby X.509 certificate, Bluetooth/BLE, MAC/OUI, and Wi-Fi Evil-Twin spoofing analysis**.

## What Changes

- **Intranational Cyber Defence & Leak Prevention (`sruth/cianchosaint/dlt_sources/cianchosaint/cyber_defence/`)**:
  - Allowlisted British Isles cyber-resilience DLT source (`british_isles_cyber_incidents.py`).
  - Deterministic `.xlsx` (ZIP XML hidden/veryHidden worksheets, comments, docProps) and CSV PII scrubber (`audit_spreadsheet_or_csv_for_hidden_pii`) preventing PSNI-style spreadsheet leaks prior to FOIA or inter-agency release.
- **Apple Police Devices (`sruth/cianchosaint/meaisinfhoghlaim/apple_field_devices/`)**:
  - `mdm_and_edge_llm.py`: NCSC-aligned iOS/iPadOS Supervised MDM posture evaluator returning schema-compatible `NCSCConfigStatus`, stdlib `plistlib` `.mobileconfig` generator, and GCHQ Bailo v2 edge manifest (`gemma-4-e2b` iPhone / `gemma-4-e4b` iPad, zero cloud egress).
  - `nearby_cert_rf_analyzer.py`: Offline X.509/802.1X certificate validator, Wi-Fi Evil-Twin downgrade detector, and Bluetooth/BLE + MAC/OUI spoofing analyzer tailored to actual British Isles police fleet devices (iPhone/iPad, Samsung Knox, Axon BWV, Motorola TETRA, Cradlepoint ESN routers, and rogue ESP32/tracker rigs).
- **Multimodal Authenticity & Regulated Sharing (`sruth/cianchosaint/meaisinfhoghlaim/multimodal_forensics/`)**:
  - `synthetic_media_verifier.py`: Offline C2PA JUMBF + Apple Secure Enclave `ECDSA P-256` provenance inspector, image 2D-FFT/ELA forensic triage, and WAV/PCM STFT vocoder/digital-zero audio triage (`analyst_review_required = True`).
  - `regulated_multimodal_share.py`: 64 KiB chunked sorted-leaf Merkle manifest + mandatory British Isles statutory gateway check + `X25519`/`Ed25519`/`AES-256-GCM` Datasite envelope sealing + GCHQ Stroom/Bailo audit output.
- **BAML, Tools, 6 Root Agents & Case Study**:
  - `baml_src/sruth/cianchosaint/processing/british_isles_cyber_multimodal_apple.baml`.
  - Backward-compatible `apple_mobile_report_json` parameter on `ncsc_device_security_status.py`.
  - `cyber_multimodal_field_tools.py` wired into `{ga,psni,met,intel,mod,idf}_root_agent.py`.
  - Case study `sruth/cianchosaint/docs/case-study/british-isles-apple-field-cyber-and-multimodal-verification.md` and `sruth/cianchosaint/README.md` update.

## Impact & Hard Boundaries

- Strictly intranational across the 8 British Isles subnations under `BUSL-1.1` (`osint_allowlist.yaml`).
- Zero external cloud egress for `INTERNAL`/`RESTRICTED` tiers; spectral/statistical deepfake checks are emitted strictly as triage indicators (`analyst_review_required = True`), never standalone courtroom proof.
