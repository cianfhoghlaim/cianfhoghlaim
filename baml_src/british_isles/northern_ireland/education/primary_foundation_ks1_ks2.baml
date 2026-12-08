// Northern Ireland — CCEA Statutory Primary Curriculum (Foundation Stage, Key Stage 1, Key Stage 2)

enum NIPrimaryStage {
  NI_FOUNDATION_STAGE @description("Years 1 & 2 (Ages 4-6)")
  NI_KEY_STAGE_1      @description("Years 3 & 4 (Ages 6-8)")
  NI_KEY_STAGE_2      @description("Years 5, 6 & 7 (Ages 8-11)")
}

enum NIAreaOfLearning {
  LANGUAGE_AND_LITERACY
  MATHEMATICS_AND_NUMERACY
  THE_ARTS
  THE_WORLD_AROUND_US
  PERSONAL_DEVELOPMENT_AND_MUTUAL_UNDERSTANDING
  PHYSICAL_EDUCATION
  RELIGIOUS_EDUCATION
}

class NIPrimaryStrandOutcome {
  strand_code string
  strand_title_en string
  strand_title_ga string?
  stage NIPrimaryStage
  statutory_requirements_en string[]
  statutory_requirements_ga string[]
  cross_curricular_skills string[] @description("Communication, Using Mathematics, Using ICT")
  thinking_skills_capabilities string[] @description("Managing Information, Thinking/Problem-Solving, Being Creative, Working with Others, Self-Management")
}

class NIPrimaryCurriculumSpec {
  provenance BritishIslesCurriculumProvenance
  area_of_learning NIAreaOfLearning
  is_irish_medium bool
  stages NIPrimaryStage[]
  strands NIPrimaryStrandOutcome[]
}

function ExtractNIPrimaryCurriculum(
  text: string,
  source_url: string
) -> NIPrimaryCurriculumSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Northern Ireland CCEA Primary Curriculum specification (Foundation Stage, Key Stage 1, Key Stage 2)
    across English-medium and/or Irish-medium (Curaclam Thuaisceart Éireann).

    Source URL: {{ source_url }}
    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
