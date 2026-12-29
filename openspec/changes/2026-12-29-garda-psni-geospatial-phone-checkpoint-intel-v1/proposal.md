# Change: All-Island Geospatial Intelligence, Warrant-Bounded Local Phone/GPS Forensics & Traffic-Cam / Checkpoint Group Analytics for An Garda Síochána & PSNI

> **Change ID:** `2026-12-29-garda-psni-geospatial-phone-checkpoint-intel-v1`  
> **Scope:** `sruth/cianchosaint/` (BUSL-1.1 v2 British-Isles public-sector OSINT & air-gapped sovereign intranet)  
> **Status:** In Progress

## Why

An Garda Síochána (`IE`) and the Police Service of Northern Ireland (`NI`) coordinate cross-border roads policing under the **2025–2027 Cross-Border Policing Strategy** and **March 2026 Cork UK–Ireland Summit** framework across ~140 border crossings (`N1/A1`, `N13/A2`, `N2/A5`, `N12/A3`). Frontline and forensic roads-policing units face five concrete gaps:

1. **Warrant-bounded driver phone software & distraction verification:** Differentiating lawful signed navigation apps (`Waze`, `Apple Maps`, `Google Maps`) and passive Bluetooth/CarPlay use from illegal active laser/radar jammer controller apps, GPS-spoofing packages, sideloaded software, and active handheld screen/touch interaction — strictly post-warrant/post-seizure on local Sovereign Gemma 4 (`[-15m, +5m]` collateral-intrusion window).
2. **Privacy-preserving cross-border trajectory correlation:** Matching lawfully extracted GPS breadcrumbs or public convoy posts across ROI/NI border corridors without dumping bulk full-day GPS logs across jurisdictions.
3. **Static checkpoint deterrence decay & officer sightline hazards:** Regional WhatsApp/Telegram/Facebook checkpoint-watch broadcasts erode static MIT checkpoint deterrence within minutes and divert impaired drivers onto narrow rural boreens, while officers need SI wet-HGV stopping-distance + solar-glare sightline checks before establishing a checkpoint.
4. **Distinguishing official traffic-camera open data (`TII`, `TrafficWatch NI`, Garda `GoSafe`, `NIRSP`) from checkpoint-evasion channels:** Ingesting official feeds and zero-PII `H3_HEXAGON` public alert telemetry while screening shared snapshots for recycled/synthetic lures.
5. **Predictive 15-minute cross-border road-harm & golden-hour trauma routing:** Combining speed-transition `PCHIP` risk curves, weather warnings, and cross-border acute hospital travel times (`Altnagelvin` ↔ `Letterkenny`, `Daisy Hill` ↔ `Drogheda`).

## What Changes

- Update `geospatial_licence_registry.yaml` and `osint_allowlist.yaml` with `garda_gosafe_safety_cameras`, `nirsp_safety_cameras_ni`, `tii_open_data`, and `trafficwatch_ni` URLs.
- Add `sruth/cianchosaint/dlt_sources/road_safety/all_island_traffic_cams_and_checkpoints.py`.
- Add `sruth/cianchosaint/meaisinfhoghlaim/road_policing_forensics/` (`driver_phone_and_trajectory_forensics.py`, `checkpoint_and_camera_group_analytics.py`).
- Expose HITL/clearance-gated tools in `intranet_investigator_tools.py` and wire into `ga_root_agent.py` and `psni_root_agent.py`.
- Author `sruth/cianchosaint/docs/case-study/garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md` and cross-link from `ROAD-RISK-ENGINE.md` and `sruth/cianchosaint/README.md`.

## Impact

- Fail-closed statutory warrant gate on all driver-phone forensics (`allow_cloud_egress: False`).
- Fail-closed `assert_h3_only_no_pii()` on all Zone-A checkpoint, traffic-camera, and predictive H3 tables.
- Zero cross-`sruth` Python imports.
