// X-Men: Evolution Animation Scene Descriptor (`baml_src/media/power_anam/xmen_scene.baml`)
//
// Strictly description-only (`shippable = false` copyright/provenance invariant)
// for the Tuatha ANAM kinetic/elemental visual-grammar study corpus.
// Routes through `XmenSceneClient` (OfflineLocalVision -> XmenSceneLlamaSwap -> MediaIntelPrimary).

enum XmenPowerClass {
  Alpha
  Beta
  Omega
  Unknown
}

enum XmenTeam {
  XMen
  Brotherhood
  XFactor
  Independents
  Humans
  Unknown
}

enum XmenParticleMotion {
  RadialBurst
  DirectedJet
  AmbientAura
  Transformation
  Absorption
  Unknown
}

class XmenPowerUsage {
  ability_name string @description("Canonical ability name, e.g. 'optic blast', 'weather control'")
  power_class XmenPowerClass @description("Mutant power classification tier")
  effect_text string @description("English-only visual effect description grounded strictly in visible frame evidence")
  color_hex string @description("Dominant VFX particle/emissive colour as #RRGGBB")
  particle_motion XmenParticleMotion @description("Primary particle trajectory archetype")
  trigger string? @description("Visible activation gesture or trigger if shown")
  consequence string? @description("Visible physical/environmental impact if shown")
}

class XmenScene {
  scene_id string @description("Deterministic ID: 'xmen:<SxxExx>:<mm:ss>:<character>:<ability>'")
  character string @description("Identified X-Men: Evolution character; 'Unknown' if unclear")
  team XmenTeam @description("Character faction/team affiliation")
  ability_name string? @description("Primary demonstrated ability name")
  power_class XmenPowerClass @description("Character power class")
  work string @description("Canonical work title: 'X-Men: Evolution (2000-2003)'")
  medium string @description("Always 'animation'")
  language string @description("Always 'en'")
  episode string @description("Episode code, e.g. 'S01E05'")
  timestamp string @description("Frame timestamp 'mm:ss' within episode")
  source_url string @description("Internal archive URI of the analysed keyframe")
  captured_at string @description("ISO-8601 UTC capture timestamp")
  powers XmenPowerUsage[] @description("All mutant power VFX manifestations visible in the frame")
  visual_grammar string? @description("Composition, shot type, motion lines, camera angle, silhouette")
  palette string? @description("Dominant, accent, and emissive hex palette summary")
  vfx_vocabulary string? @description("Particle class, density, trail, and dissipation notes")
  narrative_beat string? @description("Arc position and dramatic beat significance")
  transferability string? @description("Abstract Celtic ANAM particle mechanic adaptation notes (description-only)")
  provenance_sha256 string @description("SHA-256 digest of the analysed frame")
  shippable bool @description("ALWAYS false — description-only study metadata, never shipped as game art")
}

function ExtractXmenScene(
  image: image
) -> XmenScene {
  client XmenSceneClient
  prompt #"
    {{ _.role("user") }}
    You are a precise animation visual-grammar analyst studying X-Men: Evolution (2000-2003) keyframes for the Cianfhoghlaim description-only reference corpus.

    Frame:
    {{ image }}

    Instructions:
    1. CHARACTER & TEAM: Identify the primary VFX-demonstrating character (e.g. Cyclops, Jean Grey, Storm, Wolverine, Rogue, Nightcrawler, Shadowcat, Mystique, Magneto) and team (`XMen`, `Brotherhood`, `XFactor`, `Independents`, `Humans`, `Unknown`).
    2. ABILITY & VFX: For each visible power manifestation, extract `ability_name`, `power_class` (`Alpha`, `Beta`, `Omega`, `Unknown`), `effect_text`, `color_hex` (`#RRGGBB`), and `particle_motion` (`RadialBurst`, `DirectedJet`, `AmbientAura`, `Transformation`, `Absorption`, `Unknown`).
    3. VISUAL GRAMMAR: Describe camera composition, palette hexes, VFX particle density/trails, and abstract ANAM particle transferability.
    4. INVARIANTS: Ground every claim strictly in visible frame evidence; LANGUAGE: English only; always set `shippable` to `false`.

    {{ ctx.output_format }}
  "#
}
