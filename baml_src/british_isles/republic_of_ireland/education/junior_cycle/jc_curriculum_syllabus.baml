// Republic of Ireland — NCCA Junior Cycle Subject Specification (Years 1-3, Ages 12-15)

class IEJCLearningOutcome {
  lo_code string            @description("e.g. 'N.2', 'AF.4', 'OL1', 'R6', 'CW3'")
  strand_code string
  strand_title_en string
  strand_title_ga string?
  outcome_en string
  outcome_ga string?
  action_verbs string[]
}

class IEJCCurriculumSyllabus {
  provenance BritishIslesCurriculumProvenance
  subject_slug string       @description("e.g. 'english', 'gaeilge', 'mathematics', 'science', 'history', 'geography'")
  subject_name_en string
  subject_name_ga string?
  first_year_of_teaching int?
  total_hours int           @description("Typically 200 or 240 hours across 3 years")
  key_skills string[]       @description("Subset of the 8 NCCA Junior Cycle Key Skills")
  statements_of_learning string[] @description("Mapped SOL1-SOL24 codes")
  strands string[]
  learning_outcomes IEJCLearningOutcome[]
  cba_1_title string?
  cba_2_title string?
  assessment_task_pct int   @description("Typically 10% SEC Assessment Task + 90% Final Exam")
}

function ExtractIrelandJCSyllabus(
  text: string,
  subject_slug: string,
  source_url: string
) -> IEJCCurriculumSyllabus {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Republic of Ireland NCCA Junior Cycle subject specification for '{{ subject_slug }}'.

    Source URL: {{ source_url }}
    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
