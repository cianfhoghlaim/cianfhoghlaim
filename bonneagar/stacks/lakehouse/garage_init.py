#!/usr/bin/env python3
"""
Garage initialization — Python rewrite of the bash entrypoint.

ADDED 2026-08-24 (lakehouse-stack-doctor-and-env-var-cleanup-v1).
Replaces the 50-line bash script inside the `garage-init` service in
compose.yaml. Uses boto3 (more maintainable, better error handling,
easier to test) instead of raw curl.

Steps:
  1. Wait for the Garage admin API to be healthy
  2. Get the Garage node ID from the layout endpoint
  3. Configure the layout (stage + apply) if not already done
  4. Create the access key (or fetch existing one)
  5. Create the 8 buckets: iceberg, lance, ducklake, ducklake-cianfhoghlaim,
     langfuse-events, langfuse-media, langfuse-exports, mlflow-artifacts
  6. Grant access to the key for each bucket

Environment variables (set via Locket / docker-entrypoint-initdb.d):
  - GARAGE_ADMIN_TOKEN
  - GARAGE_ACCESS_KEY_ID (the name, not the secret)
  - GARAGE_SECRET_ACCESS_KEY
"""
import os
import sys
import time
import logging
from typing import Dict, Optional

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

GARAGE_ADMIN_URL = os.getenv("GARAGE_ADMIN_URL", "http://garage:3904")
GARAGE_S3_ENDPOINT = os.getenv("GARAGE_S3_ENDPOINT", "http://garage:3900")
GARAGE_REGION = os.getenv("GARAGE_REGION", "garage")
GARAGE_ADMIN_TOKEN = os.getenv("GARAGE_ADMIN_TOKEN", "")
GARAGE_ACCESS_KEY_NAME = os.getenv("GARAGE_ACCESS_KEY_ID", "lakehouse")
GARAGE_SECRET_ACCESS_KEY = os.getenv("GARAGE_SECRET_ACCESS_KEY", "")

# 16 buckets created by garage-init (per the lakehouse README + compose.yaml comment)
# ADDED 2026-08-25 (tg4-foghlaim-corpus-v1): `tg4-media` for the TG4 +
# Foghlaim multimodal media corpus (MP4 + VTT + frame PNGs).
# ADDED 2026-12-20 (three-tier-storage-and-compute-architecture): `backrest`
# (Restic volume snapshots) and `archive` (s3_garage provider-agnostic cold tier).
# ADDED 2026-12-26 (ciandlithe-ni-roi-lakehouse-fullstack-v1):
#   - `ciandlithe-osint-ni-roi` (public/OSINT NI+ROI corpus, scoped to `ciandlithe-osint`)
#   - `ciandlithe-private-vault` (strictly private vault, scoped ONLY to `ciandlithe-vault`)
LAKEHOUSE_BUCKETS = [
    "iceberg",                           # Lakekeeper warehouse root
    "lance",                              # Lance Namespace sidecar tables
    "ducklake",                          # DuckLake Parquet files
    "ducklake-cianfhoghlaim",            # MotherDuck BYOB bucket (legacy alias)
    "langfuse-events",                    # Langfuse event analytics
    "langfuse-media",                     # Langfuse media uploads
    "langfuse-exports",                   # Langfuse batch exports
    "mlflow-artifacts",                   # MLflow experiment artifacts
    "tg4-media",                          # TG4 + Foghlaim multimodal corpus
    "cianfhoghlaim",                      # Canonical education curriculum & exam PDF corpus
    "oideachais",                         # Legacy compatibility alias for education corpus
    "backrest",                           # Backrest / Restic deduplicated volume backups
    "archive",                            # Provider-agnostic s3_garage archive/cold tier
    "public-pdfs",                        # Public PDFs served via s3_web :3903 -> docs.cianfhoghlaim.ie (run: garage bucket website --allow public-pdfs; ZERO stedding/ vaults!)
    "ciandlithe-osint-ni-roi",            # Ciandlithe NI/ROI OSINT bucket (scoped key: ciandlithe-osint)
    "ciandlithe-private-vault",           # Ciandlithe private vault bucket (scoped key: ciandlithe-vault; NEVER public)
]

# Scoped access-key allowlists: strict isolation between vault and public/OSINT buckets.
# `ciandlithe-vault` MUST have NO access to any public/shared bucket, and neither
# `lakehouse` nor `ciandlithe-osint` may access `ciandlithe-private-vault`.
SCOPED_ACCESS_KEYS = {
    "ciandlithe-osint": ("ciandlithe-osint-ni-roi",),
    "ciandlithe-vault": ("ciandlithe-private-vault",),
}
LAKEHOUSE_EXCLUDED_BUCKETS = frozenset(
    bucket for buckets in SCOPED_ACCESS_KEYS.values() for bucket in buckets
)
DRY_RUN = os.getenv("DRY_RUN", "false").lower() in ("1", "true", "yes") or "--dry-run" in sys.argv[1:]

MAX_RETRIES = 60
RETRY_DELAY_SECONDS = 2


def _wait_for_garage() -> None:
    """Block until the Garage admin API is reachable."""
    import urllib3
    http = urllib3.PoolManager()
    for attempt in range(MAX_RETRIES):
        try:
            resp = http.request(
                "GET",
                f"{GARAGE_ADMIN_URL}/health",
                timeout=5,
            )
            if resp.status in (200, 503):
                logger.info("Garage admin API is reachable (status=%d, attempt %d)", resp.status, attempt + 1)
                return
        except Exception as e:
            if attempt % 10 == 0:
                logger.info("Waiting for Garage admin API (attempt %d): %s", attempt + 1, e)
        time.sleep(RETRY_DELAY_SECONDS)
    raise RuntimeError(f"Garage admin API not healthy after {MAX_RETRIES} attempts")


def _s3_client() -> boto3.client:
    """Create a boto3 S3 client configured for the Garage admin API."""
    return boto3.client(
        "s3",
        endpoint_url=GARAGE_S3_ENDPOINT,
        aws_access_key_id=GARAGE_ACCESS_KEY_NAME,
        aws_secret_access_key=GARAGE_SECRET_ACCESS_KEY,
        region_name=GARAGE_REGION,
        config=Config(
            retries={"max_attempts": 3, "mode": "standard"},
            connect_timeout=10,
            read_timeout=30,
        ),
    )


def _ensure_layout(s3: boto3.client) -> None:
    """Configure the Garage layout (single-node, replication_factor=1) via Admin API v2."""
    # Get the node ID from /v2/GetClusterStatus
    import urllib3
    import json

    http = urllib3.PoolManager()
    resp = http.request(
        "GET",
        f"{GARAGE_ADMIN_URL}/v2/GetClusterStatus",
        headers={"Authorization": f"Bearer {GARAGE_ADMIN_TOKEN}"},
        timeout=10,
    )
    status = json.loads(resp.data.decode("utf-8"))
    node_id = status.get("node", "")
    if not node_id:
        raise RuntimeError(f"Failed to get node ID from /v2/GetClusterStatus: {status}")

    logger.info("Garage node ID: %s", node_id)

    # Check if layout is already configured
    resp = http.request(
        "GET",
        f"{GARAGE_ADMIN_URL}/v2/GetClusterLayout",
        headers={"Authorization": f"Bearer {GARAGE_ADMIN_TOKEN}"},
        timeout=10,
    )
    layout = json.loads(resp.data.decode("utf-8"))
    layout_version = layout.get("version", 0)

    if layout_version and layout_version > 0:
        logger.info("Layout already configured (version %s)", layout_version)
        return

    logger.info("Configuring Garage layout (stage + apply)...")

    # Stage the layout (single-node, dc1)
    http.request(
        "POST",
        f"{GARAGE_ADMIN_URL}/v2/UpdateClusterLayout",
        headers={
            "Authorization": f"Bearer {GARAGE_ADMIN_TOKEN}",
            "Content-Type": "application/json",
        },
        body=json.dumps(
            {
                "roles": [
                    {
                        "id": node_id,
                        "zone": "dc1",
                        "capacity": 100000000000,
                        "tags": [],
                    }
                ]
            }
        ),
        timeout=10,
    )

    # Apply the layout
    http.request(
        "POST",
        f"{GARAGE_ADMIN_URL}/v2/ApplyClusterLayout",
        headers={
            "Authorization": f"Bearer {GARAGE_ADMIN_TOKEN}",
            "Content-Type": "application/json",
        },
        body=json.dumps({"version": 1}),
        timeout=10,
    )

    logger.info("Garage layout configured successfully")


def _ensure_access_key(key_name: Optional[str] = None, dry_run: bool = False) -> str:
    """Create the named access key (or fetch existing). Returns the access key ID.

    Never logs secretAccessKey. Safe and idempotent when called repeatedly or in dry-run mode.
    """
    import urllib3
    import json

    target_name = key_name or GARAGE_ACCESS_KEY_NAME
    http = urllib3.PoolManager()

    # Check if key already exists first for clean idempotency
    resp = http.request(
        "GET",
        f"{GARAGE_ADMIN_URL}/v2/ListKeys",
        headers={"Authorization": f"Bearer {GARAGE_ADMIN_TOKEN}"},
        timeout=10,
    )
    if resp.status == 200:
        keys = json.loads(resp.data.decode("utf-8"))
        for entry in keys or []:
            if entry.get("name") == target_name:
                access_key_id = entry.get("accessKeyId") or entry.get("id", "")
                logger.info(
                    "Access key %s already exists (accessKeyId=%s)",
                    target_name,
                    access_key_id[:16] + "...",
                )
                return access_key_id

    if dry_run:
        logger.info("[DRY-RUN] Would create access key '%s'", target_name)
        return f"dry-run:{target_name}"

    # Create the key
    resp = http.request(
        "POST",
        f"{GARAGE_ADMIN_URL}/v2/CreateKey",
        headers={
            "Authorization": f"Bearer {GARAGE_ADMIN_TOKEN}",
            "Content-Type": "application/json",
        },
        body=json.dumps({"name": target_name}),
        timeout=10,
    )
    if resp.status == 200:
        key_data = json.loads(resp.data.decode("utf-8"))
        access_key_id = key_data.get("accessKeyId", "")
        logger.info(
            "Created access key %s (accessKeyId=%s)",
            target_name,
            access_key_id[:16] + "...",
        )
        return access_key_id

    raise RuntimeError(f"Failed to create or fetch access key {target_name}")


def _grant_bucket_access(
    http,
    bucket_name: str,
    access_key_id: str,
    key_label: str,
    dry_run: bool = False,
) -> None:
    """Grant read+write+owner permissions for a single key on a single bucket."""
    import json

    if dry_run:
        logger.info(
            "[DRY-RUN] Would grant access to bucket '%s' for key '%s'",
            bucket_name,
            key_label,
        )
        return

    resp = http.request(
        "GET",
        f"{GARAGE_ADMIN_URL}/v2/GetBucketInfo?globalAlias={bucket_name}",
        headers={"Authorization": f"Bearer {GARAGE_ADMIN_TOKEN}"},
        timeout=10,
    )
    bucket_data = json.loads(resp.data.decode("utf-8"))
    if not bucket_data:
        logger.warning("Could not find bucket ID for '%s' — skipping permission grant", bucket_name)
        return

    bucket_id = bucket_data.get("id", "")
    if not bucket_id:
        return

    http.request(
        "POST",
        f"{GARAGE_ADMIN_URL}/v2/AllowBucketKey",
        headers={
            "Authorization": f"Bearer {GARAGE_ADMIN_TOKEN}",
            "Content-Type": "application/json",
        },
        body=json.dumps(
            {
                "bucketId": bucket_id,
                "accessKeyId": access_key_id,
                "permissions": {"read": True, "write": True, "owner": True},
            }
        ),
        timeout=10,
    )
    logger.info(
        "Granted access to bucket '%s' for key '%s' (%s)",
        bucket_name,
        key_label,
        access_key_id[:16] + "...",
    )


def _ensure_buckets(
    s3: boto3.client,
    access_key_id: str,
    scoped_key_ids: Optional[Dict[str, str]] = None,
    dry_run: bool = False,
) -> None:
    """Create lakehouse buckets and apply strictly scoped per-bucket key allowlists."""
    import urllib3

    http = urllib3.PoolManager()
    scoped_key_ids = scoped_key_ids or {}

    # Get existing buckets (idempotent — skip those that already exist)
    existing = {b["Name"] for b in s3.list_buckets().get("Buckets", [])}

    # Create missing buckets
    for bucket_name in LAKEHOUSE_BUCKETS:
        if bucket_name in existing:
            logger.info("Bucket '%s' already exists", bucket_name)
            continue

        if dry_run:
            logger.info("[DRY-RUN] Would create bucket '%s'", bucket_name)
            continue

        try:
            s3.create_bucket(Bucket=bucket_name)
            logger.info("Created bucket '%s'", bucket_name)
        except ClientError as e:
            # If another race condition created it, ignore
            if e.response.get("Error", {}).get("Code") in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
                logger.info("Bucket '%s' created concurrently", bucket_name)
            else:
                raise

    # Grant the shared `lakehouse` key access ONLY to non-scoped buckets
    for bucket_name in LAKEHOUSE_BUCKETS:
        if bucket_name in LAKEHOUSE_EXCLUDED_BUCKETS:
            logger.info(
                "Skipping shared key '%s' grant on isolated bucket '%s'",
                GARAGE_ACCESS_KEY_NAME,
                bucket_name,
            )
            continue
        _grant_bucket_access(http, bucket_name, access_key_id, GARAGE_ACCESS_KEY_NAME, dry_run=dry_run)

    # Grant each scoped key access ONLY to its explicit allowlist
    for key_name, allowed_buckets in SCOPED_ACCESS_KEYS.items():
        key_id = scoped_key_ids.get(key_name)
        if not key_id:
            logger.warning("Scoped key '%s' ID unavailable — skipping grants", key_name)
            continue
        for bucket_name in allowed_buckets:
            _grant_bucket_access(http, bucket_name, key_id, key_name, dry_run=dry_run)


def main() -> int:
    """Entry point for the garage-init service."""
    if not GARAGE_ADMIN_TOKEN or not GARAGE_SECRET_ACCESS_KEY:
        logger.error(
            "Missing required env vars: GARAGE_ADMIN_TOKEN + GARAGE_SECRET_ACCESS_KEY"
        )
        return 1

    try:
        if DRY_RUN:
            logger.info("Running in DRY-RUN mode (no mutating key/bucket calls will be made)")

        logger.info("Waiting for Garage admin API at %s...", GARAGE_ADMIN_URL)
        _wait_for_garage()

        s3 = _s3_client()
        if not DRY_RUN:
            logger.info("Configuring Garage layout...")
            _ensure_layout(s3)
        else:
            logger.info("[DRY-RUN] Skipping Garage layout mutation")

        logger.info("Ensuring access key '%s'...", GARAGE_ACCESS_KEY_NAME)
        access_key_id = _ensure_access_key(GARAGE_ACCESS_KEY_NAME, dry_run=DRY_RUN)

        scoped_key_ids: Dict[str, str] = {}
        for scoped_name in SCOPED_ACCESS_KEYS:
            logger.info("Ensuring scoped access key '%s'...", scoped_name)
            scoped_key_ids[scoped_name] = _ensure_access_key(scoped_name, dry_run=DRY_RUN)

        logger.info("Ensuring %d buckets...", len(LAKEHOUSE_BUCKETS))
        _ensure_buckets(s3, access_key_id, scoped_key_ids=scoped_key_ids, dry_run=DRY_RUN)

        logger.info("Garage initialization complete ✓")
        return 0
    except Exception as e:
        logger.exception("Garage initialization failed: %s", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
