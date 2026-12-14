// BAML Schema: Ad-Free Self-Hosted Instagram Screenshot VLM Triage & Media-Format Timeline
//
// Routes through `MediaIntelPrimary` (Tier-1 Gemini 4 Neon -> Tier-2 Vertex ->
// Tier-3 Local Unsloth Studio Gemma 4 E4B/26B-A4B on :8888; automatically locked
// to Tier-3 local Gemma 4 for any screenshot inside `stedding/`).

enum InstagramSponsorshipClass {
  ORGANIC_PUBLIC_COMMS @description("Genuine organic post from a followed political party, politician, or official account")
  PLATFORM_INJECTED_AD @description("Sponsored Instagram ad card that bypassed network/cosmetic filters")
  CREATOR_PAID_PARTNERSHIP @description("Native paid partnership, affiliate promo, or discount code slide")
  SUGGESTED_FILLER @description("Algorithmic 'Suggested for you' or 'Because you watched' filler card")
}

enum PoliticalMediaFormat {
  INFOGRAPHIC_POLICY_CARD
  PRESS_CONFERENCE_CLIP
  PARLIAMENTARY_SPEECH_REEL
  CAROUSEL_EXPLAINER
  EVENT_OR_CAMPAIGN_POSTER
  TEXT_STATEMENT_GRAPHIC
  CONTRAST_OR_ATTACK_GRAPHIC
  CONSTITUENCY_FIELD_PHOTO
  BILINGUAL_VERNACULAR_CARD
}

class InstagramMediaObservation {
  account_handle string
  sponsorship_class InstagramSponsorshipClass
  media_format PoliticalMediaFormat
  ocr_overlay_text string @description("Verbatim text rendered inside the image, infographic, or video subtitle bar")
  visual_summary string @description("1-2 sentence objective description of the visual composition")
  policy_topics string[] @description("Normalized policy themes (housing, health, education, economy, language, policing, energy)")
  mentioned_people string[] @description("Politicians or public figures depicted or named")
  languages_detected string[] @description("ISO 639-1 codes detected in caption or overlay (en, ga, cy, gd)")
  published_at_hint string? @description("ISO-8601 date if visible in UI chrome or poster")
  confidence float @description("0.0-1.0 classification confidence")
}

function ExtractInstagramPostVisual(
  screenshot: image,
  account_handle: string,
  caption_text: string?
) -> InstagramMediaObservation {
  client MediaIntelPrimary
  prompt #"
    {{ _.role("user") }}
    You are an objective British Isles public-communications visual analyst.
    Inspect the ad-filtered Instagram post screenshot from `@{{ account_handle }}`
    and its optional caption text.

    Tasks:
    1. Determine `sponsorship_class` so platform ads, paid partnerships, and suggested
       filler are quarantined from the clean timeline.
    2. Classify `media_format` (infographic card, parliamentary speech reel, bilingual
       Gaelic/Welsh card, contrast/attack graphic, event poster, etc.).
    3. Transcribe all overlay/poster text verbatim into `ocr_overlay_text`, preserving
       Irish síneadh fada (áéíóú) and Welsh/Scottish Gaelic diacritics.
    4. Extract `policy_topics`, `mentioned_people`, and `languages_detected`.

    {{ ctx.output_format }}

    screenshot: {{ screenshot }}
    caption_text: {{ caption_text }}
  "#
}
