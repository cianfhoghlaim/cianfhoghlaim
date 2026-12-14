"""Read-Only Leabharlann Transnational Political, Constitutional & Gaelic Synthesis (Case Study 7).

Sourced from `GitHub Political PDFs and Gemini.docx`.
Strictly READ-ONLY against `/Users/cianmacandeisigh/dev/leabharlann/` — NEVER
mutates or deletes any file in `leabharlann/`. Indexes thematic dossiers across
the 5 axes of the report into DuckLake for `sruth/ciandlithe` (BLIG v1) and
cross-community constitutional/linguistic research:
  1. Cross-Community Centrism & Good Friday Agreement Dual Citizenship
  2. Belfast Cross-Community Gaelic Revival
  3. Transnational CCEA / NCCA / EUR-Lex Post-Brexit Regulatory Equivalence
  4. Ethnohistorical Jurisprudence & Brehon-Crown Legal Pluralism
  5. Minority-Language Computational Sovereignty & Federated AI
"""
from __future__ import annotations

import hashlib
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt

REPO_ROOT = Path(__file__).resolve().parents[3]
READ_ONLY_LEABHARLANN_ROOT = REPO_ROOT.parent / "leabharlann"

TRANSNATIONAL_THEMATIC_AXES: tuple[dict[str, str], ...] = (
    {
        "axis_id": "gfa_dual_citizenship_centrism",
        "title": "Cross-Community Centrism, Party Alignment & Good Friday Agreement Citizenship",
        "jurisdictions": "NI,IE,GB",
        "blig_layer": "constitutional_treaty",
        "keywords": "good friday agreement,citizenship,stormont,alliance,centrism",
    },
    {
        "axis_id": "belfast_cross_community_gaelic",
        "title": "Belfast Cross-Community Gaelic Revival & Linguistic Depoliticisation",
        "jurisdictions": "NI,IE",
        "blig_layer": "cultural_language_rights",
        "keywords": "turas,gaeilge,belfast,irish language,ulster scots",
    },
    {
        "axis_id": "ccea_ncca_eurlex_equivalence",
        "title": "Transnational Educational Governance, CCEA/NCCA Equivalence & EUR-Lex",
        "jurisdictions": "NI,IE,EU",
        "blig_layer": "regulatory_equivalence",
        "keywords": "ccea,ncca,eur-lex,windsor framework,brexit",
    },
    {
        "axis_id": "brehon_crown_legal_pluralism",
        "title": "Ethnohistorical Jurisprudence & Brehon-Crown Legal Pluralism",
        "jurisdictions": "IE,GB,WL,SC",
        "blig_layer": "historical_jurisprudence",
        "keywords": "brehon,crown,saoi,warrant,pluralism,lineage",
    },
    {
        "axis_id": "minority_language_federated_ai",
        "title": "Minority-Language Computational Sovereignty & Federated AI (gaBERT / Flower)",
        "jurisdictions": "IE,NI,WL,SC,EU",
        "blig_layer": "sovereign_ai_governance",
        "keywords": "gabert,flower,splitfed,federated,sovereignty",
    },
)


@dlt.source(name="leabharlann_transnational_politics")
def leabharlann_transnational_politics_source(
    leabharlann_root: str | Path = READ_ONLY_LEABHARLANN_ROOT,
):
    """Strictly read-only DLT source indexing `leabharlann` transnational thematic axes."""
    root = Path(leabharlann_root)
    now = datetime.now(UTC).isoformat()

    @dlt.resource(
        name="transnational_thematic_axes",
        write_disposition="merge",
        primary_key=["axis_id"],
    )
    def transnational_thematic_axes() -> Iterator[dict[str, Any]]:
        for axis in TRANSNATIONAL_THEMATIC_AXES:
            yield {
                **axis,
                "leabharlann_read_only": True,
                "ingested_at": now,
            }

    @dlt.resource(
        name="leabharlann_political_inventory",
        write_disposition="merge",
        primary_key=["file_id"],
    )
    def leabharlann_political_inventory() -> Iterator[dict[str, Any]]:
        politics_dir = root / "gemini_deep_research" / "politics"
        if not politics_dir.exists():
            return
        for pdf in sorted(politics_dir.glob("*.pdf")):
            fid = hashlib.sha256(str(pdf.name).encode("utf-8")).hexdigest()[:20]
            yield {
                "file_id": fid,
                "file_name": pdf.name,
                "file_path": str(pdf),
                "size_bytes": pdf.stat().st_size,
                "leabharlann_read_only": True,
                "ingested_at": now,
            }

    return (transnational_thematic_axes, leabharlann_political_inventory)


__all__ = [
    "READ_ONLY_LEABHARLANN_ROOT",
    "TRANSNATIONAL_THEMATIC_AXES",
    "leabharlann_transnational_politics_source",
]
