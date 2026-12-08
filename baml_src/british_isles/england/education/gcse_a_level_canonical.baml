// England — Unified Multi-Board GCSE (9-1) & GCE AS/A-Level Canonical Qualification Schema (AQA, OCR, Pearson Edexcel)

enum EnglandExamBoard {
  AQA
  OCR
  PEARSON_EDEXCEL
}

enum EnglandSecondaryQualLevel {
  GCSE_9_1
  AS_LEVEL
  A_LEVEL
}

class EnglandAssessmentObjectiveWeighting {
  ao_code string            @description("AO1, AO2, AO3, AO4")
  description string
  weighting_pct float
}

class EnglandCanonicalQualSpec {
  provenance BritishIslesCurriculumProvenance
  board EnglandExamBoard
  qual_level EnglandSecondaryQualLevel
  spec_code string          @description("e.g. '8300', 'J277', '1MA1', '7402', 'H446', '9MA0'")
  subject_title string
  tiering_available bool    @description("True for tiered GCSEs (Foundation 1-5 / Higher 4-9)")
  first_teaching_year int?
  assessment_objectives EnglandAssessmentObjectiveWeighting[]
  paper_components string[]
  topic_modules string[]
  has_practical_endorsement bool
}

function ExtractEnglandCanonicalQualSpec(
  text: string,
  board: EnglandExamBoard,
  qual_level: EnglandSecondaryQualLevel,
  source_url: string
) -> EnglandCanonicalQualSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the England {{ board }} {{ qual_level }} qualification specification, spec code, Assessment Objectives (AO1-AO4),
    paper components, and topic modules.

    Source URL: {{ source_url }}
    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
