"""
Google Takeout DLT source (Phase 1: filesystem only).

Indexes files in a per-account `Takeout/<account_label>/` directory.
Configuration is loaded from `author_archive_accounts.yaml` at the repo root
(or `AUTHOR_ARCHIVE_ACCOUNTS_PATH`).

Yields 4 resources per account:
1. `takeout_index` — one row per file with `account`, `mime_type`, `modified_at`.
2. `takeout_pdf_documents` — PDF with pymupdf extraction.
3. `takeout_word_documents` — DOCX with python-docx extraction.
4. `takeout_google_docs` — files with the `application/vnd.google-apps.document`
   MIME type (as exported to .docx/.pdf in the Takeout).

Phase 2 exports (`phase2_oauth_drive_export` and `phase2_gmail_export`)
read local Drive export manifests/files and Gmail Takeout `.mbox`/JSON
threads (`from:gemini.google.com`) offline-first from Takeout directories
or `stedding/ingest_queue/google_takeout/`.

Reference: openspec/changes/author-archive-gemini-and-uos-ingestion/specs/google-takeout-ingestion/spec.md
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import dlt
import structlog

from ._scanner import (
    PathGrammar,
    extract_content,
    scan_directory,
)
from ._takeout_paths import (
    TakeoutAccountConfig,
    load_takeout_accounts,
)

logger = structlog.get_logger(__name__)

# Default path of the accounts YAML. Overridden by the AUTHOR_ARCHIVE_ACCOUNTS_PATH env var.
DEFAULT_ACCOUNTS_PATH = Path(
    os.environ.get(
        "AUTHOR_ARCHIVE_ACCOUNTS_PATH",
        str(Path.cwd() / "author_archive_accounts.yaml"),
    )
)


# Common MIME-type heuristic from file extension.
_EXT_TO_MIME: dict[str, str] = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".doc": "application/msword",
    ".html": "text/html",
    ".htm": "text/html",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".json": "application/json",
    ".csv": "text/csv",
    ".zip": "application/zip",
    ".eml": "message/rfc822",
    ".mbox": "application/mbox",
}


# ============================================================================
# DLT source (one per account — generator function)
# ============================================================================


def _takeout_grammar_for_account(account: TakeoutAccountConfig) -> PathGrammar:
    """Build a permissive PathGrammar for a Takeout directory."""
    return PathGrammar(
        subject_paths={},
        course_code_pattern=None,
        handwriting_extensions=set(),
        handwriting_subdirs=set(),
    )


def _detect_mime(path: Path) -> str:
    """Heuristic MIME-type from file extension. Falls back to `application/octet-stream`."""
    suffix = path.suffix.lower()
    if suffix in _EXT_TO_MIME:
        return _EXT_TO_MIME[suffix]
    if suffix in {".gdoc", ".gsheet", ".gslides", ".gdraw", ".gmap"}:
        # Google-native formats are exposed in the Takeout as their export mirror.
        return "application/vnd.google-apps.document"
    return "application/octet-stream"


def _gpg_recipients() -> list[str] | None:
    """
    Look up the workstation's GPG key fingerprint (if any).

    Returns None if GPG is unavailable or no key is present. The OCR/GPG
    encoder at `cianfhoghlaim/dlt_sources/leabharlann/_gpg.py` (future work)
    will be the consumer.
    """
    try:
        import subprocess  # noqa: F401
    except ImportError:
        return None
    # Stub: GPG encryption is a Phase 2 concern. The spec notes that the
    # `gpg_encrypt_paths` knob defaults empty, so this is a no-op in Phase 1.
    return None


def _takeout_resource_for_account(
    account: TakeoutAccountConfig,
    grammar: PathGrammar,
    gpg_recipients: list[str] | None,
) -> Iterator[dict[str, Any]]:
    """Walk `account.takeout_path` and yield one index row per file."""
    if not account.takeout_path.exists():
        logger.warning(
            "takeout_path_not_found",
            account_label=account.account_label,
            path=str(account.takeout_path),
        )
        return

    for path in account.takeout_path.rglob("*"):
        if not path.is_file():
            continue

        try:
            rel = path.relative_to(account.takeout_path)
        except ValueError:
            rel = path

        rel_str = str(rel)
        is_gpg = account.is_gpg_path(rel_str)
        if is_gpg and not gpg_recipients:
            logger.debug(
                "gpg_path_skipped_no_recipients",
                account_label=account.account_label,
                path=rel_str,
            )
            is_gpg = False

        # Derive `domain` from the top-level Takeout folder (e.g. "Drive",
        # "Gmail", "Gemini Apps") — Takeout exports nest by product.
        domain = "other"
        if rel.parts:
            top = rel.parts[0]
            normalised = re.sub(r"[^a-z0-9]+", "_", top.lower()).strip("_")
            domain = normalised or "other"

        stat = path.stat()
        yield {
            "id": f"{account.account_label}:{rel_str}",
            "file_path": str(path),
            "relative_path": rel_str,
            "file_name": path.name,
            "file_size": stat.st_size,
            "mime_type": _detect_mime(path),
            "account": account.account_label,
            "domain": domain,
            "default_domain": account.default_domain,
            "modified_at": stat.st_mtime,
            "gpg_required": is_gpg,
            "gpg_fingerprint": gpg_recipients[0] if is_gpg and gpg_recipients else None,
            "discovered_at": _now_iso(),
        }


def _now_iso() -> str:
    from datetime import UTC, datetime

    return datetime.now(UTC).isoformat()


# ============================================================================
# DLT source definition
# ============================================================================


@dlt.source(name="author_archive_takeout")
def google_takeout_source(
    config_path: str | Path | None = None,
    account_label: str | None = None,
):
    """
    DLT source for Google Takeout directories (Phase 1: filesystem only).

    Args:
        config_path: Path to the `author_archive_accounts.yaml` file. Defaults
            to the env var `AUTHOR_ARCHIVE_ACCOUNTS_PATH` or
            `./author_archive_accounts.yaml` at CWD.
        account_label: If set, only the named account is processed (Dagster
            partition key). If None, all configured accounts are processed.
    """
    accounts = load_takeout_accounts(config_path=config_path)
    gpg_recipients = _gpg_recipients()

    selected: list[TakeoutAccountConfig] = []
    if account_label is not None:
        for a in accounts:
            if a.account_label == account_label:
                selected = [a]
                break
    else:
        selected = list(accounts)

    @dlt.resource(
        name="takeout_index",
        write_disposition="merge",
        primary_key=["account", "relative_path"],
        columns={
            "account": {"partition": True},
            "domain": {"partition": True},
        },
    )
    def takeout_index() -> Iterator[dict[str, Any]]:
        """One row per file in the Takeout (across all configured accounts)."""
        for account in selected:
            grammar = _takeout_grammar_for_account(account)
            yield from _takeout_resource_for_account(account, grammar, gpg_recipients)

    @dlt.resource(
        name="takeout_pdf_documents",
        write_disposition="merge",
        primary_key=["account", "relative_path"],
    )
    def takeout_pdf_documents() -> Iterator[dict[str, Any]]:
        """PDF files in the Takeout, with pymupdf extraction."""
        for account in selected:
            grammar = _takeout_grammar_for_account(account)
            for row in scan_directory(
                base_path=account.takeout_path,
                grammar=grammar,
                account=account.account_label,
                file_types=["pdf"],
            ):
                row = extract_content(row, account.takeout_path, grammar)
                yield row

    @dlt.resource(
        name="takeout_word_documents",
        write_disposition="merge",
        primary_key=["account", "relative_path"],
    )
    def takeout_word_documents() -> Iterator[dict[str, Any]]:
        """DOCX files in the Takeout, with python-docx extraction."""
        for account in selected:
            grammar = _takeout_grammar_for_account(account)
            for row in scan_directory(
                base_path=account.takeout_path,
                grammar=grammar,
                account=account.account_label,
                file_types=["word"],
            ):
                row = extract_content(row, account.takeout_path, grammar)
                yield row

    @dlt.resource(
        name="takeout_google_docs",
        write_disposition="merge",
        primary_key=["account", "relative_path"],
    )
    def takeout_google_docs() -> Iterator[dict[str, Any]]:
        """Google-Docs-native files (`.gdoc`/`.gsheet`/`.gslides`/etc.) — emitted as index rows."""
        for account in selected:
            grammar = _takeout_grammar_for_account(account)
            for row in _takeout_resource_for_account(
                account, grammar, gpg_recipients
            ):
                if row["mime_type"] == "application/vnd.google-apps.document":
                    yield row

    return takeout_index, takeout_pdf_documents, takeout_word_documents, takeout_google_docs


def create_takeout_pipeline(
    destination: str = "duckdb",
    dataset_name: str = "author_archive_takeout",
) -> dlt.Pipeline:
    """Create a DLT pipeline for the Takeout source (convenience helper)."""
    return dlt.pipeline(
        pipeline_name="author_archive_takeout_pipeline",
        destination=destination,
        dataset_name=dataset_name,
    )


# ============================================================================
# Phase 2 Drive & Gmail Takeout / Local Ingest-Queue Readers
# ============================================================================


def _default_takeout_queue_dir() -> Path:
    return (
        Path(
            os.getenv(
                "STEDDING_INGEST_QUEUE",
                str(Path(__file__).resolve().parents[2] / "stedding" / "ingest_queue"),
            )
        )
        / "google_takeout"
    )


@dlt.resource(
    name="takeout_oauth_drive_exports",
    write_disposition="merge",
    primary_key=["account", "file_id"],
)
def phase2_oauth_drive_export(
    export_dir: str | Path | None = None,
    accounts_path: str | Path | None = None,
    account_filter: str | None = None,
) -> Iterator[dict[str, Any]]:
    """Ingest exported Google Drive files & manifests from Takeout or `stedding/ingest_queue/google_takeout/drive/`."""
    import hashlib
    import json
    from datetime import UTC, datetime

    candidate_dirs: list[tuple[str, Path]] = []
    if export_dir is not None:
        candidate_dirs.append((account_filter or "default", Path(export_dir).expanduser()))
    else:
        queue_drive = _default_takeout_queue_dir() / "drive"
        if queue_drive.is_dir():
            candidate_dirs.append((account_filter or "ingest_queue", queue_drive))
        cfg_path = Path(accounts_path) if accounts_path else DEFAULT_ACCOUNTS_PATH
        if cfg_path.is_file():
            for acc in load_takeout_accounts(cfg_path):
                if account_filter and acc.label != account_filter:
                    continue
                drive_sub = acc.takeout_path / "Drive"
                if drive_sub.is_dir():
                    candidate_dirs.append((acc.label, drive_sub))

    for account_label, root_dir in candidate_dirs:
        if not root_dir.is_dir():
            continue
        for file_path in sorted(root_dir.rglob("*")):
            if not file_path.is_file() or file_path.name.startswith("."):
                continue
            rel = str(file_path.relative_to(root_dir))
            if file_path.suffix == ".json" and file_path.name.endswith("-metadata.json"):
                continue
            stat = file_path.stat()
            sha = hashlib.sha256(file_path.read_bytes()).hexdigest()
            meta_sidecar = file_path.with_name(f"{file_path.name}-metadata.json")
            sidecar_data: dict[str, Any] = {}
            if meta_sidecar.is_file():
                try:
                    sidecar_data = json.loads(meta_sidecar.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    sidecar_data = {}
            yield {
                "account": account_label,
                "file_id": str(sidecar_data.get("id") or sha[:24]),
                "file_name": file_path.name,
                "relative_path": rel,
                "mime_type": str(sidecar_data.get("mimeType") or _detect_mime(file_path)),
                "size_bytes": stat.st_size,
                "sha256": sha,
                "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat(),
                "source": "google_drive_export",
            }


@dlt.resource(
    name="takeout_gmail_threads",
    write_disposition="merge",
    primary_key=["message_id"],
)
def phase2_gmail_export(
    mbox_or_dir: str | Path | None = None,
    sender_filter: str = "gemini.google.com",
) -> Iterator[dict[str, Any]]:
    """Ingest Gmail Takeout `.mbox` / JSON threads matching `sender_filter` (default `gemini.google.com`)."""
    import contextlib
    import hashlib
    import json
    import mailbox

    target = Path(mbox_or_dir).expanduser() if mbox_or_dir else (_default_takeout_queue_dir() / "gmail")
    if not target.exists():
        return

    files = [target] if target.is_file() else sorted(target.rglob("*"))
    needle = sender_filter.lower().strip()

    for fpath in files:
        if not fpath.is_file():
            continue
        if fpath.suffix in {".json", ".jsonl"}:
            try:
                raw = fpath.read_text(encoding="utf-8")
                items = (
                    [json.loads(line) for line in raw.splitlines() if line.strip()]
                    if fpath.suffix == ".jsonl"
                    else json.loads(raw)
                )
                if isinstance(items, dict):
                    items = [items]
                for item in items:
                    sender = str(item.get("sender") or item.get("from") or "")
                    if needle and needle not in sender.lower():
                        continue
                    mid = str(
                        item.get("message_id")
                        or hashlib.sha256(f"{fpath.name}:{sender}:{item.get('subject', '')}".encode()).hexdigest()[:24]
                    )
                    yield {
                        "message_id": mid,
                        "subject": str(item.get("subject", "")),
                        "sender": sender,
                        "recipient": str(item.get("to", "")),
                        "date": str(item.get("date", "")),
                        "snippet": str(item.get("snippet") or item.get("body", ""))[:1000],
                        "source_file": str(fpath),
                    }
            except (OSError, ValueError):
                continue
        elif fpath.suffix == ".mbox":
            mbox = mailbox.mbox(str(fpath))
            try:
                for idx, msg in enumerate(mbox):
                    sender = str(msg.get("From", ""))
                    if needle and needle not in sender.lower():
                        continue
                    raw_mid = str(msg.get("Message-ID", "")).strip()
                    mid = raw_mid or hashlib.sha256(f"{fpath.name}:{idx}:{sender}".encode()).hexdigest()[:24]
                    body_excerpt = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                payload = part.get_payload(decode=True)
                                if isinstance(payload, bytes):
                                    body_excerpt = payload.decode("utf-8", errors="replace")[:1000]
                                    break
                    else:
                        payload = msg.get_payload(decode=True)
                        if isinstance(payload, bytes):
                            body_excerpt = payload.decode("utf-8", errors="replace")[:1000]
                    yield {
                        "message_id": mid,
                        "subject": str(msg.get("Subject", "")),
                        "sender": sender,
                        "recipient": str(msg.get("To", "")),
                        "date": str(msg.get("Date", "")),
                        "snippet": body_excerpt,
                        "source_file": str(fpath),
                    }
            finally:
                with contextlib.suppress(mailbox.Error, OSError):
                    mbox.close()


__all__ = [
    "DEFAULT_ACCOUNTS_PATH",
    "create_takeout_pipeline",
    "google_takeout_source",
    "phase2_gmail_export",
    "phase2_oauth_drive_export",
]
