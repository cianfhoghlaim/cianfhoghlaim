// Northern Ireland — CCEA GCSE & GCE AS/A-Level Subject Taxonomy, Syllabus, Exam Paper & Marking Extractors

enum CCEALevel {
  GCSE
  AS_LEVEL
  A_LEVEL
  OTHER
}

enum CCEASubject {
  MATHEMATICS
  FURTHER_MATHEMATICS
  BIOLOGY
  CHEMISTRY
  PHYSICS
  COMPUTING_SCIENCE
  DIGITAL_TECHNOLOGY
  ENGLISH_LANGUAGE
  ENGLISH_LITERATURE
  IRISH @description("Back-compat alias for CCEA Irish")
  IRISH_L2 @description("CCEA Irish (English-medium second-language learner track)")
  GAEILGE_IRISH_MEDIUM @description("CCEA Gaeilge (Gaelcholáiste / Irish-medium T1 track)")
  ULSTER_SCOTS @description("Ulster-Scots Language, Heritage & Culture")
  HISTORY
  GEOGRAPHY
  GOVERNMENT_AND_POLITICS
  RELIGIOUS_STUDIES
  FRENCH
  GERMAN
  SPANISH
  ITALIAN
  LATIN
  ART_AND_DESIGN
  MUSIC
  DRAMA
  MOVING_IMAGE_ARTS
  BUSINESS
  ECONOMICS
  LAW
  PHYSICAL_EDUCATION
  PSYCHOLOGY
  SOCIOLOGY
  POLITICS
  HEALTH_AND_SOCIAL_CARE
  ENGINEERING
  DESIGN_AND_TECHNOLOGY
  FOOD_TECHNOLOGY
  NUTRITION_AND_FOOD_SCIENCE
  OTHER
}

class CCEASyllabusSpec {
  provenance BritishIslesCurriculumProvenance
  spec_code string @description("e.g. 'G18', 'G09', 'A11'")
  subject CCEASubject
  level CCEALevel
  title_en string
  title_ga string?
  unit_modules string[]
  assessment_objectives string[]
  external_exam_pct int
  controlled_assessment_pct int
}

class NorthernIrelandSection {
  section_id string
  section_title string
  total_marks int
  questions NorthernIrelandQuestion[]
}

class NorthernIrelandQuestion {
  question_id string
  question_text string
  total_marks int
  part_breakdown string?
  topics_assessed string[]
  ao_ids string[]
}

class NorthernIrelandExamPaper {
  source_pdf string
  source_pages int
  subject CCEASubject
  level CCEALevel
  paper_code string
  exam_year int
  total_marks int
  duration_minutes int
  question_sections NorthernIrelandSection[]
}

class CCEAMarkingScheme {
  subject CCEASubject
  level CCEALevel
  paper_code string
  exam_year int
  total_marks int
  question_rubrics string[]
}

function ExtractCCEASyllabus(
  pdf_text: string,
  subject: CCEASubject?,
  level: CCEALevel?,
  source_url: string
) -> CCEASyllabusSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Northern Ireland CCEA {{ level }} qualification specification for {{ subject }}.
    Source URL: {{ source_url }}
    Text:
    {{ pdf_text }}
    {{ ctx.output_format }}
  "#
}

function ExtractNorthernIrelandExamPaper(
  pdf_text: string,
  subject: CCEASubject?,
  level: CCEALevel?
) -> NorthernIrelandExamPaper {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Northern Ireland (CCEA) examination paper structure (`NorthernIrelandExamPaper`) for `{{ subject }}` at `{{ level }}` level, including paper code, exam year, duration in minutes, total marks, and all sections/questions with topic and AO mappings.

    PDF text:
    {{ pdf_text }}

    {{ ctx.output_format }}
  "#
}

function ExtractCCEAMarkingScheme(
  pdf_text: string,
  subject: CCEASubject?,
  level: CCEALevel?,
  exam_year: int
) -> CCEAMarkingScheme {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Northern Ireland CCEA marking scheme for {{ subject }} ({{ level }}, {{ exam_year }}).
    Text:
    {{ pdf_text }}
    {{ ctx.output_format }}
  "#
}
