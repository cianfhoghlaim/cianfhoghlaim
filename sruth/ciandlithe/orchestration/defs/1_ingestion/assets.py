"""CIANDLITHE Layer 1 — Ingestion Dagster assets (vault intake, email backfill, NI public law)."""
from __future__ import annotations

from typing import Any

import dagster as dg
from dagster import AssetExecutionContext

NI_PUBLIC_LAW_SOURCES: tuple[tuple[str, str, str], ...] = (
    (
        "courtsni",
        "courtsni_source",
        "Northern Ireland Courts and Tribunals Service (courtsni.gov.uk) forms, fees, and practice directions.",
    ),
    (
        "judiciaryni",
        "judiciaryni_source",
        "Judiciary NI (judiciaryni.uk) judgments, practice directions, and tribunal guidance.",
    ),
    (
        "bailii_ni",
        "bailii_ni_source",
        "BAILII Northern Ireland case-law decisions and neutral citations.",
    ),
    (
        "oitfet_ni",
        "oitfet_ni_source",
        "Office of the Industrial Tribunals and the Fair Employment Tribunal (NI) decisions.",
    ),
    (
        "equalityni_dda",
        "equalityni_dda_source",
        "Equality Commission NI DDA 1995 statutory guidance and enforcement summaries.",
    ),
    (
        "nipso_ni",
        "nipso_ni_source",
        "Northern Ireland Public Services Ombudsman (NIPSO) investigation reports.",
    ),
)


def _lazy_ni_source(factory_name: str) -> Any:
    """Lazily resolve a Northern Ireland public-law DLT source factory without importing at load time."""
    try:
        from sruth.ciandlithe.dlt_sources.ciandlithe.northern_ireland import courts as ni_courts
    except ImportError:
        from dlt_sources.ciandlithe.northern_ireland import courts as ni_courts
    return getattr(ni_courts, factory_name)


def _build_ni_public_law_asset(short_name: str, factory_name: str, description: str) -> dg.AssetsDefinition:
    asset_name = f"ciandlithe_ni_public_law_{short_name}"

    @dg.asset(
        name=asset_name,
        key_prefix=["ciandlithe", "ingestion", "ni_public_law"],
        group_name="ciandlithe_ingestion",
        description=description,
        metadata={
            "zone": "A_public_osint",
            "jurisdiction": "NI",
            "dlt_factory": f"dlt_sources.ciandlithe.northern_ireland.courts.{factory_name}",
        },
        tags={"layer": "1_ingestion", "domain": "ciandlithe", "jurisdiction": "ni"},
    )
    def _asset(context) -> dg.MaterializeResult:
        try:
            source_fn = _lazy_ni_source(factory_name)
        except Exception as exc:
            context.log.warning("Skipping %s source load (offline/missing dependency): %s", short_name, exc)
            return dg.MaterializeResult(
                metadata={"status": "skipped_unavailable", "factory": factory_name, "error": str(exc)}
            )
        return dg.MaterializeResult(
            metadata={"status": "ready", "factory": getattr(source_fn, "__name__", factory_name)}
        )

    return _asset


ciandlithe_ni_public_law_assets: list[dg.AssetsDefinition] = [
    _build_ni_public_law_asset(short_name, factory_name, description)
    for short_name, factory_name, description in NI_PUBLIC_LAW_SOURCES
]

(
    ciandlithe_ni_public_law_courtsni,
    ciandlithe_ni_public_law_judiciaryni,
    ciandlithe_ni_public_law_bailii_ni,
    ciandlithe_ni_public_law_oitfet_ni,
    ciandlithe_ni_public_law_equalityni_dda,
    ciandlithe_ni_public_law_nipso_ni,
) = ciandlithe_ni_public_law_assets


@dg.asset(
    name="ciandlithe_vault_intake_inventory",
    key_prefix=["ciandlithe", "ingestion", "vault"],
    group_name="ciandlithe_ingestion",
    description="Zero-egress Stage-0 forensic intake, SHA-256 deduplication, and custody ledger indexing.",
    metadata={
        "zone": "B_private_vault",
        "egress_policy": "zero_egress_tier3_only",
        "module": "case_studies.private_case_engine.hydrate_private_case_studies",
    },
    tags={"layer": "1_ingestion", "domain": "ciandlithe", "vault": "private"},
)
def ciandlithe_vault_intake_inventory(context) -> dg.MaterializeResult:
    try:
        from sruth.ciandlithe.case_studies import private_case_engine
    except ImportError:
        try:
            from case_studies import private_case_engine
        except ImportError as exc:
            context.log.warning("private_case_engine unavailable: %s", exc)
            return dg.MaterializeResult(metadata={"status": "skipped_unavailable", "error": str(exc)})
    has_hydrate = callable(getattr(private_case_engine, "hydrate_private_case_studies", None))
    return dg.MaterializeResult(
        metadata={"status": "ready" if has_hydrate else "missing_entrypoint", "entrypoint": "hydrate_private_case_studies"}
    )


@dg.asset(
    name="ciandlithe_email_chronology_backfill",
    key_prefix=["ciandlithe", "ingestion", "vault"],
    group_name="ciandlithe_ingestion",
    deps=[ciandlithe_vault_intake_inventory],
    description="HTML/EML/MBOX email capture parsing with UK/IE ISO-8601 timestamp normalization.",
    metadata={
        "zone": "B_private_vault",
        "egress_policy": "zero_egress_tier3_only",
        "module": "dlt_sources.local.email_correspondence",
    },
    tags={"layer": "1_ingestion", "domain": "ciandlithe", "vault": "private"},
)
def ciandlithe_email_chronology_backfill(context) -> dg.MaterializeResult:
    try:
        from sruth.ciandlithe.dlt_sources.local import email_correspondence
    except ImportError:
        try:
            from dlt_sources.local import email_correspondence
        except ImportError as exc:
            context.log.warning("email_correspondence unavailable: %s", exc)
            return dg.MaterializeResult(metadata={"status": "skipped_unavailable", "error": str(exc)})
    has_parser = callable(getattr(email_correspondence, "parse_html_email_capture", None))
    return dg.MaterializeResult(
        metadata={"status": "ready" if has_parser else "missing_entrypoint", "entrypoint": "parse_html_email_capture"}
    )


LAYER1_ASSETS: list[dg.AssetsDefinition] = [
    ciandlithe_vault_intake_inventory,
    ciandlithe_email_chronology_backfill,
    *ciandlithe_ni_public_law_assets,
]

__all__ = [
    "LAYER1_ASSETS",
    "NI_PUBLIC_LAW_SOURCES",
    "ciandlithe_email_chronology_backfill",
    "ciandlithe_ni_public_law_assets",
    "ciandlithe_ni_public_law_bailii_ni",
    "ciandlithe_ni_public_law_courtsni",
    "ciandlithe_ni_public_law_equalityni_dda",
    "ciandlithe_ni_public_law_judiciaryni",
    "ciandlithe_ni_public_law_nipso_ni",
    "ciandlithe_ni_public_law_oitfet_ni",
    "ciandlithe_vault_intake_inventory",
]
