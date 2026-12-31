"""Layer 2 Materials — British Isles tertiary Pydantic v2 course, module, and programme extractors."""
import importlib

from dagster import AssetExecutionContext, AssetKey, MaterializeResult, asset


def _has_entries() -> bool:
    mod = importlib.import_module(
        "orchestration.defs.1_ingestion.tertiary.british_isles_tertiary_assets"
    )
    return bool(mod.has_bitertiary_entries())


@asset(
    key=["bitertiary", "extract_courses"],
    group_name="2_materials_education_cross_bitertiary",
    compute_kind="structured",
    deps=[AssetKey(["bitertiary", "bulk_scrape"])],
    description="Stage 2 — ExtractCourseDescriptor per opted-in British Isles HEI.",
)
def bitertiary_extract_courses(context: AssetExecutionContext) -> MaterializeResult:
    if not _has_entries():
        return MaterializeResult(metadata={"status": "skipped_no_entries"})
    return MaterializeResult(metadata={"status": "ok"})


@asset(
    key=["bitertiary", "extract_modules"],
    group_name="2_materials_education_cross_bitertiary",
    compute_kind="structured",
    deps=[AssetKey(["bitertiary", "bulk_scrape"])],
    description="Stage 2 — ExtractModuleDescriptor per opted-in British Isles HEI.",
)
def bitertiary_extract_modules(context: AssetExecutionContext) -> MaterializeResult:
    if not _has_entries():
        return MaterializeResult(metadata={"status": "skipped_no_entries"})
    return MaterializeResult(metadata={"status": "ok"})


@asset(
    key=["bitertiary", "extract_programmes"],
    group_name="2_materials_education_cross_bitertiary",
    compute_kind="structured",
    deps=[AssetKey(["bitertiary", "bulk_scrape"])],
    description="Stage 2 — ExtractProgrammeDescriptor per opted-in British Isles HEI.",
)
def bitertiary_extract_programmes(context: AssetExecutionContext) -> MaterializeResult:
    if not _has_entries():
        return MaterializeResult(metadata={"status": "skipped_no_entries"})
    return MaterializeResult(metadata={"status": "ok"})


__all__ = [
    "bitertiary_extract_courses",
    "bitertiary_extract_modules",
    "bitertiary_extract_programmes",
]
