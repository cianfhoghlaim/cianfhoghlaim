// Republic of Ireland — Junior Cycle Classroom-Based Assessment (CBA 1 & CBA 2) Features of Quality

enum IEJCCBADescriptorBand {
  EXCEPTIONAL
  ABOVE_EXPECTATIONS
  IN_LINE_WITH_EXPECTATIONS
  YET_TO_MEET_EXPECTATIONS
}

class IEJCFeatureOfQuality {
  band IEJCCBADescriptorBand
  criteria_en string[]
  criteria_ga string?
}

class IEJCCBASpec {
  subject_slug string
  cba_number int            @description("1 (Year 2) or 2 (Year 3)")
  cba_title_en string
  cba_title_ga string?
  format string             @description("e.g. 'Oral Communication', 'Extended Experimental Investigation', 'Collection of Texts'")
  duration_weeks int
  features_of_quality IEJCFeatureOfQuality[]
  links_to_assessment_task string?
}

function ExtractIrelandJCCBADescriptor(
  text: string,
  subject_slug: string
) -> IEJCCBASpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the NCCA Junior Cycle Classroom-Based Assessment (CBA) guidelines and 4 Features of Quality
    for subject '{{ subject_slug }}'.

    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
