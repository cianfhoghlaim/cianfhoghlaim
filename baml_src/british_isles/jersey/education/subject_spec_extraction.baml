// Bailiwick of Jersey (CYPES Jersey Curriculum & Jèrriais) canonical SubjectSpec extractor

class JESubjectSpec {
  subject_slug string @description("Canonical subject slug, e.g. 'mathematics', 'jerriais', 'computer_science'")
  stage string @description("Qualification stage, e.g. 'GCSE', 'A_LEVEL', 'JERSEY_CURRICULUM_KS3'")
  display_name string @description("Official English display title")
  display_name_ga string? @description("Optional Irish cross-reference title")
  display_name_local string? @description("Jèrriais / French local title where applicable")
  award_descriptor string @description("Jersey CYPES / AQA / Edexcel / OCR award descriptor")
  descriptor_vocabulary string[] @description("Assessment band and progression vocabulary")
  key_competencies string[] @description("Core competencies and assessment objectives")
  strands string[] @description("Specification strands and unit topics")
  learning_outcomes string[] @description("Extracted learning outcomes")
  language string @description("Language code ('en', 'fr', or 'nrf')")
  year int @description("Specification publication year")
  page int @description("Total page count or primary specification page")
  source_url string @description("Canonical gov.je source URL")
}

function ExtractJerseySubjectSpec(
  pdf_text: string,
  subject_slug: string,
  stage: string,
  source_url: string
) -> JESubjectSpec {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert Bailiwick of Jersey (Children, Young People, Education and Skills — CYPES) curriculum analyst.
    Extract a structured `JESubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the specification PDF text below.

    Source URL: {{ source_url }}

    Capture exact `display_name`, Jèrriais/French `display_name_local` if present, `award_descriptor`, `descriptor_vocabulary`, `key_competencies`, `strands`, and `learning_outcomes`.

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}
