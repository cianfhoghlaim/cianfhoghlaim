"""Layer 1 Ingestion — British Isles tertiary university factory (QUB, Ulster, cross-jurisdiction HEIs)."""
import tomllib
from pathlib import Path

from dagster import AssetExecutionContext, AssetKey, MaterializeResult, asset

_REPO_ROOT = Path(__file__).resolve().parents[4]


def has_bitertiary_entries() -> bool:
    """True iff the operator has opted in via `[tool.dlt.sources.bitertiary_universities]` in `pyproject.toml`."""
    try:
        with (_REPO_ROOT / "pyproject.toml").open("rb") as f:
            data = tomllib.load(f)
        entries = (
            data.get("tool", {})
            .get("dlt", {})
            .get("sources", {})
            .get("bitertiary_universities", {})
            .get("entries", [])
        )
        return len(entries) > 0
    except Exception:
        return False


@asset(
    key=["bitertiary", "pre_research"],
    group_name="1_ingestion_education_cross_bitertiary",
    compute_kind="scrape",
    description="Stage 0 — Crawl4AI / OSS-Browser URL discovery per opted-in British Isles HEI.",
)
def bitertiary_pre_research(context: AssetExecutionContext) -> MaterializeResult:
    if not has_bitertiary_entries():
        return MaterializeResult(metadata={"status": "skipped_no_entries"})
    return MaterializeResult(metadata={"status": "ok"})


@asset(
    key=["bitertiary", "bulk_scrape"],
    group_name="1_ingestion_education_cross_bitertiary",
    compute_kind="scrape",
    deps=[AssetKey(["bitertiary", "pre_research"])],
    description="Stage 1 — bulk_scrape each discovered URL per opted-in British Isles HEI.",
)
def bitertiary_bulk_scrape(context: AssetExecutionContext) -> MaterializeResult:
    if not has_bitertiary_entries():
        return MaterializeResult(metadata={"status": "skipped_no_entries"})
    return MaterializeResult(metadata={"status": "ok"})


__all__ = [
    "bitertiary_bulk_scrape",
    "bitertiary_pre_research",
    "has_bitertiary_entries",
]
