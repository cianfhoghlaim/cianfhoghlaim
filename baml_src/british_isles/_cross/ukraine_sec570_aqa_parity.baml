// British Isles Cross-National Ukrainian Qualification Parity
// Retained ONLY for official British Isles qualifications:
//   1. Ireland SEC Leaving Certificate Subject 570 (Ukrainian HL/OL)
//   2. England AQA GCSE Ukrainian (8688)

// Ukraine education extraction and British Isles cross-national qualification schema.
//
// Bridges the Ministry of Education and Science of Ukraine (MESU / NUSh - New Ukrainian School)
// with host nation qualification systems:
//   1. Ireland SEC Subject 570 (Leaving Certificate Ukrainian - Ordinary & Higher Level)
//   2. UK AQA GCSE Ukrainian qualification framework & Department for Education parity
//
// Trilingual support: Ukrainian (uk), English (en), and Irish (ga).

enum UkrainianCurriculumSystem {
  UKRAINE_MES_NUSH @description("Ministry of Education and Science of Ukraine - New Ukrainian School")
  IRELAND_SEC_SUBJECT_570 @description("State Examinations Commission Ireland - Leaving Certificate Subject 570")
  UK_AQA_GCSE_UKRAINIAN @description("UK Assessment and Qualifications Alliance GCSE Ukrainian qualification")
}

enum CEFRLevel {
  A1 @description("Breakthrough / Beginner")
  A2 @description("Waystage / Elementary")
  B1 @description("Threshold / Intermediate")
  B2 @description("Vantage / Upper Intermediate")
  C1 @description("Effective Operational Proficiency / Advanced")
  C2 @description("Mastery / Proficiency")
}

enum LanguageAssessmentSkill {
  LISTENING_COMPREHENSION @description("Aural understanding from spoken audio or broadcast recordings")
  READING_COMPREHENSION @description("Textual analysis of literary, journalistic, and contemporary prose")
  WRITTEN_PRODUCTION @description("Formal essays, cultural commentary, letters, and grammatical accuracy")
  ORAL_INTERACTION @description("Spoken conversational dialogue, visual presentation, and pronunciation")
}

class AssessmentComponentRubric {
  skill LanguageAssessmentSkill
  max_marks int @description("Maximum marks available for this component")
  cefr_target CEFRLevel @description("Target CEFR band for benchmark assessment")
  assessment_criteria string[] @description("Specific rubrics (e.g. lexical range, syntactic complexity, register)")
}

class CrossNationalUkrainianAssessment {
  qualification_code string @description("e.g. SEC-570-HL, SEC-570-OL, or AQA-8688-GCSE")
  system UkrainianCurriculumSystem
  level_name string @description("Higher Level, Ordinary Level, or GCSE Foundation/Higher")
  title_uk string @description("Title in Ukrainian")
  title_en string @description("Title in English")
  title_ga string? @description("Title in Irish Gaeilge")
  cefr_alignment CEFRLevel
  components AssessmentComponentRubric[]
  total_marks int
  oral_weighting_percentage int @description("Percentage assigned to oral examination (e.g. 20-25%)")
  aural_weighting_percentage int @description("Percentage assigned to listening comprehension (e.g. 20-25%)")
  written_weighting_percentage int @description("Percentage assigned to written/reading comprehension (e.g. 50-60%)")
  cross_nation_equivalent_code string? @description("Mapped counterpart qualification in UK or Ireland")
}

class UkraineEducationDocument {
  ministry_education_science_id string @description("The canonical per-education document id")
  country_code string @description("ISO 3166-1 alpha-3 (lowercase, e.g. ukr)")
  language string @description("Language code (uk, en, ga)")
  title string
  summary string?
  publication_date string?
  source_url string
  content_hash string?
  cross_national_assessment CrossNationalUkrainianAssessment?
}

function ExtractUkraineEducationDocument(
  country_code: string,
  language: string,
  text: string
) -> UkraineEducationDocument {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert bilingual educational linguist. Extract the Ukrainian education document,
    cross-referencing national curriculum specifications and qualification standards.

    Country code: {{ country_code }}
    Language: {{ language }}

    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}

function ExtractCrossNationalUkrainianAssessment(
  text: string,
  system: UkrainianCurriculumSystem
) -> CrossNationalUkrainianAssessment {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert cross-national qualifications evaluator for European languages.
    Extract the qualification specification, CEFR alignment, assessment skills breakdown,
    and reciprocal equivalents between Ireland SEC Subject 570 and UK GCSE Ukrainian.

    Curriculum System: {{ system }}

    Document Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
