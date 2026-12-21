"""Unified Geospatial & DuckDB Spatial Tools (`agents.tools.geospatial`).

Consolidates `spatial_query.py` (ADK functions) and `geospatial_tools.py`
(Agno `GeospatialTools` Toolkit) on top of `cianfhoghlaim.dlt_common.lakehouse_connection`
with graceful fallback when optional spatial boundary tables are not materialized locally.
"""
from __future__ import annotations

import contextlib
import json
import logging
import math
from typing import Any, Literal

from pydantic import BaseModel

from ._sync import run_async

logger = logging.getLogger(__name__)

try:
    from google.adk.tools import ToolContext
except ImportError:
    ToolContext = Any  # type: ignore[assignment,misc]

try:
    from agno.tools import Toolkit
except ImportError:

    class Toolkit:  # type: ignore[no-redef]
        def __init__(self, name: str = "toolkit", **_kwargs: Any) -> None:
            self.name = name

        def register(self, _fn: Any) -> None:
            pass


class AreaStatistics(BaseModel):
    """Statistics for a geographic area (LSOA, Data Zone, Small Area)."""

    area_code: str
    area_name: str
    nation: str
    school_count: int
    metrics: dict[str, float]
    deprivation_rank: int | None = None


class NearbySchool(BaseModel):
    """School near a geographic point."""

    urn: str
    school_name: str
    school_type: str
    distance_km: float
    nation: str
    postcode: str | None = None


class SpatialAggregation(BaseModel):
    """Aggregated statistics by geographic area."""

    aggregation_level: str
    areas: list[AreaStatistics]
    total_areas: int
    total_schools: int


def calculate_haversine_distance(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    """Compute great-circle distance in kilometers using the Haversine formula."""
    earth_radius_km = 6371.0
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(earth_radius_km * c, 2)


def _infer_nation_from_area_code(area_code: str) -> str:
    prefix = area_code[:1].upper() if area_code else ""
    return {
        "E": "england",
        "W": "wales",
        "S": "scotland",
        "N": "northern_ireland",
    }.get(prefix, "ireland" if area_code.isdigit() else "unknown")


async def query_by_area(
    area_code: str,
    metrics: list[str] | None = None,
    tool_context: ToolContext = None,
) -> AreaStatistics:
    """Query DuckLake (`lake.education.*`) for an LSOA / Data Zone / Small Area."""
    _ = tool_context
    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            with contextlib.suppress(Exception):
                conn.execute("LOAD spatial;")
            area_result = conn.execute(
                """
                SELECT area_code, area_name, nation
                FROM lake.education.boundaries
                WHERE area_code = ?
                LIMIT 1
                """,
                [area_code],
            ).fetchone()
            if area_result:
                school_count = int(
                    conn.execute(
                        """
                        SELECT COUNT(*)
                        FROM lake.education.establishments e
                        JOIN lake.education.boundaries b ON ST_Contains(b.geometry, e.geometry)
                        WHERE b.area_code = ?
                        """,
                        [area_code],
                    ).fetchone()[0]
                )
                if metrics:
                    m_rows = conn.execute(
                        "SELECT metric_name, metric_value FROM lake.education.area_statistics "
                        "WHERE area_code = ? AND metric_name = ANY(?)",
                        [area_code, metrics],
                    ).fetchall()
                else:
                    m_rows = conn.execute(
                        "SELECT metric_name, metric_value FROM lake.education.area_statistics "
                        "WHERE area_code = ?",
                        [area_code],
                    ).fetchall()
                dep = conn.execute(
                    "SELECT deprivation_rank FROM lake.education.deprivation_indices "
                    "WHERE area_code = ? LIMIT 1",
                    [area_code],
                ).fetchone()
                return AreaStatistics(
                    area_code=area_code,
                    area_name=str(area_result[1]),
                    nation=str(area_result[2]),
                    school_count=school_count,
                    metrics={str(r[0]): float(r[1]) for r in m_rows if r[1] is not None},
                    deprivation_rank=int(dep[0]) if dep and dep[0] is not None else None,
                )
    except Exception as exc:
        logger.debug("query_by_area DuckLake spatial table unavailable: %s", exc)

    return AreaStatistics(
        area_code=area_code,
        area_name="Unknown",
        nation=_infer_nation_from_area_code(area_code),
        school_count=0,
        metrics={},
    )


async def get_area_statistics(
    nation: str,
    aggregation_level: Literal["lsoa", "local_authority", "region"] = "local_authority",
    metric: str = "attainment_8",
    top_n: int = 10,
    order: Literal["asc", "desc"] = "desc",
    tool_context: ToolContext = None,
) -> SpatialAggregation:
    """Aggregate education statistics by geographic level across DuckLake."""
    _ = tool_context
    level_mapping = {
        "lsoa": ("boundaries", "area_code", "area_name"),
        "local_authority": ("local_authorities", "la_code", "la_name"),
        "region": ("regions", "region_code", "region_name"),
    }
    table, code_col, name_col = level_mapping.get(
        aggregation_level, ("boundaries", "area_code", "area_name")
    )
    sort_dir = "DESC" if order == "desc" else "ASC"

    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            with contextlib.suppress(Exception):
                conn.execute("LOAD spatial;")
            results = conn.execute(
                f"""
                SELECT
                    a.{code_col} AS area_code,
                    a.{name_col} AS area_name,
                    AVG(s.metric_value) AS avg_value,
                    COUNT(DISTINCT e.urn) AS school_count
                FROM lake.education.{table} a
                JOIN lake.education.establishments e ON ST_Contains(a.geometry, e.geometry)
                LEFT JOIN lake.education.school_statistics s
                    ON e.urn = s.urn AND s.metric_name = ?
                WHERE a.nation = ?
                GROUP BY a.{code_col}, a.{name_col}
                HAVING COUNT(DISTINCT e.urn) > 0
                ORDER BY avg_value {sort_dir} NULLS LAST
                LIMIT ?
                """,
                [metric, nation, top_n],
            ).fetchall()
            totals = conn.execute(
                f"""
                SELECT COUNT(DISTINCT a.{code_col}), COUNT(DISTINCT e.urn)
                FROM lake.education.{table} a
                JOIN lake.education.establishments e ON ST_Contains(a.geometry, e.geometry)
                WHERE a.nation = ?
                """,
                [nation],
            ).fetchone()
            areas = [
                AreaStatistics(
                    area_code=str(r[0]),
                    area_name=str(r[1]),
                    nation=nation,
                    school_count=int(r[3]),
                    metrics={metric: float(r[2])} if r[2] is not None else {},
                )
                for r in results
            ]
            return SpatialAggregation(
                aggregation_level=aggregation_level,
                areas=areas,
                total_areas=int(totals[0]) if totals else len(areas),
                total_schools=int(totals[1]) if totals else sum(a.school_count for a in areas),
            )
    except Exception as exc:
        logger.debug("get_area_statistics DuckLake spatial table unavailable: %s", exc)

    return SpatialAggregation(
        aggregation_level=aggregation_level,
        areas=[],
        total_areas=0,
        total_schools=0,
    )


async def find_nearby_schools(
    latitude: float,
    longitude: float,
    radius_km: float = 5.0,
    school_type: str | None = None,
    limit: int = 20,
    tool_context: ToolContext = None,
) -> list[NearbySchool]:
    """Find schools within `radius_km` of (`latitude`, `longitude`) via DuckLake Spatial."""
    _ = tool_context
    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            with contextlib.suppress(Exception):
                conn.execute("LOAD spatial;")
            query = """
                WITH location AS (SELECT ST_Point(?, ?) AS point)
                SELECT
                    e.urn,
                    e.school_name,
                    e.school_type,
                    ST_Distance(e.geometry, l.point) / 1000.0 AS distance_km,
                    e.nation,
                    e.postcode
                FROM lake.education.establishments e, location l
                WHERE ST_DWithin(e.geometry, l.point, ? * 1000.0)
            """
            params: list[Any] = [longitude, latitude, radius_km]
            if school_type:
                query += " AND LOWER(e.school_type) = LOWER(?)"
                params.append(school_type)
            query += " ORDER BY distance_km LIMIT ?"
            params.append(limit)
            rows = conn.execute(query, params).fetchall()
            return [
                NearbySchool(
                    urn=str(r[0]),
                    school_name=str(r[1]),
                    school_type=str(r[2]),
                    distance_km=round(float(r[3]), 2),
                    nation=str(r[4]),
                    postcode=str(r[5]) if r[5] else None,
                )
                for r in rows
            ]
    except Exception as exc:
        logger.debug("find_nearby_schools DuckLake spatial table unavailable: %s", exc)
        return []


async def get_deprivation_correlation(
    nation: str,
    metric: str,
    tool_context: ToolContext = None,
) -> dict[str, Any]:
    """Compute correlation between deprivation scores and education outcomes in DuckLake."""
    _ = tool_context
    correlation: float | None = None
    sample_size = 0
    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            row = conn.execute(
                """
                SELECT CORR(d.deprivation_score, s.metric_value), COUNT(*)
                FROM lake.education.deprivation_indices d
                JOIN lake.education.area_statistics s ON d.area_code = s.area_code
                WHERE d.nation = ? AND s.metric_name = ?
                  AND d.deprivation_score IS NOT NULL
                  AND s.metric_value IS NOT NULL
                """,
                [nation, metric],
            ).fetchone()
            if row:
                correlation = float(row[0]) if row[0] is not None else None
                sample_size = int(row[1] or 0)
    except Exception as exc:
        logger.debug("get_deprivation_correlation unavailable: %s", exc)

    if correlation is not None:
        strength = "weak" if abs(correlation) < 0.3 else ("moderate" if abs(correlation) < 0.7 else "strong")
        direction = "positive" if correlation > 0 else "negative"
    else:
        strength = "unknown"
        direction = "unknown"

    return {
        "correlation": correlation,
        "sample_size": sample_size,
        "strength": strength,
        "direction": direction,
        "interpretation": f"{strength.title()} {direction} correlation between {metric} and deprivation",
    }


_GAELTACHT_REGIONS: list[dict[str, Any]] = [
    {"id": "conamara", "name": "Conamara & Árainn", "county": "Galway", "name_ga": "Conamara & Árainn", "dialect": "connacht", "type": "fíor-ghaeltacht", "lat": 53.2707, "lon": -9.5000, "speakers": 21200},
    {"id": "gaoth_dobhair", "name": "Gaoth Dobhair & Na Rosa", "county": "Donegal", "name_ga": "Gaoth Dobhair & Na Rosa", "dialect": "ulster", "type": "fíor-ghaeltacht", "lat": 55.0550, "lon": -8.2450, "speakers": 24000},
    {"id": "corca_dhuibhne", "name": "Corca Dhuibhne & Uíbh Ráthach", "county": "Kerry", "name_ga": "Corca Dhuibhne & Uíbh Ráthach", "dialect": "munster", "type": "fíor-ghaeltacht", "lat": 52.1409, "lon": -10.2640, "speakers": 10000},
    {"id": "iorras", "name": "Iorras & Acaill", "county": "Mayo", "name_ga": "Iorras & Acaill", "dialect": "connacht", "type": "breac-ghaeltacht", "lat": 54.2200, "lon": -9.9800, "speakers": 8500},
    {"id": "muscrai", "name": "Múscraí & Oileán Chléire", "county": "Cork", "name_ga": "Múscraí & Oileán Chléire", "dialect": "munster", "type": "fíor-ghaeltacht", "lat": 51.9000, "lon": -9.1700, "speakers": 5800},
    {"id": "an_rinn", "name": "An Rinn & An Seanphobal", "county": "Waterford", "name_ga": "An Rinn & An Seanphobal", "dialect": "munster", "type": "fíor-ghaeltacht", "lat": 52.0550, "lon": -7.5850, "speakers": 1800},
    {"id": "rath_chairn", "name": "Ráth Chairn & Baile Ghib", "county": "Meath", "name_ga": "Ráth Chairn & Baile Ghib", "dialect": "connacht", "type": "fíor-ghaeltacht", "lat": 53.6100, "lon": -6.8800, "speakers": 1700},
]


def get_gaeltacht_regions(
    county: str | None = None,
    include_breac_gaeltacht: bool = True,
) -> list[dict[str, Any]]:
    """Return canonical Gaeltacht region metadata (filtered optionally by county)."""
    return [
        dict(r)
        for r in _GAELTACHT_REGIONS
        if (not county or county.lower() in str(r["county"]).lower())
        and (include_breac_gaeltacht or r["type"] == "fíor-ghaeltacht")
    ]


class GeospatialTools(Toolkit):
    """Agno toolkit for geospatial education queries backed by DuckLake Spatial."""

    def __init__(self, default_radius_km: float = 10.0, **_ignored: Any) -> None:
        super().__init__(name="geospatial")
        self.default_radius_km = default_radius_km
        self.register(self.search_schools_near)
        self.register(self.get_gaeltacht_areas)
        self.register(self.get_school_by_roll)
        self.register(self.get_regional_statistics)
        self.register(self.calculate_distance)

    def search_schools_near(
        self,
        latitude: float,
        longitude: float,
        radius_km: float = 10.0,
        school_type: str | None = None,
        irish_medium: bool | None = None,
        limit: int = 20,
    ) -> str:
        _ = irish_medium
        schools = run_async(
            find_nearby_schools(
                latitude=latitude,
                longitude=longitude,
                radius_km=radius_km or self.default_radius_km,
                school_type=school_type,
                limit=limit,
            )
        )
        return json.dumps([s.model_dump() for s in schools], indent=2, ensure_ascii=False)

    def get_gaeltacht_areas(
        self,
        county: str | None = None,
        include_breac_gaeltacht: bool = True,
    ) -> str:
        rows = [
            r
            for r in _GAELTACHT_REGIONS
            if (not county or county.lower() in r["county"].lower())
            and (include_breac_gaeltacht or r["type"] == "fíor-ghaeltacht")
        ]
        return json.dumps({"gaeltacht_areas": rows, "count": len(rows)}, indent=2, ensure_ascii=False)

    def get_school_by_roll(self, roll_number: str) -> str:
        try:
            from cianfhoghlaim.dlt_common import lakehouse_connection

            with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
                row = conn.execute(
                    "SELECT urn, school_name, school_type, nation, postcode "
                    "FROM lake.education.establishments WHERE UPPER(CAST(urn AS VARCHAR)) = UPPER(?) LIMIT 1",
                    [roll_number],
                ).fetchone()
                if row:
                    return json.dumps(
                        {
                            "roll_number": str(row[0]),
                            "school_name": str(row[1]),
                            "school_type": str(row[2]),
                            "nation": str(row[3]),
                            "postcode": str(row[4]),
                        },
                        indent=2,
                        ensure_ascii=False,
                    )
        except Exception:
            pass
        return json.dumps({"roll_number": roll_number, "found": False}, indent=2)

    def get_regional_statistics(
        self,
        region: str,
        metric: str = "enrollment",
        level: str | None = None,
    ) -> str:
        _ = level
        agg = run_async(
            get_area_statistics(nation=region.lower(), aggregation_level="region", metric=metric)
        )
        return json.dumps(agg.model_dump(), indent=2, ensure_ascii=False)

    def calculate_distance(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
    ) -> str:
        dist = calculate_haversine_distance(lat1, lon1, lat2, lon2)
        return json.dumps(
            {
                "distance_km": dist,
                "from": {"latitude": lat1, "longitude": lon1},
                "to": {"latitude": lat2, "longitude": lon2},
            },
            indent=2,
        )


__all__ = [
    "AreaStatistics",
    "GeospatialTools",
    "NearbySchool",
    "SpatialAggregation",
    "calculate_haversine_distance",
    "find_nearby_schools",
    "get_area_statistics",
    "get_deprivation_correlation",
    "get_gaeltacht_regions",
    "query_by_area",
]
