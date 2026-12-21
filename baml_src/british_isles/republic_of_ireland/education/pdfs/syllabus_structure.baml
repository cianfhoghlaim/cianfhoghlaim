// Republic of Ireland — Combined Leaving Certificate Syllabus Level-Section Structure Extractor
// Consumed by `dlt_sources/british_isles/republic_of_ireland/education/subjects/*/sources.py`
// and Senior Cycle syllabus ingestion pipelines.

class SyllabusLevel {
  level string @description("One of: 'Foundation', 'Ordinary', 'Higher', or 'Common'")
  chapter_count int @description("Number of distinct chapters or strands in this level section")
  topic_count int @description("Number of distinct topics in this level section")
  page_range string @description("Human-readable page range, e.g. 'pp. 12-45'")
  learning_outcomes string[] @description("Representative NCCA learning outcome statements for this level")
}

class SyllabusStructure {
  title string @description("Full syllabus title as printed on the NCCA cover page")
  subject string @description("Canonical subject slug, e.g. 'mathematics', 'applied_mathematics', 'gaeilge'")
  language string @description("'en' for English or 'ga' for Irish (Gaeilge)")
  level_sections SyllabusLevel[] @description("Per-level breakdown (Foundation, Ordinary, Higher) within the combined NCCA PDF")
  subject_overview string @description("1-3 paragraph summary of subject rationale and aims from the front matter")
  assessment_overview string @description("1-3 paragraph summary of written, oral, practical, or coursework assessment components")
}

function ExtractSyllabusStructure(
  pdf_text: string,
  subject: string,
  language: string
) -> SyllabusStructure {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert Republic of Ireland NCCA Senior Cycle / Leaving Certificate syllabus structural analyst.
    NCCA publishes combined PDF specifications covering multiple examination levels (Higher, Ordinary, and where applicable Foundation).
    Partition the syllabus PDF text for `{{ subject }}` (language: `{{ language }}`) into its per-level `SyllabusLevel` sections, extracting chapter/topic counts, page ranges, representative learning outcomes, and front-matter overviews. Preserve all Irish síneadh fadas (áéíóúÁÉÍÓÚ).

    {{ ctx.output_format }}

    SYLLABUS PDF TEXT:
    {{ pdf_text }}
  "#
}

function ExtractSeniorCycleSyllabus(
  pdf_text: string,
  filename: string?
) -> SyllabusStructure {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    Extract the complete NCCA Senior Cycle / Leaving Certificate `SyllabusStructure` (title, subject slug, language, per-level sections, subject overview, and assessment overview) from the PDF text below.

    Source filename: {{ filename }}

    {{ ctx.output_format }}

    SYLLABUS PDF TEXT:
    {{ pdf_text }}
  "#
}
