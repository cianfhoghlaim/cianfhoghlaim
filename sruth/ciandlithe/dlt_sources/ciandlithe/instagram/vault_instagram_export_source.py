"""Zero-Egress Private Instagram Export `dlt` Source (`sruth/ciandlithe`).

Ingests strictly local Instagram data into `ciandlithe_private_instagram.*` inside
`stedding/dlithe_vault/ciandlithe_private_cases.duckdb`:
  1. `ig_export_jobs`          — request/download/extract lifecycle across configured accounts
  2. `ig_media_inventory`      — scans `instagram_output/` (487 JPGs) + `instagram_exports/*/media/`,
                                 dedupes via SHA-256 against `case_evidence_artifacts`
  3. `ig_dm_messages`          — parses Meta `messages/inbox/*/message_1.json` (fixing Meta's
                                 UTF-8-as-Latin-1 mojibake decoding!) with threat/crypto/abuse tags
  4. `ig_connections_contacts` — parses Meta `connections/followers_and_following/*.json`

Zero cloud egress: enforces `enforce_private_vault_destination_firewall(strip_env=True)`.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import duckdb

from .instagram_browser_exporter import (
    DEFAULT_IG_EXPORTS_ROOT,
    load_instagram_accounts,
)

CIANDLITHE_ROOT = Path(__file__).resolve().parents[3]
REPO_ROOT = Path(__file__).resolve().parents[5]
DEV_ROOT = REPO_ROOT.parent
DEFAULT_STEDDING_ROOT = Path(os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", str(DEV_ROOT / "stedding")))
DEFAULT_DLITHE_VAULT_ROOT = DEFAULT_STEDDING_ROOT / "dlithe_vault"
DEFAULT_IG_MEDIA_DIR = DEFAULT_DLITHE_VAULT_ROOT / "instagram_output"
DEFAULT_PRIVATE_CASES_DB = DEFAULT_DLITHE_VAULT_ROOT / "ciandlithe_private_cases.duckdb"

_MEDIA_EXTS = frozenset({".jpg", ".jpeg", ".png", ".heic", ".webp", ".mp4", ".mov"})
_THREAT_CRYPTO_ABUSE_RE = re.compile(
    r"\b(?:threat|kill|btc|bitcoin|eth|ethereum|crypto|wallet|usdt|solana|abuse|harass|police|psni|garda|court|barring|safety order)\b",
    re.IGNORECASE,
)
_CONNECTION_FILES: dict[str, str] = {
    "followers_1.json": "follower",
    "following.json": "following",
    "close_friends.json": "close_friend",
    "blocked_profiles.json": "blocked",
    "restricted_profiles.json": "restricted",
    "pending_follow_requests.json": "pending_follow_request",
}


def _load_firewall() -> Any:
    target = CIANDLITHE_ROOT / "dlt_sources" / "common" / "named_destinations.py"
    spec = importlib.util.spec_from_file_location("ciandlithe_named_destinations", target)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load {target}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_FIREWALL = _load_firewall()
enforce_private_vault_destination_firewall = _FIREWALL.enforce_private_vault_destination_firewall


def fix_meta_mojibake(value: str) -> str:
    """Fix Meta JSON export UTF-8 bytes encoded as Latin-1 code points (e.g. `Ã¡` -> `á`)."""
    if not value:
        return ""
    try:
        return value.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_existing_artifact_hashes(db_path: Path) -> set[str]:
    if not db_path.is_file():
        return set()
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        row = con.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema = 'ciandlithe_private' AND table_name = 'case_evidence_artifacts'"
        ).fetchone()
        if not row or not row[0]:
            return set()
        return {
            str(r[0])
            for r in con.execute("SELECT DISTINCT sha256 FROM ciandlithe_private.case_evidence_artifacts").fetchall()
            if r[0]
        }
    except Exception:
        return set()
    finally:
        con.close()


def _iter_media_rows(
    media_dirs: list[tuple[str, Path]],
    existing_hashes: set[str],
) -> Iterator[dict[str, Any]]:
    seen_sha: set[str] = set()
    for account_slug, root in media_dirs:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.name.startswith(".") or path.suffix.lower() not in _MEDIA_EXTS:
                continue
            sha = _sha256_file(path)
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            st = path.stat()
            yield {
                "sha256": sha,
                "account_slug": account_slug,
                "file_name": path.name,
                "file_ext": path.suffix.lower(),
                "source_path": str(path),
                "size_bytes": int(st.st_size),
                "mtime_utc": datetime.fromtimestamp(st.st_mtime, tz=UTC).isoformat(),
                "duplicate_of_vault_artifact": sha in existing_hashes,
                "clearance_zone": "PRIVATE_VAULT",
                "ocr_status": "PENDING_LOCAL_VLM",
            }


def _iter_dm_rows(exports_root: Path) -> Iterator[dict[str, Any]]:
    if not exports_root.is_dir():
        return
    for msg_file in sorted(exports_root.rglob("message_*.json")):
        if "inbox" not in msg_file.parts and "message_requests" not in msg_file.parts:
            continue
        try:
            rel = msg_file.relative_to(exports_root)
            account_slug = rel.parts[0] if len(rel.parts) > 1 else "default"
        except ValueError:
            account_slug = "default"
        thread_slug = msg_file.parent.name
        try:
            data = json.loads(msg_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        messages = data.get("messages") or []
        for idx, m in enumerate(messages):
            sender = fix_meta_mojibake(str(m.get("sender_name") or ""))
            content = fix_meta_mojibake(str(m.get("content") or ""))
            ts_ms = m.get("timestamp_ms")
            sent_iso = None
            if isinstance(ts_ms, (int, float)) and ts_ms > 0:
                sent_iso = datetime.fromtimestamp(ts_ms / 1000.0, tz=UTC).isoformat()
            flags = sorted({match.group(0).lower() for match in _THREAT_CRYPTO_ABUSE_RE.finditer(content)})
            is_hold = any(k in flags for k in ("threat", "kill", "btc", "bitcoin", "crypto", "wallet", "abuse", "barring"))
            pk_raw = f"{account_slug}::{thread_slug}::{ts_ms or idx}::{sender}::{content[:64]}"
            msg_pk = f"igdm_{hashlib.sha256(pk_raw.encode('utf-8')).hexdigest()[:16]}"
            yield {
                "account_slug": account_slug,
                "thread_slug": thread_slug,
                "message_pk": msg_pk,
                "sender_name": sender,
                "sent_at_iso": sent_iso,
                "content_text": content,
                "attachment_count": len(m.get("photos") or []) + len(m.get("videos") or []) + len(m.get("audio_files") or []),
                "matched_flags_json": json.dumps(flags),
                "track_isolation": "CRIMINAL_HOLD" if is_hold else "SHARED_FACT",
                "safety_hold": bool(is_hold),
                "source_file": str(msg_file),
                "clearance_zone": "PRIVATE_VAULT",
            }


def _iter_connection_rows(exports_root: Path) -> Iterator[dict[str, Any]]:
    if not exports_root.is_dir():
        return
    for json_file in sorted(exports_root.rglob("*.json")):
        list_kind = _CONNECTION_FILES.get(json_file.name)
        if not list_kind:
            continue
        try:
            rel = json_file.relative_to(exports_root)
            account_slug = rel.parts[0] if len(rel.parts) > 1 else "default"
        except ValueError:
            account_slug = "default"
        try:
            raw = json.loads(json_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        items = raw if isinstance(raw, list) else next((v for v in raw.values() if isinstance(v, list)), [])
        for entry in items:
            if not isinstance(entry, dict):
                continue
            sld = entry.get("string_list_data") or []
            handle = ""
            ts_val = None
            if sld and isinstance(sld[0], dict):
                handle = str(sld[0].get("value") or entry.get("title") or "").strip().lower()
                ts_val = sld[0].get("timestamp")
            else:
                handle = str(entry.get("title") or "").strip().lower()
            if not handle:
                continue
            followed_iso = (
                datetime.fromtimestamp(ts_val, tz=UTC).isoformat()
                if isinstance(ts_val, (int, float)) and ts_val > 0
                else None
            )
            yield {
                "account_slug": account_slug,
                "list_kind": list_kind,
                "ig_username": handle,
                "recorded_at_iso": followed_iso,
                "source_file": str(json_file),
                "clearance_zone": "PRIVATE_VAULT",
            }


@dlt.source(name="ciandlithe_vault_instagram", max_table_nesting=0)
def ciandlithe_vault_instagram_source(
    *,
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    media_dir: Path = DEFAULT_IG_MEDIA_DIR,
    exports_root: Path = DEFAULT_IG_EXPORTS_ROOT,
    accounts_config_path: Path | None = None,
):
    """Zero-egress `dlt` source loading Instagram media, DMs, and connections into local DuckDB."""
    enforce_private_vault_destination_firewall(str(db_path), strip_env=True)
    accounts, _ = load_instagram_accounts(accounts_config_path)
    existing_hashes = _load_existing_artifact_hashes(db_path)

    @dlt.resource(name="ig_export_jobs", write_disposition="merge", primary_key="job_id")
    def ig_export_jobs() -> Iterator[dict[str, Any]]:
        now_iso = datetime.now(UTC).isoformat()
        for acc in accounts:
            slug = str(acc.get("account_slug") or "")
            subdir = str(acc.get("export_subdir") or slug)
            drop_dir = exports_root / subdir
            zips = list(drop_dir.rglob("*.zip")) if drop_dir.is_dir() else []
            yield {
                "job_id": f"igjob_{hashlib.sha256(slug.encode('utf-8')).hexdigest()[:12]}",
                "account_slug": slug,
                "export_subdir": subdir,
                "drop_dir_exists": drop_dir.is_dir(),
                "zip_count": len(zips),
                "status": "EXPORT_PRESENT" if zips else "AWAITING_META_EXPORT",
                "updated_at_utc": now_iso,
                "clearance_zone": "PRIVATE_VAULT",
            }

    @dlt.resource(name="ig_media_inventory", write_disposition="merge", primary_key="sha256")
    def ig_media_inventory() -> Iterator[dict[str, Any]]:
        yield from _iter_media_rows(
            [("instagram_output", media_dir), ("instagram_exports", exports_root)],
            existing_hashes,
        )

    @dlt.resource(
        name="ig_dm_messages",
        write_disposition="merge",
        primary_key=["account_slug", "thread_slug", "message_pk"],
    )
    def ig_dm_messages() -> Iterator[dict[str, Any]]:
        yield from _iter_dm_rows(exports_root)

    @dlt.resource(
        name="ig_connections_contacts",
        write_disposition="merge",
        primary_key=["account_slug", "list_kind", "ig_username"],
    )
    def ig_connections_contacts() -> Iterator[dict[str, Any]]:
        yield from _iter_connection_rows(exports_root)

    return (
        ig_export_jobs,
        ig_media_inventory,
        ig_dm_messages,
        ig_connections_contacts,
    )


def run_vault_instagram_pipeline(
    *,
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    media_dir: Path = DEFAULT_IG_MEDIA_DIR,
    exports_root: Path = DEFAULT_IG_EXPORTS_ROOT,
    accounts_config_path: Path | None = None,
) -> dict[str, Any]:
    """Execute `ciandlithe_vault_instagram_source` into protected local DuckDB."""
    enforce_private_vault_destination_firewall(str(db_path), strip_env=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    pipeline = dlt.pipeline(
        pipeline_name="ciandlithe_vault_instagram",
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name="ciandlithe_private_instagram",
    )
    info = pipeline.run(
        ciandlithe_vault_instagram_source(
            db_path=db_path,
            media_dir=media_dir,
            exports_root=exports_root,
            accounts_config_path=accounts_config_path,
        )
    )
    con = duckdb.connect(str(db_path), read_only=True)
    counts: dict[str, int] = {}
    try:
        for tbl in ("ig_export_jobs", "ig_media_inventory", "ig_dm_messages", "ig_connections_contacts"):
            try:
                counts[tbl] = int(
                    con.execute(f"SELECT COUNT(*) FROM ciandlithe_private_instagram.{tbl}").fetchone()[0] or 0
                )
            except Exception:
                counts[tbl] = 0
    finally:
        con.close()
    return {
        "ok": True,
        "pipeline_name": "ciandlithe_vault_instagram",
        "dataset_name": "ciandlithe_private_instagram",
        "load_ids": list(info.loads_ids or []),
        "table_counts": counts,
        "clearance_zone": "PRIVATE_VAULT",
        "zero_egress_verified": True,
    }


__all__ = [
    "DEFAULT_IG_EXPORTS_ROOT",
    "DEFAULT_IG_MEDIA_DIR",
    "ciandlithe_vault_instagram_source",
    "fix_meta_mojibake",
    "run_vault_instagram_pipeline",
]
