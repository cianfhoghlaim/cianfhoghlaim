// =============================================================================
// Subject Rubric Functions (split from curriculum_extraction.baml)
// Rubric generation + scoring + comparison functions for Leaving Certificate subjects.
// =============================================================================

function ExtractSubjectRubric(
  text: string,
  subject: string,
  level: ExamLevel,
  exam_years: int[]
) -> SubjectRubric {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    You are an expert extractor. From the input below, extract every field
    in the return type according to the @description decorators on the
    class definition. Preserve the canonical field names + types.

        subject: {{ subject }}
    level: {{ level }}
    exam_years: {{ exam_years }}

    {{ ctx.output_format }}

    {{ text }}
  "#
}


function ScoreEssayAgainstRubric(
  essay: string,
  subject: string,
  level: ExamLevel,
  rubric_text: string
) -> RubricScore {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    You are an expert extractor. From the input below, extract every field
    in the return type according to the @description decorators on the
    class definition. Preserve the canonical field names + types.

    {{ ctx.output_format }}

    essay: {{ essay }}
subject: {{ subject }}
level: {{ level }}
rubric_text: {{ rubric_text }}
  "#
}


function CompareMarkingSchemes(
  year_a: int,
  year_b: int,
  scheme_a: string,
  scheme_b: string,
  subject: string
) -> MarkingSchemeDiff {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    You are an expert extractor. From the input below, extract every field
    in the return type according to the @description decorators on the
    class definition. Preserve the canonical field names + types.

    {{ ctx.output_format }}

    year_a: {{ year_a }}
year_b: {{ year_b }}
scheme_a: {{ scheme_a }}
scheme_b: {{ scheme_b }}
subject: {{ subject }}
  "#
}


function LazyExtractExamPaper(
  text: string,
  subject: string,
  year: int,
  level: ExamLevel
) -> ExamPaper {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    You are an expert extractor. From the input below, extract every field
    in the return type according to the @description decorators on the
    class definition. Preserve the canonical field names + types.

        subject: {{ subject }}
    year: {{ year }}
    level: {{ level }}

    {{ ctx.output_format }}

    {{ text }}
  "#
}
