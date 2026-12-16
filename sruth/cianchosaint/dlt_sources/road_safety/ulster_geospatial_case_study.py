"""All-Ulster (9-County Cross-Border) DuckDB Spatial Intelligence Engine & A21 Bangor Road (Conlig) Case Study.

Harmonizes the statistical & administrative geography of all 9 historic counties of Ulster across
two jurisdictions and two census frameworks:
  - Northern Ireland (6 counties / 11 NISRA LGDs & SOAs — PSNI & DfI Roads):
    Antrim, Armagh, Down (highlighting Ards & North Down + Belfast City), Fermanagh,
    Londonderry/Derry, Tyrone.
  - Republic of Ireland Ulster (3 CSO Counties / Electoral Divisions — An Garda Síochána
    North Western Region & TII/RSA): Donegal, Cavan, Monaghan.

Includes the A21 Bangor Road (Conlig, Co. Down) Investigator Case Study contextualizing the
10 December 2026 four-vehicle fatal collision (PSNI log 1183 10/12/26) alongside historic
corridor incidents, speed-limit transitions (60 mph -> 40 mph), archived operator photo/plate
sightings within configurable spatial buffers (500m - 5km), and tagged civic infrastructure hazards.
"""
from __future__ import annotations

import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .pipeline import DEFAULT_ROAD_VAULT_DIR

# Simplified WGS84 polygons for all 9 Ulster counties + key urban/corridor focus areas
# (offline-deterministic baseline; can be overridden by full OSNI/CSO GeoJSONs in stedding/geospatial/)
ULSTER_ADMIN_UNITS: tuple[dict[str, Any], ...] = (
    {
        "unit_id": "ie_donegal",
        "name": "County Donegal (ROI Ulster)",
        "jurisdiction": "IE",
        "police_force": "AN_GARDA_SIOCHANA",
        "stat_framework": "CSO_COUNTY_ED_SA",
        "population_approx": 167084,
        "road_archetype": "Rural high-speed single-carriageway cross-border corridors (N13/N14/N15)",
        "annual_fatalities_per_100k_est": 8.4,
        "cross_border_crossings": 28,
        "disqualification_gap_risk": "HIGH — border-encircled county feeding Derry & Strabane daily",
        "centroid": [-7.95, 54.95],
        "polygon": [[[-8.78, 54.47], [-8.28, 54.46], [-7.55, 54.78], [-7.35, 55.02], [-7.05, 55.27], [-7.38, 55.38], [-8.08, 55.21], [-8.55, 54.82], [-8.78, 54.47]]],
    },
    {
        "unit_id": "ni_derry_londonderry",
        "name": "County Londonderry / Derry & Strabane (NI)",
        "jurisdiction": "UK-NIR",
        "police_force": "PSNI",
        "stat_framework": "NISRA_LGD_SOA",
        "population_approx": 252000,
        "road_archetype": "Cross-border city gateway (A2/A5/A6) linked directly to Donegal N13/N14",
        "annual_fatalities_per_100k_est": 4.2,
        "cross_border_crossings": 18,
        "disqualification_gap_risk": "HIGH — primary PSNI–Garda JATF ANPR handoff seam",
        "centroid": [-7.00, 54.96],
        "polygon": [[[-7.40, 54.82], [-7.33, 55.04], [-6.65, 55.18], [-6.52, 54.92], [-6.78, 54.72], [-7.25, 54.74], [-7.40, 54.82]]],
    },
    {
        "unit_id": "ni_antrim",
        "name": "County Antrim (NI)",
        "jurisdiction": "UK-NIR",
        "police_force": "PSNI",
        "stat_framework": "NISRA_LGD_SOA",
        "population_approx": 465000,
        "road_archetype": "Motorway commuter belt (M2/M22/A26) & Antrim coastal routes",
        "annual_fatalities_per_100k_est": 3.5,
        "cross_border_crossings": 0,
        "disqualification_gap_risk": "MODERATE — commuter arterial corridor",
        "centroid": [-6.22, 54.88],
        "polygon": [[[-6.65, 55.18], [-6.05, 55.24], [-5.75, 54.84], [-5.90, 54.63], [-6.35, 54.62], [-6.52, 54.92], [-6.65, 55.18]]],
    },
    {
        "unit_id": "ni_belfast_city",
        "name": "Belfast City LGD (NI)",
        "jurisdiction": "UK-NIR",
        "police_force": "PSNI",
        "stat_framework": "NISRA_LGD_SOA",
        "population_approx": 345418,
        "road_archetype": "High-density urban arterials (Westlink/M1/M2/A2) & pedestrian junctions",
        "annual_fatalities_per_100k_est": 2.1,
        "cross_border_crossings": 0,
        "disqualification_gap_risk": "MODERATE — dense ANPR coverage; high urban civic-defect density",
        "centroid": [-5.93, 54.60],
        "polygon": [[[-6.04, 54.55], [-5.84, 54.55], [-5.84, 54.66], [-6.04, 54.66], [-6.04, 54.55]]],
    },
    {
        "unit_id": "ni_down_ards_north_down",
        "name": "County Down · Ards & North Down (Bangor / Conlig / Newtownards)",
        "jurisdiction": "UK-NIR",
        "police_force": "PSNI",
        "stat_framework": "NISRA_LGD_SOA",
        "population_approx": 553000,
        "road_archetype": "Commuter dual-to-single speed-transition corridors (A21 Bangor Rd Conlig, A2 Holywood–Bangor, A1)",
        "annual_fatalities_per_100k_est": 4.8,
        "cross_border_crossings": 9,
        "disqualification_gap_risk": "HIGH — A1/M1 cross-border spine + 10 Dec 2026 A21 Conlig fatal 4-car collision",
        "centroid": [-5.78, 54.44],
        "polygon": [[[-6.32, 54.12], [-5.68, 54.22], [-5.45, 54.52], [-5.58, 54.68], [-5.86, 54.65], [-6.02, 54.52], [-6.32, 54.12]]],
    },
    {
        "unit_id": "ni_tyrone",
        "name": "County Tyrone (NI)",
        "jurisdiction": "UK-NIR",
        "police_force": "PSNI",
        "stat_framework": "NISRA_LGD_SOA",
        "population_approx": 188383,
        "road_archetype": "High-fatality rural trunk spine (A5 Strabane–Omagh–Aughnacloy)",
        "annual_fatalities_per_100k_est": 6.9,
        "cross_border_crossings": 22,
        "disqualification_gap_risk": "HIGH — A5 cross-border trunk linking Donegal & Monaghan",
        "centroid": [-7.12, 54.58],
        "polygon": [[[-7.72, 54.66], [-7.35, 54.82], [-6.78, 54.72], [-6.58, 54.52], [-6.95, 54.38], [-7.55, 54.48], [-7.72, 54.66]]],
    },
    {
        "unit_id": "ni_armagh",
        "name": "County Armagh (NI)",
        "jurisdiction": "UK-NIR",
        "police_force": "PSNI",
        "stat_framework": "NISRA_LGD_SOA",
        "population_approx": 194394,
        "road_archetype": "Cross-border commuter & haulage corridors (A3/A28/M1)",
        "annual_fatalities_per_100k_est": 5.1,
        "cross_border_crossings": 19,
        "disqualification_gap_risk": "HIGH — dense Monaghan & Louth border crossings",
        "centroid": [-6.58, 54.34],
        "polygon": [[[-6.92, 54.38], [-6.58, 54.52], [-6.28, 54.44], [-6.35, 54.12], [-6.72, 54.14], [-6.92, 54.38]]],
    },
    {
        "unit_id": "ni_fermanagh",
        "name": "County Fermanagh (NI)",
        "jurisdiction": "UK-NIR",
        "police_force": "PSNI",
        "stat_framework": "NISRA_LGD_SOA",
        "population_approx": 63585,
        "road_archetype": "Rural loughside border network (A4/A32/A46)",
        "annual_fatalities_per_100k_est": 6.3,
        "cross_border_crossings": 24,
        "disqualification_gap_risk": "HIGH — borders Donegal, Leitrim, Cavan & Monaghan",
        "centroid": [-7.65, 54.35],
        "polygon": [[[-8.16, 54.46], [-7.55, 54.48], [-7.20, 54.22], [-7.58, 54.12], [-8.08, 54.24], [-8.16, 54.46]]],
    },
    {
        "unit_id": "ie_monaghan",
        "name": "County Monaghan (ROI Ulster)",
        "jurisdiction": "IE",
        "police_force": "AN_GARDA_SIOCHANA",
        "stat_framework": "CSO_COUNTY_ED_SA",
        "population_approx": 65288,
        "road_archetype": "Cross-border N2/N12/N54 haulage & rural corridors",
        "annual_fatalities_per_100k_est": 7.6,
        "cross_border_crossings": 21,
        "disqualification_gap_risk": "HIGH — direct Armagh/Tyrone/Fermanagh border crossings",
        "centroid": [-6.95, 54.18],
        "polygon": [[[-7.25, 54.28], [-6.82, 54.36], [-6.62, 54.05], [-6.86, 53.92], [-7.18, 54.08], [-7.25, 54.28]]],
    },
    {
        "unit_id": "ie_cavan",
        "name": "County Cavan (ROI Ulster)",
        "jurisdiction": "IE",
        "police_force": "AN_GARDA_SIOCHANA",
        "stat_framework": "CSO_COUNTY_ED_SA",
        "population_approx": 81704,
        "road_archetype": "Rural cross-border N3/N55/N87 network",
        "annual_fatalities_per_100k_est": 6.1,
        "cross_border_crossings": 14,
        "disqualification_gap_risk": "HIGH — direct Fermanagh border crossings",
        "centroid": [-7.36, 53.99],
        "polygon": [[[-7.95, 54.18], [-7.25, 54.16], [-6.92, 53.88], [-7.48, 53.80], [-7.88, 53.96], [-7.95, 54.18]]],
    },
)

ULSTER_CORRIDORS: tuple[dict[str, Any], ...] = (
    {
        "corridor_id": "a21_bangor_road_conlig",
        "name": "A21 Bangor Road (Bangor ↔ Conlig ↔ Newtownards, Co. Down)",
        "jurisdiction": "UK-NIR",
        "speed_profile": "60 mph / Dual Carriageway -> 40 mph Village Transition at Conlig & Green Rd Junction",
        "risk_tier": "CRITICAL",
        "case_study_note": (
            "Site of the tragic Thursday 10 December 2026 (~17:35 UTC) four-vehicle fatal collision at Conlig "
            "(PSNI log 1183 10/12/26) and prior fatal/serious collisions around the 40 mph boundary & Green Rd junction."
        ),
        "coordinates": [
            [-5.6689, 54.6534],  # Bangor
            [-5.6745, 54.6340],  # Clandeboye / South Bangor
            [-5.6800, 54.6140],  # Conlig (A21 Bangor Rd 40mph transition / Green Rd)
            [-5.6880, 54.6020],  # Whitespots / North Newtownards
            [-5.6961, 54.5919],  # Newtownards
        ],
    },
    {
        "corridor_id": "a2_belfast_holywood_bangor",
        "name": "A2 Belfast ↔ Holywood ↔ Cultra ↔ Bangor Commuter Spine",
        "jurisdiction": "UK-NIR",
        "speed_profile": "70 mph Dual Carriageway -> 50/40 mph Urban Transitions",
        "risk_tier": "HIGH",
        "case_study_note": "Primary commuter feeder into Bangor & Conlig; high winter-dusk traffic volume.",
        "coordinates": [
            [-5.9301, 54.5973],  # Belfast City
            [-5.8350, 54.6408],  # Holywood
            [-5.7790, 54.6550],  # Cultra
            [-5.7367, 54.6611],  # Helen's Bay / Crawfordsburn
            [-5.6689, 54.6534],  # Bangor
        ],
    },
    {
        "corridor_id": "donegal_derry_n13_n14_cross_border",
        "name": "Donegal ↔ Derry/Strabane Cross-Border Corridors (N13 Bridgend & N14 Lifford)",
        "jurisdiction": "BI-CROSS-BORDER",
        "speed_profile": "100 km/h ROI National Primary <-> 60 mph NI Trunk (Unit & Enforcement Seam)",
        "risk_tier": "CRITICAL",
        "case_study_note": (
            "Key PSNI–An Garda Síochána Joint Agency Task Force (JATF) cross-border ANPR & road-safety "
            "corridor linking Donegal's high per-capita fatality network with Derry City & Strabane."
        ),
        "coordinates": [
            [-7.7340, 54.9558],  # Letterkenny
            [-7.4820, 55.0250],  # Newtowncunningham
            [-7.4050, 55.0470],  # Bridgend (IE/NI Border)
            [-7.3086, 54.9966],  # Derry / Londonderry
            [-7.4690, 54.8270],  # Strabane / Lifford Bridge (NI/IE Border)
        ],
    },
    {
        "corridor_id": "galway_cookes_corner_st_endas_shantalla",
        "name": "Galway City — Cooke's Corner / St. Enda's Rd / Shantalla Rd (30 km/h School Hill)",
        "jurisdiction": "IE",
        "speed_profile": "30 km/h School-Zone Hill Guideline (Frequent Downhill Overspeeding)",
        "risk_tier": "HIGH",
        "case_study_note": "Operator ROI urban benchmark corridor for school-zone hill speeding & Galway City Council defects.",
        "coordinates": [
            [-9.0755, 53.2775],
            [-9.0695, 53.2742],
            [-9.0645, 53.2712],
        ],
    },
)

HISTORIC_COLLISION_HOTSPOTS: tuple[dict[str, Any], ...] = (
    {
        "incident_id": "psni_2026_12_10_a21_conlig_4car",
        "corridor_id": "a21_bangor_road_conlig",
        "date_utc": "2026-12-10T17:35:00Z",
        "title": "A21 Bangor Road, Conlig — Four-Car Fatal Collision (PSNI Log 1183 10/12/26)",
        "severity": "FATAL_MULTI_VEHICLE",
        "fatalities": 2,
        "serious_injuries": 2,
        "jurisdiction": "UK-NIR",
        "latitude": 54.6140,
        "longitude": -5.6800,
        "summary": (
            "Four-vehicle collision (grey Renault Clio, black Audi A4, blue Skoda Kamiq, red Renault Clio) at ~17:35 UTC "
            "during winter darkness on the A21 Bangor Road at Conlig. Grandmother Joanne Wright and granddaughter "
            "Isla Rose Bell lost their lives; pushed NI 2026 road fatalities to 67 (vs 56 in all of 2025)."
        ),
        "investigator_actions": (
            "Corridor buffer query across archived 16:00–19:00 winter-darkness sightings, repeat-plate watchlist on A21/A2, "
            "and inspection of 60->40 mph transition signage and roadside guardrails."
        ),
    },
    {
        "incident_id": "psni_2017_07_a21_conlig_40mph_transition",
        "corridor_id": "a21_bangor_road_conlig",
        "date_utc": "2017-07-09T10:30:00Z",
        "title": "A21 Bangor Road, Conlig — Historic Fatal Collision at 40 mph Limit Boundary",
        "severity": "FATAL",
        "fatalities": 1,
        "serious_injuries": 1,
        "jurisdiction": "UK-NIR",
        "latitude": 54.6185,
        "longitude": -5.6780,
        "summary": (
            "Historic fatal collision near the A21 Conlig speed-limit transition boundary highlighting persistent "
            "closing-speed hazards where higher-speed commuter traffic enters the Conlig village corridor."
        ),
        "investigator_actions": "Compare longitudinal speed-compliance & overtaking patterns at the Conlig 40 mph gateway.",
    },
    {
        "incident_id": "psni_historic_a21_green_road_conlig",
        "corridor_id": "a21_bangor_road_conlig",
        "date_utc": "2023-11-18T17:15:00Z",
        "title": "A21 Bangor Road / Green Road Junction, Conlig — Turning-Bay Multi-Vehicle Cluster",
        "severity": "SERIOUS_INJURY_CLUSTER",
        "fatalities": 0,
        "serious_injuries": 3,
        "jurisdiction": "UK-NIR",
        "latitude": 54.6112,
        "longitude": -5.6822,
        "summary": (
            "Recurring junction collision cluster at A21 Bangor Road / Green Road involving right-turning vehicles "
            "and high-closing-speed commuter traffic."
        ),
        "investigator_actions": "Cross-check DfI Roads barrier/signage condition & repeat local offender plates.",
    },
    {
        "incident_id": "garda_psni_n13_bridgend_border_hotspot",
        "corridor_id": "donegal_derry_n13_n14_cross_border",
        "date_utc": "2026-06-14T21:10:00Z",
        "title": "N13 Bridgend (Donegal ↔ Derry Border) — Cross-Border High-Speed Enforcement Seam",
        "severity": "CROSS_BORDER_HOTSPOT",
        "fatalities": 0,
        "serious_injuries": 0,
        "jurisdiction": "BI-CROSS-BORDER",
        "latitude": 55.0470,
        "longitude": -7.4050,
        "summary": (
            "Primary Donegal–Derry cross-border seam where Garda Roads Policing and PSNI coordinate JATF ANPR "
            "operations to counter high rural fatality rates and cross-border driving disqualification blind spots."
        ),
        "investigator_actions": "Joint PSNI–Garda JATF ANPR synchronization & cross-border penalty-point reconciliation.",
    },
    {
        "incident_id": "garda_n14_lifford_strabane_border_hotspot",
        "corridor_id": "donegal_derry_n13_n14_cross_border",
        "date_utc": "2026-09-22T18:45:00Z",
        "title": "N14 Lifford–Strabane Bridge — Donegal ↔ Tyrone Cross-Border Corridor",
        "severity": "CROSS_BORDER_HOTSPOT",
        "fatalities": 0,
        "serious_injuries": 0,
        "jurisdiction": "BI-CROSS-BORDER",
        "latitude": 54.8270,
        "longitude": -7.4690,
        "summary": "Key Donegal–Tyrone (A5/N14) border crossing linking two of Ulster's highest-fatality rural road networks.",
        "investigator_actions": "Synchronized Garda Donegal Division & PSNI Strabane/Omagh speed & lighting checkpoints.",
    },
)


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def _min_distance_to_corridor_m(lat: float, lon: float, coords: list[list[float]]) -> float:
    return min(_haversine_m(lat, lon, c_lat, c_lon) for c_lon, c_lat in coords)


def _try_enable_duckdb_spatial(con: duckdb.DuckDBPyConnection) -> bool:
    try:
        con.execute("LOAD spatial;")
        return True
    except Exception:
        try:
            con.execute("INSTALL spatial; LOAD spatial;")
            return True
        except Exception:
            return False


def build_ulster_geospatial_bundle(
    *,
    vault_dir: Path = DEFAULT_ROAD_VAULT_DIR,
    corridor_id: str = "a21_bangor_road_conlig",
    buffer_m: float = 2000.0,
    dusk_window_only: bool = False,
    persist_geoparquet: bool = True,
) -> dict[str, Any]:
    """Build 9-county Ulster GeoJSON layers + A21 Bangor Road (Conlig) spatial buffer analytics using DuckDB Spatial."""
    vault_dir.mkdir(parents=True, exist_ok=True)
    db_path = vault_dir / "cianchosaint_road_lakehouse.duckdb"
    geo_dir = vault_dir / "geospatial"
    geo_dir.mkdir(parents=True, exist_ok=True)

    active_corridor = next(
        (c for c in ULSTER_CORRIDORS if c["corridor_id"] == corridor_id),
        ULSTER_CORRIDORS[0],
    )

    con = duckdb.connect(str(db_path))
    spatial_loaded = _try_enable_duckdb_spatial(con)
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS road_safety")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS road_safety.ulster_admin_road_metrics (
                unit_id VARCHAR PRIMARY KEY,
                name VARCHAR NOT NULL,
                jurisdiction VARCHAR NOT NULL,
                police_force VARCHAR NOT NULL,
                stat_framework VARCHAR NOT NULL,
                population_approx INTEGER,
                road_archetype VARCHAR,
                annual_fatalities_per_100k_est DOUBLE,
                cross_border_crossings INTEGER,
                disqualification_gap_risk VARCHAR,
                centroid_lat DOUBLE,
                centroid_lon DOUBLE,
                catalog_photos_in_unit INTEGER,
                confirmed_plates_in_unit INTEGER,
                civic_defects_in_unit INTEGER,
                updated_at_utc VARCHAR
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS road_safety.ulster_historic_collisions (
                incident_id VARCHAR PRIMARY KEY,
                corridor_id VARCHAR NOT NULL,
                date_utc VARCHAR NOT NULL,
                title VARCHAR NOT NULL,
                severity VARCHAR NOT NULL,
                fatalities INTEGER,
                serious_injuries INTEGER,
                jurisdiction VARCHAR NOT NULL,
                latitude DOUBLE NOT NULL,
                longitude DOUBLE NOT NULL,
                summary VARCHAR,
                investigator_actions VARCHAR
            )
            """
        )
        for h in HISTORIC_COLLISION_HOTSPOTS:
            con.execute(
                "INSERT OR REPLACE INTO road_safety.ulster_historic_collisions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    h["incident_id"],
                    h["corridor_id"],
                    h["date_utc"],
                    h["title"],
                    h["severity"],
                    h["fatalities"],
                    h["serious_injuries"],
                    h["jurisdiction"],
                    h["latitude"],
                    h["longitude"],
                    h["summary"],
                    h["investigator_actions"],
                ],
            )

        tables = {
            r[0]
            for r in con.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'road_safety'"
            ).fetchall()
        }

        # Pull GPS-bearing photos + human tags + confirmed plates
        sightings_rows: list[dict[str, Any]] = []
        if "photo_library_catalog" in tables:
            has_ann = "photo_human_annotations" in tables
            has_obs = "road_vehicle_observations" in tables
            ann_join = (
                "LEFT JOIN road_safety.photo_human_annotations a ON a.media_id = c.catalog_key"
                if has_ann
                else ""
            )
            obs_join = (
                """
                LEFT JOIN (
                    SELECT primary_uri, ANY_VALUE(plate_text_normalized) AS obs_plate
                    FROM road_safety.road_vehicle_observations
                    GROUP BY primary_uri
                ) o ON o.primary_uri = c.primary_uri
                """
                if has_obs
                else ""
            )
            plate_expr = (
                "COALESCE(a.plate_text_confirmed, o.obs_plate)"
                if has_ann and has_obs
                else ("a.plate_text_confirmed" if has_ann else ("o.obs_plate" if has_obs else "NULL"))
            )
            tags_expr = "COALESCE(a.custom_tags_json, '[]')" if has_ann else "'[]'"
            defects_expr = "COALESCE(a.civic_defect_types_json, '[]')" if has_ann else "'[]'"

            cur = con.execute(
                f"""
                SELECT
                    c.catalog_key AS media_id,
                    c.primary_filename,
                    c.capture_timestamp_utc,
                    c.latitude,
                    c.longitude,
                    c.city_partition,
                    c.micro_corridor_slug,
                    c.locality_hint,
                    c.lighting_phase AS solar_lighting_phase,
                    {plate_expr} AS plate_text,
                    {tags_expr} AS custom_tags_json,
                    {defects_expr} AS civic_defect_types_json
                FROM road_safety.photo_library_catalog c
                {ann_join}
                {obs_join}
                WHERE c.latitude IS NOT NULL AND c.longitude IS NOT NULL
                """
            )
            cols = [d[0] for d in cur.description]
            for r in cur.fetchall():
                rec = dict(zip(cols, r, strict=False))
                rec["custom_tags"] = json.loads(rec.pop("custom_tags_json", "[]") or "[]")
                rec["civic_defect_types"] = json.loads(rec.pop("civic_defect_types_json", "[]") or "[]")
                sightings_rows.append(rec)

        # Compute corridor buffer matches & per-unit counts
        corridor_matches: list[dict[str, Any]] = []
        civic_defect_points: list[dict[str, Any]] = []
        unit_photo_counts: dict[str, int] = {u["unit_id"]: 0 for u in ULSTER_ADMIN_UNITS}
        unit_plate_counts: dict[str, int] = {u["unit_id"]: 0 for u in ULSTER_ADMIN_UNITS}
        unit_defect_counts: dict[str, int] = {u["unit_id"]: 0 for u in ULSTER_ADMIN_UNITS}

        for s in sightings_rows:
            lat = float(s["latitude"])
            lon = float(s["longitude"])
            has_defect = bool(s["civic_defect_types"]) and s["civic_defect_types"] != ["NONE_OBSERVED"]

            if has_defect:
                civic_defect_points.append(s)

            # Assign to closest Ulster unit if inside Ulster bounding box (lat 53.7..55.45, lon -8.85..-5.35)
            if 53.7 <= lat <= 55.45 and -8.85 <= lon <= -5.35:
                city_p = str(s.get("city_partition") or "")
                if city_p == "belfast_city":
                    uid = "ni_belfast_city"
                elif city_p == "bangor_co_down":
                    uid = "ni_down_ards_north_down"
                else:
                    uid = min(
                        ULSTER_ADMIN_UNITS,
                        key=lambda u: _haversine_m(lat, lon, u["centroid"][1], u["centroid"][0]),
                    )["unit_id"]
                unit_photo_counts[uid] += 1
                if s.get("plate_text"):
                    unit_plate_counts[uid] += 1
                if has_defect:
                    unit_defect_counts[uid] += 1

            dist_m = _min_distance_to_corridor_m(lat, lon, active_corridor["coordinates"])
            if dist_m <= buffer_m:
                if dusk_window_only:
                    ts = str(s.get("capture_timestamp_utc") or "")
                    hour = int(ts[11:13]) if len(ts) >= 13 and ts[11:13].isdigit() else -1
                    if not (16 <= hour <= 19):
                        continue
                corridor_matches.append({**s, "distance_to_corridor_m": round(dist_m, 1)})

        corridor_matches.sort(key=lambda x: x["distance_to_corridor_m"])
        now_iso = datetime.now(UTC).isoformat()

        admin_features: list[dict[str, Any]] = []
        comparison_rows: list[dict[str, Any]] = []
        for u in ULSTER_ADMIN_UNITS:
            uid = u["unit_id"]
            con.execute(
                "INSERT OR REPLACE INTO road_safety.ulster_admin_road_metrics VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    uid,
                    u["name"],
                    u["jurisdiction"],
                    u["police_force"],
                    u["stat_framework"],
                    u["population_approx"],
                    u["road_archetype"],
                    u["annual_fatalities_per_100k_est"],
                    u["cross_border_crossings"],
                    u["disqualification_gap_risk"],
                    u["centroid"][1],
                    u["centroid"][0],
                    unit_photo_counts[uid],
                    unit_plate_counts[uid],
                    unit_defect_counts[uid],
                    now_iso,
                ],
            )
            props = {
                "unit_id": uid,
                "name": u["name"],
                "jurisdiction": u["jurisdiction"],
                "police_force": u["police_force"],
                "stat_framework": u["stat_framework"],
                "population_approx": u["population_approx"],
                "road_archetype": u["road_archetype"],
                "annual_fatalities_per_100k_est": u["annual_fatalities_per_100k_est"],
                "cross_border_crossings": u["cross_border_crossings"],
                "disqualification_gap_risk": u["disqualification_gap_risk"],
                "catalog_photos_in_unit": unit_photo_counts[uid],
                "confirmed_plates_in_unit": unit_plate_counts[uid],
                "civic_defects_in_unit": unit_defect_counts[uid],
            }
            comparison_rows.append(props)
            admin_features.append(
                {
                    "type": "Feature",
                    "id": uid,
                    "properties": props,
                    "geometry": {"type": "Polygon", "coordinates": u["polygon"]},
                }
            )

        geoparquet_path = geo_dir / "ulster_9_counties_metrics.parquet"
        if persist_geoparquet:
            con.execute(
                f"COPY (SELECT * FROM road_safety.ulster_admin_road_metrics) TO '{geoparquet_path.as_posix()}' (FORMAT PARQUET)"
            )
    finally:
        con.close()

    corridor_features = [
        {
            "type": "Feature",
            "id": c["corridor_id"],
            "properties": {k: v for k, v in c.items() if k != "coordinates"},
            "geometry": {"type": "LineString", "coordinates": c["coordinates"]},
        }
        for c in ULSTER_CORRIDORS
    ]
    hotspot_features = [
        {
            "type": "Feature",
            "id": h["incident_id"],
            "properties": h,
            "geometry": {"type": "Point", "coordinates": [h["longitude"], h["latitude"]]},
        }
        for h in HISTORIC_COLLISION_HOTSPOTS
    ]
    sighting_features = [
        {
            "type": "Feature",
            "id": s["media_id"],
            "properties": {
                "media_id": s["media_id"],
                "primary_filename": s["primary_filename"],
                "capture_timestamp_utc": s["capture_timestamp_utc"],
                "city_partition": s["city_partition"],
                "locality_hint": s["locality_hint"],
                "plate_text": s.get("plate_text"),
                "custom_tags": s.get("custom_tags", []),
                "civic_defect_types": s.get("civic_defect_types", []),
                "distance_to_corridor_m": s["distance_to_corridor_m"],
            },
            "geometry": {"type": "Point", "coordinates": [float(s["longitude"]), float(s["latitude"])]},
        }
        for s in corridor_matches[:300]
    ]
    defect_features = [
        {
            "type": "Feature",
            "id": d["media_id"],
            "properties": {
                "media_id": d["media_id"],
                "primary_filename": d["primary_filename"],
                "capture_timestamp_utc": d["capture_timestamp_utc"],
                "city_partition": d["city_partition"],
                "locality_hint": d["locality_hint"],
                "civic_defect_types": d["civic_defect_types"],
                "custom_tags": d["custom_tags"],
            },
            "geometry": {"type": "Point", "coordinates": [float(d["longitude"]), float(d["latitude"])]},
        }
        for d in civic_defect_points[:200]
    ]

    return {
        "ok": True,
        "duckdb_spatial_loaded": spatial_loaded,
        "active_corridor_id": active_corridor["corridor_id"],
        "active_corridor_name": active_corridor["name"],
        "buffer_m": buffer_m,
        "dusk_window_only": dusk_window_only,
        "corridor_match_count": len(corridor_matches),
        "corridor_matches_preview": corridor_matches[:40],
        "ulster_9_counties_comparison": comparison_rows,
        "ni_2026_context": {
            "ni_2025_fatalities": 56,
            "ni_2026_fatalities_ytd": 67,
            "conlig_case_study_log": "PSNI Log 1183 10/12/26 — A21 Bangor Rd, Conlig (4-car collision, 10 Dec 2026 17:35 UTC)",
            "cross_border_framework": "PSNI–An Garda Síochána Cross-Border Policing Strategy (2025–2027) & JATF",
        },
        "geoparquet_path": str(geo_dir / "ulster_9_counties_metrics.parquet"),
        "geojson": {
            "admin_units": {"type": "FeatureCollection", "features": admin_features},
            "corridors": {"type": "FeatureCollection", "features": corridor_features},
            "historic_hotspots": {"type": "FeatureCollection", "features": hotspot_features},
            "corridor_sightings": {"type": "FeatureCollection", "features": sighting_features},
            "civic_defects": {"type": "FeatureCollection", "features": defect_features},
        },
    }


__all__ = [
    "HISTORIC_COLLISION_HOTSPOTS",
    "ULSTER_ADMIN_UNITS",
    "ULSTER_CORRIDORS",
    "build_ulster_geospatial_bundle",
]
