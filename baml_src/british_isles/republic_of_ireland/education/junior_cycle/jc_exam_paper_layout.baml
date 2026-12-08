// Republic of Ireland — SEC Junior Cycle Final Examination Paper & Marking Scheme

enum IEJCExamLevel {
  COMMON_LEVEL
  HIGHER_LEVEL
  ORDINARY_LEVEL
}

class IEJCExamQuestion {
  question_number string
  strand_assessed string?
  prompt_text string
  marks int
  marking_notes string?
}

class IEJCExamPaper {
  subject_slug string
  exam_year int
  level IEJCExamLevel
  language BritishIslesLanguage
  duration_minutes int
  total_marks int           @description("Typically 360 or 180 marks")
  questions IEJCExamQuestion[]
}

function ExtractIrelandJCExamPaper(
  text: string,
  subject_slug: string,
  exam_year: int
) -> IEJCExamPaper {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the SEC Junior Cycle examination paper structure and question breakdown for '{{ subject_slug }}' ({{ exam_year }}).

    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
