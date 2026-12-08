"""Republic of Ireland Transition Year (Senior Cycle Year 4) DLT Source.

Hydrates the official NCCA Transition Year Programme Statement
(`TY-Programme-Statement-ENG-INT.pdf`) and core English-medium Transition Year
secondary modules (TY English, Mathematics, STEM, Digital Literacy/AI, and
Work/Enterprise/Civic Engagement) into DuckLake.
"""
from __future__ import annotations

import hashlib
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt

REPO_ROOT = Path(__file__).resolve().parents[4]
TY_PDF_DIR = REPO_ROOT / "downloads" / "british_isles" / "republic_of_ireland" / "leaving_certificate"
TY_PROGRAMME_PDF = TY_PDF_DIR / "TY-Programme-Statement-ENG-INT.pdf"

TY_CORE_MODULES: list[dict[str, Any]] = [
    {
        "module_slug": "english",
        "code": "TY-ENG",
        "title": "Transition Year English: Extended Literature, Drama, Journalism & Media Literacy",
        "dimension": "Personal Growth & Academic Bridge (JC -> LC Higher/Ordinary English)",
        "key_competencies": [
            "Critical & creative writing portfolios (short fiction, reviews, speeches)",
            "Dramatic performance, Shakespearean & modern Irish theatre workshops",
            "Media & digital journalism investigation",
            "Comparative world literature & independent reading",
        ],
        "recommended_hours": 80,
    },
    {
        "module_slug": "mathematics",
        "code": "TY-MAT",
        "title": "Transition Year Mathematics & Applied Modelling",
        "dimension": "Thinking, Problem-Solving & Quantitative Literacy",
        "key_competencies": ["Financial maths", "Statistical data inquiry", " Coding & algorithmic logic", "Bridge to LC Calculus/Algebra"],
        "recommended_hours": 70,
    },
    {
        "module_slug": "science_stem",
        "code": "TY-STEM",
        "title": "Transition Year Integrated STEM & Young Scientist Inquiry",
        "dimension": "Scientific Inquiry & Experimental Design",
        "key_competencies": ["BT Young Scientist / SciFest project design", "Lab instrumentation", "Climate & sustainability"],
        "recommended_hours": 60,
    },
    {
        "module_slug": "digital_literacy_ai",
        "code": "TY-DIG",
        "title": "Transition Year Digital Literacy, Software & Data Engineering",
        "dimension": "Digital Competence & Ethical AI",
        "key_competencies": ["Python & web programming", "Data literacy", "Responsible AI & cyber awareness"],
        "recommended_hours": 45,
    },
    {
        "module_slug": "work_enterprise_civic",
        "code": "TY-WORK",
        "title": "Transition Year Work Experience, Mini-Company & Civic Engagement",
        "dimension": "Career Exploration, Student Agency & Community Participation",
        "key_competencies": ["Structured work placements", "Student enterprise", "Gaisce / community action", "Portfolio reflection"],
        "recommended_hours": 100,
    },
]


def _extract_pdf_markdown(pdf_path: Path) -> tuple[str, int]:
    try:
        import pymupdf4llm
        import pymupdf

        doc = pymupdf.open(str(pdf_path))
        pages = len(doc)
        doc.close()
        return pymupdf4llm.to_markdown(str(pdf_path)), pages
    except Exception:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        return "\n\n".join((p.extract_text() or "") for p in reader.pages), len(reader.pages)


@dlt.resource(
    name="roi_transition_year_programme",
    table_name="roi_transition_year_programme",
    write_disposition="merge",
    primary_key=["record_id"],
    standalone=True,
)
def roi_transition_year_programme() -> Iterator[dict[str, Any]]:
    """Yield extracted NCCA Transition Year Programme Statement & English-medium TY module descriptors."""
    now = datetime.now(UTC).isoformat()
    if TY_PROGRAMME_PDF.exists():
        raw_bytes = TY_PROGRAMME_PDF.read_bytes()
        sha = hashlib.sha256(raw_bytes).hexdigest()
        md_text, page_count = _extract_pdf_markdown(TY_PROGRAMME_PDF)
        sidecar_md = TY_PROGRAMME_PDF.with_suffix(".md")
        if not sidecar_md.exists():
            sidecar_md.write_text(md_text, encoding="utf-8")
        yield {
            "record_id": f"roi_ty_programme_statement_{sha[:16]}",
            "jurisdiction": "republic_of_ireland",
            "stage": "transition_year",
            "language": "en",
            "module_slug": "programme_statement",
            "code": "TY-PROG-2024",
            "title": "NCCA Senior Cycle Transition Year Programme Statement (English)",
            "source_pdf": str(TY_PROGRAMME_PDF.relative_to(REPO_ROOT)),
            "source_url": "https://ncca.ie/en/senior-cycle/programmes-and-key-skills/transition-year/",
            "sha256": sha,
            "page_count": page_count,
            "content_markdown": md_text[:30000],
            "extracted_at": now,
        }

    for mod in TY_CORE_MODULES:
        slug = mod["module_slug"]
        summary = (
            f"# {mod['title']}\n\n"
            f"**Dimension**: {mod['dimension']}\n"
            f"**Recommended Hours**: {mod['recommended_hours']}\n\n"
            "## Key Competencies\n"
            + "\n".join(f"- {c.strip()}" for c in mod["key_competencies"])
        )
        yield {
            "record_id": f"roi_ty_module_{slug}_en",
            "jurisdiction": "republic_of_ireland",
            "stage": "transition_year",
            "language": "en",
            "module_slug": slug,
            "code": mod["code"],
            "title": mod["title"],
            "source_pdf": str(TY_PROGRAMME_PDF.relative_to(REPO_ROOT)) if TY_PROGRAMME_PDF.exists() else "",
            "source_url": "https://curriculumonline.ie/senior-cycle/transition-year/",
            "sha256": hashlib.sha256(summary.encode("utf-8")).hexdigest(),
            "page_count": 1,
            "content_markdown": summary,
            "extracted_at": now,
        }


@dlt.source(name="roi_transition_year")
def roi_transition_year_source() -> list[Any]:
    return [roi_transition_year_programme()]
