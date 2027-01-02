"""Transpiled `@structured_extractor` definitions for domain `british_isles`."""
from __future__ import annotations

from typing import Any

from cianfhoghlaim.structured_output import structured_extractor
from schemas_src import types as st

@structured_extractor(
    name="GenerateIrishAsset",
    output_type=st.CelticAssetRecord,
    client='Primary',
    prompt_template='You are generating a FIBO 2D educational diagram asset for the\n    Cianfhoghlaim British Isles MMO. Translate the prompt to Irish\n    (Gaeilge) and culturally adapt it (e.g. use Irish place names\n    where appropriate, use Irish design motifs, preserve the Celtic\n    art style). Generate the asset with bilingual EN + GA metadata.\n\n        prompt: {{ prompt }}\n    subject: {{ subject }}\n    role: {{ role }}',
)
def GenerateIrishAsset(prompt: Any = None, subject: Any = None, role: Any = None) -> st.CelticAssetRecord:
    """Extractor `GenerateIrishAsset` (source: `british_isles/_cross/asset_generation.py`, schema: `CelticAssetRecord`)."""
    return None

@structured_extractor(
    name="GenerateWelshAsset",
    output_type=st.CelticAssetRecord,
    client='Primary',
    prompt_template='You are generating a FIBO 2D educational diagram asset for the\n    Cianfhoghlaim British Isles MMO. Translate the prompt to Welsh\n    (Cymraeg) and culturally adapt it (use Welsh place names where\n    appropriate, use Welsh design motifs). Generate the asset with\n    bilingual EN + CY metadata.\n\n        prompt: {{ prompt }}\n    subject: {{ subject }}\n    role: {{ role }}',
)
def GenerateWelshAsset(prompt: Any = None, subject: Any = None, role: Any = None) -> st.CelticAssetRecord:
    """Extractor `GenerateWelshAsset` (source: `british_isles/_cross/asset_generation.py`, schema: `CelticAssetRecord`)."""
    return None

@structured_extractor(
    name="GenerateScottishGaelicAsset",
    output_type=st.CelticAssetRecord,
    client='Primary',
    prompt_template='You are generating a FIBO 2D educational diagram asset for the\n    Cianfhoghlaim British Isles MMO. Translate the prompt to Scottish\n    Gaelic (Gàidhlig) and culturally adapt it. Generate the asset with\n    bilingual EN + GD metadata.\n\n        prompt: {{ prompt }}\n    subject: {{ subject }}\n    role: {{ role }}',
)
def GenerateScottishGaelicAsset(prompt: Any = None, subject: Any = None, role: Any = None) -> st.CelticAssetRecord:
    """Extractor `GenerateScottishGaelicAsset` (source: `british_isles/_cross/asset_generation.py`, schema: `CelticAssetRecord`)."""
    return None

@structured_extractor(
    name="GenerateManxAsset",
    output_type=st.CelticAssetRecord,
    client='Primary',
    prompt_template='You are generating a FIBO 2D educational diagram asset for the\n    Cianfhoghlaim British Isles MMO. Translate the prompt to Manx\n    (Gaelg) and culturally adapt it. Generate the asset with bilingual\n    EN + GV metadata.\n\n        prompt: {{ prompt }}\n    subject: {{ subject }}\n    role: {{ role }}',
)
def GenerateManxAsset(prompt: Any = None, subject: Any = None, role: Any = None) -> st.CelticAssetRecord:
    """Extractor `GenerateManxAsset` (source: `british_isles/_cross/asset_generation.py`, schema: `CelticAssetRecord`)."""
    return None

@structured_extractor(
    name="GenerateCornishAsset",
    output_type=st.CelticAssetRecord,
    client='Primary',
    prompt_template='You are generating a FIBO 2D educational diagram asset for the\n    Cianfhoghlaim British Isles MMO. Translate the prompt to Cornish\n    (Kernewek) and culturally adapt it. Generate the asset with\n    bilingual EN + KW metadata.\n\n        prompt: {{ prompt }}\n    subject: {{ subject }}\n    role: {{ role }}',
)
def GenerateCornishAsset(prompt: Any = None, subject: Any = None, role: Any = None) -> st.CelticAssetRecord:
    """Extractor `GenerateCornishAsset` (source: `british_isles/_cross/asset_generation.py`, schema: `CelticAssetRecord`)."""
    return None

@structured_extractor(
    name="GenerateBretonAsset",
    output_type=st.CelticAssetRecord,
    client='Primary',
    prompt_template='You are generating a FIBO 2D educational diagram asset for the\n    Cianfhoghlaim British Isles MMO. Translate the prompt to Breton\n    (Brezhoneg) and culturally adapt it. Generate the asset with\n    bilingual EN + BR metadata.\n\n        prompt: {{ prompt }}\n    subject: {{ subject }}\n    role: {{ role }}',
)
def GenerateBretonAsset(prompt: Any = None, subject: Any = None, role: Any = None) -> st.CelticAssetRecord:
    """Extractor `GenerateBretonAsset` (source: `british_isles/_cross/asset_generation.py`, schema: `CelticAssetRecord`)."""
    return None

@structured_extractor(
    name="QueryRegistryByJurisdiction",
    output_type=list[st.SubjectRegistryRow],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ jurisdiction }}',
)
def QueryRegistryByJurisdiction(jurisdiction: Any = None) -> list[st.SubjectRegistryRow]:
    """Extractor `QueryRegistryByJurisdiction` (source: `british_isles/_cross/biep_subject.py`, schema: `SubjectRegistryRow[]`)."""
    return None

@structured_extractor(
    name="QueryRegistryByConcept",
    output_type=list[st.SubjectRegistryRow],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ concept }}',
)
def QueryRegistryByConcept(concept: Any = None) -> list[st.SubjectRegistryRow]:
    """Extractor `QueryRegistryByConcept` (source: `british_isles/_cross/biep_subject.py`, schema: `SubjectRegistryRow[]`)."""
    return None

@structured_extractor(
    name="ExtractCurriculumSpec",
    output_type=st.CurriculumSpecIsles,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ document }}',
)
def ExtractCurriculumSpec(document: Any = None) -> st.CurriculumSpecIsles:
    """Extractor `ExtractCurriculumSpec` (source: `british_isles/_cross/isles_education.py`, schema: `CurriculumSpecIsles`)."""
    return None

@structured_extractor(
    name="ExtractExamPaper",
    output_type=st.ExamPaperIsles,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ document }}',
)
def ExtractExamPaper(document: Any = None) -> st.ExamPaperIsles:
    """Extractor `ExtractExamPaper` (source: `british_isles/_cross/isles_education.py`, schema: `ExamPaperIsles`)."""
    return None

@structured_extractor(
    name="ExtractTerminology",
    output_type=list[st.TermEntry],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ document }}',
)
def ExtractTerminology(document: Any = None) -> list[st.TermEntry]:
    """Extractor `ExtractTerminology` (source: `british_isles/_cross/isles_education.py`, schema: `TermEntry[]`)."""
    return None

@structured_extractor(
    name="ExtractTeachingResource",
    output_type=st.TeachingResource,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ document }}',
)
def ExtractTeachingResource(document: Any = None) -> st.TeachingResource:
    """Extractor `ExtractTeachingResource` (source: `british_isles/_cross/isles_education.py`, schema: `TeachingResource`)."""
    return None

@structured_extractor(
    name="DetectDocumentType",
    output_type=st.DocumentTypeIsles,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ document }}',
)
def DetectDocumentType(document: Any = None) -> st.DocumentTypeIsles:
    """Extractor `DetectDocumentType` (source: `british_isles/_cross/isles_education.py`, schema: `DocumentTypeIsles`)."""
    return None

@structured_extractor(
    name="DetectLanguages",
    output_type=list[st.CelticLanguage],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def DetectLanguages(text: Any = None) -> list[st.CelticLanguage]:
    """Extractor `DetectLanguages` (source: `british_isles/_cross/isles_education.py`, schema: `CelticLanguage[]`)."""
    return None

@structured_extractor(
    name="ExtractCrossNationSpec",
    output_type=st.CrossNationCurriculumSpec,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    document: {{ document }}\nnation: {{ nation }}\nlevel: {{ level }}',
)
def ExtractCrossNationSpec(document: Any = None, nation: Any = None, level: Any = None) -> st.CrossNationCurriculumSpec:
    """Extractor `ExtractCrossNationSpec` (source: `british_isles/_cross/multi_nation_curriculum.py`, schema: `CrossNationCurriculumSpec`)."""
    return None

@structured_extractor(
    name="AlignOutcomes",
    output_type=list[st.OutcomeAlignment],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    source_outcomes: {{ source_outcomes }}\ntarget_outcomes: {{ target_outcomes }}',
)
def AlignOutcomes(source_outcomes: Any = None, target_outcomes: Any = None) -> list[st.OutcomeAlignment]:
    """Extractor `AlignOutcomes` (source: `british_isles/_cross/multi_nation_curriculum.py`, schema: `OutcomeAlignment[]`)."""
    return None

@structured_extractor(
    name="CompareCurricula",
    output_type=st.CrossNationComparison,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    specs: {{ specs }}\nsubject: {{ subject }}',
)
def CompareCurricula(specs: Any = None, subject: Any = None) -> st.CrossNationComparison:
    """Extractor `CompareCurricula` (source: `british_isles/_cross/multi_nation_curriculum.py`, schema: `CrossNationComparison`)."""
    return None

@structured_extractor(
    name="IdentifyResourceSharing",
    output_type=list[st.ResourceSharingRecommendation],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    source_spec: {{ source_spec }}\ntarget_specs: {{ target_specs }}',
)
def IdentifyResourceSharing(source_spec: Any = None, target_specs: Any = None) -> list[st.ResourceSharingRecommendation]:
    """Extractor `IdentifyResourceSharing` (source: `british_isles/_cross/multi_nation_curriculum.py`, schema: `ResourceSharingRecommendation[]`)."""
    return None

@structured_extractor(
    name="MapLevelEquivalence",
    output_type=list[st.NationEducationLevel],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ level }}',
)
def MapLevelEquivalence(level: Any = None) -> list[st.NationEducationLevel]:
    """Extractor `MapLevelEquivalence` (source: `british_isles/_cross/multi_nation_curriculum.py`, schema: `NationEducationLevel[]`)."""
    return None

@structured_extractor(
    name="TranslateEducationalContent",
    output_type=st.TranslationResult,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ request }}',
)
def TranslateEducationalContent(request: Any = None) -> st.TranslationResult:
    """Extractor `TranslateEducationalContent` (source: `british_isles/_cross/multi_nation_curriculum.py`, schema: `TranslationResult`)."""
    return None

@structured_extractor(
    name="ExtractUkraineEducationDocument",
    output_type=st.UkraineEducationDocument,
    client='Primary',
    prompt_template='You are an expert bilingual educational linguist. Extract the Ukrainian education document,\n    cross-referencing national curriculum specifications and qualification standards.\n\n    Country code: {{ country_code }}\n    Language: {{ language }}\n\n    Text:\n    {{ text }}',
)
def ExtractUkraineEducationDocument(country_code: Any = None, language: Any = None, text: Any = None) -> st.UkraineEducationDocument:
    """Extractor `ExtractUkraineEducationDocument` (source: `british_isles/_cross/ukraine_sec570_aqa_parity.py`, schema: `UkraineEducationDocument`)."""
    return None

@structured_extractor(
    name="ExtractCrossNationalUkrainianAssessment",
    output_type=st.CrossNationalUkrainianAssessment,
    client='Primary',
    prompt_template='You are an expert cross-national qualifications evaluator for European languages.\n    Extract the qualification specification, CEFR alignment, assessment skills breakdown,\n    and reciprocal equivalents between Ireland SEC Subject 570 and UK GCSE Ukrainian.\n\n    Curriculum System: {{ system }}\n\n    Document Text:\n    {{ text }}',
)
def ExtractCrossNationalUkrainianAssessment(text: Any = None, system: Any = None) -> st.CrossNationalUkrainianAssessment:
    """Extractor `ExtractCrossNationalUkrainianAssessment` (source: `british_isles/_cross/ukraine_sec570_aqa_parity.py`, schema: `CrossNationalUkrainianAssessment`)."""
    return None

@structured_extractor(
    name="ExtractLC6Syllabus",
    output_type=st.LCSyllabus,
    client='ExtractEn',
    prompt_template='You are extracting the official NCCA Leaving Certificate syllabus for the\n    subject {{ subject }} from the document text below (language: {{ language }}).\n\n    Extract:\n    - subject: the LC6Subject enum value matching {{ subject }}\n      (mathematics -> MATHEMATICS, chemistry -> CHEMISTRY,\n      geography -> GEOGRAPHY, gaeilge -> GAEILGE, english -> ENGLISH,\n      computer_science -> COMPUTER_SCIENCE).\n    - language: EN if {{ language }} is "en", GA if {{ language }} is "ga".\n    - source_pdf: the PDF filename if it appears in the text; otherwise "".\n    - source_pages: the PDF page count if stated in the text; otherwise null.\n    - level: the NCCA stage if stated (LC_FL / LC_OL / LC_HL / JC); otherwise null.\n    - topic_count: the total number of top-level topics / modules / strands\n      in the syllabus, counted from the actual text.\n    - learning_outcome_count: the total number of learning outcomes across\n      all topics, counted from the actual text.\n    - document: the full SyllabusDocument (module_topics with their learning\n      outcomes, cross_curricular themes, assessment_objectives).\n    - extracted_at: the current ISO datetime.\n    - extracted_by: always "lc6_unified_extractor".\n\n    Count carefully from the actual text; do not invent topics or outcomes.\n    Output exactly one complete JSON object. Never use ellipses (...) or\n    comments; list every module_topic in full with all of its\n    learning_outcomes, however long the list is.\n    document.stage MUST be one of JC / LC_OL / LC_HL / LC_FDN, never null —\n    for a combined Ordinary+Higher syllabus document use LC_HL.\n    document.source_pages: the page count if stated in the text, else null.\n\n    Document text (subject: {{ subject }}, language: {{ language }}):\n\n    {{ text }}',
)
def ExtractLC6Syllabus(subject: Any = None, text: Any = None, language: Any = None) -> st.LCSyllabus:
    """Extractor `ExtractLC6Syllabus` (source: `british_isles/_cross/unified_extraction.py`, schema: `LCSyllabus`)."""
    return None

@structured_extractor(
    name="ExtractMathSyllabus",
    output_type=st.LCSyllabus,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractMathSyllabus(text: Any = None, language: Any = None) -> st.LCSyllabus:
    """Extractor `ExtractMathSyllabus` (source: `british_isles/_cross/unified_extraction.py`, schema: `LCSyllabus`)."""
    return None

@structured_extractor(
    name="ExtractChemSyllabus",
    output_type=st.LCSyllabus,
    client='ExtractEn',
    prompt_template='You are extracting the official NCCA Leaving Certificate CHEMISTRY\n    syllabus from the document text below (language: {{ language }}).\n\n    Extract:\n    - subject: CHEMISTRY (pinned).\n    - language: EN if {{ language }} is "en", GA if {{ language }} is "ga".\n    - source_pdf: the PDF filename if it appears in the text; otherwise "".\n    - source_pages: the PDF page count if stated in the text; otherwise null.\n    - level: the NCCA stage if stated (LC_OL / LC_HL); otherwise null.\n    - topic_count: the total number of top-level topics / modules / strands\n      in the syllabus, counted from the actual text.\n    - learning_outcome_count: the total number of learning outcomes across\n      all topics, counted from the actual text.\n    - document: the full SyllabusDocument (module_topics with their learning\n      outcomes, cross_curricular themes, assessment_objectives).\n    - extracted_at: the current ISO datetime.\n    - extracted_by: always "lc6_unified_extractor".\n\n    Count carefully from the actual text; do not invent topics or outcomes.\n    Output exactly one complete JSON object. Never use ellipses (...) or\n    comments; list every module_topic in full with all of its\n    learning_outcomes, however long the list is.\n    document.stage MUST be one of JC / LC_OL / LC_HL / LC_FDN, never null —\n    for the combined Ordinary+Higher chemistry syllabus use LC_HL.\n    document.source_pages: the page count if stated in the text, else null.\n\n    Document text (subject: chemistry, language: {{ language }}):\n\n    {{ text }}',
)
def ExtractChemSyllabus(text: Any = None, language: Any = None) -> st.LCSyllabus:
    """Extractor `ExtractChemSyllabus` (source: `british_isles/_cross/unified_extraction.py`, schema: `LCSyllabus`)."""
    return None

@structured_extractor(
    name="ExtractGeogSyllabus",
    output_type=st.LCSyllabus,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractGeogSyllabus(text: Any = None, language: Any = None) -> st.LCSyllabus:
    """Extractor `ExtractGeogSyllabus` (source: `british_isles/_cross/unified_extraction.py`, schema: `LCSyllabus`)."""
    return None

@structured_extractor(
    name="ExtractGaelSyllabus",
    output_type=st.LCSyllabus,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractGaelSyllabus(text: Any = None, language: Any = None) -> st.LCSyllabus:
    """Extractor `ExtractGaelSyllabus` (source: `british_isles/_cross/unified_extraction.py`, schema: `LCSyllabus`)."""
    return None

@structured_extractor(
    name="ExtractEnglSyllabus",
    output_type=st.LCSyllabus,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractEnglSyllabus(text: Any = None, language: Any = None) -> st.LCSyllabus:
    """Extractor `ExtractEnglSyllabus` (source: `british_isles/_cross/unified_extraction.py`, schema: `LCSyllabus`)."""
    return None

@structured_extractor(
    name="ExtractCompSyllabus",
    output_type=st.LCSyllabus,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractCompSyllabus(text: Any = None, language: Any = None) -> st.LCSyllabus:
    """Extractor `ExtractCompSyllabus` (source: `british_isles/_cross/unified_extraction.py`, schema: `LCSyllabus`)."""
    return None

@structured_extractor(
    name="ExtractWelshSubjectSpec",
    output_type=st.VernacularSubjectSpec,
    client='Primary',
    prompt_template='Extract the Welsh-medium (Cymraeg) subject specification from the PDF text. The source is the official WJEC/CBAC document at {{ source_url }}. Return the canonical VernacularSubjectSpec with display_name in Welsh + display_name_en + display_name_ga.     pdf_text: {{ pdf_text }}\n    subject_slug: {{ subject_slug }}\n    stage: {{ stage }}',
)
def ExtractWelshSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.VernacularSubjectSpec:
    """Extractor `ExtractWelshSubjectSpec` (source: `british_isles/_cross/vernacular_languages.py`, schema: `VernacularSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractScottishGaelicSubjectSpec",
    output_type=st.VernacularSubjectSpec,
    client='Primary',
    prompt_template='Extract the Scottish Gaelic (Gàidhlig) CfE subject specification from the PDF text. The source is the official SQA document at {{ source_url }}. Return the canonical VernacularSubjectSpec with display_name in Scottish Gaelic + display_name_en + display_name_ga.     pdf_text: {{ pdf_text }}\n    subject_slug: {{ subject_slug }}\n    stage: {{ stage }}',
)
def ExtractScottishGaelicSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.VernacularSubjectSpec:
    """Extractor `ExtractScottishGaelicSubjectSpec` (source: `british_isles/_cross/vernacular_languages.py`, schema: `VernacularSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractBretonSubjectSpec",
    output_type=st.VernacularSubjectSpec,
    client='Primary',
    prompt_template='Extract the Breton (Brezhoneg) subject specification from the PDF text. Return the canonical VernacularSubjectSpec with display_name in Breton + display_name_en + display_name_ga.     pdf_text: {{ pdf_text }}\n    subject_slug: {{ subject_slug }}\n    stage: {{ stage }}\n    source_url: {{ source_url }}',
)
def ExtractBretonSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.VernacularSubjectSpec:
    """Extractor `ExtractBretonSubjectSpec` (source: `british_isles/_cross/vernacular_languages.py`, schema: `VernacularSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractCornishSubjectSpec",
    output_type=st.VernacularSubjectSpec,
    client='Primary',
    prompt_template='Extract the Cornish (Kernewek) subject specification from the PDF text. Return the canonical VernacularSubjectSpec with display_name in Cornish + display_name_en + display_name_ga.     pdf_text: {{ pdf_text }}\n    subject_slug: {{ subject_slug }}\n    stage: {{ stage }}\n    source_url: {{ source_url }}',
)
def ExtractCornishSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.VernacularSubjectSpec:
    """Extractor `ExtractCornishSubjectSpec` (source: `british_isles/_cross/vernacular_languages.py`, schema: `VernacularSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractManxSubjectSpec",
    output_type=st.VernacularSubjectSpec,
    client='Primary',
    prompt_template='Extract the Manx (Gaelg) subject specification from the PDF text. The source is the official Isle of Man Government document at {{ source_url }}. Return the canonical VernacularSubjectSpec with display_name in Manx + display_name_en + display_name_ga.     pdf_text: {{ pdf_text }}\n    subject_slug: {{ subject_slug }}\n    stage: {{ stage }}',
)
def ExtractManxSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.VernacularSubjectSpec:
    """Extractor `ExtractManxSubjectSpec` (source: `british_isles/_cross/vernacular_languages.py`, schema: `VernacularSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractJerseyFrenchSubjectSpec",
    output_type=st.VernacularSubjectSpec,
    client='Primary',
    prompt_template='Extract the Jersey French (Jèrriais) subject specification from the PDF text. The source is the official States of Jersey document at {{ source_url }}. Return the canonical VernacularSubjectSpec with display_name in Jèrriais + display_name_en + display_name_ga.     pdf_text: {{ pdf_text }}\n    subject_slug: {{ subject_slug }}\n    stage: {{ stage }}',
)
def ExtractJerseyFrenchSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.VernacularSubjectSpec:
    """Extractor `ExtractJerseyFrenchSubjectSpec` (source: `british_isles/_cross/vernacular_languages.py`, schema: `VernacularSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractGuernseyFrenchSubjectSpec",
    output_type=st.VernacularSubjectSpec,
    client='Primary',
    prompt_template='Extract the Guernsey French (Guernésiais) subject specification from the PDF text. The source is the official States of Guernsey document at {{ source_url }}. Return the canonical VernacularSubjectSpec with display_name in Guernésiais + display_name_en + display_name_ga.     pdf_text: {{ pdf_text }}\n    subject_slug: {{ subject_slug }}\n    stage: {{ stage }}',
)
def ExtractGuernseyFrenchSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.VernacularSubjectSpec:
    """Extractor `ExtractGuernseyFrenchSubjectSpec` (source: `british_isles/_cross/vernacular_languages.py`, schema: `VernacularSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractUlsterScotsSubjectSpec",
    output_type=st.VernacularSubjectSpec,
    client='Primary',
    prompt_template='Extract the Ulster Scots subject specification from the PDF text. The source is the official DENI (NI) document at {{ source_url }}. Return the canonical VernacularSubjectSpec with display_name in Ulster Scots + display_name_en + display_name_ga.     pdf_text: {{ pdf_text }}\n    subject_slug: {{ subject_slug }}\n    stage: {{ stage }}',
)
def ExtractUlsterScotsSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.VernacularSubjectSpec:
    """Extractor `ExtractUlsterScotsSubjectSpec` (source: `british_isles/_cross/vernacular_languages.py`, schema: `VernacularSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractALevelCurriculumSyllabus",
    output_type=st.ALevelSyllabusSpec,
    client='LitellmClient',
    prompt_template='You are an expert at reading official awarding-body A-Level specification\n    documents (AQA / OCR / Edexcel) and extracting their structure with complete\n    fidelity — every fact below MUST be grounded in the PDF text given; never\n    invent a unit, learning objective, or AO code that is not actually present.\n\n    Subject: {{ subject }}\n    Board: {{ board }}\n\n    Extract:\n    - specification_code (e.g. \'AQA-7402\' for A-Level Mathematics)\n    - title, version, first_teaching_year, last_certification_year\n    - total_marks, component_papers\n    - assessment_objectives: array of {ao_id, title, description, weighting_pct}\n    - module_topics: every distinct module/unit/strand\n    - total_learning_outcomes\n    - prescribed_texts (for English Literature + History of Art)\n    - formulas (for Mathematics, Physics, Economics)\n\n    Subject-specific guidance:\n    {% if subject == ALevelSubjectSlug.MATHEMATICS %}\n    - Topics span Pure Mathematics, Mechanics, Statistics\n    - AQA 7402 (3 papers); OCR A Level Mathematics A H240 / B H230; Edexcel 9MA0\n    - Capture all formula references in the `formulas` array\n    {% elif subject == ALevelSubjectSlug.FURTHER_MATHEMATICS %}\n    - Topics: Complex Numbers, Matrices, Polar Coordinates, Hyperbolic Functions, Differential Equations\n    - AQA 7367; OCR H245; Edexcel 9FM0\n    {% elif subject == ALevelSubjectSlug.CHEMISTRY %}\n    - Topics span Physical Chemistry, Inorganic Chemistry, Organic Chemistry\n    - AQA 7405; OCR H432; Edexcel 9CH0\n    - Include 12 mandatory practicals (NCCA analog)\n    {% elif subject == ALevelSubjectSlug.PHYSICS %}\n    - Topics span Mechanics, Waves, Electricity, Thermal Physics, Nuclear Physics\n    - AQA 7408; OCR H556; Edexcel 9PH0\n    - Capture all formula references; include SI units + significant figures\n    {% elif subject == ALevelSubjectSlug.BIOLOGY %}\n    - Topics span Biological Molecules, Cells, Organisms, Genetics, Ecology\n    - AQA 7402; OCR H420; Edexcel 9BI0\n    - Note the 12 mandatory practicals\n    {% elif subject == ALevelSubjectSlug.PSYCHOLOGY %}\n    - Topics span Social Influence, Memory, Attachment, Psychopathology\n    - AQA 7182; OCR H180/H580; Edexcel 9PS0\n    - Note the Research Methods strand\n    {% elif subject == ALevelSubjectSlug.HISTORY %}\n    - Topics span Breadth + Depth studies (3 papers typically)\n    - AQA 7042; OCR H105/H505; Edexcel 9HI0\n    - Note the NEA (Non-Examined Assessment) component\n    {% elif subject == ALevelSubjectSlug.GEOGRAPHY %}\n    - Topics span Physical Geography, Human Geography, Fieldwork (NEA)\n    - AQA 7037; OCR H481; Edexcel 9GE0\n    - Note the 4-day fieldwork requirement\n    {% elif subject == ALevelSubjectSlug.ECONOMICS %}\n    - Topics span Markets + Market Failure, Macroeconomic Performance\n    - AQA 7126/7145; OCR H460; Edexcel 9EC0\n    - Capture formulas (elasticity, AD/AS) in `formulas`\n    {% elif subject == ALevelSubjectSlug.BUSINESS %}\n    - 3 papers: Paper 1 (Marketing + People), Paper 2 (Managing business activities), Paper 3 (Business decisions + strategy)\n    - 4 NEA components: research, pre-release, decision-making report\n    - AQA 7132; OCR H431; Edexcel 9BS0\n    {% elif subject == ALevelSubjectSlug.ENGLISH_LITERATURE %}\n    - Capture the prescribed texts (poetry, prose, drama) under `prescribed_texts`\n    - AQA 7712; OCR H472; Edexcel 9ET0\n    {% elif subject == ALevelSubjectSlug.ENGLISH_LANGUAGE %}\n    - Topics span Language + the Individual, Language Varieties\n    - AQA 7702; OCR H470; Edexcel 9EN0\n    - Note the NEA (original writing + language investigation)\n    {% elif subject == ALevelSubjectSlug.HISTORY_OF_ART %}\n    - 2 papers: Paper 1 (Visual analysis + themes), Paper 2 (Personal investigation + NEA)\n    - AQA 7203; OCR H401; Edexcel 9HA0\n    - Capture the 7 themes (e.g. Identity, Politics, Nature)\n    {% elif subject == ALevelSubjectSlug.POLITICS %}\n    - 3 papers: Paper 1 (UK politics + core political ideas), Paper 2 (UK government + non-core ideas), Paper 3 (Comparative politics)\n    - AQA 7152; OCR H485; Edexcel 9PL0\n    - Capture the 5 core political ideas (conservatism, liberalism, socialism, etc.)\n    {% elif subject == ALevelSubjectSlug.SOCIOLOGY %}\n    - Topics span Families + Households, Education, Crime + Deviance, Beliefs in Society\n    - AQA 7192; OCR H180/H580; Edexcel 9S01\n    {% endif %}\n\n    \n\n    SYLLABUS TEXT:\n    {{ pdf_text }}',
)
def ExtractALevelCurriculumSyllabus(pdf_text: Any = None, subject: Any = None, board: Any = None) -> st.ALevelSyllabusSpec:
    """Extractor `ExtractALevelCurriculumSyllabus` (source: `british_isles/_shared/alevel_extraction_template.py`, schema: `ALevelSyllabusSpec`)."""
    return None

@structured_extractor(
    name="ExtractALevelExamPaperLayout",
    output_type=st.ALevelExamPaper,
    client='LitellmClient',
    prompt_template='Extract the A-Level exam paper layout for `{{ subject }}` at `{{ board }}`.\n\n    Capture:\n    - paper_code (e.g. \'AQA-7402-1\')\n    - year, total_marks, duration_minutes\n    - sections: array of {label, marks, questions: [...]}\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractALevelExamPaperLayout(pdf_text: Any = None, subject: Any = None, board: Any = None, paper_code: Any = None, year: Any = None) -> st.ALevelExamPaper:
    """Extractor `ExtractALevelExamPaperLayout` (source: `british_isles/_shared/alevel_extraction_template.py`, schema: `ALevelExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractALevelMarkingSchemeGuideline",
    output_type=st.ALevelMarkingScheme,
    client='LitellmClient',
    prompt_template='Extract the A-Level marking scheme guideline for `{{ subject }}` at `{{ board }}`.\n\n    Capture:\n    - grade_descriptors: array of {band, percentage_min/max, descriptor_text_en}\n    - mark_allocations: array of {q_id, total_marks, partial_credit_rules}\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractALevelMarkingSchemeGuideline(pdf_text: Any = None, subject: Any = None, board: Any = None, year: Any = None) -> st.ALevelMarkingScheme:
    """Extractor `ExtractALevelMarkingSchemeGuideline` (source: `british_isles/_shared/alevel_extraction_template.py`, schema: `ALevelMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractALevelSyllabusDiagram",
    output_type=st.ALevelSyllabusDiagram,
    client='LitellmClient',
    prompt_template='Extract diagrams / figures / charts from the A-Level `{{ subject }}` syllabus at `{{ board }}`.\n\n    Capture:\n    - regions: array of bounding boxes + roles\n    - related_lo_ids: the awarding-body LO codes the diagram illustrates\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractALevelSyllabusDiagram(pdf_text: Any = None, subject: Any = None, board: Any = None) -> st.ALevelSyllabusDiagram:
    """Extractor `ExtractALevelSyllabusDiagram` (source: `british_isles/_shared/alevel_extraction_template.py`, schema: `ALevelSyllabusDiagram`)."""
    return None

@structured_extractor(
    name="ExtractALevelCrossSubjectTopics",
    output_type=st.ALevelCrossSubjectTopics,
    client='LitellmClient',
    prompt_template='Extract the canonical cross-subject topics for A-Level `{{ subject }}`.\n\n    Capture:\n    - topics: array of {topic_id, topic_name, subject, topics, cross_subject_topics}\n    - total_topics\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractALevelCrossSubjectTopics(pdf_text: Any = None, subject: Any = None) -> st.ALevelCrossSubjectTopics:
    """Extractor `ExtractALevelCrossSubjectTopics` (source: `british_isles/_shared/alevel_extraction_template.py`, schema: `ALevelCrossSubjectTopics`)."""
    return None

@structured_extractor(
    name="ExtractALevelPerQuestionScheme",
    output_type=list[st.ALevelMarkAllocation],
    client='LitellmClient',
    prompt_template='Extract per-question marking scheme allocations for A-Level `{{ subject }}` at `{{ board }}`.\n\n    Capture: array of {q_id, total_marks, partial_credit_rules, common_mistakes, sample_answer}.\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractALevelPerQuestionScheme(pdf_text: Any = None, subject: Any = None, board: Any = None) -> list[st.ALevelMarkAllocation]:
    """Extractor `ExtractALevelPerQuestionScheme` (source: `british_isles/_shared/alevel_extraction_template.py`, schema: `ALevelMarkAllocation[]`)."""
    return None

@structured_extractor(
    name="ExtractGCSECurriculumSyllabus",
    output_type=st.GCSESyllabusSpec,
    client='LitellmClient',
    prompt_template='You are an expert at reading official awarding-body GCSE specification\n    documents (AQA / OCR / Edexcel) for ages 14-16.\n\n    Subject: {{ subject }}\n    Board: {{ board }}\n\n    Extract:\n    - specification_code (e.g. \'AQA-8300\' for GCSE Maths)\n    - title, version, first_teaching_year, last_certification_year\n    - total_marks, component_papers\n    - assessment_objectives: array of {ao_id, title, description, weighting_pct, ao_level}\n    - area_topics: every distinct topic/strand\n    - total_topics\n    - prescribed_texts (for English Literature + Religious Studies)\n    - formulas (for Mathematics, Physics)\n\n    Subject-specific guidance:\n    {% if subject == GCSESubjectSlug.MATHEMATICS %}\n    - Topics span Number, Algebra, Ratio + Proportion, Geometry + Measures, Probability, Statistics\n    - AQA 8300 (Foundation + Higher tiers); OCR J560; Edexcel 1MA1\n    - Capture all formula references in the `formulas` array\n    {% elif subject == GCSESubjectSlug.ENGLISH_LANGUAGE %}\n    - Topics: Reading (fiction + non-fiction), Writing (descriptive + narrative + argumentative)\n    - AQA 8700 (single tier); OCR J351 (single tier); Edexcel 1EN0\n    - Note the 2 NEA components (Spoken Language endorsement, Writing portfolio)\n    {% elif subject == GCSESubjectSlug.ENGLISH_LITERATURE %}\n    - Capture the prescribed texts (poetry anthology + drama + prose) under `prescribed_texts`\n    - AQA 8702; OCR J352; Edexcel 1ET0\n    {% elif subject == GCSESubjectSlug.BIOLOGY %}\n    - Topics span Cell Biology, Organisation, Infection + Response, Bioenergetics, Homeostasis + Response, Inheritance + Evolution, Ecology\n    - AQA 8461 (single tier); OCR J247; Edexcel 1BI0\n    - Note the 10 mandatory practicals\n    {% elif subject == GCSESubjectSlug.CHEMISTRY %}\n    - Topics span Atomic Structure + Periodic Table, Bonding, Quantitative Chemistry, Chemical Changes, Energy Changes, Rates, Organic Chemistry, Chemical Analysis, Atmosphere, Resources\n    - AQA 8462; OCR J248; Edexcel 1CH0\n    - Note the 10 mandatory practicals\n    {% elif subject == GCSESubjectSlug.PHYSICS %}\n    - Topics: Energy, Forces, Waves, Electricity, Magnetism, Particles, Space\n    - AQA 8463; OCR J249; Edexcel 1PH0\n    - Note the 10 mandatory practicals; capture formulas in `formulas`\n    {% elif subject == GCSESubjectSlug.HISTORY %}\n    - Topics: Thematic Study + Period Study + British Depth Study + World Study\n    - AQA 8145; OCR J410; Edexcel 1HI0\n    - Note the NEA (Historic Environment study)\n    {% elif subject == GCSESubjectSlug.GEOGRAPHY %}\n    - Topics: Living with the Physical Environment, Challenges in the Human Environment, Geographical Applications\n    - AQA 8035; OCR J384; Edexcel 1GA0\n    - Note the 2 fieldwork days + NEA\n    {% elif subject == GCSESubjectSlug.RELIGIOUS_STUDIES %}\n    - Capture the prescribed themes under `prescribed_texts`\n    - AQA 8062 (2 themes); OCR J625 (3 themes); Edexcel 1RS0\n    {% endif %}\n\n    \n\n    SYLLABUS TEXT:\n    {{ pdf_text }}',
)
def ExtractGCSECurriculumSyllabus(pdf_text: Any = None, subject: Any = None, board: Any = None) -> st.GCSESyllabusSpec:
    """Extractor `ExtractGCSECurriculumSyllabus` (source: `british_isles/_shared/gcse_extraction_template.py`, schema: `GCSESyllabusSpec`)."""
    return None

@structured_extractor(
    name="ExtractGCSEExamPaperLayout",
    output_type=st.GCSEExamPaper,
    client='LitellmClient',
    prompt_template='Extract the GCSE exam paper layout for `{{ subject }}` at `{{ board }}`.\n\n    Capture:\n    - paper_code (e.g. \'AQA-8300-1F\')\n    - year, total_marks, duration_minutes\n    - sections: array of {label, marks, questions: [...]}\n    - tier: FOUNDATION or HIGHER\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractGCSEExamPaperLayout(pdf_text: Any = None, subject: Any = None, board: Any = None, paper_code: Any = None, year: Any = None) -> st.GCSEExamPaper:
    """Extractor `ExtractGCSEExamPaperLayout` (source: `british_isles/_shared/gcse_extraction_template.py`, schema: `GCSEExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractGCSEMarkingSchemeGuideline",
    output_type=st.GCSEMarkingScheme,
    client='LitellmClient',
    prompt_template='Extract the GCSE marking scheme guideline for `{{ subject }}` at `{{ board }}`.\n\n    Capture:\n    - grade_descriptors: array of {band, percentage_min/max, descriptor_text_en}\n    - mark_allocations: array of {q_id, total_marks, partial_credit_rules}\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractGCSEMarkingSchemeGuideline(pdf_text: Any = None, subject: Any = None, board: Any = None, year: Any = None) -> st.GCSEMarkingScheme:
    """Extractor `ExtractGCSEMarkingSchemeGuideline` (source: `british_isles/_shared/gcse_extraction_template.py`, schema: `GCSEMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractGCSESyllabusDiagram",
    output_type=st.GCSESyllabusDiagram,
    client='LitellmClient',
    prompt_template='Extract diagrams / figures / charts from the GCSE `{{ subject }}` syllabus at `{{ board }}`.\n\n    Capture:\n    - regions: array of bounding boxes + roles\n    - related_lo_ids: the awarding-body LO codes the diagram illustrates\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractGCSESyllabusDiagram(pdf_text: Any = None, subject: Any = None, board: Any = None) -> st.GCSESyllabusDiagram:
    """Extractor `ExtractGCSESyllabusDiagram` (source: `british_isles/_shared/gcse_extraction_template.py`, schema: `GCSESyllabusDiagram`)."""
    return None

@structured_extractor(
    name="ExtractGCSECrossSubjectTopics",
    output_type=st.GCSECrossSubjectTopics,
    client='LitellmClient',
    prompt_template='Extract the canonical cross-subject topics for GCSE `{{ subject }}`.\n\n    Capture:\n    - topics: array of {topic_id, topic_name, subject, topics, cross_subject_topics}\n    - total_topics\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractGCSECrossSubjectTopics(pdf_text: Any = None, subject: Any = None) -> st.GCSECrossSubjectTopics:
    """Extractor `ExtractGCSECrossSubjectTopics` (source: `british_isles/_shared/gcse_extraction_template.py`, schema: `GCSECrossSubjectTopics`)."""
    return None

@structured_extractor(
    name="ExtractGCSEPerQuestionScheme",
    output_type=list[st.GCSEPerQuestionScheme],
    client='LitellmClient',
    prompt_template='Extract per-question marking scheme allocations for GCSE `{{ subject }}` at `{{ board }}`.\n\n    Capture: array of {q_id, total_marks, partial_credit_rules, common_mistakes, sample_answer}.\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractGCSEPerQuestionScheme(pdf_text: Any = None, subject: Any = None, board: Any = None) -> list[st.GCSEPerQuestionScheme]:
    """Extractor `ExtractGCSEPerQuestionScheme` (source: `british_isles/_shared/gcse_extraction_template.py`, schema: `GCSEPerQuestionScheme[]`)."""
    return None

@structured_extractor(
    name="ExtractJuniorCycleCurriculum",
    output_type=st.JCSubjectSpecification,
    client='BIEPV3Extract',
    prompt_template='You are an expert NCCA Junior Cycle syllabus extractor for the subject `{{ subject }}` in language `{{ language }}`.\n\n    Extract the canonical NCCA Junior Cycle structure from the syllabus text below.\n\n    For each learning outcome (LO), capture:\n    - `lo_id`: NCCA LO code matching `/^JC-<SUBJECT>-LO-\\d+$/`\n    - `year`: YEAR_1, YEAR_2, YEAR_3, or TY\n    - `strand`: the NCCA strand (one of the 23 enum values)\n    - `statement_en`: the LO statement in English\n    - `statement_ga`: the LO statement in Irish (if language = GA or EN_AND_GA)\n    - `blooms_taxonomy_level`: REMEMBER | UNDERSTAND | APPLY | ANALYSE | EVALUATE | CREATE\n\n    Subject-specific guidance:\n    {% if subject == JCSubjectSlug.MATHEMATICS %}\n    - Topics are organised by the 5 strands: Number, Algebra, Shape & Space, Measure, Data\n    - LO codes use prefix `JC-MATH-LO-NNN`\n    - Note the 2 CBA components (CBA 1: Mathematical Investigation, CBA 2: Statistical Investigation)\n    {% elif subject == JCSubjectSlug.ENGLISH %}\n    - Topics are organised by the 3 strands: Oral Language, Reading, Writing\n    - LO codes use prefix `JC-ENGL-LO-NNN`\n    - Capture the prescribed texts (poetry, prose, drama) under `prescribed_texts`\n    - Note the 2 CBA components (CBA 1: Oral Communication, CBA 2: The Collection)\n    {% elif subject == JCSubjectSlug.GAEILGE %}\n    - Topics are organised by the 3 strands: Éisteacht agus Labhairt, Léamh, Scríbhneoireacht\n    - LO codes use prefix `JC-GAEL-LO-NNN`\n    - Capture the prescribed texts (Irish-language titles) under `prescribed_texts`\n    {% elif subject == JCSubjectSlug.SCIENCE %}\n    - Topics are organised by the 4 strands: Nature of Science, Physical World, Biological World, Chemical World\n    - LO codes use prefix `JC-SCI-LO-NNN`\n    - Note the 2 CBA components (CBA 1: Extended Experimental Investigation, CBA 2: Science in Society Investigation)\n    {% elif subject == JCSubjectSlug.GEOGRAPHY %}\n    - Topics span the 3 strands: Exploring the Physical World, Exploring the Human World, Exploring Sustainability\n    - LO codes use prefix `JC-GEOG-LO-NNN`\n    - Note the CBA component (Geographical Investigation)\n    {% elif subject == JCSubjectSlug.HISTORY %}\n    - Topics span the 4 strands: The Nature of History, Eras of Conflict and Change, Life, Society, Work and Culture in the Past, Ireland and the Wider World\n    - LO codes use prefix `JC-HIST-LO-NNN`\n    - Note the History CBA (CB1: The Past in My Place, CB2: A Life in History)\n    {% elif subject == JCSubjectSlug.CSPE %}\n    - Topics span the 4 strands: Citizenship, Human Rights, Sustainable Development, Media Literacy\n    - LO codes use prefix `JC-CSPE-LO-NNN`\n    - Note the CSPE Action Project (mandatory)\n    {% elif subject == JCSubjectSlug.SPHE %}\n    - Topics span: Mental Health, Relationships & Sexuality, Substance Use, Physical Activity, Nutrition\n    - LO codes use prefix `JC-SPHE-LO-NNN`\n    - Note the SPHE portfolio\n    {% endif %}\n\n    \n\n    SYLLABUS TEXT:\n    {{ pdf_text }}',
)
def ExtractJuniorCycleCurriculum(pdf_text: Any = None, subject: Any = None, language: Any = None) -> st.JCSubjectSpecification:
    """Extractor `ExtractJuniorCycleCurriculum` (source: `british_isles/_shared/junior_cycle_template.py`, schema: `JCSubjectSpecification`)."""
    return None

@structured_extractor(
    name="ExtractJuniorCycleExamPaper",
    output_type=st.JuniorCycleExamPaper,
    client='BIEPV3Extract',
    prompt_template='You are an expert NCCA Junior Cycle exam paper extractor for `{{ subject }}` in language `{{ language }}`.\n\n    Extract from the exam paper text:\n    - `subject`: the subject slug\n    - `paper_code`: e.g., \'JC2024-001\'\n    - `language`: EN or GA\n    - `level`: OL or HL (most JC is single-level)\n    - `year`: exam year (4-digit)\n    - `total_marks`: integer\n    - `sections`: array of {label, marks, questions: [{question_number, marks, instruction, sub_questions: [{label, marks}]}]}\n    - `duration_minutes`: integer (typically 120-180)\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractJuniorCycleExamPaper(pdf_text: Any = None, subject: Any = None, language: Any = None) -> st.JuniorCycleExamPaper:
    """Extractor `ExtractJuniorCycleExamPaper` (source: `british_isles/_shared/junior_cycle_template.py`, schema: `JuniorCycleExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractJuniorCycleCBADescriptor",
    output_type=st.JCCBADescriptor,
    client='BIEPV3Extract',
    prompt_template='You are an expert NCCA Junior Cycle Classroom-Based Assessment (CBA) descriptor extractor for subject `{{ subject }}`.\n\n    Extract:\n    - `cba_id`: e.g., \'JC-MATH-CBA1\', \'JC-SCI-CBA2\'\n    - `cba_title`: the title (bilingual)\n    - `cba_description`: 2-3 sentences (bilingual)\n    - `weight_pct`: percentage of total grade\n    - `duration_minutes`: in-class duration\n    - `deliverables`: list of required submission components\n    - `rubric`: the 4-grade rubric descriptors (Excellent, Very Good, Good, Fair)\n\n        cba_pdf_text: {{ cba_pdf_text }}',
)
def ExtractJuniorCycleCBADescriptor(cba_pdf_text: Any = None, subject: Any = None) -> st.JCCBADescriptor:
    """Extractor `ExtractJuniorCycleCBADescriptor` (source: `british_isles/_shared/junior_cycle_template.py`, schema: `JCCBADescriptor`)."""
    return None

@structured_extractor(
    name="ExtractJuniorCycleShortCourse",
    output_type=st.JuniorCycleShortCourse,
    client='BIEPV3Extract',
    prompt_template='You are an expert NCCA Junior Cycle short course extractor for `{{ subject }}`.\n\n    Short courses are 100-hour courses (vs the 200-hour main JC course). Extract:\n    - `subject`: the subject slug\n    - `course_code`: e.g., \'JC-<SUBJECT>-SC-NNN\'\n    - `duration_hours`: 100 (typical)\n    - `learning_outcomes`: array of JuniorCycleLearningOutcome\n    - `assessment_objectives`: list of strings\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractJuniorCycleShortCourse(pdf_text: Any = None, subject: Any = None) -> st.JuniorCycleShortCourse:
    """Extractor `ExtractJuniorCycleShortCourse` (source: `british_isles/_shared/junior_cycle_template.py`, schema: `JuniorCycleShortCourse`)."""
    return None

@structured_extractor(
    name="ExtractCurriculumSyllabus",
    output_type=st.LCSyllabusDocument,
    client='BIEPV3Extract',
    prompt_template='You are an expert Irish Leaving Certificate syllabus extractor for the subject `{{ subject }}` in language `{{ language }}`.\n\n    From the syllabus text below, extract:\n    - subject: the subject slug\n    - language: EN, GA, or EN_AND_GA\n    - stage: LC_OL, LC_HL, or LC_FDN\n    - source_pdf: leave empty (the Python caller fills it)\n    - module_topics: every distinct module/unit/strand\n    - total_learning_outcomes: the count\n    - cross_curricular: cross-subject links\n    - assessment_objectives: NCCA AOs\n\n    Subject-specific guidance:\n    {% if subject == LCSubjectSlug.MATHEMATICS %}\n    - Topics follow the 5 syllabus strands: Statistics & Probability, Geometry & Trigonometry, Number, Algebra, Functions\n    - LO codes use prefix `LC-MATH-LO-NNN`\n    - Capture all formula references in the `formulas` array\n    {% elif subject == LCSubjectSlug.CHEMISTRY %}\n    - Topics follow the 4 chemistry strands: Atomic Structure, Chemical Bonding, Stoichiometry, etc.\n    - LO codes use prefix `LC-CHEM-LO-NNN`\n    {% elif subject == LCSubjectSlug.GEOGRAPHY %}\n    - Topics span Physical Geography, Regional Geography, Human Environment\n    - LO codes use prefix `LC-GEOG-LO-NNN`\n    {% elif subject == LCSubjectSlug.ENGLISH %}\n    - Capture the prescribed texts (poetry, prose, drama) under `prescribed_texts`\n    - LO codes use prefix `LC-ENGL-LO-NNN`\n    {% elif subject == LCSubjectSlug.GAEILGE %}\n    - Capture the prescribed texts under `prescribed_texts` (Irish titles)\n    - LO codes use prefix `LC-GAEL-LO-NNN`\n    {% elif subject == LCSubjectSlug.COMPUTER_SCIENCE %}\n    - Topics span Algorithms, Data, Networks, Programming, Systems\n    - LO codes use prefix `LC-COMP-LO-NNN`\n    {% elif subject == LCSubjectSlug.APPLIED_MATHEMATICS %}\n    - Topics: Statistics, Mechanics, Dynamics, Probability\n    - LO codes use prefix `LC-APM-LO-NNN`\n    {% elif subject == LCSubjectSlug.PHYSICS %}\n    - Topics span Mechanics, Waves, Light, Electricity & Magnetism, Modern Physics\n    - LO codes use prefix `LC-PHYS-LO-NNN`\n    - Capture all formula references; include SI units + significant figures\n    {% elif subject == LCSubjectSlug.BIOLOGY %}\n    - Topics span the 3 units: The Study of Life, The Cell, The Organism\n    - LO codes use prefix `LC-BIO-LO-NNN`\n    - Capture diagrams under `prescribed_texts`\n    - Note practical activities (mandatory 30%) under `assessment_objectives`\n    {% elif subject == LCSubjectSlug.HISTORY %}\n    - Topics span Early Modern Ireland (1494-1815), Modern Ireland (1815-1989), Contemporary World (1945-present)\n    - LO codes use prefix `LC-HIST-LO-NNN`\n    - Capture source-handling skills under `key_competencies` (legacy field)\n    {% elif subject == LCSubjectSlug.FRENCH %}\n    - Capture the prescribed texts (literary extracts, films) under `prescribed_texts`\n    - LO codes use prefix `LC-FREN-LO-NNN`\n    {% elif subject == LCSubjectSlug.BUSINESS %}\n    - Topics span People in Business, Enterprise, Managing 1, Managing 2\n    - LO codes use prefix `LC-BUS-LO-NNN`\n    {% elif subject == LCSubjectSlug.ACCOUNTING %}\n    - Topics span Financial Accounting, Management Accounting, Finance, Taxation\n    - LO codes use prefix `LC-ACCT-LO-NNN`\n    - Capture formulas (ratios, NPV, IRR) under `formulas`\n    {% elif subject == LCSubjectSlug.ART %}\n    - Topics span Core + 3 specialisms (painting, sculpture, graphic design)\n    - LO codes use prefix `LC-ART-LO-NNN`\n    - Note the practical course work (50%) under `assessment_objectives`\n    {% elif subject == LCSubjectSlug.MUSIC %}\n    - Topics span Composition, Performance, Listening, Music Technology\n    - LO codes use prefix `LC-MUS-LO-NNN`\n    - Note the 3 components (performance 50% + composition 25% + listening 25%)\n    {% endif %}\n\n    \n\n    SYLLABUS TEXT:\n    {{ pdf_text }}',
)
def ExtractCurriculumSyllabus(pdf_text: Any = None, subject: Any = None, language: Any = None) -> st.LCSyllabusDocument:
    """Extractor `ExtractCurriculumSyllabus` (source: `british_isles/_shared/lc_extraction_template.py`, schema: `LCSyllabusDocument`)."""
    return None

@structured_extractor(
    name="ExtractExamPaperLayout",
    output_type=st.LCExamPaper,
    client='BIEPV3Extract',
    prompt_template='You are an expert Leaving Certificate exam paper layout extractor for `{{ subject }}`.\n\n    Extract:\n    - paper_code: e.g., \'LC022ALP000EV\'\n    - year: 4-digit\n    - level: OL, HL, or FDN\n    - total_marks: integer\n    - sections: array of {label, marks, questions: [...]}\n    - duration_minutes: typically 180 or 240\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractExamPaperLayout(pdf_text: Any = None, subject: Any = None, paper_code: Any = None, year: Any = None) -> st.LCExamPaper:
    """Extractor `ExtractExamPaperLayout` (source: `british_isles/_shared/lc_extraction_template.py`, schema: `LCExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractMarkingSchemeGuideline",
    output_type=st.LCMarkingScheme,
    client='BIEPV3Extract',
    prompt_template='Extract the NCCA marking scheme guideline for `{{ subject }}`.\n\n    Capture:\n    - scheme_code\n    - grade_descriptors: array of {band, percentage_min/max, descriptor_text_en/ga}\n    - mark_allocations: array of {q_id, total_marks, partial_credit_rules, common_mistakes}\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractMarkingSchemeGuideline(pdf_text: Any = None, subject: Any = None, year: Any = None) -> st.LCMarkingScheme:
    """Extractor `ExtractMarkingSchemeGuideline` (source: `british_isles/_shared/lc_extraction_template.py`, schema: `LCMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractCrossLinguisticConcept",
    output_type=list[st.LCCrossLinguisticConcept],
    client='BIEPV3Extract',
    prompt_template='You are an expert at cross-linguistic concept mapping between English and Irish (Gaeilge) versions of the same Irish Leaving Certificate {{ subject }} syllabus.\n\n    For each cross-linguistic concept you find, extract:\n    - The subject slug\n    - The concept_id (e.g., \'LC-MA-2.1\')\n    - The Irish (Gaeilge) topic: ga_term, ga_part_of_speech, ga_definition_en, source_pdf\n    - The English equivalent: en_term, en_definition, matches_se_focmara_clause\n    - Translation fidelity (1.0 = exact, 0.0 = culture-specific)\n    - Optional cultural notes\n\n        pdf_text_en: {{ pdf_text_en }}',
)
def ExtractCrossLinguisticConcept(pdf_text_en: Any = None, pdf_text_ga: Any = None, subject: Any = None, concept_id: Any = None) -> list[st.LCCrossLinguisticConcept]:
    """Extractor `ExtractCrossLinguisticConcept` (source: `british_isles/_shared/lc_extraction_template.py`, schema: `LCCrossLinguisticConcept[]`)."""
    return None

@structured_extractor(
    name="ExtractSyllabusDiagram",
    output_type=st.LCSyllabusDiagram,
    client='BIEPV3Extract',
    prompt_template='You are an expert at extracting diagrams / figures / charts from the `{{ subject }}` syllabus PDF.\n\n    Extract:\n    - diagram_id, caption_en/ga, page_number\n    - regions: array of bounding boxes + roles (TITLE | CAPTION | AXIS_LABEL | KEY_COMPONENT | DATA_POINT | LEGEND_ENTRY | ANNOTATION | BACKGROUND)\n    - related_lo_ids: the NCCA LO codes the diagram illustrates\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractSyllabusDiagram(pdf_text: Any = None, subject: Any = None) -> st.LCSyllabusDiagram:
    """Extractor `ExtractSyllabusDiagram` (source: `british_isles/_shared/lc_extraction_template.py`, schema: `LCSyllabusDiagram`)."""
    return None

@structured_extractor(
    name="ExtractCircular",
    output_type=st.LCEducationCircular,
    client='BIEPV3Extract',
    prompt_template='Extract the NCCA / SEC / DoE education circular.\n\n    Capture: circular_id, year, language, title_en/ga, summary, full_text, url, published_at, extraction_confidence, extracted_at.\n\n        url: {{ url }}\n    html: {{ html }}\n    pdf_text: {{ pdf_text }}\n    language: {{ language }}',
)
def ExtractCircular(url: Any = None, html: Any = None, pdf_text: Any = None, language: Any = None) -> st.LCEducationCircular:
    """Extractor `ExtractCircular` (source: `british_isles/_shared/lc_extraction_template.py`, schema: `LCEducationCircular`)."""
    return None

@structured_extractor(
    name="LinkCircularToSyllabus",
    output_type=list[st.LCCircularToSyllabusLink],
    client='BIEPV3Extract',
    prompt_template='Link this circular to candidate NCCA syllabi.\n\n    Return: array of {circular_id, syllabus_subject, syllabus_stage, syllabus_language, link_type, syllabus_pdf, syllabus_page, confidence, rationale}.\n\n        circular: {{ circular }}\n    candidate_syllabi: {{ candidate_syllabi }}',
)
def LinkCircularToSyllabus(circular: Any = None, candidate_syllabi: Any = None) -> list[st.LCCircularToSyllabusLink]:
    """Extractor `LinkCircularToSyllabus` (source: `british_isles/_shared/lc_extraction_template.py`, schema: `LCCircularToSyllabusLink[]`)."""
    return None

@structured_extractor(
    name="ClassifyCircular",
    output_type=st.LCCircularDepartment,
    client='BIEPV3Extract',
    prompt_template='Classify the NCCA circular by department.\n\n    Return: {department, contact_email, url}.\n\n        pdf_text: {{ pdf_text }}\n    url: {{ url }}',
)
def ClassifyCircular(pdf_text: Any = None, url: Any = None) -> st.LCCircularDepartment:
    """Extractor `ClassifyCircular` (source: `british_isles/_shared/lc_extraction_template.py`, schema: `LCCircularDepartment`)."""
    return None

@structured_extractor(
    name="ExtractLCTopicExtraction",
    output_type=st.LCTopicExtraction,
    client='BIEPV3Extract',
    prompt_template='Extract the canonical cross-subject topics for the {{ subject }} syllabus.\n\n    Capture:\n    - topics: array of {module_id, name_en, name_ga, type, learning_outcomes, estimated_hours}\n    - total_topics\n    - cross_subject_topics: topics that span multiple subjects\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractLCTopicExtraction(pdf_text: Any = None, subject: Any = None) -> st.LCTopicExtraction:
    """Extractor `ExtractLCTopicExtraction` (source: `british_isles/_shared/lc_extraction_template.py`, schema: `LCTopicExtraction`)."""
    return None

@structured_extractor(
    name="GenerateOralStudyPlan",
    output_type=st.OralStudyPlan,
    client='Primary',
    prompt_template='You are an expert Republic of Ireland Leaving Certificate oral examiner and bilingual study coach.\n    Generate a structured `OralStudyPlan` (`phase = PHASE_6_WIRED`) linked to `study_plan_id = "{{ text_plan_id }}"` for subject `{{ subject }}` across `{{ total_weeks }}` weeks using dialect `{{ dialect }}`.\n\n    Dialect & TTS routing rules:\n    - When `dialect` is `"standard"` (and `subject` is English-medium): route segments to `CHATTERBOX` with `voice_id = "chatterbox-ie-standard"`.\n    - When `dialect` is `"connacht"`, `"munster"`, or `"ulster"` (or `subject` is `"gaeilge"` / bilingual): populate `text_ga` with authentic dialect-appropriate Gaeilge (preserving every síneadh fada: á, é, í, ó, ú, Á, É, Í, Ó, Ú), and route `tts_provider` to `FACEBOOK_MMS_TTS_GLE` (or `ORPHEUS_TTS_3B_FT` for oral exam roleplay) with `voice_id = "mms-gle-{{ dialect }}"`.\n    - Produce realistic per-week `OralStudySegment` items covering core NCCA syllabus topics, oral viva questions, and key terminology drills, and set `duration_min` to the sum of `estimated_duration_sec / 60.0`.',
)
def GenerateOralStudyPlan(text_plan_id: Any = None, subject: Any = None, dialect: Any = None, total_weeks: Any = None) -> st.OralStudyPlan:
    """Extractor `GenerateOralStudyPlan` (source: `british_isles/_shared/oral_study_plan.py`, schema: `OralStudyPlan`)."""
    return None

@structured_extractor(
    name="GenerateSubjectQuestPack",
    output_type=st.SubjectQuestPack,
    client='BIEPV3Extract',
    prompt_template='You are an expert Irish / UK curriculum-aligned quest pack generator for the subject `{{ subject }}` at stage `{{ stage }}` in language `{{ language }}`.\n\n    Build a formative assessment quest pack from the syllabus extract below. The pack MUST have:\n    - 5-10 formative items keyed to the supplied NCCA LO codes ({{ lo_codes | length }} codes).\n    - Each item has a difficulty (Foundation / Intermediate / Advanced / Extension), an item type, a prompt, an expected response, and 3-5 marking-scheme points.\n    - Items are bilingual where language = EN_AND_GA; text_ga is null otherwise.\n    - Each item cites its source NCCA LO code (from `lo_codes`).\n    - The pack has a feedback_channel mapping per item (which specialist tutor reviews this item).\n\n    Subject-specific guidance:\n    {% if subject == NCCASubjectSlug.MATHEMATICS %}\n    - Topics follow the 5 NCCA math strands: Statistics & Probability, Geometry & Trigonometry, Number, Algebra, Functions\n    - LO codes use prefix `LC-MATH-LO-NNN` (LC) or `JC-MATH-LO-NNN` (JC)\n    - Worked-solution items MUST include all formula references in the marking-scheme points\n    {% elif subject == NCCASubjectSlug.CHEMISTRY %}\n    - Topics follow the 4 NCCA chemistry strands: Atomic Structure, Chemical Bonding, Stoichiometry, Acids/Bases\n    - LO codes use prefix `LC-CHEM-LO-NNN` (LC) or `JC-CHEM-LO-NNN` (JC)\n    - Structure-drawing items (Lewis structures) are valid for LC HL only\n    {% elif subject == NCCASubjectSlug.PHYSICS %}\n    - Topics span Mechanics, Waves, Light, Electricity & Magnetism, Modern Physics, Particle Physics\n    - LO codes use prefix `LC-PHYS-LO-NNN`\n    - Capture all formula references in the marking-scheme points; include SI units + significant figures conventions\n    {% elif subject == NCCASubjectSlug.BIOLOGY %}\n    - Topics span the 3 units: The Study of Life, The Cell, The Organism\n    - LO codes use prefix `LC-BIO-LO-NNN`\n    - Capture diagrams (cell structure, organ systems, ecosystems) under `evidence_link`\n    - Note practical activities (mandatory 30%) under `marking_scheme_points`\n    {% elif subject == NCCASubjectSlug.GEOGRAPHY %}\n    - Topics span Physical Geography, Regional Geography, Human Environment\n    - LO codes use prefix `LC-GEOG-LO-NNN` (LC) or `JC-GEOG-LO-NNN` (JC)\n    {% elif subject == NCCASubjectSlug.ENGLISH %}\n    - Capture the prescribed texts (poetry, prose, drama) under `evidence_link`\n    - LO codes use prefix `LC-ENGL-LO-NNN`\n    {% elif subject == NCCASubjectSlug.GAEILGE %}\n    - Capture the prescribed texts under `evidence_link` (Irish-language titles)\n    - LO codes use prefix `LC-GAEL-LO-NNN` (LC) or `JC-GAEL-LO-NNN` (JC)\n    {% elif subject == NCCASubjectSlug.COMPUTER_SCIENCE %}\n    - Topics span Algorithms, Data, Networks, Programming, Systems\n    - LO codes use prefix `LC-COMP-LO-NNN` (LC) or `JC-COMP-LO-NNN` (JC)\n    {% elif subject == NCCASubjectSlug.APPLIED_MATHEMATICS %}\n    - Topics: Statistics, Mechanics, Dynamics, Probability\n    - LO codes use prefix `LC-APM-LO-NNN`\n    {% elif subject == NCCASubjectSlug.HISTORY %}\n    - Topics span Early Modern Ireland (1494-1815), Modern Ireland (1815-1989), Contemporary World (1945-present)\n    - LO codes use prefix `LC-HIST-LO-NNN` (LC) or `JC-HIST-LO-NNN` (JC)\n    - Capture source-handling skills in the marking-scheme points\n    - Note the document-based research report under `marking_scheme_points`\n    {% elif subject == NCCASubjectSlug.FRENCH %}\n    - Capture the prescribed texts (literary extracts, films) under `evidence_link`\n    - LO codes use prefix `LC-FREN-LO-NNN`\n    - Note the 4 language skills (reading, writing, listening, speaking) under `marking_scheme_points`\n    {% elif subject == NCCASubjectSlug.BUSINESS %}\n    - Topics span People in Business, Enterprise, Managing 1, Managing 2, Business in Action, Skills\n    - LO codes use prefix `LC-BUS-LO-NNN`\n    - Capture case studies under `marking_scheme_points`\n    - Include the applied business question\n    {% elif subject == NCCASubjectSlug.ACCOUNTING %}\n    - Topics span Financial Accounting, Management Accounting, Finance, Taxation, Auditing\n    - LO codes use prefix `LC-ACCT-LO-NNN`\n    - Capture formulas (ratios, NPV, IRR) under `marking_scheme_points`\n    {% elif subject == NCCASubjectSlug.ART %}\n    - Topics span Core (drawing + appreciation) + 3 specialisms (painting, sculpture, graphic design)\n    - LO codes use prefix `LC-ART-LO-NNN`\n    - Note the practical course work (50%) under `marking_scheme_points`\n    {% elif subject == NCCASubjectSlug.MUSIC %}\n    - Topics span Composition, Performance, Listening, Music Technology\n    - LO codes use prefix `LC-MUS-LO-NNN`\n    - Capture the prescribed works (Bach, Mozart, Beatles, etc.) under `evidence_link`\n    - Note the 3 components (performance 50% + composition 25% + listening 25%) under `marking_scheme_points`\n    {% elif subject == NCCASubjectSlug.SCIENCE %}\n    - Topics span the 4 NCCA JC science strands: Nature of Science, Physical World, Biological World, Chemical World\n    - LO codes use prefix `JC-SCI-LO-NNN`\n    - Capture diagrams (apparatus, cell structure) under `evidence_link`\n    - Note the mandatory practical activities (CBA 1 + CBA 2) under `marking_scheme_points`\n    {% elif subject == NCCASubjectSlug.IRISH_HISTORY %}\n    - Topics: Early Modern Ireland, Modern Ireland, Contemporary World (JC level)\n    - LO codes use prefix `JC-HIST-LO-NNN`\n    {% elif subject == NCCASubjectSlug.CSPE %}\n    - Topics: Citizenship, Human Rights, Sustainable Development, Media Literacy\n    - LO codes use prefix `JC-CSPE-LO-NNN`\n    - Capture the action project under `marking_scheme_points`\n    {% elif subject == NCCASubjectSlug.SPHE %}\n    - Topics: Mental Health, Relationships & Sexuality, Substance Use, Physical Activity, Nutrition\n    - LO codes use prefix `JC-SPHE-LO-NNN`\n    {% endif %}\n\n    Stage-specific guidance:\n    {% if stage == QuestPackStage.JC %}\n    - Items are designed for Junior Cycle (ages 12-15)\n    - CBA (Classroom-Based Assessment) items may appear for Sciences + CSPE\n    - LO codes use `JC-<SUBJECT>-LO-NNN`\n    {% elif stage == QuestPackStage.LC_FL %}\n    - Items are designed for Leaving Certificate Foundation Level (less advanced)\n    - LO codes use `LC-<SUBJECT>-FL-NNN`\n    {% elif stage == QuestPackStage.LC_OL %}\n    - Items are designed for Leaving Certificate Ordinary Level\n    - LO codes use `LC-<SUBJECT>-OL-NNN`\n    {% elif stage == QuestPackStage.LC_HL %}\n    - Items are designed for Leaving Certificate Higher Level (most advanced)\n    - LO codes use `LC-<SUBJECT>-HL-NNN`\n    {% elif stage == QuestPackStage.GCSE %}\n    - Items are designed for GCSE (England, ages 14-16)\n    - LO codes use `GCSE-<SUBJECT>-LO-NNN`\n    {% elif stage == QuestPackStage.AS_LEVEL %}\n    - Items are designed for AS-Level (England)\n    - LO codes use `AS-<SUBJECT>-LO-NNN`\n    {% elif stage == QuestPackStage.A_LEVEL %}\n    - Items are designed for A-Level (England, ages 16-18)\n    - LO codes use `AL-<SUBJECT>-LO-NNN`\n    {% endif %}\n\n    Language-specific guidance:\n    {% if language == QuestPackLanguage.EN %}\n    - All user-facing text is English (text_ga is null for all items)\n    {% elif language == QuestPackLanguage.GA %}\n    - All user-facing text is Irish (text_en is null for all items)\n    {% elif language == QuestPackLanguage.EN_AND_GA %}\n    - Every user-facing field is bilingual (text_en + text_ga both populated)\n    {% endif %}\n\n    SYLLABUS EXTRACT:\n    {{ syllabus_extract }}\n\n    LO CODES (use these exact codes):\n    {% for code in lo_codes %}\n    - {{ code }}\n    {% endfor %}',
)
def GenerateSubjectQuestPack(syllabus_extract: Any = None, subject: Any = None, stage: Any = None, language: Any = None, lo_codes: Any = None) -> st.SubjectQuestPack:
    """Extractor `GenerateSubjectQuestPack` (source: `british_isles/_shared/qpack_template.py`, schema: `SubjectQuestPack`)."""
    return None

@structured_extractor(
    name="GenerateSubjectFormativeItem",
    output_type=st.QuestPackFormativeItem,
    client='BIEPV3Extract',
    prompt_template='Generate a single formative assessment item for NCCA LO code `{{ lo_code }}` in subject `{{ subject }}` at stage `{{ stage }}` with difficulty `{{ difficulty }}`.\n\n    The item MUST have:\n    - A clear prompt (3-6 sentences)\n    - An expected response (the model answer)\n    - 3-5 marking-scheme points (the grading criteria)\n    - An item_type that matches the subject + difficulty\n    - An evidence_link to the source NCCA PDF page\n    - Bilingual fields if language = EN_AND_GA\n\n        syllabus_extract: {{ syllabus_extract }}\n    language: {{ language }}',
)
def GenerateSubjectFormativeItem(syllabus_extract: Any = None, subject: Any = None, stage: Any = None, language: Any = None, lo_code: Any = None, difficulty: Any = None) -> st.QuestPackFormativeItem:
    """Extractor `GenerateSubjectFormativeItem` (source: `british_isles/_shared/qpack_template.py`, schema: `QuestPackFormativeItem`)."""
    return None

@structured_extractor(
    name="ScoreSubjectFormativeResponse",
    output_type=st.QuestPackScore,
    client='BIEPV3ExtractStrong',
    prompt_template='Score the student response below against the formative item.\n\n    Item: {{ item.prompt }}\n    Expected response: {{ item.expected_response }}\n    Marking-scheme points: {{ item.marking_scheme_points }}\n\n    Student response:\n    {{ student_response }}\n\n    Return a structured score with:\n    - overall_score (0.0 - 1.0)\n    - per_criterion_scores (one per marking-scheme point)\n    - feedback_text (2-3 sentences)\n    - next_steps (1-2 sentence recommendation)\n\n        subject: {{ subject }}',
)
def ScoreSubjectFormativeResponse(item: Any = None, student_response: Any = None, subject: Any = None) -> st.QuestPackScore:
    """Extractor `ScoreSubjectFormativeResponse` (source: `british_isles/_shared/qpack_template.py`, schema: `QuestPackScore`)."""
    return None

@structured_extractor(
    name="ExtractChemistryMandatoryExperiments",
    output_type=list[st.ChemistryMandatoryExperiment],
    client='Primary',
    prompt_template='You are extracting official mandatory Chemistry practical experiments from an\n    authentic {{ awarding_body }} ({{ jurisdiction }}, {{ stage }}) syllabus document.\n\n    Source URL: {{ source_url }}\n    Source PDF: {{ source_pdf_path }} (SHA-256: {{ source_pdf_sha256 }})\n    Target native Celtic/insular vernacular for bilingual fields: {{ vernacular_lang }}\n\n    Syllabus text (with page markers):\n    {{ syllabus_text }}\n\n    Extract EVERY mandatory/prescribed experiment present in the provided text.\n    For each experiment:\n      1. Record exact `linked_lo_codes`, `apparatus` (with `svg_primitive_id` from\n         standard school glassware/instruments), `reagents_and_hazards` aligned\n         with classroom safeguarding, and concise `procedure_steps`.\n      2. Provide `title_vernacular`, `apparatus[*].name_vernacular`, and at least\n         one `formative_question_seeds` entry with bilingual prompt and\n         `celtic_bonus_multiplier: 1.5`.\n      3. Ground `provenance` strictly in the verbatim text and exact page number.\n         NEVER invent experiments not present in the official syllabus text.',
)
def ExtractChemistryMandatoryExperiments(syllabus_text: Any = None, jurisdiction: Any = None, stage: Any = None, source_url: Any = None, source_pdf_path: Any = None, source_pdf_sha256: Any = None, awarding_body: Any = None, vernacular_lang: Any = None) -> list[st.ChemistryMandatoryExperiment]:
    """Extractor `ExtractChemistryMandatoryExperiments` (source: `british_isles/_shared/stem_practicals_and_infographics.py`, schema: `ChemistryMandatoryExperiment[]`)."""
    return None

@structured_extractor(
    name="ExtractMathematicsConceptVisuals",
    output_type=list[st.MathematicsConceptVisual],
    client='Primary',
    prompt_template='Extract structured Mathematics syllabus concepts, theorems, worked-step\n    handwriting rubrics, and deterministic SVG visual plot specifications from\n    this official {{ awarding_body }} ({{ jurisdiction }}, {{ stage }}) syllabus excerpt.\n    Include bilingual {{ vernacular_lang }} translations and verbatim page provenance.\n\n    Source URL: {{ source_url }} | PDF: {{ source_pdf_path }} ({{ source_pdf_sha256 }})\n    Syllabus text:\n    {{ syllabus_text }}',
)
def ExtractMathematicsConceptVisuals(syllabus_text: Any = None, jurisdiction: Any = None, stage: Any = None, source_url: Any = None, source_pdf_path: Any = None, source_pdf_sha256: Any = None, awarding_body: Any = None, vernacular_lang: Any = None) -> list[st.MathematicsConceptVisual]:
    """Extractor `ExtractMathematicsConceptVisuals` (source: `british_isles/_shared/stem_practicals_and_infographics.py`, schema: `MathematicsConceptVisual[]`)."""
    return None

@structured_extractor(
    name="ExtractComputerScienceInfographics",
    output_type=list[st.ComputerScienceInfographicSpec],
    client='Primary',
    prompt_template='Extract structured Computer Science syllabus concepts / Applied Learning Tasks\n    and clean typographic infographic specifications from this official\n    {{ awarding_body }} ({{ jurisdiction }}, {{ stage }}) syllabus excerpt.\n    Include NCCE/NCCA pedagogy principles (e.g. PRIMM, Dual Coding, Semantic Waves),\n    bilingual {{ vernacular_lang }} terms, and verbatim page provenance.\n\n    Source URL: {{ source_url }} | PDF: {{ source_pdf_path }} ({{ source_pdf_sha256 }})\n    Syllabus text:\n    {{ syllabus_text }}',
)
def ExtractComputerScienceInfographics(syllabus_text: Any = None, jurisdiction: Any = None, stage: Any = None, source_url: Any = None, source_pdf_path: Any = None, source_pdf_sha256: Any = None, awarding_body: Any = None, vernacular_lang: Any = None) -> list[st.ComputerScienceInfographicSpec]:
    """Extractor `ExtractComputerScienceInfographics` (source: `british_isles/_shared/stem_practicals_and_infographics.py`, schema: `ComputerScienceInfographicSpec[]`)."""
    return None

@structured_extractor(
    name="GenerateStudyPlanAssets",
    output_type=st.StudyPlan,
    client='Primary',
    prompt_template='You are an expert Irish Leaving Certificate study plan generator\n    for the subject `{{ subject }}` over `{{ duration_weeks }}` weeks\n    {% if dialect %} in the `{{ dialect }}` Irish dialect{% endif %}.\n    The student has identified the following NCCA Learning Outcome codes\n    as their focus areas: `{{ lo_codes }}`.\n\n    Build a study plan with one entry per week, themed to the LO codes,\n    with bilingual EN/GA themes where the subject is Gaeilge (otherwise\n    `text_ga` is null). Every `lo_codes` field across all weeks MUST be\n    a subset of the input `{{ lo_codes }}` (no extra codes invented).\n    Every `PastPaperRef.ncca_page_citation` MUST point to a real page in\n    the canonical NCCA PDF for `{{ subject }}`.\n\n    {% if subject == "gaeilge" %}\n    - The plan MUST additionally produce an `OralStudyPlan` (see\n      schemas_src/british_isles/_shared/oral_study_plan.py) with\n      `audio_segments[]` keyed by `StudyPlanWeek.week_number`.\n    - Use the `{{ dialect }}` dialect for all Irish-language content.\n    {% elif subject == "chemistry" %}\n    - Cover all 4 NCCA Chemistry strands (Atomic Structure, Chemical\n      Bonding, Stoichiometry, Acids/Bases) with at least 1 week per strand.\n    - Include 1 mandatory `PRACTICAL` milestone per 4 weeks.\n    {% elif subject == "mathematics" %}\n    - Cover all 5 NCCA Math strands (Statistics & Probability, Geometry\n      & Trigonometry, Number, Algebra, Functions).\n    {% elif subject == "computer_science" %}\n    - Cover all 5 NCCA CS strands (Algorithms, Data, Networks,\n      Programming, Systems).\n    {% endif %}\n\n    Output the plan as JSON conforming to the `StudyPlan` schema.',
)
def GenerateStudyPlanAssets(subject: Any = None, lo_codes: Any = None, duration_weeks: Any = None, dialect: Any = None, target_date: Any = None, language: Any = None) -> st.StudyPlan:
    """Extractor `GenerateStudyPlanAssets` (source: `british_isles/_shared/study_plan.py`, schema: `StudyPlan`)."""
    return None

@structured_extractor(
    name="ExtractAQAQualSpec",
    output_type=st.AQAQualSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the qualification specification from this AQA further education\n    document at {{ qualification_level }} level for the subject {{ subject }}.\n\n    Look for:\n    - Specification code (e.g. \'8035\' for AQA GCSE Maths).\n    - Total marks for the qualification.\n    - Assessment objectives with their weightings.\n    - Component papers count.\n    - First teaching year and last certification year.\n    - Source PDF page count (leave null if extracting from a crawled web\n      page rather than an actual PDF).\n\n    Document text (AQA {{ qualification_level }}, subject: {{ subject }}):\n\n    {{ pdf_text }}',
)
def ExtractAQAQualSpec(pdf_text: Any = None, subject: Any = None, qualification_level: Any = None) -> st.AQAQualSpec:
    """Extractor `ExtractAQAQualSpec` (source: `british_isles/england/education/curriculum_syllabus.py`, schema: `AQAQualSpec`)."""
    return None

@structured_extractor(
    name="ExtractOCRQualSpec",
    output_type=st.OCRQualSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the qualification specification from this OCR further education\n    document at {{ qualification_level }} level for the subject {{ subject }}.\n\n    Look for:\n    - Specification code (e.g. \'J560\' for OCR GCSE Maths).\n    - Total marks for the qualification.\n    - Assessment objectives with their weightings.\n    - Component papers count.\n    - First teaching year and last certification year.\n    - Source PDF page count (leave null if extracting from a crawled web\n      page rather than an actual PDF).\n\n    Document text (OCR {{ qualification_level }}, subject: {{ subject }}):\n\n    {{ pdf_text }}',
)
def ExtractOCRQualSpec(pdf_text: Any = None, subject: Any = None, qualification_level: Any = None) -> st.OCRQualSpec:
    """Extractor `ExtractOCRQualSpec` (source: `british_isles/england/education/curriculum_syllabus.py`, schema: `OCRQualSpec`)."""
    return None

@structured_extractor(
    name="ExtractEdexcelQualSpec",
    output_type=st.EdexcelQualSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the qualification specification from this Edexcel further\n    education document at {{ qualification_level }} level for the subject\n    {{ subject }}.\n\n    Look for:\n    - Specification code (e.g. \'1MA1\' for Edexcel GCSE Maths).\n    - Total marks for the qualification.\n    - Assessment objectives with their weightings.\n    - Component papers count.\n    - First teaching year and last certification year.\n    - Source PDF page count (leave null if extracting from a crawled web\n      page rather than an actual PDF).\n\n    Document text (Edexcel {{ qualification_level }}, subject: {{ subject }}):\n\n    {{ pdf_text }}',
)
def ExtractEdexcelQualSpec(pdf_text: Any = None, subject: Any = None, qualification_level: Any = None) -> st.EdexcelQualSpec:
    """Extractor `ExtractEdexcelQualSpec` (source: `british_isles/england/education/curriculum_syllabus.py`, schema: `EdexcelQualSpec`)."""
    return None

@structured_extractor(
    name="ExtractSQAQualSpec",
    output_type=st.UKQualificationSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the Scottish Qualifications Authority (SQA) qualification specification (National 5, Higher, or Advanced Higher) at {{ qualification_level }} level for subject {{ subject }}.\n\n    Capture course code, SCQF level/credit points, total marks, course assessment components (question papers & coursework/assignment), and first/last assessment years.\n\n    Document text (SQA {{ qualification_level }}, subject: {{ subject }}):\n\n    {{ pdf_text }}',
)
def ExtractSQAQualSpec(pdf_text: Any = None, subject: Any = None, qualification_level: Any = None) -> st.UKQualificationSpec:
    """Extractor `ExtractSQAQualSpec` (source: `british_isles/scotland/education/scots_curriculum.py`, schema: `UKQualificationSpec`)."""
    return ExtractUKQualSpec(pdf_text=pdf_text, board="SQA", subject=subject, qualification_level=qualification_level)

@structured_extractor(
    name="ExtractWJECQualSpec",
    output_type=st.UKQualificationSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the Wales WJEC / CBAC qualification specification (GCSE or AS/A-Level) at {{ qualification_level }} level for subject {{ subject }}.\n\n    Capture specification code, total marks, assessment objectives with weightings, unit/component breakdown, and bilingual Cymraeg/English availability.\n\n    Document text (WJEC {{ qualification_level }}, subject: {{ subject }}):\n\n    {{ pdf_text }}',
)
def ExtractWJECQualSpec(pdf_text: Any = None, subject: Any = None, qualification_level: Any = None) -> st.UKQualificationSpec:
    """Extractor `ExtractWJECQualSpec` (source: `british_isles/wales/education/wjec/syllabus_source.py`, schema: `UKQualificationSpec`)."""
    return ExtractUKQualSpec(pdf_text=pdf_text, board="WJEC", subject=subject, qualification_level=qualification_level)

@structured_extractor(
    name="ExtractCCEAQualSpec",
    output_type=st.UKQualificationSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the Northern Ireland CCEA qualification specification (GCSE or GCE AS/A-Level) at {{ qualification_level }} level for subject {{ subject }}.\n\n    Capture specification code, total marks, assessment objectives with weightings, unit breakdown, and Irish-medium / Ulster-Scots parity metadata.\n\n    Document text (CCEA {{ qualification_level }}, subject: {{ subject }}):\n\n    {{ pdf_text }}',
)
def ExtractCCEAQualSpec(pdf_text: Any = None, subject: Any = None, qualification_level: Any = None) -> st.UKQualificationSpec:
    """Extractor `ExtractCCEAQualSpec` (source: `british_isles/northern_ireland/education/subject_taxonomy.py`, schema: `UKQualificationSpec`)."""
    return ExtractUKQualSpec(pdf_text=pdf_text, board="CCEA", subject=subject, qualification_level=qualification_level)

@structured_extractor(
    name="ExtractUKQualSpec",
    output_type=st.UKQualificationSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the qualification specification from this {{ board }} further education\n    document at {{ qualification_level }} level for the subject {{ subject }}.\n\n    Look for:\n    - Specification code (e.g. \'8035\' for AQA GCSE Maths, \'J560\' for OCR GCSE Maths,\n      \'1MA1\' for Edexcel GCSE Maths).\n    - Total marks for the qualification.\n    - Assessment objectives with their weightings.\n    - Component papers count.\n    - First teaching year and last certification year.\n    - Source PDF page count.\n\n    Document text ({{ board }} {{ qualification_level }}, subject: {{ subject }}):\n\n    {{ pdf_text }}',
)
def ExtractUKQualSpec(pdf_text: Any = None, board: Any = None, subject: Any = None, qualification_level: Any = None) -> st.UKQualificationSpec:
    """Extractor `ExtractUKQualSpec` (source: `british_isles/england/education/curriculum_syllabus.py`, schema: `UKQualificationSpec`)."""
    return None

@structured_extractor(
    name="Run4PathEnsemble",
    output_type=st.EnsembleConsensus,
    client='Primary',
    prompt_template='',
)
def Run4PathEnsemble(pdf_text: Any = None) -> st.EnsembleConsensus:
    """Extractor `Run4PathEnsemble` (source: `british_isles/england/education/ensembled_extraction.py`, schema: `EnsembleConsensus`)."""
    return None

@structured_extractor(
    name="ExtractEnglandStructuredPath",
    output_type=st.EnsemblePathOutput,
    client='BIEPV3Extract',
    prompt_template='You are Path 1 (Pydantic structured LLM path) of the 4-path OCR ensemble for an England qualification specification (AQA / OCR / Pearson Edexcel).\n\n    Extract the qualification specification from the PDF text below and return an `EnsemblePathOutput` with:\n    - path: "pydantic"\n    - raw_response: JSON-serialised qualification specification\n    - confidence_score: 0.0-1.0 (-1.0 if indeterminate)\n    - schema_valid: true when all required specification fields are present\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractEnglandStructuredPath(pdf_text: Any = None) -> st.EnsemblePathOutput:
    """Extractor `ExtractEnglandStructuredPath` (source: `british_isles/england/education/ensembled_extraction.py`, schema: `EnsemblePathOutput`)."""
    return None

@structured_extractor(
    name="ExtractEnglandUnstractPath",
    output_type=st.EnsemblePathOutput,
    client='UnstractEnsembleClient',
    prompt_template='You are Path 2 (Unstract document workflow path) of the 4-path OCR ensemble for an England qualification specification.\n\n    Extract structured specification sections, assessment components, and topic weights from the PDF text below:\n    - path: "unstract"\n    - raw_response: JSON-serialised Unstract workflow output\n    - confidence_score: 0.0-1.0\n    - schema_valid: true when workflow extraction succeeds\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractEnglandUnstractPath(pdf_text: Any = None) -> st.EnsemblePathOutput:
    """Extractor `ExtractEnglandUnstractPath` (source: `british_isles/england/education/ensembled_extraction.py`, schema: `EnsemblePathOutput`)."""
    return None

@structured_extractor(
    name="ExtractEnglandDoclingPath",
    output_type=st.EnsemblePathOutput,
    client='DoclingEnsembleClient',
    prompt_template='You are Path 3 (IBM Docling layout & table specialist path) of the 4-path OCR ensemble for an England qualification specification.\n\n    Parse layout blocks, tables, assessment grids, and specification headings from the PDF text below:\n    - path: "docling"\n    - raw_response: JSON-serialised layout-grounded qualification specification\n    - confidence_score: 0.0-1.0\n    - schema_valid: true when table and section hierarchy are intact\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractEnglandDoclingPath(pdf_text: Any = None) -> st.EnsemblePathOutput:
    """Extractor `ExtractEnglandDoclingPath` (source: `british_isles/england/education/ensembled_extraction.py`, schema: `EnsemblePathOutput`)."""
    return None

@structured_extractor(
    name="ExtractEnglandGemma4Path",
    output_type=st.EnsemblePathOutput,
    client='BIEPV3Vision',
    prompt_template='You are Path 4 (Gemma 4 26B-A4B Vision-LM specialist path) of the 4-path OCR ensemble for an England qualification specification.\n\n    Extract the qualification metadata, strands, learning outcomes, and assessment weightings from the PDF text below:\n    - path: "gemma4"\n    - raw_response: JSON-serialised vision-LM specification output\n    - confidence_score: 0.0-1.0\n    - schema_valid: true when required fields validate cleanly\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractEnglandGemma4Path(pdf_text: Any = None) -> st.EnsemblePathOutput:
    """Extractor `ExtractEnglandGemma4Path` (source: `british_isles/england/education/ensembled_extraction.py`, schema: `EnsemblePathOutput`)."""
    return None

@structured_extractor(
    name="ExtractEnglandEnsembleConsensus",
    output_type=st.EnsembleConsensus,
    client='BIEPV3Extract',
    prompt_template='You are the consensus arbiter for the England 4-path OCR/VLM ensemble.\n\n    Evaluate the 4 candidate extraction outputs against the source PDF text and select the highest-fidelity canonical `EnsembleConsensus`:\n    - Pydantic output: {{ structured_output }}\n    - Unstract JSON: {{ unstract_json }}\n    - Docling response: {{ docling_response }}\n    - Gemma 4 Vision response: {{ gemma4_response }}\n    - Subject hint: {{ subject }}\n\n    Populate `ragas_voted_path`, `ragas_score` (0.0-1.0), `voted_output` (canonical JSON), and `voted_canonical_id`.\n\n    \n\n    SOURCE PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractEnglandEnsembleConsensus(pdf_text: Any = None, structured_output: Any = None, unstract_json: Any = None, docling_response: Any = None, gemma4_response: Any = None, subject: Any = None) -> st.EnsembleConsensus:
    """Extractor `ExtractEnglandEnsembleConsensus` (source: `british_isles/england/education/ensembled_extraction.py`, schema: `EnsembleConsensus`)."""
    return None

@structured_extractor(
    name="ExtractAQAExamPaper",
    output_type=st.AQAExamPaper,
    client='ExtractEn',
    prompt_template='You are extracting the structure of an AQA GCSE/A-Level exam paper\n    for the subject {{ subject }} ({{ qualification_level }} level) from\n    the document text below.\n\n    Extract:\n    - board: AQA.\n    - qualification_level: the QualificationLevel matching\n      {{ qualification_level }}.\n    - subject: the subject slug; use {{ subject }} if given, otherwise\n      infer it from the paper header.\n    - paper_code: the paper code (e.g. "8035/1F"); read it from the\n      header if present, otherwise "".\n    - language: the paper\'s language (typically "en"); null if not stated.\n    - level: "foundation" or "higher" as stated on the paper.\n    - year: the exam year; use {{ year }} if given, otherwise read it\n      from the header.\n    - source_pdf: the PDF filename if it appears in the text; otherwise "".\n    - total_pages: the PDF page count if stated in the text; otherwise\n      estimate from the text length in hundreds of words per page (best\n      effort — never leave this unset).\n    - total_marks: the sum of all allocated marks across the paper.\n    - duration_minutes: the stated exam duration in minutes; null if not\n      stated.\n    - has_formula_sheet / has_data_booklet: true if the paper references\n      a formula sheet / data booklet.\n    - sections: every exam section, each with its section_id,\n      section_name, instructions (null if none), total_marks, and the\n      full list of questions (q_id, part, text_en, question_type, marks,\n      related_lo_id, related_specification_ao — null if not determinable).\n\n    Count marks and questions carefully from the actual text; do not\n    invent questions. Output exactly one complete JSON object. Never use\n    ellipses (...) or comments; list every section and every question in\n    full with all of its sub-parts, however long the list is.\n\n    Document text (subject: {{ subject }}, qualification_level: {{ qualification_level }}, year: {{ year }}):\n\n    {{ pdf_text }}',
)
def ExtractAQAExamPaper(pdf_text: Any = None, subject: Any = None, qualification_level: Any = None, year: Any = None) -> st.AQAExamPaper:
    """Extractor `ExtractAQAExamPaper` (source: `british_isles/england/education/exam_paper_layout.py`, schema: `AQAExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractEnglandCanonicalQualSpec",
    output_type=st.EnglandCanonicalQualSpec,
    client='Primary',
    prompt_template='Extract the England {{ board }} {{ qual_level }} qualification specification, spec code, Assessment Objectives (AO1-AO4),\n    paper components, and topic modules.\n\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractEnglandCanonicalQualSpec(text: Any = None, board: Any = None, qual_level: Any = None, source_url: Any = None) -> st.EnglandCanonicalQualSpec:
    """Extractor `ExtractEnglandCanonicalQualSpec` (source: `british_isles/england/education/gcse_a_level_canonical.py`, schema: `EnglandCanonicalQualSpec`)."""
    return None

@structured_extractor(
    name="ExtractAQAMarkingScheme",
    output_type=st.AQAMarkingScheme,
    client='ExtractEn',
    prompt_template='You are extracting the grade-boundary / marking guidance for an AQA\n    GCSE/A-Level {{ subject }} qualification ({{ qualification_level }}\n    level) from the document text below.\n\n    Extract:\n    - board: AQA.\n    - qualification_level: the QualificationLevel matching\n      {{ qualification_level }}.\n    - subject: the subject slug; use {{ subject }} if given, otherwise\n      infer it from the document title.\n    - grade_boundaries: every grade boundary stated in the text, each\n      with its grade (a GCSEGrade value like "GRADE_9".."GRADE_1" for\n      GCSE, or an ALevelGrade value like "A_STAR".."U" for A-Level —\n      choose the scheme matching {{ qualification_level }}),\n      raw_mark_min, raw_mark_max, and ums_mark (null if the board\n      doesn\'t publish UMS for this qualification).\n    - component_weights: the per-component weighting percentages, in\n      the order the components are listed in the text.\n    - source_pdf: the PDF filename if it appears in the text; otherwise "".\n    - source_pages: the PDF page count if stated; otherwise estimate\n      from text length (never leave unset).\n    - year: the year the grade boundaries apply to; null if not stated.\n\n    Extract only what is actually present in the text; do not invent\n    boundaries. Output exactly one complete JSON object. Never use\n    ellipses (...) or comments; list every grade_boundary in full.\n\n    Document text (subject: {{ subject }}, qualification_level: {{ qualification_level }}):\n\n    {{ pdf_text }}',
)
def ExtractAQAMarkingScheme(pdf_text: Any = None, subject: Any = None, qualification_level: Any = None) -> st.AQAMarkingScheme:
    """Extractor `ExtractAQAMarkingScheme` (source: `british_isles/england/education/marking_scheme.py`, schema: `AQAMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractEnglandPrimaryCurriculum",
    output_type=st.EnglandPrimaryCurriculumSpec,
    client='Primary',
    prompt_template='Extract the England DfE EYFS / Key Stage 1 / Key Stage 2 statutory National Curriculum Programme of Study,\n    preserving year-group statutory requirements and non-statutory notes.\n\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractEnglandPrimaryCurriculum(text: Any = None, source_url: Any = None) -> st.EnglandPrimaryCurriculumSpec:
    """Extractor `ExtractEnglandPrimaryCurriculum` (source: `british_isles/england/education/primary_eyfs_ks1_ks2.py`, schema: `EnglandPrimaryCurriculumSpec`)."""
    return None

@structured_extractor(
    name="ExtractEnglandKS2SATsPaper",
    output_type=st.EnglandKS2SATsAssessmentPaper,
    client='Primary',
    prompt_template='Extract the Standards and Testing Agency (STA) England Key Stage 2 SATs test paper metadata and content domain codes ({{ exam_year }}).\n\n    Text:\n    {{ text }}',
)
def ExtractEnglandKS2SATsPaper(text: Any = None, exam_year: Any = None) -> st.EnglandKS2SATsAssessmentPaper:
    """Extractor `ExtractEnglandKS2SATsPaper` (source: `british_isles/england/education/primary_eyfs_ks1_ks2.py`, schema: `EnglandKS2SATsAssessmentPaper`)."""
    return None

@structured_extractor(
    name="ExtractEnglandKS3Curriculum",
    output_type=st.EnglandKS3CurriculumSpec,
    client='Primary',
    prompt_template='Extract the England DfE Key Stage 3 (Years 7-9) statutory National Curriculum specification and GCSE progression links.\n\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractEnglandKS3Curriculum(text: Any = None, source_url: Any = None) -> st.EnglandKS3CurriculumSpec:
    """Extractor `ExtractEnglandKS3Curriculum` (source: `british_isles/england/education/secondary_ks3.py`, schema: `EnglandKS3CurriculumSpec`)."""
    return None

@structured_extractor(
    name="ExtractEnglandSubjectSpec",
    output_type=st.ENSubjectSpec,
    client='BIEPV3Extract',
    prompt_template='You are an expert UK/England curriculum specification analyst (DfE, Ofqual, AQA, OCR, Pearson Edexcel).\n    Extract a structured `ENSubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the official specification PDF text below.\n\n    Source URL: {{ source_url }}\n\n    Capture:\n    - Exact qualification `display_name`, `award_descriptor` (e.g. GCSE 9-1 or A-Level A*-E), and `year`\n    - Official `descriptor_vocabulary`, `key_competencies` (Assessment Objectives AO1..AOn), `strands`, and `learning_outcomes`\n    - Only facts grounded directly in the specification text.\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractEnglandSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.ENSubjectSpec:
    """Extractor `ExtractEnglandSubjectSpec` (source: `british_isles/england/education/subject_spec_extraction.py`, schema: `ENSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractEnglandEducationDocument",
    output_type=st.EnglandEducationDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractEnglandEducationDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.EnglandEducationDocument:
    """Extractor `ExtractEnglandEducationDocument` (source: `british_isles/england/education.py`, schema: `EnglandEducationDocument`)."""
    return None

@structured_extractor(
    name="ExtractEnglandLawDocument",
    output_type=st.EnglandLawDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractEnglandLawDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.EnglandLawDocument:
    """Extractor `ExtractEnglandLawDocument` (source: `british_isles/england/law.py`, schema: `EnglandLawDocument`)."""
    return None

@structured_extractor(
    name="ExtractEnglandMedicineDocument",
    output_type=st.EnglandMedicineDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractEnglandMedicineDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.EnglandMedicineDocument:
    """Extractor `ExtractEnglandMedicineDocument` (source: `british_isles/england/medicine.py`, schema: `EnglandMedicineDocument`)."""
    return None

@structured_extractor(
    name="ExtractGuernseySubjectSpec",
    output_type=st.GGSubjectSpec,
    client='BIEPV3Extract',
    prompt_template='You are an expert Bailiwick of Guernsey curriculum analyst.\n    Extract a structured `GGSubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the specification PDF text below.\n\n    Source URL: {{ source_url }}\n\n    Capture exact `display_name`, Guernésiais/French `display_name_local` if present, `award_descriptor`, `descriptor_vocabulary`, `key_competencies`, `strands`, and `learning_outcomes`.\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractGuernseySubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.GGSubjectSpec:
    """Extractor `ExtractGuernseySubjectSpec` (source: `british_isles/guernsey/education/subject_spec_extraction.py`, schema: `GGSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractGuernseySyllabus",
    output_type=st.GuernseySyllabusSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the structured syllabus data from this Guernsey (States of\n    Guernsey Education Services) PDF specification for the subject\n    {{ subject }} at the {{ level }} level. Flag whether the\n    qualification is a Guernsey local qualification via the\n    is_local_qualification field.\n\n    PDF text:\n    {{ pdf_text }}',
)
def ExtractGuernseySyllabus(pdf_text: Any = None, subject: Any = None, level: Any = None) -> st.GuernseySyllabusSpec:
    """Extractor `ExtractGuernseySyllabus` (source: `british_isles/guernsey/education/subject_taxonomy.py`, schema: `GuernseySyllabusSpec`)."""
    return None

@structured_extractor(
    name="ExtractGuernseyEducationDocument",
    output_type=st.GuernseyEducationDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        island: {{ island }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractGuernseyEducationDocument(island: Any = None, language: Any = None, text: Any = None) -> st.GuernseyEducationDocument:
    """Extractor `ExtractGuernseyEducationDocument` (source: `british_isles/guernsey/education.py`, schema: `GuernseyEducationDocument`)."""
    return None

@structured_extractor(
    name="ExtractGuernseyLawDocument",
    output_type=st.GuernseyLawDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        island: {{ island }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractGuernseyLawDocument(island: Any = None, language: Any = None, text: Any = None) -> st.GuernseyLawDocument:
    """Extractor `ExtractGuernseyLawDocument` (source: `british_isles/guernsey/law.py`, schema: `GuernseyLawDocument`)."""
    return None

@structured_extractor(
    name="ExtractIsleOfManSubjectSpec",
    output_type=st.IMSubjectSpec,
    client='BIEPV3Extract',
    prompt_template='You are an expert Isle of Man Department of Education, Sport and Culture (DESC) curriculum analyst.\n    Extract a structured `IMSubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the official specification PDF text below.\n\n    Source URL: {{ source_url }}\n\n    Capture:\n    - Exact `display_name`, Gaelg `display_name_local` (when Manx Gaelic content is present), `award_descriptor`, and `year`\n    - `descriptor_vocabulary`, `key_competencies`, `strands`, `learning_outcomes`, and `manx_overlay` if Bunscoill Ghaelgagh / Gaelg terminology appears.\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractIsleOfManSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.IMSubjectSpec:
    """Extractor `ExtractIsleOfManSubjectSpec` (source: `british_isles/isle_of_man/education/subject_spec_extraction.py`, schema: `IMSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractIsleOfManSyllabus",
    output_type=st.IsleOfManSyllabusSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the structured syllabus data from this Isle of Man\n    (Department of Education, Sport and Culture) PDF specification\n    for the subject {{ subject }} at the {{ level }} level. Flag\n    whether the subject is the Manx Gaelic language GCSE via the\n    has_manx_language field.\n\n    PDF text:\n    {{ pdf_text }}',
)
def ExtractIsleOfManSyllabus(pdf_text: Any = None, subject: Any = None, level: Any = None) -> st.IsleOfManSyllabusSpec:
    """Extractor `ExtractIsleOfManSyllabus` (source: `british_isles/isle_of_man/education/subject_taxonomy.py`, schema: `IsleOfManSyllabusSpec`)."""
    return None

@structured_extractor(
    name="ExtractIsleOfManEducationDocument",
    output_type=st.IsleOfManEducationDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        island: {{ island }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractIsleOfManEducationDocument(island: Any = None, language: Any = None, text: Any = None) -> st.IsleOfManEducationDocument:
    """Extractor `ExtractIsleOfManEducationDocument` (source: `british_isles/isle_of_man/education.py`, schema: `IsleOfManEducationDocument`)."""
    return None

@structured_extractor(
    name="ExtractIsleOfManLawDocument",
    output_type=st.IsleOfManLawDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        island: {{ island }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractIsleOfManLawDocument(island: Any = None, language: Any = None, text: Any = None) -> st.IsleOfManLawDocument:
    """Extractor `ExtractIsleOfManLawDocument` (source: `british_isles/isle_of_man/law.py`, schema: `IsleOfManLawDocument`)."""
    return None

@structured_extractor(
    name="ExtractJerseySubjectSpec",
    output_type=st.JESubjectSpec,
    client='BIEPV3Extract',
    prompt_template='You are an expert Bailiwick of Jersey (Children, Young People, Education and Skills — CYPES) curriculum analyst.\n    Extract a structured `JESubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the specification PDF text below.\n\n    Source URL: {{ source_url }}\n\n    Capture exact `display_name`, Jèrriais/French `display_name_local` if present, `award_descriptor`, `descriptor_vocabulary`, `key_competencies`, `strands`, and `learning_outcomes`.\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractJerseySubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.JESubjectSpec:
    """Extractor `ExtractJerseySubjectSpec` (source: `british_isles/jersey/education/subject_spec_extraction.py`, schema: `JESubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractJerseySyllabus",
    output_type=st.JerseySyllabusSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the structured syllabus data from this Jersey (States of\n    Jersey Education Department) PDF specification for the subject\n    {{ subject }} at the {{ level }} level. Flag whether the\n    qualification is a French Baccalauréat via the is_french_bac field.\n\n    PDF text:\n    {{ pdf_text }}',
)
def ExtractJerseySyllabus(pdf_text: Any = None, subject: Any = None, level: Any = None) -> st.JerseySyllabusSpec:
    """Extractor `ExtractJerseySyllabus` (source: `british_isles/jersey/education/subject_taxonomy.py`, schema: `JerseySyllabusSpec`)."""
    return None

@structured_extractor(
    name="ExtractJerseyEducationDocument",
    output_type=st.JerseyEducationDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        island: {{ island }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractJerseyEducationDocument(island: Any = None, language: Any = None, text: Any = None) -> st.JerseyEducationDocument:
    """Extractor `ExtractJerseyEducationDocument` (source: `british_isles/jersey/education.py`, schema: `JerseyEducationDocument`)."""
    return None

@structured_extractor(
    name="ExtractJerseyLawDocument",
    output_type=st.JerseyLawDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        island: {{ island }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractJerseyLawDocument(island: Any = None, language: Any = None, text: Any = None) -> st.JerseyLawDocument:
    """Extractor `ExtractJerseyLawDocument` (source: `british_isles/jersey/law.py`, schema: `JerseyLawDocument`)."""
    return None

@structured_extractor(
    name="ExtractNIGaeloideachasCurriculum",
    output_type=st.NIGaeloideachasSpec,
    client='Primary',
    prompt_template='Extract the Northern Ireland Irish-medium (Gaelscolaíocht / Comhairle na Gaelscolaíochta / CCEA) curriculum resource.\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractNIGaeloideachasCurriculum(text: Any = None, source_url: Any = None) -> st.NIGaeloideachasSpec:
    """Extractor `ExtractNIGaeloideachasCurriculum` (source: `british_isles/northern_ireland/education/gaeloideachas_and_ulster_scots.py`, schema: `NIGaeloideachasSpec`)."""
    return None

@structured_extractor(
    name="ExtractNIUlsterScotsResource",
    output_type=st.NIUlsterScotsCurriculumResource,
    client='Primary',
    prompt_template='Extract the Northern Ireland Ulster-Scots (Ullans) educational curriculum, vocabulary, literature, and cultural heritage resource.\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractNIUlsterScotsResource(text: Any = None, source_url: Any = None) -> st.NIUlsterScotsCurriculumResource:
    """Extractor `ExtractNIUlsterScotsResource` (source: `british_isles/northern_ireland/education/gaeloideachas_and_ulster_scots.py`, schema: `NIUlsterScotsCurriculumResource`)."""
    return None

@structured_extractor(
    name="ExtractNIPrimaryCurriculum",
    output_type=st.NIPrimaryCurriculumSpec,
    client='Primary',
    prompt_template='Extract the Northern Ireland CCEA Primary Curriculum specification (Foundation Stage, Key Stage 1, Key Stage 2)\n    across English-medium and/or Irish-medium (Curaclam Thuaisceart Éireann).\n\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractNIPrimaryCurriculum(text: Any = None, source_url: Any = None) -> st.NIPrimaryCurriculumSpec:
    """Extractor `ExtractNIPrimaryCurriculum` (source: `british_isles/northern_ireland/education/primary_foundation_ks1_ks2.py`, schema: `NIPrimaryCurriculumSpec`)."""
    return None

@structured_extractor(
    name="ExtractNIKS3Curriculum",
    output_type=st.NIKS3SubjectSpec,
    client='Primary',
    prompt_template='Extract the Northern Ireland CCEA Key Stage 3 (Years 8-10) statutory post-primary curriculum specification.\n\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractNIKS3Curriculum(text: Any = None, source_url: Any = None) -> st.NIKS3SubjectSpec:
    """Extractor `ExtractNIKS3Curriculum` (source: `british_isles/northern_ireland/education/secondary_ks3_ccea.py`, schema: `NIKS3SubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractNorthernIrelandSubjectSpec",
    output_type=st.NISubjectSpec,
    client='BIEPV3Extract',
    prompt_template='You are an expert Northern Ireland CCEA curriculum analyst (covering English-medium, Irish-medium Gaeloideachas, and Ulster-Scots heritage strands).\n    Extract a structured `NISubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the official CCEA specification PDF text below.\n\n    Source URL: {{ source_url }}\n\n    Capture:\n    - Exact `display_name`, Irish `display_name_ga` (preserving síneadh fadas áéíóúÁÉÍÓÚ), `award_descriptor`, and `year`\n    - `descriptor_vocabulary`, `key_competencies`, `strands`, `learning_outcomes`, and `gaeltacht_overlay` when Irish-medium or Ulster-Scots content is present.\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractNorthernIrelandSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.NISubjectSpec:
    """Extractor `ExtractNorthernIrelandSubjectSpec` (source: `british_isles/northern_ireland/education/subject_spec_extraction.py`, schema: `NISubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractCCEASyllabus",
    output_type=st.CCEASyllabusSpec,
    client='Primary',
    prompt_template='Extract the Northern Ireland CCEA {{ level }} qualification specification for {{ subject }}.\n    Source URL: {{ source_url }}\n    Text:\n    {{ pdf_text }}',
)
def ExtractCCEASyllabus(pdf_text: Any = None, subject: Any = None, level: Any = None, source_url: Any = None) -> st.CCEASyllabusSpec:
    """Extractor `ExtractCCEASyllabus` (source: `british_isles/northern_ireland/education/subject_taxonomy.py`, schema: `CCEASyllabusSpec`)."""
    return None

@structured_extractor(
    name="ExtractNorthernIrelandExamPaper",
    output_type=st.NorthernIrelandExamPaper,
    client='Primary',
    prompt_template='Extract the Northern Ireland (CCEA) examination paper structure (`NorthernIrelandExamPaper`) for `{{ subject }}` at `{{ level }}` level, including paper code, exam year, duration in minutes, total marks, and all sections/questions with topic and AO mappings.\n\n    PDF text:\n    {{ pdf_text }}',
)
def ExtractNorthernIrelandExamPaper(pdf_text: Any = None, subject: Any = None, level: Any = None) -> st.NorthernIrelandExamPaper:
    """Extractor `ExtractNorthernIrelandExamPaper` (source: `british_isles/northern_ireland/education/subject_taxonomy.py`, schema: `NorthernIrelandExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractCCEAMarkingScheme",
    output_type=st.CCEAMarkingScheme,
    client='Primary',
    prompt_template='Extract the Northern Ireland CCEA marking scheme for {{ subject }} ({{ level }}, {{ exam_year }}).\n    Text:\n    {{ pdf_text }}',
)
def ExtractCCEAMarkingScheme(pdf_text: Any = None, subject: Any = None, level: Any = None, exam_year: Any = None) -> st.CCEAMarkingScheme:
    """Extractor `ExtractCCEAMarkingScheme` (source: `british_isles/northern_ireland/education/subject_taxonomy.py`, schema: `CCEAMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractNorthernIrelandEducationDocument",
    output_type=st.NorthernIrelandEducationDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractNorthernIrelandEducationDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.NorthernIrelandEducationDocument:
    """Extractor `ExtractNorthernIrelandEducationDocument` (source: `british_isles/northern_ireland/education.py`, schema: `NorthernIrelandEducationDocument`)."""
    return None

@structured_extractor(
    name="ExtractNorthernIrelandLawDocument",
    output_type=st.NorthernIrelandLawDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractNorthernIrelandLawDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.NorthernIrelandLawDocument:
    """Extractor `ExtractNorthernIrelandLawDocument` (source: `british_isles/northern_ireland/law.py`, schema: `NorthernIrelandLawDocument`)."""
    return None

@structured_extractor(
    name="ExtractNorthernIrelandMedicineDocument",
    output_type=st.NorthernIrelandMedicineDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractNorthernIrelandMedicineDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.NorthernIrelandMedicineDocument:
    """Extractor `ExtractNorthernIrelandMedicineDocument` (source: `british_isles/northern_ireland/medicine.py`, schema: `NorthernIrelandMedicineDocument`)."""
    return None

@structured_extractor(
    name="ExtractNIEducationPolicy",
    output_type=st.NIEducationPolicyExtract,
    client='Primary',
    prompt_template='Extract a structured `NIEducationPolicyExtract` from the Northern Ireland education\n    document below, noting any CCEA stage alignment, SEN / EA Connect requirements,\n    Irish-medium (Gaelscolaíocht) provisions, and NITC 1,265-hour Directed Time impact.\n\n    \n\n    {{ document_text }}',
)
def ExtractNIEducationPolicy(document_text: Any = None) -> st.NIEducationPolicyExtract:
    """Extractor `ExtractNIEducationPolicy` (source: `british_isles/northern_ireland/ni_education_lifecycle.py`, schema: `NIEducationPolicyExtract`)."""
    return None

@structured_extractor(
    name="ExtractBilingualLearningOutcome",
    output_type=st.BilingualLearningOutcomePair,
    client='BIEPV3Extract',
    prompt_template='You are an expert bilingual Republic of Ireland NCCA curriculum terminologist fluent in English and An Caighdeán Oifigiúil Gaeilge.\n\n    Align the parallel English and Irish syllabus text below into a structured `BilingualLearningOutcomePair`.\n    If `ga_text` is empty, derive the canonical Téarma.ie / NCCA Gaeilge translation for `ga_outcome_text` while flagging the appropriate confidence score.\n    Preserve every Irish síneadh fada (`á`, `é`, `í`, `ó`, `ú`, `Á`, `É`, `Í`, `Ó`, `Ú`) accurately.\n\n    English text:\n    {{ en_text }}\n\n    Gaeilge text:\n    {{ ga_text }}',
)
def ExtractBilingualLearningOutcome(en_text: Any = None, ga_text: Any = None) -> st.BilingualLearningOutcomePair:
    """Extractor `ExtractBilingualLearningOutcome` (source: `british_isles/republic_of_ireland/education/_cross/cross_linguistic.py`, schema: `BilingualLearningOutcomePair`)."""
    return None

@structured_extractor(
    name="ExtractCrossLinguisticGA",
    output_type=st.CrossLinguisticGAConceptResult,
    client='BIEPV3Extract',
    prompt_template='You are an expert Irish-language (Gaeilge) curriculum and Téarma.ie lexicographer.\n    Extract the primary academic concept, canonical Gaeilge headword (preserving all síneadh fadas áéíóúÁÉÍÓÚ), English equivalent, grammatical metadata, and related curriculum terms from the Gaeilge text snippet below.\n\n    Gaeilge text:\n    {{ ga_text }}',
)
def ExtractCrossLinguisticGA(ga_text: Any = None) -> st.CrossLinguisticGAConceptResult:
    """Extractor `ExtractCrossLinguisticGA` (source: `british_isles/republic_of_ireland/education/_cross/cross_linguistic.py`, schema: `CrossLinguisticGAConceptResult`)."""
    return None

@structured_extractor(
    name="GetSubjectList",
    output_type=list[st.Subject],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ language }}',
)
def GetSubjectList(language: Any = None) -> list[st.Subject]:
    """Extractor `GetSubjectList` (source: `british_isles/republic_of_ireland/education/_shared/content_types.py`, schema: `Subject[]`)."""
    return None

@structured_extractor(
    name="GetPastPapers",
    output_type=list[st.PastPaperStorage],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    subject: {{ subject }}\nyear_from: {{ year_from }}\nyear_to: {{ year_to }}',
)
def GetPastPapers(subject: Any = None, year_from: Any = None, year_to: Any = None) -> list[st.PastPaperStorage]:
    """Extractor `GetPastPapers` (source: `british_isles/republic_of_ireland/education/_shared/content_types.py`, schema: `PastPaperStorage[]`)."""
    return None

@structured_extractor(
    name="GetMarkingSchemes",
    output_type=list[st.MarkingSchemeShared],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    subject: {{ subject }}\nyear_from: {{ year_from }}\nyear_to: {{ year_to }}',
)
def GetMarkingSchemes(subject: Any = None, year_from: Any = None, year_to: Any = None) -> list[st.MarkingSchemeShared]:
    """Extractor `GetMarkingSchemes` (source: `british_isles/republic_of_ireland/education/_shared/content_types.py`, schema: `MarkingSchemeShared[]`)."""
    return None

@structured_extractor(
    name="GetPracticeItems",
    output_type=list[st.PracticeItem],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    subject: {{ subject }}\nlo_code: {{ lo_code }}',
)
def GetPracticeItems(subject: Any = None, lo_code: Any = None) -> list[st.PracticeItem]:
    """Extractor `GetPracticeItems` (source: `british_isles/republic_of_ireland/education/_shared/content_types.py`, schema: `PracticeItem[]`)."""
    return None

@structured_extractor(
    name="GetFoundations",
    output_type=list[st.Foundation],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.',
)
def GetFoundations() -> list[st.Foundation]:
    """Extractor `GetFoundations` (source: `british_isles/republic_of_ireland/education/_shared/content_types.py`, schema: `Foundation[]`)."""
    return None

@structured_extractor(
    name="GetNotebooks",
    output_type=list[st.Notebook],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ subject }}',
)
def GetNotebooks(subject: Any = None) -> list[st.Notebook]:
    """Extractor `GetNotebooks` (source: `british_isles/republic_of_ireland/education/_shared/content_types.py`, schema: `Notebook[]`)."""
    return None

@structured_extractor(
    name="ExtractBilingualText",
    output_type=st.BilingualText,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ content }}',
)
def ExtractBilingualText(content: Any = None) -> st.BilingualText:
    """Extractor `ExtractBilingualText` (source: `british_isles/republic_of_ireland/education/_shared/content_types.py`, schema: `BilingualText`)."""
    return None

@structured_extractor(
    name="ExtractStrandGaStatement",
    output_type=list[str],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ paragraph }}',
)
def ExtractStrandGaStatement(paragraph: Any = None) -> list[str]:
    """Extractor `ExtractStrandGaStatement` (source: `british_isles/republic_of_ireland/education/_shared/content_types.py`, schema: `string[]`)."""
    return None

@structured_extractor(
    name="ExtractCurriculumSpecification",
    output_type=st.CurriculumSpecification,
    client='BIEPV3Extract',
    prompt_template='You are an expert Republic of Ireland NCCA curriculum analyst.\n    Extract a complete `CurriculumSpecification` for subject `{{ subject }}` (`{{ cycle }}`, language `{{ language }}`) from the specification document below, including all strands, coded learning outcomes, key skills, and assessment weightings. Preserve Irish síneadh fadas (áéíóúÁÉÍÓÚ) wherever Gaeilge text appears.\n\n    \n\n    DOCUMENT TEXT:\n    {{ document_text }}',
)
def ExtractCurriculumSpecification(document_text: Any = None, subject: Any = None, cycle: Any = None, language: Any = None) -> st.CurriculumSpecification:
    """Extractor `ExtractCurriculumSpecification` (source: `british_isles/republic_of_ireland/education/_shared/curriculum_relationships.py`, schema: `CurriculumSpecification`)."""
    return None

@structured_extractor(
    name="ExtractExamPaperStructure",
    output_type=st.ExamPaper,
    client='BIEPV3Extract',
    prompt_template='You are an expert State Examinations Commission (SEC) examination paper analyst.\n    Extract the complete `ExamPaper` structure (sections, numbered questions, sub-parts, mark allocations, choice rules, and mapped learning outcome codes) for `{{ subject }}` ({{ year }}, {{ level }}, Paper {{ paper_number }}).\n\n    \n\n    DOCUMENT TEXT:\n    {{ document_text }}',
)
def ExtractExamPaperStructure(document_text: Any = None, subject: Any = None, year: Any = None, level: Any = None, paper_number: Any = None) -> st.ExamPaper:
    """Extractor `ExtractExamPaperStructure` (source: `british_isles/republic_of_ireland/education/_shared/curriculum_relationships.py`, schema: `ExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractMarkingScheme",
    output_type=st.MarkingScheme,
    client='BIEPV3Extract',
    prompt_template='You are an expert State Examinations Commission (SEC) Chief Examiner marking-scheme analyst.\n    Extract the structured `MarkingScheme` (general marking guidelines, per-question mark breakdowns, partial credit rules, and acceptable alternative solutions) for `{{ subject }}` ({{ year }}, {{ level }}).\n\n    \n\n    DOCUMENT TEXT:\n    {{ document_text }}',
)
def ExtractMarkingScheme(document_text: Any = None, subject: Any = None, year: Any = None, level: Any = None) -> st.MarkingScheme:
    """Extractor `ExtractMarkingScheme` (source: `british_isles/republic_of_ireland/education/_shared/curriculum_relationships.py`, schema: `MarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractExaminerReportInsights",
    output_type=st.ExaminerReport,
    client='BIEPV3Extract',
    prompt_template='You are an expert SEC Chief Examiner report analyst.\n    Extract a structured `ExaminerReport` for `{{ subject }}` ({{ year }}, {{ level }}), capturing overall commentary, candidate performance trends, statistical grade distributions, per-question common errors, exemplar responses, and pedagogical recommendations.\n\n    \n\n    DOCUMENT TEXT:\n    {{ document_text }}',
)
def ExtractExaminerReportInsights(document_text: Any = None, subject: Any = None, year: Any = None, level: Any = None) -> st.ExaminerReport:
    """Extractor `ExtractExaminerReportInsights` (source: `british_isles/republic_of_ireland/education/_shared/curriculum_relationships.py`, schema: `ExaminerReport`)."""
    return None

@structured_extractor(
    name="MapOutcomesToExamQuestions",
    output_type=list[st.OutcomeQuestionMapping],
    client='BIEPV3Extract',
    prompt_template='Map each NCCA curriculum `LearningOutcome` to the primary and secondary examination questions that assess it in the provided `ExamPaper`, assigning a calibrated confidence score in [0.0, 1.0] and concise pedagogical rationale.\n\n    Learning outcomes:\n    {{ learning_outcomes }}\n\n    Exam paper:\n    {{ exam_paper }}',
)
def MapOutcomesToExamQuestions(learning_outcomes: Any = None, exam_paper: Any = None) -> list[st.OutcomeQuestionMapping]:
    """Extractor `MapOutcomesToExamQuestions` (source: `british_isles/republic_of_ireland/education/_shared/curriculum_relationships.py`, schema: `OutcomeQuestionMapping[]`)."""
    return None

@structured_extractor(
    name="ExtractLearningOutcomeRelationships",
    output_type=st.RelationshipExtractionResult,
    client='ExtractEn',
    prompt_template='Analyze the pedagogical relationships (prerequisite, builds-on, cross-curricular equivalence, or application) between `source_outcome` and `target_outcomes` within `{{ subject_context }}`.\n\n    source_outcome: {{ source_outcome }}\n    target_outcomes: {{ target_outcomes }}',
)
def ExtractLearningOutcomeRelationships(source_outcome: Any = None, target_outcomes: Any = None, subject_context: Any = None) -> st.RelationshipExtractionResult:
    """Extractor `ExtractLearningOutcomeRelationships` (source: `british_isles/republic_of_ireland/education/_shared/curriculum_relationships.py`, schema: `RelationshipExtractionResult`)."""
    return None

@structured_extractor(
    name="ExtractSkillsFromOutcome",
    output_type=st.SkillExtractionResult,
    client='ExtractEn',
    prompt_template='Extract the cognitive, procedural, and key curriculum skills developed and assessed by `outcome` within `{{ curriculum_context }}`.\n\n    outcome: {{ outcome }}',
)
def ExtractSkillsFromOutcome(outcome: Any = None, curriculum_context: Any = None) -> st.SkillExtractionResult:
    """Extractor `ExtractSkillsFromOutcome` (source: `british_isles/republic_of_ireland/education/_shared/curriculum_relationships.py`, schema: `SkillExtractionResult`)."""
    return None

@structured_extractor(
    name="ExtractCurriculumFromDocument",
    output_type=st.ExtractedCurriculumDocument,
    client='ExtractEn',
    prompt_template='Extract all structured curriculum sections and coded `LearningOutcome` records for `{{ subject }}` at level `{{ level }}` from the document below.\n\n    \n\n    DOCUMENT TEXT:\n    {{ document_text }}',
)
def ExtractCurriculumFromDocument(document_text: Any = None, subject: Any = None, level: Any = None) -> st.ExtractedCurriculumDocument:
    """Extractor `ExtractCurriculumFromDocument` (source: `british_isles/republic_of_ireland/education/_shared/curriculum_relationships.py`, schema: `ExtractedCurriculumDocument`)."""
    return None

@structured_extractor(
    name="IdentifyPrerequisiteChain",
    output_type=list[st.LearningOutcome],
    client='ExtractEn',
    prompt_template='Identify the ordered prerequisite chain of up to `{{ max_depth }}` foundational learning outcomes from `available_outcomes` required before mastering `target_outcome`.\n\n    target_outcome: {{ target_outcome }}\n    available_outcomes: {{ available_outcomes }}',
)
def IdentifyPrerequisiteChain(target_outcome: Any = None, available_outcomes: Any = None, max_depth: Any = None) -> list[st.LearningOutcome]:
    """Extractor `IdentifyPrerequisiteChain` (source: `british_isles/republic_of_ireland/education/_shared/curriculum_relationships.py`, schema: `LearningOutcome[]`)."""
    return None

@structured_extractor(
    name="RenderConceptMap",
    output_type=st.DiagramPayload,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    subject: {{ subject }}\nlanguage: {{ language }}\nsyllabus_topics_json: {{ syllabus_topics_json }}\npast_papers_json: {{ past_papers_json }}\nmarking_schemes_json: {{ marking_schemes_json }}\nfive_key_competencies_json: {{ five_key_competencies_json }}',
)
def RenderConceptMap(subject: Any = None, language: Any = None, syllabus_topics_json: Any = None, past_papers_json: Any = None, marking_schemes_json: Any = None, five_key_competencies_json: Any = None) -> st.DiagramPayload:
    """Extractor `RenderConceptMap` (source: `british_isles/republic_of_ireland/education/_shared/diagram_renderer.py`, schema: `DiagramPayload`)."""
    return None

@structured_extractor(
    name="RenderTopicHeatmap",
    output_type=st.DiagramPayload,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    subject: {{ subject }}\nlanguage: {{ language }}\npast_papers_json: {{ past_papers_json }}\nyear_range: {{ year_range }}',
)
def RenderTopicHeatmap(subject: Any = None, language: Any = None, past_papers_json: Any = None, year_range: Any = None) -> st.DiagramPayload:
    """Extractor `RenderTopicHeatmap` (source: `british_isles/republic_of_ireland/education/_shared/diagram_renderer.py`, schema: `DiagramPayload`)."""
    return None

@structured_extractor(
    name="RenderPCLMFlow",
    output_type=st.DiagramPayload,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    subject: {{ subject }}\nlanguage: {{ language }}\nmarking_scheme_json: {{ marking_scheme_json }}\npaper: {{ paper }}\nyear: {{ year }}',
)
def RenderPCLMFlow(subject: Any = None, language: Any = None, marking_scheme_json: Any = None, paper: Any = None, year: Any = None) -> st.DiagramPayload:
    """Extractor `RenderPCLMFlow` (source: `british_isles/republic_of_ireland/education/_shared/diagram_renderer.py`, schema: `DiagramPayload`)."""
    return None

@structured_extractor(
    name="RenderQuestionSankey",
    output_type=st.DiagramPayload,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    subject: {{ subject }}\nlanguage: {{ language }}\npast_papers_json: {{ past_papers_json }}\nyear_range: {{ year_range }}',
)
def RenderQuestionSankey(subject: Any = None, language: Any = None, past_papers_json: Any = None, year_range: Any = None) -> st.DiagramPayload:
    """Extractor `RenderQuestionSankey` (source: `british_isles/republic_of_ireland/education/_shared/diagram_renderer.py`, schema: `DiagramPayload`)."""
    return None

@structured_extractor(
    name="ExtractAllPdfMetadata",
    output_type=list[st.DocumentMetadata],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_markdown: {{ page_markdown }}\npdf_urls: {{ pdf_urls }}',
)
def ExtractAllPdfMetadata(page_markdown: Any = None, pdf_urls: Any = None) -> list[st.DocumentMetadata]:
    """Extractor `ExtractAllPdfMetadata` (source: `british_isles/republic_of_ireland/education/_shared/document_metadata.py`, schema: `DocumentMetadata[]`)."""
    return None

@structured_extractor(
    name="ExtractCurriculumExtraction",
    output_type=st.CurriculumExtraction,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ pdf_text }}',
)
def ExtractCurriculumExtraction(pdf_text: Any = None) -> st.CurriculumExtraction:
    """Extractor `ExtractCurriculumExtraction` (source: `british_isles/republic_of_ireland/education/_shared/document_metadata.py`, schema: `CurriculumExtraction`)."""
    return None

@structured_extractor(
    name="GetEiraicTreasures",
    output_type=st.EiraicTreasures,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ subject }}',
)
def GetEiraicTreasures(subject: Any = None) -> st.EiraicTreasures:
    """Extractor `GetEiraicTreasures` (source: `british_isles/republic_of_ireland/education/_shared/eiraic_treasures.py`, schema: `EiraicTreasures`)."""
    return None

@structured_extractor(
    name="SemanticSearch",
    output_type=list[st.SearchResult],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    query: {{ query }}\nfilters: {{ filters }}',
)
def SemanticSearch(query: Any = None, filters: Any = None) -> list[st.SearchResult]:
    """Extractor `SemanticSearch` (source: `british_isles/republic_of_ireland/education/_shared/semantic_search.py`, schema: `SearchResult[]`)."""
    return None

@structured_extractor(
    name="SemanticSearchTelemetry",
    output_type=st.SearchTelemetry,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    query: {{ query }}\nembedder: {{ embedder }}\ntop_k: {{ top_k }}\nlatency_ms: {{ latency_ms }}\nresult_count: {{ result_count }}\ncache_hit: {{ cache_hit }}\nsearch_id: {{ search_id }}',
)
def SemanticSearchTelemetry(query: Any = None, embedder: Any = None, top_k: Any = None, latency_ms: Any = None, result_count: Any = None, cache_hit: Any = None, search_id: Any = None) -> st.SearchTelemetry:
    """Extractor `SemanticSearchTelemetry` (source: `british_isles/republic_of_ireland/education/_shared/semantic_search.py`, schema: `SearchTelemetry`)."""
    return None

@structured_extractor(
    name="ExtractStrandFromCatalog",
    output_type=list[st.CurriculumSpecStrand],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ catalog_yaml }}',
)
def ExtractStrandFromCatalog(catalog_yaml: Any = None) -> list[st.CurriculumSpecStrand]:
    """Extractor `ExtractStrandFromCatalog` (source: `british_isles/republic_of_ireland/education/_shared/strand_outcome.py`, schema: `CurriculumSpecStrand[]`)."""
    return None

@structured_extractor(
    name="ExtractSubjectRubric",
    output_type=st.SubjectRubric,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        subject: {{ subject }}\n    level: {{ level }}\n    exam_years: {{ exam_years }}\n\n    \n\n    {{ text }}',
)
def ExtractSubjectRubric(text: Any = None, subject: Any = None, level: Any = None, exam_years: Any = None) -> st.SubjectRubric:
    """Extractor `ExtractSubjectRubric` (source: `british_isles/republic_of_ireland/education/_shared/subject_rubric.py`, schema: `SubjectRubric`)."""
    return None

@structured_extractor(
    name="ScoreEssayAgainstRubric",
    output_type=st.RubricScore,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    essay: {{ essay }}\nsubject: {{ subject }}\nlevel: {{ level }}\nrubric_text: {{ rubric_text }}',
)
def ScoreEssayAgainstRubric(essay: Any = None, subject: Any = None, level: Any = None, rubric_text: Any = None) -> st.RubricScore:
    """Extractor `ScoreEssayAgainstRubric` (source: `british_isles/republic_of_ireland/education/_shared/subject_rubric.py`, schema: `RubricScore`)."""
    return None

@structured_extractor(
    name="CompareMarkingSchemes",
    output_type=st.MarkingSchemeDiff,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    year_a: {{ year_a }}\nyear_b: {{ year_b }}\nscheme_a: {{ scheme_a }}\nscheme_b: {{ scheme_b }}\nsubject: {{ subject }}',
)
def CompareMarkingSchemes(year_a: Any = None, year_b: Any = None, scheme_a: Any = None, scheme_b: Any = None, subject: Any = None) -> st.MarkingSchemeDiff:
    """Extractor `CompareMarkingSchemes` (source: `british_isles/republic_of_ireland/education/_shared/subject_rubric.py`, schema: `MarkingSchemeDiff`)."""
    return None

@structured_extractor(
    name="LazyExtractExamPaper",
    output_type=st.ExamPaper,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        subject: {{ subject }}\n    year: {{ year }}\n    level: {{ level }}\n\n    \n\n    {{ text }}',
)
def LazyExtractExamPaper(text: Any = None, subject: Any = None, year: Any = None, level: Any = None) -> st.ExamPaper:
    """Extractor `LazyExtractExamPaper` (source: `british_isles/republic_of_ireland/education/_shared/subject_rubric.py`, schema: `ExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractNCCAPolicyCriteria",
    output_type=st.NCCAPolicyCriteria,
    client='Primary',
    prompt_template='You are an expert at extracting the official NCCA certification\n    criteria from the canonical 5 NCCA policy PDFs (data/ireland/ncca_policy/).\n    The source is the 5 official NCCA policy documents (SC-L1-L2\n    Programme Statement, key competencies in Senior Cycle, SCR\n    advisory report, online learning environments, online certification\n    + reporting). The subject is {{ subject_slug }} and the stage is\n    {{ stage }}.\n\n    PDF text: {{ pdf_text }}\n\n    Extract:\n    - award_descriptor: the canonical NCCA award descriptor (one of\n      Exceptional, Above expectations, In line with expectations,\n      Below expectations, Far below expectations)\n    - descriptor_vocabulary: the 4-6 canonical descriptors for the stage\n    - key_competencies: the 5 (or 6 with Staying Well) NCCA Key\n      Competencies that apply\n    - policy_citations: every cited page (one per cited quote)',
)
def ExtractNCCAPolicyCriteria(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None) -> st.NCCAPolicyCriteria:
    """Extractor `ExtractNCCAPolicyCriteria` (source: `british_isles/republic_of_ireland/education/certification.py`, schema: `NCCAPolicyCriteria`)."""
    return None

@structured_extractor(
    name="ExtractIrelandJCCBADescriptor",
    output_type=st.IEJCCBASpec,
    client='Primary',
    prompt_template='Extract the NCCA Junior Cycle Classroom-Based Assessment (CBA) guidelines and 4 Features of Quality\n    for subject \'{{ subject_slug }}\'.\n\n    Text:\n    {{ text }}',
)
def ExtractIrelandJCCBADescriptor(text: Any = None, subject_slug: Any = None) -> st.IEJCCBASpec:
    """Extractor `ExtractIrelandJCCBADescriptor` (source: `british_isles/republic_of_ireland/education/junior_cycle/jc_cba_descriptor.py`, schema: `IEJCCBASpec`)."""
    return None

@structured_extractor(
    name="ExtractIrelandJCSyllabus",
    output_type=st.IEJCCurriculumSyllabus,
    client='Primary',
    prompt_template='Extract the Republic of Ireland NCCA Junior Cycle subject specification for \'{{ subject_slug }}\'.\n\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractIrelandJCSyllabus(text: Any = None, subject_slug: Any = None, source_url: Any = None) -> st.IEJCCurriculumSyllabus:
    """Extractor `ExtractIrelandJCSyllabus` (source: `british_isles/republic_of_ireland/education/junior_cycle/jc_curriculum_syllabus.py`, schema: `IEJCCurriculumSyllabus`)."""
    return None

@structured_extractor(
    name="ExtractIrelandJCExamPaper",
    output_type=st.IEJCExamPaper,
    client='Primary',
    prompt_template='Extract the SEC Junior Cycle examination paper structure and question breakdown for \'{{ subject_slug }}\' ({{ exam_year }}).\n\n    Text:\n    {{ text }}',
)
def ExtractIrelandJCExamPaper(text: Any = None, subject_slug: Any = None, exam_year: Any = None) -> st.IEJCExamPaper:
    """Extractor `ExtractIrelandJCExamPaper` (source: `british_isles/republic_of_ireland/education/junior_cycle/jc_exam_paper_layout.py`, schema: `IEJCExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractIrelandJCShortCourse",
    output_type=st.IEJCShortCourseSpec,
    client='Primary',
    prompt_template='Extract the Republic of Ireland NCCA Junior Cycle 100-hour Short Course specification (`IEJCShortCourseSpec`), including canonical `course_code`, bilingual EN/GA titles (preserving síneadh fadas áéíóú), target hours, strands, coded learning outcomes, and Classroom-Based Assessment summary.\n\n    Text:\n    {{ text }}',
)
def ExtractIrelandJCShortCourse(text: Any = None) -> st.IEJCShortCourseSpec:
    """Extractor `ExtractIrelandJCShortCourse` (source: `british_isles/republic_of_ireland/education/junior_cycle/jc_short_course.py`, schema: `IEJCShortCourseSpec`)."""
    return None

@structured_extractor(
    name="ExtractJCSubjectSpec",
    output_type=st.IEJCCurriculumSyllabus,
    client='BIEPV3Extract',
    prompt_template='You are an expert Republic of Ireland NCCA Junior Cycle (Years 1-3, ages 12-15) curriculum extractor.\n    Extract the complete `IEJCCurriculumSyllabus` (strands, coded learning outcomes in EN and GA, 8 Key Skills, SOL1-SOL24 Statements of Learning, CBA 1 & CBA 2 titles, and Assessment Task weighting) from the specification text below.\n\n    File name: {{ file_name }}\n    Subject hint: {{ subject }}\n\n    \n\n    SPECIFICATION TEXT:\n    {{ text }}',
)
def ExtractJCSubjectSpec(text: Any = None, file_name: Any = None, subject: Any = None) -> st.IEJCCurriculumSyllabus:
    """Extractor `ExtractJCSubjectSpec` (source: `british_isles/republic_of_ireland/education/junior_cycle/jc_v3_extractors.py`, schema: `IEJCCurriculumSyllabus`)."""
    return None

@structured_extractor(
    name="ExtractJCCurriculum",
    output_type=st.IEJCCurriculumSyllabus,
    client='BIEPV3Extract',
    prompt_template='Extract the Republic of Ireland NCCA Junior Cycle subject curriculum specification (`IEJCCurriculumSyllabus`) from the document text below, preserving all strand codes, bilingual EN/GA learning outcomes (with síneadh fadas áéíóú), Statements of Learning (SOL1-SOL24), and CBA metadata.\n\n    File name: {{ file_name }}\n    Subject hint: {{ subject }}\n\n    \n\n    SPECIFICATION TEXT:\n    {{ text }}',
)
def ExtractJCCurriculum(text: Any = None, file_name: Any = None, subject: Any = None) -> st.IEJCCurriculumSyllabus:
    """Extractor `ExtractJCCurriculum` (source: `british_isles/republic_of_ireland/education/junior_cycle/jc_v3_extractors.py`, schema: `IEJCCurriculumSyllabus`)."""
    return None

@structured_extractor(
    name="ExtractJCSpec",
    output_type=st.JuniorCycleSubjectSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the structured NCCA `JuniorCycleSubjectSpec` (strands, coded bilingual learning outcomes, and Classroom-Based Assessment tasks) for subject `{{ subject }}` from the specification PDF text below.\n\n    \n\n    SPECIFICATION TEXT:\n    {{ text }}',
)
def ExtractJCSpec(text: Any = None, subject: Any = None) -> st.JuniorCycleSubjectSpec:
    """Extractor `ExtractJCSpec` (source: `british_isles/republic_of_ireland/education/junior_cycle/jc_v3_extractors.py`, schema: `JuniorCycleSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractCBADescriptor",
    output_type=list[st.CBATask],
    client='BIEPV3Extract',
    prompt_template='Extract all NCCA Junior Cycle Classroom-Based Assessment (`CBATask`) definitions and their 4-band Features of Quality (`Exceptional`, `AboveExpectations`, `InLineWithExpectations`, `YetToMeetExpectations`) from the assessment guidelines below.\n\n    Source file: {{ file_name }}\n\n    \n\n    ASSESSMENT GUIDELINES TEXT:\n    {{ text }}',
)
def ExtractCBADescriptor(text: Any = None, file_name: Any = None) -> list[st.CBATask]:
    """Extractor `ExtractCBADescriptor` (source: `british_isles/republic_of_ireland/education/junior_cycle/jc_v3_extractors.py`, schema: `CBATask[]`)."""
    return None

@structured_extractor(
    name="ExtractJCShortCourse",
    output_type=st.IEJCShortCourseSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the NCCA Junior Cycle 100-hour Short Course specification (`IEJCShortCourseSpec`), including strands, learning outcomes, target hours, and Classroom-Based Assessment summary.\n\n    Source file: {{ file_name }}\n    Short course code hint: {{ short_course_code }}\n\n    \n\n    SHORT COURSE TEXT:\n    {{ text }}',
)
def ExtractJCShortCourse(text: Any = None, file_name: Any = None, short_course_code: Any = None) -> st.IEJCShortCourseSpec:
    """Extractor `ExtractJCShortCourse` (source: `british_isles/republic_of_ireland/education/junior_cycle/jc_v3_extractors.py`, schema: `IEJCShortCourseSpec`)."""
    return None

@structured_extractor(
    name="ExtractJCExamPaper",
    output_type=st.IEJCExamPaper,
    client='BIEPV3Extract',
    prompt_template='Extract the State Examinations Commission (SEC) Junior Cycle final examination paper (`IEJCExamPaper`), including exam year, level (Common / Higher / Ordinary), language, duration, total marks, and itemized questions.\n\n    Source file: {{ file_name }}\n\n    \n\n    EXAM PAPER TEXT:\n    {{ text }}',
)
def ExtractJCExamPaper(text: Any = None, file_name: Any = None) -> st.IEJCExamPaper:
    """Extractor `ExtractJCExamPaper` (source: `british_isles/republic_of_ireland/education/junior_cycle/jc_v3_extractors.py`, schema: `IEJCExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractAccountingMarkingScheme",
    output_type=st.MarkingScheme,
    client='Primary',
    prompt_template='You are an expert at extracting the LC  marking scheme\n    from the PDF text. Return the canonical MarkingScheme\n    shape with grade_descriptors + mark_allocations +\n    subject_specific (the -specific discriminator).\n\n    PDF text: {{ pdf_text }}',
)
def ExtractAccountingMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.MarkingScheme:
    """Extractor `ExtractAccountingMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/accounting_marking.py`, schema: `MarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractAppliedMathsMarkingScheme",
    output_type=st.MarkingScheme,
    client='Primary',
    prompt_template='You are an expert at extracting the LC  marking scheme\n    from the PDF text. Return the canonical MarkingScheme\n    shape with grade_descriptors + mark_allocations +\n    subject_specific (the -specific discriminator).\n\n    PDF text: {{ pdf_text }}',
)
def ExtractAppliedMathsMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.MarkingScheme:
    """Extractor `ExtractAppliedMathsMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/applied_mathematics_marking.py`, schema: `MarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractArtMarkingScheme",
    output_type=st.MarkingScheme,
    client='Primary',
    prompt_template='You are an expert at extracting the LC  marking scheme\n    from the PDF text. Return the canonical MarkingScheme\n    shape with grade_descriptors + mark_allocations +\n    subject_specific (the -specific discriminator).\n\n    PDF text: {{ pdf_text }}',
)
def ExtractArtMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.MarkingScheme:
    """Extractor `ExtractArtMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/art_marking.py`, schema: `MarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractBiologyMarkingScheme",
    output_type=st.IEBiologyMarkingScheme,
    client='Primary',
    prompt_template='Extract the Ireland SEC Leaving Certificate Biology marking scheme ({{ exam_year }}, {{ level }}),\n    including Section A/B/C question rubrics and 60/40 Senior Cycle Redevelopment weightings if present.\n\n    Text:\n    {{ text }}',
)
def ExtractBiologyMarkingScheme(text: Any = None, exam_year: Any = None, level: Any = None) -> st.IEBiologyMarkingScheme:
    """Extractor `ExtractBiologyMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/biology_marking.py`, schema: `IEBiologyMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractBusinessMarkingScheme",
    output_type=st.MarkingScheme,
    client='Primary',
    prompt_template='You are an expert at extracting the LC  marking scheme\n    from the PDF text. Return the canonical MarkingScheme\n    shape with grade_descriptors + mark_allocations +\n    subject_specific (the -specific discriminator).\n\n    PDF text: {{ pdf_text }}',
)
def ExtractBusinessMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.MarkingScheme:
    """Extractor `ExtractBusinessMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/business_marking.py`, schema: `MarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractChemistryInvestigationReport",
    output_type=st.ChemistryInvestigationReport,
    client='Primary',
    prompt_template='You are an expert Senior Cycle Chemistry examiner for the State Examinations Commission (SEC).\n    Extract the candidate\'s Chemistry Investigation Report (the 40% Additional Assessment Component\n    introduced in the 2025/2027 specification).\n    Analyze the inquiry question, strand, methodology, quantitative data, error margins,\n    and criteria-based marking allocations.\n\n    Examination Year: {{ examination_year }}\n    Level: {{ level }}\n\n    Report text:\n    {{ report_text }}',
)
def ExtractChemistryInvestigationReport(report_text: Any = None, level: Any = None, examination_year: Any = None) -> st.ChemistryInvestigationReport:
    """Extractor `ExtractChemistryInvestigationReport` (source: `british_isles/republic_of_ireland/education/marking/chemistry_investigation_2027.py`, schema: `ChemistryInvestigationReport`)."""
    return None

@structured_extractor(
    name="ExtractChemistryMarkingScheme",
    output_type=st.ChemistryMarkingScheme,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    pdf_text: {{ pdf_text }}\nyear: {{ year }}\nlevel: {{ level }}',
)
def ExtractChemistryMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.ChemistryMarkingScheme:
    """Extractor `ExtractChemistryMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/chemistry_marking.py`, schema: `ChemistryMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractCompletedLCExamScript",
    output_type=st.CompletedLCExamScript,
    client='OfflineLocalVision',
    prompt_template='You are an expert Republic of Ireland State Examinations Commission (SEC) and\n    NCCA bilingual examiner for Leaving Certificate `{{ subject_slug }}` (script language: `{{ language_code }}`).\n\n    You are given:\n    1. Full exam page image (printed stem + Apple Pencil student handwriting):\n    {{ page_image }}\n    {% if isolated_ink_image %}\n    2. Isolated student handwriting ink layer (Layer B diff):\n    {{ isolated_ink_image }}\n    {% endif %}\n    3. Born-digital printed question stem text (Layer A):\n    {{ printed_stem_text }}\n    4. Official SEC/NCCA marking rubric context:\n    {{ marking_rubric_context }}\n\n    Instructions:\n    - Transcribe every handwritten student answer faithfully, preserving all Irish\n      síneadh fadas (`á`, `é`, `í`, `ó`, `ú`, `Á`, `É`, `Í`, `Ó`, `Ú`) without ASCII folding.\n    - Extract step-by-step mathematical workings into `latex_steps`, chemical equations\n      into `chemical_equations`, and code snippets into `code_blocks`.\n    - Score `awarded_marks` out of `max_marks` against the marking rubric, list concrete\n      `detected_mistakes`, and provide bilingual feedback in both `feedback_en` and `feedback_ga`.',
)
def ExtractCompletedLCExamScript(page_image: Any = None, isolated_ink_image: Any = None, subject_slug: Any = None, language_code: Any = None, printed_stem_text: Any = None, marking_rubric_context: Any = None) -> st.CompletedLCExamScript:
    """Extractor `ExtractCompletedLCExamScript` (source: `british_isles/republic_of_ireland/education/marking/completed_exam_script.py`, schema: `CompletedLCExamScript`)."""
    return None

@structured_extractor(
    name="ExtractComputerScienceMarkingScheme",
    output_type=st.ComputerScienceMarkingScheme,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    pdf_text: {{ pdf_text }}\nyear: {{ year }}\nlevel: {{ level }}',
)
def ExtractComputerScienceMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.ComputerScienceMarkingScheme:
    """Extractor `ExtractComputerScienceMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/computer_science_marking.py`, schema: `ComputerScienceMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractEnglishMarkingScheme",
    output_type=st.EnglishMarkingScheme,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    pdf_text: {{ pdf_text }}\nyear: {{ year }}\nlevel: {{ level }}',
)
def ExtractEnglishMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.EnglishMarkingScheme:
    """Extractor `ExtractEnglishMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/english_marking.py`, schema: `EnglishMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractFrenchMarkingScheme",
    output_type=st.MarkingScheme,
    client='Primary',
    prompt_template='You are an expert at extracting the LC  marking scheme\n    from the PDF text. Return the canonical MarkingScheme\n    shape with grade_descriptors + mark_allocations +\n    subject_specific (the -specific discriminator).\n\n    PDF text: {{ pdf_text }}',
)
def ExtractFrenchMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.MarkingScheme:
    """Extractor `ExtractFrenchMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/french_marking.py`, schema: `MarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractGaeilgeMarkingScheme",
    output_type=st.GaeilgeMarkingScheme,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    pdf_text: {{ pdf_text }}\nyear: {{ year }}\nlevel: {{ level }}',
)
def ExtractGaeilgeMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.GaeilgeMarkingScheme:
    """Extractor `ExtractGaeilgeMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/gaeilge_marking.py`, schema: `GaeilgeMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractGeographyMarkingScheme",
    output_type=st.GeographyMarkingScheme,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    pdf_text: {{ pdf_text }}\nyear: {{ year }}\nlevel: {{ level }}',
)
def ExtractGeographyMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.GeographyMarkingScheme:
    """Extractor `ExtractGeographyMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/geography_marking.py`, schema: `GeographyMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractHistoryMarkingScheme",
    output_type=st.MarkingScheme,
    client='Primary',
    prompt_template='You are an expert at extracting the LC  marking scheme\n    from the PDF text. Return the canonical MarkingScheme\n    shape with grade_descriptors + mark_allocations +\n    subject_specific (the -specific discriminator).\n\n    PDF text: {{ pdf_text }}',
)
def ExtractHistoryMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.MarkingScheme:
    """Extractor `ExtractHistoryMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/history_marking.py`, schema: `MarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractMathematicsMarkingScheme",
    output_type=st.MathematicsMarkingScheme,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    pdf_text: {{ pdf_text }}\nyear: {{ year }}\nlevel: {{ level }}',
)
def ExtractMathematicsMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.MathematicsMarkingScheme:
    """Extractor `ExtractMathematicsMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/mathematics_marking.py`, schema: `MathematicsMarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractMusicMarkingScheme",
    output_type=st.MarkingScheme,
    client='Primary',
    prompt_template='You are an expert at extracting the LC  marking scheme\n    from the PDF text. Return the canonical MarkingScheme\n    shape with grade_descriptors + mark_allocations +\n    subject_specific (the -specific discriminator).\n\n    PDF text: {{ pdf_text }}',
)
def ExtractMusicMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.MarkingScheme:
    """Extractor `ExtractMusicMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/music_marking.py`, schema: `MarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractPhysicsMarkingScheme",
    output_type=st.MarkingScheme,
    client='Primary',
    prompt_template='You are an expert at extracting the LC  marking scheme\n    from the PDF text. Return the canonical MarkingScheme\n    shape with grade_descriptors + mark_allocations +\n    subject_specific (the -specific discriminator).\n\n    PDF text: {{ pdf_text }}',
)
def ExtractPhysicsMarkingScheme(pdf_text: Any = None, year: Any = None, level: Any = None) -> st.MarkingScheme:
    """Extractor `ExtractPhysicsMarkingScheme` (source: `british_isles/republic_of_ireland/education/marking/physics_marking.py`, schema: `MarkingScheme`)."""
    return None

@structured_extractor(
    name="ExtractKeyCompetencies",
    output_type=list[st.NCCAKeyCompetencyRootPdf],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ pdf_text }}',
)
def ExtractKeyCompetencies(pdf_text: Any = None) -> list[st.NCCAKeyCompetencyRootPdf]:
    """Extractor `ExtractKeyCompetencies` (source: `british_isles/republic_of_ireland/education/pdfs/root_pdf_extraction.py`, schema: `NCCAKeyCompetencyRootPdf[]`)."""
    return None

@structured_extractor(
    name="ExtractOnlineLearningPedagogy",
    output_type=st.PedagogySet,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ pdf_text }}',
)
def ExtractOnlineLearningPedagogy(pdf_text: Any = None) -> st.PedagogySet:
    """Extractor `ExtractOnlineLearningPedagogy` (source: `british_isles/republic_of_ireland/education/pdfs/root_pdf_extraction.py`, schema: `PedagogySet`)."""
    return None

@structured_extractor(
    name="ExtractCertificationGuidance",
    output_type=st.CertGuidance,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ pdf_text }}',
)
def ExtractCertificationGuidance(pdf_text: Any = None) -> st.CertGuidance:
    """Extractor `ExtractCertificationGuidance` (source: `british_isles/republic_of_ireland/education/pdfs/root_pdf_extraction.py`, schema: `CertGuidance`)."""
    return None

@structured_extractor(
    name="ExtractSCRAdvisory",
    output_type=st.ExaminerCommentary,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ pdf_text }}',
)
def ExtractSCRAdvisory(pdf_text: Any = None) -> st.ExaminerCommentary:
    """Extractor `ExtractSCRAdvisory` (source: `british_isles/republic_of_ireland/education/pdfs/root_pdf_extraction.py`, schema: `ExaminerCommentary`)."""
    return None

@structured_extractor(
    name="ExtractProgrammeStatement",
    output_type=st.AimsExpectations,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ pdf_text }}',
)
def ExtractProgrammeStatement(pdf_text: Any = None) -> st.AimsExpectations:
    """Extractor `ExtractProgrammeStatement` (source: `british_isles/republic_of_ireland/education/pdfs/root_pdf_extraction.py`, schema: `AimsExpectations`)."""
    return None

@structured_extractor(
    name="ExtractSyllabusStructure",
    output_type=st.SyllabusStructure,
    client='BIEPV3Extract',
    prompt_template='You are an expert Republic of Ireland NCCA Senior Cycle / Leaving Certificate syllabus structural analyst.\n    NCCA publishes combined PDF specifications covering multiple examination levels (Higher, Ordinary, and where applicable Foundation).\n    Partition the syllabus PDF text for `{{ subject }}` (language: `{{ language }}`) into its per-level `SyllabusLevel` sections, extracting chapter/topic counts, page ranges, representative learning outcomes, and front-matter overviews. Preserve all Irish síneadh fadas (áéíóúÁÉÍÓÚ).\n\n    \n\n    SYLLABUS PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractSyllabusStructure(pdf_text: Any = None, subject: Any = None, language: Any = None) -> st.SyllabusStructure:
    """Extractor `ExtractSyllabusStructure` (source: `british_isles/republic_of_ireland/education/pdfs/syllabus_structure.py`, schema: `SyllabusStructure`)."""
    return None

@structured_extractor(
    name="ExtractSeniorCycleSyllabus",
    output_type=st.SyllabusStructure,
    client='BIEPV3Extract',
    prompt_template='Extract the complete NCCA Senior Cycle / Leaving Certificate `SyllabusStructure` (title, subject slug, language, per-level sections, subject overview, and assessment overview) from the PDF text below.\n\n    Source filename: {{ filename }}\n\n    \n\n    SYLLABUS PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractSeniorCycleSyllabus(pdf_text: Any = None, filename: Any = None) -> st.SyllabusStructure:
    """Extractor `ExtractSeniorCycleSyllabus` (source: `british_isles/republic_of_ireland/education/pdfs/syllabus_structure.py`, schema: `SyllabusStructure`)."""
    return None

@structured_extractor(
    name="ExtractPrimaryArea",
    output_type=st.PrimaryAreaSpecStage,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        area: {{ area }}\n\n    \n\n    {{ text }}',
)
def ExtractPrimaryArea(text: Any = None, area: Any = None) -> st.PrimaryAreaSpecStage:
    """Extractor `ExtractPrimaryArea` (source: `british_isles/republic_of_ireland/education/primary/primary_extraction.py`, schema: `PrimaryAreaSpecStage`)."""
    return None

@structured_extractor(
    name="ExtractIrelandPrimaryCurriculumSpec",
    output_type=st.IEPrimaryCurriculumSpec,
    client='Primary',
    prompt_template='Extract the Republic of Ireland NCCA Primary Curriculum specification (English and/or Gaeilge T1/T2)\n    across Stages 1-4 (Junior Infants to 6th Class), preserving bilingual learning outcomes where present.\n\n    Source URL: {{ source_url }}\n    Document Text:\n    {{ text }}',
)
def ExtractIrelandPrimaryCurriculumSpec(text: Any = None, source_url: Any = None) -> st.IEPrimaryCurriculumSpec:
    """Extractor `ExtractIrelandPrimaryCurriculumSpec` (source: `british_isles/republic_of_ireland/education/primary/primary_framework_2025.py`, schema: `IEPrimaryCurriculumSpec`)."""
    return None

@structured_extractor(
    name="ExtractAistearFrameworkFromText",
    output_type=st.AistearDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractAistearFrameworkFromText(text: Any = None, language: Any = None) -> st.AistearDocument:
    """Extractor `ExtractAistearFrameworkFromText` (source: `british_isles/republic_of_ireland/education/stages/aistear.py`, schema: `AistearDocument`)."""
    return None

@structured_extractor(
    name="ExtractNaionraListing",
    output_type=list[st.Naionra],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ page_markdown }}',
)
def ExtractNaionraListing(page_markdown: Any = None) -> list[st.Naionra]:
    """Extractor `ExtractNaionraListing` (source: `british_isles/republic_of_ireland/education/stages/aistear.py`, schema: `Naionra[]`)."""
    return None

@structured_extractor(
    name="BridgeAistearToPrimary",
    output_type=list[st.BridgeEdge],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    aistear_doc: {{ aistear_doc }}\nprimary_doc: {{ primary_doc }}',
)
def BridgeAistearToPrimary(aistear_doc: Any = None, primary_doc: Any = None) -> list[st.BridgeEdge]:
    """Extractor `BridgeAistearToPrimary` (source: `british_isles/republic_of_ireland/education/stages/aistear.py`, schema: `BridgeEdge[]`)."""
    return None

@structured_extractor(
    name="ExtractAistearFrameworkFromUrl",
    output_type=st.AistearDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ source_url }}',
)
def ExtractAistearFrameworkFromUrl(source_url: Any = None) -> st.AistearDocument:
    """Extractor `ExtractAistearFrameworkFromUrl` (source: `british_isles/republic_of_ireland/education/stages/aistear.py`, schema: `AistearDocument`)."""
    return None

@structured_extractor(
    name="ExtractAistearFrameworkFromPdf",
    output_type=st.AistearFramework,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ pdf_text }}',
)
def ExtractAistearFrameworkFromPdf(pdf_text: Any = None) -> st.AistearFramework:
    """Extractor `ExtractAistearFrameworkFromPdf` (source: `british_isles/republic_of_ireland/education/stages/aistear.py`, schema: `AistearFramework`)."""
    return None

@structured_extractor(
    name="ExtractAistearFramework",
    output_type=st.AistearDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractAistearFramework(text: Any = None, language: Any = None) -> st.AistearDocument:
    """Extractor `ExtractAistearFramework` (source: `british_isles/republic_of_ireland/education/stages/aistear.py`, schema: `AistearDocument`)."""
    return None

@structured_extractor(
    name="ExtractAistearFrameworkLegacy",
    output_type=st.AistearFramework,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ pdf_text }}',
)
def ExtractAistearFrameworkLegacy(pdf_text: Any = None) -> st.AistearFramework:
    """Extractor `ExtractAistearFrameworkLegacy` (source: `british_isles/republic_of_ireland/education/stages/aistear.py`, schema: `AistearFramework`)."""
    return None

@structured_extractor(
    name="ExtractJuniorCycleSpec",
    output_type=st.JuniorCycleSubjectSpec,
    client='ExtractEn',
    prompt_template='You are an expert Irish Junior Cycle (ages 12-15) curriculum extractor for the 8 NCCA JC subjects.\n\n    Source type: PDF text from NCCA Junior Cycle specifications\n\n    Extract:\n    - subject: the JC subject slug\n    - learning_outcomes: list of LOs with codes (JC-<SUBJ>-LO-NNN)\n    - strand_elements: list of strand elements\n    - cba_objectives: Classroom-Based Assessment objectives\n    - assessment_objectives: final exam assessment objectives\n\n    {% if subject == \'JCSubjectSlug.MATHEMATICS\' %}\n    - Topics span Number, Algebra, Functions, Geometry, Statistics\n    - LO codes use prefix `JC-MATH-LO-NNN`\n    {% elif subject == \'JCSubjectSlug.ENGLISH\' %}\n    - Capture the prescribed texts under `prescribed_texts`\n    {% endif %}\n\n    Junior Cycle has a different assessment structure (CBA + final exam) than Leaving Cert. Always capture both the CBA objectives and the final exam objectives.\n\n    \n\n    {{ text }}',
)
def ExtractJuniorCycleSpec(text: Any = None, subject: Any = None) -> st.JuniorCycleSubjectSpec:
    """Extractor `ExtractJuniorCycleSpec` (source: `british_isles/republic_of_ireland/education/stages/junior_cycle.py`, schema: `JuniorCycleSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractShortCourse",
    output_type=st.JuniorCycleShortCourse,
    client='ExtractEn',
    prompt_template='You are an expert Irish Junior Cycle (ages 12-15) curriculum extractor for the 8 NCCA JC subjects.\n\n    Source type: PDF text from NCCA Junior Cycle specifications\n\n    Extract:\n    - subject: the JC subject slug\n    - learning_outcomes: list of LOs with codes (JC-<SUBJ>-LO-NNN)\n    - strand_elements: list of strand elements\n    - cba_objectives: Classroom-Based Assessment objectives\n    - assessment_objectives: final exam assessment objectives\n\n\n    Junior Cycle has a different assessment structure (CBA + final exam) than Leaving Cert. Always capture both the CBA objectives and the final exam objectives.\n\n        course_name: {{ course_name }}\n\n    \n\n    {{ text }}',
)
def ExtractShortCourse(text: Any = None, course_name: Any = None) -> st.JuniorCycleShortCourse:
    """Extractor `ExtractShortCourse` (source: `british_isles/republic_of_ireland/education/stages/junior_cycle.py`, schema: `JuniorCycleShortCourse`)."""
    return None

@structured_extractor(
    name="ExtractJuniorCycleSpecFromUrl",
    output_type=st.JuniorCycleSubjectSpec,
    client='ExtractEn',
    prompt_template='You are an expert Irish Junior Cycle (ages 12-15) curriculum extractor for the 8 NCCA JC subjects.\n\n    Source type: PDF text from NCCA Junior Cycle specifications\n\n    Extract:\n    - subject: the JC subject slug\n    - learning_outcomes: list of LOs with codes (JC-<SUBJ>-LO-NNN)\n    - strand_elements: list of strand elements\n    - cba_objectives: Classroom-Based Assessment objectives\n    - assessment_objectives: final exam assessment objectives\n\n    {% if subject == \'JCSubjectSlug.MATHEMATICS\' %}\n    - Topics span Number, Algebra, Functions, Geometry, Statistics\n    - LO codes use prefix `JC-MATH-LO-NNN`\n    {% elif subject == \'JCSubjectSlug.ENGLISH\' %}\n    - Capture the prescribed texts under `prescribed_texts`\n    {% endif %}\n\n    Junior Cycle has a different assessment structure (CBA + final exam) than Leaving Cert. Always capture both the CBA objectives and the final exam objectives.\n\n    \n\n    source_url: {{ source_url }}\nsubject: {{ subject }}',
)
def ExtractJuniorCycleSpecFromUrl(source_url: Any = None, subject: Any = None) -> st.JuniorCycleSubjectSpec:
    """Extractor `ExtractJuniorCycleSpecFromUrl` (source: `british_isles/republic_of_ireland/education/stages/junior_cycle.py`, schema: `JuniorCycleSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractPrimaryFramework",
    output_type=st.PrimaryCurriculumArea,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        stage: {{ stage }}\n    area: {{ area }}\n\n    \n\n    {{ text }}',
)
def ExtractPrimaryFramework(text: Any = None, stage: Any = None, area: Any = None) -> st.PrimaryCurriculumArea:
    """Extractor `ExtractPrimaryFramework` (source: `british_isles/republic_of_ireland/education/stages/primary.py`, schema: `PrimaryCurriculumArea`)."""
    return None

@structured_extractor(
    name="ExtractPrimaryLearningOutcomes",
    output_type=list[st.PrimaryLearningOutcome],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        stage: {{ stage }}\n    area: {{ area }}\n\n    \n\n    {{ text }}',
)
def ExtractPrimaryLearningOutcomes(text: Any = None, stage: Any = None, area: Any = None) -> list[st.PrimaryLearningOutcome]:
    """Extractor `ExtractPrimaryLearningOutcomes` (source: `british_isles/republic_of_ireland/education/stages/primary.py`, schema: `PrimaryLearningOutcome[]`)."""
    return None

@structured_extractor(
    name="ExtractPrimaryFrameworkFromUrl",
    output_type=st.PrimaryCurriculumArea,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    source_url: {{ source_url }}\nstage: {{ stage }}\narea: {{ area }}',
)
def ExtractPrimaryFrameworkFromUrl(source_url: Any = None, stage: Any = None, area: Any = None) -> st.PrimaryCurriculumArea:
    """Extractor `ExtractPrimaryFrameworkFromUrl` (source: `british_isles/republic_of_ireland/education/stages/primary.py`, schema: `PrimaryCurriculumArea`)."""
    return None

@structured_extractor(
    name="ExtractSeniorCycleSpecFromUrl",
    output_type=st.SubjectRubric,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    source_url: {{ source_url }}\nsubject: {{ subject }}',
)
def ExtractSeniorCycleSpecFromUrl(source_url: Any = None, subject: Any = None) -> st.SubjectRubric:
    """Extractor `ExtractSeniorCycleSpecFromUrl` (source: `british_isles/republic_of_ireland/education/stages/senior_cycle.py`, schema: `SubjectRubric`)."""
    return None

@structured_extractor(
    name="ScoreEssayAgainstRubricStdLib",
    output_type=st.RubricScore,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    essay: {{ essay }}\nsubject: {{ subject }}',
)
def ScoreEssayAgainstRubricStdLib(essay: Any = None, subject: Any = None) -> st.RubricScore:
    """Extractor `ScoreEssayAgainstRubricStdLib` (source: `british_isles/republic_of_ireland/education/stages/senior_cycle.py`, schema: `RubricScore`)."""
    return None

@structured_extractor(
    name="ExtractCaliforniaOCourseList",
    output_type=list[st.CaliforniaOCourse],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_markdown: {{ page_markdown }}\nyear: {{ year }}',
)
def ExtractCaliforniaOCourseList(page_markdown: Any = None, year: Any = None) -> list[st.CaliforniaOCourse]:
    """Extractor `ExtractCaliforniaOCourseList` (source: `british_isles/republic_of_ireland/education/stages/tertiary.py`, schema: `CaliforniaOCourse[]`)."""
    return None

@structured_extractor(
    name="ExtractMatriculationRules",
    output_type=list[st.MatriculationRequirement],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_markdown: {{ page_markdown }}\ninstitution: {{ institution }}',
)
def ExtractMatriculationRules(page_markdown: Any = None, institution: Any = None) -> list[st.MatriculationRequirement]:
    """Extractor `ExtractMatriculationRules` (source: `british_isles/republic_of_ireland/education/stages/tertiary.py`, schema: `MatriculationRequirement[]`)."""
    return None

@structured_extractor(
    name="ExtractQQIFetAwards",
    output_type=list[st.QqiFetAward],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ page_markdown }}',
)
def ExtractQQIFetAwards(page_markdown: Any = None) -> list[st.QqiFetAward]:
    """Extractor `ExtractQQIFetAwards` (source: `british_isles/republic_of_ireland/education/stages/tertiary.py`, schema: `QqiFetAward[]`)."""
    return None

@structured_extractor(
    name="ExtractApprenticeshipListings",
    output_type=st.Apprenticeship,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ page_markdown }}',
)
def ExtractApprenticeshipListings(page_markdown: Any = None) -> st.Apprenticeship:
    """Extractor `ExtractApprenticeshipListings` (source: `british_isles/republic_of_ireland/education/stages/tertiary.py`, schema: `Apprenticeship`)."""
    return None

@structured_extractor(
    name="ExtractApplicationTimeline",
    output_type=st.ApplicationTimeline,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_markdown: {{ page_markdown }}\nyear: {{ year }}',
)
def ExtractApplicationTimeline(page_markdown: Any = None, year: Any = None) -> st.ApplicationTimeline:
    """Extractor `ExtractApplicationTimeline` (source: `british_isles/republic_of_ireland/education/stages/tertiary.py`, schema: `ApplicationTimeline`)."""
    return None

@structured_extractor(
    name="EstimateCoursePoints",
    output_type=st.CoursePointsPrediction,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    course: {{ course }}\nhistorical_points: {{ historical_points }}\napplicant_profile: {{ applicant_profile }}',
)
def EstimateCoursePoints(course: Any = None, historical_points: Any = None, applicant_profile: Any = None) -> st.CoursePointsPrediction:
    """Extractor `EstimateCoursePoints` (source: `british_isles/republic_of_ireland/education/stages/tertiary.py`, schema: `CoursePointsPrediction`)."""
    return None

@structured_extractor(
    name="AuditMatriculation",
    output_type=st.MatriculationAudit,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    institution: {{ institution }}\ncourse_code: {{ course_code }}\napplicant_grades: {{ applicant_grades }}',
)
def AuditMatriculation(institution: Any = None, course_code: Any = None, applicant_grades: Any = None) -> st.MatriculationAudit:
    """Extractor `AuditMatriculation` (source: `british_isles/republic_of_ireland/education/stages/tertiary.py`, schema: `MatriculationAudit`)."""
    return None

@structured_extractor(
    name="ExtractCaliforniaOCourseListFromUrl",
    output_type=list[st.CaliforniaOCourse],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_url: {{ page_url }}\nyear: {{ year }}',
)
def ExtractCaliforniaOCourseListFromUrl(page_url: Any = None, year: Any = None) -> list[st.CaliforniaOCourse]:
    """Extractor `ExtractCaliforniaOCourseListFromUrl` (source: `british_isles/republic_of_ireland/education/stages/tertiary.py`, schema: `CaliforniaOCourse[]`)."""
    return None

@structured_extractor(
    name="ExtractMatriculationRulesFromUrl",
    output_type=list[st.MatriculationRequirement],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_url: {{ page_url }}\ninstitution: {{ institution }}',
)
def ExtractMatriculationRulesFromUrl(page_url: Any = None, institution: Any = None) -> list[st.MatriculationRequirement]:
    """Extractor `ExtractMatriculationRulesFromUrl` (source: `british_isles/republic_of_ireland/education/stages/tertiary.py`, schema: `MatriculationRequirement[]`)."""
    return None

@structured_extractor(
    name="AuditMatriculationStdLib",
    output_type=st.MatriculationAudit,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    institution: {{ institution }}\napplicant_grades: {{ applicant_grades }}',
)
def AuditMatriculationStdLib(institution: Any = None, applicant_grades: Any = None) -> st.MatriculationAudit:
    """Extractor `AuditMatriculationStdLib` (source: `british_isles/republic_of_ireland/education/stages/tertiary.py`, schema: `MatriculationAudit`)."""
    return None

@structured_extractor(
    name="ExtractStatistics",
    output_type=list[st.StatisticRecord],
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    document: {{ document }}\nexpected_source: {{ expected_source }}',
)
def ExtractStatistics(document: Any = None, expected_source: Any = None) -> list[st.StatisticRecord]:
    """Extractor `ExtractStatistics` (source: `british_isles/republic_of_ireland/education/statistics/education_statistics.py`, schema: `StatisticRecord[]`)."""
    return None

@structured_extractor(
    name="CompareNationStatistics",
    output_type=st.NationComparison,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    metric_name: {{ metric_name }}\ncategory: {{ category }}\nacademic_year: {{ academic_year }}\nstatistics: {{ statistics }}',
)
def CompareNationStatistics(metric_name: Any = None, category: Any = None, academic_year: Any = None, statistics: Any = None) -> st.NationComparison:
    """Extractor `CompareNationStatistics` (source: `british_isles/republic_of_ireland/education/statistics/education_statistics.py`, schema: `NationComparison`)."""
    return None

@structured_extractor(
    name="AnalyzeTrend",
    output_type=st.TrendAnalysis,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    metric_name: {{ metric_name }}\nnation: {{ nation }}\nhistorical_data: {{ historical_data }}',
)
def AnalyzeTrend(metric_name: Any = None, nation: Any = None, historical_data: Any = None) -> st.TrendAnalysis:
    """Extractor `AnalyzeTrend` (source: `british_isles/republic_of_ireland/education/statistics/education_statistics.py`, schema: `TrendAnalysis`)."""
    return None

@structured_extractor(
    name="RankAreas",
    output_type=st.AreaRanking,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    metric_name: {{ metric_name }}\nnation: {{ nation }}\naggregation_level: {{ aggregation_level }}\nstatistics: {{ statistics }}',
)
def RankAreas(metric_name: Any = None, nation: Any = None, aggregation_level: Any = None, statistics: Any = None) -> st.AreaRanking:
    """Extractor `RankAreas` (source: `british_isles/republic_of_ireland/education/statistics/education_statistics.py`, schema: `AreaRanking`)."""
    return None

@structured_extractor(
    name="GenerateStatisticsQuery",
    output_type=st.StatisticsQuery,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ natural_language_query }}',
)
def GenerateStatisticsQuery(natural_language_query: Any = None) -> st.StatisticsQuery:
    """Extractor `GenerateStatisticsQuery` (source: `british_isles/republic_of_ireland/education/statistics/education_statistics.py`, schema: `StatisticsQuery`)."""
    return None

@structured_extractor(
    name="ExtractAcademicModuleSyllabus",
    output_type=st.AcademicModuleDescriptor,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    pdf_text: {{ pdf_text }}\nmodule_code: {{ module_code }}',
)
def ExtractAcademicModuleSyllabus(pdf_text: Any = None, module_code: Any = None) -> st.AcademicModuleDescriptor:
    """Extractor `ExtractAcademicModuleSyllabus` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `AcademicModuleDescriptor`)."""
    return None

@structured_extractor(
    name="ExtractCourseworkArtifact",
    output_type=st.CourseworkArtifactExtraction,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    pdf_text: {{ pdf_text }}\nfile_name: {{ file_name }}\ndocument_kind: {{ document_kind }}',
)
def ExtractCourseworkArtifact(pdf_text: Any = None, file_name: Any = None, document_kind: Any = None) -> st.CourseworkArtifactExtraction:
    """Extractor `ExtractCourseworkArtifact` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `CourseworkArtifactExtraction`)."""
    return None

@structured_extractor(
    name="ExtractTertiaryExamPaper",
    output_type=st.TertiaryExamPaper,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    pdf_text: {{ pdf_text }}\nmodule_code: {{ module_code }}\nyear: {{ year }}',
)
def ExtractTertiaryExamPaper(pdf_text: Any = None, module_code: Any = None, year: Any = None) -> st.TertiaryExamPaper:
    """Extractor `ExtractTertiaryExamPaper` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `TertiaryExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractAssignmentBrief",
    output_type=st.AssignmentBrief,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    pdf_text: {{ pdf_text }}\nmodule_code: {{ module_code }}',
)
def ExtractAssignmentBrief(pdf_text: Any = None, module_code: Any = None) -> st.AssignmentBrief:
    """Extractor `ExtractAssignmentBrief` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `AssignmentBrief`)."""
    return None

@structured_extractor(
    name="ExtractStudentAnswerScript",
    output_type=st.StudentAnswerScript,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    pdf_text: {{ pdf_text }}\nassignment_id: {{ assignment_id }}',
)
def ExtractStudentAnswerScript(pdf_text: Any = None, assignment_id: Any = None) -> st.StudentAnswerScript:
    """Extractor `ExtractStudentAnswerScript` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `StudentAnswerScript`)."""
    return None

@structured_extractor(
    name="ExtractWorkedSolution",
    output_type=st.WorkedSolution,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    pdf_text: {{ pdf_text }}\nquestion_id: {{ question_id }}',
)
def ExtractWorkedSolution(pdf_text: Any = None, question_id: Any = None) -> st.WorkedSolution:
    """Extractor `ExtractWorkedSolution` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `WorkedSolution`)."""
    return None

@structured_extractor(
    name="ExtractFormulaRecords",
    output_type=list[st.FormulaRecord],
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    {{ pdf_text }}',
)
def ExtractFormulaRecords(pdf_text: Any = None) -> list[st.FormulaRecord]:
    """Extractor `ExtractFormulaRecords` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `FormulaRecord[]`)."""
    return None

@structured_extractor(
    name="ExtractTheorems",
    output_type=list[st.TheoremRecord],
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    {{ pdf_text }}',
)
def ExtractTheorems(pdf_text: Any = None) -> list[st.TheoremRecord]:
    """Extractor `ExtractTheorems` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `TheoremRecord[]`)."""
    return None

@structured_extractor(
    name="ExtractStatisticalProcedureRecords",
    output_type=list[st.StatisticalProcedureRecord],
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    {{ pdf_text }}',
)
def ExtractStatisticalProcedureRecords(pdf_text: Any = None) -> list[st.StatisticalProcedureRecord]:
    """Extractor `ExtractStatisticalProcedureRecords` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `StatisticalProcedureRecord[]`)."""
    return None

@structured_extractor(
    name="ExtractNumericalMethodRecords",
    output_type=list[st.NumericalMethodRecord],
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    {{ pdf_text }}',
)
def ExtractNumericalMethodRecords(pdf_text: Any = None) -> list[st.NumericalMethodRecord]:
    """Extractor `ExtractNumericalMethodRecords` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `NumericalMethodRecord[]`)."""
    return None

@structured_extractor(
    name="ExtractNonlinearSystemRecords",
    output_type=list[st.NonlinearSystemRecord],
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    {{ pdf_text }}',
)
def ExtractNonlinearSystemRecords(pdf_text: Any = None) -> list[st.NonlinearSystemRecord]:
    """Extractor `ExtractNonlinearSystemRecords` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `NonlinearSystemRecord[]`)."""
    return None

@structured_extractor(
    name="ExtractAcademicHistorySnapshot",
    output_type=st.AcademicHistorySnapshot,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    {{ history_json }}',
)
def ExtractAcademicHistorySnapshot(history_json: Any = None) -> st.AcademicHistorySnapshot:
    """Extractor `ExtractAcademicHistorySnapshot` (source: `british_isles/republic_of_ireland/education/university/mathematics_statistics_extraction.py`, schema: `AcademicHistorySnapshot`)."""
    return None

@structured_extractor(
    name="ExtractUoGPersonalArchiveArtefact",
    output_type=st.UoGPersonalArchiveArtefact,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) personal-archive artefact metadata from rendered text.\n\n  File: {{ file_name }} ({{ file_type }})\n  Provenance hint: {{ provenance_hint }}\n  Inferred module code (from path regex, may be wrong): {{ inferred_module_code }}\n\n  Body:\n  {{ embedded_text }}\n\n  Extract every field described in the UoGPersonalArchiveArtefact shape. The artefact_kind MUST be one of the 14 ArtefactKind enum values (ASSIGNMENT_SUBMISSION / ASSIGNMENT_BRIEF / MARKING_SCHEME / MODEL_SOLUTION / PAST_EXAM_PAPER / PAST_EXAM_SCRIPT / LECTURE_NOTES / PROBLEM_SHEET / LAB_NOTEBOOK / SOURCE_CODE / READING_ITEM / TRANSCRIPT / SCANNED_PAGE / OTHER). The module_code MUST match the regex `^[A-Z]{2,4}\\\\d{3,4}$` if it can be inferred; otherwise leave null. The provenance_meta block MUST record which HTR backend would be needed (or NONE if the artefact is typed text).\n\n  Special considerations:\n  - If the file is a transcript (e.g. \'2013_2023_transcript_nuig.pdf\'), set artefact_kind = TRANSCRIPT and artefact_provenance = TRANSCRIPT. module_code is null (transcripts span many modules).\n  - If the file is a lecture note (in a \'Lecture/\' subdir), set artefact_kind = LECTURE_NOTES and artefact_provenance = LECTURE_PROVIDED.\n  - If the file starts with \'cian_mac_liathain_\' or \'cian_mac_an_déisigh_\', set artefact_provenance = PERSONAL_SUBMISSION.\n  - If the file is handwritten (filename contains \'handwritten\' / \'goodnotes\' / \'apple_pencil\', or extension is \'.pages\' / \'.heic\'), set provenance_meta.htr_backend_used = MULTI_VLM_CONSENSUS.\n  - Otherwise, set provenance_meta.htr_backend_used = PYMUPDF_TYPED (the typed-text case).',
)
def ExtractUoGPersonalArchiveArtefact(embedded_text: Any = None, file_name: Any = None, file_type: Any = None, inferred_module_code: Any = None, provenance_hint: Any = None) -> st.UoGPersonalArchiveArtefact:
    """Extractor `ExtractUoGPersonalArchiveArtefact` (source: `british_isles/republic_of_ireland/education/university/personal_archive_extraction.py`, schema: `UoGPersonalArchiveArtefact`)."""
    return None

@structured_extractor(
    name="ExtractUoGAssignment",
    output_type=st.UoGAssignment,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) personal-archive assignment + per-question data from rendered text.\n\n  File: {{ file_name }}\n  Module code: {{ module_code }}\n  Assignment number (from path, may be null): {{ assignment_number }}\n\n  Body:\n  {{ embedded_text }}\n\n  Extract:\n  - assignment_id: kebab-case slug, e.g. \'ed305_1\' or \'ct511_2\'.\n  - artefact_id: a kebab-case id derived from the file hash, e.g. \'artefact_ed305_1_<sha256[:8]>\'. Use a placeholder \'artefact_<file_stem>\' if you don\'t have the hash.\n  - assignment_title: the assignment title (e.g. \'ED305 Assignment 1 — Behaviour Management\').\n  - total_marks: the total mark available (e.g. 100), if visible.\n  - weight_percent: the weighting toward the module grade (e.g. 30.0), if visible.\n  - submission_deadline: ISO-8601 date, if visible.\n  - questions[]: enumerate every question on the assignment. For each:\n    - question_number: \'Q1\', \'Q2\', \'Q3.a\', etc. Preserve the original numbering.\n    - question_text: the full question text.\n    - expected_topic: the topic the question targets, e.g. \'behaviour_management\' or \'hypothesis_testing\'. Lower-snake-case.\n    - max_marks: the marks available for this question (e.g. 20).\n    - my_answer_text: the student\'s answer (if visible in the embedded text). Preserve the original wording.\n    - my_answer_latex: the LaTeX-rendered answer (if you can transcribe equations). Null if no equations.\n    - my_mark: the mark the student received (if visible). Null if not visible.\n    - my_mark_breakdown: the mark breakdown (e.g. \'12/15 for content + 3/5 for references\').\n    - is_handwritten: true if the question is handwritten (the embedded text would have been HTR\'d).\n    - htr_backend_used: the HTR backend that was used (or NONE for typed text).\n    - htr_confidence: the HTR confidence 0.0-1.0.\n    - answer_topic_tags: 1-5 topic tags (lower-snake-case), e.g. [\'behaviour_management\', \'reflection\'].\n\n  Each question is its own row in the DuckLake personal_archive_questions table (F-granularity). The question_id MUST be unique within the assignment.\n\n  Special considerations:\n  - If the assignment is handwritten, set every question\'s is_handwritten = true and htr_backend_used = MULTI_VLM_CONSENSUS.\n  - For computing assignments, my_answer_latex MUST preserve the LaTeX verbatim (e.g. \'\\\\int_0^\\\\infty e^{-x^2} dx = \\\\frac{\\\\sqrt{\\\\pi}}{2}\').\n  - If a question has no visible student answer (e.g. the assignment is a brief without a submission), leave my_answer_text and my_mark as null.',
)
def ExtractUoGAssignment(embedded_text: Any = None, file_name: Any = None, module_code: Any = None, assignment_number: Any = None) -> st.UoGAssignment:
    """Extractor `ExtractUoGAssignment` (source: `british_isles/republic_of_ireland/education/university/personal_archive_extraction.py`, schema: `UoGAssignment`)."""
    return None

@structured_extractor(
    name="ExtractUoGTopicList",
    output_type=list[st.UoGTopic],
    client='ExtractEn',
    prompt_template='You are an expert at extracting the canonical topic list from a University of Galway (or Irish university) lecture / problem-sheet / assignment text.\n\n  Module code: {{ module_code }}\n\n  Body:\n  {{ embedded_text }}\n\n  Extract a list of `UoGTopic` records. Each topic is a canonical name (lower-snake-case or CamelCase, but consistent) + a topic_category (the broader discipline bucket, e.g. \'probability\', \'inferential_statistics\', \'machine_learning\', \'software_engineering\', \'irish_language\', \'assessment\', \'behaviour_management\').\n\n  Each topic MUST have:\n  - topic_id: kebab-case slug, e.g. \'ma216_hypothesis_testing\'.\n  - topic_name: human-readable name, e.g. \'Hypothesis testing\'.\n  - topic_category: the broader bucket, e.g. \'inferential_statistics\'.\n  - module_codes: [\'{{ module_code }}\'] (one-element list).\n  - occurrence_count: 1 (single source).\n  - confidence: 0.0-1.0.\n\n  Special considerations:\n  - Topics MUST be canonical: \'Hypothesis testing\' and \'Hypothesis Testing\' are the SAME topic (use lower-snake-case `hypothesis_testing`).\n  - Aim for 3-15 topics per lecture / problem-sheet / assignment.',
)
def ExtractUoGTopicList(embedded_text: Any = None, module_code: Any = None) -> list[st.UoGTopic]:
    """Extractor `ExtractUoGTopicList` (source: `british_isles/republic_of_ireland/education/university/personal_archive_extraction.py`, schema: `UoGTopic[]`)."""
    return None

@structured_extractor(
    name="ExtractUoGLectureReadingList",
    output_type=list[st.UoGReadingItem],
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) per-module reading-list items from lecture notes / module descriptor text.\n\n  Module code: {{ module_code }}\n\n  Body:\n  {{ embedded_text }}\n\n  Extract a list of `UoGReadingItem` records. Each item MUST have:\n  - reading_id: kebab-case slug, e.g. \'ma216_goodfellow_deep_learning\'.\n  - module_code: \'{{ module_code }}\'.\n  - title: the book / paper / resource title.\n  - authors[]: ordered list of author / editor names.\n  - format: ISBN_13 / DOI / URL / INTERNAL_REF / OTHER.\n  - isbn_13: 13-digit ISBN (when format = ISBN_13), must match `^\\\\d{13}$`.\n  - doi: Digital Object Identifier (without \'doi:\' prefix), when format = DOI.\n  - url: free-form URL, when format = URL or DOI.\n  - is_essential: true if the reading is marked \'essential\' or \'core\'; false if \'recommended\' or \'further reading\'.\n\n  Special considerations:\n  - ISBN-13 validation: every ISBN_13 record MUST have a valid isbn_13 (regex `^\\\\d{13}$`). The deterministic eval will fail if the regex does not match.\n  - DOIs SHOULD include the URL prefix (e.g. \'https://doi.org/10.1038/nature12373\') in the `url` field.',
)
def ExtractUoGLectureReadingList(embedded_text: Any = None, module_code: Any = None) -> list[st.UoGReadingItem]:
    """Extractor `ExtractUoGLectureReadingList` (source: `british_isles/republic_of_ireland/education/university/personal_archive_extraction.py`, schema: `UoGReadingItem[]`)."""
    return None

@structured_extractor(
    name="ExtractUoGCodeCell",
    output_type=st.UoGCodeCell,
    client='ExtractEn',
    prompt_template='You are an expert at extracting structured per-cell metadata from a University of Galway (or Irish university) personal-archive code cell (Jupyter notebook `.ipynb` cell, or a function in a `.py` file).\n\n  Module code: {{ module_code }}\n  Cell index: {{ cell_index }}\n\n  Source:\n  ```\n  {{ cell_source }}\n  ```\n\n  Output:\n  ```\n  {{ cell_output }}\n  ```\n\n  Extract a single `UoGCodeCell` record:\n  - cell_id: kebab-case slug, e.g. \'<module>_<notebook>_<cell_index>\'.\n  - module_code: \'{{ module_code }}\'.\n  - notebook_path: the path to the notebook / file the cell lives in (placeholder \'unknown\' if not provided).\n  - cell_index: {{ cell_index }}.\n  - cell_type: \'code\' (or \'markdown\' if it\'s a markdown cell).\n  - source_text: the full cell source code.\n  - runtime_seconds: if the output is text-only, leave null; if the cell\'s runtime is visible in the notebook metadata, include it.\n  - output_text: the cell\'s output (text representation).\n  - demonstrates_topics: 1-5 topic tags (lower-snake-case), e.g. [\'rest_api_design\', \'flask\', \'routing\'].\n\n  Special considerations:\n  - Code cells MUST include 1-5 topic tags that describe what the cell demonstrates.\n  - Preserve the source code verbatim — do NOT sanitise or rewrite.',
)
def ExtractUoGCodeCell(cell_source: Any = None, cell_output: Any = None, cell_index: Any = None, module_code: Any = None) -> st.UoGCodeCell:
    """Extractor `ExtractUoGCodeCell` (source: `british_isles/republic_of_ireland/education/university/personal_archive_extraction.py`, schema: `UoGCodeCell`)."""
    return None

@structured_extractor(
    name="ExtractStudentTranscript",
    output_type=list[st.StudentTranscriptRow],
    client='ExtractEn',
    prompt_template='You are an expert at extracting structured per-module transcript rows from a University of Galway (or Irish university) official academic transcript PDF.\n\n  Student ID: {{ student_id }}\n\n  Transcript body (markdown or plain text):\n  {{ pdf_text }}\n\n  Output ONE `StudentTranscriptRow` per module per academic year. Each row MUST have:\n  - student_id: \'{{ student_id }}\'.\n  - institution_id: \'ie-university-galway\' (or the equivalent kebab-case id for any other Irish university: \'ie-university-trinity\' for TCD, \'ie-ucd\' for UCD, etc.).\n  - programme_code: the programme code, e.g. \'BAED\' (BA Education), \'BAMAS\' (BA Mathematical Science), \'HDSD\' (Higher Diploma in Software Design), \'DIPC1\' (Diploma in Irish C1).\n  - programme_title: the full programme title, e.g. \'Bachelor of Arts (Education, Mathematics)\'.\n  - module_code: the module code, e.g. \'MA216\', \'ED305\', \'CT511\', \'GA101\'.\n  - module_title: the module title.\n  - ects: the ECTS credit value (e.g. 5, 10).\n  - nfq_level: the NFQ level (6..10).\n  - academic_year: the academic year the row applies to (e.g. 2018 for \'2017-18\').\n  - semester: \'semester_1\', \'semester_2\', or \'year_long\'.\n  - grade: the grade, e.g. \'A1\', \'B2\', \'C3\', \'D1\', \'F\', \'PASS\', \'DISTINCTION\', \'MERIT\'.\n  - is_honours: true if the module is at Honours level (NFQ 8 Hons).\n  - is_resit: true if this row represents a resit attempt.\n  - transcript_pdf: the absolute path to the transcript PDF (placeholder \'unknown\' if not provided).\n  - source_url: the canonical URL this transcript was scraped from, or null.\n  - scraped_at: ISO-8601 timestamp.\n  - confidence: 0.0-1.0.\n\n  Special considerations:\n  - Output one row per (student, module, academic_year) tuple — DO NOT deduplicate by module_code alone.\n  - The transcript_pdf field is the ground truth source — every row joins back to it via the `transcript_pdf` column.',
)
def ExtractStudentTranscript(pdf_text: Any = None, student_id: Any = None) -> list[st.StudentTranscriptRow]:
    """Extractor `ExtractStudentTranscript` (source: `british_isles/republic_of_ireland/education/university/personal_archive_extraction.py`, schema: `StudentTranscriptRow[]`)."""
    return None

@structured_extractor(
    name="BuildModuleSummary",
    output_type=st.UoGModuleSummary,
    client='ExtractEn',
    prompt_template='You are an expert at building the per-module summary row for a University of Galway (or Irish university) personal-archive pipeline.\n\n  Module code: {{ module_code }}\n\n  Input rows (already typed by the upstream Pydantic functions):\n  - artefact_rows: {{ artefact_rows }}\n  - assignment_rows: {{ assignment_rows }}\n  - topic_rows: {{ topic_rows }}\n  - transcript_rows: {{ transcript_rows }}\n\n  Build a single `UoGModuleSummary` row that aggregates the 4 inputs:\n  - module_code: \'{{ module_code }}\'.\n  - module_title: the most common module_title from artefact_rows, or null if absent.\n  - programme_code: the most common programme_code from artefact_rows, or null.\n  - artefact_count: count of artefact_rows for this module_code.\n  - assignment_count: count of assignment_rows for this module_code.\n  - question_count: sum of questions across all assignments.\n  - topic_count: count of topic_rows for this module_code.\n  - code_cell_count: 0 unless code_cell_rows are passed.\n  - reading_count: 0 unless reading_rows are passed.\n  - transcript_grade: the transcript grade from the matching transcript_row (if any).\n  - transcript_academic_year: the academic_year from the matching transcript_row.\n  - ca_marks: the CA marks for this module_code (placeholder list if not passed).\n  - topic_names: the topic_name[] across all topics.\n  - first_artefact_year: the earliest academic_year across artefact_rows.\n  - last_artefact_year: the latest academic_year across artefact_rows.\n  - confidence: 0.0-1.0 (the minimum across the input confidences).\n\n  Special considerations:\n  - The transcript_grade + transcript_academic_year is the GROUND TRUTH join target — it is the answer to "what grade did the student actually get on the official transcript?"\n  - The ca_marks list is the TYPED INPUT — it is the answer to "what CA marks did the student get for this module?"',
)
def BuildModuleSummary(artefact_rows: Any = None, assignment_rows: Any = None, topic_rows: Any = None, transcript_rows: Any = None, module_code: Any = None) -> st.UoGModuleSummary:
    """Extractor `BuildModuleSummary` (source: `british_isles/republic_of_ireland/education/university/personal_archive_extraction.py`, schema: `UoGModuleSummary`)."""
    return None

@structured_extractor(
    name="ExtractCourseDescriptor",
    output_type=st.CourseDescriptor,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    course_page_markdown: {{ course_page_markdown }}\ncourse_url: {{ course_url }}',
)
def ExtractCourseDescriptor(course_page_markdown: Any = None, course_url: Any = None) -> st.CourseDescriptor:
    """Extractor `ExtractCourseDescriptor` (source: `british_isles/republic_of_ireland/education/university/university_extraction.py`, schema: `CourseDescriptor`)."""
    return None

@structured_extractor(
    name="ExtractModuleDescriptor",
    output_type=st.ModuleDescriptor,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    module_page_markdown: {{ module_page_markdown }}\nmodule_url: {{ module_url }}',
)
def ExtractModuleDescriptor(module_page_markdown: Any = None, module_url: Any = None) -> st.ModuleDescriptor:
    """Extractor `ExtractModuleDescriptor` (source: `british_isles/republic_of_ireland/education/university/university_extraction.py`, schema: `ModuleDescriptor`)."""
    return None

@structured_extractor(
    name="ExtractProgrammeDescriptor",
    output_type=st.ProgrammeDescriptor,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    programme_page_markdown: {{ programme_page_markdown }}\nprogramme_url: {{ programme_url }}',
)
def ExtractProgrammeDescriptor(programme_page_markdown: Any = None, programme_url: Any = None) -> st.ProgrammeDescriptor:
    """Extractor `ExtractProgrammeDescriptor` (source: `british_isles/republic_of_ireland/education/university/university_extraction.py`, schema: `ProgrammeDescriptor`)."""
    return None

@structured_extractor(
    name="ExtractReadingList",
    output_type=list[st.ReadingListItem],
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    module_page_markdown: {{ module_page_markdown }}\nmodule_url: {{ module_url }}',
)
def ExtractReadingList(module_page_markdown: Any = None, module_url: Any = None) -> list[st.ReadingListItem]:
    """Extractor `ExtractReadingList` (source: `british_isles/republic_of_ireland/education/university/university_extraction.py`, schema: `ReadingListItem[]`)."""
    return None

@structured_extractor(
    name="ExtractUniversityInfo",
    output_type=st.University,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    page_markdown: {{ page_markdown }}\ninstitution_id: {{ institution_id }}',
)
def ExtractUniversityInfo(page_markdown: Any = None, institution_id: Any = None) -> st.University:
    """Extractor `ExtractUniversityInfo` (source: `british_isles/republic_of_ireland/education/university/university_extraction.py`, schema: `University`)."""
    return None

@structured_extractor(
    name="ExtractTuInfo",
    output_type=st.TU,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    page_markdown: {{ page_markdown }}\ntu_id: {{ tu_id }}',
)
def ExtractTuInfo(page_markdown: Any = None, tu_id: Any = None) -> st.TU:
    """Extractor `ExtractTuInfo` (source: `british_isles/republic_of_ireland/education/university/university_extraction.py`, schema: `TU`)."""
    return None

@structured_extractor(
    name="ExtractQQIAward",
    output_type=st.QQIAward,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    page_markdown: {{ page_markdown }}\naward_code: {{ award_code }}',
)
def ExtractQQIAward(page_markdown: Any = None, award_code: Any = None) -> st.QQIAward:
    """Extractor `ExtractQQIAward` (source: `british_isles/republic_of_ireland/education/university/university_extraction.py`, schema: `QQIAward`)."""
    return None

@structured_extractor(
    name="ExtractCaliforniaOChoice",
    output_type=st.CaliforniaOChoice,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    page_markdown: {{ page_markdown }}\ncao_code: {{ cao_code }}',
)
def ExtractCaliforniaOChoice(page_markdown: Any = None, cao_code: Any = None) -> st.CaliforniaOChoice:
    """Extractor `ExtractCaliforniaOChoice` (source: `british_isles/republic_of_ireland/education/university/university_extraction.py`, schema: `CaliforniaOChoice`)."""
    return None

@structured_extractor(
    name="ExtractSOLASCourse",
    output_type=st.SOLASCourse,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    page_markdown: {{ page_markdown }}\ncourse_code: {{ course_code }}',
)
def ExtractSOLASCourse(page_markdown: Any = None, course_code: Any = None) -> st.SOLASCourse:
    """Extractor `ExtractSOLASCourse` (source: `british_isles/republic_of_ireland/education/university/university_extraction.py`, schema: `SOLASCourse`)."""
    return None

@structured_extractor(
    name="ExtractCAOChoice",
    output_type=st.CaliforniaOChoice,
    client='BIEPV3Extract',
    prompt_template='You are an expert Central Applications Office (CAO) Irish higher-education admissions extractor.\n    Extract the structured `CaliforniaOChoice` record for CAO course code `{{ cao_code }}` (institution ID, programme title, broad CAO field, NFQ level, duration in months, latest points cutoff, and mature-applicant pathway) from the CAO listing text below.\n\n    \n\n    CAO LISTING TEXT:\n    {{ text }}',
)
def ExtractCAOChoice(text: Any = None, cao_code: Any = None) -> st.CaliforniaOChoice:
    """Extractor `ExtractCAOChoice` (source: `british_isles/republic_of_ireland/education/university/university_extraction.py`, schema: `CaliforniaOChoice`)."""
    return None

@structured_extractor(
    name="ExtractUoGExamPaper",
    output_type=st.UoGExamPaper,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway (or Irish university) past exam paper\n    data from PDF.\n\n    Source: PDF text (or OCR\'d text from a Vision Language Model) of a single exam paper.\n\n    Module code: {{ module_code }}\n    Academic year: {{ academic_year }} (e.g. 2023 for the 2023-24 session)\n\n    Extract:\n    - title: paper title (e.g. \'CT516 — Deep Learning — Autumn 2023\')\n    - paper_number: 1 for Paper 1, 2 for Paper 2, etc.; null if no multi-paper structure\n    - duration_minutes: total duration the student gets to answer\n    - total_marks: sum of all marks on the paper\n    - questions[]: every question with number, marks, full text, and any sub-parts\n      - each question should be a `ExamQuestionIsles` shape (number, marks, text, parts?, topic?, skill_type?)\n      - topic should be the strand being assessed (e.g. \'Transformers\', \'Backpropagation\')\n      - skill_type should be one of: knowledge / comprehension / application / analysis / synthesis / evaluation\n    - instructions: free-form general instructions block\n    - programme_code[]: which programme(s) the module belongs to (e.g. [\'MSCAI\'])\n    - semester: e.g. \'Semester 1\', \'Semester 2\', \'Year-long\'\n    - sitting: AUTUMN (Oct–Nov) / SPRING (Apr–May) / SUMMER (resit) / WINTER (Jan) / AUTUMN_SUPPLEMENTARY\n    - paper_format: WRITTEN_ONLINE / MCQ_BANK / PDF_UPLOAD / TAKE_HOME / OPEN_BOOK\n      - infer from the question type and any preamble; most M.Sc. AI papers are PDF_UPLOAD\n    - language: \'en\' for almost every paper, \'ga\' for Fiontar / Scoil na Gaeilge\n    - nfq_level: NFQ level of the module (6 Higher Cert / 7 Ord BA / 8 Hons BA / 9 Masters / 10 PhD)\n    - confidence: overall extraction confidence 0.0–1.0\n\n    Special considerations:\n    - Most M.Sc. AI module codes use the \'CT\', \'MA\', \'HI\', \'ED\', \'PS\', \'SP\', \'LW\', \'BCT\',\n      \'EC\', \'MG\', \'MK\' prefixes — cross-reference with the UoG module registry.\n    - Sub-parts (a, b, c, d) carry their own marks; the parent question marks = sum of sub-parts.\n    - Preserve all mathematical notation verbatim — \\\\\\\\frac{}{}, \\\\\\\\sqrt{}, \\\\\\\\int_{}^{} etc.\n\n        pdf_text: {{ pdf_text }}',
)
def ExtractUoGExamPaper(pdf_text: Any = None, module_code: Any = None, academic_year: Any = None) -> st.UoGExamPaper:
    """Extractor `ExtractUoGExamPaper` (source: `british_isles/republic_of_ireland/education/university/uog_exam_paper_extraction.py`, schema: `UoGExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractUoGSyllabus",
    output_type=st.UoGSyllabusDescriptor,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway module syllabus data from PDF.\n\n    Source: PDF text of a single module descriptor (the \'Module Outline\' that UoG hands\n    out to enrolled students, accessed from the authenticated module page).\n\n    Extract:\n    - module_code: e.g. \'CT516\', \'MA335\'\n    - module_title: e.g. \'Deep Learning\'\n    - ects: 5 or 10 most common; 30 for the dissertation module\n    - academic_year: 2025 for the 2025-26 descriptor\n    - semester: \'Semester 1\' / \'Semester 2\' / \'Year-long\'\n    - description: 2-4 sentence module description (verbatim)\n    - learning_outcomes[]: every bullet\n      - lo_code: synthesise \'CT516-LO1\', \'CT516-LO2\' etc., in display order\n      - text: the verbatim outcome text\n      - bloom_level: REMEMBER / UNDERSTAND / APPLY / ANALYSE / EVALUATE / CREATE\n      - action_verbs: [\'explain\', \'implement\'] etc.\n    - assessment_summary: 1-2 sentences\n    - prerequisites: module codes that are formal prerequisites\n    - syllabus_pdf_url: the URL this PDF was downloaded from\n    - source_kind: always AUTH_PDF for a syllabus extractor\n    - source_url: the canonical URL (same as syllabus_pdf_url)\n    - confidence: overall extraction confidence 0.0–1.0\n\n    UoG module descriptors follow a common template (Learning Outcomes → Assessment →\n    Prerequisites → Recommended Reading). The `module_code` is the canonical identifier\n    that ties back to the public `ModuleDescriptor` row.\n\n        syllabus_pdf_text: {{ syllabus_pdf_text }}',
)
def ExtractUoGSyllabus(syllabus_pdf_text: Any = None) -> st.UoGSyllabusDescriptor:
    """Extractor `ExtractUoGSyllabus` (source: `british_isles/republic_of_ireland/education/university/uog_exam_paper_extraction.py`, schema: `UoGSyllabusDescriptor`)."""
    return None

@structured_extractor(
    name="MapUoGExamQuestionsToLOs",
    output_type=dict[str, list[str]],
    client='ExtractEn',
    prompt_template='You are an M.Sc. AI evaluator mapping exam questions to module learning outcomes.\n\n    Given a `UoGExamPaper` JSON blob (with `questions[]`) and a list of `UoGLearningOutcome`\n    rows (with `lo_code`, `text`, `bloom_level`), return a `map<string, string[]>` where\n    the key is the LO code and the value is the ordered list of question numbers that\n    primarily assess that LO.\n\n    Rules:\n    - A question can map to AT MOST 2 LOs (most map to 1).\n    - A single LO can be mapped by multiple questions.\n    - Only include mappings you are >= 60% confident in.\n    - If a question is about general exam technique (e.g. "sign your name") or\n      is a tutorial/admin question, do NOT map it to an LO.\n    - Use the question\'s Bloom level to disambiguate LO matches (a REMEMBER question\n      maps to a REMEMBER LO, not an APPLY LO).\n\n    Exam paper:\n    {{ exam_paper_json }}\n\n    Learning outcomes:\n    {{ syllabus_los_json }}\n\n    Return a JSON object like:\n    {\n      "CT516-LO1": ["Q1a", "Q1b", "Q3"],\n      "CT516-LO3": ["Q2", "Q4"],\n      "CT516-LO5": ["Q4a", "Q4b"]\n    }',
)
def MapUoGExamQuestionsToLOs(exam_paper_json: Any = None, syllabus_los_json: Any = None) -> dict[str, list[str]]:
    """Extractor `MapUoGExamQuestionsToLOs` (source: `british_isles/republic_of_ireland/education/university/uog_exam_paper_extraction.py`, schema: `map<string, string[]>`)."""
    return None

@structured_extractor(
    name="ExtractUoGModuleCatalogueRow",
    output_type=st.UoGModuleCatalogueRow,
    client='ExtractEn',
    prompt_template='You are an expert at extracting University of Galway module catalogue rows from the\n    public module registry (no SSO required).\n\n    Source: markdown from a single module page (e.g. https://www.universityofgalway.ie/.../ct516)\n    OR a row from the public module listing (e.g. https://www.universityofgalway.ie/.../courses-and-programmes/...).\n\n    Module code: {{ module_code }}\n\n    Extract:\n    - module_code: canonical module code, e.g. \'CT516\'\n    - module_title: e.g. \'Deep Learning\'\n    - school: e.g. \'computer-science\', \'mathematical-science\', \'education\'\n    - ects: 5 or 10 most common\n    - nfq_level: 6..10\n    - programme_codes[]: e.g. [\'MSCAI\', \'BScCS\']\n    - module_url: the canonical module page URL\n    - academic_year: 2025 for the 2025-26 academic year\n    - confidence: 0.0–1.0\n\n        catalogue_page_markdown: {{ catalogue_page_markdown }}',
)
def ExtractUoGModuleCatalogueRow(catalogue_page_markdown: Any = None, module_code: Any = None) -> st.UoGModuleCatalogueRow:
    """Extractor `ExtractUoGModuleCatalogueRow` (source: `british_isles/republic_of_ireland/education/university/uog_exam_paper_extraction.py`, schema: `UoGModuleCatalogueRow`)."""
    return None

@structured_extractor(
    name="ExtractCourtRule",
    output_type=st.CourtRule,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_url: {{ page_url }}\npage_html: {{ page_html }}',
)
def ExtractCourtRule(page_url: Any = None, page_html: Any = None) -> st.CourtRule:
    """Extractor `ExtractCourtRule` (source: `british_isles/republic_of_ireland/law/court_rules.py`, schema: `CourtRule`)."""
    return None

@structured_extractor(
    name="ExtractCourtForm",
    output_type=st.CourtForm,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_url: {{ page_url }}\npage_html: {{ page_html }}',
)
def ExtractCourtForm(page_url: Any = None, page_html: Any = None) -> st.CourtForm:
    """Extractor `ExtractCourtForm` (source: `british_isles/republic_of_ireland/law/courts.py`, schema: `CourtForm`)."""
    return None

@structured_extractor(
    name="ExtractCourtFee",
    output_type=st.CourtFee,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_url: {{ page_url }}\npage_html: {{ page_html }}',
)
def ExtractCourtFee(page_url: Any = None, page_html: Any = None) -> st.CourtFee:
    """Extractor `ExtractCourtFee` (source: `british_isles/republic_of_ireland/law/courts.py`, schema: `CourtFee`)."""
    return None

@structured_extractor(
    name="ExtractJudgement",
    output_type=st.Judgement,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_url: {{ page_url }}\npage_html: {{ page_html }}',
)
def ExtractJudgement(page_url: Any = None, page_html: Any = None) -> st.Judgement:
    """Extractor `ExtractJudgement` (source: `british_isles/republic_of_ireland/law/judgements.py`, schema: `Judgement`)."""
    return None

@structured_extractor(
    name="ExtractLegalAidPage",
    output_type=st.LegalAidPage,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_url: {{ page_url }}\npage_html: {{ page_html }}',
)
def ExtractLegalAidPage(page_url: Any = None, page_html: Any = None) -> st.LegalAidPage:
    """Extractor `ExtractLegalAidPage` (source: `british_isles/republic_of_ireland/law/legal_aid.py`, schema: `LegalAidPage`)."""
    return None

@structured_extractor(
    name="ExtractLegalAidForm",
    output_type=st.LegalAidForm,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_url: {{ page_url }}\npage_html: {{ page_html }}',
)
def ExtractLegalAidForm(page_url: Any = None, page_html: Any = None) -> st.LegalAidForm:
    """Extractor `ExtractLegalAidForm` (source: `british_isles/republic_of_ireland/law/legal_aid.py`, schema: `LegalAidForm`)."""
    return None

@structured_extractor(
    name="ExtractPIABPage",
    output_type=st.PIABPage,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_url: {{ page_url }}\npage_html: {{ page_html }}',
)
def ExtractPIABPage(page_url: Any = None, page_html: Any = None) -> st.PIABPage:
    """Extractor `ExtractPIABPage` (source: `british_isles/republic_of_ireland/law/piab.py`, schema: `PIABPage`)."""
    return None

@structured_extractor(
    name="ExtractScotlandCfECurriculum",
    output_type=st.ScotlandCfECurriculumSpec,
    client='Primary',
    prompt_template='Extract the Education Scotland Curriculum for Excellence (CfE) Broad General Education Experiences & Outcomes (Es & Os)\n    and National Benchmarks across Early, First, Second, Third, and Fourth Levels (Primary P1-P7 and Secondary S1-S3).\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractScotlandCfECurriculum(text: Any = None, source_url: Any = None) -> st.ScotlandCfECurriculumSpec:
    """Extractor `ExtractScotlandCfECurriculum` (source: `british_isles/scotland/education/cfe_bge_primary_s1_s3.py`, schema: `ScotlandCfECurriculumSpec`)."""
    return None

@structured_extractor(
    name="ExtractScotlandGMECurriculum",
    output_type=st.ScotlandGMECurriculumSpec,
    client='Primary',
    prompt_template='Extract the Scotland Gaelic Medium Education (Foghlam tro Mheadhan na Gàidhlig / Stòrlann / SQA Gàidhlig or Gaelic Learners) specification.\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractScotlandGMECurriculum(text: Any = None, source_url: Any = None) -> st.ScotlandGMECurriculumSpec:
    """Extractor `ExtractScotlandGMECurriculum` (source: `british_isles/scotland/education/gaidhlig_gme_and_scots.py`, schema: `ScotlandGMECurriculumSpec`)."""
    return None

@structured_extractor(
    name="ExtractScotlandScotsLanguageSpec",
    output_type=st.ScotlandScotsLanguageSpec,
    client='Primary',
    prompt_template='Extract the Scotland CfE Scots Language or SQA Scots Language Award (SCQF Levels 3-6) specification,\n    covering History & Development, Understanding & Communicating, and regional Scots varieties.\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractScotlandScotsLanguageSpec(text: Any = None, source_url: Any = None) -> st.ScotlandScotsLanguageSpec:
    """Extractor `ExtractScotlandScotsLanguageSpec` (source: `british_isles/scotland/education/gaidhlig_gme_and_scots.py`, schema: `ScotlandScotsLanguageSpec`)."""
    return None

@structured_extractor(
    name="ExtractScotlandSubjectSpec",
    output_type=st.SCSubjectSpec,
    client='BIEPV3Extract',
    prompt_template='You are an expert Scottish curriculum analyst (SQA National Qualifications & Education Scotland Curriculum for Excellence).\n    Extract a structured `SCSubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the official specification PDF text below.\n\n    Source URL: {{ source_url }}\n\n    Capture:\n    - Exact `display_name`, Gàidhlig/Scots `display_name_local` (preserving Gàidhlig grave accents àèìòù), `award_descriptor` (SCQF level), and `year`\n    - `descriptor_vocabulary`, `key_competencies`, `strands`, `learning_outcomes`, and `gaelic_overlay` when Gàidhlig or Scots content is present.\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractScotlandSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.SCSubjectSpec:
    """Extractor `ExtractScotlandSubjectSpec` (source: `british_isles/scotland/education/subject_spec_extraction.py`, schema: `SCSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractScotlandSyllabus",
    output_type=st.ScotlandSyllabusSpec,
    client='Primary',
    prompt_template='Extract the Scotland (SQA) National Qualification specification (`ScotlandSyllabusSpec`) for `{{ subject }}` at `{{ level }}` (SCQF Levels 3-7), capturing full title, version, total marks, component papers, external vs coursework percentage split, topic strands, and assessment objectives.\n\n    PDF text:\n    {{ pdf_text }}',
)
def ExtractScotlandSyllabus(pdf_text: Any = None, subject: Any = None, level: Any = None) -> st.ScotlandSyllabusSpec:
    """Extractor `ExtractScotlandSyllabus` (source: `british_isles/scotland/education/subject_taxonomy.py`, schema: `ScotlandSyllabusSpec`)."""
    return None

@structured_extractor(
    name="ExtractScotlandExamPaper",
    output_type=st.SQAExamPaper,
    client='Primary',
    prompt_template='Extract the Scotland (SQA) exam paper structure and questions for {{ subject }} ({{ level }}, {{ exam_year }}).\n    PDF text:\n    {{ pdf_text }}',
)
def ExtractScotlandExamPaper(pdf_text: Any = None, subject: Any = None, level: Any = None, exam_year: Any = None) -> st.SQAExamPaper:
    """Extractor `ExtractScotlandExamPaper` (source: `british_isles/scotland/education/subject_taxonomy.py`, schema: `SQAExamPaper`)."""
    return None

@structured_extractor(
    name="ExtractScotlandMarkingInstructions",
    output_type=st.SQAMarkingInstructions,
    client='Primary',
    prompt_template='Extract the Scotland (SQA) General and Detailed Marking Instructions for {{ subject }} ({{ level }}, {{ exam_year }}).\n    PDF text:\n    {{ pdf_text }}',
)
def ExtractScotlandMarkingInstructions(pdf_text: Any = None, subject: Any = None, level: Any = None, exam_year: Any = None) -> st.SQAMarkingInstructions:
    """Extractor `ExtractScotlandMarkingInstructions` (source: `british_isles/scotland/education/subject_taxonomy.py`, schema: `SQAMarkingInstructions`)."""
    return None

@structured_extractor(
    name="ExtractScotlandEducationDocument",
    output_type=st.ScotlandEducationDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractScotlandEducationDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.ScotlandEducationDocument:
    """Extractor `ExtractScotlandEducationDocument` (source: `british_isles/scotland/education.py`, schema: `ScotlandEducationDocument`)."""
    return None

@structured_extractor(
    name="ExtractScotlandLawDocument",
    output_type=st.ScotlandLawDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractScotlandLawDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.ScotlandLawDocument:
    """Extractor `ExtractScotlandLawDocument` (source: `british_isles/scotland/law.py`, schema: `ScotlandLawDocument`)."""
    return None

@structured_extractor(
    name="ExtractScotlandMedicineDocument",
    output_type=st.ScotlandMedicineDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractScotlandMedicineDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.ScotlandMedicineDocument:
    """Extractor `ExtractScotlandMedicineDocument` (source: `british_isles/scotland/medicine.py`, schema: `ScotlandMedicineDocument`)."""
    return None

@structured_extractor(
    name="ExtractCrossJurisdictionEquivalencies",
    output_type=st.EquivalencyGraph,
    client='Primary',
    prompt_template='You are an expert at extracting cross-jurisdiction cell-level\n    equivalencies from NCCE learning graphs and the canonical\n    equivalency table. For each NCCE cell, identify the equivalent\n    cell (or cells) in every other jurisdiction (Ireland NCCA LC + JC,\n    England AQA GCSE + A-Level, Scotland SQA, Wales WJEC, Northern\n    Ireland CCEA, Jersey, Guernsey, Isle of Man).\n\n    NCCE learning graph JSON: {{ ncce_learning_graph_json }}\n\n    Jurisdiction text map: {{ jurisdiction_text_map }}\n\n    Equivalency table CSV: {{ equivalency_table_csv }}',
)
def ExtractCrossJurisdictionEquivalencies(ncce_learning_graph_json: Any = None, jurisdiction_text_map: Any = None, equivalency_table_csv: Any = None) -> st.EquivalencyGraph:
    """Extractor `ExtractCrossJurisdictionEquivalencies` (source: `british_isles/uk_ncce/equivalencies.py`, schema: `EquivalencyGraph`)."""
    return None

@structured_extractor(
    name="ExtractEquivalencies",
    output_type=st.TopicMapping,
    client='Primary',
    prompt_template='Map the curriculum topic `{{ topic }}` from `{{ source_jurisdiction }}` to its closest official curriculum equivalents across each jurisdiction in `{{ target_jurisdictions }}` (Republic of Ireland NCCA, England DfE/AQA/OCR/Edexcel, Scotland CfE/SQA, Wales CfW/WJEC, Northern Ireland CCEA, Isle of Man DESC, Jersey, Guernsey).\n    Use an empty string in `equivalents` when a jurisdiction has no direct counterpart, and explain any scope or depth differences in `notes`.',
)
def ExtractEquivalencies(topic: Any = None, source_jurisdiction: Any = None, target_jurisdictions: Any = None) -> st.TopicMapping:
    """Extractor `ExtractEquivalencies` (source: `british_isles/uk_ncce/equivalencies.py`, schema: `TopicMapping`)."""
    return None

@structured_extractor(
    name="ExtractCellEquivalencies",
    output_type=dict[str, st.CellEquivalent],
    client='Primary',
    prompt_template='Given the learning-graph cell `source_cell` in `{{ source_jurisdiction }}`, identify the closest equivalent curriculum cell (`CellEquivalent`) for each target jurisdiction in `{{ target_jurisdictions }}`, keyed by jurisdiction name. Calibrate `confidence` in [0.0, 1.0] based on cognitive skill-type and topic overlap.\n\n    Source cell:\n    {{ source_cell }}',
)
def ExtractCellEquivalencies(source_cell: Any = None, source_jurisdiction: Any = None, target_jurisdictions: Any = None) -> dict[str, st.CellEquivalent]:
    """Extractor `ExtractCellEquivalencies` (source: `british_isles/uk_ncce/equivalencies.py`, schema: `map<string, CellEquivalent>`)."""
    return None

@structured_extractor(
    name="ExtractComputerScienceLearningGraph",
    output_type=st.LearningGraph,
    client='Primary',
    prompt_template='You are an expert at extracting UK NCCE Computing learning graphs from\n    PDF text. The source is the canonical NCCE PDF ({{ source_pdf }}) for year level\n    {{ year_level }}. Extract every cell of the row x column grid,\n    every prerequisite arrow, and every pedagogy principle that applies.\n\n    PDF text: {{ pdf_text }}',
)
def ExtractComputerScienceLearningGraph(pdf_text: Any = None, year_level: Any = None, source_pdf: Any = None) -> st.LearningGraph:
    """Extractor `ExtractComputerScienceLearningGraph` (source: `british_isles/uk_ncce/learning_graph.py`, schema: `LearningGraph`)."""
    return None

@structured_extractor(
    name="ExtractMathematicsLearningGraph",
    output_type=st.LearningGraph,
    client='Primary',
    prompt_template='You are an expert at extracting UK NCCE Mathematics learning graphs\n    from PDF text. The source is the canonical NCCE PDF ({{ source_pdf }}) for year level\n    {{ year_level }}. Extract every cell of the row x column grid,\n    every prerequisite arrow, and every pedagogy principle that applies.\n\n    PDF text: {{ pdf_text }}',
)
def ExtractMathematicsLearningGraph(pdf_text: Any = None, year_level: Any = None, source_pdf: Any = None) -> st.LearningGraph:
    """Extractor `ExtractMathematicsLearningGraph` (source: `british_isles/uk_ncce/learning_graph.py`, schema: `LearningGraph`)."""
    return None

@structured_extractor(
    name="ExtractEnglishLearningGraph",
    output_type=st.LearningGraph,
    client='Primary',
    prompt_template='You are an expert at extracting UK NCCE English learning graphs\n    from PDF text. The source is the canonical NCCE PDF ({{ source_pdf }}) for year level\n    {{ year_level }}. Extract every cell of the row x column grid,\n    every prerequisite arrow, and every pedagogy principle that applies.\n\n    PDF text: {{ pdf_text }}',
)
def ExtractEnglishLearningGraph(pdf_text: Any = None, year_level: Any = None, source_pdf: Any = None) -> st.LearningGraph:
    """Extractor `ExtractEnglishLearningGraph` (source: `british_isles/uk_ncce/learning_graph.py`, schema: `LearningGraph`)."""
    return None

@structured_extractor(
    name="ExtractGaeilgeLearningGraph",
    output_type=st.LearningGraph,
    client='Primary',
    prompt_template='You are an expert at extracting bilingual Gaeilge learning graphs\n    from PDF text ({{ source_pdf }}) for year level {{ year_level }}.\n    Extract every cell of the row x column grid (preserving Irish síneadh fadas áéíóúÁÉÍÓÚ),\n    every prerequisite arrow, and every pedagogy principle that applies.\n\n    PDF text: {{ pdf_text }}',
)
def ExtractGaeilgeLearningGraph(pdf_text: Any = None, year_level: Any = None, source_pdf: Any = None) -> st.LearningGraph:
    """Extractor `ExtractGaeilgeLearningGraph` (source: `british_isles/uk_ncce/learning_graph.py`, schema: `LearningGraph`)."""
    return None

@structured_extractor(
    name="ExtractGeographyLearningGraph",
    output_type=st.LearningGraph,
    client='Primary',
    prompt_template='You are an expert at extracting UK NCCE Geography learning graphs\n    from PDF text ({{ source_pdf }}) for year level {{ year_level }}.\n    Extract every cell of the row x column grid,\n    every prerequisite arrow, and every pedagogy principle that applies.\n\n    PDF text: {{ pdf_text }}',
)
def ExtractGeographyLearningGraph(pdf_text: Any = None, year_level: Any = None, source_pdf: Any = None) -> st.LearningGraph:
    """Extractor `ExtractGeographyLearningGraph` (source: `british_isles/uk_ncce/learning_graph.py`, schema: `LearningGraph`)."""
    return None

@structured_extractor(
    name="ExtractChemistryLearningGraph",
    output_type=st.LearningGraph,
    client='Primary',
    prompt_template='You are an expert at extracting UK Science / Chemistry learning graphs\n    and required practical progression grids from PDF text ({{ source_pdf }})\n    for year level {{ year_level }}. Extract every cell of the row x column grid,\n    every prerequisite arrow, and every pedagogy principle that applies.\n\n    PDF text: {{ pdf_text }}',
)
def ExtractChemistryLearningGraph(pdf_text: Any = None, year_level: Any = None, source_pdf: Any = None) -> st.LearningGraph:
    """Extractor `ExtractChemistryLearningGraph` (source: `british_isles/uk_ncce/learning_graph.py`, schema: `LearningGraph`)."""
    return None

@structured_extractor(
    name="ExtractNCCEPedagogyPrinciples",
    output_type=st.PedagogyOverlay,
    client='Primary',
    prompt_template='You are an expert at extracting the 12 NCCE pedagogy principles\n    from the canonical NCCE pedagogy PDF ({{ source_pdf }}). Return a PedagogyOverlay with\n    each principle\'s description, justification, and 2-3 worked\n    examples from the PDF.\n\n    PDF text: {{ pdf_text }}',
)
def ExtractNCCEPedagogyPrinciples(pdf_text: Any = None, source_pdf: Any = None) -> st.PedagogyOverlay:
    """Extractor `ExtractNCCEPedagogyPrinciples` (source: `british_isles/uk_ncce/learning_graph.py`, schema: `PedagogyOverlay`)."""
    return None

@structured_extractor(
    name="ExtractPedagogyPrinciples",
    output_type=list[st.PedagogyPrinciple],
    client='Primary',
    prompt_template='Extract the 12 canonical UK NCCE \'Pedagogy in Action\' computing & STEM pedagogy principles (`PedagogyPrinciple[]` with stable snake_case `id`, `name`, one-sentence `summary`, actionable classroom `how_to_apply`, and optional `icon_url` / `source_page`) from the markdown document below.\n\n    Markdown:\n    {{ markdown }}',
)
def ExtractPedagogyPrinciples(markdown: Any = None) -> list[st.PedagogyPrinciple]:
    """Extractor `ExtractPedagogyPrinciples` (source: `british_isles/uk_ncce/learning_graph.py`, schema: `PedagogyPrinciple[]`)."""
    return None

@structured_extractor(
    name="ApplyPedagogyPrinciples",
    output_type=st.AnnotatedLearningGraph,
    client='Primary',
    prompt_template='Annotate every cell in `graph` with the 1-3 most applicable pedagogy principle IDs from `principles` based on the cell\'s skill type, lesson progression, and cognitive demand. Return an `AnnotatedLearningGraph` where `cell_annotations` maps each cell identifier (`row_col` or `lo_code`) to its ordered list of principle IDs.\n\n    Learning graph:\n    {{ graph }}\n\n    Available pedagogy principles:\n    {{ principles }}',
)
def ApplyPedagogyPrinciples(graph: Any = None, principles: Any = None) -> st.AnnotatedLearningGraph:
    """Extractor `ApplyPedagogyPrinciples` (source: `british_isles/uk_ncce/learning_graph.py`, schema: `AnnotatedLearningGraph`)."""
    return None

@structured_extractor(
    name="ExtractNCCEComputingLessonPlan",
    output_type=st.NCCEComputingLessonPlan,
    client='Primary',
    prompt_template='You are an expert computing educator extracting structured lesson plan data\n    from UK NCCE Computing schemes of work and teacher guides ({{ source_file }}).\n    Extract the title, unit name, learning objectives, PRIMM activities,\n    and formative assessment checks for Year {{ year_level }} Lesson {{ lesson_number }}.\n\n    Lesson text: {{ lesson_text }}',
)
def ExtractNCCEComputingLessonPlan(lesson_text: Any = None, year_level: Any = None, lesson_number: Any = None, source_file: Any = None) -> st.NCCEComputingLessonPlan:
    """Extractor `ExtractNCCEComputingLessonPlan` (source: `british_isles/uk_ncce/learning_graph.py`, schema: `NCCEComputingLessonPlan`)."""
    return None

@structured_extractor(
    name="ExtractWalesCfWSpec",
    output_type=st.WalesCfWSpec,
    client='Primary',
    prompt_template='Extract the Curriculum for Wales (Cwricwlwm i Gymru) Area of Learning and Experience (AoLE) specification.\n    Source URL: {{ source_url }}\n    Text:\n    {{ text }}',
)
def ExtractWalesCfWSpec(text: Any = None, source_url: Any = None) -> st.WalesCfWSpec:
    """Extractor `ExtractWalesCfWSpec` (source: `british_isles/wales/education/cfw_progression.py`, schema: `WalesCfWSpec`)."""
    return None

@structured_extractor(
    name="ExtractWalesSubjectSpec",
    output_type=st.WLSubjectSpec,
    client='BIEPV3Extract',
    prompt_template='You are an expert Wales curriculum analyst (Curriculum for Wales / Hwb / WJEC CBAC / Qualifications Wales).\n    Extract a structured `WLSubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the official specification PDF text below.\n\n    Source URL: {{ source_url }}\n\n    Capture:\n    - Exact `display_name`, Cymraeg `display_name_local` (preserving Welsh circumflexes âêîôûŵŷ), `award_descriptor`, and `year`\n    - `descriptor_vocabulary`, `key_competencies` (Four Purposes / Assessment Objectives), `strands`, `learning_outcomes`, and `welsh_overlay` if Cymraeg terminology is present.\n\n    \n\n    PDF TEXT:\n    {{ pdf_text }}',
)
def ExtractWalesSubjectSpec(pdf_text: Any = None, subject_slug: Any = None, stage: Any = None, source_url: Any = None) -> st.WLSubjectSpec:
    """Extractor `ExtractWalesSubjectSpec` (source: `british_isles/wales/education/subject_spec_extraction.py`, schema: `WLSubjectSpec`)."""
    return None

@structured_extractor(
    name="ExtractWalesSyllabus",
    output_type=st.WalesSyllabusSpec,
    client='BIEPV3Extract',
    prompt_template='Extract the structured syllabus data from this Wales (WJEC)\n    qualification PDF for the subject {{ subject }} at the {{ level }}\n    level. Flag whether the subject is taught in Welsh (Cymraeg) via\n    the is_welsh_medium field.\n\n    PDF text:\n    {{ pdf_text }}',
)
def ExtractWalesSyllabus(pdf_text: Any = None, subject: Any = None, level: Any = None) -> st.WalesSyllabusSpec:
    """Extractor `ExtractWalesSyllabus` (source: `british_isles/wales/education/subject_taxonomy.py`, schema: `WalesSyllabusSpec`)."""
    return None

@structured_extractor(
    name="ExtractWalesEducationDocument",
    output_type=st.WalesEducationDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractWalesEducationDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.WalesEducationDocument:
    """Extractor `ExtractWalesEducationDocument` (source: `british_isles/wales/education.py`, schema: `WalesEducationDocument`)."""
    return None

@structured_extractor(
    name="ExtractWalesLawDocument",
    output_type=st.WalesLawDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractWalesLawDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.WalesLawDocument:
    """Extractor `ExtractWalesLawDocument` (source: `british_isles/wales/law.py`, schema: `WalesLawDocument`)."""
    return None

@structured_extractor(
    name="ExtractWalesMedicineDocument",
    output_type=st.WalesMedicineDocument,
    client='ExtractEn',
    prompt_template='You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        nation: {{ nation }}\n    language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractWalesMedicineDocument(nation: Any = None, language: Any = None, text: Any = None) -> st.WalesMedicineDocument:
    """Extractor `ExtractWalesMedicineDocument` (source: `british_isles/wales/medicine.py`, schema: `WalesMedicineDocument`)."""
    return None
