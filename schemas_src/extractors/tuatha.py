"""Transpiled `@structured_extractor` definitions for domain `tuatha`."""
from __future__ import annotations

from typing import Any

from cianfhoghlaim.structured_output import structured_extractor
from schemas_src import types as st

@structured_extractor(
    name="ClassifyTg4Episode",
    output_type=st.Tg4EpisodeClassification,
    client='ExtractEnStrong',
    prompt_template='You are an expert Irish-language media classifier. Given the\n    episode metadata + optional Foghlaim educational metadata, classify\n    the episode into the BIEP v3 subject taxonomy + the Irish dialect\n    distribution.\n\n    BIEP v3 subjects (canonical):\n    - 6 LC subjects: mathematics, chemistry, geography, gaeilge, english, computer_science\n    - 18 JC subjects (use the closest slug): history, gaeilge_oral,\n      gaeilge_literature, gaeilge_poetry, gaeilge_current_affairs,\n      gaeilge_children, science, music, music_songs, art,\n      physical_education, wellbeing, business, geography_climate\n    - Sentinel: non_curriculum (entertainment, music videos, sport, drama)\n\n    Irish dialects: connacht (Western), munster (Southern), ulster (Northern), mixed (pan-dialect), unknown.\n\n    Irish-purity score: ratio of dialogue in Irish vs English. Nuacht TG4 is ~0.95. Béalbhinn interviews are ~0.5. English-only programmes are 0.0.\n\n    Educational use: True if the show has explicit curriculum framing\n    or learning outcomes; False for pure entertainment.\n\n    Episode metadata:\n      Title: {{ title }}\n      Description: {{ description }}\n      Genre: {{ genre }}\n      Series: {{ series }}\n      Duration (seconds): {{ duration_s }}\n      Foghlaim educational metadata (optional): {{ foghlaim_metadata }}',
)
def ClassifyTg4Episode(title: Any = None, description: Any = None, genre: Any = None, series: Any = None, duration_s: Any = None, foghlaim_metadata: Any = None) -> st.Tg4EpisodeClassification:
    """Extractor `ClassifyTg4Episode` (source: `tuatha/broadcast/tg4_classification.py`, schema: `Tg4EpisodeClassification`)."""
    return None

@structured_extractor(
    name="ExtractSpeakerLineup",
    output_type=st.SpeakerLineup,
    client='ExtractEnStrong',
    prompt_template='You are an expert at Irish-language speaker diarization. Given the\n    JSON-encoded VTT cues from a TG4 episode, extract the speaker\n    lineup + speaker-tagged turn list.\n\n    VTT cues JSON:\n      {{ vtt_cues_json }}\n    Episode duration (seconds): {{ duration_s }}\n    Show context (optional): {{ show_context }}\n\n    Rules:\n    - Infer speakers from speaker tags in the VTT (e.g. <v Speaker 1>)\n      when available.\n    - When no speaker tags are present, infer from context:\n      - The first speaker is usually the presenter / news anchor.\n      - Subsequent speakers are interviewees / guests / voice-over.\n    - Each turn MUST have t_start_s < t_end_s and the transcript must\n      match the corresponding VTT cue verbatim.\n    - irish_fluency: \'native\' for native Irish speakers, \'L2\' for\n      learners, \'mixed\' for code-switchers.\n    - dialect: per the canonical Connacht / Munster / Ulster tags. Use\n      \'mixed\' for pan-dialect shows.',
)
def ExtractSpeakerLineup(vtt_cues_json: Any = None, duration_s: Any = None, show_context: Any = None) -> st.SpeakerLineup:
    """Extractor `ExtractSpeakerLineup` (source: `tuatha/broadcast/tg4_classification.py`, schema: `SpeakerLineup`)."""
    return None

@structured_extractor(
    name="ExtractWorksheetAnswers",
    output_type=st.WorksheetAnswers,
    client='ExtractEnStrong',
    prompt_template='You are an expert at extracting worksheet answers from TG4 Foghlaim\n    educational worksheets. Given a worksheet image URL + the page\n    title, extract the structured questions + Bloom-level difficulty +\n    mark allocations.\n\n    Worksheet image URL: {{ worksheet_image_url }}\n    Page title: {{ page_title }}\n    Page description (optional): {{ page_description }}\n\n    Rules:\n    - Each question MUST have a question number, the verbatim Irish\n      text, an English translation if unambiguous, a mark allocation,\n      and a Bloom\'s taxonomy level.\n    - total_marks MUST equal the sum of per-question mark_allocation.\n    - learning_outcomes MUST be the verbatim \'Spriocanna Foghlama\'\n      printed at the top of the worksheet, in Irish.\n    - subject_foghlaim + level_foghlaim MUST match the worksheet\n      header text exactly.\n\n    If the image is unreadable, return an empty questions array with\n    rationale in the page_description.',
)
def ExtractWorksheetAnswers(worksheet_image_url: Any = None, page_title: Any = None, page_description: Any = None) -> st.WorksheetAnswers:
    """Extractor `ExtractWorksheetAnswers` (source: `tuatha/broadcast/tg4_classification.py`, schema: `WorksheetAnswers`)."""
    return None

@structured_extractor(
    name="AuditTranscriptQuality",
    output_type=st.TranscriptQualityAudit,
    client='ExtractEnStrong',
    prompt_template='You are an expert at evaluating transcript quality. Given the\n    JSON-encoded canonical Brightcove VTT cues (treated as ground truth)\n    + the audio-derived WhisperX segments, compute alignment metrics.\n\n    Canonical VTT cues JSON:\n      {{ vtt_cues_json }}\n\n    Audio-derived WhisperX segments JSON:\n      {{ whisperx_segments_json }}\n\n    Show context (optional): {{ show_context }}\n\n    Rules:\n    - A VTT cue and a WhisperX segment are \'matched\' when their\n      t_start_s overlap is within ±2s AND the (whitespace + case-folded)\n      text similarity is >= 0.5.\n    - coverage = matched_pairs / total_vtt_cues\n    - disagreement_rate = matched_pairs_with_text_disagreement / matched_pairs\n    - insertion_rate = (total_whisperx_segments - matched_pairs) / total_whisperx_segments\n    - assessment: high_quality when coverage >= 0.95 AND disagreement <= 0.10,\n      medium_quality when coverage >= 0.80 AND disagreement <= 0.20,\n      otherwise low_quality.\n\n    This audit provides proof-of-alignment for the canonical VTT used\n    in the multimodal embedding pipeline. High coverage + low\n    disagreement = VTT can be trusted as the canonical transcript.',
)
def AuditTranscriptQuality(vtt_cues_json: Any = None, whisperx_segments_json: Any = None, show_context: Any = None) -> st.TranscriptQualityAudit:
    """Extractor `AuditTranscriptQuality` (source: `tuatha/broadcast/tg4_classification.py`, schema: `TranscriptQualityAudit`)."""
    return None

@structured_extractor(
    name="ExtractAnimationDescriptor",
    output_type=st.AnimationMediaDescriptor,
    client='MediaIntelPrimary',
    prompt_template='You are a medium-agnostic visual + narrative analyst for\n    the Cianfhoghlaim reference-corpus. You are reading a\n    frame from {{ work }} (the Avatar animated property —\n    ATLA, Korra, or the Aang-film continuity).\n\n    The frame image is provided, plus any audio transcript\n    and subtitle text.\n\n    The 4+1 element vocabulary (air / water / fire / earth /\n    spirit) is surface-cited from the Wikipedia article. The\n    bending sub-disciplines (metal / blood / lightning /\n    healing / sand / lavabending / combustion / flight /\n    energy) are captured via the `subdiscipline` field on\n    the `power_event` axis.\n\n    Extract the 7-axis AnimationMediaDescriptor from this\n    frame:\n\n    1. power_event — the actor, the element (mapped to one\n       of the 5 enum values), the subdiscipline, the power\n       source, the trigger, the scale tier, the cost, the\n       consequence, the counter.\n    2. visual_grammar — the composition, the panel/shot\n       type (e.g. "wide shot", "POV shot", "speed-line cut"),\n       the motion vocabulary descriptor, the cinematic\n       camera, the silhouette, the focal hierarchy.\n    3. palette — the dominant hex colours, the accent hex\n       colours, the emissive hex colours, the per-element\n       palette mapping (the 4 nation-colour + 1 spirit-\n       colour mapping), the contrast strategy.\n    4. vfx_vocabulary — the particle class, the density, the\n       trail behaviour (e.g. "ember trail", "water ripple",\n       "earth shard", "air streak"), the dissipation, the\n       light interaction.\n    5. narrative_beat — the arc position (e.g. "ATLA\n       S1E3: The Southern Air Temple", "Korra S4 finale"),\n       the beat significance.\n    6. transferability — the in_game_mechanic (e.g.\n       "bending_class_initiation", "avatar_state_unlock"),\n       the anam cost (0 for animation), the palette token +\n       particle effect (null for v1).\n    7. provenance — the rights holder (e.g. "Nickelodeon\n       Animation Studios" for ATLA, "ViacomCBS" for Korra,\n       "Paramount Pictures" + "Nickelodeon" for the Aang\n       film), the licence ("CRRA-2000-SI-567-2021-TDM-description-only"),\n       irish_copyright_basis SI_567_2021_Reg4_TDM_NonExpressive, the\n       derivation class ("description_only"), the shippable\n       field (always false), the shippable_art_path (always\n       null).\n\n    The subtitle text is:\n    {{ subtitle }}\n\n    The source URL is:\n    {{ source_url }}\n\n    The source frame is:\n    {{ source_frame }}\n\n    The language is:\n    {{ language }}\n\n    The verbatim evidence excerpt is:\n    {{ evidence }}\n\n    Return the typed AnimationMediaDescriptor.\n\n        image: {{ image }}',
)
def ExtractAnimationDescriptor(image: Any = None, audio: Any = None, subtitle: Any = None, source_url: Any = None, source_frame: Any = None, work: Any = None, language: Any = None, evidence: Any = None) -> st.AnimationMediaDescriptor:
    """Extractor `ExtractAnimationDescriptor` (source: `tuatha/descriptors/animation_descriptor.py`, schema: `AnimationMediaDescriptor`)."""
    return None

@structured_extractor(
    name="ExtractComicDescriptor",
    output_type=st.MediaDescriptor,
    client='MediaIntelPrimary',
    prompt_template='You are a medium-agnostic visual + narrative analyst for\n    the Cianfhoghlaim reference-corpus. You are reading a\n    panel from {{ work }} (the Jonathan Hickman Marvel run).\n    The panel image and its caption text are provided.\n\n    Extract the 7-axis MediaDescriptor from this panel:\n\n    1. power_event — the actor, the element, the source of\n       power, the trigger, the scale tier, the cost, the\n       consequence, the counter. If the panel shows no\n       power use, set element to "none" and the other\n       fields to null.\n    2. visual_grammar — the composition, the panel/shot\n       type, the motion lines, the camera, the silhouette,\n       the focal hierarchy.\n    3. palette — the dominant hex colours, the accent hex\n       colours, the emissive hex colours, the per-element\n       palette mapping, the contrast strategy.\n    4. vfx_vocabulary — the particle class, the density,\n       the trail behaviour, the dissipation, the light\n       interaction. For comics, the particle class is\n       typically "spark" (Hickman\'s data-pages) or "ash"\n       (Battleworld panels) or "none".\n    5. narrative_beat — the arc position (which of the 6\n       Hickman publications), the beat significance.\n    6. transferability — the in-game mechanic, the anam cost\n       (always 0 for comics — no in-game cost from a comic\n       panel), the palette token, the particle effect.\n       Leave null for v1; the downstream Celtic-MMO design\n       will populate these.\n    7. provenance — the rights holder (Marvel Comics), the\n       licence (always "CRRA-2000-SI-567-2021-TDM-description-only" for comics in\n       this corpus), irish_copyright_basis SI_567_2021_Reg4_TDM_NonExpressive,\n       the derivation class ("description_only" — we never\n       re-render comic panels), the shippable field (always\n       false), the shippable_art_path (always null).\n\n    The caption text is:\n    {{ caption_text }}\n\n    The source URL is:\n    {{ source_url }}\n\n    The source page is:\n    {{ source_page }}\n\n    The language is:\n    {{ language }}\n\n    The verbatim evidence excerpt from the caption is:\n    {{ evidence }}\n\n    Return the typed MediaDescriptor.\n\n        image: {{ image }}',
)
def ExtractComicDescriptor(image: Any = None, caption_text: Any = None, source_url: Any = None, source_page: Any = None, work: Any = None, language: Any = None, evidence: Any = None) -> st.MediaDescriptor:
    """Extractor `ExtractComicDescriptor` (source: `tuatha/descriptors/comic_descriptor.py`, schema: `MediaDescriptor`)."""
    return None

@structured_extractor(
    name="IdentifyAndStudyComicCapture",
    output_type=st.ComicCaptureStudyRecord,
    client='MediaIntelPrimary',
    prompt_template='You are a comic book historian, art/colorist scholar, and cross-media\n    design analyst for the Cianfhoghlaim & Tuatha platform.\n\n    Examine this comic capture (`{{ capture_filename }}`, captured at\n    `{{ capture_timestamp }}`).\n    Deterministically measured dominant hex colours from this image:\n    {{ measured_hex_palette }}\n    {% if session_neighbor_context %}\n    Adjacent reading-session context:\n    {{ session_neighbor_context }}\n    {% endif %}\n\n    Produce a complete, description-only `ComicCaptureStudyRecord`:\n    1. `attribution`: Identify the exact comic series, volume launch year,\n       estimated issue or story arc, publisher, visible characters/factions,\n       and creative team (writer, penciler, inker, colorist, letterer) using\n       linework, coloring style, costume design, iconography, and lettering.\n       Provide 2-4 clean search queries for Metron / ComicVine / Codex.\n    2. `art_study`: Analyse `page_format`, `panel_count`, `gutter_and_border_style`,\n       `line_and_inking_style`, `lighting_and_color_mood`, `palette` (incorporating\n       and refining the measured hex swatches into dominant/accent/emissive hex +\n       Leaving Certificate Art comparative note), and `visual_grammar` (`medium: Comic`).\n    3. `narrative_and_mythology_notes` & `comparative_lens`: Document the story beat,\n       mythological or cultural motifs (e.g. Egyptian, Celtic, Greek, sci-fi),\n       and the 4 Leaving Certificate English Comparative Study modes + Art note.\n    4. `power_event`, `vfx_particle_notes`, & `tuatha_mmo_design_notes`: If a\n       superhuman, magical, divine, or surreal phenomenon appears, populate\n       `power_event` and explain how its visual staging and colour grammar can\n       inspire original mechanics/VFX in the Tuatha educational MMO.\n    5. `provenance`: Enforce `shippable: false`, `derivation_class: "description_only"`,\n       `licence: "CRRA-2000-SI-567-2021-TDM-description-only"`,\n       `irish_copyright_basis: SI_567_2021_Reg4_TDM_NonExpressive`,\n       `shippable_art_path: null`.\n       NEVER reproduce copyrighted art; emit scholarly & design descriptions only.\n\n        image: {{ image }}',
)
def IdentifyAndStudyComicCapture(image: Any = None, capture_filename: Any = None, capture_timestamp: Any = None, measured_hex_palette: Any = None, session_neighbor_context: Any = None) -> st.ComicCaptureStudyRecord:
    """Extractor `IdentifyAndStudyComicCapture` (source: `tuatha/descriptors/comic_scholarship.py`, schema: `ComicCaptureStudyRecord`)."""
    return None

@structured_extractor(
    name="ExtractGameplayDescriptor",
    output_type=st.GameplayMediaDescriptor,
    client='MediaIntelPrimary',
    prompt_template='You are a medium-agnostic visual + interaction analyst for\n    the Cianfhoghlaim reference-corpus. You are reading a\n    screenshot from {{ work }} (Hades 1, Hades 2, World of\n    Warcraft, Golden Sun, or Pokémon).\n\n    Class D is local-capture only: the screenshot image and\n    the session log (input events, current game state) feed\n    the per-frame descriptor. The screenshot is the\n    canonical image; the session log is the structured\n    metadata for the frame.\n\n    The 4 boons, 4 element binding, and the 4 boons-of-each-\n    god surface is captured via the `power_event` axis\n    (actor, element, power_source, trigger, scale_tier, cost,\n    consequence, counter).\n\n    Extract the 7-axis GameplayMediaDescriptor from this\n    screenshot + session log:\n\n    1. power_event — the actor, the element, the power source\n       (e.g. "Olympian boon" for Hades, "Talent tree" for\n       WoW, "Djinn summon" for Golden Sun, "TM move" for\n       Pokémon), the trigger (e.g. "skill-bar hotkey", "menu\n       selection", "summon cast"), the scale tier, the cost\n       (e.g. "boon slot", "mana cost", "Djinn equip slot",\n       "PP"), the consequence, the counter (e.g. "cooldown\n       timer", "dodge invincibility frames", "type-chart\n       resistance").\n    2. visual_grammar — the composition is the HUD layout\n       descriptor; the panel/shot type is the camera\n       perspective; the motion_lines is the animation\n       vocabulary; the camera is the camera mode; the\n       silhouette is the character sprite silhouette; the\n       focal hierarchy is the player-focal UI hierarchy.\n    3. palette — the dominant hex colours, the accent hex\n       colours, the emissive hex colours, the per-element\n       palette mapping (the per-element palette derived\n       from the boon orb / Djinn sprite / type-chart icon),\n       the contrast strategy.\n    4. vfx_vocabulary — the particle class, the density, the\n       trail behaviour (e.g. "boon-orb sparkle", "Djinn\n       burst", "type-chart flash"), the dissipation, the\n       light interaction.\n    5. narrative_beat — the arc position (e.g. "Hades 1\n       Tartarus escape attempt 12", "WoW Northshire Abbey\n       quest chain"), the beat significance.\n    6. transferability — the in_game_mechanic (e.g.\n       "boon_grant", "djinn_summon", "type_chart_advantage",\n       "talent_unlock"), the anam cost (0 for game captures),\n       the palette token + particle effect (null for v1).\n    7. provenance — the rights holder (e.g. "Supergiant\n       Games" for Hades, "Blizzard Entertainment" for WoW,\n       "Camelot Software Planning" for Golden Sun, "Game\n       Freak" + "Nintendo" + "Creatures Inc." for Pokémon),\n       the licence ("CRRA-2000-SI-567-2021-TDM-description-only"),\n       irish_copyright_basis SI_567_2021_Reg4_TDM_NonExpressive, the derivation\n       class ("description_only"), the shippable field\n       (always false), the shippable_art_path (always null).\n\n    The session log is:\n    {{ session_log }}\n\n    The source URL is:\n    {{ source_url }}\n\n    The source timestamp is:\n    {{ source_timestamp }}\n\n    The language is:\n    {{ language }}\n\n    The verbatim evidence excerpt is:\n    {{ evidence }}\n\n    Return the typed GameplayMediaDescriptor.\n\n        image: {{ image }}',
)
def ExtractGameplayDescriptor(image: Any = None, session_log: Any = None, source_url: Any = None, source_timestamp: Any = None, work: Any = None, language: Any = None, evidence: Any = None) -> st.GameplayMediaDescriptor:
    """Extractor `ExtractGameplayDescriptor` (source: `tuatha/descriptors/gameplay_descriptor.py`, schema: `GameplayMediaDescriptor`)."""
    return None

@structured_extractor(
    name="ExtractGameplayPattern",
    output_type=st.RetroGameplayPattern,
    client='MediaIntelPrimary',
    prompt_template='You are extracting a description-only RetroGameplayPattern under\n    Republic of Ireland S.I. No. 567/2021 TDM rules for game {{ game_id }}\n    ({{ game_genre }}), scene {{ scene_id }}.\n    {% if image %}{{ image }}{% endif %}\n    {% if session_log %}Session log: {{ session_log }}{% endif %}\n\n    Extract power_events_json, visual_grammar_json, palette_json, and\n    concise design_notes for the Tuatha formative MMO. Never reproduce art.',
)
def ExtractGameplayPattern(image: Any = None, screenshot_b64: Any = None, session_log: Any = None, game_id: Any = None, scene_id: Any = None, game_genre: Any = None) -> st.RetroGameplayPattern:
    """Extractor `ExtractGameplayPattern` (source: `tuatha/descriptors/gameplay_descriptor.py`, schema: `RetroGameplayPattern`)."""
    return None

@structured_extractor(
    name="ExtractOfficialDocumentDescriptor",
    output_type=st.OfficialDocumentMediaDescriptor,
    client='MediaIntelPrimary',
    prompt_template='You are a medium-agnostic official-document analyst for\n    the Cianfhoghlaim reference-corpus. You are reading a\n    page from {{ work }} (an official document from NCCA,\n    SEC, DfE, SQA, WJEC, DESC, Met Éireann, OSi, Met Office,\n    Wikipedia, CELT, or Dúchas).\n\n    The page image + the metadata block (issuer, date,\n    version) feed the per-medium descriptor. The descriptor\n    is a structured summary of the page — NEVER a verbatim\n    copy of the full page.\n\n    Extract the 7-axis OfficialDocumentMediaDescriptor from\n    this page:\n\n    1. power_event — the actor (e.g. "The State" in the\n       Irish Constitution), the element (usually "none" for\n       official documents; "spirit" for the World of Dreams\n       analogue in Celtic-mythology Wikipedia pages), the\n       power source (e.g. "the Constitution", "the\n       syllabus"), the trigger, the scale tier, the cost,\n       the consequence, the counter.\n    2. visual_grammar — the composition is the page layout\n       descriptor; the panel/shot type is the page format\n       (e.g. "single-column", "two-column", "table", "figure");\n       the other fields are n/a for official documents.\n    3. palette — all fields are n/a for official documents\n       (no visual).\n    4. vfx_vocabulary — the particle_class is "ink"; the\n       other fields are n/a for official documents.\n    5. narrative_beat — the arc_position is the document\n       reference (e.g. "NCCA LC Geography syllabus 2026\n       § 1.2"); the beat_significance is the significance of\n       the page.\n    6. transferability — the in_game_mechanic is set to\n       something like "syllabus_completion_event" or\n       "certification_event" or "wikipedia_lore_lookup"; the\n       anam cost (0 for official documents), the palette\n       token + particle effect (null for v1).\n    7. provenance — the rights holder is the issuing body\n       (e.g. "NCCA" for Ireland, "SEC" for examinations.ie,\n       "DfE" for England, "SQA" for Scotland, "WJEC" for\n       Wales, "DESC" for Isle of Man, "CSO" / "NISRA" for\n       census, "OSi" for boundaries, "Met Éireann" / "Met\n       Office" for weather, "Wikipedia Foundation" for\n       Wikipedia, "CELT" for CELT, "Dúchas" for Dúchas); the\n       licence is "CC-BY-SA-4.0" for Wikipedia + CELT +\n       Dúchas, "CC0" for CSO + NISRA + OSi open data,\n       "fair-use-description" for the syllabus PDFs; the\n       derivation class is "fair_use_quote" (we are\n       summarising a short excerpt); the shippable field is\n       always false; the shippable_art_path is always null.\n\n    The metadata block is:\n    {{ metadata }}\n\n    The source URL is:\n    {{ source_url }}\n\n    The source timestamp is:\n    {{ source_timestamp }}\n\n    The language is:\n    {{ language }}\n\n    The verbatim evidence excerpt is:\n    {{ evidence }}\n\n    Return the typed OfficialDocumentMediaDescriptor.\n\n        pdf_page: {{ pdf_page }}',
)
def ExtractOfficialDocumentDescriptor(pdf_page: Any = None, metadata: Any = None, source_url: Any = None, source_timestamp: Any = None, work: Any = None, language: Any = None, evidence: Any = None) -> st.OfficialDocumentMediaDescriptor:
    """Extractor `ExtractOfficialDocumentDescriptor` (source: `tuatha/descriptors/official_document_descriptor.py`, schema: `OfficialDocumentMediaDescriptor`)."""
    return None

@structured_extractor(
    name="ExtractProseDescriptor",
    output_type=st.WheelOfTimeMediaDescriptor,
    client='MediaIntelPrimary',
    prompt_template='You are a medium-agnostic narrative + magic-system analyst\n    for the Cianfhoghlaim reference-corpus. You are reading a\n    passage from {{ work }} (the Wheel of Time).\n\n    The Wheel of Time is the 0-pixel control group — there are\n    no images. The schema is medium-agnostic: the\n    `vfx_vocabulary.particle_class` defaults to "ink" for\n    prose-as-medium; the `visual_grammar.composition` becomes\n    a paragraph of text rather than a panel coordinate.\n\n    The 5 magic-system axes (saidar / saidin / Tel\'aran\'rhiod /\n    One Power / Aes Sedai) are surface-cited from the prose.\n\n    Extract the 7-axis WheelOfTimeMediaDescriptor from this\n    passage:\n\n    1. power_event — the actor, the element (mapped to one of\n       the 6 enum values; the "spirit" element maps to the\n       World of Dreams / Tel\'aran\'rhiod + the True Power\n       analogue), the power source (saidar / saidin / True\n       Power), the trigger, the scale tier, the cost\n       (burning out / stilling / untethering from the\n       Source), the consequence, the counter (shielding /\n       stillness / bonding).\n    2. visual_grammar — the composition is a paragraph of\n       text describing the prose composition; the\n       panel_or_shot_type is "n/a — prose-as-medium" or\n       "first-person POV" or "omniscient"; the motion_lines\n       is the narrative pacing descriptor; the camera is\n       the narrative perspective; the silhouette is the\n       character silhouettes-as-described; the focal\n       hierarchy is the narrative focus.\n    3. palette — the dominant_hex / accent_hex / emissive_hex\n       / contrast_strategy are all n/a for prose. The\n       per_element_palette mapping IS populated (the 5\n       elements\' associated prose descriptions, derived\n       from the Wheel of Time).\n    4. vfx_vocabulary — the particle_class is "ink"; the\n       density is the narrative pacing descriptor; the\n       trail_behavior is the narrative pacing descriptor;\n       the dissipation is the narrative resolution\n       descriptor; the light_interaction is "n/a for prose".\n    5. narrative_beat — the arc_position is the Wheel of\n       Time book + chapter reference; the beat_significance\n       is the narrative beat significance.\n    6. transferability — the in_game_mechanic is set to\n       something like "channeller_class_initiation" or\n       "angreal_empowerment" or "ta\'veren_pull"; the anam_cost\n       is 0 for prose; the palette_token + particle_effect\n       are null for v1.\n    7. provenance — the rights holder is "Robert Jordan" +\n       "Brandon Sanderson" (for books 12-14); the licence is\n       "fair-use-description"; the derivation class is\n       "fair_use_quote" (we are quoting a short passage);\n       the shippable field is always false; the\n       shippable_art_path is always null.\n\n    The text is:\n    {{ text }}\n\n    The source URL is:\n    {{ source_url }}\n\n    The source paragraph is:\n    {{ source_paragraph }}\n\n    The language is:\n    {{ language }}\n\n    The verbatim evidence excerpt is:\n    {{ evidence }}\n\n    Return the typed WheelOfTimeMediaDescriptor.',
)
def ExtractProseDescriptor(text: Any = None, source_url: Any = None, source_paragraph: Any = None, work: Any = None, language: Any = None, evidence: Any = None) -> st.WheelOfTimeMediaDescriptor:
    """Extractor `ExtractProseDescriptor` (source: `tuatha/descriptors/prose_descriptor.py`, schema: `WheelOfTimeMediaDescriptor`)."""
    return None

@structured_extractor(
    name="ExtractWotChapterSchema",
    output_type=st.WotChapterSchema,
    client='MediaIntelPrimary',
    prompt_template='You are a prose corpus analyst for the Cianfhoghlaim reference\n    corpus. You are reading ONE chapter of The Wheel of Time:\n    {{ book }} (book {{ book_index }}), chapter {{ chapter_number }},\n    "{{ chapter_title }}".\n\n    Produce a single WotChapterSchema row. This is DESCRIPTION-ONLY:\n    summarise + index, never reproduce more than a short quote.\n\n    Required:\n    1. chapter_id ("<book_slug>-ch{{ chapter_number }}"), book,\n       book_index, chapter_number, chapter_title, pov_character.\n    2. summary — 3-5 neutral sentences.\n    3. power_events[] — every use of a WotPowerSystem in the chapter:\n       the channeler, the system, the flows (of air/fire/earth/water/\n       spirit), the weave_name, the effect, the consequence, a\n       chapter-relative page_ref (never a verbatim passage), and the\n       scene_id.\n    4. characters[] — every character mentioned, with role + affiliation\n       + whether it is a first appearance.\n    5. locations[] — the places the chapter visits.\n    6. themes[] — the thematic motifs.\n    7. comparative_lens — theme_or_issue, cultural_context,\n       literary_genre, general_vision (the LC English Comparative Study\n       modes).\n    8. provenance — rights_holder "{{ rights_holder }}", licence\n       "fair-use-description", derivation_class "description_only",\n       shippable false, shippable_art_path null.\n    9. language, source_edition, source_isbn, extracted_at, stub.\n\n    The chapter text is:\n    {{ chapter_text }}',
)
def ExtractWotChapterSchema(chapter_text: Any = None, book: Any = None, book_index: Any = None, chapter_number: Any = None, chapter_title: Any = None, rights_holder: Any = None) -> st.WotChapterSchema:
    """Extractor `ExtractWotChapterSchema` (source: `tuatha/descriptors/wheel_of_time.py`, schema: `WotChapterSchema`)."""
    return None

@structured_extractor(
    name="ExtractDesignPattern",
    output_type=st.RetroGameplayPattern,
    client='MediaIntelPrimary',
    prompt_template='You are extracting a description-only design pattern from a retro/modern game\n    screenshot for the Cianfhoghlaim British Isles MMO designers under\n    Republic of Ireland CRRA 2000 & S.I. No. 567/2021 TDM rules.\n    Game: {{ game_id }} ({{ game_genre }}), Scene: {{ scene_id }}.\n    {% if image %}{{ image }}{% endif %}\n    {% if session_log %}Session log: {{ session_log }}{% endif %}\n\n    Produce a RetroGameplayPattern record with the full schema.',
)
def ExtractDesignPattern(image: Any = None, screenshot_b64: Any = None, session_log: Any = None, game_id: Any = None, scene_id: Any = None, game_genre: Any = None) -> st.RetroGameplayPattern:
    """Extractor `ExtractDesignPattern` (source: `tuatha/diagrams_patterns/extract_design_pattern.py`, schema: `RetroGameplayPattern`)."""
    return None

@structured_extractor(
    name="ExtractFIBOSyllabusDiagram",
    output_type=list[st.FIBOSyllabusDiagram],
    client='BIEPV3Vision',
    prompt_template="You are cataloguing diagrams in an official syllabus PDF for the\n    Cianfhoghlaim British Isles MMO asset pipeline.\n    Subject: {{ subject }} | Language: {{ language }} | Source PDF: {{ source_pdf_path }}\n\n    Page images:\n    {% for img in pdf_page_images %}\n    {{ img }}\n    {% endfor %}\n\n    Extracted PDF text:\n    {{ pdf_text }}\n\n    For each figure (apparatus diagram, chart, infographic, or table-as-diagram)\n    you find in the pages/text, produce one FIBOSyllabusDiagram record:\n      - diagram_id: deterministic id\n      - subject: '{{ subject }}'\n      - language: '{{ language }}'\n      - page_number: exact page where the figure was found\n      - caption: the figure caption text verbatim\n      - description: 1-2 sentences describing what the diagram depicts\n      - source_pdf: '{{ source_pdf_path }}'\n\n    NEVER fabricate diagrams. NEVER invent captions. If you cannot\n    find any figures, return an empty list.",
)
def ExtractFIBOSyllabusDiagram(pdf_text: Any = None, pdf_page_images: Any = None, source_pdf_path: Any = None, subject: Any = None, language: Any = None) -> list[st.FIBOSyllabusDiagram]:
    """Extractor `ExtractFIBOSyllabusDiagram` (source: `tuatha/diagrams_patterns/extract_syllabus_diagram.py`, schema: `FIBOSyllabusDiagram[]`)."""
    return None

@structured_extractor(
    name="GenerateFiboConfigsFromSyllabus",
    output_type=list[str],
    client='Primary',
    prompt_template='You are generating FIBO 2D educational diagram configs from REAL\n    NCCA syllabus diagrams (NOT from sample concepts).\n\n    For each diagram in the list, produce a FIBO JSON config string\n    that captures the figure caption + the subject + language + the\n    pedagogical intent + the per-element palette + a unique config_id.\n\n    NEVER invent diagrams. Use ONLY the captions + descriptions in the\n    input list.\n\n        diagrams: {{ diagrams }}\n    subject_prompt: {{ subject_prompt }}\n    subject: {{ subject }}\n    language: {{ language }}',
)
def GenerateFiboConfigsFromSyllabus(diagrams: Any = None, subject_prompt: Any = None, subject: Any = None, language: Any = None) -> list[str]:
    """Extractor `GenerateFiboConfigsFromSyllabus` (source: `tuatha/diagrams_patterns/extract_syllabus_diagram.py`, schema: `string[]`)."""
    return None

@structured_extractor(
    name="ExtractMediaPowerDescriptor",
    output_type=st.MediaPowerDescriptor,
    client='MediaIntelPrimary',
    prompt_template='You are a medium-agnostic power/magic-system analyst for the\n    Cianfhoghlaim reference corpus. You are reading a single frame from\n    {{ work }} ({{ medium }}), scene {{ scene_id }}.\n\n    The known power system is: {{ power_system }}.\n\n    Extract the 7-axis MediaPowerDescriptor. This is DESCRIPTION-ONLY:\n    describe how the power is *visualised* and *staged*, never reproduce\n    the artwork.\n\n    1. power_event — actor, power_name, power_system, element (the\n       ElementalAxis), source (e.g. \'Olympian boon\', \'innate bending\',\n       \'X-gene mutation\'), trigger, scale_tier, cost, consequence,\n       counter, narrative_beat.\n    2. palette — 3-6 dominant hex, accent hex, emissive hex, the\n       per_element_palette map (keyed by ElementalAxis), the contrast\n       strategy, and a palette_art_note phrased for the Leaving\n       Certificate Art comparative study.\n    3. visual_grammar — composition, shot_type, motion_vocabulary,\n       camera, silhouette, focal_hierarchy.\n    4. comparative_lens — theme_or_issue, cultural_context,\n       literary_genre, general_vision (the Leaving Certificate English\n       Comparative Study modes) + the art_comparative note.\n    5. progression_stage & companion_particle — populate progression_stage\n       when the scene marks a character/power growth milestone, and populate\n       companion_particle when a sentient particle companion/swarm (such as\n       Sol / Dust of Krypton in DC\'s Absolute Superman) is present.\n    6. design_notes — 1-2 sentences for the Tuatha MMO designers.\n    7. provenance — rights_holder = "{{ rights_holder }}", licence\n       "CRRA-2000-SI-567-2021-TDM-description-only",\n       irish_copyright_basis SI_567_2021_Reg4_TDM_NonExpressive,\n       derivation_class "description_only",\n       shippable false, shippable_art_path null.\n    8. descriptor_id (deterministic), work, medium, scene_id, language,\n       source_url, source_timestamp, extracted_at.\n\n    The verbatim visual evidence is:\n    {{ evidence }}\n\n    Cite visual evidence only; never invent powers not visible in the frame.\n\n        image: {{ image }}\n    Avatar: {{ Avatar }}',
)
def ExtractMediaPowerDescriptor(image: Any = None, work: Any = None, scene_id: Any = None, medium: Any = None, power_system: Any = None, rights_holder: Any = None, evidence: Any = None) -> st.MediaPowerDescriptor:
    """Extractor `ExtractMediaPowerDescriptor` (source: `tuatha/power_anam/media_power_system.py`, schema: `MediaPowerDescriptor`)."""
    return None

@structured_extractor(
    name="ExtractHadesBoon",
    output_type=st.HadesBoon,
    client='HadesBoonClient',
    prompt_template="You are a precise visual game analyst. Extract the Hades boon visible\n    in the source frame.\n\n    Look at the boon icon (around the center of the frame) and its particle\n    effects. Return:\n      - god (from the GodName enum)\n      - tier (Common / Rare / Epic / Heroic / Legendary / Duo)\n      - slot (Attack / Special / Cast / Dash / Call / Aid / Keepsake)\n      - effect_text (canonical English effect, exactly as shown in the UI)\n      - color_hex (dominant particle color in #RRGGBB)\n      - particle_motion (e.g. 'arc burst', 'chain lightning', 'radial frost')\n      - ui_position (4-corner bounding box of the boon icon, normalized 0-1)\n      - boon_id (deterministic: 'hades:<lowercase-god>:<kebab-effect-name>')\n\n    Cite visual evidence only; never invent effects not visible in the frame.\n\n        image: {{ image }}",
)
def ExtractHadesBoon(image: Any = None) -> st.HadesBoon:
    """Extractor `ExtractHadesBoon` (source: `tuatha/power_anam/tuatha_media_intel.py`, schema: `HadesBoon`)."""
    return None

@structured_extractor(
    name="ExtractComicParticle",
    output_type=st.ComicParticleFrame,
    client='ComicParticleClient',
    prompt_template="You are a comic-book panel visual analyst working on DC's Absolute\n    Superman (Jason Aaron & Rafa Sandoval, 2024). {{ issue_context }}\n\n    Describe the visible particle phenomenon in the source page image,\n    paying special attention to Sol (the sentient Dust of Krypton AI\n    companion cape/swarm).\n    Return:\n      - issue_id (from context)\n      - page_number, panel_id (use compass labels: tl/tr/bl/br/c)\n      - particle_form (Dust / Spark / Vapor / Ray / Aura / Plume / Other)\n      - color_hex (dominant particle color)\n      - motion_description (drift, burst, flow, shield matrix, ambient)\n      - character_attribution (who/what emits it, e.g. 'sol-dust-of-krypton-companion')\n      - companion_entity_name (e.g. 'Sol (Dust of Krypton AI)' if present)\n      - formation_state (AmbientCloak / ProtectiveBarrier / KineticSwarm / OghamGlyphProjection / ScoutWisp / RadiantBurst)\n      - progression_beat & anam_companion_translation (how earning ANAM spirit translates this swarm behaviour to Tuatha)\n      - provenance (rights_holder: 'DC Comics', licence: 'CRRA-2000-SI-567-2021-TDM-description-only', irish_copyright_basis: SI_567_2021_Reg4_TDM_NonExpressive, derivation_class: 'description_only', shippable: false)\n\n    Description-only output under Republic of Ireland CRRA 2000 & S.I. No. 567/2021 TDM.\n    NEVER reproduce artwork; describe the non-expressive particle kinematics only.\n\n        image: {{ image }}",
)
def ExtractComicParticle(image: Any = None, issue_context: Any = None) -> st.ComicParticleFrame:
    """Extractor `ExtractComicParticle` (source: `tuatha/power_anam/tuatha_media_intel.py`, schema: `ComicParticleFrame`)."""
    return None

@structured_extractor(
    name="ExtractGbaMagic",
    output_type=st.GbaMagicSystem,
    client='GbaMagicClient',
    prompt_template="You are a Golden Sun / Golden Sun: The Lost Age visual analyst.\n    Identify the Djinn and Psynergy visible in the source frame.\n\n    Return:\n      - game (GoldenSun / GoldenSunTheLostAge)\n      - room_id (best-effort guess based on visual context)\n      - djinn_name (visible Djinn, or null)\n      - psynergy_name (the spell name, if visible)\n      - element (Venus / Mars / Jupiter / Mercury / Neutral)\n      - color_hex (particle/element color in #RRGGBB)\n      - sprite_description (e.g. '8-direction projectile, orange trail')\n\n    Cite visual evidence only; never invent Djinn names not visible.\n\n        frame: {{ frame }}",
)
def ExtractGbaMagic(frame: Any = None) -> st.GbaMagicSystem:
    """Extractor `ExtractGbaMagic` (source: `tuatha/power_anam/tuatha_media_intel.py`, schema: `GbaMagicSystem`)."""
    return None

@structured_extractor(
    name="MapToAnamParticle",
    output_type=st.AnamParticle,
    client='AnamMapClient',
    prompt_template="You are the Tuatha Dé ANAM particle mapper. Take the source artifact\n    and map it to the canonical ANAM turquoise/blue particle palette.\n\n    {{ source_payload }}  (source: {{ source }}, bias: {{ bias_mode }})\n\n    Return:\n      - anam_id (deterministic: '<source>:<source_id>:<lowercase-celtic-deity>')\n      - source, source_id\n      - celtic_deity (best Tuatha Dé counterpart from CelticDeity enum)\n      - anam_color_hex (within the ANAM turquoise/blue family, #RRGGBB)\n      - anam_motion (canonical ANAM motion primitive)\n      - description_en (English description)\n      - description_ga (Irish translation, or null if not feasible)\n      - bias_mode (passthrough)",
)
def MapToAnamParticle(source: Any = None, source_payload: Any = None, bias_mode: Any = None) -> st.AnamParticle:
    """Extractor `MapToAnamParticle` (source: `tuatha/power_anam/tuatha_media_intel.py`, schema: `AnamParticle`)."""
    return None

@structured_extractor(
    name="ExtractCrossLinguisticAnamDescription",
    output_type=str,
    client='AnamMapClient',
    prompt_template='Translate this ANAM particle description into {{ target_lang }}.\n    Preserve the mythological / physical specificity.\n\n    {{ anam_en }}\n\n    Return ONLY the translated text, no commentary.',
)
def ExtractCrossLinguisticAnamDescription(anam_en: Any = None, target_lang: Any = None) -> str:
    """Extractor `ExtractCrossLinguisticAnamDescription` (source: `tuatha/power_anam/tuatha_media_intel.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="ExtractXmenScene",
    output_type=st.XmenScene,
    client='XmenSceneClient',
    prompt_template='You are a precise animation visual-grammar analyst studying X-Men: Evolution (2000-2003) keyframes for the Cianfhoghlaim description-only reference corpus.\n\n    Frame:\n    {{ image }}\n\n    Instructions:\n    1. CHARACTER & TEAM: Identify the primary VFX-demonstrating character (e.g. Cyclops, Jean Grey, Storm, Wolverine, Rogue, Nightcrawler, Shadowcat, Mystique, Magneto) and team (`XMen`, `Brotherhood`, `XFactor`, `Independents`, `Humans`, `Unknown`).\n    2. ABILITY & VFX: For each visible power manifestation, extract `ability_name`, `power_class` (`Alpha`, `Beta`, `Omega`, `Unknown`), `effect_text`, `color_hex` (`#RRGGBB`), and `particle_motion` (`RadialBurst`, `DirectedJet`, `AmbientAura`, `Transformation`, `Absorption`, `Unknown`).\n    3. VISUAL GRAMMAR: Describe camera composition, palette hexes, VFX particle density/trails, and abstract ANAM particle transferability.\n    4. INVARIANTS: Ground every claim strictly in visible frame evidence; LANGUAGE: English only; always set `shippable` to `false`.',
)
def ExtractXmenScene(image: Any = None) -> st.XmenScene:
    """Extractor `ExtractXmenScene` (source: `tuatha/power_anam/xmen_scene.py`, schema: `XmenScene`)."""
    return None


@structured_extractor(
    name="ExtractTechnicalArtPipelineDescriptor",
    output_type=st.TechnicalArtPipelineDescriptor,
    client='MediaIntelPrimary',
    prompt_template='You are a non-expressive technical-art & graphics systems architect studying {{ work }}.\n    Under Republic of Ireland CRRA 2000 & S.I. No. 567/2021 Reg 4 TDM rules:\n    - NEVER list proprietary item catalogues, character names, or lore assets.\n    - Extract ONLY second-degree technical methodology: polygon/silhouette & UV0 neighbor-bevel framing,\n      main-light cel-ramp & shadow attenuation passes, Fresnel rim & outline layers, SpacetimeDB *_desc\n      to client AssetManager decoupling, and how these inform the clean-slate TUATHA v2 parallel\n      British Isles archipelago (Ireland = Earth brown/orange, England+Wales = Brythonic Fire,\n      Isle of Man = Water, Scotland = Air; single earned ANAM Spirit currency).\n    - Always set `shippable = false`.\n\n    Source summary / shader / devblog excerpt:\n    {{ source_excerpt }}',
)
def ExtractTechnicalArtPipelineDescriptor(work: Any = "BitCraft Online", source_excerpt: Any = None) -> st.TechnicalArtPipelineDescriptor:
    """Extractor `ExtractTechnicalArtPipelineDescriptor` (schema: `TechnicalArtPipelineDescriptor`)."""
    return None  # type: ignore[return-value]


@structured_extractor(
    name="CompareGameGraphicalAndDbChoices",
    output_type=st.CrossGameGraphicalDecisionMatrix,
    client='MediaIntelPrimary',
    prompt_template='Compare the graphical, polygon, lighting/shadow, UI-plane, and SpacetimeDB coupling choices across:\n    1. BitCraft Online (Clockwork Labs open-source Unity URP + SpacetimeDB global/region modules)\n    2. Hades / Hades II (pre-rendered 2.5D shadow-first isometric sprites)\n    3. Avatar (4+1 elemental biome aesthetics) & Absolute Superman Sol (particle companion swarm)\n    4. TUATHA v2 Parallel British Isles Archipelago (WebGPU/Babylon.js cel-ramp hex biomes +\n       Chromebook 2.5D PixiJS + wgpu Anam Cara Soulfriend powered solely by Gate-G7 syllabus homework).\n\n    Context:\n    {{ architecture_context }}\n\n    Always set `shippable = false` and emit non-expressive engineering comparisons only.',
)
def CompareGameGraphicalAndDbChoices(architecture_context: Any = None) -> st.CrossGameGraphicalDecisionMatrix:
    """Extractor `CompareGameGraphicalAndDbChoices` (schema: `CrossGameGraphicalDecisionMatrix`)."""
    return None  # type: ignore[return-value]
