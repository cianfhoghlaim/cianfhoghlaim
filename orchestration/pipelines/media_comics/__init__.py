"""orchestration/pipelines/media_comics/__init__.py — Dagster Pipeline Component for Comic Scholarship & Stack Sync."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from dlt_sources.media_comics.schemas import (
    COMIC_CANONICAL_TABLE_NAMES,
    COMIC_PRIMARY_KEYS,
    COMIC_TABLE_SCHEMAS,
    assert_comic_row_description_only,
)


def materialize_comic_captures_sample(
    sample: int = 5,
    offline: bool = False,
    dry_run: bool = False,
    captures_dir: Path | None = None,
) -> dict[str, Any]:
    """Dagster-callable asset body that hydrates comic captures into DuckLake & JSONL."""
    from scripts.comic_intel_hydrate import (
        DEFAULT_CAPTURES_DIR,
        build_lakehouse_rows,
        cluster_captures_into_sessions,
        persist_to_duckdb_or_dlt,
    )

    cdir = captures_dir or DEFAULT_CAPTURES_DIR
    files = sorted(
        p
        for p in cdir.iterdir()
        if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
    ) if cdir.is_dir() else []
    clustered = cluster_captures_into_sessions(files)[: max(0, sample)]
    cap_rows, cat_rows, creator_rows, tuatha_rows = build_lakehouse_rows(
        clustered, captures_dir=cdir, offline=offline
    )
    for row in cap_rows:
        assert_comic_row_description_only(dict(row))
    return persist_to_duckdb_or_dlt(
        cap_rows, cat_rows, creator_rows, tuatha_rows, dry_run=dry_run
    )


try:
    import dagster as dg  # type: ignore[import-not-found]

    @dg.asset(
        group_name="media_comics",
        description="Hydrates comic_captures VLM attributions, colorist hex palettes, Codex/Issuarr catalog links & Tuatha descriptors.",
    )
    def comic_scholarship_lakehouse_tables() -> dict[str, Any]:
        return materialize_comic_captures_sample(sample=10, offline=False, dry_run=False)

except ImportError:
    comic_scholarship_lakehouse_tables = None  # type: ignore[assignment]


__all__ = [
    "COMIC_CANONICAL_TABLE_NAMES",
    "COMIC_PRIMARY_KEYS",
    "COMIC_TABLE_SCHEMAS",
    "comic_scholarship_lakehouse_tables",
    "materialize_comic_captures_sample",
]
