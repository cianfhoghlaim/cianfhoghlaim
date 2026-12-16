"""Canonical Modality-First Ingestion Substrate & Two-Zone Clearance Classifier.

Eliminates duplicated domain-specific file/email/PDF/Deep-Research classification
across `cianfhoghlaim`, `sruth/ciandlithe`, `sruth/cianchosaint`, and `sruth/tuatha`
without introducing cross-`sruth` imports.

Core invariants:
  1. Fail-closed Two-Zone clearance (`ClearanceZone.PRIVATE_VAULT` by default for
     any path under `stedding/`, any personal medical/legal/dispute filename, or
     any PII/case-ID token).
  2. `ClearanceZone.PUBLIC` is granted ONLY to general thematic/statutory/cultural/
     political/EdTech reports that pass both the explicit thematic allowlist and
     the zero-PII/zero-personal-case token audit.
  3. Zero mutations to read-only `leabharlann/`.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any


class ArtifactModality(StrEnum):
    DEEP_RESEARCH_REPORT = "deep_research_report"
    EMAIL_CORRESPONDENCE = "email_correspondence"
    PDF_OFFICE_DOCUMENT = "pdf_office_document"
    VISUAL_AV_EXHIBIT = "visual_av_exhibit"


class ClearanceZone(StrEnum):
    PUBLIC = "PUBLIC"
    PRIVATE_VAULT = "PRIVATE_VAULT"


class ContextDomain(StrEnum):
    TUATHA_CULTURE = "tuatha_culture"
    POLITICS_GOVERNANCE = "politics_governance"
    LEGAL_STATUTORY = "legal_statutory"
    MEDICINE_DISABILITY = "medicine_disability"
    EDUCATION_PEDAGOGY = "education_pedagogy"
    ROAD_CIVIC_SAFETY = "road_civic_safety"


# Any path containing these segments is ALWAYS forced into PRIVATE_VAULT (fail-closed)
PRIVATE_VAULT_PATH_SEGMENTS: tuple[str, ...] = (
    "/stedding/dlithe_vault/",
    "/stedding/chosaint_vault/",
    "/stedding/identity/",
    "/stedding/new_disability_allowance_application/",
    "/stedding/deep_research/",
    "/documents/iphone/",
    "/cian_mac_an_déisigh_uí_liatháin/",
    "/leabharlann/gemini_deep_research/medical/medical_records/",
    "/leabharlann/gemini_deep_research/medical/da/",
    "/leabharlann/gemini_deep_research/medical/cptsd/",
)

# Any filename/title/text matching these personal/litigation/PII markers is ALWAYS PRIVATE_VAULT
PRIVATE_PERSONAL_MARKERS_RE = re.compile(
    r"(?:"
    r"dean[_\s-]?of[_\s-]?students|meehan|omb-\d+|int:\d{4}:\d+|"
    r"cian[_\s-]?disability|deacy[_\s-]?family|claiming[_\s-]?r[_\s-]?na[_\s-]?gaillimhe|"
    r"claiming[_\s-]?irish[_\s-]?kingship|heraldic[_\s-]?research[_\s-]?for[_\s-]?dual|"
    r"challenging[_\s-]?university[_\s-]?rejection|campus[_\s-]?security[_\s-]?and[_\s-]?student[_\s-]?rights|"
    r"data[_\s-]?request[_\s-]?for[_\s-]?university[_\s-]?records|dsp[_\s-]?complaint[_\s-]?rebuttal|"
    r"maximizing[_\s-]?civil[_\s-]?suit[_\s-]?damages[_\s-]?against[_\s-]?qub|"
    r"qub[_\s-]?royal[_\s-]?victoria|dkit[_\s-]?disability|ucl[_\s-]?dbs|"
    r"legal[_\s-]?action[_\s-]?against[_\s-]?abusive[_\s-]?father|sibling[_\s-]?abuse|"
    r"elder[_\s-]?abuse|landlord[_\s-]?eviction|cbd[_\s-]?dispensary[_\s-]?manager|"
    r"cbd[_\s-]?discrimination[_\s-]?lawsuit|crypto[_\s-]?assault|monroes|taafes|fleetops|"
    r"garda[_\s-]?(?:arrest|brutality|corruption|prejudice|data[_\s-]?and[_\s-]?accommodation)|"
    r"medical[_\s-]?malpractice[_\s-]?(?:lawsuit|brain|and[_\s-]?legal|legal[_\s-]?strategy)|"
    r"misdiagnosis[_\s-]?(?:brain|social)|neck[_\s-]?injury|strangulation|"
    r"understate[_\s-]?disability|seeking[_\s-]?assisted[_\s-]?dying|"
    r"navigating[_\s-]?t1d[_\s-]?transition|type[_\s-]?1[_\s-]?diabetes[_\s-]?autonomy|"
    r"tbi[_\s-]?c?[_\s-]?ptsd|trauma[_\s-]?(?:gaslighting|medication|book[_\s-]?chapter)|"
    r"irish[_\s-]?passport[_\s-]?name[_\s-]?rights|grounding[_\s-]?flight[_\s-]?risk|"
    r"legal[_\s-]?defense[_\s-]?against[_\s-]?false|legal[_\s-]?action[_\s-]?against[_\s-]?court|"
    r"legal[_\s-]?avenues[_\s-]?for[_\s-]?music|perjury|private[_\s-]?case[_\s-]?evidence|"
    r"student[_\s-]?health[_\s-]?unit|olanzapine|stepbrother|whistlingmilk"
    r")",
    re.IGNORECASE,
)

# Explicit allowlist of general, non-personal thematic prefixes in leabharlann/gemini_deep_research
PUBLIC_THEMATIC_DEEP_RESEARCH_PREFIXES: tuple[str, ...] = (
    "bridging_divides_through_shared_culture",
    "british_isles_cianfhoghlaim",
    "celtic_language_digital_revitalization_strategy",
    "celtic_language_learning_for_gaeilgeoir",
    "celtic_naming_and_language_parallels",
    "cultural_unity_for_british_isles",
    "digital_resources_for_celtic_languages",
    "stv_election_modeling_centrist_victory_path",
    "regulating_big_tech_in_british_isles",
    "uk_ireland_social_media_regulation_child_safety",
    "uk_political_networks_and_accountability_analysis",
    "uk_opposition_messaging_and_disinformation_research",
    "reclaiming_irish_monetary_sovereignty",
    "dual_citizenship_and_cta_protections",
    "comprehensive_jurisprudential_analysis_of_dual_irish_british_citizenship",
    "irish_language_copyright_and_education",
    "irish_high_court_echr_medical_cannabis",
    "sodium_valproate_lawsuits_and_inquiries",
    "sodium_valproate_legalities_and_risks",
    "ai_for_exam_paper_analysis",
    "irish_study_aid_market_research",
    "apple_education_and_ai_goals",
    "ai_company_analysis_financial_technical_corporate",
    "roo_code_indexing_for_project_optimization",
    "licensing_and_government_opportunities",
    "uk_vs_ireland_surrogacy_and_ivf",
    "russia_us_cyber_influence_comparison",
    "us_tech_infiltration_and_uk_ireland_defense",
)

_EMAIL_FILENAME_RE = re.compile(
    r"(?:^outlook\.pdf$|^gmail\b|^re[-:\s]|^fwd[-:\s]|^fw[-:\s]|"
    r"automatic[\s_-]+reply|psa[\s_-]+email|forwarded[\s_-]+for[\s_-]+imap|"
    r"case[\s_-]+number[\s_-]+omb-|\.mbox$|\.eml$)",
    re.IGNORECASE,
)

_VISUAL_AV_EXTS = frozenset({".heic", ".heif", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".mov", ".mp4", ".opus", ".m4a", ".wav"})
_OFFICE_PDF_EXTS = frozenset({".pdf", ".docx", ".doc", ".odt", ".pages", ".pptx", ".xlsx", ".txt", ".md"})


@dataclass
class SourceArtifactEnvelope:
    """Domain-agnostic normalized artifact record emitted by Layer-1 modality extractors."""

    artifact_id: str
    sha256: str
    source_path: str
    file_name: str
    source_origin: str  # leabharlann_corpus | gdrive_gdoc_export | dlithe_vault | chosaint_vault | mbox_export
    modality: ArtifactModality
    clearance_zone: ClearanceZone
    clearance_reason: str
    domains: list[ContextDomain] = field(default_factory=list)
    jurisdictions: list[str] = field(default_factory=list)
    title: str = ""
    created_or_event_date: str | None = None
    markdown_text: str = ""
    citation_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["modality"] = self.modality.value
        d["clearance_zone"] = self.clearance_zone.value
        d["domains"] = [x.value for x in self.domains]
        return d


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_modality(path: Path, *, text_sample: str = "") -> ArtifactModality:
    """Classify a file by source modality independent of domain."""
    norm = path.as_posix().lower()
    ext = path.suffix.lower()
    name = path.name

    if ext in {".mbox", ".eml"}:
        return ArtifactModality.EMAIL_CORRESPONDENCE
    if ext in _VISUAL_AV_EXTS:
        return ArtifactModality.VISUAL_AV_EXHIBIT
    if (
        ("gemini_deep_research" in norm or "gdrive_exports" in norm or "/deep_research/" in norm)
        and ext in {".pdf", ".docx", ".md"}
    ):
        return ArtifactModality.DEEP_RESEARCH_REPORT
    if ext == ".pdf" and _EMAIL_FILENAME_RE.search(name):
        return ArtifactModality.EMAIL_CORRESPONDENCE
    if ext == ".pdf" and text_sample:
        head = text_sample[:1500]
        if (
            re.search(r"(?m)^From:\s+.+@.+", head)
            and re.search(r"(?m)^(?:Sent|Date):\s+", head)
            and re.search(r"(?m)^(?:To|Subject):\s+", head)
        ):
            return ArtifactModality.EMAIL_CORRESPONDENCE
    if ext in _OFFICE_PDF_EXTS:
        return ArtifactModality.PDF_OFFICE_DOCUMENT
    return ArtifactModality.PDF_OFFICE_DOCUMENT


def infer_context_domains(path: Path, title: str = "", text_sample: str = "") -> list[ContextDomain]:
    """Infer one or more cross-vertical context domains."""
    blob = f"{path.as_posix()} {title} {text_sample[:2000]}".lower()
    found: list[ContextDomain] = []
    if any(k in blob for k in ("/culture/", "celtic", "gaeilge", "tuatha", "gaelic", "brehon", "lineage", "heraldic", "aileach")):
        found.append(ContextDomain.TUATHA_CULTURE)
    if any(k in blob for k in ("/politics/", "election", "stv", "stormont", "dail", "dáil", "parliament", "reform uk", "sinn fein", "sinn féin", "unionist", "alliance", "minister")):
        found.append(ContextDomain.POLITICS_GOVERNANCE)
    if any(k in blob for k in ("/law/", "statute", "equal status", "ombudsman", "nipso", "wrc", "echr", "high court", "malpractice", "tribunal", "legal", "gdpr", "qa611", "dean of students", "dlithe_vault")):
        found.append(ContextDomain.LEGAL_STATUTORY)
    if any(k in blob for k in ("/medical/", "disability", "cptsd", "ptsd", "tbi", "diabetes", "t1d", "valproate", "seizure", "hse", "nhs", "pip", "neurogenesis", "iatrogenic", "clinical")):
        found.append(ContextDomain.MEDICINE_DISABILITY)
    if any(k in blob for k in ("education", "leaving cert", "ncca", "ccea", "exam", "school_of_education", "teaching council", "pme", "mgo", "curriculum", "study_aid")):
        found.append(ContextDomain.EDUCATION_PEDAGOGY)
    if any(k in blob for k in ("road_safety", "psni", "garda", "license plate", "fog light", "bangor road", "chosaint_vault")):
        found.append(ContextDomain.ROAD_CIVIC_SAFETY)
    return found or [ContextDomain.LEGAL_STATUTORY]


def classify_clearance_and_domains(
    path: Path,
    *,
    title: str = "",
    text_sample: str = "",
) -> tuple[ClearanceZone, str, list[ContextDomain]]:
    """Fail-closed Two-Zone clearance classifier.

    Returns `(clearance_zone, clearance_reason, context_domains)`.
    """
    norm = f"/{path.as_posix().lstrip('/').lower()}/"
    domains = infer_context_domains(path, title=title, text_sample=text_sample)

    for seg in PRIVATE_VAULT_PATH_SEGMENTS:
        if seg in norm:
            return (
                ClearanceZone.PRIVATE_VAULT,
                f"vault_path_segment:{seg.strip('/')}",
                domains,
            )

    stem_norm = re.sub(r"[^a-z0-9]+", "_", path.stem.lower()).strip("_")
    title_blob = f"{path.name} {title}"
    if PRIVATE_PERSONAL_MARKERS_RE.search(title_blob):
        return (
            ClearanceZone.PRIVATE_VAULT,
            "personal_case_or_pii_marker_in_title",
            domains,
        )

    # Check explicit public allowlist for read-only leabharlann/gemini_deep_research
    if "/leabharlann/gemini_deep_research/" in norm:
        for prefix in PUBLIC_THEMATIC_DEEP_RESEARCH_PREFIXES:
            if stem_norm.startswith(prefix):
                # Double-check body sample for personal case IDs before granting PUBLIC
                if text_sample and re.search(r"\b(?:OMB-\d{5,}|INT:202\d:\d+|11476078)\b", text_sample):
                    return (
                        ClearanceZone.PRIVATE_VAULT,
                        "personal_case_id_detected_in_body",
                        domains,
                    )
                return (
                    ClearanceZone.PUBLIC,
                    f"public_thematic_allowlist:{prefix}",
                    domains,
                )

    return (
        ClearanceZone.PRIVATE_VAULT,
        "fail_closed_default_unlisted",
        domains,
    )


__all__ = [
    "PRIVATE_PERSONAL_MARKERS_RE",
    "PRIVATE_VAULT_PATH_SEGMENTS",
    "PUBLIC_THEMATIC_DEEP_RESEARCH_PREFIXES",
    "ArtifactModality",
    "ClearanceZone",
    "ContextDomain",
    "SourceArtifactEnvelope",
    "classify_clearance_and_domains",
    "compute_sha256",
    "detect_modality",
    "infer_context_domains",
]
