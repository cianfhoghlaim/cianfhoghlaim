// =============================================================================
// Curriculum Relationship & Full-Document Extraction Functions
// Consumed by `agents/baml_integration.py` (`EnhancedBAMLExtractionPipeline`)
// and the 5-stage curriculum knowledge-graph cognify pass.
// =============================================================================

class CurriculumSpecification {
  document_id string @description("Unique document identifier")
  title string @description("Full specification title in English")
  title_ga string? @description("Official Gaeilge title preserving síneadh fadas")
  subject string @description("Canonical subject slug, e.g. 'mathematics', 'chemistry'")
  cycle string @description("Education cycle, e.g. 'primary', 'junior_cycle', 'senior_cycle'")
  language string @description("Document language ('en' or 'ga')")
  version_year int @description("Specification publication or first-teaching year")
  strands CurriculumStrand[] @description("Extracted curriculum strands and learning outcomes")
  learning_outcomes EnhancedLearningOutcome[] @description("Flattened list of all learning outcomes")
  assessment_info AssessmentInfo? @description("Assessment component weightings and exam info")
  rationale string? @description("Subject rationale and aims")
  total_hours int? @description("Recommended teaching hours")
}

function ExtractCurriculumSpecification(
  document_text: string,
  subject: string,
  cycle: string,
  language: string
) -> CurriculumSpecification {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert Republic of Ireland NCCA curriculum analyst.
    Extract a complete `CurriculumSpecification` for subject `{{ subject }}` (`{{ cycle }}`, language `{{ language }}`) from the specification document below, including all strands, coded learning outcomes, key skills, and assessment weightings. Preserve Irish síneadh fadas (áéíóúÁÉÍÓÚ) wherever Gaeilge text appears.

    {{ ctx.output_format }}

    DOCUMENT TEXT:
    {{ document_text }}
  "#
}

function ExtractExamPaperStructure(
  document_text: string,
  subject: string,
  year: int,
  level: string,
  paper_number: int
) -> ExamPaper {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert State Examinations Commission (SEC) examination paper analyst.
    Extract the complete `ExamPaper` structure (sections, numbered questions, sub-parts, mark allocations, choice rules, and mapped learning outcome codes) for `{{ subject }}` ({{ year }}, {{ level }}, Paper {{ paper_number }}).

    {{ ctx.output_format }}

    DOCUMENT TEXT:
    {{ document_text }}
  "#
}

function ExtractMarkingScheme(
  document_text: string,
  subject: string,
  year: int,
  level: string
) -> MarkingScheme {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert State Examinations Commission (SEC) Chief Examiner marking-scheme analyst.
    Extract the structured `MarkingScheme` (general marking guidelines, per-question mark breakdowns, partial credit rules, and acceptable alternative solutions) for `{{ subject }}` ({{ year }}, {{ level }}).

    {{ ctx.output_format }}

    DOCUMENT TEXT:
    {{ document_text }}
  "#
}

function ExtractExaminerReportInsights(
  document_text: string,
  subject: string,
  year: int,
  level: string
) -> ExaminerReport {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert SEC Chief Examiner report analyst.
    Extract a structured `ExaminerReport` for `{{ subject }}` ({{ year }}, {{ level }}), capturing overall commentary, candidate performance trends, statistical grade distributions, per-question common errors, exemplar responses, and pedagogical recommendations.

    {{ ctx.output_format }}

    DOCUMENT TEXT:
    {{ document_text }}
  "#
}

function MapOutcomesToExamQuestions(
  learning_outcomes: EnhancedLearningOutcome[],
  exam_paper: ExamPaper
) -> OutcomeQuestionMapping[] {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    Map each NCCA curriculum `LearningOutcome` to the primary and secondary examination questions that assess it in the provided `ExamPaper`, assigning a calibrated confidence score in [0.0, 1.0] and concise pedagogical rationale.

    Learning outcomes:
    {{ learning_outcomes }}

    Exam paper:
    {{ exam_paper }}

    {{ ctx.output_format }}
  "#
}

function ExtractLearningOutcomeRelationships(
  source_outcome: LearningOutcome,
  target_outcomes: LearningOutcome[],
  subject_context: string
) -> RelationshipExtractionResult {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    Analyze the pedagogical relationships (prerequisite, builds-on, cross-curricular equivalence, or application) between `source_outcome` and `target_outcomes` within `{{ subject_context }}`.

    source_outcome: {{ source_outcome }}
    target_outcomes: {{ target_outcomes }}

    {{ ctx.output_format }}
  "#
}

function ExtractSkillsFromOutcome(
  outcome: LearningOutcome,
  curriculum_context: string
) -> SkillExtractionResult {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    Extract the cognitive, procedural, and key curriculum skills developed and assessed by `outcome` within `{{ curriculum_context }}`.

    outcome: {{ outcome }}

    {{ ctx.output_format }}
  "#
}

function ExtractCurriculumFromDocument(
  document_text: string,
  subject: string,
  level: EducationLevel
) -> ExtractedCurriculumDocument {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    Extract all structured curriculum sections and coded `LearningOutcome` records for `{{ subject }}` at level `{{ level }}` from the document below.

    {{ ctx.output_format }}

    DOCUMENT TEXT:
    {{ document_text }}
  "#
}

function IdentifyPrerequisiteChain(
  target_outcome: LearningOutcome,
  available_outcomes: LearningOutcome[],
  max_depth: int
) -> LearningOutcome[] {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    Identify the ordered prerequisite chain of up to `{{ max_depth }}` foundational learning outcomes from `available_outcomes` required before mastering `target_outcome`.

    target_outcome: {{ target_outcome }}
    available_outcomes: {{ available_outcomes }}

    {{ ctx.output_format }}
  "#
}
