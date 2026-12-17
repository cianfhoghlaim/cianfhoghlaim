"""dlt-backed storage: ``sources`` / ``snapshots`` / ``changes`` in dataset ``codeolas``.

Default destination is a local DuckDB file under ``stedding/codeolas/``.
Set ``CODEOLAS_DESTINATION=motherduck`` to load into MotherDuck instead; in
that case ``private`` sources are redacted to fingerprints only (stedding rule:
private content never goes to a cloud service).
"""

from __future__ import annotations

import contextlib
import json
import os
from collections.abc import Iterable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import dlt
import duckdb

from .models import Change, Snapshot, Source
from .paths import home_dir

DATASET = "codeolas"
PIPELINE = "codeolas"


def _hints(
    json: tuple[str, ...] = (),
    text: tuple[str, ...] = (),
    ts: tuple[str, ...] = (),
    boolean: tuple[str, ...] = (),
) -> dict[str, dict[str, Any]]:
    """Fresh column-hint dicts on every call (dlt mutates hints in place)."""
    out: dict[str, dict[str, Any]] = {}
    for n in json:
        out[n] = {"data_type": "json", "nullable": True}
    for n in text:
        out[n] = {"data_type": "text", "nullable": True}
    for n in ts:
        out[n] = {"data_type": "timestamp", "nullable": True}
    for n in boolean:
        out[n] = {"data_type": "bool", "nullable": True}
    return out


def source_columns() -> dict[str, dict[str, Any]]:
    return _hints(
        json=("tags", "track"),
        text=(
            "licence",
            "clipping",
            "notes",
            "last_status",
            "last_error",
            "current_fingerprint",
            "current_version",
        ),
        ts=("last_checked_at",),
        boolean=("private",),
    )


def snapshot_columns() -> dict[str, dict[str, Any]]:
    return _hints(json=("summary",), text=("version_label", "url", "content"), ts=("taken_at",))


def change_columns() -> dict[str, dict[str, Any]]:
    return _hints(
        json=("details",),
        text=("previous_fingerprint", "new_fingerprint", "diff"),
        ts=("detected_at",),
    )


def article_columns() -> dict[str, dict[str, Any]]:
    return _hints(
        text=(
            "sruth_vertical",
            "title",
            "url",
            "published_at",
            "author",
            "summary",
            "content",
            "content_sha256",
        ),
        ts=("fetched_at",),
    )


def destination_kind() -> str:
    kind = os.getenv("CODEOLAS_DESTINATION", "duckdb").lower()
    if kind not in {"duckdb", "motherduck"}:
        raise ValueError(f"CODEOLAS_DESTINATION must be duckdb or motherduck, got {kind!r}")
    return kind


def duckdb_path() -> Path:
    return Path(os.getenv("CODEOLAS_DUCKDB_PATH", str(home_dir() / "tracker.duckdb")))


def _destination() -> Any:
    from cianfhoghlaim.dlt_common.destinations import (
        get_duckdb_destination,
        get_motherduck_destination,
    )

    if destination_kind() == "motherduck":
        return get_motherduck_destination()
    return get_duckdb_destination(str(duckdb_path()))


def _connect_read() -> duckdb.DuckDBPyConnection | None:
    if destination_kind() == "duckdb":
        path = duckdb_path()
        return duckdb.connect(str(path), read_only=True) if path.exists() else None
    db = os.getenv("CIANFHOGHLAIM_MOTHERDUCK_DB", "md:cianfhoghlaim")
    return duckdb.connect(db)


def _has_table(con: duckdb.DuckDBPyConnection, table: str) -> bool:
    row = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [DATASET, table],
    ).fetchone()
    return bool(row and row[0])


def _rows(
    con: duckdb.DuckDBPyConnection, sql: str, params: list[Any] | None = None
) -> list[dict[str, Any]]:
    cur = con.execute(sql, params or [])
    cols = [d[0] for d in cur.description]
    out = []
    for r in cur.fetchall():
        row = dict(zip(cols, r, strict=True))
        for key in ("summary", "details", "tags"):
            if isinstance(row.get(key), str):
                with contextlib.suppress(json.JSONDecodeError):
                    row[key] = json.loads(row[key])
        out.append(row)
    return out


def latest_snapshots() -> dict[str, dict[str, Any]]:
    """Most recent stored snapshot per source id."""
    con = _connect_read()
    if con is None:
        return {}
    try:
        if not _has_table(con, "snapshots"):
            return {}
        rows = _rows(
            con,
            f"""SELECT source_id, fingerprint, version_label, url, summary, content, taken_at
                FROM {DATASET}.snapshots
                QUALIFY row_number() OVER (PARTITION BY source_id ORDER BY taken_at DESC) = 1""",
        )
        return {r["source_id"]: r for r in rows}
    finally:
        con.close()


def changes_since(since: datetime) -> list[dict[str, Any]]:
    con = _connect_read()
    if con is None:
        return []
    try:
        if not _has_table(con, "changes"):
            return []
        return _rows(
            con,
            f"SELECT * FROM {DATASET}.changes WHERE detected_at >= ? ORDER BY domain, source_id, detected_at",
            [since],
        )
    finally:
        con.close()


def source_status() -> list[dict[str, Any]]:
    con = _connect_read()
    if con is None:
        return []
    try:
        if not _has_table(con, "sources"):
            return []
        return _rows(con, f"SELECT * FROM {DATASET}.sources ORDER BY domain, id")
    finally:
        con.close()


def recent_articles(
    *,
    source_id: str | None = None,
    domain: str | None = None,
    query: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Query scraped blog/news/publication articles from ``codeolas.articles``."""
    con = _connect_read()
    if con is None:
        return []
    try:
        if not _has_table(con, "articles"):
            return []
        clauses: list[str] = []
        params: list[Any] = []
        if source_id:
            clauses.append("source_id = ?")
            params.append(source_id)
        if domain:
            clauses.append("domain = ?")
            params.append(domain)
        if query:
            clauses.append("(lower(title) LIKE ? OR lower(coalesce(content, '')) LIKE ?)")
            like = f"%{query.lower()}%"
            params.extend([like, like])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        return _rows(
            con,
            f"""SELECT article_id, source_id, domain, sruth_vertical, title, url,
                       published_at, author, summary, content, content_sha256, fetched_at
                FROM {DATASET}.articles
                {where}
                ORDER BY coalesce(published_at, '') DESC, fetched_at DESC
                LIMIT ?""",
            params,
        )
    finally:
        con.close()


def _redact(source: Source, snap: Snapshot) -> dict[str, Any]:
    row = snap.model_dump(mode="json")
    row["snapshot_id"] = snap.snapshot_id
    if source.private and destination_kind() != "duckdb":
        row["content"] = None
        row["summary"] = {
            k: v
            for k, v in snap.summary.items()
            if k in {"files", "bytes", "images", "videos", "documents"}
        }
    return row


def load(
    sources: Iterable[Source],
    statuses: dict[str, dict[str, Any]],
    snapshots: Iterable[tuple[Source, Snapshot]],
    changes: Iterable[Change],
) -> Any:
    """Load one sync run. ``statuses`` maps source id → {last_checked_at, last_status, last_error}."""
    src_rows = []
    for s in sources:
        row = s.model_dump(mode="json")
        row.update(statuses.get(s.id, {}))
        src_rows.append(row)
    snap_list = list(snapshots)
    snap_rows = [_redact(src, snap) for src, snap in snap_list]
    article_rows: list[dict[str, Any]] = []
    for src, snap in snap_list:
        if src.private:
            continue
        for art in snap.articles:
            article_rows.append(art.model_dump(mode="json"))
    change_rows = []
    for c in changes:
        row = c.model_dump(mode="json")
        row["change_id"] = c.change_id
        change_rows.append(row)

    @dlt.resource(
        name="sources", write_disposition="merge", primary_key="id", columns=source_columns()
    )
    def _sources() -> Iterator[dict[str, Any]]:
        yield from src_rows

    @dlt.resource(
        name="snapshots",
        write_disposition="merge",
        primary_key="snapshot_id",
        columns=snapshot_columns(),
    )
    def _snapshots() -> Iterator[dict[str, Any]]:
        yield from snap_rows

    @dlt.resource(
        name="changes",
        write_disposition="append",
        primary_key="change_id",
        columns=change_columns(),
    )
    def _changes() -> Iterator[dict[str, Any]]:
        yield from change_rows

    @dlt.resource(
        name="articles",
        write_disposition="merge",
        primary_key="article_id",
        columns=article_columns(),
    )
    def _articles() -> Iterator[dict[str, Any]]:
        yield from article_rows

    pipeline = dlt.pipeline(
        pipeline_name=PIPELINE,
        destination=_destination(),
        dataset_name=DATASET,
        pipelines_dir=str(home_dir() / "pipelines"),
    )
    resources = [_sources()]
    if snap_rows:
        resources.append(_snapshots())
    if change_rows:
        resources.append(_changes())
    if article_rows:
        resources.append(_articles())
    return pipeline.run(resources)
