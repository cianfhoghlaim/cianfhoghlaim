-- =============================================================================
-- PlanetScale PS-5 Cross-Plane Dataset Stage & Handoff Ledger (PostgreSQL 17)
-- =============================================================================
-- Target substrate: PlanetScale PostgreSQL PS-5 (`eu-west-3.pg.psdb.cloud`,
-- database `bunchloch`, TLS `?sslmode=verify-full`, PgBouncer `:6543` for
-- serverless Modal / GitHub Actions / Cloudflare Hyperdrive, direct `:5432`
-- for schema DDL).
--
-- Design invariants:
--   1. Fits easily inside PS-5 limits (1/16 vCPU, 512 MB RAM, 10 GB SSD,
--      100 GB/mo egress): < 50 MB footprint for 100k+ dataset shards.
--   2. Zero-egress database-level guardrails:
--      - `chk_zero_egress_modal` & `chk_zero_egress_cloud_gpu`: non-public
--        shards CANNOT target `'modal'` or `'colab'` (restricted strictly to
--        `sensitivity_tier = 'public'`; non-public work targets `'bunchloch_metal'`).
--      - `chk_crypt_uri_for_non_public`: non-public shards MUST use
--        `archive-crypt://` client-side encrypted URIs.
--      - Private vault filenames/PII NEVER enter this ledger (`shard_id` is an
--        opaque deterministic SHA-256 hex digest).
--   3. Compatible with PlanetScale `pg_strict` (every UPDATE/DELETE in worker
--      queries uses explicit indexed WHERE clauses) and PgBouncer `:6543`
--      transaction pooling (no session-level advisory locks or LISTEN/NOTIFY).
--   4. 100% vanilla PostgreSQL 17 + `pgcrypto` (`gen_random_uuid()`) for
--      15-minute zero-lock-in `pg_dump` / `pg_restore` cutover to `arm1-oci`
--      `lakehouse-postgres`.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE SCHEMA IF NOT EXISTS handoff_ledger;

-- -----------------------------------------------------------------------------
-- 1. Dataset Shards: tracks bounded batches (500–2,000 items) across 5 planes
--    Flow: RAW_ARCHIVED -> READY_FOR_GPU -> GPU_LEASED -> GPU_COMPLETE -> PROMOTED
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS handoff_ledger.dataset_shards (
    shard_id            TEXT PRIMARY KEY,                 -- deterministic SHA-256 hex (never raw private path!)
    track_id            TEXT NOT NULL,                    -- 'track1_biep' | 'track2_htr' | 'track4_sruth' | 'tuatha_fibo'
    sruth_vertical      TEXT NOT NULL,                    -- 'oideachais' | 'ciancheiltis' | 'tuatha' | 'opaque_vault'
    sensitivity_tier    TEXT NOT NULL CHECK (
        sensitivity_tier IN ('public', 'personal_crypt', 'vault_local_only')
    ),
    execution_target    TEXT NOT NULL CHECK (
        execution_target IN ('modal', 'colab', 'bunchloch_metal')
    ),
    stage_status        TEXT NOT NULL DEFAULT 'RAW_ARCHIVED' CHECK (
        stage_status IN (
            'RAW_ARCHIVED',
            'READY_FOR_GPU',
            'GPU_LEASED',
            'GPU_COMPLETE',
            'PROMOTED',
            'QUARANTINED'
        )
    ),
    raw_archive_uri     TEXT NOT NULL,                    -- archive-raw://... or archive-crypt://...
    staged_shard_uri    TEXT,                             -- Stage B (.tar.zst / .parquet) on archive-raw or Garage S3
    input_sha256        CHAR(64) NOT NULL,
    item_count          INTEGER NOT NULL DEFAULT 0 CHECK (item_count >= 0),
    byte_size           BIGINT NOT NULL DEFAULT 0 CHECK (byte_size >= 0),
    priority            SMALLINT NOT NULL DEFAULT 100,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Hard database-level Zero-Egress guardrails: neither Modal nor Google Colab
    -- may ever claim non-public shards (`sensitivity_tier = 'public'` ONLY).
    CONSTRAINT chk_zero_egress_modal CHECK (
        sensitivity_tier = 'public' OR execution_target NOT IN ('modal', 'colab')
    ),
    CONSTRAINT chk_zero_egress_cloud_gpu CHECK (
        sensitivity_tier = 'public' OR execution_target = 'bunchloch_metal'
    ),
    -- Non-public shards MUST reside under client-side rclone crypt
    CONSTRAINT chk_crypt_uri_for_non_public CHECK (
        sensitivity_tier = 'public' OR raw_archive_uri LIKE 'archive-crypt://%'
    )
);

CREATE INDEX IF NOT EXISTS idx_shards_claim
    ON handoff_ledger.dataset_shards (execution_target, stage_status, priority, created_at)
    WHERE stage_status IN ('READY_FOR_GPU', 'GPU_LEASED');

CREATE INDEX IF NOT EXISTS idx_shards_promotion
    ON handoff_ledger.dataset_shards (stage_status, updated_at)
    WHERE stage_status = 'GPU_COMPLETE';

-- -----------------------------------------------------------------------------
-- 2. Processing Leases: lock-free concurrent claiming via PgBouncer (:6543)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS handoff_ledger.processing_leases (
    lease_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shard_id            TEXT NOT NULL REFERENCES handoff_ledger.dataset_shards(shard_id) ON DELETE CASCADE,
    worker_plane        TEXT NOT NULL CHECK (
        worker_plane IN ('arm1-oci', 'modal', 'colab', 'bunchloch_metal', 'gha')
    ),
    worker_instance_id  TEXT NOT NULL,                    -- Modal function call ID, MacBook host ID, or Dagster run_id
    gpu_class           TEXT,                             -- 'L4' | 'L40S' | 'A100-80GB' | 'H100' | 'M4-Max-Metal-48GB' | 'CPU-ARM'
    attempt_no          SMALLINT NOT NULL DEFAULT 1 CHECK (attempt_no >= 1),
    leased_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    heartbeat_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at          TIMESTAMPTZ NOT NULL,             -- auto-reclaimed if preemptible Modal worker terminates
    released_at         TIMESTAMPTZ,
    outcome             TEXT NOT NULL DEFAULT 'RUNNING' CHECK (
        outcome IN ('RUNNING', 'SUCCEEDED', 'FAILED', 'EXPIRED')
    ),
    modal_cost_usd_est  NUMERIC(8, 4) NOT NULL DEFAULT 0 CHECK (modal_cost_usd_est >= 0),
    error_summary       TEXT
);

CREATE INDEX IF NOT EXISTS idx_leases_active
    ON handoff_ledger.processing_leases (shard_id, expires_at)
    WHERE outcome = 'RUNNING';

CREATE INDEX IF NOT EXISTS idx_leases_worker
    ON handoff_ledger.processing_leases (worker_plane, leased_at DESC);

-- -----------------------------------------------------------------------------
-- 3. Artifact Manifests: immutable promotion receipts & scratch-prune audit
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS handoff_ledger.artifact_manifests (
    artifact_id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shard_id                TEXT NOT NULL REFERENCES handoff_ledger.dataset_shards(shard_id) ON DELETE CASCADE,
    lease_id                UUID REFERENCES handoff_ledger.processing_leases(lease_id) ON DELETE SET NULL,
    artifact_kind           TEXT NOT NULL CHECK (
        artifact_kind IN (
            'parquet_table',
            'lance_vectors_768d',
            'lora_checkpoint',
            'gguf_quant',
            'eval_metrics',
            'fibo_pack'
        )
    ),
    cold_archive_uri        TEXT NOT NULL,                -- permanent 20 TB archive-raw:// or archive-crypt:// URI
    hot_lakehouse_uri       TEXT,                         -- s3://ducklake/... or s3://lance/... on arm1-oci (NULL for cold weights)
    mlflow_run_id           TEXT,
    output_sha256           CHAR(64) NOT NULL,
    byte_size               BIGINT NOT NULL CHECK (byte_size >= 0),
    row_count               BIGINT,
    promoted_to_ducklake_at TIMESTAMPTZ,
    scratch_pruned_at       TIMESTAMPTZ,                  -- timestamp confirming /tmp & Garage staging deleted in Stage D
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_artifacts_shard
    ON handoff_ledger.artifact_manifests (shard_id, artifact_kind);

CREATE INDEX IF NOT EXISTS idx_artifacts_unpruned
    ON handoff_ledger.artifact_manifests (promoted_to_ducklake_at)
    WHERE promoted_to_ducklake_at IS NOT NULL AND scratch_pruned_at IS NULL;

-- =============================================================================
-- REFERENCE ATOMIC LEASE-CLAIM TRANSACTION (PgBouncer :6543 + pg_strict safe)
-- =============================================================================
-- Parameters:
--   $1 :: TEXT    = execution_target ('modal', 'colab', or 'bunchloch_metal')
--   $2 :: INTEGER = max batch size (e.g. 4)
--   $3 :: TEXT    = worker_plane ('modal', 'colab', or 'bunchloch_metal')
--   $4 :: TEXT    = worker_instance_id (e.g. Modal container call_id)
--   $5 :: TEXT    = gpu_class (e.g. 'L4', 'L40S', 'M4-Max-Metal-48GB')
--   $6 :: INTEGER = lease_ttl_seconds (e.g. 1800)
--
-- WITH expired AS (
--     UPDATE handoff_ledger.processing_leases
--        SET outcome = 'EXPIRED',
--            released_at = now()
--      WHERE outcome = 'RUNNING'
--        AND expires_at <= now()
--  RETURNING shard_id
-- ),
-- claimable AS (
--     SELECT s.shard_id
--       FROM handoff_ledger.dataset_shards s
--      WHERE s.execution_target = $1
--        AND (
--            s.stage_status = 'READY_FOR_GPU'
--            OR (
--                s.stage_status = 'GPU_LEASED'
--                AND NOT EXISTS (
--                    SELECT 1
--                      FROM handoff_ledger.processing_leases l
--                     WHERE l.shard_id = s.shard_id
--                       AND l.outcome = 'RUNNING'
--                       AND l.expires_at > now()
--                )
--            )
--        )
--      ORDER BY s.priority ASC, s.created_at ASC
--      LIMIT $2
--        FOR UPDATE OF s SKIP LOCKED
-- ),
-- updated_shards AS (
--     UPDATE handoff_ledger.dataset_shards s
--        SET stage_status = 'GPU_LEASED',
--            updated_at = now()
--       FROM claimable c
--      WHERE s.shard_id = c.shard_id
--  RETURNING s.shard_id, s.track_id, s.staged_shard_uri, s.raw_archive_uri, s.input_sha256
-- ),
-- inserted_leases AS (
--     INSERT INTO handoff_ledger.processing_leases (
--         shard_id, worker_plane, worker_instance_id, gpu_class,
--         attempt_no, expires_at, outcome
--     )
--     SELECT u.shard_id,
--            $3,
--            $4,
--            $5,
--            COALESCE((
--                SELECT MAX(prev.attempt_no) + 1
--                  FROM handoff_ledger.processing_leases prev
--                 WHERE prev.shard_id = u.shard_id
--            ), 1),
--            now() + make_interval(secs => $6),
--            'RUNNING'
--       FROM updated_shards u
--  RETURNING lease_id, shard_id, attempt_no, expires_at
-- )
-- SELECT l.lease_id,
--        l.attempt_no,
--        l.expires_at,
--        u.shard_id,
--        u.track_id,
--        u.staged_shard_uri,
--        u.raw_archive_uri,
--        u.input_sha256
--   FROM inserted_leases l
--   JOIN updated_shards u USING (shard_id);
