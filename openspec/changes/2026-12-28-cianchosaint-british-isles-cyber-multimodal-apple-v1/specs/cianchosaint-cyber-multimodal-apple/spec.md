# CIANCHOSAINT Intranational British Isles Cyber, Multimodal & Apple Field Devices Spec

## Purpose

Extends `sruth/cianchosaint/` with strictly intranational British Isles (`IE`, `NI`, `EN`, `SC`, `WL`, `IM`, `JE`, `GG`) cyberattack prevention pipelines, offline AI-generated image/audio verification with regulated cryptographic multimodal sharing, and Apple police device MDM + nearby X.509 certificate, Bluetooth/BLE, MAC/OUI, and Wi-Fi spoofing detection.

## ADDED Requirements

### Requirement: Intranational Cyber Lessons & Hidden-Worksheet PII Leak Prevention
The system SHALL ingest allowlisted British Isles cyber-resilience incident lessons offline-first (`USE_LOCAL_SCRAPES=true`) and provide a deterministic pre-release inspector (`audit_spreadsheet_or_csv_for_hidden_pii`) that detects hidden/veryHidden `.xlsx` worksheets, comments, and sensitive personnel roster columns fail-closed before FOIA or inter-agency release.

#### Scenario: VeryHidden worksheet with personnel columns blocked before release
- **WHEN** an `.xlsx` payload containing a `state="veryHidden"` worksheet or officer roster headers is scanned by `audit_spreadsheet_or_csv_for_hidden_pii`
- **THEN** the scanner SHALL return `safe_to_release = False` with explicit blocking findings

### Requirement: Apple Police Device MDM Posture, Local Gemma 4 Edge Manifest & Nearby RF/Cert Spoofing Detection
The system SHALL evaluate iOS/iPadOS Supervised MDM posture returning schema-compatible `NCSCConfigStatus`, render valid XML `.mobileconfig` plists, emit local-only `gemma-4-e2b` / `gemma-4-e4b` Bailo v2 edge manifests, and deterministically detect weak/self-signed/mismatched X.509 certificates, Wi-Fi Evil-Twin downgrades, locally-administered/OUI-spoofed MACs, and BLE advertisement anomalies.

#### Scenario: Evil-Twin self-signed Wi-Fi AP certificate flagged
- **WHEN** a nearby AP broadcasts a protected force SSID with a self-signed or weak-key X.509 certificate or downgraded Open/PSK security
- **THEN** `analyze_peer_x509_certificate` and `detect_wifi_spoofing` SHALL flag the anomaly as `HIGH` or `CRITICAL` severity

#### Scenario: Spoofed MAC/OUI claiming fixed police hardware flagged
- **WHEN** a BLE/Wi-Fi advertisement uses a locally-administered MAC (`U/L = 1`) or unapproved OUI while claiming to be a fixed fleet Axon BWV or Cradlepoint router
- **THEN** `detect_ble_and_mac_anomalies` SHALL flag `MAC_OUI_SPOOFING` and cross-reference `RF_MINIATURE_BLE_WIFI`

### Requirement: Offline AI Image/Audio Triage & Regulated Cryptographic Multimodal Sharing
The system SHALL inspect C2PA JUMBF boxes and Apple Secure Enclave `ECDSA P-256` custody attestations, compute deterministic spectral/ELA triage indicators for images (2D-FFT + JPEG ELA) and WAV audio (STFT vocoder cutoff + digital-zero silence floor) with `analyst_review_required = True`, and share multimodal payloads via 64 KiB chunked Merkle manifests sealed inside statutory-gated `X25519`/`Ed25519`/`AES-256-GCM` Datasite envelopes.

#### Scenario: Unregulated share missing statutory gateway rejected
- **WHEN** `share_regulated_multimodal_package` is called with an empty or unrecognized statutory gateway
- **THEN** packaging SHALL fail closed with `ValueError`

#### Scenario: AI-declared C2PA manifest or neural-TTS cutoff flagged for analyst review
- **WHEN** an image carries a C2PA `trainedAlgorithmicMedia` marker or a WAV file shows a sharp high-frequency vocoder cutoff with digital-zero gaps
- **THEN** `verify_image_authenticity` / `verify_audio_authenticity` SHALL elevate `synthetic_probability_indicator` and return `analyst_review_required = True`
