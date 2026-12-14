// BAML Schema: Transnational Political, Constitutional & Legal Pluralism Synthesis (BLIG v1)

class TransnationalJurisprudenceDossier {
  title string
  thematic_axis string @description("gfa_dual_citizenship | belfast_gaelic_revival | ccea_ncca_eurlex | brehon_crown_pluralism | minority_language_ai")
  jurisdictions string[]
  statutes_or_treaties string[]
  key_findings string[]
  cross_community_relevance string
  confidence float
}

function ExtractTransnationalJurisprudence(
  document_text: string
) -> TransnationalJurisprudenceDossier {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract a structured `TransnationalJurisprudenceDossier` for BLIG v1 from the
    read-only archival document below, preserving all Good Friday Agreement, EUR-Lex,
    Celtic linguistic, and statutory references accurately.

    {{ ctx.output_format }}

    {{ document_text }}
  "#
}
