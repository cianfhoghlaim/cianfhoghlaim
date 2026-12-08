// comic_scholarship.baml
// Dual-purpose BAML contract for:
//   1. Standalone Comic Scholarship, Series/Creator Attribution & Stack Bridge
//      (identifying series, volume, issue range, creative team, and search
//      queries from reader captures to link against Metron, ComicVine, Codex,
//      and Issuarr/Mylar3).
//   2. Tuatha Educational MMO `media-intel` Inspiration Surface
//      (strictly description-only `provenance.shippable = false` extraction of
//      art/layout grammar, colorist hex palette signatures, narrative/mythology
//      motifs, LC Art & English Comparative Study lenses, and PowerUseEvent VFX).
//
// Reuses PaletteSignature, MediaVisualGrammar, ComparativeStudyLens,
// PowerUseEvent, and MediaPowerProvenance from `media_power_system.baml`.

enum ComicPageFormat {
  SinglePanelCrop
  MultiPanelPage
  DoublePageSpread
  SplashPage
  CoverArt
  InfographicDataPage
}

class ComicCreatorCredits {
  writer string?            @description("Credited or stylistically inferred writer, e.g. 'Jeff Lemire', 'Jonathan Hickman'")
  penciler string?          @description("Credited or stylistically inferred penciler/artist, e.g. 'Greg Smallwood', 'Pepe Larraz'")
  inker string?             @description("Credited or inferred inker (may match penciler)")
  colorist string?          @description("Credited or stylistically inferred colorist, e.g. 'Jordie Bellaire', 'Marte Gracia'")
  letterer string?          @description("Credited or inferred letterer, if identifiable")
}

class ComicSeriesAttribution {
  series_title string               @description("Canonical comic series title, e.g. 'Moon Knight', 'House of X'")
  volume_start_year int?            @description("Volume start year, e.g. 2016, 2019")
  issue_number_hint string?         @description("Estimated issue number or range, e.g. '1' or '1-5'")
  story_arc string?                 @description("Story arc or collected edition title, e.g. 'Lunatic'")
  publisher string                  @description("Publisher, e.g. 'Marvel Comics', 'DC Comics', 'Image Comics'")
  imprint string?                   @description("Imprint if applicable, e.g. 'Vertigo', 'Black Label'")
  characters_present string[]       @description("Named characters, deities, or factions visible in the capture")
  creators ComicCreatorCredits
  confidence float                  @description("Attribution confidence from 0.0 to 1.0")
  attribution_evidence string       @description("Concrete costume, architecture, brushwork, palette, or caption clues supporting attribution")
  catalog_search_queries string[]   @description("2-4 deterministic search strings for Metron, ComicVine, and Codex lookup")
}

class ComicArtAndLayoutStudy {
  page_format ComicPageFormat
  panel_count int                   @description("Number of distinct panels visible in the capture")
  gutter_and_border_style string    @description("e.g. 'wide horizontal cinematic letterbox gutters', 'frameless bleed', '9-panel grid'")
  line_and_inking_style string      @description("e.g. 'textured dry-brush ink, fine architectural cross-hatching, stark black spotting'")
  lighting_and_color_mood string    @description("How colorist hues, temperature contrast, and value separation establish atmosphere")
  palette PaletteSignature
  visual_grammar MediaVisualGrammar
}

class ComicCaptureStudyRecord {
  capture_id string                 @description("Deterministic sha256[:16] of the source capture file")
  reading_session_id string         @description("Chronological reading-session cluster identifier")
  attribution ComicSeriesAttribution
  art_study ComicArtAndLayoutStudy
  narrative_and_mythology_notes string @description("Story beat, mythological/historical motifs, and thematic commentary")
  short_dialogue_quote string?      @description("Optional brief speech/caption excerpt (short fair-use citation only)")
  comparative_lens ComparativeStudyLens
  power_event PowerUseEvent?        @description("Populated when supernatural, mutant, divine, or cosmic powers/VFX are depicted")
  vfx_particle_notes string?        @description("Line, glow, and particle rendering notes for Tuatha ANAM VFX design")
  tuatha_mmo_design_notes string    @description("1-3 sentences on how art, palette, world-building, or power staging informs Tuatha MMO")
  provenance MediaPowerProvenance   @description("ALWAYS shippable=false, derivation_class='description_only'")
}

function IdentifyAndStudyComicCapture(
  image: image                      @description("Comic screenshot / page capture (never stored in lakehouse)"),
  capture_filename: string,
  capture_timestamp: string,
  measured_hex_palette: string[]    @description("Deterministic k-means/median-cut #RRGGBB swatches measured from the image"),
  session_neighbor_context: string? @description("Optional context from adjacent captures in the same reading session")
) -> ComicCaptureStudyRecord {
  // fallback "MediaIntelPrimary" (AIStudioGemini35Flash -> VertexGemini35Flash -> UnslothGemma4)
  client MediaIntelPrimary
  prompt #"
    You are a comic book historian, art/colorist scholar, and cross-media
    design analyst for the Cianfhoghlaim & Tuatha platform.

    Examine this comic capture (`{{ capture_filename }}`, captured at
    `{{ capture_timestamp }}`).
    Deterministically measured dominant hex colours from this image:
    {{ measured_hex_palette }}
    {% if session_neighbor_context %}
    Adjacent reading-session context:
    {{ session_neighbor_context }}
    {% endif %}

    Produce a complete, description-only `ComicCaptureStudyRecord`:
    1. `attribution`: Identify the exact comic series, volume launch year,
       estimated issue or story arc, publisher, visible characters/factions,
       and creative team (writer, penciler, inker, colorist, letterer) using
       linework, coloring style, costume design, iconography, and lettering.
       Provide 2-4 clean search queries for Metron / ComicVine / Codex.
    2. `art_study`: Analyse `page_format`, `panel_count`, `gutter_and_border_style`,
       `line_and_inking_style`, `lighting_and_color_mood`, `palette` (incorporating
       and refining the measured hex swatches into dominant/accent/emissive hex +
       Leaving Certificate Art comparative note), and `visual_grammar` (`medium: Comic`).
    3. `narrative_and_mythology_notes` & `comparative_lens`: Document the story beat,
       mythological or cultural motifs (e.g. Egyptian, Celtic, Greek, sci-fi),
       and the 4 Leaving Certificate English Comparative Study modes + Art note.
    4. `power_event`, `vfx_particle_notes`, & `tuatha_mmo_design_notes`: If a
       superhuman, magical, divine, or surreal phenomenon appears, populate
       `power_event` and explain how its visual staging and colour grammar can
       inspire original mechanics/VFX in the Tuatha educational MMO.
    5. `provenance`: Enforce `shippable: false`, `derivation_class: "description_only"`,
       `licence: "fair-use-description"`, `shippable_art_path: null`.
       NEVER reproduce copyrighted art; emit scholarly & design descriptions only.

    {{ ctx.output_format }}
  "#
}

test moon_knight_2016_lemire_smallwood {
  functions [IdentifyAndStudyComicCapture]
  args {
    image "IMG_0001.PNG"
    capture_filename "IMG_0001.PNG"
    capture_timestamp "2021-01-12T00:00:00Z"
    measured_hex_palette ["#10181A", "#485C4E", "#8D9278", "#2B464F", "#F2F3EE"]
    session_neighbor_context "Reading session 2021-01-12 (4 consecutive pages)"
  }
}
