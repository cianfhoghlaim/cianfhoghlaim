// Scotland — SQA Senior Phase Subject Taxonomy (National 3/4/5, Higher, Advanced Higher), Syllabus, Exam & Marking Extractors

enum SCQFLevel {
  NATIONAL_3 @description("Scottish National 3 (SCQF Level 3)")
  NATIONAL_4 @description("Scottish National 4 (SCQF Level 4 — internally assessed + Added Value Unit)")
  NATIONAL_5 @description("Scottish National 5 (SCQF Level 5)")
  HIGHER @description("Scottish Higher (SCQF Level 6)")
  ADVANCED_HIGHER @description("Scottish Advanced Higher (SCQF Level 7)")
}

enum SCQFSubject {
  MATHEMATICS
  APPLICATIONS_OF_MATHEMATICS
  PURE_MATHEMATICS
  STATISTICS
  BIOLOGY
  CHEMISTRY
  PHYSICS
  HUMAN_BIOLOGY
  COMPUTING_SCIENCE
  ENGLISH
  ENGLISH_FOR_WORK_AND_LEISURE
  HISTORY
  GEOGRAPHY
  MODERN_STUDIES
  POLITICS
  PHILOSOPHY
  RELIGIOUS_MORAL_EDUCATION
  FRENCH
  GERMAN
  SPANISH
  ITALIAN
  LATIN
  GAIDHLIG_FLUENT @description("SQA Gàidhlig for fluent/GME speakers")
  GAELIC_LEARNERS @description("SQA Gaelic (Learners)")
  SCOTS_LANGUAGE @description("SQA Scots Language Award (SCQF Levels 3-6)")
  GAEILC @description("Deprecated typo alias preserved for back-compat")
  ART_AND_DESIGN
  MUSIC
  MUSIC_TECHNOLOGY
  DRAMA
  BUSINESS_MANAGEMENT
  ACCOUNTING
  ECONOMICS
  DESIGN_AND_MANUFACTURE
  GRAPHIC_COMMUNICATION
  ENGINEERING_SCIENCE
  PHYSICAL_EDUCATION
  PSYCHOLOGY
  SOCIOLOGY
  LAW
  MEDIA_STUDIES
  HEALTH_AND_FOOD_TECHNOLOGY
  HOSPITALITY
  TRAVEL_AND_TOURISM
  EARLY_YEARS_AND_CHILDCARE
  CHILD_CARE_AND_DEVELOPMENT
  OTHER
}

class ScotlandTopic {
  topic_code string
  topic_label string
  strand string
  learning_outcomes string[]
  weighting_pct int
}

class ScotlandAssessmentObjective {
  ao_id string
  ao_label string
  ao_description string
  weighting_pct int
}

class ScotlandSyllabusSpec {
  source_pdf string
  source_pages int
  subject SCQFSubject
  level SCQFLevel
  title string
  version string
  first_teaching_year int?
  last_certification_year int?
  total_marks int
  component_papers int
  topics ScotlandTopic[]
  assessment_objectives ScotlandAssessmentObjective[]
  external_assessment_pct int
  coursework_pct int
}

class SQAExamQuestion {
  question_number string
  prompt_text string
  marks int
  skills_assessed string[]
}

class SQAExamPaper {
  subject SCQFSubject
  level SCQFLevel
  course_code string @description("e.g. 'C847 76' (Higher Maths) or 'C813 75' (N5 Chemistry)")
  exam_year int
  paper_title string
  duration_minutes int
  total_marks int
  questions SQAExamQuestion[]
}

class SQAMarkingInstructions {
  subject SCQFSubject
  level SCQFLevel
  course_code string
  exam_year int
  general_marking_principles string[]
  detailed_marking_rubrics string[]
}

function ExtractScotlandSyllabus(
  pdf_text: string,
  subject: SCQFSubject?,
  level: SCQFLevel?
) -> ScotlandSyllabusSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Scotland (SQA) National Qualification specification (`ScotlandSyllabusSpec`) for `{{ subject }}` at `{{ level }}` (SCQF Levels 3-7), capturing full title, version, total marks, component papers, external vs coursework percentage split, topic strands, and assessment objectives.

    PDF text:
    {{ pdf_text }}

    {{ ctx.output_format }}
  "#
}

function ExtractScotlandExamPaper(
  pdf_text: string,
  subject: SCQFSubject?,
  level: SCQFLevel?,
  exam_year: int
) -> SQAExamPaper {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Scotland (SQA) exam paper structure and questions for {{ subject }} ({{ level }}, {{ exam_year }}).
    PDF text:
    {{ pdf_text }}
    {{ ctx.output_format }}
  "#
}

function ExtractScotlandMarkingInstructions(
  pdf_text: string,
  subject: SCQFSubject?,
  level: SCQFLevel?,
  exam_year: int
) -> SQAMarkingInstructions {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Scotland (SQA) General and Detailed Marking Instructions for {{ subject }} ({{ level }}, {{ exam_year }}).
    PDF text:
    {{ pdf_text }}
    {{ ctx.output_format }}
  "#
}
