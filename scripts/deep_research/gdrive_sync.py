#!/usr/bin/env python3
"""Incremental Google Drive -> `stedding/deep_research/gdrive_exports/` Sync Bridge.

Bridges Gemini Deep Research exports created via "Export to Docs" on
`gemini.google.com` (mobile or web) into the local zero-egress vault at
`stedding/deep_research/gdrive_exports/` so DLT (`deep_research_lakehouse_source`),
CocoIndex 1.4 (`deep_research_flow_app`), and Google ADK 2.16+
(`deep_research_to_lakehouse_workflow`) index them automatically.

Two discovery modes:
  1. Dedicated folder mode (default): syncs Google Docs from
     `My Drive/Gemini Deep Research/` (or `GEMINI_GDRIVE_FOLDER_ID`).
  2. Root backfill mode (`--scan-root`): scans `My Drive/` root `.gdoc` stubs
     (macOS Google Drive FileProvider 178-byte JSON pointers) or Drive API root,
     collapsing `(1)`/`(2)`/`(3)` duplicate exports to the newest revision.

Two export transports (no browser scraping):
  1. `gdrive-cli`: uses the Antigravity `gdrive` plugin CLI when authenticated.
  2. `drive-api`: uses `google-api-python-client` + `google-auth-oauthlib` with
     OAuth2 token cached in `stedding/credentials/gdrive_deep_research_token.json`
     (gitignored, `0o600`).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from fnmatch import fnmatch
from pathlib import Path
from typing import Any, Literal, Protocol

import structlog

logger = structlog.get_logger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dlt_sources.common.destinations.gdrive_rclone import DEFAULT_VAULT_EXCLUDES  # noqa: E402

DEFAULT_GDRIVE_REMOTE = os.environ.get("CIANFHOGHLAIM_GDRIVE_REMOTE", "gdrive")
DEFAULT_OUTPUT_DIR = Path(
    os.environ.get(
        "CIANFHOGHLAIM_GDRIVE_EXPORTS_PATH",
        str(REPO_ROOT / "stedding" / "deep_research" / "gdrive_exports"),
    )
)
DEFAULT_FOLDER_NAME = os.environ.get(
    "GEMINI_GDRIVE_FOLDER_NAME", "Gemini Deep Research"
)
DEFAULT_FOLDER_ID = os.environ.get("GEMINI_GDRIVE_FOLDER_ID", "").strip() or None
DEFAULT_CREDENTIALS_DIR = REPO_ROOT / "stedding" / "credentials"
DEFAULT_TOKEN_PATH = DEFAULT_CREDENTIALS_DIR / "gdrive_deep_research_token.json"
DEFAULT_OAUTH_CLIENT_PATH = DEFAULT_CREDENTIALS_DIR / "gdrive_oauth_client.json"
MANIFEST_FILENAME = ".gdrive_manifest.json"
DRIVE_READONLY_SCOPE = "https://www.googleapis.com/auth/drive.readonly"

ExportFormat = Literal["md", "docx"]

EXPORT_MIME_TYPES: dict[ExportFormat, str] = {
    "md": "text/markdown",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

_DUP_SUFFIX_RE = re.compile(r"(?:\s*\(\d+\))+$")
_SLUG_RE = re.compile(r"[^a-z0-9]+")
_GOOGLE_DOC_URL_RE = re.compile(
    r"(?:/document/d/|/file/d/|[?&]id=)([A-Za-z0-9_-]{10,})"
)
_RAW_DOC_ID_RE = re.compile(r"^[A-Za-z0-9_-]{10,}$")


def extract_doc_id_from_url(url_or_id: str) -> str:
    """Extract a Google Doc ID from a full Docs/Drive URL or validate a raw ID."""
    cleaned = url_or_id.strip()
    if not cleaned:
        raise ValueError("Empty Google Doc URL or ID.")
    m = _GOOGLE_DOC_URL_RE.search(cleaned)
    if m:
        return m.group(1)
    if _RAW_DOC_ID_RE.match(cleaned):
        return cleaned
    raise ValueError(
        f"Could not extract a Google Doc ID from {url_or_id!r}. "
        "Pass a Google Docs URL (https://docs.google.com/document/d/<ID>/edit) or raw Doc ID."
    )


def detect_local_gdrive_my_drive() -> Path | None:
    """Locate the macOS Google Drive FileProvider `My Drive` directory if mounted."""
    env_override = os.environ.get("GEMINI_GDRIVE_LOCAL_ROOT", "").strip()
    if env_override:
        p = Path(env_override).expanduser()
        return p if p.is_dir() else None

    cloud_storage = Path.home() / "Library" / "CloudStorage"
    if not cloud_storage.is_dir():
        return None
    for candidate in sorted(cloud_storage.glob("GoogleDrive-*")):
        my_drive = candidate / "My Drive"
        if my_drive.is_dir():
            return my_drive
    return None


@dataclass(frozen=True)
class GDriveDocRecord:
    """Metadata for a single Google Doc discovered via Drive API or `.gdoc` stub."""

    doc_id: str
    title: str
    modified_time: str
    web_view_link: str
    source_mode: str = "drive_api"
    local_stub_path: str | None = None
    superseded_ids: tuple[str, ...] = ()


@dataclass
class SyncResult:
    """Structured summary returned by `sync_gdrive_deep_research()`."""

    scanned_count: int = 0
    deduped_count: int = 0
    exported_count: int = 0
    skipped_unchanged: int = 0
    skipped_non_research: int = 0
    failed_count: int = 0
    changed_paths: list[str] = field(default_factory=list)
    manifest_path: str = ""
    output_dir: str = ""
    dry_run: bool = False
    transport: str = "none"
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class DriveExporter(Protocol):
    """Minimal protocol for exporting a Google Doc by `doc_id`."""

    name: str

    def list_folder_docs(
        self,
        *,
        folder_name: str,
        folder_id: str | None = None,
        scan_root: bool = False,
    ) -> list[GDriveDocRecord]: ...

    def get_doc_metadata(self, doc_id: str) -> GDriveDocRecord: ...

    def export_doc(self, doc_id: str, *, export_format: ExportFormat) -> bytes: ...


def normalize_doc_title(title: str) -> str:
    """Strip `.gdoc` suffix and trailing Google Drive duplicate counters like `(1)`."""
    cleaned = title.strip()
    if cleaned.lower().endswith(".gdoc"):
        cleaned = cleaned[:-5].strip()
    cleaned = _DUP_SUFFIX_RE.sub("", cleaned).strip()
    return re.sub(r"\s+", " ", cleaned)


def slugify_doc_title(title: str, doc_id: str) -> str:
    """Build a deterministic, filesystem-safe filename stem."""
    base = _SLUG_RE.sub("_", normalize_doc_title(title).lower()).strip("_")[:72]
    if not base:
        base = "gemini_deep_research"
    short_id = re.sub(r"[^a-zA-Z0-9]", "", doc_id)[:10] or "doc"
    return f"{base}__{short_id}"


def collapse_duplicate_docs(records: list[GDriveDocRecord]) -> list[GDriveDocRecord]:
    """Collapse `(1)`/`(2)`/`(3)` duplicate Google Docs to the newest revision per title."""
    groups: dict[str, list[GDriveDocRecord]] = {}
    for rec in records:
        key = normalize_doc_title(rec.title).lower()
        groups.setdefault(key, []).append(rec)

    collapsed: list[GDriveDocRecord] = []
    for group in groups.values():
        # Sort newest modified_time first; prefer canonical (un-numbered) title on ties.
        ordered = sorted(
            group,
            key=lambda r: (
                r.modified_time,
                0 if _DUP_SUFFIX_RE.search(r.title.removesuffix(".gdoc")) else 1,
                r.doc_id,
            ),
            reverse=True,
        )
        winner = ordered[0]
        superseded = tuple(
            r.doc_id for r in ordered[1:] if r.doc_id != winner.doc_id
        )
        collapsed.append(
            GDriveDocRecord(
                doc_id=winner.doc_id,
                title=normalize_doc_title(winner.title),
                modified_time=winner.modified_time,
                web_view_link=winner.web_view_link,
                source_mode=winner.source_mode,
                local_stub_path=winner.local_stub_path,
                superseded_ids=superseded,
            )
        )
    collapsed.sort(key=lambda r: r.modified_time, reverse=True)
    return collapsed


def discover_local_gdoc_stubs(
    root_dir: Path,
    *,
    folder_name: str = DEFAULT_FOLDER_NAME,
    scan_root: bool = False,
) -> list[GDriveDocRecord]:
    """Discover `.gdoc` JSON pointer stubs from macOS Google Drive FileProvider."""
    search_dirs: list[Path] = []
    dedicated = root_dir / folder_name
    if dedicated.is_dir():
        search_dirs.append(dedicated)
    if scan_root and root_dir.is_dir():
        search_dirs.append(root_dir)
    if not search_dirs:
        return []

    seen_ids: set[str] = set()
    records: list[GDriveDocRecord] = []
    for directory in search_dirs:
        for stub in sorted(directory.glob("*.gdoc")):
            if not stub.is_file():
                continue
            stub_posix = stub.as_posix()
            if any(fnmatch(stub_posix, pat) or fnmatch(f"/{stub_posix}", pat) for pat in DEFAULT_VAULT_EXCLUDES):
                continue
            try:
                payload = json.loads(stub.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("gdrive_stub_parse_failed", path=str(stub), error=str(exc))
                continue
            doc_id = str(payload.get("doc_id") or "").strip()
            if not doc_id or doc_id in seen_ids:
                continue
            seen_ids.add(doc_id)
            stat = stub.stat()
            mtime_iso = datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat()
            url = str(
                payload.get("url")
                or f"https://docs.google.com/document/d/{doc_id}/edit"
            )
            records.append(
                GDriveDocRecord(
                    doc_id=doc_id,
                    title=stub.stem,
                    modified_time=mtime_iso,
                    web_view_link=url,
                    source_mode="local_gdoc_stub",
                    local_stub_path=str(stub),
                )
            )
    return records


def format_markdown_with_frontmatter(
    markdown_body: str,
    record: GDriveDocRecord,
) -> str:
    """Prepend YAML provenance frontmatter to an exported Markdown document."""
    safe_title = record.title.replace('"', '\\"')
    lines = [
        "---",
        f'gdrive_doc_id: "{record.doc_id}"',
        f'gdrive_title: "{safe_title}"',
        f'gdrive_modified_time: "{record.modified_time}"',
        f'gdrive_url: "{record.web_view_link}"',
        'origin_surface: "gemini_web_google_docs_export"',
        'export_format: "markdown"',
    ]
    if record.superseded_ids:
        joined = ", ".join(f'"{sid}"' for sid in record.superseded_ids)
        lines.append(f"gdrive_superseded_ids: [{joined}]")
    lines.append("---")
    lines.append("")
    return "\n".join(lines) + markdown_body.lstrip("\ufeff")


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Extract simple YAML frontmatter key/value pairs and return `(meta, body)`."""
    if not text.startswith("---\n"):
        return {}, text
    end_idx = text.find("\n---\n", 4)
    if end_idx == -1:
        return {}, text
    raw_header = text[4:end_idx]
    body = text[end_idx + 5 :]
    meta: dict[str, str] = {}
    for line in raw_header.splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        k = key.strip()
        v = val.strip().strip('"').strip("'")
        if k:
            meta[k] = v
    return meta, body


def is_likely_deep_research_markdown(text: str) -> bool:
    """Heuristic filter to separate Deep Research reports from short personal notes."""
    stripped = text.strip()
    if len(stripped) < 1200:
        return False
    low = stripped.lower()
    if "works cited" in low or "references" in low or "sources" in low:
        return True
    heading_count = sum(1 for ln in stripped.splitlines() if ln.lstrip().startswith("#"))
    url_count = len(re.findall(r"https?://\S+", stripped))
    return heading_count >= 3 or url_count >= 4


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    if not manifest_path.is_file():
        return {"version": 1, "docs": {}}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("docs"), dict):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"version": 1, "docs": {}}


def save_manifest(manifest_path: Path, manifest: dict[str, Any]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest["updated_at"] = datetime.now(UTC).isoformat()
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")


class GDriveCliExporter:
    """Transport backed by the installed Antigravity `gdrive` plugin CLI (`gdrive readonly ...`)."""

    name = "gdrive-cli"

    def __init__(
        self,
        binary: str = "gdrive",
        quota_project_id: str | None = None,
    ) -> None:
        self.binary = binary
        self.quota_project_id = (
            quota_project_id
            or os.environ.get("GDRIVE_QUOTA_PROJECT_ID", "").strip()
            or None
        )

    def _base_cmd(self, args: list[str]) -> list[str]:
        cmd = [self.binary, *args]
        if self.quota_project_id:
            cmd.extend(["--quota_project_id", self.quota_project_id])
        return cmd

    def _run_with_retry(
        self,
        args: list[str],
        *,
        retries: int = 2,
        timeout: float = 20.0,
    ) -> subprocess.CompletedProcess[str]:
        import time

        last_proc: subprocess.CompletedProcess[str] | None = None
        for attempt in range(retries + 1):
            try:
                proc = subprocess.run(
                    self._base_cmd(args),
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=timeout,
                )
            except subprocess.TimeoutExpired as exc:
                last_proc = subprocess.CompletedProcess(
                    args=exc.cmd,
                    returncode=124,
                    stdout="",
                    stderr=f"gdrive CLI timed out after {timeout}s",
                )
                return last_proc
            last_proc = proc
            if proc.returncode == 0:
                return proc
            combined = f"{proc.stderr}\n{proc.stdout}"
            if ("RATE_LIMIT_EXCEEDED" in combined or "rateLimitExceeded" in combined) and attempt < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            return proc
        assert last_proc is not None
        return last_proc

    @classmethod
    def is_available(cls) -> bool:
        return shutil.which("gdrive") is not None

    def _run_json(self, args: list[str]) -> list[dict[str, Any]]:
        proc = self._run_with_retry([*args, "--json"])
        if proc.returncode != 0:
            raise RuntimeError(
                f"gdrive CLI failed (rc={proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}"
            )
        stdout = (proc.stdout or "").strip()
        if not stdout or stdout == "null":
            return []
        raw = json.loads(stdout)
        items = raw.get("files", raw) if isinstance(raw, dict) else raw
        return [item for item in items if isinstance(item, dict) and item.get("id")]

    def _resolve_folder_id(self, folder_name: str) -> str | None:
        for candidate in (folder_name, "cianfhoghlaim_deep_research", "Gemini Deep Research"):
            if not candidate:
                continue
            items = self._run_json(
                ["readonly", "search", "--type", "folder", "--name-exact", candidate, "--max", "5"]
            )
            if items:
                return str(items[0]["id"])
        return None

    def list_folder_docs(
        self,
        *,
        folder_name: str,
        folder_id: str | None = None,
        scan_root: bool = False,
        modified_after: str | None = None,
    ) -> list[GDriveDocRecord]:
        target_folder_id = folder_id or self._resolve_folder_id(folder_name)
        raw_items: list[dict[str, Any]] = []
        if target_folder_id:
            raw_items.extend(self._run_json(["readonly", "ls", target_folder_id, "--max", "100"]))
        if scan_root:
            # Use windowed search instead of unbounded `ls --max 0` to avoid Drive 403 rateLimitExceeded.
            since = modified_after or os.environ.get("GEMINI_GDRIVE_MODIFIED_AFTER", "2026-10-01T00:00:00Z")
            raw_items.extend(
                self._run_json(
                    [
                        "readonly",
                        "search",
                        "--type",
                        "document",
                        "--modified-after",
                        since,
                        "--max",
                        "100",
                    ]
                )
            )

        seen_ids: set[str] = set()
        records: list[GDriveDocRecord] = []
        for item in raw_items:
            if item.get("mimeType") != "application/vnd.google-apps.document":
                continue
            did = str(item["id"])
            if did in seen_ids:
                continue
            seen_ids.add(did)
            records.append(
                GDriveDocRecord(
                    doc_id=did,
                    title=str(item.get("name") or did),
                    modified_time=str(item.get("modifiedTime") or datetime.now(UTC).isoformat()),
                    web_view_link=str(
                        item.get("webViewLink")
                        or f"https://docs.google.com/document/d/{did}/edit"
                    ),
                    source_mode="gdrive_cli",
                )
            )
        return records

    def get_doc_metadata(self, doc_id: str) -> GDriveDocRecord:
        proc = self._run_with_retry(["readonly", "info", doc_id, "--json"])
        if proc.returncode != 0:
            raise RuntimeError(
                f"gdrive CLI info failed for {doc_id} (rc={proc.returncode}): "
                f"{proc.stderr.strip() or proc.stdout.strip()}"
            )
        item = json.loads((proc.stdout or "{}").strip())
        did = str(item.get("id") or doc_id)
        return GDriveDocRecord(
            doc_id=did,
            title=str(item.get("name") or did),
            modified_time=str(item.get("modifiedTime") or datetime.now(UTC).isoformat()),
            web_view_link=str(
                item.get("webViewLink")
                or f"https://docs.google.com/document/d/{did}/edit"
            ),
            source_mode="gdrive_cli",
        )

    def export_doc(self, doc_id: str, *, export_format: ExportFormat) -> bytes:
        import tempfile

        fmt = "docx" if export_format == "docx" else "md"
        with tempfile.TemporaryDirectory(prefix="gdrive_export_") as tmpdir:
            out_path = Path(tmpdir) / f"{doc_id}.{fmt}"
            proc = self._run_with_retry(
                ["readonly", "export", doc_id, str(out_path), "--format", fmt],
                timeout=15.0 if fmt == "md" else 60.0,
            )
            if proc.returncode == 0 and out_path.is_file():
                return out_path.read_bytes()

            # Large image-heavy Google Docs can stall Drive's text/markdown export
            # (which base64-inlines images). Fall back to .docx + local DocxConverter.
            if fmt == "md":
                docx_path = Path(tmpdir) / f"{doc_id}.docx"
                docx_proc = self._run_with_retry(
                    ["readonly", "export", doc_id, str(docx_path), "--format", "docx"],
                    timeout=60.0,
                )
                if docx_proc.returncode == 0 and docx_path.is_file():
                    from meaisinfhoghlaim.document_factory.converters.docx_converter import (
                        DocxConverter,
                    )

                    extracted = DocxConverter().extract_sync(docx_path)
                    if extracted.success and extracted.content_text.strip():
                        logger.info(
                            "gdrive_md_export_docx_fallback_used",
                            doc_id=doc_id,
                            docx_bytes=docx_path.stat().st_size,
                        )
                        return extracted.content_text.encode("utf-8")

            err = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(f"gdrive CLI export failed for {doc_id}: {err}")


class GoogleDriveApiExporter:
    """Headless transport backed by `google-api-python-client` + OAuth2 token in `stedding/credentials/`."""

    name = "drive-api"

    def __init__(
        self,
        *,
        token_path: Path = DEFAULT_TOKEN_PATH,
        client_secrets_path: Path = DEFAULT_OAUTH_CLIENT_PATH,
    ) -> None:
        self.token_path = token_path
        self.client_secrets_path = client_secrets_path
        self._service: Any | None = None

    def _get_service(self) -> Any:
        if self._service is not None:
            return self._service
        try:
            from google.auth.transport.requests import Request  # type: ignore[import-not-found]
            from google.oauth2.credentials import Credentials  # type: ignore[import-not-found]
            from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore[import-not-found]
            from googleapiclient.discovery import build  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "Google Drive Python client is not installed. Either reconnect the Antigravity "
                "`gdrive` plugin in Plugins Manager, or install dependencies with: "
                "`uv add google-api-python-client google-auth-oauthlib`"
            ) from exc

        creds = None
        if self.token_path.is_file():
            creds = Credentials.from_authorized_user_file(
                str(self.token_path), [DRIVE_READONLY_SCOPE]
            )
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self.client_secrets_path.is_file():
                    raise RuntimeError(
                        f"Missing OAuth client secrets at {self.client_secrets_path}. "
                        "Place your Google Cloud Desktop OAuth JSON there (gitignored), "
                        "or reconnect the Antigravity `gdrive` plugin."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.client_secrets_path), [DRIVE_READONLY_SCOPE]
                )
                creds = flow.run_local_server(port=0)
            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            self.token_path.write_text(creds.to_json(), encoding="utf-8")
            os.chmod(self.token_path, 0o600)

        self._service = build("drive", "v3", credentials=creds, cache_discovery=False)
        return self._service

    def _resolve_folder_id(self, folder_name: str) -> str | None:
        svc = self._get_service()
        escaped = folder_name.replace("'", "\\'")
        resp = (
            svc.files()
            .list(
                q=(
                    "mimeType='application/vnd.google-apps.folder' "
                    f"and name='{escaped}' and trashed=false"
                ),
                fields="files(id, name)",
                pageSize=5,
            )
            .execute()
        )
        files = resp.get("files") or []
        return str(files[0]["id"]) if files else None

    def list_folder_docs(
        self,
        *,
        folder_name: str,
        folder_id: str | None = None,
        scan_root: bool = False,
    ) -> list[GDriveDocRecord]:
        svc = self._get_service()
        target_folder_id = folder_id or self._resolve_folder_id(folder_name)
        queries: list[str] = []
        base_q = "mimeType='application/vnd.google-apps.document' and trashed=false"
        if target_folder_id:
            queries.append(f"'{target_folder_id}' in parents and {base_q}")
        if scan_root:
            queries.append(f"'root' in parents and {base_q}")
        if not queries:
            return []

        records: list[GDriveDocRecord] = []
        seen_ids: set[str] = set()
        for q in queries:
            page_token: str | None = None
            while True:
                resp = (
                    svc.files()
                    .list(
                        q=q,
                        fields="nextPageToken, files(id, name, modifiedTime, webViewLink)",
                        orderBy="modifiedTime desc",
                        pageSize=100,
                        pageToken=page_token,
                    )
                    .execute()
                )
                for item in resp.get("files") or []:
                    did = str(item["id"])
                    if did in seen_ids:
                        continue
                    seen_ids.add(did)
                    records.append(
                        GDriveDocRecord(
                            doc_id=did,
                            title=str(item.get("name") or did),
                            modified_time=str(
                                item.get("modifiedTime") or datetime.now(UTC).isoformat()
                            ),
                            web_view_link=str(
                                item.get("webViewLink")
                                or f"https://docs.google.com/document/d/{did}/edit"
                            ),
                            source_mode="drive_api",
                        )
                    )
                page_token = resp.get("nextPageToken")
                if not page_token:
                    break
        return records

    def get_doc_metadata(self, doc_id: str) -> GDriveDocRecord:
        svc = self._get_service()
        item = (
            svc.files()
            .get(
                fileId=doc_id,
                fields="id, name, modifiedTime, webViewLink, mimeType",
            )
            .execute()
        )
        did = str(item.get("id") or doc_id)
        return GDriveDocRecord(
            doc_id=did,
            title=str(item.get("name") or did),
            modified_time=str(item.get("modifiedTime") or datetime.now(UTC).isoformat()),
            web_view_link=str(
                item.get("webViewLink")
                or f"https://docs.google.com/document/d/{did}/edit"
            ),
            source_mode="drive_api",
        )

    def export_doc(self, doc_id: str, *, export_format: ExportFormat) -> bytes:
        svc = self._get_service()
        mime = EXPORT_MIME_TYPES[export_format]
        data: bytes = svc.files().export(fileId=doc_id, mimeType=mime).execute()
        return data


def select_exporter(transport: str = "auto") -> DriveExporter:
    """Pick the requested or best available Drive exporter transport."""
    if transport == "gdrive-cli":
        return GDriveCliExporter()
    if transport == "drive-api":
        return GoogleDriveApiExporter()
    if GDriveCliExporter.is_available():
        return GDriveCliExporter()
    return GoogleDriveApiExporter()


def classify_doc_category(title: str, body_text: str = "") -> str:
    """Classify a Deep Research Google Doc into one of the 5 `docs/gemini_deep_research/` folders."""
    haystack = f"{title}\n{body_text[:12000]}".lower()
    scores = {
        "medical": sum(haystack.count(k) for k in ("epilepsy", "cptsd", "c-ptsd", "tbi", "medical cannabis", "clinical", "sudep", "valproate", "neurobiological", "neuropeptide", "primary care")),
        "law": sum(haystack.count(k) for k in ("statutory", "legislation", "hate crime", "stalking", "harassment", "noise nuisance", "dda 1995", "psni", "solicitor", "court", "busking", "safeguarding", "pace", "echr")),
        "politics": sum(haystack.count(k) for k in ("election", "devolution", "barnett", "consociational", "petition of concern", "unionist", "sinn féin", "dup", "labour", "reform uk", "darknet", "geopolitics", "propaganda", "liverpool")),
        "culture": sum(haystack.count(k) for k in ("gaeilge", "celtic", "heritage", "genealogy", "education pipeline", "ncca", "ccea", "curriculum", "university of galway")),
        "technology": sum(haystack.count(k) for k in ("ducklake", "duckdb", "lancedb", "cocoindex", "gemma 4", "agentic", "x-ray", "counterfeit phone", "pipeline architecture", "private cloud compute", "instagram vlm", "navidrome")),
    }
    best_cat, best_score = max(scores.items(), key=lambda kv: kv[1])
    return best_cat if best_score > 0 else "technology"


def _reconcile_dispatch_registry_for_doc(doc_id: str, title: str) -> bool:
    """Mark matching `queued`/`running` entries in `deep_research_dispatch_registry` as completed."""
    try:
        import duckdb

        from dlt_sources.local.gemini_deep_research import DEFAULT_DEEP_RESEARCH_DUCKDB

        db_path = Path(DEFAULT_DEEP_RESEARCH_DUCKDB)
        if not db_path.is_file():
            return False
        norm_title = re.sub(r"[^a-z0-9]+", " ", normalize_doc_title(title).lower()).strip()
        if not norm_title:
            return False
        title_tokens = {w for w in norm_title.split() if len(w) > 3}
        with duckdb.connect(str(db_path)) as con:
            tbl_exists = con.execute(
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'deep_research_dispatch_registry'"
            ).fetchone()[0]
            if not tbl_exists:
                return False
            rows = con.execute(
                """
                SELECT prompt_id, prompt_sha256, created_at
                FROM deep_research_dispatch_registry
                WHERE status IN ('queued', 'running') AND gdrive_doc_id IS NULL
                """
            ).fetchall()
            now_ts = datetime.now(UTC).replace(tzinfo=None)
            for prompt_id, p_sha, created_at in rows:
                p_tokens = {w for w in re.sub(r"[^a-z0-9]+", " ", str(prompt_id).lower()).split() if len(w) > 3}
                if title_tokens and p_tokens and len(title_tokens & p_tokens) >= max(2, min(len(p_tokens), 3)):
                    con.execute(
                        """
                        UPDATE deep_research_dispatch_registry
                        SET status = 'completed', gdrive_doc_id = ?, completed_at = ?
                        WHERE prompt_sha256 = ? AND created_at = ?
                        """,
                        [doc_id, now_ts, p_sha, created_at],
                    )
                    return True
    except Exception as exc:
        logger.debug("dispatch_registry_reconcile_skipped", doc_id=doc_id, error=str(exc))
    return False


def sync_gdrive_deep_research(
    *,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    folder_name: str = DEFAULT_FOLDER_NAME,
    folder_id: str | None = DEFAULT_FOLDER_ID,
    doc_urls: list[str] | None = None,
    scan_root: bool = False,
    from_local_stubs: bool = False,
    local_gdrive_root: Path | None = None,
    export_format: ExportFormat = "md",
    only_deep_research: bool = False,
    max_files: int | None = None,
    force: bool = False,
    dry_run: bool = False,
    transport: str = "auto",
    exporter: DriveExporter | None = None,
    promote_pdfs_dir: Path | None = None,
    reconcile_registry: bool = True,
) -> SyncResult:
    """Incrementally sync Gemini Deep Research Google Docs into `stedding/deep_research/gdrive_exports/`."""
    manifest_path = output_dir / MANIFEST_FILENAME
    manifest = load_manifest(manifest_path)
    docs_state: dict[str, Any] = manifest.setdefault("docs", {})

    res = SyncResult(
        manifest_path=str(manifest_path),
        output_dir=str(output_dir),
        dry_run=dry_run,
    )

    discovered: list[GDriveDocRecord] = []
    active_exporter = exporter

    if doc_urls:
        if active_exporter is None:
            active_exporter = select_exporter(transport)
        res.transport = active_exporter.name
        for raw_ref in doc_urls:
            try:
                did = extract_doc_id_from_url(raw_ref)
                discovered.append(active_exporter.get_doc_metadata(did))
            except Exception as exc:
                res.errors.append(f"{raw_ref}: {exc}")
                res.failed_count += 1
        if not discovered:
            return res
    elif from_local_stubs:
        root = local_gdrive_root or detect_local_gdrive_my_drive()
        if root is None:
            res.errors.append(
                "Could not locate mounted Google Drive `My Drive` under ~/Library/CloudStorage/. "
                "Set GEMINI_GDRIVE_LOCAL_ROOT or omit --from-local-stubs."
            )
            return res
        discovered = discover_local_gdoc_stubs(
            root, folder_name=folder_name, scan_root=scan_root
        )
        res.transport = "local_stubs_only" if dry_run else (
            active_exporter.name if active_exporter else transport
        )
    else:
        if active_exporter is None:
            active_exporter = select_exporter(transport)
        res.transport = active_exporter.name
        try:
            discovered = active_exporter.list_folder_docs(
                folder_name=folder_name,
                folder_id=folder_id,
                scan_root=scan_root,
            )
        except Exception as exc:
            # Graceful fallback to local stubs when doing a dry-run without active OAuth
            local_root = local_gdrive_root or detect_local_gdrive_my_drive()
            if dry_run and local_root is not None:
                discovered = discover_local_gdoc_stubs(
                    local_root, folder_name=folder_name, scan_root=scan_root
                )
                res.transport = "local_stubs_dry_run_fallback"
                res.errors.append(f"API discovery skipped in dry-run ({exc}); used local .gdoc stubs.")
            else:
                res.errors.append(str(exc))
                res.failed_count += 1
                return res

    res.scanned_count = len(discovered)
    deduped = collapse_duplicate_docs(discovered)
    if max_files is not None and max_files > 0:
        deduped = deduped[:max_files]
    res.deduped_count = len(deduped)

    if not dry_run:
        output_dir.mkdir(parents=True, exist_ok=True)
        if active_exporter is None:
            active_exporter = select_exporter(transport)
            res.transport = active_exporter.name

    ext = "md" if export_format == "md" else "docx"
    for record in deduped:
        prev = docs_state.get(record.doc_id)
        if (
            not force
            and isinstance(prev, dict)
            and prev.get("modified_time") == record.modified_time
            and prev.get("export_format") == export_format
            and prev.get("local_path")
            and Path(prev["local_path"]).is_file()
        ):
            res.skipped_unchanged += 1
            continue

        filename = f"{slugify_doc_title(record.title, record.doc_id)}.{ext}"
        dest_path = output_dir / filename

        if dry_run:
            res.changed_paths.append(str(dest_path))
            res.exported_count += 1
            continue

        assert active_exporter is not None
        try:
            raw_bytes = active_exporter.export_doc(
                record.doc_id, export_format=export_format
            )
            if export_format == "md":
                body_text = raw_bytes.decode("utf-8", errors="replace")
                if only_deep_research and not is_likely_deep_research_markdown(body_text):
                    res.skipped_non_research += 1
                    continue
                final_bytes = format_markdown_with_frontmatter(body_text, record).encode("utf-8")
            else:
                final_bytes = raw_bytes

            dest_path.write_bytes(final_bytes)
            digest = hashlib.sha256(final_bytes).hexdigest()
            pdf_dest_str = ""
            if promote_pdfs_dir is not None and isinstance(active_exporter, GDriveCliExporter):
                body_preview = (
                    raw_bytes.decode("utf-8", errors="replace")
                    if export_format == "md"
                    else ""
                )
                cat = classify_doc_category(record.title, body_preview)
                pdf_dir = promote_pdfs_dir / cat
                pdf_dir.mkdir(parents=True, exist_ok=True)
                pdf_stem = re.sub(r"[^a-z0-9]+", "_", normalize_doc_title(record.title).lower()).strip("_")[:72]
                pdf_path = pdf_dir / f"{pdf_stem or 'deep_research'}.pdf"
                if not pdf_path.exists():
                    proc = active_exporter._run_with_retry(
                        ["readonly", "export", record.doc_id, str(pdf_path), "--format", "pdf"],
                        timeout=90.0,
                    )
                    if proc.returncode == 0 and pdf_path.is_file() and pdf_path.stat().st_size > 1024:
                        pdf_dest_str = str(pdf_path)

            if reconcile_registry:
                _reconcile_dispatch_registry_for_doc(record.doc_id, record.title)

            docs_state[record.doc_id] = {
                "doc_id": record.doc_id,
                "title": record.title,
                "modified_time": record.modified_time,
                "web_view_link": record.web_view_link,
                "export_format": export_format,
                "local_path": str(dest_path),
                "promoted_pdf_path": pdf_dest_str,
                "sha256": digest,
                "superseded_ids": list(record.superseded_ids),
                "synced_at": datetime.now(UTC).isoformat(),
            }
            res.changed_paths.append(str(dest_path))
            res.exported_count += 1
        except Exception as exc:
            logger.warning("gdrive_export_failed", doc_id=record.doc_id, title=record.title, error=str(exc))
            res.errors.append(f"{record.title} ({record.doc_id}): {exc}")
            res.failed_count += 1

    if not dry_run:
        save_manifest(manifest_path, manifest)

    return res


__all__ = [
    "DEFAULT_FOLDER_ID",
    "DEFAULT_FOLDER_NAME",
    "DEFAULT_OUTPUT_DIR",
    "MANIFEST_FILENAME",
    "DriveExporter",
    "ExportFormat",
    "GDriveCliExporter",
    "GDriveDocRecord",
    "GoogleDriveApiExporter",
    "SyncResult",
    "classify_doc_category",
    "collapse_duplicate_docs",
    "detect_local_gdrive_my_drive",
    "discover_local_gdoc_stubs",
    "extract_doc_id_from_url",
    "format_markdown_with_frontmatter",
    "is_likely_deep_research_markdown",
    "load_manifest",
    "normalize_doc_title",
    "parse_frontmatter",
    "save_manifest",
    "select_exporter",
    "slugify_doc_title",
    "sync_gdrive_deep_research",
]
