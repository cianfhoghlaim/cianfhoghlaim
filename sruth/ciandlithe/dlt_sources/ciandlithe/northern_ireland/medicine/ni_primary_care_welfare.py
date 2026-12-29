# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Allowlisted Northern Ireland Primary Care, DDA 1995, NIPSO, UK GDPR & CTA Welfare DLT Source.

Implements the public Zone-A statutory corpus manifest from `BLIP-NI-2026-014`
(**NI Healthcare Redress Agent Architecture**) for `sruth/ciandlithe`:
  - `statutory_instruments_xml`: 17 primary legislation & NI Statutory Rule entries
    (including unapplied amending Performers Lists rules `S.R. 2008/434`, `S.R. 2010/376`,
    and HSCB-dissolution consequential amendments `S.R. 2022/109`).
  - `regulatory_guidance_docs`: 6 authoritative regulatory guidance documents
    (BSO `HSC/R1 V3/2021`, DoH NI HSC MCHP Standards, DoH NI Being Open Feb 2026,
    SPPG FPS Complaints, Ninth Addendum Vento Bands Apr 2026, ICO Health SAR Exemptions).

Hard Invariants:
  - Strictly public Zone-A OSINT sources listed in `osint_allowlist.yaml`.
  - Respects `USE_LOCAL_SCRAPES=true` (offline deterministic manifest fallback — zero network calls).
  - Never cites GB `Equality Act 2010`, NHS England ICBs, or DWP instruments for NI claims.
"""
from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt

LEGISLATION_MANIFEST: tuple[dict[str, str], ...] = (
    {
        "doc_id": "nisr_2004_140_body",
        "cluster": "gms_contracts_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2004 No. 140 (Body & Regs 15, 18, 20, 26)",
        "url": "https://www.legislation.gov.uk/nisr/2004/140/body/data.xml",
        "divergence_note": "Enforced by DoH SPPG and BSO NHAIS post-HSC Act (NI) 2022; replaces NHS England ICB GMS regs.",
    },
    {
        "doc_id": "nisr_2004_140_sch5",
        "cluster": "gms_contracts_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2004 No. 140 Schedule 5 (Paras 4-6, 15-17, 19-21, 32-37, 107)",
        "url": "https://www.legislation.gov.uk/nisr/2004/140/schedule/5/data.xml",
        "divergence_note": "NI patient registration, violent-removal police-report rule, assignments, and Para 107 notices sit in Schedule 5.",
    },
    {
        "doc_id": "nia_2022_3",
        "cluster": "gms_contracts_ni",
        "jurisdiction": "NI",
        "citation": "2022 c. 3 (N.I.) Health and Social Care Act (Northern Ireland) 2022",
        "url": "https://www.legislation.gov.uk/nia/2022/3/data.xml",
        "divergence_note": "Dissolved HSCB on 1 April 2022; transferred Board powers to DoH (SPPG) and RBSO (BSO).",
    },
    {
        "doc_id": "nisr_2022_109",
        "cluster": "gms_contracts_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2022 No. 109 HSC Act (NI) 2022 (Consequential Amendments) Regs 2022",
        "url": "https://www.legislation.gov.uk/nisr/2022/109/data.xml",
        "divergence_note": "Applies HSCB dissolution consequential substitutions to S.R. 2004/140 and S.R. 2004/149.",
    },
    {
        "doc_id": "nisr_2004_149",
        "cluster": "performers_lists_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2004 No. 149 HPSS (Primary Medical Services Performers Lists) Regs (NI) 2004",
        "url": "https://www.legislation.gov.uk/nisr/2004/149/data.xml",
        "divergence_note": "Base NI Performers List rules, Reg. 12 withdrawal lock during investigation, Reg. 14 7-day notices.",
    },
    {
        "doc_id": "nisr_2008_434",
        "cluster": "performers_lists_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2008 No. 434 Performers Lists (Amendment) Regs (NI) 2008",
        "url": "https://www.legislation.gov.uk/nisr/2008/434/data.xml",
        "divergence_note": "Inserts Regs 7A, 8(3), and 8A into S.R. 2004/149 (unapplied editorial amendment on base view).",
    },
    {
        "doc_id": "nisr_2010_376",
        "cluster": "performers_lists_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2010 No. 376 Performers Lists (Amendment) Regs (NI) 2010",
        "url": "https://www.legislation.gov.uk/nisr/2010/376/data.xml",
        "divergence_note": "Inserts Regs 6A-6C into S.R. 2004/149 (unapplied editorial amendment on base view).",
    },
    {
        "doc_id": "nisr_2010_222",
        "cluster": "performers_lists_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2010 No. 222 Medical Profession (Responsible Officers) Regs (NI) 2010",
        "url": "https://www.legislation.gov.uk/nisr/2010/222/data.xml",
        "divergence_note": "Designates DoH/SPPG for sessional GPs and NIMDTA (Sch. 1 Pt. 1 para. 5) for GP Registrars.",
    },
    {
        "doc_id": "ukpga_1995_50_ni",
        "cluster": "dda_1995_ni",
        "jurisdiction": "NI",
        "citation": "1995 c. 50 Disability Discrimination Act 1995 (NI Extent: ss 19-21, 21B-21E, 25, 28, 55-58, Sch 3)",
        "url": "https://www.legislation.gov.uk/ukpga/1995/50/data.xml",
        "divergence_note": "Remains governing disability statute in NI; GB Equality Act 2010 does NOT extend to NI.",
    },
    {
        "doc_id": "nisi_2006_312",
        "cluster": "dda_1995_ni",
        "jurisdiction": "NI",
        "citation": "S.I. 2006/312 (N.I. 1) Disability Discrimination (NI) Order 2006",
        "url": "https://www.legislation.gov.uk/nisi/2006/312/data.xml",
        "divergence_note": "Inserted ss. 21B-21E public-function duties and substituted s. 56 statutory questionnaire.",
    },
    {
        "doc_id": "nia_2016_4",
        "cluster": "mchp_nipso_ni",
        "jurisdiction": "NI",
        "citation": "2016 c. 4 (N.I.) Public Services Ombudsman Act (Northern Ireland) 2016",
        "url": "https://www.legislation.gov.uk/nia/2016/4/data.xml",
        "divergence_note": "Confers ss. 15(2)(b) & 16(2)(b) clinical-judgment merits review, s. 8 own-initiative, and ss. 52-53 County Court relief.",
    },
    {
        "doc_id": "ukpga_2018_12_sar",
        "cluster": "uk_gdpr_dpa_2018",
        "jurisdiction": "UK_NI",
        "citation": "2018 c. 12 Data Protection Act 2018 (ss 165, 167, 204-205, Sch 2 Pt 3 para 17, Sch 3)",
        "url": "https://www.legislation.gov.uk/ukpga/2018/12/data.xml",
        "divergence_note": "Sch. 2 para. 17 health data test overrides third-party redaction of health professionals in EHR audit trails.",
    },
    {
        "doc_id": "uksi_2012_1916_reg225",
        "cluster": "medicines_welfare_housing_ni",
        "jurisdiction": "UK_NI",
        "citation": "S.I. 2012/1916 Human Medicines Regulations 2012 (Reg. 225 & Sch. 23 para. 4)",
        "url": "https://www.legislation.gov.uk/uksi/2012/1916/regulation/225/data.xml",
        "divergence_note": "Authorises emergency pharmacy supply of smallest asthma aerosol pack at patient request.",
    },
    {
        "doc_id": "nisr_2010_55_med_ev",
        "cluster": "medicines_welfare_housing_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2010 No. 55 & S.R. 2022 No. 182 amending Social Security (Medical Evidence) Regs (NI) 1976",
        "url": "https://www.legislation.gov.uk/nisr/2010/55/data.xml",
        "divergence_note": "Substitutes Reg. 2(1)(b) permitting non-fit-note sufficient alternative medical evidence for DfC NI WCA.",
    },
    {
        "doc_id": "nisr_2016_216_uc",
        "cluster": "medicines_welfare_housing_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2016 No. 216 Universal Credit Regulations (Northern Ireland) 2016",
        "url": "https://www.legislation.gov.uk/nisr/2016/216/data.xml",
        "divergence_note": "DfC NI statutory instrument (Regs 28, 40, 41) distinct from GB DWP Universal Credit Regs 2013.",
    },
    {
        "doc_id": "nisr_2016_217_pip",
        "cluster": "medicines_welfare_housing_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2016 No. 217 Personal Independence Payment Regulations (NI) 2016",
        "url": "https://www.legislation.gov.uk/nisr/2016/217/data.xml",
        "divergence_note": "DfC NI PIP assessment rules (Regs 8-10, 16) requiring zero GP fit note to initiate.",
    },
    {
        "doc_id": "nisr_2016_221_da",
        "cluster": "medicines_welfare_housing_ni",
        "jurisdiction": "NI",
        "citation": "S.R. 2016 No. 221 UC, PIP, JSA and ESA (Decisions and Appeals) Regs (NI) 2016",
        "url": "https://www.legislation.gov.uk/nisr/2016/221/data.xml",
        "divergence_note": "Governs Regs 9, 24, 26 official-error revision and medical-evidence supersession effective dates.",
    },
    {
        "doc_id": "nisr_2019_77_cta",
        "cluster": "medicines_welfare_housing_ni",
        "jurisdiction": "NI_IE",
        "citation": "S.R. 2019 No. 77 Social Security (Ireland) Order (Northern Ireland) 2019",
        "url": "https://www.legislation.gov.uk/nisr/2019/77/data.xml",
        "divergence_note": "Incorporates 1 Feb 2019 UK-Ireland CTA Social Security Convention into NI welfare law.",
    },
    {
        "doc_id": "nisi_1988_1990_housing",
        "cluster": "medicines_welfare_housing_ni",
        "jurisdiction": "NI",
        "citation": "S.I. 1988/1990 (N.I. 23) Housing (Northern Ireland) Order 1988 Part II",
        "url": "https://www.legislation.gov.uk/nisi/1988/1990/part/II/data.xml",
        "divergence_note": "Centralises NI statutory homelessness duties (Arts 5, 6B, 7-11) in NIHE.",
    },
)

REGULATORY_GUIDANCE_URLS: tuple[dict[str, str], ...] = (
    {
        "doc_id": "bso_hscr1_v3_2021",
        "authority": "BSO Medical Registrations",
        "url": "https://bso.hscni.net/wp-content/uploads/2022/09/HSCR-1-ENGLISH.pdf",
    },
    {
        "doc_id": "doh_ni_hsc_mchp_standards",
        "authority": "Department of Health NI / NIPSO",
        "url": "https://www.health-ni.gov.uk/publications/hsc-complaints-standards-and-guidelines",
    },
    {
        "doc_id": "doh_ni_being_open_feb_2026",
        "authority": "Department of Health NI",
        "url": "https://www.health-ni.gov.uk/sites/default/files/2026-02/Being%20Open%20Framework%20-%20Revised%20Press%20office%20Version%20-%20PDF%20FINAL%20%20Feb%2026.PDF",
    },
    {
        "doc_id": "sppg_honest_broker_fps",
        "authority": "DoH SPPG Family Practitioner Services",
        "url": "https://online.hscni.net/fps-complaints/",
    },
    {
        "doc_id": "vento_ninth_addendum_apr_2026",
        "authority": "Employment Tribunals Presidential Guidance (Persuasive NI Quantum)",
        "url": "https://www.judiciary.uk/wp-content/uploads/2026/03/Vento-bands-presidential-guidance-April-2026-addendum-1.pdf",
    },
    {
        "doc_id": "ico_sar_exemptions_health",
        "authority": "Information Commissioner's Office",
        "url": "https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/exemptions/a-guide-to-the-data-protection-exemptions/",
    },
)


def _offline_mode_enabled() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "true").strip().lower() in {"1", "true", "yes"}


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


@dlt.source(name="blig_ni_statutory_corpus")
def ni_primary_care_welfare_source(
    *,
    local_cache_dir: Path | None = None,
    use_local_scrapes: bool | None = None,
) -> list[Any]:
    """Return `statutory_instruments_xml` and `regulatory_guidance_docs` DLT resources."""
    offline = _offline_mode_enabled() if use_local_scrapes is None else use_local_scrapes

    @dlt.resource(
        name="statutory_instruments_xml",
        write_disposition="merge",
        primary_key="doc_id",
    )
    def fetch_legislation_xml() -> Iterator[dict[str, Any]]:
        now_iso = datetime.now(UTC).isoformat()
        for item in LEGISLATION_MANIFEST:
            cached_path = local_cache_dir / f"{item['doc_id']}.xml" if local_cache_dir else None
            if cached_path and cached_path.is_file():
                xml_text = cached_path.read_text(encoding="utf-8", errors="replace")
                source_mode = "local_cache"
            elif offline:
                xml_text = ""
                source_mode = "offline_manifest_stub"
            else:
                import httpx

                headers = {"User-Agent": "CIANDLITHE-BLIG-v1/2026.12 (Statutory-Corpus-Sync)"}
                with httpx.Client(timeout=45.0, follow_redirects=True, headers=headers) as client:
                    resp = client.get(item["url"])
                    resp.raise_for_status()
                    xml_text = resp.content.decode("utf-8", errors="replace")
                source_mode = "live_http_xml"

            yield {
                **item,
                "source_mode": source_mode,
                "content_xml": xml_text,
                "sha256": _sha256_text(xml_text or item["url"]),
                "osint_ceiling_enforced": True,
                "analyst_review_required": True,
                "automated_submission_allowed": False,
                "ingested_at_utc": now_iso,
            }

    @dlt.resource(
        name="regulatory_guidance_docs",
        write_disposition="merge",
        primary_key="doc_id",
    )
    def fetch_guidance_docs() -> Iterator[dict[str, Any]]:
        now_iso = datetime.now(UTC).isoformat()
        for doc in REGULATORY_GUIDANCE_URLS:
            cached_path = local_cache_dir / f"{doc['doc_id']}.md" if local_cache_dir else None
            if cached_path and cached_path.is_file():
                md_text = cached_path.read_text(encoding="utf-8", errors="replace")
                source_mode = "local_cache"
            elif offline:
                md_text = ""
                source_mode = "offline_manifest_stub"
            else:
                import httpx

                headers = {"User-Agent": "CIANDLITHE-BLIG-v1/2026.12 (Guidance-Sync)"}
                with httpx.Client(timeout=45.0, follow_redirects=True, headers=headers) as client:
                    resp = client.get(doc["url"])
                    resp.raise_for_status()
                    md_text = resp.content.decode("utf-8", errors="replace")
                source_mode = "live_http_fetch"

            yield {
                **doc,
                "source_mode": source_mode,
                "content_markdown": md_text,
                "sha256": _sha256_text(md_text or doc["url"]),
                "osint_ceiling_enforced": True,
                "analyst_review_required": True,
                "automated_submission_allowed": False,
                "ingested_at_utc": now_iso,
            }

    return [fetch_legislation_xml, fetch_guidance_docs]


__all__ = [
    "LEGISLATION_MANIFEST",
    "REGULATORY_GUIDANCE_URLS",
    "ni_primary_care_welfare_source",
]
