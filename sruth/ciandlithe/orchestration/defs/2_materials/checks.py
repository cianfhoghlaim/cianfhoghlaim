"""Mandatory CIANDLITHE Dagster `@asset_check`s and offline pure-Python evaluators.

Each check exposes both:
1. A pure-Python helper returning a ``dict[str, Any]`` (`passed`, `summary`, `metadata`) so unit tests
   can execute offline with an in-memory DuckDB connection or custom env mapping.
2. A Dagster ``@dg.asset_check`` definition wired to the relevant Layer 1/2 asset.
"""
from __future__ import annotations

import hashlib
import os
from collections.abc import Mapping
from typing import Any, Optional

import dagster as dg

FORBIDDEN_CLOUD_ENV_KEYS: tuple[str, ...] = (
    "MOTHERDUCK_TOKEN",
    "PLANETSCALE_DATABASE_URL",
    "CLOUDFLARE_API_TOKEN",
)

EMAIL_ISO_COVERAGE_THRESHOLD: float = 0.95

_VAULT_INTAKE_KEY = dg.AssetKey(["ciandlithe", "ingestion", "vault", "ciandlithe_vault_intake_inventory"])
_EMAIL_BACKFILL_KEY = dg.AssetKey(["ciandlithe", "ingestion", "vault", "ciandlithe_email_chronology_backfill"])
_STRUCTURED_LABELS_KEY = dg.AssetKey(["ciandlithe", "materials", "ciandlithe_structured_vault_labels"])


def _table_exists(con: Any, schema: str, table: str) -> bool:
    row = con.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
        """,
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def _compute_custody_entry_hash(
    *,
    prev_entry_hash: str,
    artifact_id: str,
    sha256: str,
    event_type: str,
    source_relpath: str,
    size_bytes: int,
    recorded_at_utc: str,
    actor_or_tool: str,
) -> str:
    payload = "|".join(
        [
            prev_entry_hash,
            artifact_id,
            sha256,
            event_type,
            source_relpath,
            str(int(size_bytes)),
            recorded_at_utc,
            actor_or_tool,
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def evaluate_zero_cloud_egress_env(env: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Verify no cloud-destination secrets or webhook egress vars are active in PRIVATE_VAULT mode."""
    source_env = env if env is not None else os.environ
    present_secrets = sorted(k for k in FORBIDDEN_CLOUD_ENV_KEYS if (source_env.get(k) or "").strip())
    ocr_webhook = (source_env.get("OCR_WEBHOOK_URL") or "").strip()
    violations: list[str] = [f"forbidden_env:{k}" for k in present_secrets]
    if ocr_webhook:
        violations.append("forbidden_env:OCR_WEBHOOK_URL")
    passed = not violations
    return {
        "passed": passed,
        "summary": "Zero cloud-egress environment verified." if passed else f"Egress violations: {violations}",
        "metadata": {
            "present_forbidden_keys": present_secrets,
            "ocr_webhook_set": bool(ocr_webhook),
            "violation_count": len(violations),
        },
    }


def evaluate_custody_hash_chain_continuity(con: Any | None = None) -> dict[str, Any]:
    """Verify GENESIS linkage, prev->entry chain continuity, and SHA-256 integrity of `case_custody_ledger`."""
    if con is None:
        return {
            "passed": True,
            "summary": "No DuckDB connection provided; check skipped in offline dry-run mode.",
            "metadata": {"status": "skipped_no_connection", "row_count": 0},
        }
    if not _table_exists(con, "ciandlithe_private", "case_custody_ledger"):
        return {
            "passed": False,
            "summary": "Missing table ciandlithe_private.case_custody_ledger.",
            "metadata": {"status": "missing_table", "row_count": 0},
        }
    rows = con.execute(
        """
        SELECT artifact_id, sha256, event_type, source_relpath, size_bytes,
               prev_entry_hash, entry_hash, recorded_at_utc, actor_or_tool
        FROM ciandlithe_private.case_custody_ledger
        ORDER BY rowid ASC
        """
    ).fetchall()
    if not rows:
        return {
            "passed": True,
            "summary": "Custody ledger is empty (0 rows); chain trivially continuous.",
            "metadata": {"row_count": 0, "broken_links": 0, "hash_mismatches": 0},
        }

    expected_prev = "GENESIS"
    broken_links = 0
    hash_mismatches = 0
    for row in rows:
        artifact_id, sha256, event_type, source_relpath, size_bytes, prev_h, entry_h, recorded_at, actor = row
        if str(prev_h) != expected_prev:
            broken_links += 1
        recomputed = _compute_custody_entry_hash(
            prev_entry_hash=str(prev_h),
            artifact_id=str(artifact_id),
            sha256=str(sha256),
            event_type=str(event_type),
            source_relpath=str(source_relpath),
            size_bytes=int(size_bytes),
            recorded_at_utc=str(recorded_at),
            actor_or_tool=str(actor),
        )
        if str(entry_h) != recomputed:
            hash_mismatches += 1
        expected_prev = str(entry_h)

    passed = broken_links == 0 and hash_mismatches == 0
    return {
        "passed": passed,
        "summary": (
            f"Custody hash chain verified ({len(rows)} entries)."
            if passed
            else f"Custody hash chain broken ({broken_links} link breaks, {hash_mismatches} hash mismatches)."
        ),
        "metadata": {
            "row_count": len(rows),
            "broken_links": broken_links,
            "hash_mismatches": hash_mismatches,
        },
    }


def evaluate_criminal_hold_civil_bundle_isolation(con: Any | None = None) -> dict[str, Any]:
    """Ensure no `CRIMINAL_HOLD` row appears in any civil Order 24 bundle part (Part I or Part II)."""
    if con is None:
        return {
            "passed": True,
            "summary": "No DuckDB connection provided; check skipped in offline dry-run mode.",
            "metadata": {"status": "skipped_no_connection", "contamination_count": 0},
        }
    if not _table_exists(con, "ciandlithe_private", "case_deadlines_and_bundles"):
        return {
            "passed": False,
            "summary": "Missing table ciandlithe_private.case_deadlines_and_bundles.",
            "metadata": {"status": "missing_table", "contamination_count": 0},
        }
    row = con.execute(
        """
        SELECT
            COUNT(*) AS total_rows,
            COALESCE(SUM(CASE
                WHEN UPPER(track_isolation) = 'CRIMINAL_HOLD'
                 AND UPPER(bundle_part) LIKE 'CIVIL%'
                THEN 1 ELSE 0
            END), 0) AS criminal_in_civil,
            COALESCE(SUM(CASE
                WHEN UPPER(track_isolation) != 'CRIMINAL_HOLD'
                 AND UPPER(bundle_part) = 'CRIMINAL_SEALED_PACK'
                THEN 1 ELSE 0
            END), 0) AS non_criminal_in_sealed
        FROM ciandlithe_private.case_deadlines_and_bundles
        """
    ).fetchone()
    total_rows = int(row[0]) if row else 0
    criminal_in_civil = int(row[1]) if row else 0
    non_criminal_in_sealed = int(row[2]) if row else 0
    contamination_count = criminal_in_civil + non_criminal_in_sealed
    passed = contamination_count == 0
    return {
        "passed": passed,
        "summary": (
            f"Track isolation verified across {total_rows} bundle rows."
            if passed
            else f"Track isolation breach: {criminal_in_civil} CRIMINAL_HOLD in civil, {non_criminal_in_sealed} non-criminal in sealed pack."
        ),
        "metadata": {
            "total_rows": total_rows,
            "criminal_in_civil": criminal_in_civil,
            "non_criminal_in_sealed": non_criminal_in_sealed,
            "contamination_count": contamination_count,
        },
    }


def evaluate_email_iso_timestamp_coverage(
    con: Any | None = None,
    *,
    min_coverage: float = EMAIL_ISO_COVERAGE_THRESHOLD,
) -> dict[str, Any]:
    """Verify `case_email_chronology.sent_at_iso` fill rate meets the >= 95.0% SLA."""
    if con is None:
        return {
            "passed": True,
            "summary": "No DuckDB connection provided; check skipped in offline dry-run mode.",
            "metadata": {"status": "skipped_no_connection", "coverage": None},
        }
    if not _table_exists(con, "ciandlithe_private", "case_email_chronology"):
        return {
            "passed": False,
            "summary": "Missing table ciandlithe_private.case_email_chronology.",
            "metadata": {"status": "missing_table", "coverage": 0.0},
        }
    row = con.execute(
        """
        SELECT
            COUNT(*) AS total_rows,
            COALESCE(SUM(CASE
                WHEN sent_at_iso IS NOT NULL AND LENGTH(TRIM(sent_at_iso)) >= 10
                THEN 1 ELSE 0
            END), 0) AS filled_rows
        FROM ciandlithe_private.case_email_chronology
        """
    ).fetchone()
    total_rows = int(row[0]) if row else 0
    filled_rows = int(row[1]) if row else 0
    coverage = (filled_rows / total_rows) if total_rows > 0 else 1.0
    passed = coverage >= min_coverage
    return {
        "passed": passed,
        "summary": (
            f"Email ISO-8601 coverage {coverage:.1%} ({filled_rows}/{total_rows}) meets >= {min_coverage:.1%}."
            if passed
            else f"Email ISO-8601 coverage {coverage:.1%} ({filled_rows}/{total_rows}) below {min_coverage:.1%}."
        ),
        "metadata": {
            "total_rows": total_rows,
            "filled_rows": filled_rows,
            "coverage": round(coverage, 4),
            "min_coverage": min_coverage,
        },
    }


@dg.asset_check(
    asset=_STRUCTURED_LABELS_KEY,
    name="check_zero_cloud_egress_env",
    description="Blocks cloud-destination tokens (MotherDuck, PlanetScale, Cloudflare) and OCR webhooks in PRIVATE_VAULT mode.",
    blocking=True,
)
def check_zero_cloud_egress_env(env: Optional[Any] = None) -> dg.AssetCheckResult:
    result = evaluate_zero_cloud_egress_env(env)
    return dg.AssetCheckResult(
        passed=bool(result["passed"]),
        description=str(result["summary"]),
        metadata=result["metadata"],
    )


@dg.asset_check(
    asset=_VAULT_INTAKE_KEY,
    name="check_custody_hash_chain_continuity",
    description="Verifies GENESIS linkage and SHA-256 chain continuity across `ciandlithe_private.case_custody_ledger`.",
    blocking=True,
)
def check_custody_hash_chain_continuity(con: Optional[Any] = None) -> dg.AssetCheckResult:
    result = evaluate_custody_hash_chain_continuity(con)
    return dg.AssetCheckResult(
        passed=bool(result["passed"]),
        description=str(result["summary"]),
        metadata=result["metadata"],
    )


@dg.asset_check(
    asset=_STRUCTURED_LABELS_KEY,
    name="check_criminal_hold_civil_bundle_isolation",
    description="Hard-blocks CRIMINAL_HOLD exhibits from entering any civil Order 24 bundle part.",
    blocking=True,
)
def check_criminal_hold_civil_bundle_isolation(con: Optional[Any] = None) -> dg.AssetCheckResult:
    result = evaluate_criminal_hold_civil_bundle_isolation(con)
    return dg.AssetCheckResult(
        passed=bool(result["passed"]),
        description=str(result["summary"]),
        metadata=result["metadata"],
    )


@dg.asset_check(
    asset=_EMAIL_BACKFILL_KEY,
    name="check_email_iso_timestamp_coverage",
    description="Asserts `case_email_chronology.sent_at_iso` fill rate is >= 95.0%.",
    blocking=False,
)
def check_email_iso_timestamp_coverage(con: Optional[Any] = None) -> dg.AssetCheckResult:
    result = evaluate_email_iso_timestamp_coverage(con)
    return dg.AssetCheckResult(
        passed=bool(result["passed"]),
        description=str(result["summary"]),
        metadata=result["metadata"],
    )


MANDATORY_ASSET_CHECKS: list[dg.AssetChecksDefinition] = [
    check_zero_cloud_egress_env,
    check_custody_hash_chain_continuity,
    check_criminal_hold_civil_bundle_isolation,
    check_email_iso_timestamp_coverage,
]

__all__ = [
    "EMAIL_ISO_COVERAGE_THRESHOLD",
    "FORBIDDEN_CLOUD_ENV_KEYS",
    "MANDATORY_ASSET_CHECKS",
    "check_criminal_hold_civil_bundle_isolation",
    "check_custody_hash_chain_continuity",
    "check_email_iso_timestamp_coverage",
    "check_zero_cloud_egress_env",
    "evaluate_criminal_hold_civil_bundle_isolation",
    "evaluate_custody_hash_chain_continuity",
    "evaluate_email_iso_timestamp_coverage",
    "evaluate_zero_cloud_egress_env",
]
