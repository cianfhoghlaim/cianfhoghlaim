// =============================================================================
// Curriculum Relationship Functions (split from curriculum_extraction.baml)
// Cross-stage relationship extraction functions for the 5-stage cognify pass.
// =============================================================================

function ExtractLearningOutcomeRelationships(
  source_outcome: LearningOutcome,
  target_outcomes: LearningOutcome[],
  subject_context: string
) -> RelationshipExtractionResult {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    You are an expert extractor. From the input below, extract every field
    in the return type according to the @description decorators on the
    class definition. Preserve the canonical field names + types.

    {{ ctx.output_format }}

    source_outcome: {{ source_outcome }}
target_outcomes: {{ target_outcomes }}
subject_context: {{ subject_context }}
  "#
}


function ExtractSkillsFromOutcome(
  outcome: LearningOutcome,
  curriculum_context: string
) -> SkillExtractionResult {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    You are an expert extractor. From the input below, extract every field
    in the return type according to the @description decorators on the
    class definition. Preserve the canonical field names + types.

    {{ ctx.output_format }}

    outcome: {{ outcome }}
curriculum_context: {{ curriculum_context }}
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
    You are an expert extractor. From the input below, extract every field
    in the return type according to the @description decorators on the
    class definition. Preserve the canonical field names + types.

    {{ ctx.output_format }}

    document_text: {{ document_text }}
subject: {{ subject }}
level: {{ level }}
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
    You are an expert extractor. From the input below, extract every field
    in the return type according to the @description decorators on the
    class definition. Preserve the canonical field names + types.

    {{ ctx.output_format }}

    target_outcome: {{ target_outcome }}
available_outcomes: {{ available_outcomes }}
max_depth: {{ max_depth }}
  "#
}
