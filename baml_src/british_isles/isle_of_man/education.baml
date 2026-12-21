// ISLE_OF_MAN education extraction BAML schema (BIEP parity Crown layer).

class IsleOfManEducationDocument {
  url string @description("Canonical document URL")
  language string @description("The official language of the row")
  island string @description("Crown Dependency slug")
  title string
  summary string?
  publication_date string?
  source_url string
  content_hash string?
}

function ExtractIsleOfManEducationDocument(
  island: string,
  language: string,
  text: string
) -> IsleOfManEducationDocument {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    You are an expert extractor. From the input below, extract every field
    in the return type according to the @description decorators on the
    class definition. Preserve the canonical field names + types.

        island: {{ island }}
    language: {{ language }}

    {{ ctx.output_format }}

    {{ text }}
  "#
}
