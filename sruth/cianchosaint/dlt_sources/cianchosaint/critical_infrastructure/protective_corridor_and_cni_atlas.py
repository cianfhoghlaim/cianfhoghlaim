"""Zero-CS-Degree Critical National Infrastructure (CNI) Protective Situational Atlas.

Provides:
1. Public-domain all-island CNI baseline across the 6 NIS2 / UK CNI sectors:
   ports, railways, electricity, water, gas/oil, and 5G/telecom landings
   (National Cyber Security Bill 2026 / CRU / CRR / NTA / ComReg / Ofcom / NCSC).
2. `build_protective_situational_atlas()` accepting PLAIN CSV text or YAML asset lists
   dropped in by policing/resilience staff with ZERO Python coding required.
3. Enforces `entity_scope == "H3_HEXAGON"` via `assert_h3_only_no_pii()`.

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""

from __future__ import annotations

import csv
import io
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from typing import Any

import dlt
import yaml

try:
    from ...road_safety.crs_and_h3 import (
        build_h3_hierarchy,
        get_native_crs_epsg,
        wgs84_to_native_metres,
    )
    from ...road_safety.risk_scoring import ENTITY_SCOPE_H3, assert_h3_only_no_pii
except ImportError:  # pragma: no cover
    from sruth.cianchosaint.dlt_sources.road_safety.crs_and_h3 import (
        build_h3_hierarchy,
        get_native_crs_epsg,
        wgs84_to_native_metres,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.risk_scoring import (
        ENTITY_SCOPE_H3,
        assert_h3_only_no_pii,
    )

PUBLIC_CNI_BASELINES: tuple[dict[str, Any], ...] = (
    {"asset_id": "ie_dublin_port", "asset_name": "Dublin Port Maritime Hub", "sector": "ports", "jurisdiction": "IE", "regulator": "Dept. of Transport / NTA", "lat": 53.3472, "lon": -6.2089},
    {"asset_id": "ie_port_of_cork", "asset_name": "Port of Cork (Ringaskiddy)", "sector": "ports", "jurisdiction": "IE", "regulator": "Dept. of Transport / NTA", "lat": 51.8325, "lon": -8.3235},
    {"asset_id": "ni_belfast_harbour", "asset_name": "Belfast Harbour Strategic Port", "sector": "ports", "jurisdiction": "NI", "regulator": "DfI / NCSC-UK CAF", "lat": 54.6165, "lon": -5.9080},
    {"asset_id": "ie_ni_enterprise_rail", "asset_name": "Dublin-Belfast Enterprise Rail Spine (Dundalk-Newry)", "sector": "railways", "jurisdiction": "IE", "regulator": "CRR / DfI", "lat": 54.0052, "lon": -6.4105},
    {"asset_id": "ie_eirgrid_north_south", "asset_name": "EirGrid / SONI North-South Interconnector Corridor", "sector": "electricity", "jurisdiction": "IE", "regulator": "CRU / Utility Regulator NI", "lat": 54.1780, "lon": -6.6820},
    {"asset_id": "ni_soni_castlereagh", "asset_name": "SONI Grid Operations Corridor (Belfast)", "sector": "electricity", "jurisdiction": "NI", "regulator": "Utility Regulator NI / NCSC-UK", "lat": 54.5790, "lon": -5.8930},
    {"asset_id": "ie_uisce_eireann_galway", "asset_name": "Uisce Éireann Regional Water Supply Zone (Galway)", "sector": "water", "jurisdiction": "IE", "regulator": "CRU", "lat": 53.2850, "lon": -9.0550},
    {"asset_id": "ni_water_silent_valley", "asset_name": "NI Water Strategic Supply Corridor", "sector": "water", "jurisdiction": "NI", "regulator": "Utility Regulator NI", "lat": 54.1320, "lon": -6.0010},
    {"asset_id": "ie_gni_gas_interconnector", "asset_name": "Gas Networks Ireland Interconnector Hub (Dublin/Moffat)", "sector": "gas_oil", "jurisdiction": "IE", "regulator": "CRU", "lat": 53.5550, "lon": -6.1050},
    {"asset_id": "ie_comreg_5g_subsea_nexus", "asset_name": "East-Coast Subsea & 5G Core Landing Zone", "sector": "telecoms_5g", "jurisdiction": "IE", "regulator": "ComReg", "lat": 53.3950, "lon": -6.1850},
)

# Default cross-sector cascading dependencies (source sector -> impacted downstream sectors)
SECTOR_CASCADE_GRAPH: dict[str, tuple[str, ...]] = {
    "electricity": ("water", "railways", "ports", "telecoms_5g", "gas_oil"),
    "telecoms_5g": ("ports", "railways", "electricity"),
    "gas_oil": ("electricity", "ports", "railways"),
    "water": ("ports", "electricity"),
    "ports": ("gas_oil", "electricity"),
    "railways": ("ports",),
}


@dlt.resource(name="public_all_island_cni_baseline", write_disposition="replace")
def public_all_island_cni_baseline_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield public-domain all-island CNI baseline metadata projected to H3."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for row in PUBLIC_CNI_BASELINES:
        epsg = get_native_crs_epsg(row["jurisdiction"])
        planar = wgs84_to_native_metres(row["lat"], row["lon"], epsg)
        h3 = build_h3_hierarchy(row["lat"], row["lon"])
        enriched = {
            **row,
            "entity_scope": ENTITY_SCOPE_H3,
            "native_crs_epsg": epsg,
            "easting_m": planar.easting_m,
            "northing_m": planar.northing_m,
            **h3.as_dict(),
            "ingested_at_utc": now,
        }
        assert_h3_only_no_pii(enriched)
        yield enriched


def _parse_no_code_dropin(raw_text: str, fmt: str = "csv") -> list[dict[str, Any]]:
    kind = fmt.strip().lower()
    if kind == "yaml":
        loaded = yaml.safe_load(raw_text)
        items = loaded.get("assets", loaded) if isinstance(loaded, dict) else loaded
        if not isinstance(items, list):
            msg = "YAML drop-in must be a list or contain an 'assets' list."
            raise ValueError(msg)
        return [dict(x) for x in items]
    if kind == "csv":
        reader = csv.DictReader(io.StringIO(raw_text.strip()))
        return [dict(row) for row in reader]
    msg = f"Unsupported drop-in format={fmt!r}; expected 'csv' or 'yaml'."
    raise ValueError(msg)


def build_protective_situational_atlas(
    *,
    dropin_text: str | None = None,
    dropin_format: str = "csv",
    active_road_epicentre_h3: Sequence[str] = (),
    active_5g_jamming_h3: Sequence[str] = (),
) -> dict[str, Any]:
    """Fuse public CNI baseline + optional zero-code CSV/YAML asset list into an H3 Atlas."""
    combined: list[dict[str, Any]] = list(PUBLIC_CNI_BASELINES)
    custom_count = 0
    if dropin_text and dropin_text.strip():
        custom_rows = _parse_no_code_dropin(dropin_text, fmt=dropin_format)
        for idx, row in enumerate(custom_rows):
            combined.append(
                {
                    "asset_id": str(row.get("asset_id") or f"custom_{idx + 1}"),
                    "asset_name": str(row.get("asset_name") or f"Custom Asset {idx + 1}").strip(),
                    "sector": str(row.get("sector", "electricity")).strip().lower(),
                    "jurisdiction": str(row.get("jurisdiction", "IE")).strip().upper(),
                    "regulator": str(row.get("regulator", "Internal Agency Overlay")).strip(),
                    "lat": float(row["lat"]),
                    "lon": float(row["lon"]),
                }
            )
            custom_count += 1

    road_set = set(active_road_epicentre_h3)
    rf_set = set(active_5g_jamming_h3)
    atlas_nodes: list[dict[str, Any]] = []
    present_sectors: set[str] = set()

    for row in combined:
        epsg = get_native_crs_epsg(row["jurisdiction"])
        planar = wgs84_to_native_metres(row["lat"], row["lon"], epsg)
        h3 = build_h3_hierarchy(row["lat"], row["lon"])
        sector = str(row["sector"]).lower()
        present_sectors.add(sector)
        colocated_road = h3.h3_res9 in road_set or h3.h3_res8 in road_set
        colocated_rf = h3.h3_res9 in rf_set or h3.h3_res8 in rf_set
        node = {
            **row,
            "entity_scope": ENTITY_SCOPE_H3,
            "native_crs_epsg": epsg,
            "easting_m": planar.easting_m,
            "northing_m": planar.northing_m,
            **h3.as_dict(),
            "downstream_cascade_sectors": list(SECTOR_CASCADE_GRAPH.get(sector, ())),
            "colocated_road_epicentre_alert": colocated_road,
            "colocated_5g_rf_anomaly": colocated_rf,
            "nis2_early_warning_hours": 24,
            "nis2_full_notification_hours": 72,
        }
        assert_h3_only_no_pii(node)
        atlas_nodes.append(node)

    cascade_edges = [
        {"from_sector": src, "impacts_sector": dst}
        for src in sorted(present_sectors)
        for dst in SECTOR_CASCADE_GRAPH.get(src, ())
        if dst in present_sectors
    ]

    return {
        "entity_scope": ENTITY_SCOPE_H3,
        "total_cni_assets": len(atlas_nodes),
        "custom_dropin_asset_count": custom_count,
        "sectors_covered": sorted(present_sectors),
        "cross_sector_cascade_edges": cascade_edges,
        "nis2_reporting_clock": {
            "early_warning_deadline_hours": 24,
            "incident_notification_deadline_hours": 72,
            "authority_ie": "NCSC Ireland (National Cyber Security Bill 2026) / CRU / CRR / NTA / ComReg",
            "authority_ni_uk": "NCSC-UK CAF / NICSC Belfast / Ofcom / DfI",
        },
        "assets": atlas_nodes,
        "zero_pii_enforced": True,
        "human_review_required": True,
    }


__all__ = [
    "PUBLIC_CNI_BASELINES",
    "SECTOR_CASCADE_GRAPH",
    "build_protective_situational_atlas",
    "public_all_island_cni_baseline_resource",
]
