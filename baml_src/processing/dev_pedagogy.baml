// Recursive Formative Codebase Pedagogy — BAML schema (zero-egress Zone-B).
//
// Maps our own plan -> plan-critique -> edit -> verification -> GitOps loop
// onto the exact same educational primitives used by BIEP v3 / NCCE Computing /
// Tuatha MMO:
//   - NCCE PRIMM stages (PREDICT, INVESTIGATE, MODIFY, RUN, MAKE)
//   - NCCA Senior Cycle 7 Key Competencies (mirrors sruth/tuatha/tuatha/badges/schema.py)
//   - 5-Rung Evidence Ladder
//
// PRIVACY INVARIANT: Both functions MUST route strictly to local zero-egress
// `UnslothGemma4` (http://localhost:8888/v1). Raw `stedding/dev_telemetry/`
// transcripts and plan drafts never egress to cloud APIs.

enum EngineeringPRIMMStage {
  PREDICT      @description("Initial implementation_plan.md v1 hypothesis before editing code")
  INVESTIGATE  @description("Formative feedback, critique, open-question resolution, and plan revisions v1->vN")
  MODIFY       @description("Concrete codebase edits across packages, sruth/* verticals, or Bonneagar stacks")
  RUN          @description("Automated verification: ruff, tsc, biome, pytest, Bombadil PBT, stack-doctor, CI")
  MAKE         @description("Sanitized transferable learning outcome graduated to ledger, CocoIndex, and SessionStart recall")
}

enum EngineeringEvidenceRung {
  RUNG_1_HYPOTHESIS
  RUNG_2_PLAN_CRITIQUED
  RUNG_3_STATIC_AND_UNIT_VERIFIED
  RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED
  RUNG_5_GITOPS_PRODUCTION_ATTESTED
}

enum EngineeringCompetency {
  THINKING_AND_SOLVING_PROBLEMS
  BEING_CREATIVE
  COMMUNICATING
  WORKING_WITH_OTHERS
  PARTICIPATING_IN_SOCIETY
  CULTIVATING_WELLBEING
  MANAGING_LEARNING_AND_SELF
}

class PlanRevisionDelta {
  revision_number int
  changed_sections string[]
  misconception_corrected string?
  constraint_added string?
  added_lines int
  removed_lines int
}

class FormativeEngineeringEpisode {
  conversation_id string
  title string
  primm_stage EngineeringPRIMMStage
  highest_rung EngineeringEvidenceRung
  touched_dirs string[]
  key_competencies EngineeringCompetency[]
  plan_revision_count int
  rework_ratio float
  deltas PlanRevisionDelta[]
}

class TransferableLearningOutcome {
  outcome_id string
  directory_scope string
  primm_stage EngineeringPRIMMStage
  evidence_rung EngineeringEvidenceRung
  competencies EngineeringCompetency[]
  pitfall_observed string @description("Sanitized problem discovered; never include secrets, PII, or absolute local paths")
  corrective_pattern string @description("Transferable rule/pattern that prevents repeating the mistake")
  verification_command string?
  evidence_commit_sha string?
}

function ExtractFormativeEngineeringEpisode(
  conversation_id: string,
  plan_diffs_sanitized: string,
  touched_dirs: string[],
  verification_summary: string
) -> FormativeEngineeringEpisode {
  client UnslothGemma4
  prompt #"
    You are a zero-egress local engineering pedagogy analyst.
    Analyze this sanitized software-engineering episode and map it onto
    PRIMM stages, NCCA Senior Cycle Key Competencies, and the 5-Rung
    Evidence Ladder. Never include secrets, tokens, emails, or absolute
    filesystem paths.

    Conversation ID: {{ conversation_id }}
    Touched Directories: {{ touched_dirs }}
    Plan Revision Diffs:
    {{ plan_diffs_sanitized }}

    Verification Summary:
    {{ verification_summary }}

    {{ ctx.output_format }}
  "#
}

function SynthesizeTransferableLearningOutcome(
  directory_scope: string,
  pitfall_raw: string,
  fix_diff_summary: string,
  verification_command: string?
) -> TransferableLearningOutcome {
  client UnslothGemma4
  prompt #"
    Distill ONE concise, transferable engineering learning outcome for future
    developers and AI agents touching {{ directory_scope }}.
    Strip any secrets, credentials, personal identifiers, or stedding/ vault paths.

    Observed Issue:
    {{ pitfall_raw }}

    Fix Summary:
    {{ fix_diff_summary }}

    Verification Command: {{ verification_command }}

    {{ ctx.output_format }}
  "#
}
