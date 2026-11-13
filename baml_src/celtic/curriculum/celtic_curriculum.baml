// Celtic Curriculum Extraction Schemas
// Extract structured data from Celtic language curriculum documents
//
// Phase 1.1 (2026-09-25 5-phase Celtic overhaul): the duplicate
// `CelticLanguageCurriculum` enum has been removed. All `language` fields
// now reference the canonical `CelticLanguage` enum from
// `baml_src/celtic/sources.baml` (which has all 8 entries: GA, GD, CY, GV, KW,
// EN, SCO, ULS). The canonical enum covers all 6 Celtic languages (the
// curriculum subset) plus the 2 non-Celtic sister variants needed for the
// British-Isles Education Pipeline (EN for English-medium education; SCO + ULS
// for the Ulster-Scots overlay).

enum SubnationVernacularDiscriminator {
  CELTIC_GAEILGE_IE @description("Irish Gaeilge (Republic of Ireland)")
  CELTIC_GAIDHLIG_SC @description("Scottish Gaelic (Scotland)")
  CELTIC_CYMRAEG_WL @description("Welsh Cymraeg (Wales)")
  CELTIC_GAELG_IM @description("Manx Gaelg (Isle of Man)")
  CELTIC_KERNEWEK_KW @description("Cornish Kernewek (Cornwall)")
  CELTIC_BREZHONEG_BR @description("Breton Brezhoneg (Brittany)")
  VERNA_ULSTER_SCOTS @description("Ulster Scots (Northern Ireland & Border Counties)")
}

enum EducationLevelCeltic {
  PRIMARY
  SECONDARY
  HIGHER
}

enum SkillDomain {
  LISTENING
  SPEAKING
  READING
  WRITING
  GRAMMAR
  VOCABULARY
  CULTURE
}

class CelticLearningOutcome {
  id string @description("Unique identifier")
  description string @description("What the learner will achieve")
  skill_domains SkillDomain[] @description("Skills developed")
  prerequisites string[] @description("Prior knowledge required")
  assessable bool @description("Can be formally assessed")
}

class GrammarTopic {
  name string @description("Grammar topic name")
  native_term string? @description("Term in target language")
  description string @description("Explanation of the concept")
  examples CelticExample[] @description("Usage examples")
  difficulty int @description("1-5 difficulty scale")
  common_errors string[] @description("Mistakes learners often make")
}

class CelticExample {
  celtic_text string @description("Text in Celtic language")
  english_translation string @description("English meaning")
  pronunciation string? @description("IPA or guide")
  grammatical_notes string? @description("Grammar explanation")
}

class VocabularySet {
  theme string @description("Vocabulary theme")
  words CelticWord[] @description("Words in the set")
  cultural_context string? @description("Cultural background")
}

class CelticWord {
  word string @description("Word in Celtic language")
  pronunciation string? @description("How to pronounce")
  translations string[] @description("English meanings")
  part_of_speech string @description("noun, verb, adjective, etc.")
  gender string? @description("Grammatical gender if applicable")
  plural string? @description("Plural form")
  mutations string[] @description("Initial mutations")
  example_sentence CelticExample? @description("Example usage")
}

class CurriculumUnit {
  title string @description("Unit title")
  language CelticLanguage @description("Target language")
  level EducationLevelCeltic @description("Education level")
  grade_year string? @description("Specific grade/year")
  nation string @description("Country of origin")
  subnation SubnationVernacularDiscriminator? @description("Subnation vernacular language discriminator")

  learning_outcomes CelticLearningOutcome[] @description("Unit outcomes")
  grammar_topics GrammarTopic[] @description("Grammar covered")
  vocabulary VocabularySet[] @description("Vocabulary themes")

  cultural_content string[] @description("Cultural elements")
  assessment_criteria string[] @description("How to assess")
  resources string[] @description("Suggested resources")
}

// Extract curriculum unit from document
function ExtractCurriculumUnit(
  document: string,
  language: CelticLanguage,
  nation: string
) -> CurriculumUnit {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert at extracting Celtic-language curriculum data from a national curriculum document.

    Source type: PDF text from a Celtic-nation curriculum authority

    Extract:
    - language: the Celtic language
    - stage: the educational stage (primary, secondary, etc.)
    - learning_outcomes: list of learning outcomes with codes
    - assessment_objectives: list of assessment objectives
    - cross_curricular: cross-subject links

    {% if language == 'ga' %}
    - NCCA LO codes use prefix `JC-GAEL-LO-NNN`
    {% elif language == 'cy' %}
    - CBAC (Welsh) LO codes use prefix `CBAC-CYM-LO-NNN`
    {% endif %}

    The 6 Celtic languages are: ga (Irish), cy (Welsh), gd (Scottish Gaelic), br (Breton), kw (Cornish), gv (Manx). Each has its own national curriculum authority.

    {{ ctx.output_format }}

    {{ text }}
  "#
}

// Extract grammar explanation
function ExtractGrammarTopic(
  content: string,
  language: CelticLanguage
) -> GrammarTopic {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert at extracting Celtic-language curriculum data from a national curriculum document.

    Source type: PDF text from a Celtic-nation curriculum authority

    Extract:
    - language: the Celtic language
    - stage: the educational stage (primary, secondary, etc.)
    - learning_outcomes: list of learning outcomes with codes
    - assessment_objectives: list of assessment objectives
    - cross_curricular: cross-subject links

    {% if language == 'ga' %}
    - NCCA LO codes use prefix `JC-GAEL-LO-NNN`
    {% elif language == 'cy' %}
    - CBAC (Welsh) LO codes use prefix `CBAC-CYM-LO-NNN`
    {% endif %}

    The 6 Celtic languages are: ga (Irish), cy (Welsh), gd (Scottish Gaelic), br (Breton), kw (Cornish), gv (Manx). Each has its own national curriculum authority.

    {{ ctx.output_format }}

    {{ text }}
  "#
}

// Extract vocabulary from text
function ExtractVocabulary(
  text: string,
  language: CelticLanguage,
  theme: string?
) -> VocabularySet {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert at extracting Celtic-language curriculum data from a national curriculum document.

    Source type: PDF text from a Celtic-nation curriculum authority

    Extract:
    - language: the Celtic language
    - stage: the educational stage (primary, secondary, etc.)
    - learning_outcomes: list of learning outcomes with codes
    - assessment_objectives: list of assessment objectives
    - cross_curricular: cross-subject links

    {% if language == 'ga' %}
    - NCCA LO codes use prefix `JC-GAEL-LO-NNN`
    {% elif language == 'cy' %}
    - CBAC (Welsh) LO codes use prefix `CBAC-CYM-LO-NNN`
    {% endif %}

    The 6 Celtic languages are: ga (Irish), cy (Welsh), gd (Scottish Gaelic), br (Breton), kw (Cornish), gv (Manx). Each has its own national curriculum authority.

    {{ ctx.output_format }}

    {{ text }}
  "#
}

// Generate learning outcome assessment
class OutcomeAssessment {
  outcome CelticLearningOutcome
  assessment_type string @description("quiz, oral, written, project")
  questions AssessmentQuestion[]
  rubric string[] @description("Grading criteria")
}

class AssessmentQuestion {
  question_text string
  celtic_content string? @description("Celtic language in question")
  question_type string @description("multiple_choice, fill_blank, translation, oral")
  correct_answer string
  distractors string[]? @description("Wrong answers for MC")
  points int
  skill_tested SkillDomain
}

function GenerateAssessment(
  outcome: CelticLearningOutcome,
  language: CelticLanguage,
  question_count: int
) -> OutcomeAssessment {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert at extracting Celtic-language curriculum data from a national curriculum document.

    Source type: PDF text from a Celtic-nation curriculum authority

    Extract:
    - language: the Celtic language
    - stage: the educational stage (primary, secondary, etc.)
    - learning_outcomes: list of learning outcomes with codes
    - assessment_objectives: list of assessment objectives
    - cross_curricular: cross-subject links

    {% if language == 'ga' %}
    - NCCA LO codes use prefix `JC-GAEL-LO-NNN`
    {% elif language == 'cy' %}
    - CBAC (Welsh) LO codes use prefix `CBAC-CYM-LO-NNN`
    {% endif %}

    The 6 Celtic languages are: ga (Irish), cy (Welsh), gd (Scottish Gaelic), br (Breton), kw (Cornish), gv (Manx). Each has its own national curriculum authority.

    {{ ctx.output_format }}

    {{ text }}
  "#
}

// Compare curriculum across Celtic nations
class CurriculumComparison {
  topic string
  nations string[]
  similarities string[]
  differences string[]
  linguistic_connections string[] @description("Shared Celtic features")
  recommendations string[] @description("Cross-curriculum opportunities")
}

function CompareCelticCurricula(
  topic: string,
  irish_content: string?,
  gaelic_content: string?,
  welsh_content: string?
) -> CurriculumComparison {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert at extracting Celtic-language curriculum data from a national curriculum document.

    Source type: PDF text from a Celtic-nation curriculum authority

    Extract:
    - language: the Celtic language
    - stage: the educational stage (primary, secondary, etc.)
    - learning_outcomes: list of learning outcomes with codes
    - assessment_objectives: list of assessment objectives
    - cross_curricular: cross-subject links

    {% if language == 'ga' %}
    - NCCA LO codes use prefix `JC-GAEL-LO-NNN`
    {% elif language == 'cy' %}
    - CBAC (Welsh) LO codes use prefix `CBAC-CYM-LO-NNN`
    {% endif %}

    The 6 Celtic languages are: ga (Irish), cy (Welsh), gd (Scottish Gaelic), br (Breton), kw (Cornish), gv (Manx). Each has its own national curriculum authority.

    {{ ctx.output_format }}

    {{ text }}
  "#
}

// ============================================================================
// Cross-nation curriculum comparison
// Promoted from spaces/_common/baml/hackathon_schemas.baml (2026-06-24).
// Used by:
//   - spaces/meaisin_cliste/curaclam.py (the Curaclam Trasteorann panel)
//   - tuatha/cognify_rules/author_archive_cross_corpus.py (the cross-corpus KG)
// ============================================================================

class CurriculumMapping {
  nation_code string  // "IE" | "NI" | "WLS" | "IM" | "SCT" | "COR" | "BRT"
  nation_name_en string
  nation_name_native string
  curriculum_body string  // e.g. "NCCA", "CCEA", "WJEC", "SQA"
  topic_label_en string
  topic_label_native string?
  year_level string
  topic_code string?  // official code if available
  similar_topics string[]  // topic_codes in other nations
}

class CelticCurriculumComparison {
  topic_query string
  mappings CurriculumMapping[]
  shared_year_levels string[]
  notes string
}

function CompareCelticNations(
  topic_query: string,
  scope: string[]
) -> CelticCurriculumComparison {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert at extracting Celtic-language curriculum data from a national curriculum document.

    Source type: PDF text from a Celtic-nation curriculum authority

    Extract:
    - language: the Celtic language
    - stage: the educational stage (primary, secondary, etc.)
    - learning_outcomes: list of learning outcomes with codes
    - assessment_objectives: list of assessment objectives
    - cross_curricular: cross-subject links

    {% if language == 'ga' %}
    - NCCA LO codes use prefix `JC-GAEL-LO-NNN`
    {% elif language == 'cy' %}
    - CBAC (Welsh) LO codes use prefix `CBAC-CYM-LO-NNN`
    {% endif %}

    The 6 Celtic languages are: ga (Irish), cy (Welsh), gd (Scottish Gaelic), br (Breton), kw (Cornish), gv (Manx). Each has its own national curriculum authority.

    {{ ctx.output_format }}

    {{ text }}
  "#
}

// ============================================================================
// EXTRACTION FUNCTION (added 2026-07-17 for the gaois-celtic-language-pipeline-v1 change)
// ============================================================================

// Per-nation curriculum specification for any of the 6 Celtic languages
// (Irish, Scottish Gaelic, Welsh, Manx, Cornish, Breton)
class CelticCurriculumSpec {
  language CelticLanguage @description("Which Celtic language")
  nation_code string @description("ISO 3166-1 alpha-3 (e.g., IRL, GBR, FRA)")
  education_level EducationLevelCeltic @description("Primary / Secondary / Higher")
  year_levels string[] @description("Year levels covered (e.g., ['Junior Infants', 'Senior Infants', '1st', '2nd'])")
  curriculum_body string @description("Authoritative body (NCCA, SQA, WJEC, etc.)")
  framework_name string @description("Official framework name")
  framework_name_native string? @description("Framework name in the native Celtic language")
  learning_outcomes CelticLearningOutcome[] @description("Per-level learning outcomes")
  assessment_methods string[] @description("Assessment methods used")
  cultural_context string? @description("Cultural background for the curriculum")
}

// Extract a structured Celtic-language curriculum specification from any
// Celtic-language curriculum document. Uses `uccix-mistral-24b` (Irish) or
// `gemma-4-26B-A4B` (Welsh/Scottish/Breton) via LlamaSwap routing.
function ExtractCelticCurriculum(
  text: string,
  language: CelticLanguage
) -> CelticCurriculumSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert at extracting Celtic-language curriculum data from a national curriculum document.

    Source type: PDF text from a Celtic-nation curriculum authority

    Extract:
    - language: the Celtic language
    - stage: the educational stage (primary, secondary, etc.)
    - learning_outcomes: list of learning outcomes with codes
    - assessment_objectives: list of assessment objectives
    - cross_curricular: cross-subject links

    {% if language == 'ga' %}
    - NCCA LO codes use prefix `JC-GAEL-LO-NNN`
    {% elif language == 'cy' %}
    - CBAC (Welsh) LO codes use prefix `CBAC-CYM-LO-NNN`
    {% endif %}

    The 6 Celtic languages are: ga (Irish), cy (Welsh), gd (Scottish Gaelic), br (Breton), kw (Cornish), gv (Manx). Each has its own national curriculum authority.

    {{ ctx.output_format }}

    {{ text }}
  "#
}
