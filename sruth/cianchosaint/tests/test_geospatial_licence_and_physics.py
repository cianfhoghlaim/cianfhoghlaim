"""Unit tests for Sprint 1 geospatial road-risk foundation modules:

- `licence_gate.py` + `geospatial_licence_registry.yaml`
- `crs_and_h3.py`
- `road_physics.py`
"""
from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import pytest

_ROAD_SAFETY_DIR = Path(__file__).resolve().parents[1] / "dlt_sources" / "road_safety"


def _load_pure_module(module_name: str, filename: str):
    spec = importlib.util.spec_from_file_location(module_name, _ROAD_SAFETY_DIR / filename)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


# Load the 3 pure Sprint 1 modules directly to avoid triggering the package's
# eager `citizen_intake -> media_personal -> dlt` import chain.
_crs = _load_pure_module("cianchosaint_road_crs_and_h3", "crs_and_h3.py")
_lic = _load_pure_module("cianchosaint_road_licence_gate", "licence_gate.py")
_phy = _load_pure_module("cianchosaint_road_physics", "road_physics.py")

NATIVE_METRE_CRS_EPSG = _crs.NATIVE_METRE_CRS_EPSG
PlanarPointM = _crs.PlanarPointM
build_h3_hierarchy = _crs.build_h3_hierarchy
compute_planar_slope_pct = _crs.compute_planar_slope_pct
get_native_crs_epsg = _crs.get_native_crs_epsg
wgs84_to_native_metres = _crs.wgs84_to_native_metres

QUARANTINED_NC_KEYS = _lic.QUARANTINED_NC_KEYS
LicenceQuarantineError = _lic.LicenceQuarantineError
assert_dataset_allowed = _lic.assert_dataset_allowed
list_quarantined_datasets = _lic.list_quarantined_datasets
load_licence_registry = _lic.load_licence_registry

CAR_BRAKE_LAG_S = _phy.CAR_BRAKE_LAG_S
HGV_BRAKE_LAG_S = _phy.HGV_BRAKE_LAG_S
SURFACE_FRICTION_MU = _phy.SURFACE_FRICTION_MU
compute_adverse_camber_skid_speed_kmh = _phy.compute_adverse_camber_skid_speed_kmh
compute_amber_dilemma_zone = _phy.compute_amber_dilemma_zone
compute_hgv_energy_multiplier = _phy.compute_hgv_energy_multiplier
compute_kinetic_energy_kj = _phy.compute_kinetic_energy_kj
compute_nilsson_fatal_risk_ratio = _phy.compute_nilsson_fatal_risk_ratio
compute_stopping_distance = _phy.compute_stopping_distance
mph_to_kmh = _phy.mph_to_kmh
resolve_signal_phasing_mode = _phy.resolve_signal_phasing_mode


# ---------------------------------------------------------------------------
# 1. Licence Quarantine Registry Tests
# ---------------------------------------------------------------------------


def test_registry_loads_and_quarantines_non_commercial_datasets() -> None:
    registry = load_licence_registry()
    assert len(registry) >= 20
    quarantined_keys = {rec.dataset_key for rec in list_quarantined_datasets()}
    assert QUARANTINED_NC_KEYS.issubset(quarantined_keys)
    assert "epa_dtm_contours" in quarantined_keys


@pytest.mark.parametrize(
    "dataset_key",
    ["fabdem_v1_2", "osni_2010_lidar", "opw_floodinfo_ie", "tailte_mapgenie", "epa_dtm_contours"],
)
def test_quarantined_datasets_raise_licence_quarantine_error(dataset_key: str) -> None:
    with pytest.raises(LicenceQuarantineError):
        assert_dataset_allowed(dataset_key)


def test_unknown_dataset_and_disallowed_host_fail_closed() -> None:
    with pytest.raises(LicenceQuarantineError):
        assert_dataset_allowed("nonexistent_dataset_key")

    with pytest.raises(LicenceQuarantineError):
        assert_dataset_allowed("met_eireann_open_data", "https://evil.example.com/forecast.xml")


def test_approved_datasets_return_mandatory_attribution() -> None:
    met = assert_dataset_allowed(
        "met_eireann_open_data",
        "https://openaccess.pf.api.met.ie/metno-wdb2ts/locationforecast",
    )
    assert met.licence_spdx == "CC-BY-4.0"
    assert "unaltered" in met.attribution_required.lower()

    ea = assert_dataset_allowed(
        "ea_flood_monitoring_api",
        "https://environment.data.gov.uk/flood-monitoring/id/floods",
    )
    assert ea.licence_spdx == "OGL-UK-3.0"
    assert "Environment Agency" in ea.attribution_required

    cop = assert_dataset_allowed("copernicus_glo30")
    assert "DLR" in cop.attribution_required and "Airbus" in cop.attribution_required


# ---------------------------------------------------------------------------
# 2. Native Metre-CRS & H3 Hierarchy Tests
# ---------------------------------------------------------------------------


def test_native_crs_epsg_mapping() -> None:
    assert get_native_crs_epsg("IE") == 2157
    assert get_native_crs_epsg("ROI") == 2157
    assert get_native_crs_epsg("NI") == 29903
    assert get_native_crs_epsg("UK-NIR") == 29903
    assert get_native_crs_epsg("ENG") == 27700
    assert NATIVE_METRE_CRS_EPSG == {"IE": 2157, "NI": 29903, "ENG": 27700}

    with pytest.raises(ValueError):
        get_native_crs_epsg("US-CA")


def test_planar_slope_pct_and_crs_mismatch_guard() -> None:
    p1 = PlanarPointM(easting_m=100.0, northing_m=200.0, epsg=2157, backend="local_tangent_fallback")
    p2 = PlanarPointM(easting_m=100.0, northing_m=300.0, epsg=2157, backend="local_tangent_fallback")
    assert compute_planar_slope_pct(p1, 100.0, p2, 92.0) == -8.0

    p_wrong = PlanarPointM(easting_m=100.0, northing_m=300.0, epsg=29903, backend="local_tangent_fallback")
    with pytest.raises(ValueError, match="mismatched CRSs"):
        compute_planar_slope_pct(p1, 100.0, p_wrong, 92.0)


def test_wgs84_to_native_metres_and_h3_hierarchy() -> None:
    # A21 Bangor Road / Conlig, Co. Down (NI)
    pt_start = wgs84_to_native_metres(54.6140, -5.6800, 29903)
    pt_north = wgs84_to_native_metres(54.6150, -5.6800, 29903)
    dist_m = math.hypot(pt_north.easting_m - pt_start.easting_m, pt_north.northing_m - pt_start.northing_m)
    assert 105.0 <= dist_m <= 118.0

    hier = build_h3_hierarchy(54.6140, -5.6800)
    assert hier.backend in {"h3", "fallback_grid"}
    assert len({hier.h3_res6, hier.h3_res7, hier.h3_res8, hier.h3_res9, hier.h3_res10}) == 5
    d = hier.as_dict()
    assert d["spatial_index_backend"] == hier.backend


# ---------------------------------------------------------------------------
# 3. Road Physics Engine Tests
# ---------------------------------------------------------------------------


def test_stopping_distance_car_and_44t_hgv() -> None:
    # Dry flat 100 km/h, alert driver (1.5 s reaction + 0.10 s hydraulic lag) ~ 96.9 m
    dry = compute_stopping_distance(100.0, grade_pct=0.0, mu_surface=SURFACE_FRICTION_MU["dry_asphalt"], reaction_time_s=1.5)
    assert dry.brake_lag_s == CAR_BRAKE_LAG_S
    assert dry.total_stopping_m == pytest.approx(96.9, abs=1.0)

    # Wet -8% downhill 100 km/h, impaired 2.2 s reaction ~ 183.5 m
    wet_down = compute_stopping_distance(100.0, grade_pct=-8.0, mu_surface=SURFACE_FRICTION_MU["wet_rainfall"], reaction_time_s=2.2)
    assert wet_down.total_stopping_m == pytest.approx(183.5, abs=3.0)

    # Black ice -4% downhill 80 km/h, alert driver ~ 350.5 m
    ice = compute_stopping_distance(80.0, grade_pct=-4.0, mu_surface=SURFACE_FRICTION_MU["black_ice"], reaction_time_s=1.5)
    assert ice.total_stopping_m == pytest.approx(350.5, abs=5.0)

    # 44t HGV wet -6% / -8% downhill 80 km/h (0.45 s air-brake lag, 0.72x friction)
    hgv_6 = compute_stopping_distance(80.0, grade_pct=-6.0, mu_surface=SURFACE_FRICTION_MU["wet_rainfall"], reaction_time_s=1.5, is_hgv=True)
    hgv_8 = compute_stopping_distance(80.0, grade_pct=-8.0, mu_surface=SURFACE_FRICTION_MU["wet_rainfall"], reaction_time_s=1.5, is_hgv=True)
    assert hgv_6.brake_lag_s == HGV_BRAKE_LAG_S
    assert hgv_6.total_stopping_m == pytest.approx(150.6, abs=5.0)
    assert hgv_8.total_stopping_m == pytest.approx(160.7, abs=5.0)
    assert hgv_8.total_stopping_m > hgv_6.total_stopping_m


def test_adverse_camber_skidding_speed_dmrb_cd109() -> None:
    # Wet 150 m radius with -2.5% adverse camber ~ 61.0 km/h; 100 m ~ 49.8 km/h
    v150 = compute_adverse_camber_skid_speed_kmh(150.0, superelevation=-0.025, side_friction_f=0.22)
    v100 = compute_adverse_camber_skid_speed_kmh(100.0, superelevation=-0.025, side_friction_f=0.22)
    assert v150 == pytest.approx(61.0, abs=0.5)
    assert v100 == pytest.approx(49.8, abs=0.5)


def test_44t_hgv_kinetic_energy_and_multiplier() -> None:
    hgv_kj = compute_kinetic_energy_kj(44_000.0, 80.0)
    car_kj = compute_kinetic_energy_kj(1_400.0, 100.0)
    mult = compute_hgv_energy_multiplier(80.0, 100.0)
    assert hgv_kj == pytest.approx(10_864.2, abs=1.0)
    assert car_kj == pytest.approx(540.1, abs=1.0)
    assert mult == pytest.approx(20.1, abs=0.1)


def test_amber_dilemma_zone_nilsson_and_phasing() -> None:
    # 50% speed surge -> 1.5^4 = 5.0625x fatal risk
    assert compute_nilsson_fatal_risk_ratio(45.0, 30.0) == pytest.approx(5.0625, abs=1e-4)

    # Wet 2.2 s reaction, 3.0 s amber phase across 30 / 50 / 60 mph
    d30 = compute_amber_dilemma_zone(mph_to_kmh(30.0), jurisdiction="NI")
    d50 = compute_amber_dilemma_zone(mph_to_kmh(50.0), jurisdiction="NI")
    d60 = compute_amber_dilemma_zone(mph_to_kmh(60.0), jurisdiction="IE")

    assert d30.dilemma_zone_width_m > 0.0
    assert d50.dilemma_zone_width_m > d30.dilemma_zone_width_m
    assert d60.dilemma_zone_width_m > d50.dilemma_zone_width_m
    assert d30.red_red_clearance_s == 2.0
    assert d50.red_red_clearance_s == 3.0
    assert d60.red_red_clearance_s == 3.0

    assert resolve_signal_phasing_mode("NI") == "UK_NI_RED_AMBER_2S"
    assert resolve_signal_phasing_mode("ENG") == "UK_NI_RED_AMBER_2S"
    assert resolve_signal_phasing_mode("IE") == "ROI_DIRECT_RED_TO_GREEN"
    assert d30.signal_phasing_mode == "UK_NI_RED_AMBER_2S"
    assert d60.signal_phasing_mode == "ROI_DIRECT_RED_TO_GREEN"
