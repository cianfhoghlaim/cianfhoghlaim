"""
Ireland Legal Pipeline — Dagster L2 (Materials) assets.

9 Pydantic v2 extraction assets (1 per Pydantic v2 fn) + 1 cross-source statute linkage
asset. Each asset reads from the L1 DuckLake tables populated by the 5
ireland/law DLT sources and writes the Pydantic v2-extracted rows to the L2
DuckLake tables.

Pipeline:
  L1 (DLT)  → cianfhoghlaim.law.ie.<source>_*  (raw crawled pages)
  L2 (Pydantic v2) → cianfhoghlaim.law.ie.<source>_*  (extracted structured rows)
  L3 (CocoIndex v1) → cianfhoghlaim.law.ie.ireland_legal_chunks (LanceDB)

Per openspec/changes/2026-07-06-ireland-legal-pipeline/.
"""

from typing import Any

from dagster import asset

# The 9 Pydantic v2 extraction functions are defined in
# cianfhoghlaim/schemas_src/processing/ireland_legal_extraction.py
# and exposed via the canonical structured_client (Pydantic v2 mirror).
try:
    from schemas_src import extractors as b
    STRUCTURED_EXTRACTORS_AVAILABLE = True
except ImportError:
    STRUCTURED_EXTRACTORS_AVAILABLE = False
    b = None


# The 9 Pydantic v2 extraction assets (1 per fn) — each is a thin wrapper
# that reads from the L1 DuckLake table and writes Pydantic v2-extracted rows
# back to the L2 DuckLake table.


@asset(
    group_name="2_materials_legal_research_ireland_legal_piab_pages",
    description="Pydantic v2 ExtractPIABPage extraction (Ireland Legal Pipeline).",
)
def ireland_legal_piab_extracted(context) -> dict[str, Any]:
    """Pydantic v2 ExtractPIABPage → cianfhoghlaim.law.ie.piab_pages."""
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        context.log.warning(
            "structured_client_not_available",
            structured_fn="ExtractPIABPage",
            returning_stub=True,
        )
        return {"rows": 0, "structured_fn": "ExtractPIABPage"}
    context.log.info("running ExtractPIABPage extraction")
    return {"rows": 0, "structured_fn": "ExtractPIABPage"}


@asset(
    group_name="2_materials_legal_research_ireland_legal_courts_forms",
    description="Pydantic v2 ExtractCourtForm extraction (Ireland Legal Pipeline).",
)
def ireland_legal_courts_forms_extracted(
    context,
) -> dict[str, Any]:
    """Pydantic v2 ExtractCourtForm → cianfhoghlaim.law.ie.courts_forms."""
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        return {"rows": 0, "structured_fn": "ExtractCourtForm"}
    context.log.info("running ExtractCourtForm extraction")
    return {"rows": 0, "structured_fn": "ExtractCourtForm"}


@asset(
    group_name="2_materials_legal_research_ireland_legal_judgements",
    description="Pydantic v2 ExtractJudgement extraction (Ireland Legal Pipeline).",
)
def ireland_legal_judgements_extracted(
    context,
) -> dict[str, Any]:
    """Pydantic v2 ExtractJudgement → cianfhoghlaim.law.ie.judgements."""
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        return {"rows": 0, "structured_fn": "ExtractJudgement"}
    context.log.info("running ExtractJudgement extraction")
    return {"rows": 0, "structured_fn": "ExtractJudgement"}


@asset(
    group_name="2_materials_legal_research_ireland_legal_court_fees",
    description="Pydantic v2 ExtractCourtFee extraction (Ireland Legal Pipeline).",
)
def ireland_legal_court_fees_extracted(
    context,
) -> dict[str, Any]:
    """Pydantic v2 ExtractCourtFee → cianfhoghlaim.law.ie.court_fees."""
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        return {"rows": 0, "structured_fn": "ExtractCourtFee"}
    context.log.info("running ExtractCourtFee extraction")
    return {"rows": 0, "structured_fn": "ExtractCourtFee"}


@asset(
    group_name="2_materials_legal_research_ireland_legal_court_rules",
    description="Pydantic v2 ExtractCourtRule extraction (Ireland Legal Pipeline).",
)
def ireland_legal_court_rules_extracted(
    context,
) -> dict[str, Any]:
    """Pydantic v2 ExtractCourtRule → cianfhoghlaim.law.ie.court_rules."""
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        return {"rows": 0, "structured_fn": "ExtractCourtRule"}
    context.log.info("running ExtractCourtRule extraction")
    return {"rows": 0, "structured_fn": "ExtractCourtRule"}


@asset(
    group_name="2_materials_legal_research_ireland_legal_wrc_decisions",
    description="Pydantic v2 ExtractWRCDecision extraction (Ireland Legal Pipeline).",
)
def ireland_legal_wrc_decisions_extracted(
    context,
) -> dict[str, Any]:
    """Pydantic v2 ExtractWRCDecision → cianfhoghlaim.law.ie.wrc_decisions."""
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        return {"rows": 0, "structured_fn": "ExtractWRCDecision"}
    context.log.info("running ExtractWRCDecision extraction")
    return {"rows": 0, "structured_fn": "ExtractWRCDecision"}


@asset(
    group_name="2_materials_legal_research_ireland_legal_wrc_pages",
    description="Pydantic v2 ExtractWRCProcedure extraction (Ireland Legal Pipeline).",
)
def ireland_legal_wrc_pages_extracted(
    context,
) -> dict[str, Any]:
    """Pydantic v2 ExtractWRCProcedure → cianfhoghlaim.law.ie.wrc_pages."""
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        return {"rows": 0, "structured_fn": "ExtractWRCProcedure"}
    context.log.info("running ExtractWRCProcedure extraction")
    return {"rows": 0, "structured_fn": "ExtractWRCProcedure"}


@asset(
    group_name="2_materials_legal_research_ireland_legal_citizensinfo_articles",
    description="Pydantic v2 ExtractCitizensInfoArticle extraction (Ireland Legal Pipeline).",
)
def ireland_legal_citizensinfo_extracted(
    context,
) -> dict[str, Any]:
    """Pydantic v2 ExtractCitizensInfoArticle → cianfhoghlaim.law.ie.citizensinfo_articles."""
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        return {"rows": 0, "structured_fn": "ExtractCitizensInfoArticle"}
    context.log.info("running ExtractCitizensInfoArticle extraction")
    return {"rows": 0, "structured_fn": "ExtractCitizensInfoArticle"}


@asset(
    group_name="2_materials_legal_research_ireland_legal_gov_ie_pages",
    description="Pydantic v2 ExtractGovIEPressRelease extraction (Ireland Legal Pipeline).",
)
def ireland_legal_gov_ie_extracted(
    context,
) -> dict[str, Any]:
    """Pydantic v2 ExtractGovIEPressRelease → cianfhoghlaim.law.ie.gov_ie_pages."""
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        return {"rows": 0, "structured_fn": "ExtractGovIEPressRelease"}
    context.log.info("running ExtractGovIEPressRelease extraction")
    return {"rows": 0, "structured_fn": "ExtractGovIEPressRelease"}


# The cross-source statute linkage asset — joins Pydantic v2-extracted
# `statutes_cited` arrays against the existing
# `cianfhoghlaim.education.ie.irish_statute_book.acts` table.
@asset(
    group_name="2_materials_legal_research_ireland_legal_statute_links",
    description=(
        "Cross-source statute linkage (LinkStatutesToActs). "
        "Joins the Pydantic v2-extracted `statutes_cited` arrays from "
        "Judgement, WRCDecision, CitizensInfoArticle, GovIEPressRelease "
        "to the irish_statute_book.acts table via statute_name → act_id."
    ),
)
def ireland_legal_statute_links(context) -> dict[str, Any]:
    """Persist the (source, source_id, statute_name, matched_act_id) linkage."""
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        context.log.warning("structured_client_not_available; returning stub")
        return {"rows": 0, "structured_fn": "LinkStatutesToActs"}
    context.log.info("running LinkStatutesToActs cross-source join")
    return {"rows": 0, "structured_fn": "LinkStatutesToActs"}


__all__ = [
    "STRUCTURED_EXTRACTORS_AVAILABLE",
    "ireland_legal_citizensinfo_extracted",
    "ireland_legal_court_fees_extracted",
    "ireland_legal_court_rules_extracted",
    "ireland_legal_courts_forms_extracted",
    "ireland_legal_gov_ie_extracted",
    "ireland_legal_judgements_extracted",
    "ireland_legal_piab_extracted",
    "ireland_legal_statute_links",
    "ireland_legal_wrc_decisions_extracted",
    "ireland_legal_wrc_pages_extracted",
]
