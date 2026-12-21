// BAML schemas & extractors for image asset metadata and style-match variant generation.
// Extracted cleanly from `clients/image_gen.baml` into `processing/creative_assets/`.

enum ImageAssetMetadataLanguage {
  En @alias("en")
  Ga @alias("ga")
  Both @alias("both")
}

class ImageAssetMetadata {
  subject string @description("Canonical subject slug, e.g. 'irish_round_tower', 'celtic_knotwork', 'tuatha_filigree'")
  style string? @description("Artistic style, e.g. 'oil-painting', 'pixel-art', 'cel-shaded', 'watercolor'")
  palette string[]? @description("Colour palette as hex codes if mentioned")
  width int @description("Canonical width in pixels (1024 square, 1536 landscape, 768 portrait)")
  height int @description("Canonical height in pixels matching aspect ratio")
  language ImageAssetMetadataLanguage @description("Asset target language: en, ga, or both")
  baml_routing_role string @description("image_gen routing role: default, fast, bilingual, legacy, or diagrams")
  cocoindex_record_id string @description("Deterministic CocoIndex asset record identifier")
  created_at string @description("ISO-8601 UTC timestamp")
}

function ExtractImageAssetMetadata(
  prompt: string,
  language: string?
) -> ImageAssetMetadata {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    Extract structured image-asset metadata from the user's prompt below.

    Target language hint: {{ language }}

    Return structured metadata with:
    - subject: canonical subject slug (e.g. "irish_round_tower", "celtic_knotwork", "tuatha_filigree")
    - style: artistic style (e.g. "oil-painting", "pixel-art", "cel-shaded", "ukiyo-e", "watercolor")
    - palette: colour palette as `#RRGGBB` hex codes when colours are mentioned
    - width: canonical width in pixels (1024 for square, 1536 for landscape, 768 for portrait)
    - height: canonical height in pixels matching the aspect ratio
    - language: "en" for English, "ga" for Irish/Gaeilge, "both" for bilingual
    - baml_routing_role: one of "default", "fast", "bilingual", "legacy", or "diagrams"

    {{ ctx.output_format }}

    PROMPT: {{ prompt }}
  "#
}

class StyleMatchVariant {
  index int @description("1-indexed variant number")
  prompt string @description("Complete style-preserving generation prompt for this variant")
  rationale string @description("Explanation of framing/composition variation while preserving style")
}

class StyleMatchVariants {
  reference_prompt string @description("Input reference style prompt")
  target_prompt string @description("Target subject to render")
  variants StyleMatchVariant[] @description("Generated style-preserving variant prompts")
}

function ExtractStyleMatchVariants(
  reference_prompt: string,
  target_prompt: string,
  count: int
) -> StyleMatchVariants {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    Given a reference style description and a target subject to render,
    generate {{ count }} distinct style-preserving variant prompts.

    Each variant must:
    - Preserve the reference style's key visual elements (colour palette, line work, lighting, era)
    - Render the target subject with distinct framing, camera angle, or composition
    - Be self-contained and unambiguous for the downstream image generation model

    {{ ctx.output_format }}

    REFERENCE STYLE: {{ reference_prompt }}
    TARGET SUBJECT: {{ target_prompt }}
  "#
}
