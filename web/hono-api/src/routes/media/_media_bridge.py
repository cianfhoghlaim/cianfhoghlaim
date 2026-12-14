"""
Python bridge for `/api/media/*` endpoints in `web/hono-api`.

Manages:
  - `stedding/lakehouse/media_tags.duckdb` (manual + HITL-approved tags, status, notes)
  - Read-only discovery across:
      1. `stedding/chosaint_vault/cianchosaint_road_lakehouse.duckdb` (`road_safety.*`)
      2. `stedding/artifacts/education/annotated/`
      3. `stedding/media/` (if present)
  - Safe resized thumbnail generation strictly under whitelisted `stedding/` roots.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[5]
_STEDDING_ROOT = (_REPO_ROOT / "stedding").resolve()
_MEDIA_TAGS_DB = _STEDDING_ROOT / "lakehouse" / "media_tags.duckdb"
_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".gif", ".pdf"}


def _ensure_tags_db(conn: Any) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS media_tags (
            asset_id VARCHAR PRIMARY KEY,
            source VARCHAR,
            file_path VARCHAR,
            privacy_tier VARCHAR,
            tags_json VARCHAR,
            review_status VARCHAR,
            notes VARCHAR,
            updated_at VARCHAR
        )
        """
    )


def _asset_id_for_path(source: str, path_str: str) -> str:
    digest = hashlib.sha1(f"{source}:{path_str}".encode("utf-8")).hexdigest()[:12]
    return f"{source}-{digest}"


def _load_saved_tags() -> dict[str, dict[str, Any]]:
    if not _MEDIA_TAGS_DB.exists():
        return {}
    try:
        import duckdb

        conn = duckdb.connect(str(_MEDIA_TAGS_DB), read_only=True)
        try:
            _ensure_tags_db(conn)
            rows = conn.execute(
                "SELECT asset_id, tags_json, review_status, notes, updated_at, file_path, source, privacy_tier FROM media_tags"
            ).fetchall()
            out: dict[str, dict[str, Any]] = {}
            for row in rows:
                try:
                    tags = json.loads(row[1]) if row[1] else []
                except Exception:
                    tags = []
                out[row[0]] = {
                    "tags": tags,
                    "review_status": row[2] or "unreviewed",
                    "notes": row[3] or "",
                    "updated_at": row[4] or "",
                    "file_path": row[5] or "",
                    "source": row[6] or "custom",
                    "privacy_tier": row[7] or "public",
                }
            return out
        finally:
            conn.close()
    except Exception:
        return {}


def _discover_cianchosaint_assets(limit: int = 80) -> list[dict[str, Any]]:
    db_path = _STEDDING_ROOT / "chosaint_vault" / "cianchosaint_road_lakehouse.duckdb"
    if not db_path.exists():
        return []
    assets: list[dict[str, Any]] = []
    try:
        import duckdb

        conn = duckdb.connect(str(db_path), read_only=True)
        try:
            for table_name in ("road_safety.citizen_incident_reports", "road_safety._res_manifest"):
                try:
                    cur = conn.execute(f"SELECT * FROM {table_name} LIMIT {int(limit)}")
                    cols = [d[0] for d in cur.description]
                    for row in cur.fetchall():
                        rec = dict(zip(cols, row, strict=False))
                        raw_path = str(
                            rec.get("file_path")
                            or rec.get("photo_path")
                            or rec.get("source_path")
                            or rec.get("path")
                            or ""
                        )
                        title = str(
                            rec.get("filename")
                            or rec.get("report_id")
                            or (Path(raw_path).name if raw_path else table_name)
                        )
                        aid = _asset_id_for_path("cianchosaint", raw_path or title)
                        assets.append(
                            {
                                "asset_id": aid,
                                "source": "cianchosaint",
                                "title": title,
                                "file_path": raw_path,
                                "privacy_tier": "vault_zero_egress",
                                "metadata": {
                                    "table": table_name,
                                    "plate": rec.get("plate_text") or rec.get("plate") or "",
                                    "location": rec.get("location") or rec.get("corridor") or "",
                                    "captured_at": str(
                                        rec.get("captured_at") or rec.get("timestamp") or ""
                                    ),
                                },
                            }
                        )
                except Exception:
                    continue
        finally:
            conn.close()
    except Exception:
        return []
    return assets


def _discover_folder_assets(
    folder: Path, source: str, privacy_tier: str, limit: int = 60
) -> list[dict[str, Any]]:
    if not folder.exists():
        return []
    items: list[dict[str, Any]] = []
    for path in sorted(folder.rglob("*")):
        if len(items) >= limit:
            break
        if not path.is_file() or path.suffix.lower() not in _IMAGE_EXTS:
            continue
        rel = str(path.resolve())
        items.append(
            {
                "asset_id": _asset_id_for_path(source, rel),
                "source": source,
                "title": path.name,
                "file_path": rel,
                "privacy_tier": privacy_tier,
                "metadata": {
                    "ext": path.suffix.lower(),
                    "size_bytes": path.stat().st_size,
                },
            }
        )
    return items


def cmd_list(args: argparse.Namespace) -> int:
    saved = _load_saved_tags()
    assets: list[dict[str, Any]] = []
    seen: set[str] = set()

    discovered = [
        *_discover_cianchosaint_assets(limit=80),
        *_discover_folder_assets(
            _STEDDING_ROOT / "artifacts" / "education" / "annotated",
            "education_ipad",
            "public",
            limit=40,
        ),
        *_discover_folder_assets(
            _STEDDING_ROOT / "media",
            "apple_photos",
            "vault_zero_egress",
            limit=60,
        ),
    ]

    for item in discovered:
        aid = item["asset_id"]
        if aid in seen:
            continue
        seen.add(aid)
        tag_row = saved.get(aid, {})
        item["tags"] = tag_row.get("tags", [])
        item["review_status"] = tag_row.get("review_status", "unreviewed")
        item["notes"] = tag_row.get("notes", "")
        item["updated_at"] = tag_row.get("updated_at", "")
        assets.append(item)

    # Include any tagged assets that were saved directly (e.g., via tests or manual intake)
    for aid, tag_row in saved.items():
        if aid in seen:
            continue
        assets.append(
            {
                "asset_id": aid,
                "source": tag_row.get("source", "custom"),
                "title": Path(tag_row["file_path"]).name
                if tag_row.get("file_path")
                else aid,
                "file_path": tag_row.get("file_path", ""),
                "privacy_tier": tag_row.get("privacy_tier", "public"),
                "tags": tag_row.get("tags", []),
                "review_status": tag_row.get("review_status", "approved"),
                "notes": tag_row.get("notes", ""),
                "updated_at": tag_row.get("updated_at", ""),
                "metadata": {},
            }
        )

    if args.source and args.source != "all":
        assets = [a for a in assets if a["source"] == args.source]
    if args.tag:
        t = args.tag.lower()
        assets = [a for a in assets if any(t in str(x).lower() for x in a.get("tags", []))]
    if args.untagged:
        assets = [a for a in assets if len(a.get("tags", [])) == 0]

    print(
        json.dumps(
            {
                "assets": assets[: args.limit],
                "total": len(assets),
                "tags_db": str(_MEDIA_TAGS_DB),
            }
        )
    )
    return 0


def cmd_save_tags(args: argparse.Namespace) -> int:
    import duckdb

    _MEDIA_TAGS_DB.parent.mkdir(parents=True, exist_ok=True)
    payload = json.loads(args.payload_json)
    asset_id = str(payload["asset_id"])
    tags = sorted({str(t).strip() for t in payload.get("tags", []) if str(t).strip()})
    review_status = str(payload.get("review_status") or "approved")
    notes = str(payload.get("notes") or "")
    source = str(payload.get("source") or "custom")
    file_path = str(payload.get("file_path") or "")
    privacy_tier = str(payload.get("privacy_tier") or "public")
    now = datetime.now(timezone.utc).isoformat()

    conn = duckdb.connect(str(_MEDIA_TAGS_DB))
    try:
        _ensure_tags_db(conn)
        conn.execute(
            """
            INSERT OR REPLACE INTO media_tags
            (asset_id, source, file_path, privacy_tier, tags_json, review_status, notes, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                asset_id,
                source,
                file_path,
                privacy_tier,
                json.dumps(tags),
                review_status,
                notes,
                now,
            ],
        )
    finally:
        conn.close()

    print(
        json.dumps(
            {
                "ok": True,
                "asset_id": asset_id,
                "tags": tags,
                "review_status": review_status,
                "updated_at": now,
            }
        )
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Meaisínfhoghlaim Media Studio bridge")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list")
    p_list.add_argument("--source", default="all")
    p_list.add_argument("--tag", default="")
    p_list.add_argument("--untagged", action="store_true")
    p_list.add_argument("--limit", type=int, default=120)

    p_save = sub.add_parser("save-tags")
    p_save.add_argument("--payload-json", required=True)

    args = parser.parse_args()
    if args.command == "list":
        return cmd_list(args)
    if args.command == "save-tags":
        return cmd_save_tags(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
