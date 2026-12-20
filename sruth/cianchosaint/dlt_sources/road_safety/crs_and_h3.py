"""Native metre-CRS helpers (EPSG:2157 / EPSG:29903 / EPSG:27700) & H3 Res 6-10 wrapper.

Enforces the blueprint invariant: compute planar derivatives (longitudinal slope %,
horizontal curve radius) in each nation's native transverse Mercator metre CRS
BEFORE projecting derived link centroids into EPSG:4326 and Uber H3 cells.

Uses optional `pyproj` and `h3` packages when installed; otherwise falls back cleanly
to deterministic pure-Python spherical/local-tangent metre math and a clearly tagged
fallback spatial cell key (`backend="fallback_grid"`).

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Literal

JurisdictionCode = Literal["IE", "NI", "ENG"]

NATIVE_METRE_CRS_EPSG: dict[JurisdictionCode, int] = {
    "IE": 2157,   # IRENET95 / Irish Transverse Mercator (ITM)
    "NI": 29903,  # TM75 / Irish Grid
    "ENG": 27700, # OSGB36 / British National Grid
}

H3_TARGET_RESOLUTIONS: tuple[int, ...] = (6, 7, 8, 9, 10)

# Approximate edge lengths (metres) for H3 resolutions 6-10 (used for fallback grid sizing)
_H3_APPROX_EDGE_M: dict[int, float] = {
    6: 3729.0,
    7: 1406.0,
    8: 531.0,
    9: 201.0,
    10: 76.0,
}

# Reference origins (lat, lon) for deterministic local-tangent metre fallback when pyproj is absent
_LOCAL_ORIGINS_DEG: dict[int, tuple[float, float]] = {
    2157: (53.5, -8.0),   # ITM central meridian
    29903: (53.5, -8.0),  # Irish Grid central meridian
    27700: (49.0, -2.0),  # OSGB36 true origin
}

_EARTH_RADIUS_M = 6_371_008.8


def _try_import_h3() -> Any | None:
    try:
        import h3  # type: ignore[import-not-found]

        return h3
    except ImportError:
        return None


def _try_import_pyproj() -> Any | None:
    try:
        import pyproj  # type: ignore[import-not-found]

        return pyproj
    except ImportError:
        return None


@dataclass(frozen=True)
class PlanarPointM:
    easting_m: float
    northing_m: float
    epsg: int
    backend: Literal["pyproj", "local_tangent_fallback"]


@dataclass(frozen=True)
class H3CellHierarchy:
    lat: float
    lon: float
    h3_res6: str
    h3_res7: str
    h3_res8: str
    h3_res9: str
    h3_res10: str
    backend: Literal["h3", "fallback_grid"]

    def as_dict(self) -> dict[str, Any]:
        return {
            "h3_res6": self.h3_res6,
            "h3_res7": self.h3_res7,
            "h3_res8": self.h3_res8,
            "h3_res9": self.h3_res9,
            "h3_res10": self.h3_res10,
            "spatial_index_backend": self.backend,
        }


def get_native_crs_epsg(jurisdiction: str) -> int:
    """Return the native transverse Mercator metre CRS EPSG code for IE, NI, or ENG."""
    norm = jurisdiction.strip().upper()
    if norm in {"ROI", "IRELAND"}:
        norm = "IE"
    elif norm in {"UK-NIR", "NIR", "NORTHERN_IRELAND"}:
        norm = "NI"
    elif norm in {"UK-ENG", "UK-ENG-LON", "ENGLAND", "GB"}:
        norm = "ENG"
    if norm not in NATIVE_METRE_CRS_EPSG:
        raise ValueError(
            f"Unsupported jurisdiction '{jurisdiction}'. Expected one of IE, NI, ENG."
        )
    return NATIVE_METRE_CRS_EPSG[norm]  # type: ignore[index]


def wgs84_to_native_metres(lat: float, lon: float, epsg: int) -> PlanarPointM:
    """Project WGS84 (`lat`, `lon`) into native metre coordinates (`epsg`).

    Uses `pyproj.Transformer` when available; otherwise uses an equirectangular
    local-tangent projection centred on the CRS meridian (suitable for short-link
    relative slope/distance calculations and offline unit tests).
    """
    if epsg not in _LOCAL_ORIGINS_DEG:
        raise ValueError(f"Unsupported native EPSG code: {epsg}. Expected 2157, 29903, or 27700.")

    pyproj = _try_import_pyproj()
    if pyproj is not None:
        transformer = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
        easting, northing = transformer.transform(lon, lat)
        return PlanarPointM(
            easting_m=float(easting),
            northing_m=float(northing),
            epsg=epsg,
            backend="pyproj",
        )

    origin_lat, origin_lon = _LOCAL_ORIGINS_DEG[epsg]
    lat_rad = math.radians(origin_lat)
    northing_m = math.radians(lat - origin_lat) * _EARTH_RADIUS_M
    easting_m = math.radians(lon - origin_lon) * _EARTH_RADIUS_M * math.cos(lat_rad)
    return PlanarPointM(
        easting_m=round(easting_m, 3),
        northing_m=round(northing_m, 3),
        epsg=epsg,
        backend="local_tangent_fallback",
    )


def compute_planar_slope_pct(
    p1: PlanarPointM,
    elev1_m: float,
    p2: PlanarPointM,
    elev2_m: float,
) -> float:
    """Compute longitudinal road grade (%) between two native-CRS planar points.

    Negative values indicate downhill travel from `p1` to `p2`.
    """
    if p1.epsg != p2.epsg:
        raise ValueError(f"Cannot compute planar slope across mismatched CRSs: {p1.epsg} vs {p2.epsg}")
    dx = p2.easting_m - p1.easting_m
    dy = p2.northing_m - p1.northing_m
    run_m = math.hypot(dx, dy)
    if run_m <= 0.0:
        raise ValueError("Horizontal run between planar points must be > 0 m.")
    rise_m = elev2_m - elev1_m
    return round((rise_m / run_m) * 100.0, 4)


def _fallback_cell_id(lat: float, lon: float, resolution: int) -> str:
    """Deterministic degree-quantized cell key when optional `h3` package is unavailable."""
    edge_m = _H3_APPROX_EDGE_M[resolution]
    deg_lat_step = edge_m / 111_320.0
    cos_lat = max(0.2, math.cos(math.radians(lat)))
    deg_lon_step = edge_m / (111_320.0 * cos_lat)
    row = math.floor(lat / deg_lat_step)
    col = math.floor(lon / deg_lon_step)
    return f"fb_r{resolution}_{row}_{col}"


def latlon_to_h3_cell(lat: float, lon: float, resolution: int = 9) -> tuple[str, Literal["h3", "fallback_grid"]]:
    """Convert WGS84 `(lat, lon)` into an H3 cell string (supports `h3` v3 & v4 APIs)."""
    if resolution not in H3_TARGET_RESOLUTIONS:
        raise ValueError(f"Unsupported H3 resolution {resolution}. Expected one of {H3_TARGET_RESOLUTIONS}.")
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        raise ValueError(f"Invalid WGS84 coordinates: lat={lat}, lon={lon}")

    h3_mod = _try_import_h3()
    if h3_mod is not None:
        if hasattr(h3_mod, "latlng_to_cell"):
            return str(h3_mod.latlng_to_cell(lat, lon, resolution)), "h3"
        if hasattr(h3_mod, "geo_to_h3"):
            return str(h3_mod.geo_to_h3(lat, lon, resolution)), "h3"

    return _fallback_cell_id(lat, lon, resolution), "fallback_grid"


def build_h3_hierarchy(lat: float, lon: float) -> H3CellHierarchy:
    """Assign hierarchical H3 Res 6-10 identifiers for a WGS84 centroid."""
    r6, backend = latlon_to_h3_cell(lat, lon, 6)
    r7, _ = latlon_to_h3_cell(lat, lon, 7)
    r8, _ = latlon_to_h3_cell(lat, lon, 8)
    r9, _ = latlon_to_h3_cell(lat, lon, 9)
    r10, _ = latlon_to_h3_cell(lat, lon, 10)
    return H3CellHierarchy(
        lat=lat,
        lon=lon,
        h3_res6=r6,
        h3_res7=r7,
        h3_res8=r8,
        h3_res9=r9,
        h3_res10=r10,
        backend=backend,
    )


__all__ = [
    "H3_TARGET_RESOLUTIONS",
    "NATIVE_METRE_CRS_EPSG",
    "H3CellHierarchy",
    "PlanarPointM",
    "build_h3_hierarchy",
    "compute_planar_slope_pct",
    "get_native_crs_epsg",
    "latlon_to_h3_cell",
    "wgs84_to_native_metres",
]
