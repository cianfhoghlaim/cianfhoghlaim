# CIANCHOSAINT Geospatial Road-Risk Engine

> **Licence**: `BUSL-1.1-v2-cianchosaint` (ADR-004 Option C: core/agents/RBAC/allowlists remain `BUSL-1.1-v2-cianchosaint`; pure physics/CRS-H3/quarantine helpers are scoped for optional `Apache-2.0` carve-out only after explicit Licensor sign-off).  
> **Privacy Invariant**: Strictly `entity_scope == "H3_HEXAGON"` — zero PII, zero ANPR/plate storage in Zone A tables.

## Architecture Overview

```mermaid
flowchart LR
    Feeds["open_feeds/ (6 Families)<br/>Elevation · Roads · Weather · Hydrology · Traffic · Collisions"] --> Gate["licence_gate.py<br/>geospatial_licence_registry.yaml<br/>(25 Approved · 5 Quarantined)"]
    Gate --> CRS["crs_and_h3.py<br/>EPSG:2157 / 29903 / 27700 -> H3 Res 6-10"]
    CRS --> Mask["structural_mask.py<br/>OSM Bridge/Tunnel/Canopy + DSM-DTM > 3.5m"]
    Mask --> Phys["road_physics.py<br/>DMRB CD 109 · 44t HGV 20.1x · Amber Dilemma"]
    Phys --> Score["risk_scoring.py<br/>5-Factor 15-min Expected Road-Harm Score<br/>(assert_h3_only_no_pii)"]
    Score --> Duck["ducklake_schemas.py<br/>cianfhoghlaim_road_safety_{ie,ni,eng,bi_shared}"]
    Score --> RW["bonneagar/stacks/risingwave/init.d/<br/>02_road_safety.sql (3 MVs, 15-min TUMBLE)"]
    Duck --> UI["UlsterGeospatialMap.tsx +<br/>RoadRiskHitlPanel.tsx"]
    RW --> UI
```

## Module Map

| Module | Responsibility |
| :--- | :--- |
| `dlt_sources/road_safety/geospatial_licence_registry.yaml` | Machine-readable registry of 25 approved ROI/NI/ENG/BI open feeds (with mandatory attribution strings) and 5 hard-blocked / pending NC sources (`fabdem_v1_2`, `osni_2010_lidar`, `opw_floodinfo_ie`, `tailte_mapgenie`, `epa_dtm_contours`). |
| `dlt_sources/road_safety/licence_gate.py` | Fail-closed `assert_dataset_allowed(dataset_key, url)` raising `LicenceQuarantineError` on quarantined, unknown, or disallowed hosts — even offline. |
| `dlt_sources/road_safety/crs_and_h3.py` | Native metre-CRS helpers (`IE: EPSG:2157`, `NI: EPSG:29903`, `ENG: EPSG:27700`), planar slope checks rejecting mismatched CRSs, and H3 Res 6–10 hierarchy with optional `pyproj`/`h3` fallback. |
| `dlt_sources/road_safety/road_physics.py` | SI-unit physics: slope + brake-lag stopping distance (`0.10 s` car / `0.45 s` 44t HGV air-brake lag), DMRB CD 109 adverse-camber lateral skidding speed, 44t HGV kinetic energy multiplier (`10,864 kJ` / `20.1×`), Nilsson Power Model, 3.0 s amber dilemma zone, and ROI/NI signal phasing (`ROI_DIRECT_RED_TO_GREEN` vs `UK_NI_RED_AMBER_2S`). |
| `dlt_sources/road_safety/structural_mask.py` | Dual bridge/tunnel/viaduct/canopy deck masking (OSM tags + canopy interpolation for `copernicus_glo30` + LiDAR `DSM - DTM > 3.5 m` elevated deck recovery). |
| `dlt_sources/road_safety/risk_scoring.py` | 5-factor 15-min Expected Road-Harm Score (geometric 5th-root scaling in `[0, 1]` across exposure, overrun, disruption, temporal cohort, and OSRM hospital isolation) + fail-closed `assert_h3_only_no_pii()` raising `PrivacyBoundaryError`. |
| `dlt_sources/road_safety/open_feeds/` | Offline-first (`USE_LOCAL_SCRAPES=true`) normalized connectors (`connectors.py`, `fixtures.py`) for all 6 feed families, every fetch gated through `licence_gate.assert_dataset_allowed()`. |
| `dlt_sources/road_safety/ducklake_schemas.py` | Defines `ROAD_SAFETY_NAMESPACES = ("ie", "ni", "eng", "bi_shared")` and `materialize_road_risk_duckdb()` outputting zero-PII `H3_HEXAGON` tables. |
| `schemas_src/sruth/cianchosaint/processing/road_forensics_ontology.py` | Extends `RoadForensicsObservation` with optional `h3_res9_cell`, `native_crs_epsg`, `structural_mask_applied`, `signal_phasing_mode`, and `road_harm_risk_band`. |
| `bonneagar/stacks/risingwave/init.d/02_road_safety.sql` | Idempotent `road_safety` streaming schema: `dim_sensor_h3_map`, 3 watermarked raw tables (10-min watermark), and 3 cascading MVs (`mv_h3_res9_live_conditions`, `mv_h3_res9_road_harm_score`, `mv_h3_res9_alert_spikes`). |
| `web/apps/cianfhoghlaim-nua/src/components/cianchosaint/RoadRiskHitlPanel.tsx` | Read-only / HITL-gated briefing panel showing `H3_HEXAGON` / `ZERO PII` badge, 5-factor breakdown, quarantine status, and explicit supervisor approval callback (no auto-submit). |
| `meaisinfhoghlaim/models/model_registry.py` (`qwen3.6-35b-a3b`) | Opt-in local secondary reasoner (`backend="vllm_sglang"`, `available=False`, `:8889/v1`, zero cloud egress) alongside Zone B `gemma-4-*` (`:8888`). |
| `dlt_sources/road_safety/all_island_traffic_cams_and_checkpoints.py` | Licence-gated `TII`, Garda `GoSafe`, `TrafficWatch NI`, and `NIRSP` camera/zone sites, cross-border acute trauma hospitals, and zero-PII `H3` public checkpoint-alert baselines. |
| `meaisinfhoghlaim/road_policing_forensics/` | Warrant-bounded local Gemma 4 driver phone software/distraction verifier, cross-border `H3` 15-min epoch PSI, SI wet-HGV checkpoint sightline + alert-decay optimizer, and [5 Garda–PSNI Case Studies](case-study/garda-psni-geospatial-phone-and-checkpoint-5-case-studies.md). |

## Verification

```bash
uv run --no-sync pytest \
  sruth/cianchosaint/tests/test_geospatial_licence_and_physics.py \
  sruth/cianchosaint/tests/test_structural_mask_and_risk_scoring.py \
  sruth/cianchosaint/tests/test_ducklake_and_structured_schemas.py \
  sruth/cianchosaint/tests/test_statutory_and_h3_guardrails.py -v
```
