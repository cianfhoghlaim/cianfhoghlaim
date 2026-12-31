-- =============================================================================
-- Centralised DuckLake 1.0 Source Metadata Registry & Affiliated Reference DDL
-- =============================================================================
-- Verified live against DuckDB 1.5.5 + `ducklake` extension (d8a1881e).
-- Assumes the target DuckLake catalog is attached as alias `lake`, e.g.:
--
--   ATTACH 'ducklake:postgres://...' AS lake
--       (DATA_PATH 's3://ducklake/', DATA_INLINING_ROW_LIMIT 500);
--   -- or local file-backed DuckLake catalog:
--   ATTACH 'ducklake:/path/to/catalog.ducklake' AS lake
--       (DATA_PATH '/path/to/data', DATA_INLINING_ROW_LIMIT 500);
--
-- DuckLake 1.0 DDL Contract:
--   * Enforces typed columns, `NOT NULL`, and `DEFAULT` expressions.
--   * Does NOT include PostgreSQL `PRIMARY KEY`, `FOREIGN KEY`, or `CHECK`
--     clauses (unsupported by DuckLake Parquet catalog tables; logical PK/FK
--     invariants are enforced by Pydantic/`dlt` seeders and physically enforced
--     on the PlanetScale PS-5 `source_registry_public.*` Postgres mirror).
--   * Per-table `data_inlining_row_limit = 500` is applied via DuckLake's native
--     `CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, ...)`
--     and physical layout ordering via `ALTER TABLE ... SET SORTED BY (...)`.
--   * Seed `INSERT`s use `INSERT INTO ... SELECT ... WHERE NOT EXISTS (...)` so
--     re-running this script is 100% idempotent (0 duplicate rows).
-- =============================================================================

-- =============================================================================
-- 1. PRIMARY REGISTRY SCHEMA (`lake.source_registry.*`)
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS lake.source_registry;

-- 1A. Sensitivity & Cross-Plane Governance Policy Matrix
CREATE TABLE IF NOT EXISTS lake.source_registry.source_sensitivity_policy (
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

-- 1B. Canonical Sources Master
CREATE TABLE IF NOT EXISTS lake.source_registry.sources (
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
    expected_refresh_cadence    VARCHAR NOT NULL DEFAULT 'on_demand',
    status                      VARCHAR NOT NULL DEFAULT 'ACTIVE',
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 1C. Multi-Plane Source Locations (Upstream URL / 20 TB Drive / Colab / Garage S3)
-- HARD RULE: Never store private filenames inside `stedding/{dlithe_vault,chosaint_vault,identity}/`.
CREATE TABLE IF NOT EXISTS lake.source_registry.source_locations (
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

-- 1D. Runtime Hydration & Offload Verification Receipts
CREATE TABLE IF NOT EXISTS lake.source_registry.source_hydrations (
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
    status                      VARCHAR NOT NULL DEFAULT 'PENDING_HYDRATION',
    started_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at                 TIMESTAMPTZ
);

-- DuckLake 1.0 Data Inlining (500 rows) & Physical Sort Ordering
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'source_registry', table_name => 'source_sensitivity_policy');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'source_registry', table_name => 'sources');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'source_registry', table_name => 'source_locations');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'source_registry', table_name => 'source_hydrations');

ALTER TABLE lake.source_registry.sources           SET SORTED BY (sruth_vertical, jurisdiction, source_id);
ALTER TABLE lake.source_registry.source_locations  SET SORTED BY (source_id, location_role);
ALTER TABLE lake.source_registry.source_hydrations SET SORTED BY (source_id, finished_at);

-- =============================================================================
-- 2. IDEMPOTENT PRE-HYDRATED SEED: 4 CANONICAL SENSITIVITY POLICIES
-- =============================================================================

INSERT INTO lake.source_registry.source_sensitivity_policy (
    policy_id, zone, sensitivity_tier, allowed_compute_planes_json,
    allowed_db_planes_json, archive_remote_required, allow_planetscale_sync,
    allow_public_edge_export, llm_tier_policy, redaction_rule
)
SELECT
    'zone_a_public',
    'zone_a',
    'public',
    '["arm1-oci","modal","colab","bunchloch_metal","gha"]',
    '["ducklake_oci","planetscale_ps5","cloudflare_d1","macbook_duckdb"]',
    'archive-raw',
    TRUE,
    TRUE,
    'tier1_2_3_any',
    'none'
WHERE NOT EXISTS (
    SELECT 1 FROM lake.source_registry.source_sensitivity_policy
     WHERE policy_id = 'zone_a_public'
);

INSERT INTO lake.source_registry.source_sensitivity_policy (
    policy_id, zone, sensitivity_tier, allowed_compute_planes_json,
    allowed_db_planes_json, archive_remote_required, allow_planetscale_sync,
    allow_public_edge_export, llm_tier_policy, redaction_rule
)
SELECT
    'zone_a_public_non_shippable',
    'zone_a',
    'public',
    '["arm1-oci","modal","colab","bunchloch_metal","gha"]',
    '["ducklake_oci","planetscale_ps5","macbook_duckdb"]',
    'archive-raw',
    TRUE,
    FALSE,
    'tier1_2_3_any',
    'counts_and_hashes_only'
WHERE NOT EXISTS (
    SELECT 1 FROM lake.source_registry.source_sensitivity_policy
     WHERE policy_id = 'zone_a_public_non_shippable'
);

INSERT INTO lake.source_registry.source_sensitivity_policy (
    policy_id, zone, sensitivity_tier, allowed_compute_planes_json,
    allowed_db_planes_json, archive_remote_required, allow_planetscale_sync,
    allow_public_edge_export, llm_tier_policy, redaction_rule
)
SELECT
    'zone_b_personal_crypt',
    'zone_b',
    'personal_crypt',
    '["bunchloch_metal"]',
    '["macbook_duckdb_only"]',
    'archive-crypt',
    FALSE,
    FALSE,
    'tier3_local_gemma4_8888_only',
    'hard_exclude'
WHERE NOT EXISTS (
    SELECT 1 FROM lake.source_registry.source_sensitivity_policy
     WHERE policy_id = 'zone_b_personal_crypt'
);

INSERT INTO lake.source_registry.source_sensitivity_policy (
    policy_id, zone, sensitivity_tier, allowed_compute_planes_json,
    allowed_db_planes_json, archive_remote_required, allow_planetscale_sync,
    allow_public_edge_export, llm_tier_policy, redaction_rule
)
SELECT
    'zone_b_vault_local_only',
    'zone_b',
    'vault_local_only',
    '["bunchloch_metal"]',
    '["macbook_duckdb_only"]',
    'local_only',
    FALSE,
    FALSE,
    'tier3_local_gemma4_8888_only',
    'hard_exclude'
WHERE NOT EXISTS (
    SELECT 1 FROM lake.source_registry.source_sensitivity_policy
     WHERE policy_id = 'zone_b_vault_local_only'
);

-- =============================================================================
-- 3. AFFILIATED PRE-HYDRATED REFERENCE SCHEMAS (`lake.*_ref.*` — Zone-A ONLY)
--    Note: `ciandlithe_local` is intentionally excluded here because Zone-B
--    legal/personal vaults live strictly in MacBook `ciandlithe_local.duckdb`.
-- =============================================================================

-- 3A. `lake.cianfhoghlaim_ref` — British Isles 8-Subnation Education Taxonomies
CREATE SCHEMA IF NOT EXISTS lake.cianfhoghlaim_ref;

CREATE TABLE IF NOT EXISTS lake.cianfhoghlaim_ref.subjects (
    subject_row_id          VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    jurisdiction            VARCHAR NOT NULL,
    stage                   VARCHAR NOT NULL,
    subject_slug            VARCHAR NOT NULL,
    board                   VARCHAR NOT NULL DEFAULT 'NONE',
    qualification_level     VARCHAR,
    language                VARCHAR NOT NULL DEFAULT 'en',
    display_name_en         VARCHAR NOT NULL,
    display_name_local      VARCHAR,
    concept                 VARCHAR,
    source_url              VARCHAR,
    structured_extractor    VARCHAR,
    status                  VARCHAR NOT NULL DEFAULT 'ACTIVE',
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianfhoghlaim_ref.stages (
    stage_id                VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    jurisdiction            VARCHAR NOT NULL DEFAULT 'IE',
    stage_slug              VARCHAR NOT NULL,
    name_en                 VARCHAR NOT NULL,
    name_ga                 VARCHAR,
    age_range               VARCHAR,
    nfw_or_nfq_level        VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianfhoghlaim_ref.hei_institutions (
    hei_id                  VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    jurisdiction            VARCHAR NOT NULL DEFAULT 'IE',
    slug                    VARCHAR NOT NULL,
    name_en                 VARCHAR NOT NULL,
    name_local              VARCHAR,
    institution_type        VARCHAR,
    website_url             VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianfhoghlaim_ref.qqi_awards (
    award_id                VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    nfq_level               INTEGER NOT NULL,
    award_title             VARCHAR NOT NULL,
    award_kind              VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianfhoghlaim_ref.structured_stage_flows (
    flow_id                 VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    stage                   VARCHAR NOT NULL,
    subject_slug            VARCHAR NOT NULL,
    board                   VARCHAR NOT NULL DEFAULT 'NONE',
    structured_extractor    VARCHAR NOT NULL,
    pdf_root_hint           VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianfhoghlaim_ref.exam_boards (
    board_id                VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    jurisdiction            VARCHAR NOT NULL,
    board_slug              VARCHAR NOT NULL,
    board_name              VARCHAR NOT NULL,
    portal_url              VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianfhoghlaim_ref.cross_jurisdiction_bridges (
    concept                 VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    jurisdiction_slug_map   VARCHAR NOT NULL,
    display_name            VARCHAR NOT NULL,
    notes                   VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianfhoghlaim_ref.leabharlann_corpora_ref (
    corpus_id               VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    title_en                VARCHAR NOT NULL,
    aggregate_file_count    INTEGER NOT NULL DEFAULT 0,
    indexed_passage_count   INTEGER NOT NULL DEFAULT 0,
    readonly_contract       BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianfhoghlaim_ref', table_name => 'subjects');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianfhoghlaim_ref', table_name => 'stages');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianfhoghlaim_ref', table_name => 'hei_institutions');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianfhoghlaim_ref', table_name => 'qqi_awards');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianfhoghlaim_ref', table_name => 'structured_stage_flows');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianfhoghlaim_ref', table_name => 'exam_boards');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianfhoghlaim_ref', table_name => 'cross_jurisdiction_bridges');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianfhoghlaim_ref', table_name => 'leabharlann_corpora_ref');
ALTER TABLE lake.cianfhoghlaim_ref.subjects SET SORTED BY (jurisdiction, stage, subject_slug);

-- 3B. `lake.cianchosaint_ref` — Zone-A Public Civic, Electoral & Statistical Masters
CREATE SCHEMA IF NOT EXISTS lake.cianchosaint_ref;

CREATE TABLE IF NOT EXISTS lake.cianchosaint_ref.political_parties_master (
    party_id                VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    jurisdiction            VARCHAR NOT NULL,
    party_name              VARCHAR NOT NULL,
    abbreviation            VARCHAR,
    official_url            VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianchosaint_ref.political_people_roles (
    role_row_id             VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    person_name             VARCHAR NOT NULL,
    party_id                VARCHAR,
    jurisdiction            VARCHAR NOT NULL,
    role_title              VARCHAR NOT NULL,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianchosaint_ref.official_jurisdiction_portals (
    portal_id               VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    jurisdiction            VARCHAR NOT NULL,
    portal_name             VARCHAR NOT NULL,
    base_url                VARCHAR NOT NULL,
    category                VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianchosaint_ref.electoral_atlas_units (
    unit_id                 VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    jurisdiction            VARCHAR NOT NULL,
    unit_name               VARCHAR NOT NULL,
    unit_type               VARCHAR,
    seats_or_members        INTEGER,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.cianchosaint_ref.statistical_unit_crosswalk (
    crosswalk_id            VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    jurisdiction            VARCHAR NOT NULL,
    agency                  VARCHAR NOT NULL,
    small_area_code_type    VARCHAR NOT NULL,
    electoral_join_strategy VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianchosaint_ref', table_name => 'political_parties_master');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianchosaint_ref', table_name => 'political_people_roles');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianchosaint_ref', table_name => 'official_jurisdiction_portals');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianchosaint_ref', table_name => 'electoral_atlas_units');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'cianchosaint_ref', table_name => 'statistical_unit_crosswalk');

-- 3C. `lake.ciancheiltis_ref` — Celtic Languages & Public Archival HTR Collections
CREATE SCHEMA IF NOT EXISTS lake.ciancheiltis_ref;

CREATE TABLE IF NOT EXISTS lake.ciancheiltis_ref.celtic_languages_ref (
    lang_code               VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    name_en                 VARCHAR NOT NULL,
    name_autonym            VARCHAR NOT NULL,
    branch                  VARCHAR NOT NULL,
    anam_vernacular_mult    DOUBLE NOT NULL DEFAULT 1.5,
    orthography_notes       VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.ciancheiltis_ref.manuscript_collections_ref (
    collection_id           VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    title                   VARCHAR NOT NULL,
    languages_json          VARCHAR NOT NULL,
    api_or_iiif_url         VARCHAR NOT NULL,
    licence                 VARCHAR,
    public_cloud_allowed    BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'ciancheiltis_ref', table_name => 'celtic_languages_ref');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'ciancheiltis_ref', table_name => 'manuscript_collections_ref');

-- 3D. `lake.tuatha_ref` — Historical Polities, Sources & Modern LC Syllabus Realms
CREATE SCHEMA IF NOT EXISTS lake.tuatha_ref;

CREATE TABLE IF NOT EXISTS lake.tuatha_ref.historical_polities_ref (
    polity_id               VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    name_ga                 VARCHAR NOT NULL,
    name_en                 VARCHAR NOT NULL,
    province_or_region      VARCHAR,
    era_label               VARCHAR,
    provenance_sha256       VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.tuatha_ref.historical_polity_sources_ref (
    citation_id             VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    polity_id               VARCHAR NOT NULL,
    citation_title          VARCHAR NOT NULL,
    source_url              VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.tuatha_ref.modern_syllabus_realms_ref (
    realm_id                VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    lc_subject_slug         VARCHAR NOT NULL,
    realm_name_ga           VARCHAR NOT NULL,
    realm_name_en           VARCHAR NOT NULL,
    primary_polity_id       VARCHAR,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lake.tuatha_ref.media_intel_classes_ref (
    class_id                VARCHAR NOT NULL,
    source_id               VARCHAR NOT NULL,
    media_class_name        VARCHAR NOT NULL,
    pedagogical_axis        VARCHAR,
    shippable               BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'tuatha_ref', table_name => 'historical_polities_ref');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'tuatha_ref', table_name => 'historical_polity_sources_ref');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'tuatha_ref', table_name => 'modern_syllabus_realms_ref');
CALL ducklake_set_option('lake', 'data_inlining_row_limit', 500, schema => 'tuatha_ref', table_name => 'media_intel_classes_ref');
