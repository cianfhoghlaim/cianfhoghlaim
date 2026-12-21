// Canonical BIEP v3 Junior Cycle extraction entrypoints consumed by
// `dlt_sources/british_isles/republic_of_ireland/education/junior_cycle.py`,
// `primary_jc_combined.py`, and `orchestration/defs/2_materials/ireland_education/ireland_jc_assets.py`.

function ExtractJCSubjectSpec(
  text: string,
  file_name: string?,
  subject: string?
) -> IEJCCurriculumSyllabus {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert Republic of Ireland NCCA Junior Cycle (Years 1-3, ages 12-15) curriculum extractor.
    Extract the complete `IEJCCurriculumSyllabus` (strands, coded learning outcomes in EN and GA, 8 Key Skills, SOL1-SOL24 Statements of Learning, CBA 1 & CBA 2 titles, and Assessment Task weighting) from the specification text below.

    File name: {{ file_name }}
    Subject hint: {{ subject }}

    {{ ctx.output_format }}

    SPECIFICATION TEXT:
    {{ text }}
  "#
}

function ExtractJCCurriculum(
  text: string,
  file_name: string?,
  subject: string?
) -> IEJCCurriculumSyllabus {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    Extract the Republic of Ireland NCCA Junior Cycle subject curriculum specification (`IEJCCurriculumSyllabus`) from the document text below, preserving all strand codes, bilingual EN/GA learning outcomes (with síneadh fadas áéíóú), Statements of Learning (SOL1-SOL24), and CBA metadata.

    File name: {{ file_name }}
    Subject hint: {{ subject }}

    {{ ctx.output_format }}

    SPECIFICATION TEXT:
    {{ text }}
  "#
}

function ExtractJCSpec(
  text: string,
  subject: string?
) -> JuniorCycleSubjectSpec {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    Extract the structured NCCA `JuniorCycleSubjectSpec` (strands, coded bilingual learning outcomes, and Classroom-Based Assessment tasks) for subject `{{ subject }}` from the specification PDF text below.

    {{ ctx.output_format }}

    SPECIFICATION TEXT:
    {{ text }}
  "#
}

function ExtractCBADescriptor(
  text: string,
  file_name: string?
) -> CBATask[] {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    Extract all NCCA Junior Cycle Classroom-Based Assessment (`CBATask`) definitions and their 4-band Features of Quality (`Exceptional`, `AboveExpectations`, `InLineWithExpectations`, `YetToMeetExpectations`) from the assessment guidelines below.

    Source file: {{ file_name }}

    {{ ctx.output_format }}

    ASSESSMENT GUIDELINES TEXT:
    {{ text }}
  "#
}

function ExtractJCShortCourse(
  text: string,
  file_name: string?,
  short_course_code: string?
) -> IEJCShortCourseSpec {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    Extract the NCCA Junior Cycle 100-hour Short Course specification (`IEJCShortCourseSpec`), including strands, learning outcomes, target hours, and Classroom-Based Assessment summary.

    Source file: {{ file_name }}
    Short course code hint: {{ short_course_code }}

    {{ ctx.output_format }}

    SHORT COURSE TEXT:
    {{ text }}
  "#
}

function ExtractJCExamPaper(
  text: string,
  file_name: string?
) -> IEJCExamPaper {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    Extract the State Examinations Commission (SEC) Junior Cycle final examination paper (`IEJCExamPaper`), including exam year, level (Common / Higher / Ordinary), language, duration, total marks, and itemized questions.

    Source file: {{ file_name }}

    {{ ctx.output_format }}

    EXAM PAPER TEXT:
    {{ text }}
  "#
}
