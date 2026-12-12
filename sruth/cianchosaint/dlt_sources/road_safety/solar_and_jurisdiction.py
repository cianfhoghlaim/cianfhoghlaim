"""Deterministic NOAA Solar Elevation Daylight Math & British Isles Police Jurisdiction Router."""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import asdict, dataclass
from typing import Any, Literal

LightingPhase = Literal[
    "DAYLIGHT",
    "CIVIL_TWILIGHT",
    "NAUTICAL_TWILIGHT",
    "ASTRONOMICAL_TWILIGHT",
    "NIGHT",
    "UNKNOWN_NO_GPS",
]

PoliceForceCode = Literal[
    "PSNI",
    "AN_GARDA_SIOCHANA",
    "MET_POLICE",
    "POLICE_SCOTLAND",
    "WELSH_POLICE",
    "ENGLISH_REGIONAL_POLICE",
    "UNRESOLVED_NO_GPS",
]


@dataclass(frozen=True)
class SolarLightingContext:
    solar_elevation_deg: float | None
    solar_azimuth_deg: float | None
    lighting_phase: LightingPhase
    is_broad_daylight: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class JurisdictionMatch:
    jurisdiction_code: str
    target_police_force: PoliceForceCode
    force_display_name: str
    public_reporting_portal_url: str
    fog_light_statute_citation: str
    plate_statute_citation: str
    near_ni_roi_border: bool
    locality_hint: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_NI_BOUNDARY_POLYGON: tuple[tuple[float, float], ...] = (
    (55.060, -7.350),
    (54.995, -7.375),
    (54.825, -7.490),
    (54.730, -7.890),
    (54.525, -7.900),
    (54.445, -8.175),
    (54.155, -7.850),
    (54.110, -7.450),
    (54.225, -7.120),
    (54.210, -6.850),
    (54.045, -6.650),
    (54.095, -6.350),
    (54.020, -5.950),
    (54.450, -5.400),
    (54.850, -5.680),
    (55.255, -6.150),
    (55.220, -6.750),
)

_NI_ROI_LAND_BORDER_VERTICES: tuple[tuple[float, float], ...] = _NI_BOUNDARY_POLYGON[:12]

_NAMED_LOCALITIES: tuple[tuple[float, float, float, str], ...] = (
    # Granular Ards & North Down / County Down localities (ordered tightest first)
    (54.6534, -5.6689, 5.5, "Bangor, Co. Down, Northern Ireland"),
    (54.6750, -5.6167, 2.5, "Groomsport, Co. Down, Northern Ireland"),
    (54.6611, -5.7367, 3.0, "Crawfordsburn / Helen's Bay, Co. Down, Northern Ireland"),
    (54.6140, -5.6800, 2.5, "Conlig, Co. Down, Northern Ireland"),
    (54.6408, -5.8350, 3.5, "Holywood, Co. Down, Northern Ireland"),
    (54.5919, -5.6961, 4.5, "Newtownards, Co. Down, Northern Ireland"),
    (54.6442, -5.5378, 3.5, "Donaghadee, Co. Down, Northern Ireland"),
    (54.5973, -5.9301, 14.0, "Greater Belfast, Northern Ireland"),
    (54.9966, -7.3086, 12.0, "Derry / Londonderry, Northern Ireland"),
    (54.1751, -6.3402, 10.0, "Newry, Northern Ireland"),
    (54.5162, -6.0580, 10.0, "Lisburn, Northern Ireland"),
    (53.2707, -9.0568, 16.0, "Galway, Co. Galway, Ireland"),
    (53.3498, -6.2603, 20.0, "Dublin, Ireland"),
    (51.8985, -8.4756, 15.0, "Cork, Ireland"),
    (52.6638, -8.6267, 14.0, "Limerick, Ireland"),
    (51.5074, -0.1278, 28.0, "Greater London, United Kingdom"),
    (55.9533, -3.1883, 15.0, "Edinburgh, Scotland"),
    (55.8642, -4.2518, 16.0, "Glasgow, Scotland"),
    (51.4816, -3.1791, 14.0, "Cardiff, Wales"),
)


@dataclass(frozen=True)
class GeofenceSpec:
    """Spatial pre-filter defined either by `(center_lat, center_lon, radius_km)` or `(bbox)`."""

    slug: str
    label: str
    center_lat: float | None = None
    center_lon: float | None = None
    radius_km: float | None = None
    bbox: tuple[float, float, float, float] | None = None  # (min_lat, min_lon, max_lat, max_lon)


NAMED_GEOFENCES: dict[str, GeofenceSpec] = {
    "bangor-co-down": GeofenceSpec(
        slug="bangor-co-down",
        label="Bangor, Co. Down (5 km town & seafront)",
        center_lat=54.6534,
        center_lon=-5.6689,
        radius_km=5.5,
    ),
    "ards-north-down": GeofenceSpec(
        slug="ards-north-down",
        label="Bangor & Ards and North Down, Co. Down (15 km)",
        center_lat=54.6534,
        center_lon=-5.6689,
        radius_km=15.0,
    ),
    "bangor-east-belfast": GeofenceSpec(
        slug="bangor-east-belfast",
        label="Bangor, North Down & East Belfast A2 Corridor (25 km)",
        center_lat=54.6534,
        center_lon=-5.6689,
        radius_km=25.0,
    ),
    "county-down": GeofenceSpec(
        slug="county-down",
        label="County Down, Northern Ireland",
        bbox=(54.02, -6.36, 54.72, -5.42),
    ),
    "greater-belfast": GeofenceSpec(
        slug="greater-belfast",
        label="Greater Belfast, Northern Ireland (15 km)",
        center_lat=54.5973,
        center_lon=-5.9301,
        radius_km=15.0,
    ),
    "galway": GeofenceSpec(
        slug="galway",
        label="Galway City & Environs, Ireland (18 km)",
        center_lat=53.2707,
        center_lon=-9.0568,
        radius_km=18.0,
    ),
    "dublin": GeofenceSpec(
        slug="dublin",
        label="Greater Dublin, Ireland (22 km)",
        center_lat=53.3498,
        center_lon=-6.2603,
        radius_km=22.0,
    ),
    "greater-london": GeofenceSpec(
        slug="greater-london",
        label="Greater London (Met Police District)",
        bbox=(51.28, -0.51, 51.69, 0.33),
    ),
}


def resolve_geofence(
    area: str | None = None,
    *,
    bbox_str: str | None = None,
    radius_km_override: float | None = None,
) -> GeofenceSpec | None:
    """Resolve a named geofence preset or custom `min_lat,min_lon,max_lat,max_lon` bounding box."""
    if bbox_str:
        parts = [float(x.strip()) for x in bbox_str.split(",")]
        if len(parts) != 4:
            msg = f"Expected 4 comma-separated floats for bbox, got {bbox_str!r}"
            raise ValueError(msg)
        return GeofenceSpec(
            slug="custom-bbox",
            label=f"Custom BBox ({bbox_str})",
            bbox=(parts[0], parts[1], parts[2], parts[3]),
        )
    if not area:
        return None
    key = area.strip().lower().replace("_", "-")
    if key not in NAMED_GEOFENCES:
        msg = f"Unknown area preset {area!r}; available: {sorted(NAMED_GEOFENCES)}"
        raise ValueError(msg)
    spec = NAMED_GEOFENCES[key]
    if radius_km_override is not None and spec.center_lat is not None and spec.center_lon is not None:
        return GeofenceSpec(
            slug=spec.slug,
            label=f"{spec.label} (override {radius_km_override} km)",
            center_lat=spec.center_lat,
            center_lon=spec.center_lon,
            radius_km=float(radius_km_override),
        )
    return spec


def matches_geofence(
    latitude: float | None,
    longitude: float | None,
    geofence: GeofenceSpec | None,
    *,
    include_ungeotagged: bool = False,
) -> bool:
    """Return True if `(latitude, longitude)` falls inside `geofence`."""
    if geofence is None:
        return True
    if latitude is None or longitude is None:
        return include_ungeotagged
    if geofence.bbox is not None:
        min_lat, min_lon, max_lat, max_lon = geofence.bbox
        return min_lat <= latitude <= max_lat and min_lon <= longitude <= max_lon
    if (
        geofence.center_lat is not None
        and geofence.center_lon is not None
        and geofence.radius_km is not None
    ):
        return (
            haversine_m(geofence.center_lat, geofence.center_lon, latitude, longitude)
            <= geofence.radius_km * 1000.0
        )
    return True


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def _point_in_polygon(lat: float, lon: float, polygon: tuple[tuple[float, float], ...]) -> bool:
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        yi, xi = polygon[i]
        yj, xj = polygon[j]
        intersects = ((yi > lat) != (yj > lat)) and (
            lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def _near_ni_roi_border(lat: float, lon: float, threshold_m: float = 10_000.0) -> bool:
    if not (53.95 <= lat <= 55.15 and -8.35 <= lon <= -6.15):
        return False
    return any(
        haversine_m(lat, lon, b_lat, b_lon) <= threshold_m
        for b_lat, b_lon in _NI_ROI_LAND_BORDER_VERTICES
    )


def _resolve_locality_hint(lat: float, lon: float, fallback_region: str) -> str:
    for c_lat, c_lon, rad_km, label in _NAMED_LOCALITIES:
        if haversine_m(lat, lon, c_lat, c_lon) <= rad_km * 1000.0:
            return label
    return f"{fallback_region} ({lat:.4f}, {lon:.4f})"


def compute_solar_lighting_context(
    latitude: float | None,
    longitude: float | None,
    timestamp_utc: str | dt.datetime,
) -> SolarLightingContext:
    if latitude is None or longitude is None:
        return SolarLightingContext(None, None, "UNKNOWN_NO_GPS", False)

    if isinstance(timestamp_utc, str):
        try:
            ts = dt.datetime.fromisoformat(timestamp_utc)
        except ValueError:
            return SolarLightingContext(None, None, "UNKNOWN_NO_GPS", False)
    else:
        ts = timestamp_utc

    utc_dt = ts.astimezone(dt.UTC) if ts.tzinfo else ts.replace(tzinfo=dt.UTC)
    day_of_year = utc_dt.timetuple().tm_yday
    hour_float = (
        utc_dt.hour
        + utc_dt.minute / 60.0
        + (utc_dt.second + utc_dt.microsecond / 1e6) / 3600.0
    )

    gamma = (2.0 * math.pi / 365.0) * (day_of_year - 1 + (hour_float - 12.0) / 24.0)
    eqtime = 229.18 * (
        0.000075
        + 0.001868 * math.cos(gamma)
        - 0.032077 * math.sin(gamma)
        - 0.014615 * math.cos(2.0 * gamma)
        - 0.040849 * math.sin(2.0 * gamma)
    )
    decl = (
        0.006918
        - 0.399912 * math.cos(gamma)
        + 0.070257 * math.sin(gamma)
        - 0.006758 * math.cos(2.0 * gamma)
        + 0.000907 * math.sin(2.0 * gamma)
        - 0.002697 * math.cos(3.0 * gamma)
        + 0.001480 * math.sin(3.0 * gamma)
    )

    time_offset = eqtime + 4.0 * longitude
    tst = (hour_float * 60.0 + time_offset) % 1440.0
    ha_deg = tst / 4.0 - 180.0
    ha_rad = math.radians(ha_deg)
    lat_rad = math.radians(latitude)

    cos_zenith = (
        math.sin(lat_rad) * math.sin(decl)
        + math.cos(lat_rad) * math.cos(decl) * math.cos(ha_rad)
    )
    cos_zenith = max(-1.0, min(1.0, cos_zenith))
    zenith_rad = math.acos(cos_zenith)
    elevation_deg = 90.0 - math.degrees(zenith_rad)
    if elevation_deg > -0.83:
        elevation_deg += 0.08

    sin_z = math.sin(zenith_rad)
    if abs(sin_z) > 1e-6:
        cos_az = (math.sin(lat_rad) * cos_zenith - math.sin(decl)) / (math.cos(lat_rad) * sin_z)
        cos_az = max(-1.0, min(1.0, cos_az))
        if ha_deg > 0:
            az_deg = (math.degrees(math.acos(cos_az)) + 180.0) % 360.0
        else:
            az_deg = (540.0 - math.degrees(math.acos(cos_az))) % 360.0
    else:
        az_deg = 180.0

    if elevation_deg > 0.0:
        phase: LightingPhase = "DAYLIGHT"
    elif elevation_deg > -6.0:
        phase = "CIVIL_TWILIGHT"
    elif elevation_deg > -12.0:
        phase = "NAUTICAL_TWILIGHT"
    elif elevation_deg > -18.0:
        phase = "ASTRONOMICAL_TWILIGHT"
    else:
        phase = "NIGHT"

    return SolarLightingContext(
        solar_elevation_deg=round(elevation_deg, 2),
        solar_azimuth_deg=round(az_deg, 2),
        lighting_phase=phase,
        is_broad_daylight=(elevation_deg > 2.0),
    )


def resolve_british_isles_jurisdiction(
    latitude: float | None,
    longitude: float | None,
) -> JurisdictionMatch:
    if latitude is None or longitude is None:
        return JurisdictionMatch(
            jurisdiction_code="UNKNOWN",
            target_police_force="UNRESOLVED_NO_GPS",
            force_display_name="Unresolved Jurisdiction (No EXIF GPS)",
            public_reporting_portal_url="https://www.psni.police.uk/contact-us/",
            fog_light_statute_citation=(
                "Highway Code NI Rule 226 / RVLR (NI) 2000 Reg 27; or ROI Road Traffic "
                "(Lighting of Vehicles) Regulations 1963-2014; or GB RVLR 1989 Reg 27"
            ),
            plate_statute_citation=(
                "UK VERA 1994 / BS AU 145e; or ROI S.I. No. 318/1992"
            ),
            near_ni_roi_border=False,
            locality_hint="No GPS coordinates in EXIF",
        )

    near_border = _near_ni_roi_border(latitude, longitude)

    if 51.30 <= latitude <= 55.50 and -10.80 <= longitude <= -5.35:
        if _point_in_polygon(latitude, longitude, _NI_BOUNDARY_POLYGON):
            return JurisdictionMatch(
                jurisdiction_code="UK-NIR",
                target_police_force="PSNI",
                force_display_name="Police Service of Northern Ireland (PSNI)",
                public_reporting_portal_url="https://www.psni.police.uk/contact-us/",
                fog_light_statute_citation=(
                    "Highway Code for Northern Ireland Rules 114, 226 & 236; Road Vehicles "
                    "Lighting Regulations (Northern Ireland) 2000 (S.R. 2000 No. 169)"
                ),
                plate_statute_citation=(
                    "Vehicle Excise and Registration Act 1994 s.42/s.43 & BS AU 145e"
                ),
                near_ni_roi_border=near_border,
                locality_hint=_resolve_locality_hint(latitude, longitude, "Northern Ireland"),
            )

        return JurisdictionMatch(
            jurisdiction_code="IE",
            target_police_force="AN_GARDA_SIOCHANA",
            force_display_name="An Garda Síochána (Roads Policing / Traffic Watch)",
            public_reporting_portal_url="https://www.garda.ie/en/trafficwatchreport/",
            fog_light_statute_citation=(
                "Road Traffic (Lighting of Vehicles) Regulations 1963 (S.I. No. 189/1963) & "
                "RSA Rules of the Road"
            ),
            plate_statute_citation=(
                "Finance Act 1992 s.131 & S.I. No. 318/1992"
            ),
            near_ni_roi_border=near_border,
            locality_hint=_resolve_locality_hint(latitude, longitude, "Republic of Ireland"),
        )

    if 51.28 <= latitude <= 51.69 and -0.51 <= longitude <= 0.33:
        return JurisdictionMatch(
            jurisdiction_code="UK-ENG-LON",
            target_police_force="MET_POLICE",
            force_display_name="Metropolitan Police Service (RoadSafe London)",
            public_reporting_portal_url="https://www.met.police.uk/ro/report/rti/rti-beta-2.1/report-a-road-traffic-incident/",
            fog_light_statute_citation=(
                "Road Vehicles Lighting Regulations 1989 Reg 25 & Reg 27; Highway Code Rules 114, 226 & 236"
            ),
            plate_statute_citation="Vehicle Excise and Registration Act 1994 & BS AU 145e",
            near_ni_roi_border=False,
            locality_hint=_resolve_locality_hint(latitude, longitude, "Greater London"),
        )

    if 49.85 <= latitude <= 60.90 and -8.65 <= longitude <= 1.80:
        if latitude >= 55.30 or (latitude >= 54.65 and longitude <= -3.05):
            return JurisdictionMatch(
                jurisdiction_code="UK-SCT",
                target_police_force="POLICE_SCOTLAND",
                force_display_name="Police Scotland (Road Policing)",
                public_reporting_portal_url="https://www.scotland.police.uk/contact-us/",
                fog_light_statute_citation="RVLR 1989 Reg 27 & Highway Code Rules 226/236",
                plate_statute_citation="VERA 1994 & BS AU 145e",
                near_ni_roi_border=False,
                locality_hint=_resolve_locality_hint(latitude, longitude, "Scotland"),
            )
        if 51.35 <= latitude <= 53.45 and -5.40 <= longitude <= -2.85:
            return JurisdictionMatch(
                jurisdiction_code="UK-WLS",
                target_police_force="WELSH_POLICE",
                force_display_name="Welsh Police Forces (GoSafe Cymru / Operation Snap)",
                public_reporting_portal_url="https://gosafecymru.gov.wales/operation-snap/",
                fog_light_statute_citation="RVLR 1989 Reg 27 & Highway Code Rules 226/236",
                plate_statute_citation="VERA 1994 & BS AU 145e",
                near_ni_roi_border=False,
                locality_hint=_resolve_locality_hint(latitude, longitude, "Wales"),
            )
        return JurisdictionMatch(
            jurisdiction_code="UK-ENG",
            target_police_force="ENGLISH_REGIONAL_POLICE",
            force_display_name="England Regional Police Force (Operation Snap)",
            public_reporting_portal_url="https://www.police.uk/pu/contact-us/",
            fog_light_statute_citation="RVLR 1989 Reg 27 & Highway Code Rules 226/236",
            plate_statute_citation="VERA 1994 & BS AU 145e",
            near_ni_roi_border=False,
            locality_hint=_resolve_locality_hint(latitude, longitude, "England"),
        )

    return JurisdictionMatch(
        jurisdiction_code="OUTSIDE_BI",
        target_police_force="UNRESOLVED_NO_GPS",
        force_display_name="Outside British Isles Statutory Scope",
        public_reporting_portal_url="https://www.police.uk/",
        fog_light_statute_citation="Outside British Isles RVLR / Road Traffic Act scope.",
        plate_statute_citation="Outside British Isles VERA / Finance Act scope.",
        near_ni_roi_border=False,
        locality_hint=f"International ({latitude:.4f}, {longitude:.4f})",
    )
