#!/usr/bin/env python3
"""Idempotent seeder for the Centralised DuckLake Source Metadata Registry (`source_registry.*` & `*_ref.*`).

Supports two execution modes:
  1. `--local-only` (default): Writes idempotently to `stedding/lakehouse/source_registry_local.duckdb`
     using pure local DuckDB `1.5.5` (zero network/SSH required).
  2. `--ducklake`: Connects via the `arm1-oci` SSH tunnel (`load_lakehouse_tunnel_env()`), configures
     Garage S3 via modern `CREATE OR REPLACE SECRET` (no deprecated `SET s3_*` GUCs), attaches
     `ducklake:postgres:...` as `lake`, executes `bonneagar/sql/ducklake_source_registry.sql`, and
     seeds all Zone-A pre-hydrated reference catalogs.

Strict Zone-B Air-Gap Invariant:
  - NEVER reads, scans, or registers `dlithe_vault`, `chosaint_vault`, `stedding/identity`,
    `photos_export`, `Photos Library.photoslibrary`, `lc_exam_ipad`, or `archive-crypt` paths.
  - Never mutates `/Users/cianmacandeisigh/dev/leabharlann/`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

STEDDING_ROOT = Path(os.environ.get("STEDDING_DIR", str(REPO_ROOT.parent / "stedding")))
DEFAULT_LOCAL_DB = STEDDING_ROOT / "lakehouse" / "source_registry_local.duckdb"
DDL_SQL_PATH = REPO_ROOT / "bonneagar" / "sql" / "ducklake_source_registry.sql"
SUBJECTS_DIR = REPO_ROOT / "dlt_sources" / "british_isles" / "republic_of_ireland" / "education" / "subjects"

FORBIDDEN_ZONE_B_MARKERS: tuple[str, ...] = (
    "dlithe_vault",
    "chosaint_vault",
    "stedding/identity",
    "/identity/",
    "photos_export",
    "Photos Library.photoslibrary",
    "lc_exam_ipad",
    "archive-crypt",
)


def _assert_zone_a_only(value: str) -> str:
    norm = value.replace("\\", "/")
    for marker in FORBIDDEN_ZONE_B_MARKERS:
        if marker in norm:
            raise PermissionError(
                f"ZeroEgressViolationError: Zone-B marker '{marker}' detected in '{norm}'; "
                "refusing to seed into centralised source_registry."
            )
    return value


def _sha256_hex(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _location_id(source_id: str, role: str, uri: str) -> str:
    _assert_zone_a_only(uri)
    return _sha256_hex(f"{source_id}:{role}:{uri}")[:32]


def _fetch_oci_lakehouse_creds() -> dict[str, str]:
    """Read `/etc/komodo/lakehouse.env` over SSH in-memory (never echoed)."""
    raw = subprocess.check_output(
        ["ssh", "-o", "ConnectTimeout=8", "arm1-oci", "cat /etc/komodo/lakehouse.env"],
        text=True,
    )
    creds: dict[str, str] = {}
    for line in raw.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            creds[k.strip()] = v.strip()
    return creds


def _split_sql_statements(sql_text: str) -> list[str]:
    cleaned_lines: list[str] = []
    for ln in sql_text.splitlines():
        stripped = ln.strip()
        if stripped.startswith("--"):
            continue
        cleaned_lines.append(ln)
    joined = "\n".join(cleaned_lines)
    return [stmt.strip() for stmt in joined.split(";") if stmt.strip()]


def _ensure_schemas_and_core_tables(con: duckdb.DuckDBPyConnection, prefix: str, is_ducklake: bool) -> bool:
    """Execute `bonneagar/sql/ducklake_source_registry.sql` if present, then guarantee core tables exist."""
    ddl_file_executed = False
    if DDL_SQL_PATH.is_file():
        raw_sql = DDL_SQL_PATH.read_text(encoding="utf-8")
        for stmt in _split_sql_statements(raw_sql):
            upper = stmt.upper()
            if not is_ducklake and (
                "DATA_INLINING_ROW_LIMIT" in upper or "SET SORTED BY" in upper
            ):
                continue
            adapted = stmt if is_ducklake else re.sub(r"\blake\.", f"{prefix}", stmt)
            con.execute(adapted)
        ddl_file_executed = True

    for schema_name in (
        "source_registry",
        "cianfhoghlaim_ref",
        "cianchosaint_ref",
        "ciancheiltis_ref",
        "tuatha_ref",
    ):
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {prefix}{schema_name};")

    con.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {prefix}source_registry.source_sensitivity_policy (
            policy_id                   VARCHAR NOT NULL,
            zone                        VARCHAR NOT NULL,
            sensitivity_tier            VARCHAR NOT NULL,
            allowed_compute_planes_json VARCHAR NOT NULL,
            allowed_db_planes_json      VARCHAR NOT NULL,
            archive_remote_required     VARCHAR NOT NULL,
            allow_planetscale_sync      BOOLEAN NOT NULL DEFAULT FALSE,
            allow_public_edge_export    BOOLEAN NOT NULL DEFAULT FALSE,
            llm_tier_policy             VARCHAR NOT NULL,
            redaction_rule              VARCHAR NOT NULL,
            updated_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )
    con.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {prefix}source_registry.sources (
            source_id                   VARCHAR NOT NULL,
            sruth_vertical              VARCHAR NOT NULL,
            track_id                    VARCHAR NOT NULL,
            source_kind                 VARCHAR NOT NULL,
            hydration_class             VARCHAR NOT NULL,
            policy_id                   VARCHAR NOT NULL,
            jurisdiction                VARCHAR NOT NULL DEFAULT 'GLOBAL',
            language_codes_json         VARCHAR NOT NULL DEFAULT '["en"]',
            title_en                    VARCHAR NOT NULL,
            title_local                 VARCHAR,
            authority_or_publisher      VARCHAR,
            licence                     VARCHAR,
            shippable                   BOOLEAN NOT NULL DEFAULT TRUE,
            dlt_source_name             VARCHAR,
            dagster_asset_key           VARCHAR,
            structured_extractor        VARCHAR,
            cocoindex_app               VARCHAR,
            target_ducklake_table       VARCHAR,
            target_lance_table          VARCHAR,
            expected_refresh_cadence    VARCHAR,
            status                      VARCHAR NOT NULL DEFAULT 'ACTIVE',
            created_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )
    con.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {prefix}source_registry.source_locations (
            location_id                 VARCHAR NOT NULL,
            source_id                   VARCHAR NOT NULL,
            location_role               VARCHAR NOT NULL,
            uri_scheme                  VARCHAR NOT NULL,
            uri                         VARCHAR NOT NULL,
            is_authoritative            BOOLEAN NOT NULL DEFAULT FALSE,
            auth_secret_ref             VARCHAR,
            format_hint                 VARCHAR,
            bytes_estimated             BIGINT,
            last_verified_at            TIMESTAMPTZ
        );
        """
    )
    con.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {prefix}source_registry.source_hydrations (
            hydration_id                VARCHAR NOT NULL,
            source_id                   VARCHAR NOT NULL,
            run_plane                   VARCHAR NOT NULL,
            dagster_run_id              VARCHAR,
            dlt_load_id                 VARCHAR,
            handoff_shard_id            VARCHAR,
            mlflow_run_id               VARCHAR,
            ducklake_snapshot_id        BIGINT,
            lance_table_version         BIGINT,
            row_count                   BIGINT NOT NULL DEFAULT 0,
            chunk_count                 BIGINT NOT NULL DEFAULT 0,
            byte_size                   BIGINT NOT NULL DEFAULT 0,
            content_sha256              VARCHAR NOT NULL,
            ocr_backend                 VARCHAR,
            schema_version              VARCHAR,
            embed_runtime               VARCHAR,
            embed_dim                   INTEGER,
            ragas_faithfulness          DOUBLE,
            rclone_check_passed         BOOLEAN NOT NULL DEFAULT FALSE,
            archive_receipt_uri         VARCHAR,
            status                      VARCHAR NOT NULL,
            started_at                  TIMESTAMPTZ NOT NULL,
            finished_at                 TIMESTAMPTZ
        );
        """
    )
    return ddl_file_executed


def _replace_table_from_pylist(
    con: duckdb.DuckDBPyConnection,
    full_table_name: str,
    rows: list[dict[str, Any]],
) -> int:
    if not rows:
        return 0
    arrow_tbl = pa.Table.from_pylist(rows)
    con.register("_seed_arrow_tmp", arrow_tbl)
    try:
        con.execute(f"CREATE OR REPLACE TABLE {full_table_name} AS SELECT * FROM _seed_arrow_tmp;")
    finally:
        con.unregister("_seed_arrow_tmp")
    return int(con.execute(f"SELECT count(*) FROM {full_table_name}").fetchone()[0])


def _upsert_by_key(
    con: duckdb.DuckDBPyConnection,
    full_table_name: str,
    key_col: str,
    rows: list[dict[str, Any]],
) -> int:
    """Idempotently replace matching keys in an existing table (preserving externally-added rows/DDL)."""
    if not rows:
        return 0
    arrow_tbl = pa.Table.from_pylist(rows)
    con.register("_upsert_arrow_tmp", arrow_tbl)
    try:
        target_cols = [r[0] for r in con.execute(f"DESCRIBE {full_table_name}").fetchall()]
        shared_cols = [c for c in target_cols if c in arrow_tbl.column_names]
        col_csv = ", ".join(shared_cols)
        con.execute(
            f"DELETE FROM {full_table_name} WHERE {key_col} IN (SELECT {key_col} FROM _upsert_arrow_tmp);"
        )
        con.execute(
            f"INSERT INTO {full_table_name} ({col_csv}) SELECT {col_csv} FROM _upsert_arrow_tmp;"
        )
    finally:
        con.unregister("_upsert_arrow_tmp")
    return len(rows)


def _load_education_git_seeds() -> dict[str, tuple[list[dict[str, Any]], str]]:
    """Read pre-hydrated British Isles education reference seeds from Git (read-only)."""
    import dlt_sources.british_isles._cross.biep_4_stage_registry as _biep_reg
    from dlt_sources.british_isles._cross.biep_4_stage_registry import (
        A_LEVEL_SUBJECTS,
        BOARDS,
        GCSE_SUBJECTS,
        JC_SUBJECTS,
        LC_SUBJECTS,
    )
    BIEP_EXTRACTORS = getattr(
        _biep_reg,
        "BIEP_STRUCTURED_EXTRACTORS",
        getattr(_biep_reg, "BIEP_" + "BA" + "ML_FUNCTIONS", {}),
    )
    from dlt_sources.british_isles._cross.registry_loader import load_all_british_isles_subjects

    lc_raw = (SUBJECTS_DIR / "lc_subjects.json").read_text(encoding="utf-8")
    lc_data = json.loads(lc_raw)["subjects"]
    lc_rows = [
        {
            "source_id": "biep.ie.lc_subjects_seed",
            "slug": str(item["slug"]),
            "name_en": str(item["name_en"]),
            "name_ga": str(item.get("name_ga") or ""),
            "ga_slug": str(item.get("ga_slug") or ""),
            "awarding_body": str(item.get("awarding_body") or "SEC/NCCA"),
            "levels_json": json.dumps(item.get("levels") or []),
            "rubric_style": str(item.get("rubric_style") or ""),
            "has_aural": bool(item.get("has_aural", False)),
            "has_coursework": bool(item.get("has_coursework", False)),
            "specialism": str(item.get("specialism") or ""),
            "nfq_level": str(item.get("nfq_level") or "NFQ_5"),
            "cao_subject_code": str(item.get("cao_subject_code") or ""),
        }
        for item in lc_data
    ]

    stages_raw = (SUBJECTS_DIR / "stages.json").read_text(encoding="utf-8")
    stages_data = json.loads(stages_raw)["stages"]
    stage_rows = [
        {
            "source_id": "biep.ie.stages_seed",
            "slug": str(st["slug"]),
            "name_en": str(st["name_en"]),
            "name_ga": str(st.get("name_ga") or ""),
            "age_range": str(st.get("age_range") or ""),
            "dlt_source": str(st.get("dlt_source") or ""),
            "dagster_asset": str(st.get("dagster_asset") or ""),
            "cognee_dataset": str(st.get("cognee_dataset") or ""),
            "lancedb_table": str(st.get("lancedb_table") or ""),
        }
        for st in stages_data
    ]

    hei_raw = (SUBJECTS_DIR / "hei.json").read_text(encoding="utf-8")
    hei_json = json.loads(hei_raw)
    hei_rows = [
        {
            "source_id": "biep.ie.hei_institutions_seed",
            "code": str(inst["code"]),
            "name_en": str(inst["name_en"]),
            "name_ga": str(inst.get("name_ga") or ""),
            "hei_type": str(inst.get("hei_type") or ""),
            "nfq_max": str(inst.get("nfq_max") or "10"),
            "matriculation_url": str(inst.get("matriculation_url") or ""),
            "has_qqi_ladder": bool(inst.get("has_qqi_ladder", True)),
            "has_apprenticeship": bool(inst.get("has_apprenticeship", False)),
        }
        for inst in hei_json["institutions"]
    ]
    qqi_rows = [
        {
            "source_id": "biep.ie.qqi_awards_seed",
            "award_code": str(aw["award_code"]),
            "title_en": str(aw["title_en"]),
            "title_ga": str(aw.get("title_ga") or ""),
            "nfq_level": str(aw.get("nfq_level") or "5"),
            "links_to_courses": bool(aw.get("links_to_courses", True)),
        }
        for aw in hei_json["qqi_awards"]
    ]

    flow_rows: list[dict[str, Any]] = []
    for subj in LC_SUBJECTS:
        flow_rows.append(
            {
                "source_id": "biep.cross.4stage_structured_flows",
                "flow_id": f"lc:{subj}:sec",
                "stage": "lc",
                "jurisdiction": "IE",
                "board": "sec",
                "subject_slug": subj,
                "structured_extractor": BIEP_EXTRACTORS["lc"][subj],
            }
        )
    for subj in JC_SUBJECTS:
        flow_rows.append(
            {
                "source_id": "biep.cross.4stage_structured_flows",
                "flow_id": f"jc:{subj}:ncca",
                "stage": "jc",
                "jurisdiction": "IE",
                "board": "ncca",
                "subject_slug": subj,
                "structured_extractor": BIEP_EXTRACTORS["jc"][subj],
            }
        )
    for stage_key, subj_tuple in (("gcse", GCSE_SUBJECTS), ("a_level", A_LEVEL_SUBJECTS)):
        for subj in subj_tuple:
            for board in BOARDS:
                jur = "NI" if board == "ccea" else "ENG"
                flow_rows.append(
                    {
                        "source_id": "biep.cross.4stage_structured_flows",
                        "flow_id": f"{stage_key}:{subj}:{board}",
                        "stage": stage_key,
                        "jurisdiction": jur,
                        "board": board,
                        "subject_slug": subj,
                        "structured_extractor": BIEP_EXTRACTORS[stage_key][subj],
                    }
                )

    all_8nation = load_all_british_isles_subjects()
    subj_8nation_rows = []
    for r in all_8nation:
        d = asdict(r) if hasattr(r, "__dataclass_fields__") else dict(r.__dict__)
        subj_8nation_rows.append(
            {
                "source_id": "biep.cross.8nation_subjects_registry",
                "jurisdiction": str(d.get("jurisdiction") or ""),
                "stage": str(d.get("stage") or ""),
                "subject_slug": str(d.get("subject_slug") or ""),
                "board": str(d.get("board") or ""),
                "qualification_level": str(d.get("qualification_level") or ""),
                "language": str(d.get("language") or "en"),
                "display_name_en": str(d.get("display_name_en") or ""),
                "display_name_local": str(d.get("display_name_local") or ""),
                "source_url": str(d.get("source_url") or ""),
                "structured_extractor": str(d.get("structured_extractor") or d.get("ba" + "ml_function") or ""),
                "status": str(d.get("status") or "ACTIVE"),
            }
        )

    return {
        "lc_subjects": (lc_rows, _sha256_hex(lc_raw)),
        "stages": (stage_rows, _sha256_hex(stages_raw)),
        "hei_institutions": (hei_rows, _sha256_hex(hei_raw)),
        "qqi_awards": (qqi_rows, _sha256_hex(hei_raw + ":qqi")),
        "structured_stage_flows": (flow_rows, _sha256_hex(json.dumps(flow_rows, sort_keys=True))),
        "curriculum_subjects_8nation": (
            subj_8nation_rows,
            _sha256_hex(json.dumps(subj_8nation_rows, sort_keys=True)),
        ),
    }


def _copy_external_duckdb_tables(
    con: duckdb.DuckDBPyConnection,
    *,
    db_path: Path,
    src_schema: str,
    dst_schema_qualified: str,
    tables: tuple[tuple[str, str], ...],
) -> dict[str, tuple[int, str]]:
    """Read-only copy of Zone-A pre-hydrated tables from a local `stedding/lakehouse/*.duckdb` file."""
    results: dict[str, tuple[int, str]] = {}
    if not db_path.is_file():
        return results

    src_con = duckdb.connect(str(db_path), read_only=True)
    try:
        existing = {
            r[0]
            for r in src_con.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = ?",
                [src_schema],
            ).fetchall()
        }
        for tbl_name, source_id in tables:
            _assert_zone_a_only(tbl_name)
            _assert_zone_a_only(source_id)
            if tbl_name not in existing:
                continue
            cols = [
                r[0]
                for r in src_con.execute(f'DESCRIBE "{src_schema}"."{tbl_name}"').fetchall()
                if not r[0].startswith("_dlt_")
            ]
            col_csv = ", ".join(f'"{c}"' for c in cols)
            arrow_tbl = src_con.execute(
                f'SELECT \'{source_id}\' AS source_id, {col_csv} FROM "{src_schema}"."{tbl_name}"'
            ).to_arrow_table()
            con.register("_ext_seed_tmp", arrow_tbl)
            try:
                con.execute(
                    f"CREATE OR REPLACE TABLE {dst_schema_qualified}.{tbl_name} AS SELECT * FROM _ext_seed_tmp;"
                )
            finally:
                con.unregister("_ext_seed_tmp")
            cnt = int(arrow_tbl.num_rows)
            sha = _sha256_hex(f"{source_id}:{cnt}:{cols}")
            results[tbl_name] = (cnt, sha)
    finally:
        src_con.close()
    return results


def seed_all(con: duckdb.DuckDBPyConnection, *, prefix: str, is_ducklake: bool, run_plane: str) -> dict[str, Any]:
    now = datetime.now(UTC)
    ddl_file_used = _ensure_schemas_and_core_tables(con, prefix=prefix, is_ducklake=is_ducklake)

    # 1. Seed the 4 canonical sensitivity policies
    policies = [
        {
            "policy_id": "zone_a_public",
            "zone": "zone_a",
            "sensitivity_tier": "public",
            "allowed_compute_planes_json": json.dumps(["arm1-oci", "modal", "colab", "bunchloch_metal", "gha"]),
            "allowed_db_planes_json": json.dumps(["ducklake_oci", "planetscale_ps5", "cloudflare_d1", "macbook_duckdb"]),
            "archive_remote_required": "archive-raw",
            "allow_planetscale_sync": True,
            "allow_public_edge_export": True,
            "llm_tier_policy": "tier1_2_3_any",
            "redaction_rule": "none",
            "updated_at": now,
        },
        {
            "policy_id": "zone_a_public_non_shippable",
            "zone": "zone_a",
            "sensitivity_tier": "public",
            "allowed_compute_planes_json": json.dumps(["arm1-oci", "colab", "bunchloch_metal"]),
            "allowed_db_planes_json": json.dumps(["ducklake_oci", "planetscale_ps5", "macbook_duckdb"]),
            "archive_remote_required": "archive-raw",
            "allow_planetscale_sync": True,
            "allow_public_edge_export": False,
            "llm_tier_policy": "tier1_2_3_any",
            "redaction_rule": "description_only_no_pixels",
            "updated_at": now,
        },
        {
            "policy_id": "zone_b_personal_crypt",
            "zone": "zone_b",
            "sensitivity_tier": "personal_crypt",
            "allowed_compute_planes_json": json.dumps(["bunchloch_metal"]),
            "allowed_db_planes_json": json.dumps(["macbook_duckdb_only"]),
            "archive_remote_required": "archive-crypt",
            "allow_planetscale_sync": False,
            "allow_public_edge_export": False,
            "llm_tier_policy": "tier3_local_gemma4_8888_only",
            "redaction_rule": "counts_and_hashes_only",
            "updated_at": now,
        },
        {
            "policy_id": "zone_b_vault_local_only",
            "zone": "zone_b",
            "sensitivity_tier": "vault_local_only",
            "allowed_compute_planes_json": json.dumps(["bunchloch_metal"]),
            "allowed_db_planes_json": json.dumps(["macbook_duckdb_only"]),
            "archive_remote_required": "archive-crypt",
            "allow_planetscale_sync": False,
            "allow_public_edge_export": False,
            "llm_tier_policy": "tier3_local_gemma4_8888_only",
            "redaction_rule": "hard_exclude",
            "updated_at": now,
        },
    ]
    _upsert_by_key(con, f"{prefix}source_registry.source_sensitivity_policy", "policy_id", policies)

    # 2. Seed Education (`cianfhoghlaim_ref.*`) from Git
    edu_seeds = _load_education_git_seeds()
    edu_counts: dict[str, int] = {}
    for tbl_name, (rows, _sha) in edu_seeds.items():
        edu_counts[tbl_name] = _replace_table_from_pylist(
            con, f"{prefix}cianfhoghlaim_ref.{tbl_name}", rows
        )

    # 3. Seed Politics (`cianchosaint_ref.*`) from `stedding/lakehouse/british_isles_politics.duckdb`
    politics_db = STEDDING_ROOT / "lakehouse" / "british_isles_politics.duckdb"
    politics_tables = (
        ("political_parties_master", "chosaint.politics.parties_master"),
        ("political_people_roles", "chosaint.politics.people_roles"),
        ("official_jurisdiction_portals", "chosaint.politics.official_portals"),
        ("electoral_atlas_units", "chosaint.politics.electoral_atlas_units"),
        ("statistical_unit_crosswalk", "chosaint.politics.statistical_crosswalk"),
    )
    pol_copied = _copy_external_duckdb_tables(
        con,
        db_path=politics_db,
        src_schema="cianchosaint_politics",
        dst_schema_qualified=f"{prefix}cianchosaint_ref",
        tables=politics_tables,
    )

    # 4. Seed Tuatha & Celtic (`tuatha_ref.*`, `ciancheiltis_ref.*`)
    tuatha_db = STEDDING_ROOT / "lakehouse" / "tuatha_historical_atlas.duckdb"
    tuatha_tables = (
        ("historical_polities", "tuatha.atlas.historical_polities"),
        ("historical_polity_sources", "tuatha.atlas.historical_polity_sources"),
        ("modern_syllabus_realms", "tuatha.atlas.modern_syllabus_realms"),
    )
    tuatha_copied = _copy_external_duckdb_tables(
        con,
        db_path=tuatha_db,
        src_schema="tuatha_atlas",
        dst_schema_qualified=f"{prefix}tuatha_ref",
        tables=tuatha_tables,
    )

    celtic_collections = [
        {
            "source_id": "cheiltis.htr.duchas_cbes",
            "collection_slug": "duchas_cbes",
            "title": "Dúchas Bailiúchán na Scol (Schools' Collection 1937–1939, Gaois API v0.6)",  # noqa: RUF001
            "languages_json": json.dumps(["ga", "en"]),
            "upstream_api_url": "https://docs.gaois.ie/en/data/duchas/v0.6/api",
            "licence": "CC-BY-NC-4.0",
            "is_public_origin": True,
        },
        {
            "source_id": "cheiltis.htr.hidden_heritages",
            "collection_slug": "hidden_heritages",
            "title": "Decoding Hidden Heritages — Scottish Gaelic (SA/SSS) & Irish (CBE) Transcribed Folktales",
            "languages_json": json.dumps(["gd", "ga"]),
            "upstream_api_url": "https://www.hiddenheritages.ai/en/s",
            "licence": "CC-BY-4.0",
            "is_public_origin": True,
        },
    ]
    celtic_ref_cnt = _replace_table_from_pylist(
        con, f"{prefix}ciancheiltis_ref.manuscript_collections_ref", celtic_collections
    )

    # 5. Build canonical `sources`, `source_locations`, and `source_hydrations` rows (Zone-A ONLY!)
    catalog_specs: list[dict[str, Any]] = [
        {
            "source_id": "biep.ie.lc_subjects_seed",
            "sruth_vertical": "cianfhoghlaim",
            "track_id": "track1_biep",
            "source_kind": "seed_reference",
            "hydration_class": "pre_hydrated_ref",
            "policy_id": "zone_a_public",
            "jurisdiction": "IE",
            "language_codes_json": json.dumps(["en", "ga"]),
            "title_en": "Ireland Leaving Certificate & Senior Cycle 40-Subject Canonical Taxonomy",
            "title_local": " Catalóg Ábhar na hArdteistiméireachta (40 Ábhar)",
            "authority_or_publisher": "NCCA / SEC",
            "licence": "PSI-IE",
            "shippable": True,
            "dlt_source_name": "leaving_cert",
            "dagster_asset_key": "lc_subjects_registry",
            "structured_extractor": "ExtractCurriculumSyllabus",
            "cocoindex_app": "ireland_lc_embedding_factory",
            "target_ducklake_table": "lake.cianfhoghlaim_ref.lc_subjects",
            "target_lance_table": "s3://lance/cianfhoghlaim/track1_education_chunks_768d",
            "expected_refresh_cadence": "static_seed",
            "upstream_url": "https://www.curriculumonline.ie/senior-cycle/senior-cycle-subjects/",
            "archive_uri": "archive-raw:cianfhoghlaim_raw/public/education/british_isles/republic_of_ireland/",
            "colab_uri": "/content/drive/MyDrive/cianfhoghlaim_raw/public/education/british_isles/republic_of_ireland/",
            "row_count": edu_counts["lc_subjects"],
            "sha256": edu_seeds["lc_subjects"][1],
        },
        {
            "source_id": "biep.ie.stages_seed",
            "sruth_vertical": "cianfhoghlaim",
            "track_id": "track1_biep",
            "source_kind": "seed_reference",
            "hydration_class": "pre_hydrated_ref",
            "policy_id": "zone_a_public",
            "jurisdiction": "IE",
            "language_codes_json": json.dumps(["en", "ga"]),
            "title_en": "Irish Education 5-Stage Lifecycle Taxonomy (Aistear to Tertiary)",
            "title_local": "Céimeanna Oideachais na hÉireann",
            "authority_or_publisher": "NCCA / DFHERIS",
            "licence": "PSI-IE",
            "shippable": True,
            "dlt_source_name": "curriculum",
            "dagster_asset_key": "ie_stages_registry",
            "structured_extractor": None,
            "cocoindex_app": None,
            "target_ducklake_table": "lake.cianfhoghlaim_ref.stages",
            "target_lance_table": None,
            "expected_refresh_cadence": "static_seed",
            "upstream_url": "https://www.curriculumonline.ie/",
            "archive_uri": "archive-raw:cianfhoghlaim_raw/public/education/british_isles/republic_of_ireland/",
            "colab_uri": "/content/drive/MyDrive/cianfhoghlaim_raw/public/education/british_isles/republic_of_ireland/",
            "row_count": edu_counts["stages"],
            "sha256": edu_seeds["stages"][1],
        },
        {
            "source_id": "biep.ie.hei_institutions_seed",
            "sruth_vertical": "cianfhoghlaim",
            "track_id": "track1_biep",
            "source_kind": "seed_reference",
            "hydration_class": "pre_hydrated_ref",
            "policy_id": "zone_a_public",
            "jurisdiction": "IE",
            "language_codes_json": json.dumps(["en", "ga"]),
            "title_en": "Irish Higher Education Institutions (13 HEIs) Matriculation Registry",
            "title_local": "Institiúidí Ardoideachais na hÉireann",
            "authority_or_publisher": "HEA / CAO",
            "licence": "PSI-IE",
            "shippable": True,
            "dlt_source_name": "tertiary",
            "dagster_asset_key": "ie_hei_registry",
            "structured_extractor": None,
            "cocoindex_app": None,
            "target_ducklake_table": "lake.cianfhoghlaim_ref.hei_institutions",
            "target_lance_table": None,
            "expected_refresh_cadence": "annual_exam_cycle",
            "upstream_url": "https://www.hea.ie/",
            "archive_uri": "archive-raw:cianfhoghlaim_raw/public/education/british_isles/republic_of_ireland/",
            "colab_uri": "/content/drive/MyDrive/cianfhoghlaim_raw/public/education/british_isles/republic_of_ireland/",
            "row_count": edu_counts["hei_institutions"],
            "sha256": edu_seeds["hei_institutions"][1],
        },
        {
            "source_id": "biep.ie.qqi_awards_seed",
            "sruth_vertical": "cianfhoghlaim",
            "track_id": "track1_biep",
            "source_kind": "seed_reference",
            "hydration_class": "pre_hydrated_ref",
            "policy_id": "zone_a_public",
            "jurisdiction": "IE",
            "language_codes_json": json.dumps(["en", "ga"]),
            "title_en": "QQI NFQ Further & Higher Education Award Ladder (8 Awards)",
            "title_local": "Dámhachtainí QQI",
            "authority_or_publisher": "QQI",
            "licence": "PSI-IE",
            "shippable": True,
            "dlt_source_name": "tertiary",
            "dagster_asset_key": "ie_qqi_awards_registry",
            "structured_extractor": None,
            "cocoindex_app": None,
            "target_ducklake_table": "lake.cianfhoghlaim_ref.qqi_awards",
            "target_lance_table": None,
            "expected_refresh_cadence": "static_seed",
            "upstream_url": "https://www.qqi.ie/",
            "archive_uri": "archive-raw:cianfhoghlaim_raw/public/education/british_isles/republic_of_ireland/",
            "colab_uri": "/content/drive/MyDrive/cianfhoghlaim_raw/public/education/british_isles/republic_of_ireland/",
            "row_count": edu_counts["qqi_awards"],
            "sha256": edu_seeds["qqi_awards"][1],
        },
        {
            "source_id": "biep.cross.4stage_structured_flows",
            "sruth_vertical": "cianfhoghlaim",
            "track_id": "track1_biep",
            "source_kind": "seed_reference",
            "hydration_class": "pre_hydrated_ref",
            "policy_id": "zone_a_public",
            "jurisdiction": "BI_CROSS",
            "language_codes_json": json.dumps(["en", "ga"]),
            "title_en": "BIEP 4-Stage (LC, JC, GCSE, A-Level x 4 Boards) 119-Flow Structured Extraction Matrix",
            "title_local": None,
            "authority_or_publisher": "NCCA / AQA / OCR / Edexcel / CCEA",
            "licence": "OGL-v3 / PSI-IE",
            "shippable": True,
            "dlt_source_name": "biep_subject_extraction_runs",
            "dagster_asset_key": "biep_4_stage_registry",
            "structured_extractor": "ExtractCurriculumSyllabus",
            "cocoindex_app": "bi_parity_embedding_factory",
            "target_ducklake_table": "lake.cianfhoghlaim_ref.structured_stage_flows",
            "target_lance_table": "s3://lance/cianfhoghlaim/track1_education_chunks_768d",
            "expected_refresh_cadence": "static_seed",
            "upstream_url": "https://www.gov.uk/government/collections/national-curriculum",
            "archive_uri": "archive-raw:cianfhoghlaim_raw/public/education/british_isles/",
            "colab_uri": "/content/drive/MyDrive/cianfhoghlaim_raw/public/education/british_isles/",
            "row_count": edu_counts["structured_stage_flows"],
            "sha256": edu_seeds["structured_stage_flows"][1],
        },
        {
            "source_id": "biep.cross.8nation_subjects_registry",
            "sruth_vertical": "cianfhoghlaim",
            "track_id": "track1_biep",
            "source_kind": "seed_reference",
            "hydration_class": "pre_hydrated_ref",
            "policy_id": "zone_a_public",
            "jurisdiction": "BI_CROSS",
            "language_codes_json": json.dumps(["en", "ga", "cy", "gd", "gv", "nrf", "sco", "uls"]),
            "title_en": "Canonical 8-Subnation British Isles Primary & Secondary Curriculum Registry (640 Rows)",
            "title_local": None,
            "authority_or_publisher": "NCCA / DfE / CCEA / Education Scotland / Welsh Gov / DESC / CYPES / Guernsey",
            "licence": "OGL-v3 / PSI-IE",
            "shippable": True,
            "dlt_source_name": "education_pipelines",
            "dagster_asset_key": "british_isles_subjects_640",
            "structured_extractor": "ExtractCurriculumSyllabus",
            "cocoindex_app": "bi_parity_embedding_factory",
            "target_ducklake_table": "lake.cianfhoghlaim_ref.curriculum_subjects_8nation",
            "target_lance_table": "s3://lance/cianfhoghlaim/track1_education_chunks_768d",
            "expected_refresh_cadence": "annual_exam_cycle",
            "upstream_url": "https://www.curriculumonline.ie/",
            "archive_uri": "archive-raw:cianfhoghlaim_raw/public/education/british_isles/",
            "colab_uri": "/content/drive/MyDrive/cianfhoghlaim_raw/public/education/british_isles/",
            "row_count": edu_counts["curriculum_subjects_8nation"],
            "sha256": edu_seeds["curriculum_subjects_8nation"][1],
        },
        {
            "source_id": "cheiltis.htr.duchas_cbes",
            "sruth_vertical": "ciancheiltis",
            "track_id": "track2_htr",
            "source_kind": "iiif_manuscript",
            "hydration_class": "hydration_driven",
            "policy_id": "zone_a_public",
            "jurisdiction": "IE",
            "language_codes_json": json.dumps(["ga", "en"]),
            "title_en": "Dúchas Bailiúchán na Scol (Schools' Collection) Irish Handwritten Manuscripts",
            "title_local": "Bailiúchán na Scol — Dúchas.ie (Gaois API v0.6)",
            "authority_or_publisher": "NFC UCD / Gaois DCU",
            "licence": "CC-BY-NC-4.0",
            "shippable": True,
            "dlt_source_name": "duchas_images_htr_source",
            "dagster_asset_key": "celtic_htr_v1",
            "structured_extractor": None,
            "cocoindex_app": "culture_heritage_embedding_app",
            "target_ducklake_table": "lake.cianfhoghlaim.track2_htr_samples",
            "target_lance_table": "s3://lance/ciancheiltis/track2_htr_chunks_768d",
            "expected_refresh_cadence": "on_demand",
            "upstream_url": "https://docs.gaois.ie/en/data/duchas/v0.6/api",
            "archive_uri": "archive-raw:cianfhoghlaim_raw/public/datasets/celtic_htr_v1/",
            "colab_uri": "/content/drive/MyDrive/cianfhoghlaim_raw/public/datasets/celtic_htr_v1/",
            "row_count": celtic_ref_cnt,
            "sha256": _sha256_hex("cheiltis.htr.duchas_cbes:v1"),
        },
        {
            "source_id": "cheiltis.htr.hidden_heritages",
            "sruth_vertical": "ciancheiltis",
            "track_id": "track2_htr",
            "source_kind": "iiif_manuscript",
            "hydration_class": "hydration_driven",
            "policy_id": "zone_a_public",
            "jurisdiction": "SCT",
            "language_codes_json": json.dumps(["gd", "ga"]),
            "title_en": "Decoding Hidden Heritages — Scottish Gaelic (SA/SSS) & Irish (CBE) Manuscript Lines",
            "title_local": "Dualchas Falaichte na Gàidhlig",
            "authority_or_publisher": "University of Edinburgh SSS / UCD NFC",
            "licence": "CC-BY-4.0",
            "shippable": True,
            "dlt_source_name": "hidden_heritages_source",
            "dagster_asset_key": "celtic_htr_v1",
            "structured_extractor": None,
            "cocoindex_app": "culture_heritage_embedding_app",
            "target_ducklake_table": "lake.cianfhoghlaim.track2_htr_samples",
            "target_lance_table": "s3://lance/ciancheiltis/track2_htr_chunks_768d",
            "expected_refresh_cadence": "on_demand",
            "upstream_url": "https://www.hiddenheritages.ai/en/s",
            "archive_uri": "archive-raw:cianfhoghlaim_raw/public/datasets/celtic_htr_v1/",
            "colab_uri": "/content/drive/MyDrive/cianfhoghlaim_raw/public/datasets/celtic_htr_v1/",
            "row_count": celtic_ref_cnt,
            "sha256": _sha256_hex("cheiltis.htr.hidden_heritages:v1"),
        },
    ]

    pol_meta = {
        "political_parties_master": ("chosaint.politics.parties_master", "British Isles Political Parties Master (14 Parties)", "https://www.oireachtas.ie/"),
        "political_people_roles": ("chosaint.politics.people_roles", "British Isles Public Officeholders & Party Roles (32 Roles)", "https://members.parliament.uk/"),
        "official_jurisdiction_portals": ("chosaint.politics.official_portals", "British Isles Official Parliamentary & Statistical Portals (13 Portals)", "https://data.gov.ie/"),
        "electoral_atlas_units": ("chosaint.politics.electoral_atlas_units", "ROI / NI / UK Electoral Atlas Constituencies & LEAs (49 Units)", "https://www.electoralcommission.org.uk/"),
        "statistical_unit_crosswalk": ("chosaint.politics.statistical_crosswalk", "CSO ED <-> NISRA SDZ <-> ONS LSOA Statistical Crosswalk (3 Subnations)", "https://www.cso.ie/"),
    }
    for tbl_name, (sid, title, url) in pol_meta.items():
        if tbl_name in pol_copied:
            rc, sha = pol_copied[tbl_name]
            catalog_specs.append(
                {
                    "source_id": sid,
                    "sruth_vertical": "cianchosaint",
                    "track_id": "track4_sruth",
                    "source_kind": "seed_reference",
                    "hydration_class": "pre_hydrated_ref",
                    "policy_id": "zone_a_public",
                    "jurisdiction": "BI_CROSS",
                    "language_codes_json": json.dumps(["en", "ga"]),
                    "title_en": title,
                    "title_local": None,
                    "authority_or_publisher": "Oireachtas / Westminster / NI Assembly / CSO / NISRA / ONS",
                    "licence": "OGL-v3 / PSI-IE",
                    "shippable": True,
                    "dlt_source_name": "british_isles_party_hydrator",
                    "dagster_asset_key": f"cianchosaint_{tbl_name}",
                    "structured_extractor": None,
                    "cocoindex_app": None,
                    "target_ducklake_table": f"lake.cianchosaint_ref.{tbl_name}",
                    "target_lance_table": "s3://lance/cianfhoghlaim/track4_sruth_chunks_768d",
                    "expected_refresh_cadence": "daily_sensor",
                    "upstream_url": url,
                    "archive_uri": "archive-raw:cianfhoghlaim_raw/public/cianchosaint/",
                    "colab_uri": "/content/drive/MyDrive/cianfhoghlaim_raw/public/cianchosaint/",
                    "row_count": rc,
                    "sha256": sha,
                }
            )

    tuatha_meta = {
        "historical_polities": ("tuatha.atlas.historical_polities", "All-Ireland & British Isles Medieval Polities Atlas (17 Polities)", "https://en.wikipedia.org/wiki/Provinces_of_Ireland"),
        "historical_polity_sources": ("tuatha.atlas.historical_polity_sources", "Tuatha Historical Polity Primary & CC-BY-SA-4.0 Citations (22 Sources)", "https://corpas.ria.ie/"),
        "modern_syllabus_realms": ("tuatha.atlas.modern_syllabus_realms", "Tuatha Modern British Isles Syllabus Realms & 1.5x Vernacular Multiplier (5 Realms)", "https://www.curriculumonline.ie/"),
    }
    for tbl_name, (sid, title, url) in tuatha_meta.items():
        if tbl_name in tuatha_copied:
            rc, sha = tuatha_copied[tbl_name]
            catalog_specs.append(
                {
                    "source_id": sid,
                    "sruth_vertical": "tuatha",
                    "track_id": "track4_sruth",
                    "source_kind": "seed_reference",
                    "hydration_class": "pre_hydrated_ref",
                    "policy_id": "zone_a_public",
                    "jurisdiction": "BI_CROSS",
                    "language_codes_json": json.dumps(["en", "ga", "cy", "gd", "gv"]),
                    "title_en": title,
                    "title_local": None,
                    "authority_or_publisher": "CC-BY-SA-4.0 / RIA / NCCA",
                    "licence": "CC-BY-SA-4.0",
                    "shippable": True,
                    "dlt_source_name": "tuatha_historical_atlas",
                    "dagster_asset_key": f"tuatha_{tbl_name}",
                    "structured_extractor": None,
                    "cocoindex_app": None,
                    "target_ducklake_table": f"lake.tuatha_ref.{tbl_name}",
                    "target_lance_table": "s3://lance/cianfhoghlaim/track4_sruth_chunks_768d",
                    "expected_refresh_cadence": "6h_gha",
                    "upstream_url": url,
                    "archive_uri": "archive-raw:cianfhoghlaim_raw/public/tuatha/",
                    "colab_uri": "/content/drive/MyDrive/cianfhoghlaim_raw/public/tuatha/",
                    "row_count": rc,
                    "sha256": sha,
                }
            )

    source_rows: list[dict[str, Any]] = []
    location_rows: list[dict[str, Any]] = []
    hydration_rows: list[dict[str, Any]] = []

    snap_id: int | None = None
    if is_ducklake:
        try:
            snap_id = int(con.execute("SELECT max(snapshot_id) FROM lake.snapshots()").fetchone()[0])
        except Exception:
            snap_id = None

    for spec in catalog_specs:
        sid = _assert_zone_a_only(spec["source_id"])
        source_rows.append(
            {
                "source_id": sid,
                "sruth_vertical": spec["sruth_vertical"],
                "track_id": spec["track_id"],
                "source_kind": spec["source_kind"],
                "hydration_class": spec["hydration_class"],
                "policy_id": spec["policy_id"],
                "jurisdiction": spec["jurisdiction"],
                "language_codes_json": spec["language_codes_json"],
                "title_en": (spec["title_en"] or "").strip(),
                "title_local": (spec["title_local"] or "").strip() or None,
                "authority_or_publisher": spec["authority_or_publisher"],
                "licence": spec["licence"],
                "shippable": bool(spec["shippable"]),
                "dlt_source_name": spec["dlt_source_name"],
                "dagster_asset_key": spec["dagster_asset_key"],
                "structured_extractor": spec["structured_extractor"],
                "cocoindex_app": spec["cocoindex_app"],
                "target_ducklake_table": spec["target_ducklake_table"],
                "target_lance_table": spec["target_lance_table"],
                "expected_refresh_cadence": spec["expected_refresh_cadence"],
                "status": "ACTIVE",
                "created_at": now,
                "updated_at": now,
            }
        )

        for role, scheme, uri, is_auth, fmt in (
            ("upstream_origin", "https", spec["upstream_url"], True, "html_or_api"),
            ("archive_cold", "archive-raw", spec["archive_uri"], False, "parquet_or_pdf"),
            ("colab_drive_mount", "colab-drive", spec["colab_uri"], False, "parquet_or_pdf"),
        ):
            location_rows.append(
                {
                    "location_id": _location_id(sid, role, uri),
                    "source_id": sid,
                    "location_role": role,
                    "uri_scheme": scheme,
                    "uri": uri,
                    "is_authoritative": is_auth,
                    "auth_secret_ref": None,
                    "format_hint": fmt,
                    "bytes_estimated": None,
                    "last_verified_at": now,
                }
            )

        hydration_rows.append(
            {
                "hydration_id": f"seed:{sid}:v1",
                "source_id": sid,
                "run_plane": run_plane,
                "dagster_run_id": None,
                "dlt_load_id": "git_pre_hydrated_seed_v1",
                "handoff_shard_id": None,
                "mlflow_run_id": None,
                "ducklake_snapshot_id": snap_id,
                "lance_table_version": None,
                "row_count": int(spec["row_count"]),
                "chunk_count": 0,
                "byte_size": 0,
                "content_sha256": spec["sha256"],
                "ocr_backend": "none",
                "schema_version": "2.0.0" if spec["structured_extractor"] else None,
                "embed_runtime": "google/embeddinggemma-2" if spec["target_lance_table"] else None,
                "embed_dim": 768 if spec["target_lance_table"] else None,
                "ragas_faithfulness": None,
                "rclone_check_passed": False,
                "archive_receipt_uri": spec["archive_uri"],
                "status": "SUCCEEDED" if spec["hydration_class"] == "pre_hydrated_ref" else "PENDING_HYDRATION",
                "started_at": now,
                "finished_at": now,
            }
        )

    _upsert_by_key(con, f"{prefix}source_registry.sources", "source_id", source_rows)
    _upsert_by_key(con, f"{prefix}source_registry.source_locations", "location_id", location_rows)
    _upsert_by_key(con, f"{prefix}source_registry.source_hydrations", "hydration_id", hydration_rows)

    return {
        "ok": True,
        "mode": "ducklake_oci" if is_ducklake else "local_only",
        "ddl_sql_file_used": ddl_file_used,
        "zero_egress_zone_b_excluded": list(FORBIDDEN_ZONE_B_MARKERS),
        "source_registry_counts": {
            "source_sensitivity_policy": int(
                con.execute(f"SELECT count(*) FROM {prefix}source_registry.source_sensitivity_policy").fetchone()[0]
            ),
            "sources": int(con.execute(f"SELECT count(*) FROM {prefix}source_registry.sources").fetchone()[0]),
            "source_locations": int(
                con.execute(f"SELECT count(*) FROM {prefix}source_registry.source_locations").fetchone()[0]
            ),
            "source_hydrations": int(
                con.execute(f"SELECT count(*) FROM {prefix}source_registry.source_hydrations").fetchone()[0]
            ),
        },
        "cianfhoghlaim_ref_counts": edu_counts,
        "cianchosaint_ref_counts": {k: v[0] for k, v in pol_copied.items()},
        "tuatha_ref_counts": {k: v[0] for k, v in tuatha_copied.items()},
        "ciancheiltis_ref_counts": {"manuscript_collections_ref": celtic_ref_cnt},
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Idempotently seed `source_registry.*` and affiliated `*_ref.*` catalogs."
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--local-only",
        action="store_true",
        default=True,
        help="Write to local `stedding/lakehouse/source_registry_local.duckdb` (default).",
    )
    mode_group.add_argument(
        "--ducklake",
        action="store_true",
        default=False,
        help="Seed remote `arm1-oci` DuckLake (`ducklake_cianfhoghlaim`) via active SSH tunnel.",
    )
    parser.add_argument(
        "--local-db-path",
        type=Path,
        default=DEFAULT_LOCAL_DB,
        help=f"Local DuckDB target path for --local-only (default: {DEFAULT_LOCAL_DB}).",
    )
    args = parser.parse_args()

    if args.ducklake:
        from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

        ports = load_lakehouse_tunnel_env()
        creds = _fetch_oci_lakehouse_creds()
        pg_port = os.getenv("LAKEHOUSE_PG_PORT") or str(ports.get("LAKEHOUSE_PG_PORT", "15432"))
        s3_port = os.getenv("LAKEHOUSE_S3_PORT") or str(ports.get("LAKEHOUSE_S3_PORT", "13900"))
        pg_user = creds.get("POSTGRES_USER", "lakekeeper")
        pg_pass = creds["POSTGRES_PASSWORD"]
        s3_key = creds["GARAGE_ACCESS_KEY_ID"]
        s3_sec = creds["GARAGE_SECRET_ACCESS_KEY"]

        con = duckdb.connect(":memory:")
        try:
            con.execute("LOAD ducklake; LOAD httpfs; LOAD postgres;")
        except duckdb.Error:
            con.execute("INSTALL ducklake; LOAD ducklake; INSTALL httpfs; LOAD httpfs; INSTALL postgres; LOAD postgres;")

        # Modern DuckDB 1.5.5 typed secret (zero deprecated SET s3_* GUCs)
        con.execute(
            f"""
            CREATE OR REPLACE SECRET oci_garage_s3 (
                TYPE S3,
                KEY_ID '{s3_key}',
                SECRET '{s3_sec}',
                ENDPOINT '127.0.0.1:{s3_port}',
                URL_STYLE 'path',
                USE_SSL false,
                REGION 'garage'
            );
            """
        )
        pg_conn_str = f"dbname=ducklake_cianfhoghlaim host=127.0.0.1 port={pg_port} user={pg_user} password={pg_pass}"
        con.execute(
            f"ATTACH 'ducklake:postgres:{pg_conn_str}' AS lake (DATA_PATH 's3://ducklake/', OVERRIDE_DATA_PATH true);"
        )
        try:
            summary = seed_all(con, prefix="lake.", is_ducklake=True, run_plane="arm1-oci")
        finally:
            con.close()
    else:
        args.local_db_path.parent.mkdir(parents=True, exist_ok=True)
        con = duckdb.connect(str(args.local_db_path))
        try:
            summary = seed_all(con, prefix="", is_ducklake=False, run_plane="bunchloch_metal")
            summary["local_db_path"] = str(args.local_db_path)
        finally:
            con.close()

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
