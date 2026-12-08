// Northern Ireland — CCEA Post-Primary Key Stage 3 Statutory Curriculum (Years 8, 9 & 10)

class NIKS3SubjectSpec {
  provenance BritishIslesCurriculumProvenance
  subject_name_en string
  subject_name_ga string?
  area_of_learning string
  year_groups string[]      @description("['Year 8', 'Year 9', 'Year 10']")
  key_elements string[]     @description("Personal Understanding, Mutual Understanding, Moral Character, Citizenship, Cultural Understanding, Media Awareness, Ethical Awareness, Employability, Economic Awareness, Education for Sustainable Development")
  cross_curricular_skills string[]
  statutory_knowledge_statements string[]
}

function ExtractNIKS3Curriculum(
  text: string,
  source_url: string
) -> NIKS3SubjectSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Northern Ireland CCEA Key Stage 3 (Years 8-10) statutory post-primary curriculum specification.

    Source URL: {{ source_url }}
    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
