"""Transpiled `@structured_extractor` definitions for domain `_shared`."""
from __future__ import annotations

from typing import Any

from cianfhoghlaim.structured_output import structured_extractor

@structured_extractor(
    name="DomainExtractor_CelticCurriculum",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language curriculum data from a national curriculum document.\n\n    Source type: PDF text from a Celtic-nation curriculum authority\n\n    Extract:\n    - language: the Celtic language\n    - stage: the educational stage (primary, secondary, etc.)\n    - learning_outcomes: list of learning outcomes with codes\n    - assessment_objectives: list of assessment objectives\n    - cross_curricular: cross-subject links\n\n\n    The 6 Celtic languages are: ga (Irish), cy (Welsh), gd (Scottish Gaelic), br (Breton), kw (Cornish), gv (Manx). Each has its own national curriculum authority.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_CelticCurriculum(text: Any = None) -> Any:
    """Extractor `DomainExtractor_CelticCurriculum` (source: `_shared/templates/celtic_curriculum.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_CelticGrammarPatterns",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language grammar patterns from a pedagogical text.\n\n    Source type: markdown pedagogical text\n\n    Extract:\n    - language: the Celtic language (ga, cy, gd, br, kw, gv)\n    - pattern_name: the name of the grammar pattern (e.g. \'Irish mutations\')\n    - examples: list of example sentences demonstrating the pattern\n    - rules: list of formal rules for the pattern\n    - related_patterns: list of cross-references to related patterns\n\n\n    Celtic mutations are the most distinctive feature. Always capture the input → output transformation explicitly.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_CelticGrammarPatterns(text: Any = None) -> Any:
    """Extractor `DomainExtractor_CelticGrammarPatterns` (source: `_shared/templates/celtic_grammar_patterns.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_CelticTearma",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_CelticTearma(text: Any = None) -> Any:
    """Extractor `DomainExtractor_CelticTearma` (source: `_shared/templates/celtic_tearma.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_IrelandJcStage",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert Irish Junior Cycle (ages 12-15) curriculum extractor for the 8 NCCA JC subjects.\n\n    Pre-extraction standardisation (Phase 1.5):\n      The `text` argument has been pre-processed by StandardizeIrish\n      (see schemas_src/celtic/standardize.py:StandardizeIrish):\n        1. Wikitext markup stripped (ref, template, image, span)\n        2. TN6 hyperlinks stripped (markdown + HTML + bare URLs)\n        3. Teanglann audio links captured (separate field on output)\n        4. Caighdean Oifigiúil standardisation applied (pre-1936 → modern)\n        5. Per-segment diffs recorded in dialect_variants[]\n\n    Source type: PDF text from NCCA Junior Cycle specifications\n\n    Extract:\n    - subject: the JC subject slug\n    - learning_outcomes: list of LOs with codes (JC-<SUBJ>-LO-NNN)\n    - strand_elements: list of strand elements\n    - cba_objectives: Classroom-Based Assessment objectives\n    - assessment_objectives: final exam assessment objectives\n\n\n    Junior Cycle has a different assessment structure (CBA + final exam) than Leaving Cert. Always capture both the CBA objectives and the final exam objectives.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_IrelandJcStage(text: Any = None) -> Any:
    """Extractor `DomainExtractor_IrelandJcStage` (source: `_shared/templates/ireland_jc_stage.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_IrelandLcStage",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert Irish Leaving Certificate (Senior Cycle) curriculum extractor for the 14 NCCA LC subjects.\n\n    Pre-extraction standardisation (Phase 1.4):\n      The `text` argument has been pre-processed by StandardizeIrish\n      (see schemas_src/celtic/standardize.py:StandardizeIrish):\n        1. Wikitext markup stripped (ref, template, image, span)\n        2. TN6 hyperlinks stripped (markdown + HTML + bare URLs)\n        3. Teanglann audio links captured (separate field on output)\n        4. Caighdean Oifigiúil standardisation applied (pre-1936 → modern)\n        5. Per-segment diffs recorded in dialect_variants[]\n\n    Source type: PDF text from NCCA syllabus documents\n\n    Extract:\n    - subject: the LC subject slug\n    - level: the level (OL, HL, FDN)\n    - module_topics: list of module / strand topics\n    - learning_outcomes: list of LOs with codes (LC-<SUBJ>-LO-NNN)\n    - assessment_objectives: NCCA assessment objectives\n\n\n    The LC syllabus structure is well-documented by NCCA. Cross-link LOs to the NCCA published syllabus documents.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_IrelandLcStage(text: Any = None) -> Any:
    """Extractor `DomainExtractor_IrelandLcStage` (source: `_shared/templates/ireland_lc_stage.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_IrelandUniversityModule",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting University of Galway (or Irish university) module syllabus data from PDF.\n\n    Source type: PDF text from a university module descriptor\n\n    Extract:\n    - module_code: the canonical module code (e.g. \'MA216\')\n    - module_title: the module title\n    - credits: ECTS credits\n    - learning_outcomes: list of LOs\n    - assessment_breakdown: breakdown of assessment weightings\n    - prerequisites: list of prerequisite modules\n\n    \n\n    University module descriptors follow a common template. The module_code is the canonical identifier (cross-reference with the University of Galway module registry).\n\n    \n\n    {{ text }}',
)
def DomainExtractor_IrelandUniversityModule(text: Any = None) -> Any:
    """Extractor `DomainExtractor_IrelandUniversityModule` (source: `_shared/templates/ireland_university_module.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_IrelandWebContent",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured data from Irish education web pages.\n\n    Source type: markdown from a scraped web page (NCCA, gov.ie, examinations.ie)\n\n    Extract:\n    - title: the page title\n    - publication_date: ISO 8601 publication date\n    - subject_area: the subject area covered (if any)\n    - key_findings: list of key findings or facts\n    - links: list of related URLs\n\n\n    The web content extractor handles pages from NCCA, gov.ie, examinations.ie, and Scoilnet. Always preserve the canonical URL.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_IrelandWebContent(text: Any = None) -> Any:
    """Extractor `DomainExtractor_IrelandWebContent` (source: `_shared/templates/ireland_web_content.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_IslesGrading",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting grading system data (boundaries, distributions, comparability) from a British Isles exam board PDF.\n\n    Source type: PDF text from a grade boundaries bulletin\n\n    Extract:\n    - exam_board: the exam board\n    - subject: the subject slug\n    - year: the exam year\n    - grade_boundaries: map of grade → minimum mark\n    - grade_distribution: list of grade distribution entries (count + percentage)\n\n\n    Grade boundaries are released annually after the exam. Always capture the year explicitly.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_IslesGrading(text: Any = None) -> Any:
    """Extractor `DomainExtractor_IslesGrading` (source: `_shared/templates/isles_grading.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_IslesMarkingScheme",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured marking scheme guidelines from a British Isles exam marking PDF.\n\n    Source type: PDF text from a marking scheme / chief examiner report\n\n    Extract:\n    - exam_board: the exam board (AQA, OCR, Edexcel, NCCA, SQA, CBAC, CCEA)\n    - subject: the subject slug\n    - year: the exam year\n    - marking_bands: list of marking bands with mark ranges\n    - common_mistakes: list of common student mistakes\n    - model_answers: list of model answers for high-mark questions\n\n\n    Marking schemes differ by exam board. Always capture the board-specific band naming convention.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_IslesMarkingScheme(text: Any = None) -> Any:
    """Extractor `DomainExtractor_IslesMarkingScheme` (source: `_shared/templates/isles_marking_scheme.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_IslesStatistics",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting education statistics from a British Isles statistical bulletin.\n\n    Source type: PDF text from a government statistics office (CSO, ONS, NRS, NISRA)\n\n    Extract:\n    - publication: the canonical publication name\n    - publication_date: ISO 8601 publication date\n    - cohort: the cohort year(s) covered\n    - data_points: list of data points with year + value + jurisdiction\n    - methodology: link or description of the methodology\n\n\n    Statistics are versioned by year. Always capture the publication_date + the cohort year separately.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_IslesStatistics(text: Any = None) -> Any:
    """Extractor `DomainExtractor_IslesStatistics` (source: `_shared/templates/isles_statistics.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_ProcessingAuthorArchive",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting author/creator metadata from an archival document.\n\n    Source type: PDF text + filename\n\n    Extract:\n    - author_name: full name of the primary author/creator\n    - author_role: their role/title at time of creation\n    - organization: the affiliated organization (if any)\n    - publication_year: ISO year of publication or creation\n    - archive_collection: the canonical archive collection name\n    - shelfmark: the canonical shelfmark / call number\n\n    \n\n    The author archive includes a mix of academics, politicians, and educators. Use the document content (not the filename) to determine role and organization.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_ProcessingAuthorArchive(text: Any = None) -> Any:
    """Extractor `DomainExtractor_ProcessingAuthorArchive` (source: `_shared/templates/processing_author_archive.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_ProcessingCircularExtraction",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured metadata from an Irish government education circular.\n\n    Source type: PDF text from gov.ie / Department of Education\n\n    Extract:\n    - circular_number: the canonical circular number (e.g. \'0059/2026\')\n    - issuing_department: the department that issued the circular\n    - issue_date: ISO 8601 date of issue\n    - subject: the subject of the circular\n    - summary: 2-3 sentence executive summary\n    - action_required: what schools/principals are required to do\n\n    \n\n    The circular_number follows the pattern NNNN/YYYY. Cross-link to the affected LC subjects when possible.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_ProcessingCircularExtraction(text: Any = None) -> Any:
    """Extractor `DomainExtractor_ProcessingCircularExtraction` (source: `_shared/templates/processing_circular_extraction.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_ProcessingCvExtraction",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured CV / resume data from a PDF.\n\n    Source type: PDF text from a CV or resume\n\n    Extract:\n    - name: the full name of the candidate\n    - email: primary email address\n    - education: list of education entries (degree, institution, year)\n    - experience: list of work experience entries\n    - publications: list of publications (if present)\n\n    \n\n    The CV is used for portfolio/agent attribution. Preserve the canonical ordering of education + experience entries.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_ProcessingCvExtraction(text: Any = None) -> Any:
    """Extractor `DomainExtractor_ProcessingCvExtraction` (source: `_shared/templates/processing_cv_extraction.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_ProcessingGameContent",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured game content from a game design document.\n\n    Source type: markdown game design document\n\n    Extract:\n    - game_title: the title of the game\n    - mechanics: list of game mechanics with descriptions\n    - levels: list of levels with difficulty + learning objectives\n    - subject_focus: the canonical subject slug (chemistry, mathematics, etc.)\n    - age_range: the target age range (e.g. \'12-15\')\n\n    \n\n    The game content is used by the Túatha educational MMO. The age_range + subject_focus drive the cohort matching.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_ProcessingGameContent(text: Any = None) -> Any:
    """Extractor `DomainExtractor_ProcessingGameContent` (source: `_shared/templates/processing_game_content.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_ProcessingGeminiReport",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured metadata from a Gemini deep research report PDF.\n\n    Source type: PDF text (gemini_deep_research_*.pdf)\n\n    Extract:\n    - title: the report title\n    - summary: 2-3 sentence executive summary\n    - findings: list of key findings with section headings\n    - citations: list of cited URLs with section context\n    - methodology: description of the research methodology used\n\n    \n\n    The Gemini reports are typically 20-50 page PDFs with rich citation networks. Preserve citation context (page number + section).\n\n    \n\n    {{ text }}',
)
def DomainExtractor_ProcessingGeminiReport(text: Any = None) -> Any:
    """Extractor `DomainExtractor_ProcessingGeminiReport` (source: `_shared/templates/processing_gemini_report.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="DomainExtractor_ProcessingStyleTransfer",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at generating a style transfer specification from a reference prompt.\n\n    Source type: free-form reference prompt text\n\n    Extract:\n    - style_name: the canonical style name (e.g. \'ukiyo-e\', \'watercolor\')\n    - palette: list of hex colour codes for the style\n    - line_work: description of the line work characteristics\n    - era: the era or time period the style evokes\n    - subject_matter: the typical subject matter for this style\n\n    \n\n    The style transfer spec drives a downstream image generation flow. The palette + line_work are the most critical fields.\n\n    \n\n    {{ text }}',
)
def DomainExtractor_ProcessingStyleTransfer(text: Any = None) -> Any:
    """Extractor `DomainExtractor_ProcessingStyleTransfer` (source: `_shared/templates/processing_style_transfer.py`, schema: `string`)."""
    return None
