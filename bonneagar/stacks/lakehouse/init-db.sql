-- =============================================================================
-- LAKEHOUSE DATABASE INITIALIZATION
-- =============================================================================
-- Creates databases for the centralised data plane (after the
-- `centralise-data-plane` 7-stack rewrite, 2026-07 + the
-- `2026-08-15-lakehouse-unified-data-plane-v1` change):
--
--   • 8 DuckLake catalog databases (per project)
--   • dagster_local                         (dagster)
--   • lakekeeper, nimtable, olake_state     (lakehouse-internal metadata)
--   • langfuse                              (consumed by langfuse stack)
--   • mlflow                                (consumed by mlflow stack)
--   • litellm                               (consumed by litellm stack)
--   • cognee_cianfhoghlaim                  (cognee knowledge graph + vectors)
--
-- The langfuse / mlflow / litellm databases are consumed by downstream
-- stacks that previously ran their own per-stack PostgreSQL container.
-- They now share this single lakehouse-postgres container. The existing
-- `lakekeeper` superuser is granted per-service database access — we
-- intentionally use ONE shared user (rather than per-service users) to
-- avoid the Docker-Postgres init-script env-var-substitution gotcha.
--
-- ADDED 2026-08-15: `cognee_cianfhoghlaim` for the cognee knowledge graph
-- builder (the 5 graph DB backends are now part of the unified lakehouse
-- stack). Cognee uses USE_UNIFIED_PROVIDER=pghybrid — postgres serves
-- BOTH the vector store (pgvector) AND the graph store. The dedicated
-- `cognee-postgres` container in the (now-deprecated) cognee/ stack is
-- GONE — replaced by the shared lakehouse-postgres.
--
-- ADDED 2026-08-22: `olake_source` for Olake CDC jobs (was the placeholder
-- `staging_pg` which never existed in the lakehouse-postgres).
--
-- ADDED 2026-08-23: dedicated `cognee` user (security best-practice per
-- Lakekeeper docs) — cognee no longer uses the shared `lakekeeper` superuser.
--
-- ADDED 2026-08-24 (lakehouse-stack-doctor-and-env-var-cleanup-v1):
-- The canonical list of 16 databases lives at `db_manifest.yaml` in this
-- directory. Any drift between this SQL file and the manifest is caught
-- by `scripts/lakehouse-stack-doctor.sh`. When adding/renaming a database:
--   1. Update `db_manifest.yaml` FIRST
--   2. Update this SQL (CREATE DATABASE + GRANT statements)
--   3. Update `secrets.env` if adding a per-service DB user
--
-- Run automatically by PostgreSQL on first container start.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- DuckLake catalog databases (per project)
-- ---------------------------------------------------------------------------
CREATE DATABASE ducklake_cianfhoghlaim;
CREATE DATABASE ducklake_crypteolas;
CREATE DATABASE ducklake_aleyum;  -- legacy: sruth/aleyum, superseded by croilar
CREATE DATABASE ducklake_croilar;
CREATE DATABASE ducklake_tuath;
CREATE DATABASE ducklake_meaisinfhoghlaim;  -- added in extend-lakehouse-with-nimtable-olake-lancedb
-- ADDED 2026-12-26 (ciandlithe-ni-roi-lakehouse-fullstack-v1):
--   planetscale_enabled: false (zero PlanetScale PS-5 access for either catalog)
--   LAKEKEEPER__OIDC RBAC namespace: ciandlithe_private (for private catalog)
CREATE DATABASE ducklake_ciandlithe_osint;    -- NI/ROI OSINT DuckLake catalog (planetscale_enabled: false)
CREATE DATABASE ducklake_ciandlithe_private;  -- private vault DuckLake catalog (planetscale_enabled: false; OIDC namespace: ciandlithe_private)

-- Dedicated isolated role for ducklake_ciandlithe_private (password set post-init via Infisical/Locket)
CREATE ROLE ciandlithe_vault_role LOGIN;
REVOKE ALL ON DATABASE ducklake_ciandlithe_private FROM PUBLIC;
GRANT ALL PRIVILEGES ON DATABASE ducklake_ciandlithe_private TO ciandlithe_vault_role;

-- ---------------------------------------------------------------------------
-- Dagster metadata (per-subject pipelines)
-- ---------------------------------------------------------------------------
CREATE DATABASE dagster_local;

-- ---------------------------------------------------------------------------
-- Lakehouse-internal metadata
-- ---------------------------------------------------------------------------
CREATE DATABASE olake_state;     -- Olake CDC checkpoints (extend-lakehouse-with-nimtable-olake-lancedb)
CREATE DATABASE nimtable;        -- Nimtable dashboard state (extend-lakehouse-with-nimtable-olake-lancedb)

-- ---------------------------------------------------------------------------
-- Downstream consumer databases (added by centralise-data-plane rewrite)
-- ---------------------------------------------------------------------------
CREATE DATABASE langfuse;        -- langfuse stack metadata (was: standalone postgres)
CREATE DATABASE mlflow;          -- mlflow stack backend store (was: standalone postgres)
CREATE DATABASE litellm;         -- litellm stack model registry (was: standalone postgres)

-- ---------------------------------------------------------------------------
-- Graph DB backend database (added 2026-08-15-lakehouse-unified-data-plane-v1)
-- ---------------------------------------------------------------------------
-- Cognee uses pgvector (built into Postgres 16+) for vector storage AND the
-- Postgres graph extension for graph storage (USE_UNIFIED_PROVIDER=pghybrid).
-- The dedicated cognee-postgres container in the deprecated cognee/ stack
-- is gone — replaced by this shared database on lakehouse-postgres.
CREATE DATABASE cognee_cianfhoghlaim;  -- cognee KG + pgvector (was: dedicated cognee-postgres)

-- CHANGED 2026-08-23 (lakehouse-production-config-and-lance-sidecar-modernization-v1):
-- Cognee now connects as a dedicated `cognee` user (NOT the shared `lakekeeper`
-- superuser) for security best-practice (per Lakekeeper config docs). The
-- cognee user has permissions ONLY on the cognee_cianfhoghlaim database — no
-- read/write access to the other 13 databases.
--
-- The actual password is set by a post-init SQL script
-- (bonneagar/stacks/lakehouse/init-cognee-user.sql) that runs via
-- docker-entrypoint-initdb.d/ AFTER this main init-db.sql. The cognee service
-- then reads COGNEE_POSTGRES_PASSWORD from the Locket-resolved env var.
-- For dev: the placeholder password is the same as POSTGRES_PASSWORD.
CREATE USER cognee;  -- password set later by init-cognee-user.sh
GRANT ALL PRIVILEGES ON DATABASE cognee_cianfhoghlaim TO cognee;

-- ---------------------------------------------------------------------------
-- Olake CDC source DB (added 2026-08-22-lakehouse-config-and-env-var-hardening-v1)
-- ---------------------------------------------------------------------------
-- Olake CDC jobs connect to this DB to capture changes for the
-- olake → iceberk → lance pipeline. Was the placeholder `staging_pg`
-- (never existed in the lakehouse-postgres).
CREATE DATABASE olake_source;  -- olake CDC source DB (was: staging_pg placeholder)

-- ---------------------------------------------------------------------------
-- Required Postgres extensions (added 2026-08-22-lakehouse-config-and-env-var-hardening-v1)
-- ---------------------------------------------------------------------------
-- The pgvector/pgvector:pg17 image includes postgresql-contrib + pgvector.
-- These 6 extensions MUST be created BEFORE Lakekeeper migrations run.
-- uuid-ossp, pgcrypto, pg_trgm, bbtree_gin, btree_gist — required by Lakekeeper.
-- vector — required by Cognee pgvector backend.
-- IF NOT EXISTS makes the script idempotent for existing volumes.
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";
CREATE EXTENSION IF NOT EXISTS "btree_gist";
CREATE EXTENSION IF NOT EXISTS "vector";

-- ---------------------------------------------------------------------------
-- Grant permissions on every database to the lakekeeper superuser.
-- All 16 databases share the single superuser (POSTGRES_USER in compose.yaml),
-- except `ducklake_ciandlithe_private` which is additionally restricted from PUBLIC
-- and granted to the dedicated `ciandlithe_vault_role` (zero PlanetScale PS-5 access;
-- LAKEKEEPER__OIDC RBAC namespace: ciandlithe_private).
-- Per-service passwords are layered on top by the LANGFUSE_DB_PASSWORD /
-- MLFLOW_DB_PASSWORD / LITELLM_DB_PASSWORD / COGNEE_POSTGRES_PASSWORD env
-- vars when each downstream service connects. Using ONE superuser keeps
-- the auth model simple.
-- ---------------------------------------------------------------------------
GRANT ALL PRIVILEGES ON DATABASE ducklake_cianfhoghlaim     TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE ducklake_crypteolas     TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE ducklake_aleyum         TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE ducklake_croilar        TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE ducklake_tuath              TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE ducklake_meaisinfhoghlaim   TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE ducklake_ciandlithe_osint   TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE ducklake_ciandlithe_private TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE dagster_local           TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE olake_state             TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE nimtable                TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE langfuse                TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE mlflow                  TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE litellm                 TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE cognee_cianfhoghlaim    TO lakekeeper;
GRANT ALL PRIVILEGES ON DATABASE olake_source            TO lakekeeper;

-- ---------------------------------------------------------------------------
-- Per-database extensions and schema grants
-- ---------------------------------------------------------------------------
\c lakekeeper
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";
CREATE EXTENSION IF NOT EXISTS "btree_gist";
CREATE EXTENSION IF NOT EXISTS "vector";

\c cognee_cianfhoghlaim
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";
GRANT ALL ON SCHEMA public TO cognee;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO cognee;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO cognee;

\c ducklake_ciandlithe_private
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT ALL ON SCHEMA public TO ciandlithe_vault_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO ciandlithe_vault_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO ciandlithe_vault_role;
