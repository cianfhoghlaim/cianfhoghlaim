// Republic of Ireland — NCCA Junior Cycle 100-Hour Short Courses (Coding, CSPE, SPHE, Digital Media Literacy)

class IEJCShortCourseSpec {
  course_code string @description("e.g. 'coding', 'cspe', 'sphe', 'digital_media_literacy', ' philosophy'")
  title_en string
  title_ga string?
  target_hours int @description("Typically 100 hours")
  strands string[]
  learning_outcomes IEJCLearningOutcome[]
  cba_summary string
}

function ExtractIrelandJCShortCourse(
  text: string
) -> IEJCShortCourseSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Republic of Ireland NCCA Junior Cycle 100-hour Short Course specification (`IEJCShortCourseSpec`), including canonical `course_code`, bilingual EN/GA titles (preserving síneadh fadas áéíóú), target hours, strands, coded learning outcomes, and Classroom-Based Assessment summary.

    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
