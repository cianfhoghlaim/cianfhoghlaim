// BAML Schema: Tuatha Description-Only Media-to-Curriculum Alignment (`shippable=false`)

class TuathaSyllabusMediaMapping {
  media_class string @description("hades_roguelike | avatar_animation | graphic_novel_hickman | wheel_of_time_epic")
  curriculum_framework string @description("IE Leaving Cert, NI CCEA GCSE/A-Level, UK GCSE, or Scottish Higher")
  learning_outcome_codes string[]
  pedagogical_axis string
  visual_grammar_descriptors string[] @description("Text-only palette/composition descriptors (never raw copyrighted pixels)")
  celtic_vernacular_bridge string? @description("Optional Irish/Welsh/Scottish Gaelic thematic link")
  shippable bool @description("MUST ALWAYS be false (description-only inspiration surface)")
}

function MapMediaDescriptorToSyllabus(
  media_descriptor_text: string,
  target_curriculum: string
) -> TuathaSyllabusMediaMapping {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Map the description-only media pattern below onto official British Isles curriculum
    learning outcomes for {{ target_curriculum }}. Always set `shippable = false`.

    {{ ctx.output_format }}

    {{ media_descriptor_text }}
  "#
}
