"""Transpiled `@structured_extractor` definitions for domain `processing`."""
from __future__ import annotations

from typing import Any

from cianfhoghlaim.structured_output import structured_extractor
from schemas_src import types as st

@structured_extractor(
    name="ExtractEntities",
    output_type=dict[str, Any],
    client='BIEPV3Extract',
    prompt_template='{{ _.role("user") }}\n    You are a Cognee knowledge-graph entity and relationship extractor for the Cianfhoghlaim educational lakehouse.\n    Extract all salient academic, historical, scientific, literary, or conceptual entities and directed relationships from the briefing below for subject `{{ subject }}` (language: `{{ language }}`).\n\n    Briefing headline: {{ briefing_headline }}\n    Briefing sections:\n    {{ briefing_sections }}\n\n    Rules:\n    - Ground every entity and relationship strictly in the provided headline and sections.\n    - Preserve exact Irish/Celtic orthography and diacritics (`áéíóú`, `àèìòù`, `âêîôûŵŷ`).',
)
def ExtractEntities(briefing_headline: Any = None, briefing_sections: Any = None, subject: Any = None, language: Any = None) -> Any:
    """Extractor `ExtractEntities` (source: `processing/_shared/entity_graph.py`, schema: `CogneeEntityGraph`)."""
    return None

@structured_extractor(
    name="ExtractVideoKnowledgeTriple",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are a multimodal educational knowledge-graph extractor.\n    Fuse the WhisperX-aligned audio `transcript` and per-frame `frame_captions` for video `{{ video_id }}` into atomic, high-precision `KnowledgeTriple` records (`Concept`, `Definition`, `Example`, `Formula`, `VisualSequence`), recording `source_frame_idx` and/or `source_segment_idx` provenance.\n\n    Transcript:\n    {{ transcript }}\n\n    Frame captions:\n    {{ frame_captions }}',
)
def ExtractVideoKnowledgeTriple(video_id: Any = None, transcript: Any = None, frame_captions: Any = None) -> Any:
    """Extractor `ExtractVideoKnowledgeTriple` (source: `processing/_shared/video_kg.py`, schema: `KnowledgeTriple[]`)."""
    return None

@structured_extractor(
    name="ExtractConceptChain",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    Order the extracted `KnowledgeTriple` records for video `{{ video_id }}` into a pedagogical `ConceptChain` progressing from foundational definitions to advanced applications, identifying assumed `prerequisites` and `target_audience`.\n\n    Triples:\n    {{ triples }}',
)
def ExtractConceptChain(triples: Any = None, video_id: Any = None) -> Any:
    """Extractor `ExtractConceptChain` (source: `processing/_shared/video_kg.py`, schema: `ConceptChain`)."""
    return None

@structured_extractor(
    name="ExtractFrameSequence",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    Synthesize a chronological `VisualSequence` timeline for video `{{ video_id }}` sampled at `{{ fps_sampled }}` FPS across the provided frame descriptors/paths, flagging diagrams, mathematical formulas, source code, and spatial diagram points.\n\n    Frame paths / captions:\n    {{ frame_paths }}',
)
def ExtractFrameSequence(video_id: Any = None, frame_paths: Any = None, fps_sampled: Any = None) -> Any:
    """Extractor `ExtractFrameSequence` (source: `processing/_shared/video_kg.py`, schema: `VisualSequence`)."""
    return None

@structured_extractor(
    name="ExtractCV",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured CV / resume data from a PDF.\n\n    Source type: PDF text from a CV or resume\n\n    Extract:\n    - name: the full name of the candidate\n    - email: primary email address\n    - education: list of education entries (degree, institution, year)\n    - experience: list of work experience entries\n    - publications: list of publications (if present)\n\n    \n\n    The CV is used for portfolio/agent attribution. Preserve the canonical ordering of education + experience entries.\n\n    \n\n    {{ text }}',
)
def ExtractCV(text: Any = None) -> Any:
    """Extractor `ExtractCV` (source: `processing/careers_profiles/cv_extraction.py`, schema: `EducationEntry[]`)."""
    return None

@structured_extractor(
    name="ExtractAward",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured CV / resume data from a PDF.\n\n    Source type: PDF text from a CV or resume\n\n    Extract:\n    - name: the full name of the candidate\n    - email: primary email address\n    - education: list of education entries (degree, institution, year)\n    - experience: list of work experience entries\n    - publications: list of publications (if present)\n\n    \n\n    The CV is used for portfolio/agent attribution. Preserve the canonical ordering of education + experience entries.\n\n    \n\n    {{ text }}',
)
def ExtractAward(text: Any = None) -> Any:
    """Extractor `ExtractAward` (source: `processing/careers_profiles/cv_extraction.py`, schema: `Award[]`)."""
    return None

@structured_extractor(
    name="ExtractPublication",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured CV / resume data from a PDF.\n\n    Source type: PDF text from a CV or resume\n\n    Extract:\n    - name: the full name of the candidate\n    - email: primary email address\n    - education: list of education entries (degree, institution, year)\n    - experience: list of work experience entries\n    - publications: list of publications (if present)\n\n    \n\n    The CV is used for portfolio/agent attribution. Preserve the canonical ordering of education + experience entries.\n\n    \n\n    {{ text }}',
)
def ExtractPublication(text: Any = None) -> Any:
    """Extractor `ExtractPublication` (source: `processing/careers_profiles/cv_extraction.py`, schema: `Publication[]`)."""
    return None

@structured_extractor(
    name="ExtractReference",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured CV / resume data from a PDF.\n\n    Source type: PDF text from a CV or resume\n\n    Extract:\n    - name: the full name of the candidate\n    - email: primary email address\n    - education: list of education entries (degree, institution, year)\n    - experience: list of work experience entries\n    - publications: list of publications (if present)\n\n    \n\n    The CV is used for portfolio/agent attribution. Preserve the canonical ordering of education + experience entries.\n\n    \n\n    {{ text }}',
)
def ExtractReference(text: Any = None) -> Any:
    """Extractor `ExtractReference` (source: `processing/careers_profiles/cv_extraction.py`, schema: `Reference[]`)."""
    return None

@structured_extractor(
    name="ExtractSkills",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured CV / resume data from a PDF.\n\n    Source type: PDF text from a CV or resume\n\n    Extract:\n    - name: the full name of the candidate\n    - email: primary email address\n    - education: list of education entries (degree, institution, year)\n    - experience: list of work experience entries\n    - publications: list of publications (if present)\n\n    \n\n    The CV is used for portfolio/agent attribution. Preserve the canonical ordering of education + experience entries.\n\n    \n\n    {{ text }}',
)
def ExtractSkills(text: Any = None) -> Any:
    """Extractor `ExtractSkills` (source: `processing/careers_profiles/cv_extraction.py`, schema: `SkillCategoryCv[]`)."""
    return None

@structured_extractor(
    name="ExtractExperience",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured CV / resume data from a PDF.\n\n    Source type: PDF text from a CV or resume\n\n    Extract:\n    - name: the full name of the candidate\n    - email: primary email address\n    - education: list of education entries (degree, institution, year)\n    - experience: list of work experience entries\n    - publications: list of publications (if present)\n\n    \n\n    The CV is used for portfolio/agent attribution. Preserve the canonical ordering of education + experience entries.\n\n    \n\n    {{ text }}',
)
def ExtractExperience(text: Any = None) -> Any:
    """Extractor `ExtractExperience` (source: `processing/careers_profiles/cv_extraction.py`, schema: `ProfessionalExperience[]`)."""
    return None

@structured_extractor(
    name="ExtractLinkedInProfile",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractLinkedInProfile(text: Any = None) -> Any:
    """Extractor `ExtractLinkedInProfile` (source: `processing/careers_profiles/linkedin_profile_extraction.py`, schema: `LinkedInProfile`)."""
    return None

@structured_extractor(
    name="ExtractExperienceHighlights",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ profile }}',
)
def ExtractExperienceHighlights(profile: Any = None) -> Any:
    """Extractor `ExtractExperienceHighlights` (source: `processing/careers_profiles/linkedin_profile_extraction.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="ExtractProfileFromCV",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ document }}',
)
def ExtractProfileFromCV(document: Any = None) -> Any:
    """Extractor `ExtractProfileFromCV` (source: `processing/careers_profiles/portfolio_extraction.py`, schema: `HybridProfile`)."""
    return None

@structured_extractor(
    name="ExtractProfileFromGitHubReadme",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    readme: {{ readme }}\nusername: {{ username }}',
)
def ExtractProfileFromGitHubReadme(readme: Any = None, username: Any = None) -> Any:
    """Extractor `ExtractProfileFromGitHubReadme` (source: `processing/careers_profiles/portfolio_extraction.py`, schema: `DeveloperProfile`)."""
    return None

@structured_extractor(
    name="ExtractMusicProfile",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    platformData: {{ platformData }}\nplatform: {{ platform }}',
)
def ExtractMusicProfile(platformData: Any = None, platform: Any = None) -> Any:
    """Extractor `ExtractMusicProfile` (source: `processing/careers_profiles/portfolio_extraction.py`, schema: `MusicProfile`)."""
    return None

@structured_extractor(
    name="ExtractGameProject",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ projectDocs }}',
)
def ExtractGameProject(projectDocs: Any = None) -> Any:
    """Extractor `ExtractGameProject` (source: `processing/careers_profiles/portfolio_extraction.py`, schema: `GameProject`)."""
    return None

@structured_extractor(
    name="MergeProfiles",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ profiles }}',
)
def MergeProfiles(profiles: Any = None) -> Any:
    """Extractor `MergeProfiles` (source: `processing/careers_profiles/portfolio_extraction.py`, schema: `HybridProfile`)."""
    return None

@structured_extractor(
    name="GenerateProfileSummary",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    profile: {{ profile }}\ntenantType: {{ tenantType }}\nmaxLength: {{ maxLength }}',
)
def GenerateProfileSummary(profile: Any = None, tenantType: Any = None, maxLength: Any = None) -> Any:
    """Extractor `GenerateProfileSummary` (source: `processing/careers_profiles/portfolio_extraction.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="ExtractResearchGateProfile",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractResearchGateProfile(text: Any = None) -> Any:
    """Extractor `ExtractResearchGateProfile` (source: `processing/careers_profiles/researchgate_extraction.py`, schema: `ResearchGateProfile`)."""
    return None

@structured_extractor(
    name="ExtractResearchGatePublication",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ publication_text }}',
)
def ExtractResearchGatePublication(publication_text: Any = None) -> Any:
    """Extractor `ExtractResearchGatePublication` (source: `processing/careers_profiles/researchgate_extraction.py`, schema: `ResearchGatePublication`)."""
    return None

@structured_extractor(
    name="ExtractPlacement",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractPlacement(text: Any = None) -> Any:
    """Extractor `ExtractPlacement` (source: `processing/careers_profiles/teaching_extraction.py`, schema: `Placement[]`)."""
    return None

@structured_extractor(
    name="ExtractStudentFeedback",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractStudentFeedback(text: Any = None) -> Any:
    """Extractor `ExtractStudentFeedback` (source: `processing/careers_profiles/teaching_extraction.py`, schema: `StudentFeedback[]`)."""
    return None

@structured_extractor(
    name="ExtractCurriculumDesigned",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractCurriculumDesigned(text: Any = None) -> Any:
    """Extractor `ExtractCurriculumDesigned` (source: `processing/careers_profiles/teaching_extraction.py`, schema: `CurriculumDesigned[]`)."""
    return None

@structured_extractor(
    name="ExtractTeachingQualification",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractTeachingQualification(text: Any = None) -> Any:
    """Extractor `ExtractTeachingQualification` (source: `processing/careers_profiles/teaching_extraction.py`, schema: `TeachingQualification[]`)."""
    return None

@structured_extractor(
    name="ClassifyEmail",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    email_subject: {{ email_subject }}\nemail_body: {{ email_body }}\nsender_domain: {{ sender_domain }}\nrecipient_domain: {{ recipient_domain }}',
)
def ClassifyEmail(email_subject: Any = None, email_body: Any = None, sender_domain: Any = None, recipient_domain: Any = None) -> Any:
    """Extractor `ClassifyEmail` (source: `processing/communications_web/email.py`, schema: `EmailClassificationResult`)."""
    return None

@structured_extractor(
    name="ExtractEmailThread",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    thread_messages: {{ thread_messages }}\nthread_subject: {{ thread_subject }}',
)
def ExtractEmailThread(thread_messages: Any = None, thread_subject: Any = None) -> Any:
    """Extractor `ExtractEmailThread` (source: `processing/communications_web/email.py`, schema: `EmailThread`)."""
    return None

@structured_extractor(
    name="LinkEmailToResearch",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    email_body: {{ email_body }}\ncandidate_pdfs: {{ candidate_pdfs }}',
)
def LinkEmailToResearch(email_body: Any = None, candidate_pdfs: Any = None) -> Any:
    """Extractor `LinkEmailToResearch` (source: `processing/communications_web/email.py`, schema: `ResearchLink[]`)."""
    return None

@structured_extractor(
    name="ClassifyOfficialMedia",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    ig_username: {{ ig_username }}\nig_bio: {{ ig_bio }}\nig_external_url: {{ ig_external_url }}',
)
def ClassifyOfficialMedia(ig_username: Any = None, ig_bio: Any = None, ig_external_url: Any = None) -> Any:
    """Extractor `ClassifyOfficialMedia` (source: `processing/communications_web/official_media.py`, schema: `OfficialMediaCategory`)."""
    return None

@structured_extractor(
    name="SuggestUIComponents",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    \n\n    You are a UI architect for the Cianfhoghlaim educational platform.\n    Given the extracted subjects for a stage and the current Cognee\n    knowledge-graph index summary, suggest 3-7 UI components that would\n    surface this content to learners.\n\n    Stage: {{ stage }}\n\n    Extracted subjects for this stage (one per line):\n    {{ extracted_subjects }}\n\n    Cognee index summary (truncated):\n    {{ cognee_index_summary }}\n\n    For each component, return:\n    - route_slug: a URL path the component should live at\n      (e.g., \'/en/stages/aistear\', \'/ga/ábhair/matamaitic\',\n      \'/en/subjects/chemistry\')\n    - kind: one of the UIComponentKind enum values (e.g.,\n      FLASHCARD_DECK, CONCEPT_MAP, PRACTICE_QUIZ, VIDEO_PLAYLIST,\n      GLOSSARY, TIMELINE, COMPARISON_TABLE, MIND_MAP,\n      INTERACTIVE_DEMO)\n    - title_en: the English title\n    - title_ga: the Irish title (or null if English-only)\n    - keywords: list of keywords the component should match\n      (e.g., [\'Well-being\', \'primary_strand:Number\', \'learning_outcome:LO-2.1\'])\n    - data_source: the LanceDB table or Cognee dataset name that\n      should back this component\n    - priority: 1-5 for build order (1 = highest priority)\n    - rationale_en: 1-2 sentence justification in English\n    - rationale_ga: 1-2 sentence justification in Irish (or null)\n\n    Return ONLY the structured UIComponentSuggestion array. No prose.',
)
def SuggestUIComponents(extracted_subjects: Any = None, cognee_index_summary: Any = None, stage: Any = None) -> Any:
    """Extractor `SuggestUIComponents` (source: `processing/communications_web/ui_components.py`, schema: `UIComponentSuggestion[]`)."""
    return None

@structured_extractor(
    name="AnalyzeArtwork",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ artwork }}',
)
def AnalyzeArtwork(artwork: Any = None) -> Any:
    """Extractor `AnalyzeArtwork` (source: `processing/creative_assets/artwork_analysis.py`, schema: `ArtworkAnalysis`)."""
    return None

@structured_extractor(
    name="QuickAnalyzeArtwork",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ artwork }}',
)
def QuickAnalyzeArtwork(artwork: Any = None) -> Any:
    """Extractor `QuickAnalyzeArtwork` (source: `processing/creative_assets/artwork_analysis.py`, schema: `QuickAnalysis`)."""
    return None

@structured_extractor(
    name="CompareArtworkStyles",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    artwork1: {{ artwork1 }}\nartwork2: {{ artwork2 }}',
)
def CompareArtworkStyles(artwork1: Any = None, artwork2: Any = None) -> Any:
    """Extractor `CompareArtworkStyles` (source: `processing/creative_assets/artwork_analysis.py`, schema: `StyleComparison`)."""
    return None

@structured_extractor(
    name="GenerateArtworkSpec",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    subject: {{ subject }}\nreference_artwork: {{ reference_artwork }}\ntarget_genre: {{ target_genre }}\npreferred_mood: {{ preferred_mood }}',
)
def GenerateArtworkSpec(subject: Any = None, reference_artwork: Any = None, target_genre: Any = None, preferred_mood: Any = None) -> Any:
    """Extractor `GenerateArtworkSpec` (source: `processing/creative_assets/artwork_analysis.py`, schema: `GenerationSpec`)."""
    return None

@structured_extractor(
    name="ExtractColorPalette",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ artwork }}',
)
def ExtractColorPalette(artwork: Any = None) -> Any:
    """Extractor `ExtractColorPalette` (source: `processing/creative_assets/artwork_analysis.py`, schema: `ColorInfo[]`)."""
    return None

@structured_extractor(
    name="GenerateVariationPrompt",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    artwork: {{ artwork }}\nvariation_type: {{ variation_type }}',
)
def GenerateVariationPrompt(artwork: Any = None, variation_type: Any = None) -> Any:
    """Extractor `GenerateVariationPrompt` (source: `processing/creative_assets/artwork_analysis.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="ExtractImageAssetMetadata",
    output_type=dict[str, Any],
    client='BIEPV3Extract',
    prompt_template='{{ _.role("user") }}\n    Extract structured image-asset metadata from the user\'s prompt below.\n\n    Target language hint: {{ language }}\n\n    Return structured metadata with:\n    - subject: canonical subject slug (e.g. "irish_round_tower", "celtic_knotwork", "tuatha_filigree")\n    - style: artistic style (e.g. "oil-painting", "pixel-art", "cel-shaded", "ukiyo-e", "watercolor")\n    - palette: colour palette as `#RRGGBB` hex codes when colours are mentioned\n    - width: canonical width in pixels (1024 for square, 1536 for landscape, 768 for portrait)\n    - height: canonical height in pixels matching the aspect ratio\n    - language: "en" for English, "ga" for Irish/Gaeilge, "both" for bilingual\n    - model_routing_role: one of "default", "fast", "bilingual", "legacy", or "diagrams"\n\n    \n\n    PROMPT: {{ prompt }}',
)
def ExtractImageAssetMetadata(prompt: Any = None, language: Any = None) -> Any:
    """Extractor `ExtractImageAssetMetadata` (source: `processing/creative_assets/image_asset_metadata.py`, schema: `ImageAssetMetadata`)."""
    return None

@structured_extractor(
    name="ExtractStyleMatchVariants",
    output_type=dict[str, Any],
    client='BIEPV3Extract',
    prompt_template='{{ _.role("user") }}\n    Given a reference style description and a target subject to render,\n    generate {{ count }} distinct style-preserving variant prompts.\n\n    Each variant must:\n    - Preserve the reference style\'s key visual elements (colour palette, line work, lighting, era)\n    - Render the target subject with distinct framing, camera angle, or composition\n    - Be self-contained and unambiguous for the downstream image generation model\n\n    \n\n    REFERENCE STYLE: {{ reference_prompt }}\n    TARGET SUBJECT: {{ target_prompt }}',
)
def ExtractStyleMatchVariants(reference_prompt: Any = None, target_prompt: Any = None, count: Any = None) -> Any:
    """Extractor `ExtractStyleMatchVariants` (source: `processing/creative_assets/image_asset_metadata.py`, schema: `StyleMatchVariants`)."""
    return None

@structured_extractor(
    name="ExtractImagePrompt",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    outcome_text: {{ outcome_text }}\nsubject: {{ subject }}\ncycle: {{ cycle }}\npurpose: {{ purpose }}',
)
def ExtractImagePrompt(outcome_text: Any = None, subject: Any = None, cycle: Any = None, purpose: Any = None) -> Any:
    """Extractor `ExtractImagePrompt` (source: `processing/creative_assets/image_generation.py`, schema: `ImagePromptSpec`)."""
    return None

@structured_extractor(
    name="BuildFIBOConfig",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    spec: {{ spec }}\noutcome_id: {{ outcome_id }}\nsyllabus_path: {{ syllabus_path }}',
)
def BuildFIBOConfig(spec: Any = None, outcome_id: Any = None, syllabus_path: Any = None) -> Any:
    """Extractor `BuildFIBOConfig` (source: `processing/creative_assets/image_generation.py`, schema: `FIBOConfig`)."""
    return None

@structured_extractor(
    name="ExtractInstagramPostVisual",
    output_type=dict[str, Any],
    client='MediaIntelPrimary',
    prompt_template='{{ _.role("user") }}\n    You are an objective British Isles public-communications visual analyst.\n    Inspect the ad-filtered Instagram post screenshot from `@{{ account_handle }}`\n    and its optional caption text.\n\n    Tasks:\n    1. Determine `sponsorship_class` so platform ads, paid partnerships, and suggested\n       filler are quarantined from the clean timeline.\n    2. Classify `media_format` (infographic card, parliamentary speech reel, bilingual\n       Gaelic/Welsh card, contrast/attack graphic, event poster, etc.).\n    3. Transcribe all overlay/poster text verbatim into `ocr_overlay_text`, preserving\n       Irish síneadh fada (áéíóú) and Welsh/Scottish Gaelic diacritics.\n    4. Extract `policy_topics`, `mentioned_people`, and `languages_detected`.\n\n    \n\n    screenshot: {{ screenshot }}\n    caption_text: {{ caption_text }}',
)
def ExtractInstagramPostVisual(screenshot: Any = None, account_handle: Any = None, caption_text: Any = None) -> Any:
    """Extractor `ExtractInstagramPostVisual` (source: `processing/creative_assets/instagram_vlm.py`, schema: `InstagramMediaObservation`)."""
    return None

@structured_extractor(
    name="ExtractPlaylistFromScreenshot",
    output_type=dict[str, Any],
    client='MediaIntelPrimary',
    prompt_template='{{ _.role("user") }}\n    Extract every visible song/track row (artist, title, optional album & duration)\n    from this music player screenshot so downstream ISRC & MusicBrainz resolution\n    can migrate it to the sovereign Navidrome + Beets library.\n\n    \n\n    screenshot: {{ screenshot }}',
)
def ExtractPlaylistFromScreenshot(screenshot: Any = None) -> Any:
    """Extractor `ExtractPlaylistFromScreenshot` (source: `processing/creative_assets/music_curation.py`, schema: `MusicScreenshotExtraction`)."""
    return None

@structured_extractor(
    name="ExtractStyleFeatures",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at generating a style transfer specification from a reference prompt.\n\n    Source type: free-form reference prompt text\n\n    Extract:\n    - style_name: the canonical style name (e.g. \'ukiyo-e\', \'watercolor\')\n    - palette: list of hex colour codes for the style\n    - line_work: description of the line work characteristics\n    - era: the era or time period the style evokes\n    - subject_matter: the typical subject matter for this style\n\n    \n\n    The style transfer spec drives a downstream image generation flow. The palette + line_work are the most critical fields.\n\n    \n\n    {{ artwork }}',
)
def ExtractStyleFeatures(artwork: Any = None) -> Any:
    """Extractor `ExtractStyleFeatures` (source: `processing/creative_assets/style_transfer.py`, schema: `StyleFeatures`)."""
    return None

@structured_extractor(
    name="CreateStyleTransferSpec",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at generating a style transfer specification from a reference prompt.\n\n    Source type: free-form reference prompt text\n\n    Extract:\n    - style_name: the canonical style name (e.g. \'ukiyo-e\', \'watercolor\')\n    - palette: list of hex colour codes for the style\n    - line_work: description of the line work characteristics\n    - era: the era or time period the style evokes\n    - subject_matter: the typical subject matter for this style\n\n    \n\n    The style transfer spec drives a downstream image generation flow. The palette + line_work are the most critical fields.\n\n    \n\n    content_prompt: {{ content_prompt }}\nstyle_reference: {{ style_reference }}',
)
def CreateStyleTransferSpec(content_prompt: Any = None, style_reference: Any = None) -> Any:
    """Extractor `CreateStyleTransferSpec` (source: `processing/creative_assets/style_transfer.py`, schema: `StyleTransferSpec`)."""
    return None

@structured_extractor(
    name="BlendStyles",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at generating a style transfer specification from a reference prompt.\n\n    Source type: free-form reference prompt text\n\n    Extract:\n    - style_name: the canonical style name (e.g. \'ukiyo-e\', \'watercolor\')\n    - palette: list of hex colour codes for the style\n    - line_work: description of the line work characteristics\n    - era: the era or time period the style evokes\n    - subject_matter: the typical subject matter for this style\n\n    \n\n    The style transfer spec drives a downstream image generation flow. The palette + line_work are the most critical fields.\n\n    \n\n    style_a: {{ style_a }}\nstyle_b: {{ style_b }}\nblend_ratio: {{ blend_ratio }}\ncontent: {{ content }}',
)
def BlendStyles(style_a: Any = None, style_b: Any = None, blend_ratio: Any = None, content: Any = None) -> Any:
    """Extractor `BlendStyles` (source: `processing/creative_assets/style_transfer.py`, schema: `StyleBlend`)."""
    return None

@structured_extractor(
    name="GenerateSeriesPrompts",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at generating a style transfer specification from a reference prompt.\n\n    Source type: free-form reference prompt text\n\n    Extract:\n    - style_name: the canonical style name (e.g. \'ukiyo-e\', \'watercolor\')\n    - palette: list of hex colour codes for the style\n    - line_work: description of the line work characteristics\n    - era: the era or time period the style evokes\n    - subject_matter: the typical subject matter for this style\n\n    \n\n    The style transfer spec drives a downstream image generation flow. The palette + line_work are the most critical fields.\n\n    \n\n    base_style: {{ base_style }}\ncount: {{ count }}\nvariation_axis: {{ variation_axis }}',
)
def GenerateSeriesPrompts(base_style: Any = None, count: Any = None, variation_axis: Any = None) -> Any:
    """Extractor `GenerateSeriesPrompts` (source: `processing/creative_assets/style_transfer.py`, schema: `string[]`)."""
    return None

@structured_extractor(
    name="AnalyzeForIPAdapter",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at generating a style transfer specification from a reference prompt.\n\n    Source type: free-form reference prompt text\n\n    Extract:\n    - style_name: the canonical style name (e.g. \'ukiyo-e\', \'watercolor\')\n    - palette: list of hex colour codes for the style\n    - line_work: description of the line work characteristics\n    - era: the era or time period the style evokes\n    - subject_matter: the typical subject matter for this style\n\n    \n\n    The style transfer spec drives a downstream image generation flow. The palette + line_work are the most critical fields.\n\n    \n\n    {{ artwork }}',
)
def AnalyzeForIPAdapter(artwork: Any = None) -> Any:
    """Extractor `AnalyzeForIPAdapter` (source: `processing/creative_assets/style_transfer.py`, schema: `StyleEmbedding`)."""
    return None

@structured_extractor(
    name="GenerateAlbumCoverSpec",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at generating a style transfer specification from a reference prompt.\n\n    Source type: free-form reference prompt text\n\n    Extract:\n    - style_name: the canonical style name (e.g. \'ukiyo-e\', \'watercolor\')\n    - palette: list of hex colour codes for the style\n    - line_work: description of the line work characteristics\n    - era: the era or time period the style evokes\n    - subject_matter: the typical subject matter for this style\n\n    \n\n    The style transfer spec drives a downstream image generation flow. The palette + line_work are the most critical fields.\n\n    \n\n    album_title: {{ album_title }}\nartist_name: {{ artist_name }}\ntrack_list: {{ track_list }}\nstyle_reference: {{ style_reference }}\ngenre: {{ genre }}',
)
def GenerateAlbumCoverSpec(album_title: Any = None, artist_name: Any = None, track_list: Any = None, style_reference: Any = None, genre: Any = None) -> Any:
    """Extractor `GenerateAlbumCoverSpec` (source: `processing/creative_assets/style_transfer.py`, schema: `StyleTransferSpec`)."""
    return None

@structured_extractor(
    name="GenerateSingleCoverVariation",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at generating a style transfer specification from a reference prompt.\n\n    Source type: free-form reference prompt text\n\n    Extract:\n    - style_name: the canonical style name (e.g. \'ukiyo-e\', \'watercolor\')\n    - palette: list of hex colour codes for the style\n    - line_work: description of the line work characteristics\n    - era: the era or time period the style evokes\n    - subject_matter: the typical subject matter for this style\n\n    \n\n    The style transfer spec drives a downstream image generation flow. The palette + line_work are the most critical fields.\n\n    \n\n    original_album_cover: {{ original_album_cover }}\nsingle_title: {{ single_title }}',
)
def GenerateSingleCoverVariation(original_album_cover: Any = None, single_title: Any = None) -> Any:
    """Extractor `GenerateSingleCoverVariation` (source: `processing/creative_assets/style_transfer.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="ExtractCanuintPage",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_content: {{ page_content }}\nbarony_id: {{ barony_id }}',
)
def ExtractCanuintPage(page_content: Any = None, barony_id: Any = None) -> Any:
    """Extractor `ExtractCanuintPage` (source: `processing/culture_linguistics/audio_extraction.py`, schema: `CanuintRecording`)."""
    return None

@structured_extractor(
    name="ExtractBaronyRecordings",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_content: {{ page_content }}\nbarony_id: {{ barony_id }}\nbarony_name: {{ barony_name }}',
)
def ExtractBaronyRecordings(page_content: Any = None, barony_id: Any = None, barony_name: Any = None) -> Any:
    """Extractor `ExtractBaronyRecordings` (source: `processing/culture_linguistics/audio_extraction.py`, schema: `CanuintRecording[]`)."""
    return None

@structured_extractor(
    name="AnalyzeDialect",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    transcription: {{ transcription }}\nspeaker: {{ speaker }}\nlocation: {{ location }}',
)
def AnalyzeDialect(transcription: Any = None, speaker: Any = None, location: Any = None) -> Any:
    """Extractor `AnalyzeDialect` (source: `processing/culture_linguistics/audio_extraction.py`, schema: `DialectAnalysis`)."""
    return None

@structured_extractor(
    name="ExtractCultureClaims",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    pdf_path: {{ pdf_path }}\ncontext: {{ context }}',
)
def ExtractCultureClaims(pdf_path: Any = None, context: Any = None) -> Any:
    """Extractor `ExtractCultureClaims` (source: `processing/culture_linguistics/culture_extraction.py`, schema: `CultureHeritageClaim[]`)."""
    return None

@structured_extractor(
    name="ExtractCelticEntities",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractCelticEntities(text: Any = None, language: Any = None) -> Any:
    """Extractor `ExtractCelticEntities` (source: `processing/culture_linguistics/named_entities.py`, schema: `CelticNamedEntity[]`)."""
    return None

@structured_extractor(
    name="ExtractPersonEntities",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractPersonEntities(text: Any = None) -> Any:
    """Extractor `ExtractPersonEntities` (source: `processing/culture_linguistics/named_entities.py`, schema: `PersonEntity[]`)."""
    return None

@structured_extractor(
    name="ExtractPlaceEntities",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractPlaceEntities(text: Any = None) -> Any:
    """Extractor `ExtractPlaceEntities` (source: `processing/culture_linguistics/named_entities.py`, schema: `PlaceEntity[]`)."""
    return None

@structured_extractor(
    name="ExtractSupernaturalEntities",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractSupernaturalEntities(text: Any = None) -> Any:
    """Extractor `ExtractSupernaturalEntities` (source: `processing/culture_linguistics/named_entities.py`, schema: `SupernaturalEntity[]`)."""
    return None

@structured_extractor(
    name="ExtractFestivalEntities",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractFestivalEntities(text: Any = None) -> Any:
    """Extractor `ExtractFestivalEntities` (source: `processing/culture_linguistics/named_entities.py`, schema: `FestivalEntity[]`)."""
    return None

@structured_extractor(
    name="ExtractFormativeEngineeringEpisode",
    output_type=dict[str, Any],
    client='UnslothGemma4',
    prompt_template='You are a zero-egress local engineering pedagogy analyst.\n    Analyze this sanitized software-engineering episode and map it onto\n    PRIMM stages, NCCA Senior Cycle Key Competencies, and the 5-Rung\n    Evidence Ladder. Never include secrets, tokens, emails, or absolute\n    filesystem paths.\n\n    Conversation ID: {{ conversation_id }}\n    Touched Directories: {{ touched_dirs }}\n    Plan Revision Diffs:\n    {{ plan_diffs_sanitized }}\n\n    Verification Summary:\n    {{ verification_summary }}',
)
def ExtractFormativeEngineeringEpisode(conversation_id: Any = None, plan_diffs_sanitized: Any = None, touched_dirs: Any = None, verification_summary: Any = None) -> Any:
    """Extractor `ExtractFormativeEngineeringEpisode` (source: `processing/dev_pedagogy.py`, schema: `FormativeEngineeringEpisode`)."""
    return None

@structured_extractor(
    name="SynthesizeTransferableLearningOutcome",
    output_type=dict[str, Any],
    client='UnslothGemma4',
    prompt_template='Distill ONE concise, transferable engineering learning outcome for future\n    developers and AI agents touching {{ directory_scope }}.\n    Strip any secrets, credentials, personal identifiers, or stedding/ vault paths.\n\n    Observed Issue:\n    {{ pitfall_raw }}\n\n    Fix Summary:\n    {{ fix_diff_summary }}\n\n    Verification Command: {{ verification_command }}',
)
def SynthesizeTransferableLearningOutcome(directory_scope: Any = None, pitfall_raw: Any = None, fix_diff_summary: Any = None, verification_command: Any = None) -> Any:
    """Extractor `SynthesizeTransferableLearningOutcome` (source: `processing/dev_pedagogy.py`, schema: `TransferableLearningOutcome`)."""
    return None

@structured_extractor(
    name="GenerateLanguageQuest",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured game content from a game design document.\n\n    Source type: markdown game design document\n\n    Extract:\n    - game_title: the title of the game\n    - mechanics: list of game mechanics with descriptions\n    - levels: list of levels with difficulty + learning objectives\n    - subject_focus: the canonical subject slug (chemistry, mathematics, etc.)\n    - age_range: the target age range (e.g. \'12-15\')\n\n    \n\n    The game content is used by the Túatha educational MMO. The age_range + subject_focus drive the cohort matching.\n\n    \n\n    learning_outcome: {{ learning_outcome }}\nlanguage: {{ language }}\nzone: {{ zone }}\ndifficulty: {{ difficulty }}',
)
def GenerateLanguageQuest(learning_outcome: Any = None, language: Any = None, zone: Any = None, difficulty: Any = None) -> Any:
    """Extractor `GenerateLanguageQuest` (source: `processing/interactive_learning/game_content.py`, schema: `Quest`)."""
    return None

@structured_extractor(
    name="GenerateMythologyQuest",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured game content from a game design document.\n\n    Source type: markdown game design document\n\n    Extract:\n    - game_title: the title of the game\n    - mechanics: list of game mechanics with descriptions\n    - levels: list of levels with difficulty + learning objectives\n    - subject_focus: the canonical subject slug (chemistry, mathematics, etc.)\n    - age_range: the target age range (e.g. \'12-15\')\n\n    \n\n    The game content is used by the Túatha educational MMO. The age_range + subject_focus drive the cohort matching.\n\n    \n\n    story: {{ story }}\ncharacter: {{ character }}\nlanguage: {{ language }}\ndifficulty: {{ difficulty }}',
)
def GenerateMythologyQuest(story: Any = None, character: Any = None, language: Any = None, difficulty: Any = None) -> Any:
    """Extractor `GenerateMythologyQuest` (source: `processing/interactive_learning/game_content.py`, schema: `Quest`)."""
    return None

@structured_extractor(
    name="GenerateNPC",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured game content from a game design document.\n\n    Source type: markdown game design document\n\n    Extract:\n    - game_title: the title of the game\n    - mechanics: list of game mechanics with descriptions\n    - levels: list of levels with difficulty + learning objectives\n    - subject_focus: the canonical subject slug (chemistry, mathematics, etc.)\n    - age_range: the target age range (e.g. \'12-15\')\n\n    \n\n    The game content is used by the Túatha educational MMO. The age_range + subject_focus drive the cohort matching.\n\n    \n\n    zone: {{ zone }}\nrole: {{ role }}\nlanguage: {{ language }}\nmythological_inspiration: {{ mythological_inspiration }}',
)
def GenerateNPC(zone: Any = None, role: Any = None, language: Any = None, mythological_inspiration: Any = None) -> Any:
    """Extractor `GenerateNPC` (source: `processing/interactive_learning/game_content.py`, schema: `NPC`)."""
    return None

@structured_extractor(
    name="GenerateGameLocation",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured game content from a game design document.\n\n    Source type: markdown game design document\n\n    Extract:\n    - game_title: the title of the game\n    - mechanics: list of game mechanics with descriptions\n    - levels: list of levels with difficulty + learning objectives\n    - subject_focus: the canonical subject slug (chemistry, mathematics, etc.)\n    - age_range: the target age range (e.g. \'12-15\')\n\n    \n\n    The game content is used by the Túatha educational MMO. The age_range + subject_focus drive the cohort matching.\n\n    \n\n    zone: {{ zone }}\nreal_world_basis: {{ real_world_basis }}\nmythology_connection: {{ mythology_connection }}\nlanguage: {{ language }}',
)
def GenerateGameLocation(zone: Any = None, real_world_basis: Any = None, mythology_connection: Any = None, language: Any = None) -> Any:
    """Extractor `GenerateGameLocation` (source: `processing/interactive_learning/game_content.py`, schema: `GameLocation`)."""
    return None

@structured_extractor(
    name="GenerateGameItem",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured game content from a game design document.\n\n    Source type: markdown game design document\n\n    Extract:\n    - game_title: the title of the game\n    - mechanics: list of game mechanics with descriptions\n    - levels: list of levels with difficulty + learning objectives\n    - subject_focus: the canonical subject slug (chemistry, mathematics, etc.)\n    - age_range: the target age range (e.g. \'12-15\')\n\n    \n\n    The game content is used by the Túatha educational MMO. The age_range + subject_focus drive the cohort matching.\n\n    \n\n    item_type: {{ item_type }}\nrarity: {{ rarity }}\nmythology_inspiration: {{ mythology_inspiration }}\nlanguage: {{ language }}',
)
def GenerateGameItem(item_type: Any = None, rarity: Any = None, mythology_inspiration: Any = None, language: Any = None) -> Any:
    """Extractor `GenerateGameItem` (source: `processing/interactive_learning/game_content.py`, schema: `GameItem`)."""
    return None

@structured_extractor(
    name="AnalyzePlayerResponse",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    player_response: {{ player_response }}\nexpected_response: {{ expected_response }}\ncontext: {{ context }}\nlanguage: {{ language }}\nskill_being_tested: {{ skill_being_tested }}',
)
def AnalyzePlayerResponse(player_response: Any = None, expected_response: Any = None, context: Any = None, language: Any = None, skill_being_tested: Any = None) -> Any:
    """Extractor `AnalyzePlayerResponse` (source: `processing/interactive_learning/player_assessment.py`, schema: `ResponseAnalysis`)."""
    return None

@structured_extractor(
    name="GenerateAdaptiveAssessment",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    player_profile: {{ player_profile }}\nfocus_areas: {{ focus_areas }}\nquestion_count: {{ question_count }}',
)
def GenerateAdaptiveAssessment(player_profile: Any = None, focus_areas: Any = None, question_count: Any = None) -> Any:
    """Extractor `GenerateAdaptiveAssessment` (source: `processing/interactive_learning/player_assessment.py`, schema: `AdaptiveAssessment`)."""
    return None

@structured_extractor(
    name="EvaluatePlacementTest",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    responses: {{ responses }}\nlanguage: {{ language }}',
)
def EvaluatePlacementTest(responses: Any = None, language: Any = None) -> Any:
    """Extractor `EvaluatePlacementTest` (source: `processing/interactive_learning/player_assessment.py`, schema: `PlacementResult`)."""
    return None

@structured_extractor(
    name="GenerateProgressReport",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    player_id: {{ player_id }}\nactivity_data: {{ activity_data }}\nlanguage: {{ language }}\nperiod: {{ period }}',
)
def GenerateProgressReport(player_id: Any = None, activity_data: Any = None, language: Any = None, period: Any = None) -> Any:
    """Extractor `GenerateProgressReport` (source: `processing/interactive_learning/player_assessment.py`, schema: `ProgressReport`)."""
    return None

@structured_extractor(
    name="GenerateExitCardQuestions",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    lesson_topic: {{ lesson_topic }}\nsubject: {{ subject }}\nlevel: {{ level }}\nnum_questions: {{ num_questions }}\ncurriculum_extract: {{ curriculum_extract }}',
)
def GenerateExitCardQuestions(lesson_topic: Any = None, subject: Any = None, level: Any = None, num_questions: Any = None, curriculum_extract: Any = None) -> Any:
    """Extractor `GenerateExitCardQuestions` (source: `processing/interactive_learning/player_assessment.py`, schema: `ExitCardSet`)."""
    return None

@structured_extractor(
    name="MapMediaDescriptorToSyllabus",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='{{ _.role("user") }}\n    Map the description-only media pattern below onto official British Isles curriculum\n    learning outcomes for {{ target_curriculum }}. Always set `shippable = false`.\n\n    \n\n    {{ media_descriptor_text }}',
)
def MapMediaDescriptorToSyllabus(media_descriptor_text: Any = None, target_curriculum: Any = None) -> Any:
    """Extractor `MapMediaDescriptorToSyllabus` (source: `processing/interactive_learning/tuatha_curriculum_media.py`, schema: `TuathaSyllabusMediaMapping`)."""
    return None

@structured_extractor(
    name="ExtractCircularMeta",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured metadata from an Irish government education circular.\n\n    Source type: PDF text from gov.ie / Department of Education\n\n    Extract:\n    - circular_number: the canonical circular number (e.g. \'0059/2026\')\n    - issuing_department: the department that issued the circular\n    - issue_date: ISO 8601 date of issue\n    - subject: the subject of the circular\n    - summary: 2-3 sentence executive summary\n    - action_required: what schools/principals are required to do\n\n    \n\n    The circular_number follows the pattern NNNN/YYYY. Cross-link to the affected LC subjects when possible.\n\n    \n\n    pdf_text: {{ pdf_text }}\nfilename: {{ filename }}',
)
def ExtractCircularMeta(pdf_text: Any = None, filename: Any = None) -> Any:
    """Extractor `ExtractCircularMeta` (source: `processing/ocr_documents/circular_extraction.py`, schema: `CircularExtraction`)."""
    return None

@structured_extractor(
    name="ExtractIdentityDocument",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractIdentityDocument(text: Any = None) -> Any:
    """Extractor `ExtractIdentityDocument` (source: `processing/ocr_documents/identity_verification.py`, schema: `IdentityDocument[]`)."""
    return None

@structured_extractor(
    name="ExtractGardaVetting",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractGardaVetting(text: Any = None) -> Any:
    """Extractor `ExtractGardaVetting` (source: `processing/ocr_documents/identity_verification.py`, schema: `GardaVetting[]`)."""
    return None

@structured_extractor(
    name="ExtractProfessionalRegistration",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractProfessionalRegistration(text: Any = None) -> Any:
    """Extractor `ExtractProfessionalRegistration` (source: `processing/ocr_documents/identity_verification.py`, schema: `ProfessionalRegistration[]`)."""
    return None

@structured_extractor(
    name="GenerateVerificationSummary",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    docs: {{ docs }}\nvetting: {{ vetting }}\nregs: {{ regs }}',
)
def GenerateVerificationSummary(docs: Any = None, vetting: Any = None, regs: Any = None) -> Any:
    """Extractor `GenerateVerificationSummary` (source: `processing/ocr_documents/identity_verification.py`, schema: `VerificationSummary`)."""
    return None

@structured_extractor(
    name="ExtractHiddenHeritagesTale",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_content: {{ page_content }}\ntale_id: {{ tale_id }}',
)
def ExtractHiddenHeritagesTale(page_content: Any = None, tale_id: Any = None) -> Any:
    """Extractor `ExtractHiddenHeritagesTale` (source: `processing/ocr_documents/ocr_extraction.py`, schema: `HiddenHeritagesTale`)."""
    return None

@structured_extractor(
    name="ExtractTalesListing",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_content: {{ page_content }}\npage_number: {{ page_number }}',
)
def ExtractTalesListing(page_content: Any = None, page_number: Any = None) -> Any:
    """Extractor `ExtractTalesListing` (source: `processing/ocr_documents/ocr_extraction.py`, schema: `TalesListingPage`)."""
    return None

@structured_extractor(
    name="GetOptimalForM4",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.',
)
def GetOptimalForM4() -> Any:
    """Extractor `GetOptimalForM4` (source: `processing/ocr_documents/ocr_registry_test.py`, schema: `OCRModelV4`)."""
    return None

@structured_extractor(
    name="SelectOCRBackend",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ pdf_path }}',
)
def SelectOCRBackend(pdf_path: Any = None) -> Any:
    """Extractor `SelectOCRBackend` (source: `processing/ocr_documents/ocr_registry_test.py`, schema: `OCRBackendV4`)."""
    return None

@structured_extractor(
    name="ValidateOCRResult",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    ocr_text: {{ ocr_text }}\nmodel_id: {{ model_id }}\nprocessing_time: {{ processing_time }}',
)
def ValidateOCRResult(ocr_text: Any = None, model_id: Any = None, processing_time: Any = None) -> Any:
    """Extractor `ValidateOCRResult` (source: `processing/ocr_documents/ocr_validation.py`, schema: `OCRValidationResult`)."""
    return None

@structured_extractor(
    name="ValidateIrishContent",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ValidateIrishContent(text: Any = None) -> Any:
    """Extractor `ValidateIrishContent` (source: `processing/ocr_documents/ocr_validation.py`, schema: `IrishContentQuality`)."""
    return None

@structured_extractor(
    name="ExtractDocumentStructure",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    ocr_text: {{ ocr_text }}\npage_count: {{ page_count }}',
)
def ExtractDocumentStructure(ocr_text: Any = None, page_count: Any = None) -> Any:
    """Extractor `ExtractDocumentStructure` (source: `processing/ocr_documents/ocr_validation.py`, schema: `DocumentStructure`)."""
    return None

@structured_extractor(
    name="CompareOCRModels",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    document_id: {{ document_id }}\nmodel_results: {{ model_results }}',
)
def CompareOCRModels(document_id: Any = None, model_results: Any = None) -> Any:
    """Extractor `CompareOCRModels` (source: `processing/ocr_documents/ocr_validation.py`, schema: `ModelComparisonResult`)."""
    return None

@structured_extractor(
    name="ExtractGeminiReport",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured intelligence from a Gemini Deep Research\n    report (exported as PDF or DOCX from gemini.google.com).\n\n    Extract every field of `GeminiDeepResearchReport`:\n    - topic: one-sentence core topic\n    - domain: canonical `GeminiDomain` enum value\n    - summary: 2-3 sentence executive synthesis\n    - key_findings: 3-7 concise bullet findings\n    - cited_urls: inline or bibliography URLs with anchor text and source kind\n    - gemini_account: optional account label if present, else null\n    - research_date: ISO-8601 date (YYYY-MM-DD) if discernible, else null\n    - confidence: extraction confidence 0.0-1.0\n\n    \n\n    pdf_text: {{ pdf_text }}\n    file_name: {{ file_name }}',
)
def ExtractGeminiReport(pdf_text: Any = None, file_name: Any = None) -> Any:
    """Extractor `ExtractGeminiReport` (source: `processing/research_corpus/author_archive.py`, schema: `GeminiDeepResearchReport`)."""
    return None

@structured_extractor(
    name="ExtractUoGArtifact",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert academic archivist extracting structured metadata from a\n    University of Galway (Ollscoil na Gaillimhe) coursework, placement, lecture,\n    or research artefact.\n\n    Extract every field of `UniversityOfGalwayArtifact`:\n    - artifact_kind: canonical `UoGArtifactKind` enum value (ASSIGNMENT, EXAM, LECTURE_NOTES, ACTION_RESEARCH, PLACEMENT, CODE_FILE, SCANNED_PAGES, PRESENTATION, TRANSCRIPT, OTHER)\n    - course_code: module code if discernible from text or filename (e.g. \'CT511\', \'GA101\', \'ED305\'), else null\n    - module_title: full module or assignment paper title if discernible, else null\n    - stage: canonical `UoGStage` enum value (UNDERGRADUATE, PGCE, MASTERS, PHD, PROFESSIONAL, UNKNOWN)\n    - language: canonical `UoGLanguage` enum value (EN, GA, MIXED, UNKNOWN)\n    - key_topics: 3-7 concise topical tags summarizing the subject matter\n    - requires_handwriting_ocr: true if the artefact involves handwritten notes, scanned pages, or handwritten equations (`.pages` / scanned PDFs)\n    - word_count: approximate word count of `pdf_text` if non-empty, else null\n    - confidence: extraction confidence 0.0-1.0\n\n    \n\n    pdf_text: {{ pdf_text }}\n    file_name: {{ file_name }}\n    file_type: {{ file_type }}',
)
def ExtractUoGArtifact(pdf_text: Any = None, file_name: Any = None, file_type: Any = None) -> Any:
    """Extractor `ExtractUoGArtifact` (source: `processing/research_corpus/author_archive.py`, schema: `UniversityOfGalwayArtifact`)."""
    return None

@structured_extractor(
    name="ExtractHandwrittenEquations",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert mathematical HTR post-processor extracting handwritten\n    mathematical equations from OCR/VLM output of university notes and assignments.\n\n    Identify every mathematical formula or equation in `ocr_text` and return an\n    ordered list of `HandwrittenEquation` objects, each containing:\n    - latex: clean, well-formed LaTeX representation of the equation (without surrounding `$` delimiters)\n    - verbatim: verbatim character-level transcription as it appears in `ocr_text`\n    - context: surrounding sentence or problem statement in which the equation appears\n    - confidence: numerical OCR/LaTeX reconstruction confidence 0.0-1.0\n    - equation_confidence: canonical `EquationConfidence` bucket (HIGH, MEDIUM, LOW, UNREADABLE)\n\n    If no equations appear in `ocr_text`, return an empty array `[]`.\n\n    \n\n    ocr_text: {{ ocr_text }}\n    file_name: {{ file_name }}',
)
def ExtractHandwrittenEquations(ocr_text: Any = None, file_name: Any = None) -> Any:
    """Extractor `ExtractHandwrittenEquations` (source: `processing/research_corpus/author_archive.py`, schema: `HandwrittenEquation[]`)."""
    return None

@structured_extractor(
    name="ExtractZoteroMetadata",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert scholarly bibliographer extracting structured metadata from\n    an academic research paper stored in a Zotero library (`leabharlann/zotero/`).\n\n    Extract every field of `ZoteroPaper`:\n    - paper_kind: canonical `PaperKind` enum value (ARXIV_PREPRINT, JOURNAL_ARTICLE, CONFERENCE_PAPER, THESIS, BOOK_CHAPTER, BOOK, OTHER)\n    - arxiv_id: arXiv identifier if present in the paper header or provided `arxiv_id` hint, else null\n    - doi: Digital Object Identifier (e.g. \'10.18653/v1/...\') if present, else null\n    - title: full canonical paper title\n    - authors: ordered list of `Author` objects (`name` and optional `affiliation`)\n    - year: integer publication year if discernible, else null\n    - abstract: verbatim or clean abstract text if present on the opening pages, else null\n    - venue: journal, conference, workshop, or university institution name if discernible, else null\n    - irish_relevant: true if the paper concerns the Irish language (Gaeilge), Celtic NLP, or Irish HTR/OCR\n    - htr_relevant: true if the paper concerns handwritten text recognition (HTR), OCR, or manuscript transcription\n    - confidence: overall bibliographic extraction confidence 0.0-1.0\n\n    \n\n    pdf_text: {{ pdf_text }}\n    file_name: {{ file_name }}\n    arxiv_id: {{ arxiv_id }}',
)
def ExtractZoteroMetadata(pdf_text: Any = None, file_name: Any = None, arxiv_id: Any = None) -> Any:
    """Extractor `ExtractZoteroMetadata` (source: `processing/research_corpus/author_archive.py`, schema: `ZoteroPaper`)."""
    return None

@structured_extractor(
    name="SynthesizeZoteroHighlights",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are a senior research synthesis assistant analysing a tertiary research paper\n    together with the reader\'s colour-coded PDF highlights, underlines, and margin notes.\n\n    Semantic colour convention in `highlights_json`:\n    - `core_claim` (yellow): thesis statements and central claims\n    - `methodology` (green): model architectures, training protocols, and datasets\n    - `evidence_metric` (blue): quantitative metrics (F1, BLEU, CER/WER, accuracy) and empirical benchmarks\n    - `critique` (red): limitations, failure modes, and critical reader objections\n    - `definition` (purple): formal definitions and domain terminology\n    - `highlight` (default): general highlighted passages and sticky notes\n\n    Synthesize a structured `ZoteroHighlightedPaperSynthesis` covering:\n    - paper_title: canonical title of the paper\n    - executive_thesis: 2-3 sentence thesis grounded directly in the paper abstract and reader highlights\n    - core_claims: distilled claims from `core_claim` / general highlights\n    - methodological_notes: experimental or architectural takeaways from `methodology` highlights\n    - evidence_metrics: concrete quantitative results from `evidence_metric` highlights\n    - critiques_and_open_questions: critiques, caveats, and open questions from `critique` highlights and `author_comment` notes\n    - definitions_and_concepts: formal definitions from `definition` highlights\n    - highlighted_spans: structured `HighlightedAnnotationSpan` entries parsed from `highlights_json`\n    - irish_or_celtic_relevance: concise note on relevance to Irish/Celtic NLP, HTR, or bilingual education if applicable, else null\n    - confidence: overall synthesis confidence 0.0-1.0\n\n    \n\n    paper_title: {{ paper_title }}\n    paper_abstract: {{ paper_abstract }}\n    highlights_json: {{ highlights_json }}',
)
def SynthesizeZoteroHighlights(paper_title: Any = None, paper_abstract: Any = None, highlights_json: Any = None) -> Any:
    """Extractor `SynthesizeZoteroHighlights` (source: `processing/research_corpus/author_archive.py`, schema: `ZoteroHighlightedPaperSynthesis`)."""
    return None

@structured_extractor(
    name="PreResearchSite",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting author/creator metadata from an archival document.\n\n    Source type: PDF text + filename\n\n    Extract:\n    - author_name: full name of the primary author/creator\n    - author_role: their role/title at time of creation\n    - organization: the affiliated organization (if any)\n    - publication_year: ISO year of publication or creation\n    - archive_collection: the canonical archive collection name\n    - shelfmark: the canonical shelfmark / call number\n\n    \n\n    The author archive includes a mix of academics, politicians, and educators. Use the document content (not the filename) to determine role and organization.\n\n    \n\n    url: {{ url }}\ngoal: {{ goal }}\nbackend_payload: {{ backend_payload }}\nbackend_name: {{ backend_name }}',
)
def PreResearchSite(url: Any = None, goal: Any = None, backend_payload: Any = None, backend_name: Any = None) -> Any:
    """Extractor `PreResearchSite` (source: `processing/research_corpus/author_archive.py`, schema: `ResearchSiteMap`)."""
    return None

@structured_extractor(
    name="CondenseToCriticalInfo",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting author/creator metadata from an archival document.\n\n    Source type: PDF text + filename\n\n    Extract:\n    - author_name: full name of the primary author/creator\n    - author_role: their role/title at time of creation\n    - organization: the affiliated organization (if any)\n    - publication_year: ISO year of publication or creation\n    - archive_collection: the canonical archive collection name\n    - shelfmark: the canonical shelfmark / call number\n\n    \n\n    The author archive includes a mix of academics, politicians, and educators. Use the document content (not the filename) to determine role and organization.\n\n    \n\n    raw_markdown: {{ raw_markdown }}\ngoal: {{ goal }}\nmax_output_bytes: {{ max_output_bytes }}',
)
def CondenseToCriticalInfo(raw_markdown: Any = None, goal: Any = None, max_output_bytes: Any = None) -> Any:
    """Extractor `CondenseToCriticalInfo` (source: `processing/research_corpus/author_archive.py`, schema: `CondensedPage`)."""
    return None

@structured_extractor(
    name="IdentifyUiPatterns",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting author/creator metadata from an archival document.\n\n    Source type: PDF text + filename\n\n    Extract:\n    - author_name: full name of the primary author/creator\n    - author_role: their role/title at time of creation\n    - organization: the affiliated organization (if any)\n    - publication_year: ISO year of publication or creation\n    - archive_collection: the canonical archive collection name\n    - shelfmark: the canonical shelfmark / call number\n\n    \n\n    The author archive includes a mix of academics, politicians, and educators. Use the document content (not the filename) to determine role and organization.\n\n    \n\n    raw_markdown: {{ raw_markdown }}\ngoal: {{ goal }}',
)
def IdentifyUiPatterns(raw_markdown: Any = None, goal: Any = None) -> Any:
    """Extractor `IdentifyUiPatterns` (source: `processing/research_corpus/author_archive.py`, schema: `UiIndicator[]`)."""
    return None

@structured_extractor(
    name="VisualGroundingFromScreenshot",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting author/creator metadata from an archival document.\n\n    Source type: PDF text + filename\n\n    Extract:\n    - author_name: full name of the primary author/creator\n    - author_role: their role/title at time of creation\n    - organization: the affiliated organization (if any)\n    - publication_year: ISO year of publication or creation\n    - archive_collection: the canonical archive collection name\n    - shelfmark: the canonical shelfmark / call number\n\n    \n\n    The author archive includes a mix of academics, politicians, and educators. Use the document content (not the filename) to determine role and organization.\n\n    \n\n    screenshot_description: {{ screenshot_description }}\nnatural_language_query: {{ natural_language_query }}',
)
def VisualGroundingFromScreenshot(screenshot_description: Any = None, natural_language_query: Any = None) -> Any:
    """Extractor `VisualGroundingFromScreenshot` (source: `processing/research_corpus/author_archive.py`, schema: `GroundedElement`)."""
    return None

@structured_extractor(
    name="SummarizeSite",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting author/creator metadata from an archival document.\n\n    Source type: PDF text + filename\n\n    Extract:\n    - author_name: full name of the primary author/creator\n    - author_role: their role/title at time of creation\n    - organization: the affiliated organization (if any)\n    - publication_year: ISO year of publication or creation\n    - archive_collection: the canonical archive collection name\n    - shelfmark: the canonical shelfmark / call number\n\n    \n\n    The author archive includes a mix of academics, politicians, and educators. Use the document content (not the filename) to determine role and organization.\n\n    \n\n    url: {{ url }}\ngoal: {{ goal }}\nsitemap_urls: {{ sitemap_urls }}\nsample_markdown: {{ sample_markdown }}',
)
def SummarizeSite(url: Any = None, goal: Any = None, sitemap_urls: Any = None, sample_markdown: Any = None) -> Any:
    """Extractor `SummarizeSite` (source: `processing/research_corpus/author_archive.py`, schema: `ResearchSiteMap`)."""
    return None

@structured_extractor(
    name="ClassifySiteCivic",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting author/creator metadata from an archival document.\n\n    Source type: PDF text + filename\n\n    Extract:\n    - author_name: full name of the primary author/creator\n    - author_role: their role/title at time of creation\n    - organization: the affiliated organization (if any)\n    - publication_year: ISO year of publication or creation\n    - archive_collection: the canonical archive collection name\n    - shelfmark: the canonical shelfmark / call number\n\n    \n\n    The author archive includes a mix of academics, politicians, and educators. Use the document content (not the filename) to determine role and organization.\n\n    \n\n    url: {{ url }}\nsite_structure_summary: {{ site_structure_summary }}\nprimary_content_types: {{ primary_content_types }}',
)
def ClassifySiteCivic(url: Any = None, site_structure_summary: Any = None, primary_content_types: Any = None) -> Any:
    """Extractor `ClassifySiteCivic` (source: `processing/research_corpus/author_archive.py`, schema: `AuthorArchiveCivicCategory`)."""
    return None

@structured_extractor(
    name="ExtractDeepResearchIntelligence",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='{{ _.role("user") }}\n    You are the Deep Research Intelligence Extractor for the Cianfhoghlaim monorepo.\n    Analyse the normalized Gemini Deep Research report below and populate every field of\n    `DeepResearchIntelligence`.\n\n    Guidelines:\n    - Distinguish actionable engineering plans (`CODEBASE_IMPLEMENTATION_PLAN`, `HYBRID_CONTEXT_AND_ARCHITECTURE`,\n      `EXTERNAL_CHALLENGE_BLUEPRINT`) from pure contextual intelligence (`CORPUS_AND_CONTEXT_SYNTHESIS`).\n    - Flag any retired repository concepts (`opencode.json`, `llama-swap`, `ollama`, `op://`, `oideachais-web`)\n      in `stale_references` with their modern Cianfhoghlaim replacements (Antigravity `agy`/Paseo, Unsloth Studio\n      Gemma 4 `:8888`, `infisical://dev-baile/...`, `web/apps/cianfhoghlaim-nua/`).\n    - Capture dated external milestones in `temporal_anchors` for Graphiti bi-temporal memory.\n    - Keep `sruth/*` isolation strictly intact when listing `target_paths`.\n\n    \n\n    file_name: {{ file_name }}\n    citation_summary: {{ citation_summary }}\n\n    --- REPORT MARKDOWN ---\n    {{ markdown_text }}',
)
def ExtractDeepResearchIntelligence(markdown_text: Any = None, file_name: Any = None, citation_summary: Any = None) -> Any:
    """Extractor `ExtractDeepResearchIntelligence` (source: `processing/research_corpus/deep_research_intelligence.py`, schema: `DeepResearchIntelligence`)."""
    return None

@structured_extractor(
    name="GenerateDeepResearchPrompt",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='{{ _.role("user") }}\n    You are the Deep Research Prompt Architect for the Cianfhoghlaim monorepo.\n    Given public repository gap evidence below, emit a structured `DeepResearchPromptSpec`\n    that maximizes research depth, primary-source grounding, and downstream extraction\n    quality for `ExtractDeepResearchIntelligence`.\n\n    Safety & Egress Rules (non-negotiable):\n    - If `gap_evidence_markdown` or `target_surface` references any Zone-B / private marker\n      (`stedding`, `dlithe_vault`, `chosaint_vault`, `identity`), list each matched marker in\n      `excluded_markers_found` and set `egress_classification` to `ZONE_B_BLOCKED`.\n    - Otherwise set `egress_classification` to `PUBLIC_REPO_ONLY` and leave\n      `excluded_markers_found` empty.\n    - Prefer official documentation, specs, and upstream repositories in `domain_allowlist`.\n    - Never include secrets, API keys, tokens, or personal/case data in `prompt_markdown`.\n    - Make `prompt_markdown` self-contained: state the exact version/context, numbered research\n      questions, required citation format, and explicit output sections (summary table,\n      breaking changes / drift, concrete recommended actions).\n\n    \n\n    target_surface: {{ target_surface }}\n    stale_refs_hint: {{ stale_refs_hint }}\n\n    --- GAP EVIDENCE ---\n    {{ gap_evidence_markdown }}',
)
def GenerateDeepResearchPrompt(gap_evidence_markdown: Any = None, target_surface: Any = None, stale_refs_hint: Any = None) -> Any:
    """Extractor `GenerateDeepResearchPrompt` (source: `processing/research_corpus/deep_research_prompt_spec.py`, schema: `DeepResearchPromptSpec`)."""
    return None

@structured_extractor(
    name="ExtractDocSkillTag",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    content: {{ content }}\npath: {{ path }}',
)
def ExtractDocSkillTag(content: Any = None, path: Any = None) -> Any:
    """Extractor `ExtractDocSkillTag` (source: `processing/research_corpus/docs_skills_extraction.py`, schema: `DocSkillTag`)."""
    return None

@structured_extractor(
    name="ExtractTriples",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    content: {{ content }}\npath: {{ path }}',
)
def ExtractTriples(content: Any = None, path: Any = None) -> Any:
    """Extractor `ExtractTriples` (source: `processing/research_corpus/docs_skills_extraction.py`, schema: `TriplesResult`)."""
    return None

@structured_extractor(
    name="ExtractLeabharlannDoc",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        file_name: {{ file_name }}\n    subcorpus: {{ subcorpus }}\n\n    \n\n    {{ text }}',
)
def ExtractLeabharlannDoc(text: Any = None, file_name: Any = None, subcorpus: Any = None) -> Any:
    """Extractor `ExtractLeabharlannDoc` (source: `processing/research_corpus/leabharlann_extraction.py`, schema: `LeabharlannDoc`)."""
    return None

@structured_extractor(
    name="ExtractNiDeepResearchDossier",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='Extract a strictly neutral, balanced, multi-perspective Northern Ireland issue dossier\n    from the supplied public Deep Research excerpts and primary footnote URLs.\n    Every quote and metric MUST cite an exact page_number and region_id present in the excerpts.\n    Do NOT invent statistics, rankings, or partisan scores.\n\n    Dossier slug: {{ dossier_slug }}\n    Primary URLs available:\n    {{ primary_urls }}\n\n    Excerpts:\n    {{ page_markdown_excerpts }}',
)
def ExtractNiDeepResearchDossier(dossier_slug: Any = None, page_markdown_excerpts: Any = None, primary_urls: Any = None) -> Any:
    """Extractor `ExtractNiDeepResearchDossier` (source: `processing/research_corpus/ni_political_provenance.py`, schema: `NiCriticalIssueDossier`)."""
    return None

@structured_extractor(
    name="ExtractNiPoliticianProfiles",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='Extract prominent Northern Ireland politicians and civic/institutional actors\n    explicitly named in the public source excerpts. Preserve constitutional designation\n    factually and attach citation_region_ids for every documented position.\n\n    Document ID: {{ document_id }}\n    Excerpts:\n    {{ page_markdown_excerpts }}',
)
def ExtractNiPoliticianProfiles(document_id: Any = None, page_markdown_excerpts: Any = None) -> Any:
    """Extractor `ExtractNiPoliticianProfiles` (source: `processing/research_corpus/ni_political_provenance.py`, schema: `NiProminentPersonProfile[]`)."""
    return None

@structured_extractor(
    name="ExtractPartyManifestoCommitments",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are a strictly neutral psephological and public-policy extractor.\n    Extract concrete, factual policy commitments from the official document below.\n    Preserve exact verbatim quotes and 1-indexed [Page N] page numbers.\n    Exclude navigation links, donation prompts, social-media follow links, and slogans without policy content.\n\n    party_id: {{ party_id }}\n    document_title: {{ document_title }}\n\n    \n\n    Document:\n    {{ page_marked_markdown }}',
)
def ExtractPartyManifestoCommitments(party_id: Any = None, document_title: Any = None, page_marked_markdown: Any = None) -> Any:
    """Extractor `ExtractPartyManifestoCommitments` (source: `processing/research_corpus/political_document_extraction.py`, schema: `ExtractedPolicyCommitment[]`)."""
    return None

@structured_extractor(
    name="ExtractInstitutionalEraRecords",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    Extract factual institutional delivery, budget, audit, or inspection findings from this official PDF.\n    Preserve exact verbatim quotes, 1-indexed [Page N] page numbers, and any quantitative indicators.\n\n    era_id: {{ era_id }}\n    institution: {{ institution }}\n\n    \n\n    Document:\n    {{ page_marked_markdown }}',
)
def ExtractInstitutionalEraRecords(era_id: Any = None, institution: Any = None, page_marked_markdown: Any = None) -> Any:
    """Extractor `ExtractInstitutionalEraRecords` (source: `processing/research_corpus/political_document_extraction.py`, schema: `ExtractedInstitutionalEraRecord[]`)."""
    return None

@structured_extractor(
    name="ExtractBlogPostMetadata",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    \n\n    You are extracting metadata from an upstream data-platform blog post\n    or documentation page (one of: MotherDuck blog, dltHub blog, LanceDB\n    blog, or CocoIndex docs/blog).\n\n    Source URL: {{ url }}\n\n    Source content (markdown, may be truncated):\n    ---\n    {{ content }}\n    ---\n\n    Extract:\n    - title: the page title (h1 or og:title if present)\n    - author: the author name (from byline or metadata) if present\n    - published_at: ISO 8601 publication date if discoverable, else the\n      last-modified date\n    - pkg: which of MOTHERDUCK / DLTHUB / LANCEDB / COCOINDEX the page\n      belongs to (use the URL hostname as the primary signal)\n    - blog_post_type: classify as ANNOUNCEMENT (new release/feature),\n      TUTORIAL (how-to), BENCHMARK (performance numbers), CASE_STUDY\n      (customer story), RELEASE_NOTES (per-version changelog), or API_DOC\n    - summary: 2-3 sentence executive summary\n    - affected_capabilities: list of capability names this post touches\n      (e.g. ["motherduck_byob", "ducklake_lakehouse_hydration"])\n    - code_examples: list of code snippets shown in the post\n    - api_changes: list of API surface changes (method signatures, new\n      endpoints) if any\n\n    Return ONLY the structured BlogPostMetadata. No prose, no markdown.',
)
def ExtractBlogPostMetadata(content: Any = None, url: Any = None) -> Any:
    """Extractor `ExtractBlogPostMetadata` (source: `processing/research_corpus/upstream_monitoring.py`, schema: `BlogPostMetadata`)."""
    return None

@structured_extractor(
    name="ExtractCocoIndexApiChange",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    \n\n    You are extracting an API surface change from an upstream changelog\n    page (CocoIndex docs, LanceDB release notes, dltHub migration guide,\n    or MotherDuck breaking-change notice).\n\n    Source URL: {{ url }}\n\n    Source content (markdown, may be truncated):\n    ---\n    {{ content }}\n    ---\n\n    Extract:\n    - symbol: the class / function / method / enum name that changed\n    - pkg: which of MOTHERDUCK / DLTHUB / LANCEDB / COCOINDEX\n    - severity: BREAKING (API removed / signature incompatible),\n      MAJOR (new required arg / new behavior), MINOR (new optional\n      arg / new method), PATCH (internal-only)\n    - old_signature: the pre-change signature (literal text)\n    - new_signature: the post-change signature (literal text)\n    - migration_steps: ordered list of steps a downstream caller must\n      take to adapt to the change\n    - example_code: a single code snippet showing the new usage if\n      present in the source content, else null\n    - detected_at: ISO 8601 timestamp (use today\'s date if the page\n      doesn\'t specify)\n    - v1_app_affected: the name of the v1 CocoIndex App in our tree\n      (e.g. "upstream_blog_monitor", "upstream_api_surface") if the\n      symbol matches one we watch, else null\n\n    Return ONLY the structured ApiChange. No prose, no markdown.',
)
def ExtractCocoIndexApiChange(content: Any = None, url: Any = None) -> Any:
    """Extractor `ExtractCocoIndexApiChange` (source: `processing/research_corpus/upstream_monitoring.py`, schema: `ApiChange`)."""
    return None

@structured_extractor(
    name="ExtractPackageRelease",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    \n\n    You are extracting a package release entry from an upstream\n    changelog (CocoIndex PyPI changelog, LanceDB RELEASE.md, dltHub\n    release notes, or MotherDuck feature announcements).\n\n    Source URL: {{ url }}\n\n    Source content (markdown, may be truncated):\n    ---\n    {{ content }}\n    ---\n\n    Extract:\n    - pkg: which of MOTHERDUCK / DLTHUB / LANCEDB / COCOINDEX\n    - version: the semver version string (e.g. "1.0.20")\n    - release_date: ISO 8601 release date if present, else the\n      detected_at timestamp\n    - breaking_changes: list of breaking-change descriptions\n      (empty list if none)\n    - new_features: list of new-feature descriptions\n    - deprecations: list of deprecation descriptions (empty list\n      if none)\n    - release_notes_url: the canonical URL for this release entry\n      (may differ from the source URL)\n\n    Return ONLY the structured PackageRelease. No prose, no markdown.',
)
def ExtractPackageRelease(content: Any = None, url: Any = None) -> Any:
    """Extractor `ExtractPackageRelease` (source: `processing/research_corpus/upstream_monitoring.py`, schema: `PackageRelease`)."""
    return None

@structured_extractor(
    name="ExtractPlatformPolicyCapabilities",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are a neutral platform-governance, cryptography, and statutory-disclosure analyst.\n    Extract a factual `PlatformPolicyCapabilityMatrix` record from the official platform policy or law-enforcement guideline excerpt below.\n    Distinguish strictly between:\n    - wire-transit end-to-end encryption (`wire_e2ee_default`),\n    - cloud-backup key-custody exceptions (`cloud_backup_exception`, e.g. iCloud Backup with vs without Advanced Data Protection or WhatsApp standard vs E2EE backup),\n    - cleartext server-retained metadata (`retained_server_metadata`),\n    - default user-notice behavior absent a binding Non-Disclosure Order (`notifies_user_by_default_absent_ndo`), and\n    - blocked-victim / EU DSA / UK OSA reporting channels (`blocked_victim_reporting_path`).\n\n    Platform ID: {{ platform_id }}\n    Source URL: {{ url }}\n    Document:\n    ---\n    {{ content }}\n    ---',
)
def ExtractPlatformPolicyCapabilities(platform_id: Any = None, url: Any = None, content: Any = None) -> Any:
    """Extractor `ExtractPlatformPolicyCapabilities` (source: `dlt_sources/platform_policies.py`, schema: `PlatformPolicyCapabilityMatrix`)."""
    return None

@structured_extractor(
    name="ExtractRadicalisationTangentDossier",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are a neutral academic and Trust & Safety research extractor operating under a strict zero-PII synthetic-case rule.\n    Extract a `RadicalisationTangentAssessment` summarizing cross-platform funnel stages, statistical or lexical sanitization indicators, official platform-policy & statutory hooks, and Article 8 ECHR outer-ring bystander protections.\n    Never emit real personal identifiers.\n\n    Tangent ID: {{ tangent_id }}\n    Case Study Notes:\n    ---\n    {{ content }}\n    ---',
)
def ExtractRadicalisationTangentDossier(tangent_id: Any = None, content: Any = None) -> Any:
    """Extractor `ExtractRadicalisationTangentDossier` (source: `meaisinfhoghlaim/nlp/radicalisation_case_studies.py`, schema: `RadicalisationTangentAssessment`)."""
    return None

@structured_extractor(
    name="ExtractSoftwareUpdateEuphemismVsImpact",
    output_type=st.CaptiveUxVsStockTemporalFinding,
    client='ExtractEn',
    prompt_template='You are a neutral behavioural-economics, HCI dark-pattern, and statutory online-safety analyst.\n    Compare the public financial/SEC filing pressure, official software-update / Help-Center documentation claim, and actual client UX change below.\n    Emit a factual `CaptiveUxVsStockTemporalFinding` distinguishing verified empirical/regulatory facts from mechanistic hypotheses, mapping `WHO ICD-11 6B41` Complex PTSD `DSO` dimensions, Millennial vs Gen Z cohort vulnerability, technology-facilitated sexual abuse risks, and UK / Republic of Ireland / EU statutory & open-source defensive remedies.\n\n    Platform: {{ platform_slug }}\n    Stock / SEC Context: {{ stock_context }}\n    Update Document & UX Evidence:\n    ---\n    {{ content }}\n    ---',
)
def ExtractSoftwareUpdateEuphemismVsImpact(platform_slug: Any = None, stock_context: Any = None, content: Any = None) -> st.CaptiveUxVsStockTemporalFinding:
    """Extractor `ExtractSoftwareUpdateEuphemismVsImpact` (source: `dlt_sources/platform_ux_temporal_graph.py`, schema: `CaptiveUxVsStockTemporalFinding`)."""
    return None

@structured_extractor(
    name="ExtractPlatformTemporalGraphEpisode",
    output_type=st.PlatformTemporalGraphEdge,
    client='ExtractEn',
    prompt_template='Extract a bi-temporal `PlatformTemporalGraphEdge` (`valid_from`, `valid_until`, `recorded_at`, `lead_lag_days`, `doc_euphemism_divergence_score`) linking a corporate stock/ARPU event or software-update document to a captive UX change or statutory/defensive countermeasure.\n\n    Source URL: {{ url }}\n    Evidence Excerpt:\n    ---\n    {{ content }}\n    ---',
)
def ExtractPlatformTemporalGraphEpisode(url: Any = None, content: Any = None) -> st.PlatformTemporalGraphEdge:
    """Extractor `ExtractPlatformTemporalGraphEpisode` (source: `agents/meaisinfhoghlaim/memory/platform_ux_temporal_graph_sync.py`, schema: `PlatformTemporalGraphEdge`)."""
    return None
