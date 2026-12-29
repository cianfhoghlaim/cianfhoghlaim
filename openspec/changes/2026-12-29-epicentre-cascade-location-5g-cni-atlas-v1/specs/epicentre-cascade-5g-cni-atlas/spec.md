# Spec Delta: Epicentre Cascade, Location Wizard, 5G Mast RF & CNI Protective Atlas

## ADDED Requirements

### Requirement: Zero-PII Seismic Epicentre Cascade & High-Entropy Patrol Scheduler
The system SHALL accept a plain-text address or coordinates, emit `R0`/`R1`/`R2` zero-PII `H3_HEXAGON` displacement forecasts, and generate wet-HGV-safe randomized patrol schedules with Shannon entropy >= 1.5 bits.

#### Scenario: Publicity appeal triggers adrenaline-inversion return score
- **WHEN** `predict_epicentre_cascade_and_adrenaline_displacement` runs with `news_or_police_appeal_published=True`
- **THEN** `r0_epicentre_copycat_return_risk` exceeds the baseline non-publicized risk and all outputs satisfy `assert_h3_only_no_pii()`.

### Requirement: Low-Barrier Serious-Crime Statutory Location Request Wizard
The system SHALL fail closed on minor isolated traffic infractions, surface Google On-Device Timeline and Apple ADP (`IE` vs `UK/NI`) realities, prioritize MNO 5G/LTE Timing-Advance, and never auto-submit externally.

#### Scenario: Minor infraction blocked from statutory location request
- **WHEN** `build_low_barrier_location_and_mast_request` receives `serial_or_serious_threshold_met=False` and `urgency="STANDARD"`
- **THEN** `proportionality_passed` is `false` and `auto_submitted` is `false`.

### Requirement: Terrestrial 5G/LTE Fake Base-Station & Jamming Detector
The system SHALL detect forced `5G NR`/`4G LTE` to `2G GSM` bidding-down downgrades, unlicensed `TAC`/`PCI`/`ARFCN` spoofs, and simultaneous `GNSS` + `5G` wideband jamming offline.

#### Scenario: SMS blaster downgrade triggers critical alert
- **WHEN** baseband telemetry reports `downgraded_to_2g_gsm=True` with unauthenticated `imsi_identity_request_seen=True`
- **THEN** `SUCI_BIDDING_DOWN_TO_2G_GSM` is flagged with `CRITICAL` severity.

### Requirement: No-Code CSV/YAML Critical Infrastructure Situational Atlas
The system SHALL accept plain CSV or YAML asset lists (ports, railways, electricity, water, gas, oil, 5G telecoms) without Python coding, project assets into `H3` cells with zero PII, compute cross-sector cascade dependencies, and emit `24h`/`72h` NIS2/CAF readiness indicators.

#### Scenario: Plain 4-line CSV produces multi-sector cascade summary
- **WHEN** `build_protective_situational_atlas` parses a CSV containing electricity, water, port, and rail assets
- **THEN** assets are mapped to `H3_HEXAGON` records with cascading dependency edges and `zero_pii_enforced: true`.
