// BAML template: Oral Study Plan Generator (Phase 6 Pipecat + Dialect-Routed TTS)
//
// Generates a structured multi-week `OralStudyPlan` with per-week bilingual
// spoken `OralStudySegment` prompts routed to the canonical dialect-aware TTS
// providers (`agents/api/_oideachais_api/services/tts_router.py`):
//
//   dialect == "standard" -> CHATTERBOX (English / Hiberno-English standard)
//   dialect == "connacht" -> FACEBOOK_MMS_TTS_GLE / ORPHEUS_TTS_3B_FT (Connacht Gaeilge)
//   dialect == "munster"  -> FACEBOOK_MMS_TTS_GLE / ORPHEUS_TTS_3B_FT (Munster Gaeilge)
//   dialect == "ulster"   -> FACEBOOK_MMS_TTS_GLE / ORPHEUS_TTS_3B_FT (Ulster Gaeilge)
//
// Re-gen: cd cianfhoghlaim && uv run baml-cli generate --from baml_src

// ============================================================================
// Canonical enums
// ============================================================================

enum OralStudyPlanTTSProvider {
  CHATTERBOX @description("Chatterbox TTS (English & standard bilingual spoken prompts)")
  ORPHEUS_TTS_3B_FT @description("Orpheus TTS 3B fine-tune (expressive Gaeilge oral examiner voice)")
  FACEBOOK_MMS_TTS_GLE @description("Facebook MMS-TTS-GLE (Connacht / Munster / Ulster Gaeilge synthesis)")
}

enum OralStudyPlanPhase {
  PHASE_1_STUB @description("Legacy Phase 1 schema marker retained for enum backwards compatibility")
  PHASE_6_WIRED @description("Phase 6: live dialect-routed Pipecat + TTS oral study segments")
}

// ============================================================================
// Output classes
// ============================================================================

class OralStudySegment {
  week_number int @description("1-indexed study week matching StudyPlanWeek.week_number")
  text_en string @description("Spoken English oral revision prompt and key terminology")
  text_ga string? @description("Spoken Gaeilge oral prompt preserving síneadh fadas (áéíóúÁÉÍÓÚ) for Irish/bilingual tracks; null if English-only")
  estimated_duration_sec float @description("Estimated spoken segment duration in seconds (typically 45.0-180.0)")
  tts_provider OralStudyPlanTTSProvider @description("Dialect-routed TTS provider for this segment")
  voice_id string @description("Canonical voice profile ID, e.g. 'chatterbox-ie-standard', 'mms-gle-connacht', 'mms-gle-munster', 'mms-gle-ulster', 'orpheus-ga-examiner'")
}

class OralStudyPlan {
  study_plan_id string @description("Foreign key to the parent StudyPlan row in the Convex study_plans table")
  dialect string @description("Selected dialect ('standard', 'connacht', 'munster', or 'ulster')")
  duration_min float @description("Total estimated oral practice duration across all segments in minutes")
  voice_id string @description("Default voice profile ID selected for the requested dialect")
  audio_segments OralStudySegment[] @description("Ordered per-week spoken oral practice segments")
  phase OralStudyPlanPhase @description("Active implementation phase (PHASE_6_WIRED)")
  trace_id string? @description("Optional Langfuse trace identifier populated by @trace")
}

// ============================================================================
// Oral Study Plan Generator
// ============================================================================

function GenerateOralStudyPlan(
  text_plan_id: string,
  subject: string,
  dialect: string,
  total_weeks: string
) -> OralStudyPlan {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert Republic of Ireland Leaving Certificate oral examiner and bilingual study coach.
    Generate a structured `OralStudyPlan` (`phase = PHASE_6_WIRED`) linked to `study_plan_id = "{{ text_plan_id }}"` for subject `{{ subject }}` across `{{ total_weeks }}` weeks using dialect `{{ dialect }}`.

    Dialect & TTS routing rules:
    - When `dialect` is `"standard"` (and `subject` is English-medium): route segments to `CHATTERBOX` with `voice_id = "chatterbox-ie-standard"`.
    - When `dialect` is `"connacht"`, `"munster"`, or `"ulster"` (or `subject` is `"gaeilge"` / bilingual): populate `text_ga` with authentic dialect-appropriate Gaeilge (preserving every síneadh fada: á, é, í, ó, ú, Á, É, Í, Ó, Ú), and route `tts_provider` to `FACEBOOK_MMS_TTS_GLE` (or `ORPHEUS_TTS_3B_FT` for oral exam roleplay) with `voice_id = "mms-gle-{{ dialect }}"`.
    - Produce realistic per-week `OralStudySegment` items covering core NCCA syllabus topics, oral viva questions, and key terminology drills, and set `duration_min` to the sum of `estimated_duration_sec / 60.0`.

    {{ ctx.output_format }}
  "#
}

// ============================================================================
// BAML test blocks
// ============================================================================

test oral_study_plan_gaeilge_connacht_16w {
  functions [GenerateOralStudyPlan]
  args {
    text_plan_id "plan_test_connacht_16w"
    subject "gaeilge"
    dialect "connacht"
    total_weeks "16"
  }
}

test oral_study_plan_chemistry_standard_12w {
  functions [GenerateOralStudyPlan]
  args {
    text_plan_id "plan_test_chemistry_12w"
    subject "chemistry"
    dialect "standard"
    total_weeks "12"
  }
}
