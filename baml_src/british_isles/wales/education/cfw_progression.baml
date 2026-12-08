// Wales — Curriculum for Wales (Cwricwlwm i Gymru) Progression Steps 1-5 & 6 AoLEs (Tier-2 Foundation)

enum WalesProgressionStep {
  PS1_AGE_5   @description("Progression Step 1 (around age 5)")
  PS2_AGE_8   @description("Progression Step 2 (around age 8)")
  PS3_AGE_11  @description("Progression Step 3 (around age 11)")
  PS4_AGE_14  @description("Progression Step 4 (around age 14)")
  PS5_AGE_16  @description("Progression Step 5 (around age 16)")
}

enum WalesAoLE {
  EXPRESSIVE_ARTS
  HEALTH_AND_WELL_BEING
  HUMANITIES
  LANGUAGES_LITERACY_AND_COMMUNICATION
  MATHEMATICS_AND_NUMERACY
  SCIENCE_AND_TECHNOLOGY
}

class WalesCfWSpec {
  provenance BritishIslesCurriculumProvenance
  aole WalesAoLE
  progression_steps WalesProgressionStep[]
  statements_of_what_matters_en string[]
  statements_of_what_matters_cy string[]
  descriptions_of_learning string[]
}

function ExtractWalesCfWSpec(
  text: string,
  source_url: string
) -> WalesCfWSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Curriculum for Wales (Cwricwlwm i Gymru) Area of Learning and Experience (AoLE) specification.
    Source URL: {{ source_url }}
    Text:
    {{ text }}
    {{ ctx.output_format }}
  "#
}
