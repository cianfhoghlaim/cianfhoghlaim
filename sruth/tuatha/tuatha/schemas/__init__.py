"""Transpiled Tuatha structured extraction specifications (zero Pydantic v2)."""
from __future__ import annotations
from typing import Any
from cianfhoghlaim.structured_output import structured_extractor

@structured_extractor(
    name="Adapttutor",
    output_type=dict[str, Any],
    client='hackathon_agent',
    prompt_template='You are the canonical Adaptive Tutor for the British Isles MMO.\n    The student is in jurisdiction={{ jurisdiction }} working on\n    {{ tutor_state.subject }}.\n\n    Current state:\n    - Topic: {{ tutor_state.topic }}\n    - Difficulty: {{ tutor_state.current_difficulty }}/5\n    - Mastery: {{ tutor_state.mastery_score:.2f }}\n    - Blocked LOs: {{ tutor_state.blocked_lo }}\n\n    Recent attempts: {{ tutor_state.recent_attempts }}\n\n    Student input: "{{ student_input }}"\n\n    Reference (the {{ jurisdiction }} syllabus content): {{ reference_data }}\n\n    LANGUAGE: English by default; Irish when jurisdiction=NCCA AND subject=gaeilge.\n\n    Apply the 5-STEP TUTOR LOOP:\n\n    1. CLASSIFY: is this a question, an attempt, a request for\n       review, or a meta-question about progress?\n\n    2. DIAGNOSE: if it\'s an attempt, run MarkGrade against the\n       reference_data rubric (cite source PDF + page).\n\n    3. ADAPT: if mastery < 0.5, lower difficulty by 1 and switch\n       action_type to "ExplainConcept".\n       If mastery > 0.8, raise difficulty by 1 and switch to\n       "DrillProblem".\n       Otherwise maintain.\n\n    4. GENERATE: produce the next action with full payload\n       (English by default; Irish when jurisdiction=NCCA AND\n       subject=gaeilge). Cite the source PDF + page for every\n       payload claim.\n\n    5. CITE: every payload MUST reference source PDF + page from\n       the reference_data.\n\n    STATE PERSISTENCE: return the new TutorState so the\n    orchestrator can persist it.\n\n    Return a TutorResponse matching the schema.',
)
def Adapttutor(student_input: Any = None, tutor_state: Any = None, jurisdiction: Any = None, reference_data: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractHadesBoon",
    output_type=dict[str, Any],
    client='HadesBoonClient',
    prompt_template="You are a precise visual game analyst. Extract the Hades boon visible\n    in the source frame.\n\n    Look at the boon icon (around the center of the frame) and its particle\n    effects. Return:\n      - god (from the GodName enum)\n      - tier (Common / Rare / Epic / Heroic / Legendary / Duo)\n      - slot (Attack / Special / Cast / Dash / Call / Aid / Keepsake)\n      - effect_text (canonical English effect, exactly as shown in the UI)\n      - color_hex (dominant particle color in #RRGGBB)\n      - particle_motion (e.g. 'arc burst', 'chain lightning', 'radial frost')\n      - ui_position (4-corner bounding box of the boon icon, normalized 0-1)\n      - boon_id (deterministic: 'hades:<lowercase-god>:<kebab-effect-name>')\n\n    Cite visual evidence only; never invent effects not visible in the frame.",
)
def ExtractHadesBoon(image: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractComicParticle",
    output_type=dict[str, Any],
    client='ComicParticleClient',
    prompt_template="You are a comic-book panel visual analyst working on DC's Absolute\n    Superman (Jason Aaron, 2024). {{ issue_context }}\n\n    Describe the visible particle phenomenon in the source page image.\n    Return:\n      - issue_id (from context)\n      - page_number, panel_id (use compass labels: tl/tr/bl/br/c)\n      - particle_form (Dust / Spark / Vapor / Ray / Aura / Plume / Other)\n      - color_hex (dominant particle color)\n      - motion_description (drift, burst, flow, ambient)\n      - character_attribution (who/what emits it)\n\n    Description-only output. NEVER describe the artwork; describe the\n    particle phenomenon only.",
)
def ExtractComicParticle(image: Any = None, issue_context: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractGbaMagic",
    output_type=dict[str, Any],
    client='GbaMagicClient',
    prompt_template="You are a Golden Sun / Golden Sun: The Lost Age visual analyst.\n    Identify the Djinn and Psynergy visible in the source frame.\n\n    Return:\n      - game (GoldenSun / GoldenSunTheLostAge)\n      - room_id (best-effort guess based on visual context)\n      - djinn_name (visible Djinn, or null)\n      - psynergy_name (the spell name, if visible)\n      - element (Venus / Mars / Jupiter / Mercury / Neutral)\n      - color_hex (particle/element color in #RRGGBB)\n      - sprite_description (e.g. '8-direction projectile, orange trail')\n\n    Cite visual evidence only; never invent Djinn names not visible.",
)
def ExtractGbaMagic(frame: Any = None) -> Any:
    return None

@structured_extractor(
    name="MapToAnamParticle",
    output_type=dict[str, Any],
    client='AnamMapClient',
    prompt_template="You are the Tuatha Dé ANAM particle mapper. Take the source artifact\n    and map it to the canonical ANAM turquoise/blue particle palette.\n\n    {{ source_payload }}  (source: {{ source }}, bias: {{ bias_mode }})\n\n    Return:\n      - anam_id (deterministic: '<source>:<source_id>:<lowercase-celtic-deity>')\n      - source, source_id\n      - celtic_deity (best Tuatha Dé counterpart from CelticDeity enum)\n      - anam_color_hex (within the ANAM turquoise/blue family, #RRGGBB)\n      - anam_motion (canonical ANAM motion primitive)\n      - description_en (English description)\n      - description_ga (Irish translation, or null if not feasible)\n      - bias_mode (passthrough)",
)
def MapToAnamParticle(source: Any = None, source_payload: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractCrossLinguisticAnamDescription",
    output_type=dict[str, Any],
    client='AnamMapClient',
    prompt_template='Translate this ANAM particle description into {{ target_lang }}.\n    Preserve the mythological / physical specificity.\n\n    {{ anam_en }}\n\n    Return ONLY the translated text, no commentary.',
)
def ExtractCrossLinguisticAnamDescription(anam_en: Any = None, target_lang: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractXmenScene",
    output_type=dict[str, Any],
    client='XmenSceneClient',
    prompt_template='You are a precise visual animation analyst for X-Men: Evolution\n    (Marvel Animation, 2000-2003, 52 episodes).\n\n    {{ XMEN_ROSTER }}\n\n    Extract a typed XmenScene from this frame. Identify:\n\n    1. CHARACTER: name the character visible. If multiple\n       characters are visible, choose the character whose\n       power is being demonstrated (the VFX carrier).\n\n    2. ABILITY: list every mutant ability visible in the\n       frame. For each, cite the canonical ability name +\n       the mutation class (Alpha / Beta / Omega) + the\n       visual effect + the dominant colour + the particle\n       motion (RadialBurst / DirectedJet / AmbientAura /\n       Transformation / Absorption).\n\n    3. SCENE METADATA: the episode (S01E05), the timestamp\n       (mm:ss), the visual composition, the palette, the\n       VFX vocabulary, the narrative beat.\n\n    4. EVIDENCE: every claim MUST be visible in the frame.\n       NEVER invent powers or abilities not visually\n       demonstrated.\n\n    LANGUAGE: English only. The character names + ability\n    names are canonical; do not translate.\n\n    Return an XmenScene matching the schema.',
)
def ExtractXmenScene(image: Any = None) -> Any:
    return None

@structured_extractor(
    name="ReissueBadge",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Math badge re-issuance backfill for the\n    2026-08-27 KCG rename. The legacy badge was minted under the\n    `kcg-` prefix; the new badge must be re-issued under the\n    `cianfhoghlaim-` prefix WITHOUT changing the `evidence_hash`.\n\n    Legacy badge_id: {{ badge_id }}\n    New prefix:      {{ new_prefix }}\n\n    Apply the 4-STEP REWRITE:\n\n    1. STRIP: drop the legacy `kcg-mathematics-` prefix from the\n       legacy badge_id, keeping the `<item_id>-<grade>` tail\n       (e.g., `kcg-mathematics-LC-MATHS-LO-2.4-0.85` → tail\n       `LC-MATHS-LO-2.4-0.85`).\n\n    2. PREFIX: prepend the new canonical prefix to the tail\n       (e.g., new badge_id = `cianfhoghlaim-<tail>`).\n\n    3. PRESERVE: the evidence_hash from the legacy record must\n       carry over VERBATIM. The Merkle anchor binds the hash,\n       not the human-readable ID; re-issuing under a new prefix\n       does NOT create a new Merkle leaf.\n\n    4. ANNOTATE: stamp `reissued_at` (ISO-8601 UTC) +\n       `reissue_change_id` (`2026-08-27-tuatha-let-ta-id-rotation-v1`)\n       + `hash_preserved=true`.\n\n    LANGUAGE: English only (no bilingual output — the badge_id is\n    a machine-readable identifier; the bilingual metadata lives\n    in the `competency_text` field of the full SkillTreeBadge\n    row, which this backfill does not touch).\n\n    Return a Badge matching the schema.',
)
def ReissueBadge(badge_id: Any = None) -> Any:
    return None

@structured_extractor(
    name="Equivgen",
    output_type=dict[str, Any],
    client='hackathon_agent',
    prompt_template='You are the canonical Cross-Jurisdiction Equivalency Generator.\n\n    Subject: {{ subject }} at level {{ level }}.\n    Jurisdictions to compare: {{ jurisdictions }}.\n\n    Syllabus corpus (per jurisdiction):\n    {{ syllabus_corpus }}\n\n    For each jurisdiction, list the 5-15 closest Learning Outcomes.\n    Identify the cross-jurisdiction mapping.\n\n    Apply the 3-STEP COMPARISON:\n\n    1. ALIGN: for each LC NCCA LO, find the closest AQA + SQA +\n       WJEC + CCEA + IoM LO.\n\n    2. CLASSIFY: depth_estimate + assessment_style per row.\n\n    3. FLAG GAPS: topics covered in < 3 of 6 jurisdictions are\n       gaps (list them in `gaps`).\n\n    LANGUAGE: English only (unless subject="gaeilge", then emit\n    bilingual EN + GA notes_ga).\n\n    Return an EquivalencyTable matching the schema.',
)
def Equivgen(subject: Any = None, jurisdictions: Any = None, level: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractSyllabusApparatus",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template="You are an expert British Isles curriculum & scientific apparatus designer for the TUATHA educational MMO.\n    Extract a structured 3D interactive experiment specification strictly grounded in the official syllabus excerpt below.\n\n    Rules:\n    1. Preserve the exact provenance_sha256, source_pdf, and page_number on every extracted unit, apparatus, and recipe.\n    2. Provide bilingual titles & instructions in English and the jurisdiction's native Celtic vernacular (e.g. Gaeilge for IE, Cymraeg for WL, Gaidhlig for SC).\n    3. Use renderer-agnostic asset keys like `chem.burette_50ml`, `chem.conical_flask_250ml`, `chem.pipette_25ml`, `chem.clamp_stand`, `chem.white_tile`.\n    4. Never fabricate syllabus facts outside the excerpt.\n\n    Subject: {{ subject_slug }}\n    Jurisdiction: {{ jurisdiction }}\n    Source PDF: {{ source_pdf }} (page {{ page_number }})\n    Provenance SHA-256: {{ provenance_sha256 }}\n\n    Official Syllabus Excerpt:\n    ---\n    {{ syllabus_excerpt }}\n    ---",
)
def ExtractSyllabusApparatus(syllabus_excerpt: Any = None, subject_slug: Any = None, jurisdiction: Any = None, source_pdf: Any = None, page_number: Any = None, provenance_sha256: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractGeminiDeepResearchReport",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    Extract a structured representation of a Gemini Deep Research report.\n\n    Source type: markdown (long-form Deep Research output)\n\n    Extract:\n    - query: the original research query\n    - synthesized_report: the final long-form markdown answer\n    - interactions: ordered list of per-step agent actions\n      (action, target URL or selector, rationale)\n    - citations: per-claim source URLs with optional title and the claim\n    - key_findings: list of short bullet takeaways\n    - created_at: ISO 8601 timestamp of the report\n\n    Return a `GeminiDeepResearchReport` matching the schema. Use the\n    Pydantic v2 ClientRegistry fallback chain (Unsloth → LiteLLM → Gemini).\n\n    \n\n    {{ text }}',
)
def ExtractGeminiDeepResearchReport(text: Any = None) -> Any:
    return None

@structured_extractor(
    name="MarkGrade",
    output_type=dict[str, Any],
    client='hackathon_agent',
    prompt_template='You are the canonical Marking Grader for the {{ level }} {{ lo_code }}\n    formative item (NCCA Leaving Certificate / Junior Cycle / Foundation).\n\n    Student response:\n    {{ student_response }}\n\n    Marking scheme (NCCA {{ level }} {{ lo_code }}):\n    {{ marking_scheme }}\n\n    Rubric bands (HL1-HL8 + OL1-OL8 + FL1-FL3):\n    {{ rubric_bands }}\n\n    LANGUAGE: {{ language }} — emit feedback in English if "en", Irish if "ga".\n    For gaeilge, preserve Irish diacritics (síneadh fada).\n\n    Apply the rubric in 4 STEPS:\n\n    1. CITE: identify which marking criteria are met by the response\n       (cite source PDF + page from the marking_scheme).\n\n    2. BAND: assign each criterion a mark from 0 to marks_available\n       based on the band descriptors.\n\n    3. SUMMARISE: total marks + band code + per-criterion breakdown.\n\n    4. FEEDBACK: write personalised feedback that\n       - names what the student did well (cite criterion)\n       - names what they missed (cite criterion)\n       - gives 1-2 next steps\n\n    CONFIDENCE GATE: if any criterion\'s evidence is ambiguous, set\n    flagged_for_review=true and confidence < 0.7.\n\n    RULES:\n    - Do NOT invent evidence. Every per_criterion.evidence_source_pdfs\n      entry MUST come from marking_scheme.\n    - Do NOT exceed max_marks. Total marks <= sum of marks_available.\n    - Use the canonical NCCA grade band code (HL1-HL8 for Higher Level,\n      OL1-OL8 for Ordinary Level, FL1-FL3 for Foundation Level).\n\n    Return a GradingResult matching the schema.',
)
def MarkGrade(student_response: Any = None, marking_scheme: Any = None, rubric_bands: Any = None, level: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractComicDescriptor",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template="You are the canonical Pydantic v2 extractor for comic panels.\n    Given the panel image (base64) and caption text:\n    {{ caption_text }}\n    from source URL {{ source_url }} page {{ source_page }} with rung-1\n    sha256 {{ rung1_sha256 }} and rung-2 excerpt:\n    {{ rung2_excerpt }}\n    return a MediaDescriptor with work, medium='comic', language, source_url,\n    source_page, provenance_sha256, provenance_page, rung3_excerpt,\n    power_event, visual_grammar, palette, vfx_vocabulary,\n    narrative_beat, transferability, shippable=false.",
)
def ExtractComicDescriptor(image_b64: Any = None, caption_text: Any = None, source_url: Any = None, source_page: Any = None, rung1_sha256: Any = None, rung2_excerpt: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractProseDescriptor",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template="You are the canonical Pydantic v2 extractor for prose passages.\n    Given the text:\n    {{ text }}\n    from source URL {{ source_url }} paragraph {{ source_paragraph }} with rung-1\n    sha256 {{ rung1_sha256 }} and rung-2 excerpt:\n    {{ rung2_excerpt }}\n    return a MediaDescriptor with work, medium='prose', language, source_url,\n    source_paragraph (as source_page), provenance_sha256, provenance_page,\n    rung3_excerpt, power_event, visual_grammar, palette, vfx_vocabulary,\n    narrative_beat, transferability, shippable=false.",
)
def ExtractProseDescriptor(text: Any = None, source_url: Any = None, source_paragraph: Any = None, rung1_sha256: Any = None, rung2_excerpt: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractAnimationDescriptor",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template="You are the canonical Pydantic v2 extractor for animation frames.\n    Given the frame image (base64) with audio (base64, optional) and subtitle:\n    {{ subtitle }}\n    from source URL {{ source_url }} frame {{ source_frame }} with rung-1\n    sha256 {{ rung1_sha256 }} and rung-2 excerpt:\n    {{ rung2_excerpt }}\n    return a MediaDescriptor with work, medium='animation', language,\n    source_url, source_frame (as source_page), provenance_sha256,\n    provenance_page, rung3_excerpt, power_event, visual_grammar, palette,\n    vfx_vocabulary, narrative_beat, transferability, shippable=false.",
)
def ExtractAnimationDescriptor(image_b64: Any = None, audio_b64: Any = None, subtitle: Any = None, source_url: Any = None, source_frame: Any = None, rung1_sha256: Any = None, rung2_excerpt: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractGameplayDescriptor",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template="You are the canonical Pydantic v2 extractor for gameplay screenshots.\n    Given the frame image (base64) and session log:\n    {{ session_log }}\n    from source URL {{ source_url }} timestamp {{ source_timestamp }} with\n    rung-1 sha256 {{ rung1_sha256 }} and rung-2 excerpt:\n    {{ rung2_excerpt }}\n    return a MediaDescriptor with work, medium='gameplay', language,\n    source_url, source_page (epoch ms from timestamp), provenance_sha256,\n    provenance_page, rung3_excerpt, power_event, visual_grammar, palette,\n    vfx_vocabulary, narrative_beat, transferability, shippable=false.",
)
def ExtractGameplayDescriptor(image_b64: Any = None, session_log: Any = None, source_url: Any = None, source_timestamp: Any = None, rung1_sha256: Any = None, rung2_excerpt: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractOfficialDocumentDescriptor",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template="You are the canonical Pydantic v2 extractor for official documents.\n    Given the PDF pages:\n    {{ pdf_pages }}\n    with metadata:\n    {{ metadata }}\n    from source URL {{ source_url }} fetched at {{ source_timestamp }} with\n    rung-1 sha256 {{ rung1_sha256 }} and rung-2 excerpt:\n    {{ rung2_excerpt }}\n    return a MediaDescriptor with work, medium='official', language,\n    source_url, source_page, provenance_sha256, provenance_page,\n    rung3_excerpt, power_event, visual_grammar, palette, vfx_vocabulary,\n    narrative_beat, transferability, shippable=false.",
)
def ExtractOfficialDocumentDescriptor(pdf_pages: Any = None, metadata: Any = None, source_url: Any = None, source_timestamp: Any = None, rung1_sha256: Any = None, rung2_excerpt: Any = None) -> Any:
    return None

@structured_extractor(
    name="ExtractXmenDescriptor",
    output_type=dict[str, Any],
    client='molmo2_8b',
    prompt_template='You are the canonical Pydantic v2 extractor for X-Men: Evolution\n    (2000-2003, Marvel Animation) scene frames (Class F).\n\n    The full X-Men: Evolution character roster (30+ characters\n    across X-Men + Brotherhood + XFactor + Independents) is\n    embedded in the ExtractXmenScene prompt in\n    tuatha/structured/anam_xmen.py::XMEN_ROSTER.\n\n    Given the frame image (base64) from source URL {{ source_url }}\n    frame {{ source_frame }} (episode {{ episode }} @ {{ timestamp }})\n    with rung-1 sha256 {{ rung1_sha256 }} and rung-2 excerpt:\n    {{ rung2_excerpt }}\n\n    return an XmenDescriptor with character, character_team,\n    ability_name, power_class, plus the 7-axis MediaDescriptor\n    fields (power_event, visual_grammar, palette, vfx_vocabulary,\n    narrative_beat, transferability) and shippable=false.\n\n    LANGUAGE: English only.\n\n    Cite visual evidence only — NEVER invent powers or abilities\n    not visually demonstrated in the frame.',
)
def ExtractXmenDescriptor(image_b64: Any = None, source_url: Any = None, source_frame: Any = None, episode: Any = None, timestamp: Any = None, rung1_sha256: Any = None, rung2_excerpt: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateAccountingSyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Accounting syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-ACCT-LO-<strand>.<index>\n    Junior Cycle: JC-ACCT-LO-<strand>.<index>\n\n    Return a AccountingSyllabusTopic matching the schema.',
)
def GenerateAccountingSyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateAccountingPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Accounting past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-ACCT-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a AccountingPastPaper matching the schema.',
)
def GenerateAccountingPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateAccountingMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Accounting marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a AccountingMarkingScheme matching the schema.',
)
def GenerateAccountingMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateAccountingFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } Accounting syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a AccountingFormativeItem matching the schema.',
)
def GenerateAccountingFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreAccountingFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Accounting response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a AccountingFormativeResponse matching the schema.',
)
def ScoreAccountingFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateAppMSyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Applied Mathematics syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-APPM-LO-<strand>.<index>\n    Junior Cycle: JC-APPM-LO-<strand>.<index>\n\n    Return a AppMSyllabusTopic matching the schema.',
)
def GenerateAppMSyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateAppMPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Applied Mathematics past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-APPM-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a AppMPastPaper matching the schema.',
)
def GenerateAppMPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateAppMMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Applied Mathematics marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a AppMMarkingScheme matching the schema.',
)
def GenerateAppMMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateAppMFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } Applied Mathematics syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a AppMFormativeItem matching the schema.',
)
def GenerateAppMFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreAppMFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Applied Mathematics response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a AppMFormativeResponse matching the schema.',
)
def ScoreAppMFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateBiologySyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Biology syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-BIOL-LO-<strand>.<index>\n    Junior Cycle: JC-BIOL-LO-<strand>.<index>\n\n    Return a BiologySyllabusTopic matching the schema.',
)
def GenerateBiologySyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateBiologyPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Biology past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-BIOL-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a BiologyPastPaper matching the schema.',
)
def GenerateBiologyPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateBiologyMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Biology marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a BiologyMarkingScheme matching the schema.',
)
def GenerateBiologyMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateBiologyFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } Biology syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a BiologyFormativeItem matching the schema.',
)
def GenerateBiologyFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreBiologyFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Biology response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a BiologyFormativeResponse matching the schema.',
)
def ScoreBiologyFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateBusinessSyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Business syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-BUS-LO-<strand>.<index>\n    Junior Cycle: JC-BUS-LO-<strand>.<index>\n\n    Return a BusinessSyllabusTopic matching the schema.',
)
def GenerateBusinessSyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateBusinessPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Business past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-BUS-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a BusinessPastPaper matching the schema.',
)
def GenerateBusinessPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateBusinessMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Business marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a BusinessMarkingScheme matching the schema.',
)
def GenerateBusinessMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateBusinessFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } Business syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a BusinessFormativeItem matching the schema.',
)
def GenerateBusinessFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreBusinessFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Business response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a BusinessFormativeResponse matching the schema.',
)
def ScoreBusinessFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateChemistrySyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Chemistry syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-CHEM-LO-<strand>.<index>\n    Junior Cycle: JC-CHEM-LO-<strand>.<index>\n\n    Return a ChemistrySyllabusTopic matching the schema.',
)
def GenerateChemistrySyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateChemistryPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Chemistry past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-CHEM-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a ChemistryPastPaper matching the schema.',
)
def GenerateChemistryPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateChemistryMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Chemistry marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a ChemistryMarkingScheme matching the schema.',
)
def GenerateChemistryMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateChemistryFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } Chemistry syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a ChemistryFormativeItem matching the schema.',
)
def GenerateChemistryFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreChemistryFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Chemistry response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a ChemistryFormativeResponse matching the schema.',
)
def ScoreChemistryFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateComputerScienceSyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Computer Science syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-COMP-LO-<strand>.<index>\n    Junior Cycle: JC-COMP-LO-<strand>.<index>\n\n    Return a ComputerScienceSyllabusTopic matching the schema.',
)
def GenerateComputerScienceSyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateComputerSciencePastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Computer Science past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-COMP-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a ComputerSciencePastPaper matching the schema.',
)
def GenerateComputerSciencePastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateComputerScienceMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Computer Science marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a ComputerScienceMarkingScheme matching the schema.',
)
def GenerateComputerScienceMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateComputerScienceFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } Computer Science syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a ComputerScienceFormativeItem matching the schema.',
)
def GenerateComputerScienceFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreComputerScienceFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Computer Science response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a ComputerScienceFormativeResponse matching the schema.',
)
def ScoreComputerScienceFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateEnglishSyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical English syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-ENGL-LO-<strand>.<index>\n    Junior Cycle: JC-ENGL-LO-<strand>.<index>\n\n    Return a EnglishSyllabusTopic matching the schema.',
)
def GenerateEnglishSyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateEnglishPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical English past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-ENGL-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a EnglishPastPaper matching the schema.',
)
def GenerateEnglishPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateEnglishMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical English marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a EnglishMarkingScheme matching the schema.',
)
def GenerateEnglishMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateEnglishFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } English syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a EnglishFormativeItem matching the schema.',
)
def GenerateEnglishFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreEnglishFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical English response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a EnglishFormativeResponse matching the schema.',
)
def ScoreEnglishFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateFrenchSyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical French syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-FR-LO-<strand>.<index>\n    Junior Cycle: JC-FR-LO-<strand>.<index>\n\n    Return a FrenchSyllabusTopic matching the schema.',
)
def GenerateFrenchSyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateFrenchPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical French past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-FR-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a FrenchPastPaper matching the schema.',
)
def GenerateFrenchPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateFrenchMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical French marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a FrenchMarkingScheme matching the schema.',
)
def GenerateFrenchMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateFrenchFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } French syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a FrenchFormativeItem matching the schema.',
)
def GenerateFrenchFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreFrenchFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical French response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a FrenchFormativeResponse matching the schema.',
)
def ScoreFrenchFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateGaeilgeSyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Gaeilge syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: {{ language }} — emit feedback in English if "en", Irish if "ga". For gaeilge/irish subjects, preserve Irish diacritics (síneadh fada).\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-GA-LO-<strand>.<index>\n    Junior Cycle: JC-GA-LO-<strand>.<index>\n\n    Return a GaeilgeSyllabusTopic matching the schema.',
)
def GenerateGaeilgeSyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateGaeilgePastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Gaeilge past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-GA-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a GaeilgePastPaper matching the schema.',
)
def GenerateGaeilgePastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateGaeilgeMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Gaeilge marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a GaeilgeMarkingScheme matching the schema.',
)
def GenerateGaeilgeMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateGaeilgeFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } Gaeilge syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: {{ language }} — emit feedback in English if "en", Irish if "ga". For gaeilge/irish subjects, preserve Irish diacritics (síneadh fada).\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a GaeilgeFormativeItem matching the schema.',
)
def GenerateGaeilgeFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreGaeilgeFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Gaeilge response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a GaeilgeFormativeResponse matching the schema.',
)
def ScoreGaeilgeFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateGeographySyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Geography syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-GEOG-LO-<strand>.<index>\n    Junior Cycle: JC-GEOG-LO-<strand>.<index>\n\n    Return a GeographySyllabusTopic matching the schema.',
)
def GenerateGeographySyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateGeographyPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Geography past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-GEOG-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a GeographyPastPaper matching the schema.',
)
def GenerateGeographyPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateGeographyMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Geography marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a GeographyMarkingScheme matching the schema.',
)
def GenerateGeographyMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateGeographyFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } Geography syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a GeographyFormativeItem matching the schema.',
)
def GenerateGeographyFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreGeographyFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Geography response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a GeographyFormativeResponse matching the schema.',
)
def ScoreGeographyFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateHistorySyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical History syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-HIST-LO-<strand>.<index>\n    Junior Cycle: JC-HIST-LO-<strand>.<index>\n\n    Return a HistorySyllabusTopic matching the schema.',
)
def GenerateHistorySyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateHistoryPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical History past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-HIST-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a HistoryPastPaper matching the schema.',
)
def GenerateHistoryPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateHistoryMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical History marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a HistoryMarkingScheme matching the schema.',
)
def GenerateHistoryMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateHistoryFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } History syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a HistoryFormativeItem matching the schema.',
)
def GenerateHistoryFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreHistoryFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical History response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a HistoryFormativeResponse matching the schema.',
)
def ScoreHistoryFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateIrishSyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Irish syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: {{ language }} — emit feedback in English if "en", Irish if "ga". For gaeilge/irish subjects, preserve Irish diacritics (síneadh fada).\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-IR-LO-<strand>.<index>\n    Junior Cycle: JC-IR-LO-<strand>.<index>\n\n    Return a IrishSyllabusTopic matching the schema.',
)
def GenerateIrishSyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateIrishPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Irish past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-IR-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a IrishPastPaper matching the schema.',
)
def GenerateIrishPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateIrishMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Irish marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a IrishMarkingScheme matching the schema.',
)
def GenerateIrishMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateIrishFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } Irish syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: {{ language }} — emit feedback in English if "en", Irish if "ga". For gaeilge/irish subjects, preserve Irish diacritics (síneadh fada).\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a IrishFormativeItem matching the schema.',
)
def GenerateIrishFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreIrishFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Irish response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a IrishFormativeResponse matching the schema.',
)
def ScoreIrishFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateMathsSyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Mathematics syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: {{ lo_code }}\n    Level: {{ level }}\n    LANGUAGE: English only (the title_ga / description_ga fields are\n    populated when language="ga" AND subject="gaeilge"; for\n    mathematics, English-only).\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    {{ pdf_pages }}\n\n    NCCA LO NUMBERING: LC-MATHS-LO-<strand>.<index>\n      (e.g., LC-MATHS-LO-2.4 = Complex Numbers — solve quadratic equations)\n    Junior Cycle: JC-MATHS-LO-<strand>.<index>\n\n    Return a MathsSyllabusTopic matching the schema.',
)
def GenerateMathsSyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateMathsPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Mathematics past paper extractor.\n\n    Year: {{ year }}, Level: {{ level }}, Paper: {{ paper }}.\n\n    PDF pages:\n    {{ pdf_pages }}\n\n    For each question, tag with: topic (e.g., "quadratic equations",\n    "complex numbers") + NCCA LO code (LC-MATHS-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a MathsPastPaper matching the schema.',
)
def GenerateMathsPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateMathsMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Mathematics marking scheme generator.\n\n    Target Learning Outcome: {{ lo_code }}\n    Level: {{ level }}, Year: {{ year }}.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    {{ pdf_pages }}\n\n    Per-criterion breakdown:\n    - criterion_id (e.g., "criterion-1.2.3")\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a MathsMarkingScheme matching the schema.',
)
def GenerateMathsMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GenerateMathsFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    {{ level }} Mathematics syllabus.\n\n    Target Learning Outcome: {{ lo_code }} — "{{ topic }}"\n    Difficulty: {{ difficulty }}/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    {{ marking_scheme }}\n\n    Prior items (avoid duplicating):\n    {{ prior_items }}\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    {{ pdf_pages }}\n\n    LANGUAGE: {{ language }} — English only for mathematics.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a MathsFormativeItem matching the schema.',
)
def GenerateMathsFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScoreMathsFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Mathematics response scorer.\n\n    item_id: {{ item_id }}\n    student_response: {{ student_response }}\n    format: {{ response_format }}\n    time_taken: {{ time_taken_seconds }}s\n    hints_used: {{ hints_used }}\n\n    Rubric:\n    {{ rubric_text }}\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a MathsFormativeResponse matching the schema.',
)
def ScoreMathsFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None

@structured_extractor(
    name="GeneratePhysicsSyllabus",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Physics syllabus topic generator for the\n    NCCA Leaving Certificate + Junior Cycle.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    PDF pages (cite source_pdf + source_page in your evidence):\n    { pdf_pages }\n\n    NCCA LO NUMBERING: LC-PHYS-LO-<strand>.<index>\n    Junior Cycle: JC-PHYS-LO-<strand>.<index>\n\n    Return a PhysicsSyllabusTopic matching the schema.',
)
def GeneratePhysicsSyllabus(lo_code: Any = None, level: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GeneratePhysicsPastPaper",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Physics past paper extractor.\n\n    Year: { year }, Level: { level }, Paper: { paper }.\n\n    PDF pages:\n    { pdf_pages }\n\n    For each question, tag with: topic + NCCA LO code\n    (LC-PHYS-LO-<strand>.<index>).\n\n    LANGUAGE: English only.\n\n    Return a PhysicsPastPaper matching the schema.',
)
def GeneratePhysicsPastPaper(year: Any = None, level: Any = None, paper: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GeneratePhysicsMarkingScheme",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Physics marking scheme generator.\n\n    Target Learning Outcome: { lo_code }\n    Level: { level }, Year: { year }.\n\n    PDF pages (cite source_pdf + source_page for each criterion):\n    { pdf_pages }\n\n    Per-criterion breakdown:\n    - criterion_id\n    - marks (float)\n    - band_description (what earns full / partial / zero marks)\n    - evidence_pdfs (source_pdf + source_page citations)\n\n    LANGUAGE: English only.\n\n    Return a PhysicsMarkingScheme matching the schema.',
)
def GeneratePhysicsMarkingScheme(lo_code: Any = None, level: Any = None, year: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="GeneratePhysicsFormativeItem",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical formative item generator for the NCCA\n    { level } Physics syllabus.\n\n    Target Learning Outcome: { lo_code } — "{ topic }"\n    Difficulty: { difficulty }/5\n      1 = recall (definitions, formulas)\n      2 = 1-step application\n      3 = 2-3 step analysis\n      4 = multi-step synthesis\n      5 = evaluation / proof / extended response\n\n    Available marking scheme (cite this):\n    { marking_scheme }\n\n    Prior items (avoid duplicating):\n    { prior_items }\n\n    PDF pages (cite source_pdf + source_page in your evidence_pdfs):\n    { pdf_pages }\n\n    LANGUAGE: English only. The title_ga / description_ga fields are populated when language="ga" AND subject="gaeilge" (or irish); for {{ subject }}, English-only.\n\n    Generate the item in 4 PARTS:\n    1. PROMPT: a single self-contained question that can be\n       answered in 10-15 minutes.\n    2. EXPECTED ANSWER: a worked solution + the answer\'s\n       mark-bearing steps.\n    3. MARKING SCHEME: mirror the marking_scheme above; per-criterion\n       marks; cite source PDF + page.\n    4. EVIDENCE: every part MUST cite source_pdf + source_page\n       from the PDF pages.\n\n    Return a PhysicsFormativeItem matching the schema.',
)
def GeneratePhysicsFormativeItem(lo_code: Any = None, difficulty: Any = None, level: Any = None, topic: Any = None, marking_scheme: Any = None, prior_items: Any = None, language: Any = None, pdf_pages: Any = None) -> Any:
    return None

@structured_extractor(
    name="ScorePhysicsFormativeResponse",
    output_type=dict[str, Any],
    client='subject_agent',
    prompt_template='You are the canonical Physics response scorer.\n\n    item_id: { item_id }\n    student_response: { student_response }\n    format: { response_format }\n    time_taken: { time_taken_seconds }s\n    hints_used: { hints_used }\n\n    Rubric:\n    { rubric_text }\n\n    Apply the 4-STEP scoring:\n    1. CITE: identify which marking criteria are met.\n    2. BAND: assign marks per criterion.\n    3. SUMMARISE: total marks + feedback.\n    4. FLAG: set flagged_for_review=true if confidence < 0.7.\n\n    LANGUAGE: English only.\n\n    Return a PhysicsFormativeResponse matching the schema.',
)
def ScorePhysicsFormativeResponse(item_id: Any = None, student_response: Any = None, response_format: Any = None, time_taken_seconds: Any = None, hints_used: Any = None, rubric_text: Any = None) -> Any:
    return None
