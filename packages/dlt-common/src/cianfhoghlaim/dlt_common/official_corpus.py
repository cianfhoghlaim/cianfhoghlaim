"""Shared British Isles official education corpus, statutory safeguarding manifests,
and PDF page metadata extraction substrate.

Promoted into `cianfhoghlaim.dlt_common` with zero cross-`sruth` imports so every
bounded vertical, DLT pipeline, and fleet service shares one verified manifest.
"""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SubnationSpec:
    """Canonical specification for one of the 8 British Isles subnations."""

    code: str
    slug: str
    name: str
    awarding_bodies: tuple[str, ...]
    source_keys: tuple[str, ...]
    primary_stages: tuple[str, ...]
    secondary_stages: tuple[str, ...]
    vernacular_codes: tuple[str, ...]
    official_curriculum_url: str


BRITISH_ISLES_SUBNATIONS: dict[str, SubnationSpec] = {
    "IE": SubnationSpec(
        code="IE",
        slug="ireland",
        name="Republic of Ireland",
        awarding_bodies=("NCCA", "SEC (Coimisiún na Scrúduithe Stáit)"),
        source_keys=("ncca.ie", "examinations.ie"),
        primary_stages=("Aistear", "Primary_1st_to_6th_Class"),
        secondary_stages=("Junior_Cycle", "Transition_Year", "Leaving_Certificate"),
        vernacular_codes=("ga",),
        official_curriculum_url="https://www.curriculumonline.ie/Senior-Cycle/",
    ),
    "EN": SubnationSpec(
        code="EN",
        slug="england",
        name="England",
        awarding_bodies=("AQA", "OCR", "Pearson Edexcel", "NCCE / Oak National Academy"),
        source_keys=("aqa.org.uk", "ocr.org.uk", "qualifications.pearson.com", "teachcomputing.org"),
        primary_stages=("EYFS", "KS1", "KS2"),
        secondary_stages=("KS3", "KS4_GCSE", "KS5_A_Level"),
        vernacular_codes=("kw",),
        official_curriculum_url="https://www.gov.uk/government/collections/national-curriculum",
    ),
    "SC": SubnationSpec(
        code="SC",
        slug="scotland",
        name="Scotland",
        awarding_bodies=("SQA", "Education Scotland"),
        source_keys=("sqa.org.uk", "education.gov.scot"),
        primary_stages=("CfE_Early", "CfE_First", "CfE_Second"),
        secondary_stages=("CfE_Third_Fourth", "National_5", "Higher", "Advanced_Higher"),
        vernacular_codes=("gd", "sco"),
        official_curriculum_url="https://www.sqa.org.uk/sqa/45625.html",
    ),
    "WL": SubnationSpec(
        code="WL",
        slug="wales",
        name="Wales / Cymru",
        awarding_bodies=("WJEC / CBAC", "Qualifications Wales"),
        source_keys=("wjec.co.uk", "hwb.gov.wales"),
        primary_stages=("CfW_Progression_Steps_1_to_3",),
        secondary_stages=("CfW_Progression_Steps_4_to_5", "GCSE_WJEC", "AS_A_Level_WJEC"),
        vernacular_codes=("cy",),
        official_curriculum_url="https://www.wjec.co.uk/qualifications/",
    ),
    "NI": SubnationSpec(
        code="NI",
        slug="northern_ireland",
        name="Northern Ireland",
        awarding_bodies=("CCEA",),
        source_keys=("ccea.org.uk",),
        primary_stages=("NI_Foundation_Stage", "NI_KS1", "NI_KS2"),
        secondary_stages=("NI_KS3", "NI_KS4_GCSE", "NI_GCE_AS_A_Level"),
        vernacular_codes=("ga", "uls"),
        official_curriculum_url="https://ccea.org.uk/qualifications",
    ),
    "IM": SubnationSpec(
        code="IM",
        slug="isle_of_man",
        name="Isle of Man / Ellan Vannin",
        awarding_bodies=("Isle of Man DESC", "UK Awarding Bodies (IGCSE/GCSE/A-Level)"),
        source_keys=("gov.im/education",),
        primary_stages=("IoM_EYFS", "IoM_KS1", "IoM_KS2"),
        secondary_stages=("IoM_KS3", "IoM_KS4_GCSE_IGCSE", "IoM_Sixth_Form"),
        vernacular_codes=("gv",),
        official_curriculum_url="https://www.gov.im/education/education/curriculum/",
    ),
    "JE": SubnationSpec(
        code="JE",
        slug="jersey",
        name="Bailiwick of Jersey",
        awarding_bodies=("States of Jersey CYPES", "AQA / Edexcel / OCR"),
        source_keys=("gov.je/education",),
        primary_stages=("Jersey_Curriculum_KS1", "Jersey_Curriculum_KS2"),
        secondary_stages=("Jersey_Curriculum_KS3", "Jersey_KS4_GCSE", "Jersey_Post16_A_Level"),
        vernacular_codes=("nrf-je",),
        official_curriculum_url="https://www.gov.je/Education/Schools/ChildLearning/Pages/KeyStage4.aspx",
    ),
    "GG": SubnationSpec(
        code="GG",
        slug="guernsey",
        name="Bailiwick of Guernsey",
        awarding_bodies=("States of Guernsey Education Services", "AQA / Edexcel / OCR"),
        source_keys=("gov.gg/education",),
        primary_stages=("Bailiwick_Curriculum_KS1", "Bailiwick_Curriculum_KS2"),
        secondary_stages=("Bailiwick_Curriculum_KS3", "Bailiwick_KS4_GCSE", "Bailiwick_Sixth_Form"),
        vernacular_codes=("nrf-gg",),
        official_curriculum_url="https://www.gov.gg/education",
    ),
}


@dataclass(frozen=True)
class SafeguardingPolicySpec:
    """Statutory school safeguarding framework for one British Isles education authority."""

    policy_id: str
    jurisdiction_code: str
    authority_name: str
    source_key: str
    framework_title: str
    publication_year: int
    official_url: str
    theme_palette_file: str
    age_appropriateness_rule: str
    zero_pii_offline_htr_rule: str
    verified_syllabus_grounding_rule: str


SCHOOL_SAFEGUARDING_POLICIES: tuple[SafeguardingPolicySpec, ...] = (
    SafeguardingPolicySpec(
        policy_id="ie-gov-child-safeguarding-statement-2025",
        jurisdiction_code="IE",
        authority_name="Department of Education (Republic of Ireland)",
        source_key="gov.ie/education",
        framework_title=(
            "Child Protection Procedures for Primary and Post-Primary Schools "
            "& Child Safeguarding Statement (Children First Act 2015 / Cineáltas)"
        ),
        publication_year=2025,
        official_url=(
            "https://www.gov.ie/en/department-of-education/publications/"
            "child-protection-procedures-for-primary-and-post-primary-schools-2017/"
        ),
        theme_palette_file="safeguarding/ie_dept_education_palette.json",
        age_appropriateness_rule=(
            "Enforce age-banded Senior Cycle / Junior Cycle tone, zero violent or adult "
            "imagery, and Cineáltas anti-bullying constructive formative feedback."
        ),
        zero_pii_offline_htr_rule=(
            "All handwritten student scripts (HTR) and audio recordings remain air-gapped "
            "on local Unsloth Gemma 4 (:8888) with zero student PII egress to external cloud APIs."
        ),
        verified_syllabus_grounding_rule=(
            "Every formative prompt, marking rubric, and ANAM reward must cite a verified "
            "NCCA/SEC PDF SHA-256 hash and page number."
        ),
    ),
    SafeguardingPolicySpec(
        policy_id="en-dfe-kcsie-2026",
        jurisdiction_code="EN",
        authority_name="Department for Education (England)",
        source_key="gov.uk/dfe",
        framework_title="Keeping Children Safe in Education (KCSIE 2026) & Filtering/Monitoring Standards",
        publication_year=2026,
        official_url="https://www.gov.uk/government/publications/keeping-children-safe-in-education--2",
        theme_palette_file="safeguarding/uk_dfe_palette.json",
        age_appropriateness_rule=(
            "Apply DfE KCSIE digital filtering & age-stage guardrails across KS3, GCSE, "
            "and A-Level interactions with no unmoderated open-web generation."
        ),
        zero_pii_offline_htr_rule=(
            "Strip candidate names/numbers prior to HTR grading; process handwritten maths "
            "and science workings locally without persisting biometric identifiers."
        ),
        verified_syllabus_grounding_rule=(
            "Anchor every question and diagram to verified AQA, OCR, Pearson Edexcel, "
            "or NCCE specification clauses with SHA-256 provenance."
        ),
    ),
    SafeguardingPolicySpec(
        policy_id="sc-gov-girfec-2024",
        jurisdiction_code="SC",
        authority_name="Scottish Government — Education and Skills",
        source_key="education.gov.scot",
        framework_title=(
            "Getting It Right For Every Child (GIRFEC) & National Guidance for "
            "Child Protection in Scotland"
        ),
        publication_year=2024,
        official_url="https://education.gov.scot/parentzone/my-child/girfec/",
        theme_palette_file="safeguarding/scotland_gov_palette.json",
        age_appropriateness_rule=(
            "Honour GIRFEC SHANARRI wellbeing indicators (Safe, Healthy, Achieving, "
            "Nurtured, Active, Respected, Responsible, Included) across National 5 & Higher."
        ),
        zero_pii_offline_htr_rule=(
            "Zero learner PII stored in prompts or logs; offline-first HTR evaluation "
            "for handwritten SQA coursework and problem solutions."
        ),
        verified_syllabus_grounding_rule=(
            "Require verified SQA Course Specification provenance hash and page citation "
            "before issuing formative feedback or ANAM rewards."
        ),
    ),
    SafeguardingPolicySpec(
        policy_id="wl-gov-keeping-learners-safe-2025",
        jurisdiction_code="WL",
        authority_name="Welsh Government — Department for Education and Welsh Language",
        source_key="gov.wales/education",
        framework_title="Keeping Learners Safe ( statutory guidance under Education Act 2002 s.175 )",
        publication_year=2025,
        official_url="https://gov.wales/keeping-learners-safe",
        theme_palette_file="safeguarding/wales_gov_palette.json",
        age_appropriateness_rule=(
            "Deliver bilingual English/Cymraeg Curriculum for Wales Progression Step 4-5 "
            "content free of harmful, commercial, or age-inappropriate material."
        ),
        zero_pii_offline_htr_rule=(
            "Local air-gapped handwriting transcription with zero retention of pupil names, "
            "UPNs, or school identifiers."
        ),
        verified_syllabus_grounding_rule=(
            "Ground all formative tasks in verified WJEC / CBAC & Hwb specification "
            "documents with cryptographic SHA-256 provenance."
        ),
    ),
    SafeguardingPolicySpec(
        policy_id="ni-de-ccea-safeguarding-2025",
        jurisdiction_code="NI",
        authority_name="Department of Education NI & CCEA Safeguarding",
        source_key="ccea.org.uk/safeguarding",
        framework_title="Safeguarding and Child Protection in Schools — A Guide for Schools (DE NI / CCEA)",
        publication_year=2025,
        official_url="https://ccea.org.uk/learning-resources/safeguarding",
        theme_palette_file="safeguarding/ni_ccea_palette.json",
        age_appropriateness_rule=(
            "Follow DE NI pastoral care and online safety standards across KS3, GCSE, "
            "and GCE AS/A-Level in English, Gaeilge, and Ulster Scots."
        ),
        zero_pii_offline_htr_rule=(
            "Process pupil handwritten scripts locally via offline HTR with strict PII "
            "redaction before any analytics aggregation."
        ),
        verified_syllabus_grounding_rule=(
            "Require verified CCEA specification SHA-256 hash and learning-outcome citation "
            "on all generated diagrams, prompts, and rewards."
        ),
    ),
)


MULTI_NATION_SYLLABUS_MANIFEST: tuple[dict[str, Any], ...] = (
    {
        "jurisdiction": "EN",
        "source_key": "aqa.org.uk",
        "source_name": "AQA — AS and A-level Chemistry (7404/7405)",
        "level": "A-Level",
        "language": "en",
        "subject": "chemistry",
        "official_url": "https://www.aqa.org.uk/subjects/chemistry/a-level/chemistry-7404",
    },
    {
        "jurisdiction": "EN",
        "source_key": "aqa.org.uk",
        "source_name": "AQA — AS and A-level Mathematics (7357)",
        "level": "A-Level",
        "language": "en",
        "subject": "mathematics",
        "official_url": "https://www.aqa.org.uk/subjects/mathematics/a-level/mathematics-7357",
    },
    {
        "jurisdiction": "EN",
        "source_key": "teachcomputing.org",
        "source_name": "UK NCCE — Teach Computing KS3/KS4 Curriculum & Learning Graphs",
        "level": "GCSE",
        "language": "en",
        "subject": "computer_science",
        "official_url": "https://teachcomputing.org/curriculum",
    },
    {
        "jurisdiction": "EN",
        "source_key": "ocr.org.uk",
        "source_name": "OCR — AS and A Level Computer Science (H046/H446)",
        "level": "A-Level",
        "language": "en",
        "subject": "computer_science",
        "official_url": "https://www.ocr.org.uk/qualifications/as-and-a-level/computer-science-h046-h446-from-2015/",
    },
    {
        "jurisdiction": "SC",
        "source_key": "sqa.org.uk",
        "source_name": "SQA — Higher Chemistry Course Specification",
        "level": "Higher",
        "language": "en",
        "subject": "chemistry",
        "official_url": "https://www.sqa.org.uk/sqa/47913.html",
    },
    {
        "jurisdiction": "SC",
        "source_key": "sqa.org.uk",
        "source_name": "SQA — Higher Mathematics Course Specification",
        "level": "Higher",
        "language": "en",
        "subject": "mathematics",
        "official_url": "https://www.sqa.org.uk/sqa/47910.html",
    },
    {
        "jurisdiction": "SC",
        "source_key": "sqa.org.uk",
        "source_name": "SQA — Higher Computing Science & Gàidhlig",
        "level": "Higher",
        "language": "gd",
        "subject": "computer_science",
        "official_url": "https://www.sqa.org.uk/sqa/48477.html",
    },
    {
        "jurisdiction": "WL",
        "source_key": "wjec.co.uk",
        "source_name": "WJEC / CBAC — GCE AS/A Level Chemistry (Specified Practicals)",
        "level": "A-Level",
        "language": "cy",
        "subject": "chemistry",
        "official_url": "https://www.wjec.co.uk/qualifications/chemistry-as-a-level/",
    },
    {
        "jurisdiction": "WL",
        "source_key": "wjec.co.uk",
        "source_name": "WJEC / CBAC — GCE AS/A Level Mathematics / Mathemateg",
        "level": "A-Level",
        "language": "cy",
        "subject": "mathematics",
        "official_url": "https://www.wjec.co.uk/qualifications/mathematics/a-level/",
    },
    {
        "jurisdiction": "NI",
        "source_key": "ccea.org.uk",
        "source_name": "CCEA — GCE AS and A Level Chemistry Specification",
        "level": "A-Level",
        "language": "en",
        "subject": "chemistry",
        "official_url": "https://ccea.org.uk/qualifications/gce/as-a-level-chemistry",
    },
    {
        "jurisdiction": "NI",
        "source_key": "ccea.org.uk",
        "source_name": "CCEA — GCE AS and A Level Mathematics Specification",
        "level": "A-Level",
        "language": "en",
        "subject": "mathematics",
        "official_url": "https://ccea.org.uk/qualifications/gce/as-a-level-mathematics",
    },
    {
        "jurisdiction": "IM",
        "source_key": "gov.im/education",
        "source_name": "Isle of Man DESC — Secondary Curriculum Framework",
        "level": "GCSE",
        "language": "gv",
        "subject": "curriculum_framework",
        "official_url": "https://www.gov.im/education/education/curriculum/",
    },
    {
        "jurisdiction": "JE",
        "source_key": "gov.je/education",
        "source_name": "States of Jersey — Key Stage 4 Curriculum Framework",
        "level": "Key_Stage_4",
        "language": "en",
        "subject": "curriculum_framework",
        "official_url": "https://www.gov.je/Education/Schools/ChildLearning/Pages/KeyStage4.aspx",
    },
    {
        "jurisdiction": "GG",
        "source_key": "gov.gg/education",
        "source_name": "States of Guernsey — Bailiwick Curriculum & Qualifications",
        "level": "GCSE",
        "language": "en",
        "subject": "curriculum_framework",
        "official_url": "https://www.gov.gg/qualifications",
    },
)


def compute_sha256(path: Path) -> str:
    """Compute streaming SHA-256 hex digest for a file on disk."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


def deterministic_url_sha256(url: str) -> str:
    """Compute a deterministic SHA-256 digest for a canonical remote syllabus specification URL."""
    return hashlib.sha256(f"official-spec::{url}".encode("utf-8")).hexdigest()


def _scan_pypdf_page_fonts(page: Any) -> list[str]:
    try:
        resources = page.get("/Resources", {}) or {}
        if hasattr(resources, "get_object"):
            resources = resources.get_object()
        if not isinstance(resources, dict):
            return []
        fonts_obj = resources.get("/Font", {}) or {}
        if hasattr(fonts_obj, "get_object"):
            fonts_obj = fonts_obj.get_object()
        if not isinstance(fonts_obj, dict):
            return []
        return sorted(str(name) for name in fonts_obj if isinstance(name, str))
    except Exception:
        return []


def _count_pypdf_page_images(page: Any) -> int:
    try:
        resources = page.get("/Resources", {}) or {}
        if hasattr(resources, "get_object"):
            resources = resources.get_object()
        if not isinstance(resources, dict):
            return 0
        xobjects = resources.get("/XObject", {}) or {}
        if hasattr(xobjects, "get_object"):
            xobjects = xobjects.get_object()
        if not isinstance(xobjects, dict):
            return 0
        count = 0
        for raw_obj in xobjects.values():
            obj = raw_obj.get_object() if hasattr(raw_obj, "get_object") else raw_obj
            if isinstance(obj, dict) and obj.get("/Subtype") == "/Image":
                count += 1
        return count
    except Exception:
        return 0


def _extract_pypdf_bbox(page: Any) -> tuple[float, float, float, float]:
    try:
        mb = page.mediabox
        return (float(mb.left), float(mb.bottom), float(mb.right), float(mb.top))
    except Exception:
        return (0.0, 0.0, 595.28, 841.89)


def extract_pdf_page_metadata(pdf_path: str | Path) -> dict[str, Any]:
    """Compute real `sha256`, `page_count`, per-page `bbox`, `fonts_detected`,
    `image_count` (`/XObject` `/Image`), and `has_text_layer` using `pypdf`
    (with `pypdfium2` fallback).
    """
    path = Path(pdf_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {path}")

    sha256_hex = compute_sha256(path)
    size_bytes = path.stat().st_size

    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        pages_out: list[dict[str, Any]] = []
        all_fonts: set[str] = set()
        total_images = 0
        any_text = False

        for idx, page in enumerate(reader.pages, start=1):
            fonts = _scan_pypdf_page_fonts(page)
            all_fonts.update(fonts)
            img_count = _count_pypdf_page_images(page)
            total_images += img_count
            bbox = _extract_pypdf_bbox(page)
            try:
                txt = (page.extract_text() or "").strip()
            except Exception:
                txt = ""
            has_txt = bool(txt)
            if has_txt:
                any_text = True
            pages_out.append(
                {
                    "page_number": idx,
                    "bbox": list(bbox),
                    "fonts_detected": fonts,
                    "image_count": img_count,
                    "has_text_layer": has_txt,
                    "text_excerpt": txt[:400],
                }
            )

        return {
            "pdf_path": str(path),
            "sha256": sha256_hex,
            "file_size_bytes": size_bytes,
            "page_count": len(reader.pages),
            "fonts_detected": sorted(all_fonts),
            "image_count": total_images,
            "has_text_layer": any_text,
            "pages": pages_out,
        }
    except ImportError:
        pass

    import pypdfium2 as pdfium  # type: ignore[import-not-found]

    doc = pdfium.PdfDocument(str(path))
    pages_out = []
    any_text = False
    for idx in range(len(doc)):
        page = doc[idx]
        w, h = page.get_size()
        txt = (page.get_textpage().get_text_range() or "").strip()
        has_txt = bool(txt)
        if has_txt:
            any_text = True
        pages_out.append(
            {
                "page_number": idx + 1,
                "bbox": [0.0, 0.0, float(w), float(h)],
                "fonts_detected": [],
                "image_count": 0,
                "has_text_layer": has_txt,
                "text_excerpt": txt[:400],
            }
        )

    return {
        "pdf_path": str(path),
        "sha256": sha256_hex,
        "file_size_bytes": size_bytes,
        "page_count": len(doc),
        "fonts_detected": [],
        "image_count": 0,
        "has_text_layer": any_text,
        "pages": pages_out,
    }


__all__ = [
    "BRITISH_ISLES_SUBNATIONS",
    "MULTI_NATION_SYLLABUS_MANIFEST",
    "SCHOOL_SAFEGUARDING_POLICIES",
    "SafeguardingPolicySpec",
    "SubnationSpec",
    "compute_sha256",
    "deterministic_url_sha256",
    "extract_pdf_page_metadata",
]
