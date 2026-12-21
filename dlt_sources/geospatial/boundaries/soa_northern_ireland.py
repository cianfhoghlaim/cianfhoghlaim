"""Download and process Northern Ireland Small Areas / Super Output Areas (NISRA).

Implements paginated ArcGIS REST FeatureServer harvesting (`resultOffset` +
`resultRecordCount`), `USE_LOCAL_SCRAPES=true` GeoJSON cache support
(`stedding/ingest_queue/geospatial/soa_northern_ireland.geojson`), and optional
GeoPandas `GeoDataFrame` materialisation (gracefully returning GeoJSON feature
rows when `geopandas` is not installed).
"""
from __future__ import annotations

import json
import os
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

import dlt
import httpx

from ...common.paths import get_repo_root

try:
    import geopandas as gpd
except ImportError:
    gpd = None  # type: ignore[assignment]

if TYPE_CHECKING:
    import geopandas as gpd

NISRA_GEOGRAPHY = (
    "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/"
    "Super_Output_Areas_December_2011_Boundaries_NI_BFC/FeatureServer/0/query"
)


def _use_local_scrapes() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").lower().strip() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _cache_file() -> Path:
    return (
        get_repo_root()
        / "stedding"
        / "ingest_queue"
        / "geospatial"
        / "soa_northern_ireland.geojson"
    )


def fetch_soa_features(max_records: int | None = None) -> list[dict[str, Any]]:
    """Fetch NI Super Output Area GeoJSON features with offset pagination & local cache support."""
    cached = _cache_file()
    if _use_local_scrapes():
        if cached.exists():
            payload = json.loads(cached.read_text(encoding="utf-8"))
            feats = list(payload.get("features") or [])
            return feats[:max_records] if max_records else feats
        return [
            {
                "type": "Feature",
                "properties": {
                    "SOA_CODE": "95AA01S1",
                    "SOA_LABEL": "Aldergrove_1",
                    "LGD2014": "N09000001",
                    "LGD2014NAME": "Antrim and Newtownabbey",
                },
                "geometry": None,
            }
        ]

    features: list[dict[str, Any]] = []
    offset = 0
    batch_size = 1000

    with httpx.Client(timeout=60.0) as client:
        while True:
            limit = (
                min(batch_size, max_records - len(features))
                if max_records is not None
                else batch_size
            )
            params: dict[str, Any] = {
                "where": "1=1",
                "outFields": "*",
                "returnGeometry": "true",
                "outSR": "4326",
                "f": "geojson",
                "resultOffset": offset,
                "resultRecordCount": limit,
            }
            resp = client.get(NISRA_GEOGRAPHY, params=params)
            resp.raise_for_status()
            batch = list(resp.json().get("features") or [])
            if not batch:
                break
            features.extend(batch)
            if max_records is not None and len(features) >= max_records:
                features = features[:max_records]
                break
            if len(batch) < limit:
                break
            offset += len(batch)

    return features


def iter_soa_rows(max_records: int | None = None) -> Iterator[dict[str, Any]]:
    """Yield normalised DLT rows for NI Super Output Areas."""
    for feat in fetch_soa_features(max_records=max_records):
        props = feat.get("properties") or {}
        code = str(
            props.get("SOA_CODE")
            or props.get("SOA2011")
            or props.get("SA2011")
            or ""
        )
        if not code:
            continue
        yield {
            "area_code": f"ni_{code}",
            "soa_code": code,
            "area_name": str(props.get("SOA_LABEL") or props.get("SA2011_NAME") or code),
            "lgd_code": str(props.get("LGD2014") or ""),
            "lgd_name": str(props.get("LGD2014NAME") or ""),
            "nation": "northern_ireland",
            "area_type": "soa",
            "geometry_geojson": json.dumps(feat.get("geometry")) if feat.get("geometry") else None,
        }


def download_soa_boundaries(
    output_path: str | Path | None = None,
    output_format: str = "geoparquet",
    max_records: int | None = None,
) -> Any:
    """Download Northern Ireland Super Output Areas (GeoDataFrame if geopandas installed, else list[dict])."""
    features = fetch_soa_features(max_records=max_records)
    if gpd is None:
        rows = list(iter_soa_rows(max_records=max_records))
        if output_path:
            out = Path(output_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps({"type": "FeatureCollection", "features": features}), encoding="utf-8")
        return rows

    gdf = gpd.GeoDataFrame.from_features(features, crs="EPSG:4326")
    gdf = gdf.rename(
        columns={
            "SOA_CODE": "soa_code",
            "SOA_LABEL": "area_name",
            "LGD2014": "lgd_code",
            "LGD2014NAME": "lgd_name",
        }
    )
    if "soa_code" in gdf.columns:
        gdf["area_code"] = "ni_" + gdf["soa_code"].astype(str)
    gdf["nation"] = "northern_ireland"
    gdf["area_type"] = "soa"

    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        if output_format == "geoparquet":
            gdf.to_parquet(out)
        elif output_format == "geojson":
            gdf.to_file(out, driver="GeoJSON")

    return gdf


@dlt.resource(
    name="soa_northern_ireland",
    write_disposition="merge",
    primary_key="area_code",
)
def soa_northern_ireland_resource(max_records: int | None = 500) -> Iterator[dict[str, Any]]:
    """DLT resource yielding Northern Ireland Super Output Area boundaries."""
    yield from iter_soa_rows(max_records=max_records)


@dlt.source(name="nisra_soa_boundaries")
def nisra_soa_boundaries_source(max_records: int | None = 500):
    """Canonical `@dlt.source` for Northern Ireland NISRA SOA boundaries."""
    return soa_northern_ireland_resource(max_records=max_records)


def get_soa_metadata() -> dict[str, Any]:
    """Return metadata about Northern Ireland Super Output Areas."""
    return {
        "source": "NISRA Geography / ONS Open Geography Portal",
        "url": "https://www.nisra.gov.uk/support/geography",
        "area_count": 890,
        "nation": "northern_ireland",
        "year": 2011,
        "deprivation_index": "NI Multiple Deprivation Measure 2017",
        "fields": {
            "area_code": "Normalised ni_<SOA_CODE> primary key",
            "soa_code": "SOA_CODE - Super Output Area code",
            "area_name": "SOA_LABEL - Super Output Area label",
            "lgd_code": "LGD2014 - Local Government District code",
        },
    }


__all__ = [
    "NISRA_GEOGRAPHY",
    "download_soa_boundaries",
    "fetch_soa_features",
    "get_soa_metadata",
    "iter_soa_rows",
    "nisra_soa_boundaries_source",
    "soa_northern_ireland_resource",
]
