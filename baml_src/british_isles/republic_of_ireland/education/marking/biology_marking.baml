// Republic of Ireland — SEC Leaving Certificate Biology Marking Scheme & 2025/2027 Senior Cycle 60/40 AAC

class IEBiologyQuestionScheme {
  question_id string
  section string            @description("Section A (Short), Section B (Practical/Experiments), Section C (Long)")
  topic string              @description("e.g. 'Cell Biology', 'Genetics & Evolution', 'Ecology', 'Human Systems'")
  max_marks int
  accepted_responses string[]
  cancelled_penalties string[]
}

class IEBiologyMarkingScheme {
  exam_year int
  level string              @description("'Higher' or 'Ordinary'")
  language BritishIslesLanguage
  written_weighting_pct int @description("100% legacy or 60% under 2025/2027 Senior Cycle Redevelopment")
  aac_investigation_pct int @description("0% legacy or 40% Biology in Practice Investigation")
  total_marks int
  questions IEBiologyQuestionScheme[]
}

function ExtractBiologyMarkingScheme(
  text: string,
  exam_year: int,
  level: string
) -> IEBiologyMarkingScheme {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Ireland SEC Leaving Certificate Biology marking scheme ({{ exam_year }}, {{ level }}),
    including Section A/B/C question rubrics and 60/40 Senior Cycle Redevelopment weightings if present.

    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
