"""DuckLake / DuckDB schema builder for tri-jurisdictional geospatial road risk.

Defines the four canonical namespaces (`ie`, `ni`, `eng`, `bi_shared`) and an
offline-safe `materialize_road_risk_duckdb()` builder wiring together:
- `open_feeds/` (6 offline-first feed families)
- `licence_gate` (fail-closed NC quarantine + mandatory attributions)
- `crs_and_h3` (native metre-CRS EPSG -> H3 Res 6-10 hierarchy)
- `structural_mask` (OSM/canopy + LiDAR DSM-DTM > 3.5m deck recovery)
- `road_physics` (slope + brake-lag, adverse camber, HGV KE, dilemma zone)
- `risk_scoring` (5-factor 15-min Expected Road-Harm Score, H3-only, zero PII)

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""
from __future__ import annotations

import importlib.util
import json
import sys
import types
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

ROAD_SAFETY_NAMESPACES: tuple[str, ...] = ("ie", "ni", "eng", "bi_shared")

TABLE_IE = "cianfhoghlaim_road_safety_ie"
TABLE_NI = "cianfhoghlaim_road_safety_ni"
TABLE_ENG = "cianfhoghlaim_road_safety_eng"
TABLE_BI_SHARED = "cianfhoghlaim_road_safety_bi_shared"

_HERE = Path(__file__).resolve().parent


def _import_sibling(alias: str, path: Path):
    if alias in sys.modules:
        return sys.modules[alias]
    spec = importlib.util.spec_from_file_location(alias, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load sibling module from {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[alias] = mod
    spec.loader.exec_module(mod)
    return mod


def _load_open_feeds():
    pkg_name = "cianchosaint_road_open_feeds"
    if pkg_name in sys.modules and hasattr(sys.modules[pkg_name], "fetch_elevation_lidar"):
        return sys.modules[pkg_name]
    pkg_dir = _HERE / "open_feeds"
    pkg = types.ModuleType(pkg_name)
    pkg.__path__ = [str(pkg_dir)]
    sys.modules[pkg_name] = pkg
    _import_sibling(f"{pkg_name}.fixtures", pkg_dir / "fixtures.py")
    _import_sibling(f"{pkg_name}.connectors", pkg_dir / "connectors.py")
    return _import_sibling(pkg_name, pkg_dir / "__init__.py")


@dataclass(frozen=True)
class RoadRiskMaterializationSummary:
    db_path: str
    namespaces: tuple[str, ...]
    counts_by_table: dict[str, int]
    entity_scope: str
    pii_columns_present: bool
    spatial_index_backend: str


def _create_tables(con: duckdb.DuckDBPyConnection) -> None:
    for tbl in (TABLE_IE, TABLE_NI, TABLE_ENG):
        con.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {tbl} (
                record_id VARCHAR PRIMARY KEY,
                jurisdiction VARCHAR NOT NULL,
                feed_family VARCHAR NOT NULL,
                dataset_key VARCHAR NOT NULL,
                licence_spdx VARCHAR NOT NULL,
                attribution_required VARCHAR NOT NULL,
                h3_res9 VARCHAR,
                h3_res8 VARCHAR,
                h3_res7 VARCHAR,
                h3_res6 VARCHAR,
                native_crs_epsg INTEGER NOT NULL,
                entity_scope VARCHAR NOT NULL,
                payload_json VARCHAR NOT NULL,
                ingested_at VARCHAR NOT NULL
            )
            """
        )

    con.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {TABLE_BI_SHARED} (
            h3_res9 VARCHAR NOT NULL,
            valid_ts VARCHAR NOT NULL,
            jurisdiction VARCHAR NOT NULL,
            h3_res8 VARCHAR NOT NULL,
            h3_res7 VARCHAR NOT NULL,
            h3_res6 VARCHAR NOT NULL,
            native_crs_epsg INTEGER NOT NULL,
            spatial_index_backend VARCHAR NOT NULL,
            elevation_mask_applied BOOLEAN NOT NULL,
            elevation_mask_method VARCHAR NOT NULL,
            signal_phasing_mode VARCHAR NOT NULL,
            dilemma_zone_width_m DOUBLE NOT NULL,
            hgv_energy_multiplier DOUBLE NOT NULL,
            exposure_score DOUBLE NOT NULL,
            kinematic_overrun_score DOUBLE NOT NULL,
            disruption_score DOUBLE NOT NULL,
            temporal_cohort_score DOUBLE NOT NULL,
            hospital_isolation_score DOUBLE NOT NULL,
            expected_road_harm_score DOUBLE NOT NULL,
            risk_band VARCHAR NOT NULL,
            missing_factors_json VARCHAR NOT NULL,
            entity_scope VARCHAR NOT NULL,
            osint_ceiling_enforced BOOLEAN NOT NULL,
            analyst_review_required BOOLEAN NOT NULL,
            PRIMARY KEY (h3_res9, valid_ts)
        )
        """
    )


def materialize_road_risk_duckdb(
    db_path: str | Path = ":memory:",
    *,
    local_only: bool = True,
    valid_ts: str | None = None,
) -> RoadRiskMaterializationSummary:
    """Materialize offline-safe tri-jurisdictional feeds & H3 risk rows into DuckDB."""
    crs_mod = _import_sibling("cianchosaint_road_crs_and_h3", _HERE / "crs_and_h3.py")
    mask_mod = _import_sibling("cianchosaint_road_structural_mask", _HERE / "structural_mask.py")
    phy_mod = _import_sibling("cianchosaint_road_physics", _HERE / "road_physics.py")
    risk_mod = _import_sibling("cianchosaint_road_risk_scoring", _HERE / "risk_scoring.py")
    feeds_mod = _load_open_feeds()

    ts = valid_ts or datetime.now(UTC).isoformat()

    batches = [
        feeds_mod.fetch_elevation_lidar(local_only=local_only),
        feeds_mod.fetch_roads_landuse(local_only=local_only),
        feeds_mod.fetch_weather_radar(local_only=local_only),
        feeds_mod.fetch_hydrology(local_only=local_only),
        feeds_mod.fetch_traffic_disruption(local_only=local_only),
        feeds_mod.fetch_collisions_demographics(local_only=local_only),
    ]

    con = duckdb.connect(str(db_path))
    try:
        _create_tables(con)

        # Route raw licensed records into per-jurisdiction tables
        seq = 0
        for batch in batches:
            for row in batch.rows:
                seq += 1
                jur = str(row.get("jurisdiction") or "BI_SHARED").upper()
                norm_jur = "ENG" if jur == "GB" else jur
                target_tbls = (
                    [TABLE_IE, TABLE_NI, TABLE_ENG]
                    if norm_jur == "BI_SHARED"
                    else [
                        TABLE_IE
                        if norm_jur == "IE"
                        else TABLE_NI
                        if norm_jur == "NI"
                        else TABLE_ENG
                    ]
                )
                epsg_jur = "IE" if norm_jur == "BI_SHARED" else norm_jur
                epsg = crs_mod.get_native_crs_epsg(epsg_jur)

                lat = row.get("lat")
                lon = row.get("lon")
                h3_vals = (None, None, None, None)
                if lat is not None and lon is not None:
                    hier = crs_mod.build_h3_hierarchy(float(lat), float(lon))
                    h3_vals = (hier.h3_res9, hier.h3_res8, hier.h3_res7, hier.h3_res6)

                risk_mod.assert_h3_only_no_pii({"entity_scope": risk_mod.ENTITY_SCOPE_H3, **row})
                rec_id = f"{batch.family}:{row.get('dataset_key')}:{seq}"
                payload_str = json.dumps(row, sort_keys=True)
                for tbl in target_tbls:
                    con.execute(
                        f"""
                        INSERT OR REPLACE INTO {tbl} VALUES (
                            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                        )
                        """,
                        [
                            rec_id,
                            norm_jur,
                            batch.family,
                            str(row["dataset_key"]),
                            str(row["licence_spdx"]),
                            str(row["attribution_required"]),
                            *h3_vals,
                            epsg,
                            risk_mod.ENTITY_SCOPE_H3,
                            payload_str,
                            ts,
                        ],
                    )

        # Build 3 canonical cross-border H3_HEXAGON demonstration corridor scores
        corridors = [
            ("IE", 53.4712, -9.7341, 80.0, 0.55, 0.72, 0.35, 0.65, 32.0, "gsi_lidar_1m", False),
            ("NI", 54.6140, -5.6800, 96.56, 0.68, 0.84, 0.60, 0.80, 22.0, "osni_dtm_10m", False),
            ("ENG", 51.7200, -0.2900, 96.56, 0.90, 0.78, 0.82, 0.55, 14.0, "os_terrain_50_asc", True),
        ]
        hgv_mult = phy_mod.compute_hgv_energy_multiplier(80.0, 100.0)
        backend_seen = "fallback_grid"

        for jur, lat, lon, speed_kmh, exp_n, kin_n, dis_n, tmp_n, hosp_m, dem_key, is_bridge in corridors:
            hier = crs_mod.build_h3_hierarchy(lat, lon)
            backend_seen = hier.backend
            epsg = crs_mod.get_native_crs_epsg(jur)
            mask_res = mask_mod.apply_dual_structural_mask(
                [
                    mask_mod.RoadProfileNode(0.0, 40.0),
                    mask_mod.RoadProfileNode(
                        50.0,
                        25.0 if is_bridge else 39.0,
                        osm_tags={"bridge": "yes"} if is_bridge else None,
                    ),
                    mask_mod.RoadProfileNode(100.0, 40.0),
                ],
                dem_source_key=dem_key,
            )
            mid_sample = mask_res.samples[1]
            dilemma = phy_mod.compute_amber_dilemma_zone(speed_kmh, jurisdiction=jur)
            score = risk_mod.compute_expected_road_harm_score(
                risk_mod.RoadHarmFactorInputs(
                    h3_res9=hier.h3_res9,
                    valid_ts=ts,
                    jurisdiction=jur,
                    exposure_hgv_ke_norm=exp_n,
                    kinematic_overrun_norm=kin_n,
                    disruption_norm=dis_n,
                    temporal_cohort_norm=tmp_n,
                    hospital_travel_minutes=hosp_m,
                )
            )
            con.execute(
                f"""
                INSERT OR REPLACE INTO {TABLE_BI_SHARED} VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    score.h3_res9,
                    score.valid_ts,
                    score.jurisdiction,
                    hier.h3_res8,
                    hier.h3_res7,
                    hier.h3_res6,
                    epsg,
                    hier.backend,
                    mid_sample.elevation_mask_applied,
                    mid_sample.elevation_mask_method,
                    dilemma.signal_phasing_mode,
                    dilemma.dilemma_zone_width_m,
                    hgv_mult,
                    score.exposure_score,
                    score.kinematic_overrun_score,
                    score.disruption_score,
                    score.temporal_cohort_score,
                    score.hospital_isolation_score,
                    score.expected_road_harm_score,
                    score.risk_band,
                    json.dumps(list(score.missing_factors)),
                    score.entity_scope,
                    score.osint_ceiling_enforced,
                    score.analyst_review_required,
                ],
            )

        counts = {
            tbl: int(con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
            for tbl in (TABLE_IE, TABLE_NI, TABLE_ENG, TABLE_BI_SHARED)
        }
        cols = {
            row[0].lower()
            for row in con.execute(f"DESCRIBE {TABLE_BI_SHARED}").fetchall()
        }
        pii_present = bool(cols.intersection(risk_mod.FORBIDDEN_PII_KEYS))
        return RoadRiskMaterializationSummary(
            db_path=str(db_path),
            namespaces=ROAD_SAFETY_NAMESPACES,
            counts_by_table=counts,
            entity_scope=risk_mod.ENTITY_SCOPE_H3,
            pii_columns_present=pii_present,
            spatial_index_backend=backend_seen,
        )
    finally:
        con.close()


__all__ = [
    "ROAD_SAFETY_NAMESPACES",
    "TABLE_BI_SHARED",
    "TABLE_ENG",
    "TABLE_IE",
    "TABLE_NI",
    "RoadRiskMaterializationSummary",
    "materialize_road_risk_duckdb",
]
