// BAML Schema: Northern Ireland Full-Lifecycle Education & Teacher Workload Guardrail

enum NIEducationStage {
  STAGE_A_EARLY_YEARS
  STAGE_B_PRIMARY_KS1_KS2
  STAGE_C_POST_PRIMARY_KS3
  STAGE_D_GCSE_GCE_ALEVEL
}

class NIEducationPolicyExtract {
  stage NIEducationStage
  authority string @description("CCEA, DE-NI, ETI, EA Connect, or NITC")
  title string
  directed_time_impact_hours float? @description("Estimated teacher workload delta against 1,265-hr NITC cap")
  sen_relevant bool
  irish_medium_relevant bool
  key_requirements string[]
  confidence float
}

function ExtractNIEducationPolicy(document_text: string) -> NIEducationPolicyExtract {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract a structured `NIEducationPolicyExtract` from the Northern Ireland education
    document below, noting any CCEA stage alignment, SEN / EA Connect requirements,
    Irish-medium (Gaelscolaíocht) provisions, and NITC 1,265-hour Directed Time impact.

    {{ ctx.output_format }}

    {{ document_text }}
  "#
}
