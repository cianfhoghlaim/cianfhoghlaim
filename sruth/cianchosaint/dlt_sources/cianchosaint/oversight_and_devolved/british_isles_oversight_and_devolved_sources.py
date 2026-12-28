# CIANCHOSAINT — Devolved Policing, Statutory Oversight & UK-ROI Seam DLT Sources.
#
# Closes documented gaps in docs/source-catalogue/01..04:
#   - Police Scotland (scotland.police.uk)
#   - Ministry of Defence Police (MDP)
#   - Crown Dependencies CTA / Channel Islands reciprocal policing agreements
#   - Fiosrú (Office of the Police Ombudsman, ROI) & Garda Inspectorate
#   - Police Ombudsman for Northern Ireland (PONI)
#   - IOPC (E&W), NPCC (Levels 1-5 OSINT guidance), UK JIO
#   - UK-ROI Asymmetric Cyber & OSA/DSA Regulatory Seams (MI5/GCHQ-NCA <-> SDU/GNCCB/J2/NSAC/NCSC-IE;
#     Ofcom <-> Coimisiún na Meán)
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)
# Offline-first: USE_LOCAL_SCRAPES=true returns the allowlisted curated records with zero network calls.

"""Offline-first British Isles devolved policing, oversight bodies, and UK-ROI seams."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import dlt

DEVOLVED_AND_SPECIALIST_FORCES: tuple[dict[str, Any], ...] = (
    {
        "source_id": "police_scotland",
        "body_name": "Police Scotland",
        "jurisdiction": "SC",
        "category": "policing",
        "official_url": "https://www.scotland.police.uk/",
        "gap_closed": "Excluded from data.police.uk (England, Wales, NI only)",
        "public_osint_only": True,
    },
    {
        "source_id": "mod_police_mdp",
        "body_name": "Ministry of Defence Police (MDP)",
        "jurisdiction": "BI_SHARED",
        "category": "specialist_policing",
        "official_url": "https://www.gov.uk/government/organisations/ministry-of-defence-police",
        "gap_closed": "Defence estate & nuclear/strategic site policing across UK",
        "public_osint_only": True,
    },
    {
        "source_id": "crown_deps_cta_reciprocal",
        "body_name": "Crown Dependencies CTA & Channel Islands Reciprocal Policing",
        "jurisdiction": "IM",
        "category": "cross_border_agreement",
        "official_url": "https://www.gov.je/Government/Departments/HomeAffairs/Pages/index.aspx",
        "gap_closed": "Common Travel Area mutual-assistance framework across IM, JE, GG",
        "covered_subnations": ["IM", "JE", "GG"],
        "public_osint_only": True,
    },
)

STATUTORY_OVERSIGHT_BODIES: tuple[dict[str, Any], ...] = (
    {
        "source_id": "fiosru_garda_ombudsman",
        "body_name": "Fiosrú (Office of the Police Ombudsman, ROI) & Garda Inspectorate",
        "jurisdiction": "IE",
        "category": "police_oversight",
        "official_url": "https://www.fiosru.ie/",
        "gap_closed": "Independent complaints & systemic inspection oversight for An Garda Síochána",
        "public_osint_only": True,
    },
    {
        "source_id": "poni_ni",
        "body_name": "Police Ombudsman for Northern Ireland (PONI)",
        "jurisdiction": "NI",
        "category": "police_oversight",
        "official_url": "https://www.policeombudsman.org/",
        "gap_closed": "Independent statutory oversight of PSNI conduct",
        "public_osint_only": True,
    },
    {
        "source_id": "iopc_ew",
        "body_name": "Independent Office for Police Conduct (IOPC)",
        "jurisdiction": "EN",
        "category": "police_oversight",
        "official_url": "https://www.policeconduct.gov.uk/",
        "gap_closed": "England & Wales statutory police complaints oversight",
        "public_osint_only": True,
    },
    {
        "source_id": "npcc_osint_guidance",
        "body_name": "National Police Chiefs' Council (NPCC) — Levels 1-5 OSINT Guidance",
        "jurisdiction": "EN",
        "category": "policing_standards",
        "official_url": "https://www.npcc.police.uk/",
        "gap_closed": "Authoritative UK policing open-source investigation proportionality tiers",
        "public_osint_only": True,
    },
    {
        "source_id": "jio_cabinet_office",
        "body_name": "Joint Intelligence Organisation (JIO)",
        "jurisdiction": "EN",
        "category": "intelligence_oversight",
        "official_url": "https://www.gov.uk/government/organisations/joint-intelligence-organisation",
        "gap_closed": "National Security Act 2023 strategic assessment context",
        "public_osint_only": True,
    },
)

UK_ROI_ASYMMETRIC_SEAMS: tuple[dict[str, Any], ...] = (
    {
        "seam_id": "domestic_security_and_ct",
        "uk_ni_bodies": ["MI5 (incl. Palace Barracks NI)", "GCHQ-NCA Joint Operations Cell"],
        "roi_bodies": ["An Garda Síochána SDU", "GNCCB", "Defence Forces J2", "NSAC"],
        "operational_friction": (
            "Standalone UK intelligence agencies vs Ireland embedding domestic security, "
            "CT, and cyber policing inside An Garda Síochána."
        ),
        "mitigation_pattern": "Clearance-locked CrossAgencyFedRAG + X25519/Ed25519 CBOR Datasite channels",
    },
    {
        "seam_id": "cyber_defence_statutory_posture",
        "uk_ni_bodies": ["NCSC (UK)", "NICSC (Belfast)"],
        "roi_bodies": ["NCSC Ireland (National Cyber Security Bill 2026)"],
        "operational_friction": "Different statutory maturity timelines across the UK-ROI border.",
        "mitigation_pattern": "Allowlisted British-Isles cyber-lessons DLT + hidden-PII spreadsheet scrubber",
    },
    {
        "seam_id": "online_platform_regulation",
        "uk_ni_bodies": ["Ofcom (Online Safety Act 2023)", "OCDA (IPA 2016 Part 3)"],
        "roi_bodies": ["Coimisiún na Meán (EU DSA / Online Safety Code)", "Irish DPC"],
        "operational_friction": (
            "Parallel platform audits with diverging legal-process instruments "
            "(COPO 2019 UK-US DAA vs EU e-Evidence Reg. (EU) 2023/1543 EPO)."
        ),
        "mitigation_pattern": "draft_lawful_platform_production_dossier() jurisdiction router + NDO gag flag",
    },
)


@dlt.resource(name="devolved_and_specialist_forces", write_disposition="replace")
def devolved_and_specialist_forces_resource(
    *, use_local_scrapes: bool = True
) -> Iterator[dict[str, Any]]:
    """Yield Police Scotland, MoD Police, and Crown Dependencies CTA agreement metadata."""
    _ = use_local_scrapes
    yield from DEVOLVED_AND_SPECIALIST_FORCES


@dlt.resource(name="statutory_oversight_bodies", write_disposition="replace")
def statutory_oversight_bodies_resource(
    *, use_local_scrapes: bool = True
) -> Iterator[dict[str, Any]]:
    """Yield Fiosrú/Garda Inspectorate, PONI, IOPC, NPCC, and JIO metadata."""
    _ = use_local_scrapes
    yield from STATUTORY_OVERSIGHT_BODIES


@dlt.resource(name="uk_roi_asymmetric_cyber_and_osa_seams", write_disposition="replace")
def uk_roi_asymmetric_cyber_and_osa_seams_resource(
    *, use_local_scrapes: bool = True
) -> Iterator[dict[str, Any]]:
    """Yield UK-ROI institutional asymmetry crosswalk records."""
    _ = use_local_scrapes
    yield from UK_ROI_ASYMMETRIC_SEAMS


@dlt.source(name="british_isles_oversight_and_devolved")
def british_isles_oversight_and_devolved_source(*, use_local_scrapes: bool = True) -> list[Any]:
    """Combined DLT source closing documented devolved policing & oversight catalogue gaps."""
    return [
        devolved_and_specialist_forces_resource(use_local_scrapes=use_local_scrapes),
        statutory_oversight_bodies_resource(use_local_scrapes=use_local_scrapes),
        uk_roi_asymmetric_cyber_and_osa_seams_resource(use_local_scrapes=use_local_scrapes),
    ]


__all__ = [
    "DEVOLVED_AND_SPECIALIST_FORCES",
    "STATUTORY_OVERSIGHT_BODIES",
    "UK_ROI_ASYMMETRIC_SEAMS",
    "british_isles_oversight_and_devolved_source",
    "devolved_and_specialist_forces_resource",
    "statutory_oversight_bodies_resource",
    "uk_roi_asymmetric_cyber_and_osa_seams_resource",
]
