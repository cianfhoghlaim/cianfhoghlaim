// Scotland — Education Scotland Curriculum for Excellence (CfE) Broad General Education (Early-Fourth Level, P1-S3)

enum ScotlandCfELevel {
  CFE_EARLY_LEVEL  @description("Pre-school years and Primary 1 (P1)")
  CFE_FIRST_LEVEL  @description("To the end of Primary 4 (P2-P4)")
  CFE_SECOND_LEVEL @description("To the end of Primary 7 (P5-P7)")
  CFE_THIRD_LEVEL  @description("Secondary S1 to S3")
  CFE_FOURTH_LEVEL @description("Secondary S1 to S3 fourth-level depth before Senior Phase")
}

enum ScotlandCfECurriculumArea {
  EXPRESSIVE_ARTS
  HEALTH_AND_WELLBEING
  LANGUAGES_LITERACY_ENGLISH_GAIDHLIG_SCOTS
  MATHEMATICS_AND_NUMERACY
  RELIGIOUS_AND_MORAL_EDUCATION
  SCIENCES
  SOCIAL_STUDIES
  TECHNOLOGIES
}

class ScotlandCfEExperienceAndOutcome {
  e_and_o_code string       @description("e.g. 'LIT 2-02a', 'ENG 3-12a', 'MNU 2-03a', 'SCN 4-04a', 'GAI 2-11a'")
  level ScotlandCfELevel
  curriculum_area ScotlandCfECurriculumArea
  organizer string          @description("e.g. 'Listening and talking', 'Number, money and measure', 'Planet Earth'")
  statement_en string
  statement_gd string?
  statement_sco string?
  national_benchmarks string[]
}

class ScotlandCfECurriculumSpec {
  provenance BritishIslesCurriculumProvenance
  curriculum_area ScotlandCfECurriculumArea
  levels ScotlandCfELevel[]
  four_capacities_links string[] @description("Successful Learners, Confident Individuals, Responsible Citizens, Effective Contributors")
  experiences_and_outcomes ScotlandCfEExperienceAndOutcome[]
}

function ExtractScotlandCfECurriculum(
  text: string,
  source_url: string
) -> ScotlandCfECurriculumSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Education Scotland Curriculum for Excellence (CfE) Broad General Education Experiences & Outcomes (Es & Os)
    and National Benchmarks across Early, First, Second, Third, and Fourth Levels (Primary P1-P7 and Secondary S1-S3).
    Source URL: {{ source_url }}
    Text:
    {{ text }}
    {{ ctx.output_format }}
  "#
}
