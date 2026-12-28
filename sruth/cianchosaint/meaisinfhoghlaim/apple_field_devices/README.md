# `meaisinfhoghlaim/apple_field_devices/` — Apple Police Field Devices & Nearby RF/Cert Defense

Closes the iOS/iPadOS MDM gap noted in `docs/source-catalogue/16-uk-ncsc-device-security.md`:

- **`mdm_and_edge_llm.py`**: NCSC-aligned Supervised MDM posture evaluator (schema-compatible `NCSCConfigStatus`), stdlib `plistlib` `.mobileconfig` generator, and GCHQ Bailo v2 edge-LLM manifest (`gemma-4-e2b` iPhone / `gemma-4-e4b` iPad, local-only zero cloud egress).
- **`nearby_cert_rf_analyzer.py`**: Offline X.509/802.1X certificate validator, Wi-Fi Evil-Twin downgrade detector, and Bluetooth/BLE + MAC/OUI spoofing analyzer grounded in real British Isles police fleets (Apple iPhone/iPad, Samsung Knox, Axon BWV, Motorola TETRA, Cradlepoint ESN routers, and ESP32/Flipper spoofing rigs).
