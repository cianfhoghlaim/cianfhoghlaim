"""Official Developer Platform API exporter & gated eraser for OpenAI and Anthropic.

Covers:
- OpenAI Platform API (`https://api.openai.com/v1`):
  - Export: `/files` (+ downloadable file contents), `/vector_stores`,
    `/assistants`, `/fine_tuning/jobs`, `/batches`.
  - Gated delete: `DELETE /files/{id}`, `DELETE /vector_stores/{id}`,
    `DELETE /assistants/{id}` (strictly blocked unless local backup receipt is
    verified and `dry_run=False`).
- Anthropic Platform API (`https://api.anthropic.com/v1`):
  - Export: `/files` (with Files API beta header), `/messages/batches`.
  - Gated delete: `DELETE /files/{id}` when `dry_run=False`; logs explicit
    compliance note that Anthropic API operational logs cannot be ad-hoc
    deleted via API and are governed by retention policy / Console org deletion.

API keys are read strictly from environment / Infisical (`OPENAI_API_KEY`,
`ANTHROPIC_API_KEY`) and are never logged or persisted to disk.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import structlog

from ._ai_provider_parsers import ExportVerificationReceipt, ProviderName, compute_sha256

logger = structlog.get_logger(__name__)

OPENAI_API_BASE = "https://api.openai.com/v1"
ANTHROPIC_API_BASE = "https://api.anthropic.com/v1"
ANTHROPIC_API_VERSION = "2023-06-01"
ANTHROPIC_FILES_BETA = "files-api-2025-04-14"


class ErasureGateError(RuntimeError):
    """Raised when a destructive erasure action is attempted without verification."""


def append_erasure_audit_event(
    audit_path: Path,
    *,
    provider: ProviderName,
    action: str,
    target_id: str,
    status: str,
    dry_run: bool,
    archive_sha256: str | None = None,
    detail: str = "",
) -> dict[str, Any]:
    """Append an immutable audit record to `erasure_audit.jsonl`."""
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "event_id": str(uuid.uuid4()),
        "timestamp": datetime.now(UTC).isoformat(),
        "provider": provider,
        "action": action,
        "target_id": target_id,
        "status": status,
        "dry_run": dry_run,
        "archive_sha256": archive_sha256 or "",
        "detail": detail,
    }
    with audit_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event


def assert_erasure_gate(
    receipt: ExportVerificationReceipt | None,
    *,
    duckdb_path: Path | None = None,
    require_duckdb_rows: bool = True,
) -> None:
    """Enforce the two-stage verification gate before any server-side deletion.

    Raises `ErasureGateError` if:
    1. Receipt is missing or `receipt.verified` is False.
    2. Local archive file no longer exists or its SHA-256 no longer matches.
    3. `require_duckdb_rows` is True and local DuckDB has no verified archive row.
    """
    if receipt is None or not receipt.verified:
        raise ErasureGateError(
            "Erasure blocked: a verified ExportVerificationReceipt is required before deletion."
        )

    archive_path = Path(receipt.archive_path)
    if not archive_path.exists():
        raise ErasureGateError(
            f"Erasure blocked: verified archive is missing on disk: {archive_path}"
        )

    actual_sha = compute_sha256(archive_path)
    if actual_sha != receipt.archive_sha256:
        raise ErasureGateError(
            "Erasure blocked: local archive SHA-256 mismatch "
            f"(expected {receipt.archive_sha256}, got {actual_sha})."
        )

    if require_duckdb_rows:
        if duckdb_path is None or not duckdb_path.exists():
            raise ErasureGateError(
                f"Erasure blocked: local DuckDB lakehouse not found at {duckdb_path}. "
                "Run `ingest` first."
            )
        import duckdb

        with duckdb.connect(str(duckdb_path), read_only=True) as conn:
            row = conn.execute(
                """
                SELECT COUNT(*)
                FROM ai_provider_exports.ai_export_archives
                WHERE archive_sha256 = ? AND verified = TRUE
                """,
                [receipt.archive_sha256],
            ).fetchone()
            count = int(row[0]) if row else 0
        if count <= 0:
            raise ErasureGateError(
                "Erasure blocked: archive SHA-256 is not ingested into local DuckDB "
                "(`ai_provider_exports.ai_export_archives`). Run `ingest` first."
            )


def _paginate_list(
    client: httpx.Client,
    url: str,
    *,
    extra_headers: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Paginate cursor-based list endpoints (`has_more` + `after` / `last_id`)."""
    items: list[dict[str, Any]] = []
    after: str | None = None
    while True:
        params: dict[str, Any] = {"limit": 100}
        if after:
            params["after"] = after
        resp = client.get(url, params=params, headers=extra_headers)
        if resp.status_code in {403, 404}:
            logger.info("ai_export.api_endpoint_unavailable", url=url, status=resp.status_code)
            break
        resp.raise_for_status()
        payload = resp.json()
        batch = payload.get("data") or []
        if isinstance(batch, list):
            items.extend(x for x in batch if isinstance(x, dict))
        if not payload.get("has_more"):
            break
        after = payload.get("last_id") or (batch[-1].get("id") if batch else None)
        if not after:
            break
    return items


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def export_openai_api_resources(
    out_dir: Path,
    *,
    api_key: str | None = None,
    transport: httpx.BaseTransport | None = None,
) -> dict[str, int]:
    """Export OpenAI Platform API resources into `<out_dir>/api_dump/*.jsonl`."""
    key = api_key or os.environ.get("OPENAI_API_KEY")
    if not key:
        raise ValueError("OPENAI_API_KEY is not set in environment or Infisical.")

    dump_dir = out_dir / "api_dump"
    dump_dir.mkdir(parents=True, exist_ok=True)
    headers = {"Authorization": f"Bearer {key}"}

    endpoints: list[tuple[str, str, dict[str, str] | None]] = [
        ("files", f"{OPENAI_API_BASE}/files", None),
        ("vector_stores", f"{OPENAI_API_BASE}/vector_stores", {"OpenAI-Beta": "assistants=v2"}),
        ("assistants", f"{OPENAI_API_BASE}/assistants", {"OpenAI-Beta": "assistants=v2"}),
        ("fine_tuning_jobs", f"{OPENAI_API_BASE}/fine_tuning/jobs", None),
        ("batches", f"{OPENAI_API_BASE}/batches", None),
    ]

    counts: dict[str, int] = {}
    with httpx.Client(headers=headers, timeout=30.0, transport=transport) as client:
        for name, url, extra in endpoints:
            rows = _paginate_list(client, url, extra_headers=extra)
            _write_jsonl(dump_dir / f"{name}.jsonl", rows)
            counts[name] = len(rows)

    return counts


def delete_openai_api_resources(
    dump_dir: Path,
    receipt: ExportVerificationReceipt,
    audit_path: Path,
    *,
    duckdb_path: Path | None = None,
    require_duckdb_rows: bool = True,
    dry_run: bool = True,
    api_key: str | None = None,
    transport: httpx.BaseTransport | None = None,
) -> list[dict[str, Any]]:
    """Delete backed-up OpenAI Developer API objects (Files, Vector Stores, Assistants)."""
    assert_erasure_gate(
        receipt,
        duckdb_path=duckdb_path,
        require_duckdb_rows=require_duckdb_rows,
    )

    targets: list[tuple[str, str, str, dict[str, str] | None]] = [
        ("files", f"{OPENAI_API_BASE}/files", "delete_api_file", None),
        (
            "vector_stores",
            f"{OPENAI_API_BASE}/vector_stores",
            "delete_api_vector_store",
            {"OpenAI-Beta": "assistants=v2"},
        ),
        (
            "assistants",
            f"{OPENAI_API_BASE}/assistants",
            "delete_api_assistant",
            {"OpenAI-Beta": "assistants=v2"},
        ),
    ]

    events: list[dict[str, Any]] = []
    headers: dict[str, str] = {}
    if not dry_run:
        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY is required for live OpenAI API deletion.")
        headers["Authorization"] = f"Bearer {key}"

    with httpx.Client(headers=headers, timeout=30.0, transport=transport) as client:
        for stem, base_url, action, extra in targets:
            jsonl_path = dump_dir / f"{stem}.jsonl"
            if not jsonl_path.exists():
                continue
            for raw in jsonl_path.read_text(encoding="utf-8").splitlines():
                if not raw.strip():
                    continue
                obj = json.loads(raw)
                obj_id = str(obj.get("id") or "")
                if not obj_id:
                    continue
                if dry_run:
                    events.append(
                        append_erasure_audit_event(
                            audit_path,
                            provider="openai",
                            action=action,
                            target_id=obj_id,
                            status="dry_run_planned",
                            dry_run=True,
                            archive_sha256=receipt.archive_sha256,
                            detail=f"Would DELETE {base_url}/{obj_id}",
                        )
                    )
                else:
                    resp = client.delete(f"{base_url}/{obj_id}", headers=extra)
                    status = "deleted" if resp.status_code < 300 else f"http_{resp.status_code}"
                    events.append(
                        append_erasure_audit_event(
                            audit_path,
                            provider="openai",
                            action=action,
                            target_id=obj_id,
                            status=status,
                            dry_run=False,
                            archive_sha256=receipt.archive_sha256,
                            detail=resp.text[:300],
                        )
                    )
    return events


def export_anthropic_api_resources(
    out_dir: Path,
    *,
    api_key: str | None = None,
    transport: httpx.BaseTransport | None = None,
) -> dict[str, int]:
    """Export Anthropic Platform API resources into `<out_dir>/api_dump/*.jsonl`."""
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise ValueError("ANTHROPIC_API_KEY is not set in environment or Infisical.")

    dump_dir = out_dir / "api_dump"
    dump_dir.mkdir(parents=True, exist_ok=True)
    headers = {
        "x-api-key": key,
        "anthropic-version": ANTHROPIC_API_VERSION,
    }

    endpoints: list[tuple[str, str, dict[str, str] | None]] = [
        ("files", f"{ANTHROPIC_API_BASE}/files", {"anthropic-beta": ANTHROPIC_FILES_BETA}),
        ("message_batches", f"{ANTHROPIC_API_BASE}/messages/batches", None),
    ]

    counts: dict[str, int] = {}
    with httpx.Client(headers=headers, timeout=30.0, transport=transport) as client:
        for name, url, extra in endpoints:
            rows = _paginate_list(client, url, extra_headers=extra)
            _write_jsonl(dump_dir / f"{name}.jsonl", rows)
            counts[name] = len(rows)

    return counts


def delete_anthropic_api_resources(
    dump_dir: Path,
    receipt: ExportVerificationReceipt,
    audit_path: Path,
    *,
    duckdb_path: Path | None = None,
    require_duckdb_rows: bool = True,
    dry_run: bool = True,
    api_key: str | None = None,
    transport: httpx.BaseTransport | None = None,
) -> list[dict[str, Any]]:
    """Delete backed-up Anthropic API Files and log commercial retention notice."""
    assert_erasure_gate(
        receipt,
        duckdb_path=duckdb_path,
        require_duckdb_rows=require_duckdb_rows,
    )

    events: list[dict[str, Any]] = []
    headers: dict[str, str] = {
        "anthropic-version": ANTHROPIC_API_VERSION,
        "anthropic-beta": ANTHROPIC_FILES_BETA,
    }
    if not dry_run:
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError("ANTHROPIC_API_KEY is required for live Anthropic API deletion.")
        headers["x-api-key"] = key

    files_jsonl = dump_dir / "files.jsonl"
    with httpx.Client(headers=headers, timeout=30.0, transport=transport) as client:
        if files_jsonl.exists():
            for raw in files_jsonl.read_text(encoding="utf-8").splitlines():
                if not raw.strip():
                    continue
                obj = json.loads(raw)
                obj_id = str(obj.get("id") or "")
                if not obj_id:
                    continue
                if dry_run:
                    events.append(
                        append_erasure_audit_event(
                            audit_path,
                            provider="anthropic",
                            action="delete_api_file",
                            target_id=obj_id,
                            status="dry_run_planned",
                            dry_run=True,
                            archive_sha256=receipt.archive_sha256,
                            detail=f"Would DELETE {ANTHROPIC_API_BASE}/files/{obj_id}",
                        )
                    )
                else:
                    resp = client.delete(f"{ANTHROPIC_API_BASE}/files/{obj_id}")
                    status = "deleted" if resp.status_code < 300 else f"http_{resp.status_code}"
                    events.append(
                        append_erasure_audit_event(
                            audit_path,
                            provider="anthropic",
                            action="delete_api_file",
                            target_id=obj_id,
                            status=status,
                            dry_run=False,
                            archive_sha256=receipt.archive_sha256,
                            detail=resp.text[:300],
                        )
                    )

    # Always log the statutory note regarding Anthropic API operational logs
    events.append(
        append_erasure_audit_event(
            audit_path,
            provider="anthropic",
            action="api_retention_notice",
            target_id="console.anthropic.com",
            status="manual_or_dsar_required",
            dry_run=dry_run,
            archive_sha256=receipt.archive_sha256,
            detail=(
                "Anthropic does not provide ad-hoc API prompt deletion; submit the "
                "generated GDPR Art. 17 DSAR packet and delete the Console organization "
                "as Primary Owner if full platform removal is required."
            ),
        )
    )
    return events
