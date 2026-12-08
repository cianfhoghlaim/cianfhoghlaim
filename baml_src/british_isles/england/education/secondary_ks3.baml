// England — Department for Education (DfE) Lower Secondary National Curriculum (Key Stage 3, Years 7-9)

class EnglandKS3TopicStrand {
  strand_code string        @description("e.g. 'KS3-MA-ALGEBRA', 'KS3-SC-CHEMISTRY-PARTICLES', 'KS3-COMP-ALGORITHMS'")
  strand_title string
  statutory_content string[]
  gcse_progression_links string[]
}

class EnglandKS3CurriculumSpec {
  provenance BritishIslesCurriculumProvenance
  subject EnglandNationalCurriculumSubject
  year_groups string[]      @description("['Year 7', 'Year 8', 'Year 9']")
  purpose_of_study string
  aims string[]
  strands EnglandKS3TopicStrand[]
}

function ExtractEnglandKS3Curriculum(
  text: string,
  source_url: string
) -> EnglandKS3CurriculumSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the England DfE Key Stage 3 (Years 7-9) statutory National Curriculum specification and GCSE progression links.

    Source URL: {{ source_url }}
    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
