"""Root Dagster L1 assets wrapping the 6 Northern Ireland public-law DLT connectors.

All connector imports are lazy/guarded so root `orchestration.definitions` loads cleanly
without live network, GPU, or optional DLT runtime dependencies.
"""
from __future__ import annotations

from typing import Any

import dagster as dg
from dagster import AssetExecutionContext

NI_LAW_CONNECTORS: tuple[tuple[str, str, str], ...] = (
    (
        "courtsni",
        "courtsni_source",
        "NI Courts and Tribunals Service (courtsni.gov.uk) forms, fees, and practice directions.",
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


def _lazy_ni_law_source(factory_name: str) -> Any:
    """Resolve one of the 6 NI public-law DLT source factories lazily."""
    try:
        from sruth.ciandlithe.dlt_sources.ciandlithe.northern_ireland import courts as ni_courts
    except ImportError:
        from dlt_sources.ciandlithe.northern_ireland import courts as ni_courts
    return getattr(ni_courts, factory_name)


def _make_ni_law_asset(short_name: str, factory_name: str, description: str) -> dg.AssetsDefinition:
    asset_name = f"ni_law_{short_name}"

    @dg.asset(
        name=asset_name,
        key_prefix=["cianfhoghlaim", "law", "ni"],
        group_name="law_ni",
        description=description,
        owners=["team:ciandlithe"],
        metadata={
            "zone": "A_public_osint",
            "jurisdiction": "NI",
            "dlt_factory": f"sruth.ciandlithe.dlt_sources.ciandlithe.northern_ireland.courts.{factory_name}",
        },
        tags={"layer": "1_ingestion", "domain": "law", "nation": "ni", "connector": short_name},
    )
    def _asset(context) -> dg.MaterializeResult:
        try:
            source_fn = _lazy_ni_law_source(factory_name)
        except Exception as exc:
            context.log.warning("NI law connector %s unavailable: %s", short_name, exc)
            return dg.MaterializeResult(
                metadata={"status": "skipped_unavailable", "connector": short_name, "error": str(exc)}
            )
        return dg.MaterializeResult(
            metadata={"status": "ready", "connector": short_name, "factory": getattr(source_fn, "__name__", factory_name)}
        )

    return _asset


NI_LAW_ASSETS: list[dg.AssetsDefinition] = [
    _make_ni_law_asset(short_name, factory_name, description)
    for short_name, factory_name, description in NI_LAW_CONNECTORS
]

(
    ni_law_courtsni,
    ni_law_judiciaryni,
    ni_law_bailii_ni,
    ni_law_oitfet_ni,
    ni_law_equalityni_dda,
    ni_law_nipso_ni,
) = NI_LAW_ASSETS

defs = dg.Definitions(assets=NI_LAW_ASSETS)

__all__ = [
    "NI_LAW_ASSETS",
    "NI_LAW_CONNECTORS",
    "defs",
    "ni_law_bailii_ni",
    "ni_law_courtsni",
    "ni_law_equalityni_dda",
    "ni_law_judiciaryni",
    "ni_law_nipso_ni",
    "ni_law_oitfet_ni",
]
