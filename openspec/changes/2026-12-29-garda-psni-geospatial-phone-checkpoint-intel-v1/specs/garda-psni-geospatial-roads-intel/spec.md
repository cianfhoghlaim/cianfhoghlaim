# Spec Delta: Garda & PSNI Geospatial, Phone Forensics & Checkpoint Intelligence

## ADDED Requirements

### Requirement: Warrant-Bounded Offline Driver Phone Software & Distraction Verification
The system SHALL fail closed unless a statutory seizure/warrant reference and serious-offence threshold are verified, filter interaction events strictly to the warrant time window, verify app signatures offline, and prohibit cloud egress.

#### Scenario: Unwarranted roadside phone inspection is rejected
- **WHEN** `verify_seized_driver_phone_software_and_activity` is called with `statutory_authority_verified=False` or an empty warrant reference
- **THEN** a `PermissionError` is raised before inspecting any app or event data.

#### Scenario: Warranted extraction drops out-of-window events and flags jammer software
- **WHEN** `verify_seized_driver_phone_software_and_activity` runs on a serious RTC warrant with events outside `[-15m, +5m]` and an unsigned laser-jammer app
- **THEN** out-of-window events are excluded, the illegal app is flagged, and `allow_cloud_egress` is `false`.

### Requirement: Privacy-Preserving Cross-Border H3 Spatio-Temporal PSI
The system SHALL project trajectory points into `H3` cells and 15-minute UTC epochs under a statutory cross-border assistance reference, returning only matching keyed HMAC intersections.

#### Scenario: Cross-border PSI reveals only matching H3 epoch intersections
- **WHEN** Garda and PSNI trajectories share one border corridor `(h3_cell, epoch)` and diverge elsewhere
- **THEN** `compute_cross_border_h3_trajectory_psi` returns only the single shared intersection without exposing non-matching points.

### Requirement: Physics-Safe Checkpoint Sightline, Decay & Zero-PII Group Analytics
The system SHALL verify candidate checkpoint sightlines against wet 44t HGV stopping distance and solar glare, model public alert deterrence decay, and enforce `assert_h3_only_no_pii()` on traffic-cam and checkpoint-sharing telemetry.

#### Scenario: Blind-crest or wet-HGV overrun checkpoint is marked unsafe
- **WHEN** `evaluate_checkpoint_location_safety_and_decay` evaluates a candidate cell whose sightline is shorter than 1.5x wet 44t HGV stopping distance
- **THEN** `officer_sightline_safe` is `false`.

#### Scenario: PII key in checkpoint group telemetry triggers PrivacyBoundaryError
- **WHEN** `analyze_public_traffic_cam_sharing_channel` receives a record containing `plate` or `username`
- **THEN** `PrivacyBoundaryError` is raised immediately.
