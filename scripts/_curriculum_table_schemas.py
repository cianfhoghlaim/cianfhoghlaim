"""Canonical TypedDict table schemas, primary keys, and table names for
`scripts/curriculum_hydrate.py` and `stedding/lakehouse/tuatha_workbench.duckdb`.
"""
from __future__ import annotations

from typing import Literal, TypedDict

GeographyLevel = Literal["higher", "ordinary", "foundation"]
Language = Literal["en", "ga", "cy", "gd", "gv", "kw", "uls", "sco", "nrf-je", "nrf-gg"]


class GeographyTopicRow(TypedDict):
    topic_id: str
    subject_slug: Literal["geography"]
    level: GeographyLevel
    language: str
    title: str
    topic_phrase: str
    learning_outcomes: list[str]
    source_pdf: str
    source_pdf_sha256: str
    source_page: int
    source_url: str
    verbatim_quote: str
    extracted_at: str
    stub: bool


class GaeilgePoemRow(TypedDict):
    poem_id: str
    poet: str
    title_ga: str
    title_en: str
    collection: str
    year: int | None
    prescribed_period: str
    theme_or_issue: str
    source_pdf: str
    source_pdf_sha256: str
    source_page: int
    source_url: str
    provenance_pdf: str | None
    extracted_at: str
    stub: bool


class EnglishPoetRow(TypedDict):
    poet_id: str
    poet_name: str
    work_title: str
    prescribed_period: str
    theme_or_issue: str
    cultural_context: str
    literary_genre: str
    general_vision: str
    source_pdf: str
    source_pdf_sha256: str
    source_page: int
    source_url: str
    extracted_at: str
    stub: bool


class EducationPolicyRow(TypedDict):
    policy_id: str
    policy_name: str
    policy_slug: str
    publish_year: int | None
    summary: str
    key_clauses: list[str]
    source_pdf: str
    source_pdf_sha256: str
    source_page: int
    source_url: str
    extracted_at: str
    stub: bool


class OfficialSyllabusDocumentRow(TypedDict):
    doc_id: str
    source_key: str
    source_name: str
    jurisdiction: str
    level: str
    language: str
    subject: str
    pdf_path: str
    file_size_bytes: int | None
    page_count: int | None
    sha256_hash: str
    source_kind: str
    fetched_at: str


class OfficialPdfPageRow(TypedDict):
    page_id: str
    source_key: str
    pdf_path: str
    sha256_hash: str
    page_number: int
    bbox_json: str
    fonts_detected_json: str
    image_count: int
    has_text_layer: bool
    verbatim_excerpt: str
    extracted_at: str


class SchoolSafeguardingPolicyRow(TypedDict):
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
    provenance_sha256: str
    hydrated_at: str


class StemChemistryExperimentRow(TypedDict):
    experiment_id: str
    jurisdiction: str
    awarding_body: str
    qualification_level: str
    experiment_code: str
    title_en: str
    title_celtic: str
    celtic_language: str
    bilingual_question_celtic: str
    bilingual_question_en: str
    apparatus_json: str
    reagents_and_hazards_json: str
    procedure_steps_json: str
    linked_lo_codes_json: str
    diagram_archetype: str
    source_pdf_path: str
    source_pdf_sha256: str
    page_number: int
    verbatim_quote: str
    hydrated_at: str


class StemMathematicsVisualRow(TypedDict):
    visual_id: str
    jurisdiction: str
    awarding_body: str
    qualification_level: str
    strand_or_topic: str
    title_en: str
    title_celtic: str
    celtic_language: str
    bilingual_prompt_celtic: str
    bilingual_prompt_en: str
    formula_booklet_ref: str
    worked_step_rubric_json: str
    visual_spec_json: str
    source_pdf_path: str
    source_pdf_sha256: str
    page_number: int
    verbatim_quote: str
    hydrated_at: str


class StemComputerScienceInfographicRow(TypedDict):
    infographic_id: str
    jurisdiction: str
    awarding_body: str
    qualification_level: str
    strand_or_alt: str
    title_en: str
    title_celtic: str
    celtic_language: str
    pedagogy_principles_json: str
    infographic_archetype: Literal["TaxonomyDataCard", "ArchitectureFlow", "StateMachine"]
    hickman_layout_spec_json: str
    learning_outcomes_json: str
    source_pdf_path: str
    source_pdf_sha256: str
    page_number: int
    verbatim_quote: str
    hydrated_at: str


class MediaPowerDescriptorTableRow(TypedDict):
    descriptor_id: str
    media_key: str
    media_class: str
    work_title: str
    rights_holder: str
    formation_or_stage: str
    progression_index: int
    functional_pattern_summary: str
    visual_grammar_json: str
    palette_json: str
    licence: str
    irish_copyright_basis: str
    derivation_class: str
    shippable: Literal[False]
    shippable_art_path: None
    source_url: str
    hydrated_at: str


class AnamParticleTableRow(TypedDict):
    anam_id: str
    source: str
    source_id: str
    celtic_deity: str
    formation_state: str
    anam_color_hex: str
    anam_motion: str
    description_en: str
    description_ga: str
    vernacular_descriptions_json: str
    bias_mode: str
    licence: str
    irish_copyright_basis: str
    shippable: Literal[False]
    shippable_art_path: None
    hydrated_at: str


class HydrationAuditHistoryRow(TypedDict):
    audit_id: str
    run_id: str
    version_seq: int
    table_name: str
    operation: str
    rows_affected: int
    jurisdiction_filter: str
    subject_filter: str
    source_corpus_db: str
    provenance_digest_sha256: str
    offline_local: bool
    recorded_at: str


TABLE_SCHEMAS: dict[str, type] = {
    "official_syllabus_documents": OfficialSyllabusDocumentRow,
    "official_pdf_pages": OfficialPdfPageRow,
    "school_safeguarding_policies": SchoolSafeguardingPolicyRow,
    "stem_chemistry_experiments": StemChemistryExperimentRow,
    "stem_mathematics_visuals": StemMathematicsVisualRow,
    "stem_computer_science_infographics": StemComputerScienceInfographicRow,
    "media_power_descriptors": MediaPowerDescriptorTableRow,
    "anam_particles_v1": AnamParticleTableRow,
    "hydration_audit_history": HydrationAuditHistoryRow,
    "geography_topics": GeographyTopicRow,
    "gaeilge_poems_higher": GaeilgePoemRow,
    "english_poets_higher": EnglishPoetRow,
    "education_ie_policies": EducationPolicyRow,
}

PRIMARY_KEYS: dict[str, tuple[str, ...]] = {
    "official_syllabus_documents": ("doc_id",),
    "official_pdf_pages": ("page_id",),
    "school_safeguarding_policies": ("policy_id",),
    "stem_chemistry_experiments": ("experiment_id",),
    "stem_mathematics_visuals": ("visual_id",),
    "stem_computer_science_infographics": ("infographic_id",),
    "media_power_descriptors": ("descriptor_id",),
    "anam_particles_v1": ("anam_id",),
    "hydration_audit_history": ("audit_id",),
    "geography_topics": ("source_pdf", "source_page", "source_url"),
    "gaeilge_poems_higher": ("source_pdf", "source_page", "source_url"),
    "english_poets_higher": ("source_pdf", "source_page", "source_url"),
    "education_ie_policies": ("source_pdf", "source_page", "source_url"),
}

CANONICAL_TABLE_NAMES: dict[str, str] = {
    "official_syllabus_documents": "cianfhoghlaim.corpus.official_syllabus_documents",
    "official_pdf_pages": "cianfhoghlaim.corpus.official_pdf_pages",
    "school_safeguarding_policies": "cianfhoghlaim.safeguarding.school_safeguarding_policies",
    "stem_chemistry_experiments": "cianfhoghlaim.stem.chemistry.mandatory_experiments",
    "stem_mathematics_visuals": "cianfhoghlaim.stem.mathematics.visuals",
    "stem_computer_science_infographics": "cianfhoghlaim.stem.computer_science.infographics",
    "media_power_descriptors": "cianfhoghlaim.media.media_power_descriptors",
    "anam_particles_v1": "cianfhoghlaim.media.anam_particles_v1",
    "hydration_audit_history": "cianfhoghlaim.audit.hydration_audit_history",
    "geography_topics": "cianfhoghlaim.lc.geography.topics",
    "gaeilge_poems_higher": "cianfhoghlaim.lc.gaeilge.poems_higher",
    "english_poets_higher": "cianfhoghlaim.lc.english.poets_higher",
    "education_ie_policies": "cianfhoghlaim.education.ie.policies",
}

__all__ = [
    "CANONICAL_TABLE_NAMES",
    "PRIMARY_KEYS",
    "TABLE_SCHEMAS",
    "AnamParticleTableRow",
    "EducationPolicyRow",
    "EnglishPoetRow",
    "GaeilgePoemRow",
    "GeographyLevel",
    "GeographyTopicRow",
    "HydrationAuditHistoryRow",
    "Language",
    "MediaPowerDescriptorTableRow",
    "OfficialPdfPageRow",
    "OfficialSyllabusDocumentRow",
    "SchoolSafeguardingPolicyRow",
    "StemChemistryExperimentRow",
    "StemComputerScienceInfographicRow",
    "StemMathematicsVisualRow",
]
