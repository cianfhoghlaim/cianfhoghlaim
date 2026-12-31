"""Wave 4 lakehouse maintenance assets and OTel asset-generation tracing helpers."""

from orchestration.assets.ducklake_maintenance import (
    ASSET_TABLES_FOR_DUCKLAKE,
    DAGSTER_AVAILABLE,
    LAKEHOUSE_WAVE4_MAINTENANCE_GROUP,
    create_ducklake_assets_database,
    ducklake_encryption_audit_asset,
    ducklake_expire_snapshots_multi_quadrant_asset,
    ducklake_iceberg_rest_attach_verify_asset,
    register_all_asset_tables,
    register_asset_table,
    sync_lancedb_to_iceberg,
)
from orchestration.assets.otel_image_gen_traces import (
    OTEL_COLLECTOR_ENDPOINT,
    TRACER_NAME,
    configure_otel_sdk,
    trace_structured_extract,
    trace_cocoindex_embed,
    trace_dlt_load,
    trace_image_gen_chain,
    trace_lancedb_upsert,
    trace_litellm_image_gen,
)

WAVE4_MAINTENANCE_ASSETS = [
    ducklake_expire_snapshots_multi_quadrant_asset,
    ducklake_encryption_audit_asset,
    ducklake_iceberg_rest_attach_verify_asset,
]

__all__ = [
    "ASSET_TABLES_FOR_DUCKLAKE",
    "DAGSTER_AVAILABLE",
    "LAKEHOUSE_WAVE4_MAINTENANCE_GROUP",
    "OTEL_COLLECTOR_ENDPOINT",
    "TRACER_NAME",
    "WAVE4_MAINTENANCE_ASSETS",
    "configure_otel_sdk",
    "create_ducklake_assets_database",
    "ducklake_encryption_audit_asset",
    "ducklake_expire_snapshots_multi_quadrant_asset",
    "ducklake_iceberg_rest_attach_verify_asset",
    "register_all_asset_tables",
    "register_asset_table",
    "sync_lancedb_to_iceberg",
    "trace_structured_extract",
    "trace_cocoindex_embed",
    "trace_dlt_load",
    "trace_image_gen_chain",
    "trace_lancedb_upsert",
    "trace_litellm_image_gen",
]
