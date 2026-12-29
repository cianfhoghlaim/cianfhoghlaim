# An Garda Síochána (ROI) & PSNI (NI): 5 Geospatial, Cryptographic & Local-Model Roads-Policing Case Studies

> **Statutory & Privacy Ceiling (`BUSL-1.1 v2`)**:
> - **Driver Mobile Phones & Trajectories (Case Studies 1 & 2)**: Fail closed (`PermissionError`) absent a verified statutory warrant/seizure reference (`PACE (NI) Order 1989 Art. 20–22` + `PCSC Act 2022` in NI; `CJ(MP)A 1997 s.10` / `CJA 2011 s.15` / `Landeck` in ROI) or a cross-border `TCA Part III` / `CJ(MA)A 2008` judicial assistance instrument. Execute 100% locally on Sovereign **Gemma 4** (`allow_cloud_egress: False`).
> - **Checkpoint Safety, Traffic Cameras & Public Alert Channels (Case Studies 3–5)**: Enforce `entity_scope == "H3_HEXAGON"` via `assert_h3_only_no_pii()` — zero VRMs, zero usernames, and zero personal identifiers enter the planning or public-OSINT layers.

---

## Verified All-Island Official Traffic & Safety-Camera Sources

| Source | Jurisdiction | Dataset Key (`licence_gate.py`) | Official Domain | Operational Role |
| :--- | :--- | :--- | :--- | :--- |
| **An Garda Síochána `GoSafe` Zones** | `IE` | `garda_gosafe_safety_cameras` | `garda.ie` | ~1,500+ published collision-prone speed deterrence zones |
| **Transport Infrastructure Ireland (`TII`)** | `IE` | `tii_open_data` | `data.tii.ie` | Open traffic counts, RWIS weather sensors, HCL & arterial CCTV metadata |
| **Road Safety Authority (`RSA`)** | `IE` | `rsa_ie_collision_stats` | `rsa.ie` | All-island corridor fatality & speed-compliance baselines |
| **DfI `TrafficWatch NI`** | `NI` | `trafficwatch_ni` | `trafficwatchni.com` | Live arterial/border traffic cameras, roadworks & winter salting |
| **PSNI / `NIRSP` Safety Cameras** | `NI` | `nirsp_safety_cameras_ni` | `psni.police.uk` / `nidirect.gov.uk` | Fixed, red-light, average-speed (`A1`/`A2`) & mobile safety camera sites |

---

## Architecture: Converging Geospatial Physics, Cryptographic PSI & Local Gemma 4

```mermaid
flowchart LR
    subgraph Official["Allowlisted Open Feeds (Zero-PII H3)"]
        TII["TII CCTV/RWIS + Garda GoSafe (EPSG:2157)"]
        TWNI["TrafficWatch NI + NIRSP (EPSG:29903)"]
        PubAlerts["NPCC Level-1 Public Alert H3 Telemetry"]
    end

    subgraph Physics["Geospatial & Mathematical Core"]
        Sight["Wet 44t HGV Stopping + Solar Glare Check"]
        Decay["Alert Decay Half-Life + Boreen Bypass Risk"]
        Trauma["PCHIP Speed-Drop + Cross-Border Trauma Routing"]
    end

    subgraph Warranted["Warrant-Gated High-Side (Local Gemma 4, Zero Egress)"]
        Phone["Offline App Signature & [-15m, +5m] Distraction Filter"]
        PSI["Keyed HMAC-SHA256 (H3, 15m Epoch) Datasite PSI"]
    end

    TII --> Sight
    TWNI --> Sight
    PubAlerts --> Decay --> Trauma
    Phone --> PSI
```

---

## Case Study 1 — Warrant-Bounded Local Driver Phone Software & Active-vs-Passive Distraction Verification (`Garda FCI` & `PSNI CIU`)

After a serious injury collision on the N13 Bridgend–Derry border approach, investigators examine an imaged handset under a District Court warrant (*CJ(MP)A 1997 s.10*). The verifier confirms signed `Waze` is lawful, flags an unsigned `com. clone.laser_jammer_pro` package, drops personal events outside `[-15m, +5m]`, and distinguishes active handheld typing (`-18s`) from passive CarPlay navigation.

```python
from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
    verify_seized_driver_phone_software_and_activity,
)

res = verify_seized_driver_phone_software_and_activity(
    case_ref="GA-RTC-2026-411",
    jurisdiction="IE",
    warrant_or_seizure_ref="DC-LETTERKENNY-2026-1092",
    statutory_authority_verified=True,
    offence_threshold="FATAL_OR_SERIOUS_INJURY_RTC",
    incident_timestamp_utc="2026-12-20T21:30:00Z",
    installed_packages=[
        {"bundle_id": "com.waze.iphone", "code_signature_valid": True},
        {"bundle_id": "com.clone.laser_jammer_pro", "code_signature_valid": False},
    ],
    system_events=[
        {"timestamp_utc": "2026-12-20T18:00:00Z", "bundle_id": "com.apple.Health", "event_kind": "background_sync"},
        {"timestamp_utc": "2026-12-20T21:25:00Z", "bundle_id": "com.waze.iphone", "event_kind": "carplay_projected_nav"},
        {"timestamp_utc": "2026-12-20T21:29:42Z", "bundle_id": "org.chat.app", "event_kind": "message_compose_send"},
    ],
)
assert res["allow_cloud_egress"] is False
assert res["redacted_out_of_window_events"] == 1
assert res["distraction_assessment"] == "ACTIVE_HANDHELD_USE_IN_COLLISION_WINDOW"
assert len(res["flagged_unlawful_or_unsigned_software"]) == 1
```

---

## Case Study 2 — Intra-Agency Cryptographic Cross-Border Trajectory Intersection (`Garda` ↔ `PSNI` Datasite H3 PSI)

Under a *UK–EU TCA Part III* / *CJ(MA)A 2008* assistance request investigating an organised cross-border dangerous-driving convoy between Louth (`N1`) and Armagh/Down (`A1` Moyry Pass), Gardaí and PSNI intersect quantized `(H3_Res8, 15m_UTC_epoch)` HMAC-SHA256 tokens without disclosing non-matching waypoints.

```python
import secrets
from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
    compute_cross_border_h3_trajectory_psi,
)

psi = compute_cross_border_h3_trajectory_psi(
    cooperation_instrument_ref="TCA-P3-IE-NI-2026-088",
    session_shared_key=secrets.token_bytes(32),
    garda_points=[
        {"lat": 54.0050, "lon": -6.4020, "timestamp_utc": "2026-12-21T22:10:00Z"},
        {"lat": 54.1422, "lon": -6.3455, "timestamp_utc": "2026-12-21T22:34:00Z"},
    ],
    psni_points=[
        {"lat": 54.1422, "lon": -6.3455, "timestamp_utc": "2026-12-21T22:41:00Z"},
        {"lat": 54.5973, "lon": -5.9301, "timestamp_utc": "2026-12-21T23:25:00Z"},
    ],
)
assert psi["matched_intersection_count"] == 1
assert psi["unmatched_points_disclosed"] == 0
assert psi["psi_token_entropy_verified"] is True
```

---

## Case Study 3 — Checkpoint Deterrence Decay, Wet 44t HGV Sightline Check & Secondary-Boreen Bypass Prevention (`MIT` & `Operation Lifesaver`)

Before setting up a nocturnal wet-weather MIT checkpoint on a `100 km/h` (`-3%` downhill) border approach, supervisors check physical wet 44t HGV stopping sightlines (`1.5×` safety margin), social-media leak half-life, and rural boreen diversion risk.

```python
from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
    evaluate_checkpoint_location_safety_and_decay,
)

chk = evaluate_checkpoint_location_safety_and_decay(
    lat=55.0418,
    lon=-7.3865,
    jurisdiction="IE",
    timestamp_utc="2026-12-22T22:15:00Z",
    approach_speed_kmh=100.0,
    available_sightline_m=360.0,
    grade_pct=-3.0,
    unmonitored_secondary_bypass_count=4,
)
assert chk["officer_sightline_safe"] is True
assert chk["deterrence_half_life_min"] > 0
assert chk["recommended_rolling_checkpoint_dwell_min"] <= 45
```

---

## Case Study 4 — Analysing Official Traffic Cams (`TII` & `TrafficWatch NI`) vs Public Checkpoint-Sharing Channels

Aggregates overt NPCC Level-1 public checkpoint broadcasts strictly at `H3_HEXAGON` granularity (`assert_h3_only_no_pii()`), screens shared camera screenshots via C2PA/2D-FFT synthetic triage, and stratifies Stage-1 group structure via `CS4423` spectral rings only when an indictable street-racing/endangerment nexus exists.

```python
from sruth.cianchosaint.dlt_sources.road_safety.all_island_traffic_cams_and_checkpoints import (
    public_checkpoint_alert_h3_telemetry_resource,
)
from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
    analyze_public_traffic_cam_sharing_channel,
)

rows = list(public_checkpoint_alert_h3_telemetry_resource(use_local_scrapes=True))
group_intel = analyze_public_traffic_cam_sharing_channel(
    h3_alert_records=rows,
    serious_indictable_offence_nexus=True,
    stage1_structural_members=[
        {"uid": "1001", "role": "admin", "cross_group_count": 3},
        {"uid": "1002", "role": "member", "cross_group_count": 0},
    ],
    stage1_structural_edges=[{"source_uid": "1001", "target_uid": "1002"}],
)
assert group_intel["entity_scope"] == "H3_HEXAGON"
assert group_intel["stage2_topology_rings"]["inner_ring_count"] == 1
assert group_intel["stage2_topology_rings"]["outer_ring_excluded_count"] == 1
```

---

## Case Study 5 — Predictive Cross-Border Road-Harm Prevention & All-Island Golden-Hour Trauma Routing

Evaluates a `100 -> 60 km/h` border speed-transition corridor in East Donegal (`55.01, -7.36`), combining `MA378` monotone `PCHIP` overrun risk with all-island hospital travel time — automatically identifying that **Altnagelvin Hospital (Derry, NI)** is faster than **Letterkenny University Hospital (Donegal, IE)** for cross-border golden-hour trauma care.

```python
from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
    predict_cross_border_corridor_prevention_plan,
)

plan = predict_cross_border_corridor_prevention_plan(
    lat=55.0100,
    lon=-7.3600,
    jurisdiction="IE",
    timestamp_utc="2026-12-23T18:30:00Z",
    upstream_speed_kmh=100.0,
    downstream_speed_kmh=60.0,
)
assert plan["zero_pii_enforced"] is True
assert plan["fastest_trauma_hospital"]["hospital_id"] == "ni_altnagelvin_derry"
assert plan["fastest_trauma_hospital"]["cross_border_transfer"] is True
```
