// Republic of Ireland — NCCA Primary Curriculum Framework (2023/2025) & Primary Language/STEM/SESE Specs
// Covers English-medium (T2) and Gaelscoil / Gaeltacht (T1) Junior Infants through 6th Class.

enum IEPrimaryStage {
  STAGE_1_INFANTS   @description("Junior Infants & Senior Infants (Ages 4-6)")
  STAGE_2_FIRST_SEC @description("1st Class & 2nd Class (Ages 6-8)")
  STAGE_3_THIRD_FOU @description("3rd Class & 4th Class (Ages 8-10)")
  STAGE_4_FIFTH_SIX @description("5th Class & 6th Class (Ages 10-12)")
}

enum IEPrimaryCurriculumArea {
  LANGUAGE                       @description("English (T1/T2) and Gaeilge (T1/T2) + Modern Foreign Languages Stage 3-4")
  STEM_EDUCATION                 @description("Mathematics, Science, and Technology")
  WELLBEING                      @description("Physical Education and Social, Personal and Health Education (SPHE)")
  ARTS_EDUCATION                 @description("Visual Arts, Music, and Drama")
  SOCIAL_ENVIRONMENTAL_EDUCATION @description("History and Geography (SEE / SESE)")
  PATRON_PROGRAMME               @description("Religious / Ethical / Multi-denominational Patron's Programme")
}

class IEPrimaryLearningOutcome {
  outcome_code string       @description("e.g. 'PLC-EN-R-S2-LO4' or 'PMC-ALG-S3-LO2'")
  strand string
  element string?
  stage IEPrimaryStage
  statement_en string
  statement_ga string?
  progression_milestones string[]
}

class IEPrimaryCurriculumSpec {
  provenance BritishIslesCurriculumProvenance
  curriculum_area IEPrimaryCurriculumArea
  subject_title_en string
  subject_title_ga string?
  is_t1_irish_medium bool
  key_competencies string[]
  strands string[]
  learning_outcomes IEPrimaryLearningOutcome[]
  pedagogical_guidance string[]
}

function ExtractIrelandPrimaryCurriculumSpec(
  text: string,
  source_url: string
) -> IEPrimaryCurriculumSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Republic of Ireland NCCA Primary Curriculum specification (English and/or Gaeilge T1/T2)
    across Stages 1-4 (Junior Infants to 6th Class), preserving bilingual learning outcomes where present.

    Source URL: {{ source_url }}
    Document Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
