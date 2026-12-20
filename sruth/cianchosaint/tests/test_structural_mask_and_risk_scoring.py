"""Unit tests for Sprint 2 geospatial road-risk modules:

- `structural_mask.py` (OSM bridge/tunnel/*_link + canopy GLO-30 + LiDAR DSM-DTM > 3.5m)
- `risk_scoring.py` (5-factor 15-min Expected Road-Harm Score + H3-only PII guard)
- `open_feeds/` (all 6 offline-first connectors + fail-closed NC quarantine)
"""
from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

_ROAD_SAFETY_DIR = Path(__file__).resolve().parents[1] / "dlt_sources" / "road_safety"


def _load_pure_module(module_name: str, filepath: Path):
    spec = importlib.util.spec_from_file_location(module_name, filepath)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


def _load_open_feeds_pkg():
    pkg_name = "cianchosaint_road_open_feeds"
    pkg_dir = _ROAD_SAFETY_DIR / "open_feeds"
    pkg = types.ModuleType(pkg_name)
    pkg.__path__ = [str(pkg_dir)]
    sys.modules[pkg_name] = pkg
    _load_pure_module(f"{pkg_name}.fixtures", pkg_dir / "fixtures.py")
    _load_pure_module(f"{pkg_name}.connectors", pkg_dir / "connectors.py")
    return _load_pure_module(pkg_name, pkg_dir / "__init__.py")


_lic = _load_pure_module("cianchosaint_road_licence_gate", _ROAD_SAFETY_DIR / "licence_gate.py")
_mask = _load_pure_module("cianchosaint_road_structural_mask", _ROAD_SAFETY_DIR / "structural_mask.py")
_risk = _load_pure_module("cianchosaint_road_risk_scoring", _ROAD_SAFETY_DIR / "risk_scoring.py")
_feeds = _load_open_feeds_pkg()


# ---------------------------------------------------------------------------
# 1. Dual Structural Masking Tests
# ---------------------------------------------------------------------------


def test_osm_bridge_mask_eliminates_phantom_abutment_grade() -> None:
    nodes = [
        _mask.RoadProfileNode(distance_m=0.0, dtm_elev_m=50.0),
        _mask.RoadProfileNode(distance_m=50.0, dtm_elev_m=30.0, osm_tags={"bridge": "yes"}),
        _mask.RoadProfileNode(distance_m=100.0, dtm_elev_m=28.0, osm_tags={"bridge": "yes"}),
        _mask.RoadProfileNode(distance_m=150.0, dtm_elev_m=50.0),
    ]
    res = _mask.apply_dual_structural_mask(nodes, dem_source_key="os_terrain_50_asc")
    assert res.osm_interpolated_count == 2
    assert res.deck_recovered_count == 0
    assert res.max_abs_raw_grade_pct == pytest.approx(44.0, abs=0.1)
    assert res.max_abs_masked_grade_pct == pytest.approx(0.0, abs=1e-4)
    assert res.samples[1].elevation_mask_method == "osm_structure_interpolated"


def test_slip_road_link_and_glo30_canopy_interpolation() -> None:
    assert _mask.is_osm_structure_masked({"highway": "motorway_link"}) is True
    assert _mask.is_osm_structure_masked({"tunnel": "yes"}) is True
    assert _mask.is_osm_structure_masked({"highway": "primary"}) is False

    nodes = [
        _mask.RoadProfileNode(distance_m=0.0, dtm_elev_m=40.0),
        _mask.RoadProfileNode(distance_m=100.0, dtm_elev_m=62.0, in_woodland_canopy=True),
        _mask.RoadProfileNode(distance_m=200.0, dtm_elev_m=44.0),
    ]
    res = _mask.apply_dual_structural_mask(nodes, dem_source_key="copernicus_glo30")
    assert res.canopy_interpolated_count == 1
    assert res.samples[1].masked_elev_m == pytest.approx(42.0, abs=1e-3)
    assert res.samples[1].elevation_mask_method == "canopy_interpolated"

    # Non-GLO30 bare-earth DTM ignores woodland canopy flag
    res_dtm = _mask.apply_dual_structural_mask(nodes, dem_source_key="gsi_lidar_1m")
    assert res_dtm.canopy_interpolated_count == 0


def test_lidar_dsm_minus_dtm_deck_recovery() -> None:
    nodes = [
        _mask.RoadProfileNode(distance_m=0.0, dtm_elev_m=20.0, dsm_elev_m=20.2),
        _mask.RoadProfileNode(
            distance_m=50.0,
            dtm_elev_m=10.0,
            dsm_elev_m=20.5,  # DSM - DTM = 10.5 m > 3.5 m
            osm_tags={"bridge": "yes"},
        ),
        _mask.RoadProfileNode(distance_m=100.0, dtm_elev_m=21.0, dsm_elev_m=21.1),
    ]
    res = _mask.apply_dual_structural_mask(nodes, dem_source_key="gsi_lidar_1m")
    assert res.deck_recovered_count == 1
    assert res.osm_interpolated_count == 0
    assert res.samples[1].masked_elev_m == pytest.approx(20.5, abs=1e-3)
    assert res.samples[1].elevation_mask_method == "lidar_dsm_deck_recovered"


# ---------------------------------------------------------------------------
# 2. 5-Factor Risk Scoring & H3-Only PII Guard Tests
# ---------------------------------------------------------------------------


def test_five_factor_road_harm_score_and_missing_graceful_degradation() -> None:
    high_risk = _risk.compute_expected_road_harm_score(
        _risk.RoadHarmFactorInputs(
            h3_res9="89195da4c03ffff",
            valid_ts="2026-12-20T20:00:00Z",
            jurisdiction="NI",
            exposure_hgv_ke_norm=0.85,
            kinematic_overrun_norm=0.90,
            disruption_norm=0.75,
            temporal_cohort_norm=0.80,
            hospital_travel_minutes=30.0,
        )
    )
    assert high_risk.entity_scope == "H3_HEXAGON"
    assert high_risk.missing_factors == ()
    assert high_risk.risk_band == "CRITICAL"
    assert high_risk.expected_road_harm_score >= 0.65

    partial = _risk.compute_expected_road_harm_score(
        _risk.RoadHarmFactorInputs(
            h3_res9="89195da4c03ffff",
            valid_ts="2026-12-20T20:00:00Z",
            jurisdiction="IE",
            exposure_hgv_ke_norm=0.5,
        )
    )
    assert set(partial.missing_factors) == {
        "kinematic_overrun_norm",
        "disruption_norm",
        "temporal_cohort_norm",
        "hospital_isolation",
    }
    assert 0.0 < partial.expected_road_harm_score < high_risk.expected_road_harm_score


def test_osrm_hospital_travel_fallback() -> None:
    mins = _risk.estimate_hospital_travel_minutes_fallback(54.6140, -5.6800, 54.5850, -5.9430)
    assert 15.0 <= mins <= 40.0


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"entity_scope": "INDIVIDUAL_DRIVER"},
        {"entity_scope": "H3_HEXAGON", "plate_text_normalized": "AAZ1234"},
        {"entity_scope": "H3_HEXAGON", "driver_name": "Redacted"},
        {"entity_scope": "H3_HEXAGON", "anpr": "hit"},
    ],
)
def test_risk_scoring_rejects_non_h3_scope_and_pii_keys(bad_payload: dict) -> None:
    with pytest.raises(_risk.PrivacyBoundaryError):
        _risk.compute_expected_road_harm_score(
            _risk.RoadHarmFactorInputs(
                h3_res9="89195da4c03ffff",
                valid_ts="2026-12-20T20:00:00Z",
                jurisdiction="NI",
                exposure_hgv_ke_norm=0.5,
            ),
            raw_payload=bad_payload,
        )


# ---------------------------------------------------------------------------
# 3. Offline Open-Feed Connectors & Licence Quarantine Tests
# ---------------------------------------------------------------------------


def test_all_six_open_feed_families_load_offline_with_attributions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("USE_LOCAL_SCRAPES", "true")
    batches = [
        _feeds.fetch_elevation_lidar(),
        _feeds.fetch_roads_landuse(),
        _feeds.fetch_weather_radar(),
        _feeds.fetch_hydrology(),
        _feeds.fetch_traffic_disruption(),
        _feeds.fetch_collisions_demographics(),
    ]
    assert [b.family for b in batches] == list(_feeds.ALL_FEED_FAMILIES)
    for batch in batches:
        assert batch.mode == "offline_fixture"
        assert len(batch.rows) >= 1
        assert all(row["attribution_required"] for row in batch.rows)


@pytest.mark.parametrize(
    ("fn_name", "bad_key"),
    [
        ("fetch_elevation_lidar", "fabdem_v1_2"),
        ("fetch_elevation_lidar", "osni_2010_lidar"),
        ("fetch_roads_landuse", "tailte_mapgenie"),
        ("fetch_hydrology", "opw_floodinfo_ie"),
    ],
)
def test_open_feeds_block_quarantined_nc_datasets_even_offline(
    fn_name: str,
    bad_key: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("USE_LOCAL_SCRAPES", "true")
    fn = getattr(_feeds, fn_name)
    with pytest.raises(_lic.LicenceQuarantineError):
        fn(dataset_keys=(bad_key,))
