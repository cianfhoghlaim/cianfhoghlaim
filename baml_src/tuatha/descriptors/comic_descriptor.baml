// comic_descriptor.baml
// Medium-agnostic MediaDescriptor schema + the Class A
// (Hickman Marvel run) extractor function.
//
// The 7-axis descriptor (power_event, visual_grammar, palette
// is the canonical record type emitted by every per-medium
// extractor. All descriptors ship with `shippable: false`
// enforced.
//
// Reference: openspec/changes/2026-08-23-tuatha-media-intel-gameplay-capture-research-v1/
//             design.md § 1 (the 7-axis schema)
//             spec.md § media-intel-corpus Requirement 2 (the schema)

enum Element {
  Earth @alias("earth")
  Air @alias("air")
  Water @alias("water")
  Fire @alias("fire")
  Spirit @alias("spirit")
  NoElement @alias("none")
}

enum ScaleTier {
  Personal @alias("personal")
  Local @alias("local")
  Regional @alias("regional")
  Continental @alias("continental")
  Planetary @alias("planetary")
  Cosmic @alias("cosmic")
}

enum ParticleClass {
  Dust @alias("dust")
  Ember @alias("ember")
  Mist @alias("mist")
  Spark @alias("spark")
  Lattice @alias("lattice")
  Ash @alias("ash")
  Ink @alias("ink")
  Glyph @alias("glyph")
  NoParticle @alias("none")
}

enum Density {
  Sparse @alias("sparse")
  Moderate @alias("moderate")
  Dense @alias("dense")
  Overwhelming @alias("overwhelming")
}

class PowerEvent {
  actor string?
  element Element
  power_source string?
  trigger string?
  scale_tier ScaleTier
  cost string?
  consequence string?
  counter string?
}

class VisualGrammar {
  composition string?
  panel_or_shot_type string?
  motion_lines string?
  camera string?
  silhouette string?
  focal_hierarchy string?
}

class Palette {
  dominant_hex string[]
  accent_hex string[]
  emissive_hex string[]
  per_element_palette map<string, string[]>
  contrast_strategy string?
}

class VfxVocabulary {
  particle_class ParticleClass
  density Density
  trail_behavior string?
  dissipation string?
  light_interaction string?
}

class NarrativeBeat {
  arc_position string?
  beat_significance string?
}

class Transferability {
  in_game_mechanic string?
  anam_cost int?
  palette_token string?
  particle_effect string?
}

enum DerivationClass {
  DescriptionOnly @alias("description_only")
  StatutoryTdmFacts @alias("statutory_tdm_facts")
  CrraS51ShortCitation @alias("crra_s51_short_citation")
}

class DataPageInfographicGrammar {
  has_typographic_hierarchy bool @description("True when Hickman-style data-page / chart / faction diagram typography is present")
  diagram_topology string? @description("e.g. 'radial circuit', 'concentric dominion hierarchy', 'tabular roster'")
  color_coded_nodes bool @description("True when discrete semantic accents encode categories")
  syllabus_infographic_adaptation string? @description("How this clean typographic layout grammar can structure CS/Maths/Chemistry syllabus infographics")
}

class Provenance {
  rights_holder string
  licence string
  irish_copyright_basis IrishCopyrightBasis?
  derivation_class DerivationClass
  shippable false
  shippable_art_path string?
}

class MediaDescriptor {
  work string
  medium "comic"
  language string
  source_url string
  source_timestamp string

  power_event PowerEvent
  visual_grammar VisualGrammar
  palette Palette
  vfx_vocabulary VfxVocabulary
  narrative_beat NarrativeBeat
  transferability Transferability
  hickman_data_page DataPageInfographicGrammar?
  provenance Provenance
}

// Class A — Comics (Hickman Marvel run)
// Default VLM: gemini-4-neon-aistudio -> gemma-4-26B-A4B (resolved via MODEL_REGISTRY
// family=ocr_vision, role=comic_scholarship via MediaIntelPrimary). No hardcoded
// model strings.

function ExtractComicDescriptor(
  image: image,
  caption_text: string,
  source_url: string,
  source_page: int,
  work: string,
  language: string,
  evidence: string
) -> MediaDescriptor {
  client MediaIntelPrimary
  prompt #"
    You are a medium-agnostic visual + narrative analyst for
    the Cianfhoghlaim reference-corpus. You are reading a
    panel from {{ work }} (the Jonathan Hickman Marvel run).
    The panel image and its caption text are provided.

    Extract the 7-axis MediaDescriptor from this panel:

    1. power_event — the actor, the element, the source of
       power, the trigger, the scale tier, the cost, the
       consequence, the counter. If the panel shows no
       power use, set element to "none" and the other
       fields to null.
    2. visual_grammar — the composition, the panel/shot
       type, the motion lines, the camera, the silhouette,
       the focal hierarchy.
    3. palette — the dominant hex colours, the accent hex
       colours, the emissive hex colours, the per-element
       palette mapping, the contrast strategy.
    4. vfx_vocabulary — the particle class, the density,
       the trail behaviour, the dissipation, the light
       interaction. For comics, the particle class is
       typically "spark" (Hickman's data-pages) or "ash"
       (Battleworld panels) or "none".
    5. narrative_beat — the arc position (which of the 6
       Hickman publications), the beat significance.
    6. transferability — the in-game mechanic, the anam cost
       (always 0 for comics — no in-game cost from a comic
       panel), the palette token, the particle effect.
       Leave null for v1; the downstream Celtic-MMO design
       will populate these.
    7. provenance — the rights holder (Marvel Comics), the
       licence (always "CRRA-2000-SI-567-2021-TDM-description-only" for comics in
       this corpus), irish_copyright_basis SI_567_2021_Reg4_TDM_NonExpressive,
       the derivation class ("description_only" — we never
       re-render comic panels), the shippable field (always
       false), the shippable_art_path (always null).

    The caption text is:
    {{ caption_text }}

    The source URL is:
    {{ source_url }}

    The source page is:
    {{ source_page }}

    The language is:
    {{ language }}

    The verbatim evidence excerpt from the caption is:
    {{ evidence }}

    Return the typed MediaDescriptor.

        image: {{ image }}

    {{ ctx.output_format }}
  "#
}
