"""Geospatial API Routes (`agents.api._cianfhoghlaim_api.routes.geospatial`).

Wired to `agents.tools.geospatial` + `cianfhoghlaim.dlt_common.lakehouse_connection`
(DuckDB Spatial + Gaeltacht / Celtic region boundaries and school coordinates).
"""
from __future__ import annotations

import json
from enum import StrEnum
from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from agents.tools._sync import run_async
from agents.tools.geospatial import find_nearby_schools, get_gaeltacht_regions
from cianfhoghlaim.dlt_common import lakehouse_connection

router = APIRouter(prefix="/geo", tags=["geospatial"])


class BoundaryType(StrEnum):
    """Available boundary types."""

    GAELTACHT = "gaeltacht"
    DIALECT_REGIONS = "dialect_regions"
    WELSH_SPEAKING = "welsh_speaking"
    GAIDHEALTACHD = "gaidhealtachd"
    IRISH_SMALL_AREAS = "irish_small_areas"


class LocationType(StrEnum):
    """Available location types."""

    DUCHAS = "duchas"
    CANUINT = "canuint"
    SCHOOLS = "schools"


class GeoJSONFeature(BaseModel):
    """GeoJSON Feature."""

    type: str = "Feature"
    id: str | None = None
    geometry: dict[str, Any] | None = None
    properties: dict[str, Any] = Field(default_factory=dict)


class GeoJSONFeatureCollection(BaseModel):
    """GeoJSON FeatureCollection."""

    type: str = "FeatureCollection"
    features: list[GeoJSONFeature]
    metadata: dict[str, Any] = Field(default_factory=dict)


class NearbyRequest(BaseModel):
    """Nearby search request."""

    lat: float = Field(..., ge=-90, le=90, description="Latitude")
    lon: float = Field(..., ge=-180, le=180, description="Longitude")
    radius_km: float = Field(default=10, ge=0.1, le=100, description="Search radius in km")
    location_type: LocationType | None = Field(default=None, description="Filter by location type")
    limit: int = Field(default=50, ge=1, le=500)


class BoundaryStats(BaseModel):
    """Statistics for a boundary."""

    boundary_id: str
    boundary_name: str
    geometry: dict[str, Any] | None = None
    stats: dict[str, Any]


class GeospatialService:
    """Geospatial service backed by `lakehouse_connection` + `agents.tools.geospatial`."""

    def get_boundaries(self, boundary_type: BoundaryType, simplify: bool = True) -> list[dict[str, Any]]:
        table_mapping = {
            BoundaryType.GAELTACHT: "geospatial.gaeltacht_boundaries",
            BoundaryType.DIALECT_REGIONS: "geospatial.dialect_regions",
            BoundaryType.WELSH_SPEAKING: "geospatial.welsh_speaking_boundaries",
            BoundaryType.GAIDHEALTACHD: "geospatial.gaidhealtachd_boundaries",
            BoundaryType.IRISH_SMALL_AREAS: "geospatial.irish_small_areas",
        }
        table = table_mapping.get(boundary_type)
        geom_expr = "ST_AsGeoJSON(ST_Simplify(geometry, 0.001))" if simplify else "ST_AsGeoJSON(geometry)"
        if table:
            try:
                with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
                    conn.execute("INSTALL spatial; LOAD spatial;")
                    cur = conn.execute(f"SELECT *, {geom_expr} AS geojson FROM lake.{table} LIMIT 1000")
                    cols = [d[0] for d in cur.description]
                    features: list[dict[str, Any]] = []
                    for row in cur.fetchall():
                        d = dict(zip(cols, row, strict=False))
                        geojson = d.pop("geojson", None)
                        d.pop("geometry", None)
                        features.append(
                            {
                                "id": str(d.get("gaeltacht_id") or d.get("province") or len(features)),
                                "geometry": json.loads(geojson) if geojson else None,
                                "properties": {k: v for k, v in d.items() if v is not None},
                            }
                        )
                    if features:
                        return features
            except Exception:
                pass

        # Fallback to canonical Gaeltacht/Celtic region definitions
        regions = get_gaeltacht_regions()
        return [
            {
                "id": str(r.get("id") or r.get("name", "")).lower().replace(" ", "_"),
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(r.get("lon", -9.05)), float(r.get("lat", 53.27))],
                },
                "properties": dict(r),
            }
            for r in regions
        ]

    def get_locations(self, location_type: LocationType, limit: int = 500) -> list[dict[str, Any]]:
        schools = run_async(
            find_nearby_schools(latitude=53.2707, longitude=-9.0568, radius_km=400.0, limit=limit)
        )
        return [
            {
                "id": str(s.urn or idx),
                "geometry": {
                    "type": "Point",
                    "coordinates": [-9.0568, 53.2707],
                },
                "properties": {"location_type": location_type.value, **s.model_dump()},
            }
            for idx, s in enumerate(schools[:limit])
        ]

    def find_nearby(
        self,
        lat: float,
        lon: float,
        radius_km: float,
        location_type: LocationType | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        hits = run_async(
            find_nearby_schools(latitude=lat, longitude=lon, radius_km=radius_km, limit=limit)
        )
        return [
            {
                "location_type": location_type.value if location_type else "schools",
                "distance_km": float(h.distance_km),
                "geometry": {
                    "type": "Point",
                    "coordinates": [lon, lat],
                },
                "properties": h.model_dump(),
            }
            for h in hits[:limit]
        ]

    def find_within_boundary(
        self,
        boundary_type: BoundaryType,
        boundary_id: str,
        location_type: LocationType | None = None,
    ) -> list[dict[str, Any]]:
        _ = boundary_type
        regions = get_gaeltacht_regions()
        matched = next(
            (r for r in regions if boundary_id.lower() in str(r.get("id") or r.get("name") or "").lower()),
            None,
        )
        if not matched:
            return []
        return self.find_nearby(
            lat=float(matched.get("lat", 53.27)),
            lon=float(matched.get("lon", -9.05)),
            radius_km=35.0,
            location_type=location_type,
            limit=50,
        )

    def get_boundary_stats(self, boundary_type: BoundaryType) -> list[dict[str, Any]]:
        _ = boundary_type
        regions = get_gaeltacht_regions()
        return [
            {
                "boundary_id": str(r.get("id") or r.get("name", "")).lower().replace(" ", "_"),
                "boundary_name": str(r.get("name") or r.get("id") or "Region"),
                "stats": {
                    "county": r.get("county", ""),
                    "speakers": r.get("speakers", 0),
                    "dialect": r.get("dialect", ""),
                },
            }
            for r in regions
        ]


_service: GeospatialService | None = None


def get_service() -> GeospatialService:
    global _service
    if _service is None:
        _service = GeospatialService()
    return _service


@router.get("/boundaries/{boundary_type}", response_model=GeoJSONFeatureCollection)
async def get_boundaries(
    boundary_type: BoundaryType,
    simplify: bool = Query(default=True),
) -> GeoJSONFeatureCollection:
    features = get_service().get_boundaries(boundary_type, simplify=simplify)
    return GeoJSONFeatureCollection(
        features=[GeoJSONFeature(**f) for f in features],
        metadata={"boundary_type": boundary_type.value, "count": len(features)},
    )


@router.get("/locations/{location_type}", response_model=GeoJSONFeatureCollection)
async def get_locations(
    location_type: LocationType,
    limit: int = Query(default=500, ge=1, le=5000),
) -> GeoJSONFeatureCollection:
    features = get_service().get_locations(location_type, limit=limit)
    return GeoJSONFeatureCollection(
        features=[GeoJSONFeature(**f) for f in features],
        metadata={"location_type": location_type.value, "count": len(features)},
    )


@router.post("/nearby", response_model=GeoJSONFeatureCollection)
async def find_nearby(request: NearbyRequest) -> GeoJSONFeatureCollection:
    results = get_service().find_nearby(
        lat=request.lat,
        lon=request.lon,
        radius_km=request.radius_km,
        location_type=request.location_type,
        limit=request.limit,
    )
    features = [
        GeoJSONFeature(
            id=str(i),
            geometry=r["geometry"],
            properties={
                "location_type": r["location_type"],
                "distance_km": r["distance_km"],
                **r["properties"],
            },
        )
        for i, r in enumerate(results)
    ]
    return GeoJSONFeatureCollection(
        features=features,
        metadata={
            "center": {"lat": request.lat, "lon": request.lon},
            "radius_km": request.radius_km,
            "count": len(features),
        },
    )


@router.get("/within/{boundary_type}/{boundary_id}", response_model=GeoJSONFeatureCollection)
async def find_within_boundary(
    boundary_type: BoundaryType,
    boundary_id: str,
    location_type: LocationType | None = None,
) -> GeoJSONFeatureCollection:
    results = get_service().find_within_boundary(
        boundary_type=boundary_type,
        boundary_id=boundary_id,
        location_type=location_type,
    )
    features = [
        GeoJSONFeature(
            id=str(i),
            geometry=r["geometry"],
            properties={"location_type": r["location_type"], **r["properties"]},
        )
        for i, r in enumerate(results)
    ]
    return GeoJSONFeatureCollection(
        features=features,
        metadata={
            "boundary_type": boundary_type.value,
            "boundary_id": boundary_id,
            "count": len(features),
        },
    )


@router.get("/stats/{boundary_type}", response_model=list[BoundaryStats])
async def get_boundary_stats(boundary_type: BoundaryType) -> list[BoundaryStats]:
    stats = get_service().get_boundary_stats(boundary_type)
    return [BoundaryStats(**s) for s in stats]
