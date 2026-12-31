"""Transpiled `@structured_extractor` definitions for domain `ciancheiltis`."""
from __future__ import annotations

from typing import Any

from cianfhoghlaim.structured_output import structured_extractor

@structured_extractor(
    name="ExtractCurriculumUnit",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language curriculum data from a national curriculum document.\n\n    Source type: PDF text from a Celtic-nation curriculum authority\n\n    Extract:\n    - language: the Celtic language\n    - stage: the educational stage (primary, secondary, etc.)\n    - learning_outcomes: list of learning outcomes with codes\n    - assessment_objectives: list of assessment objectives\n    - cross_curricular: cross-subject links\n\n    {% if language == \'ga\' %}\n    - NCCA LO codes use prefix `JC-GAEL-LO-NNN`\n    {% elif language == \'cy\' %}\n    - CBAC (Welsh) LO codes use prefix `CBAC-CYM-LO-NNN`\n    {% endif %}\n\n    The 6 Celtic languages are: ga (Irish), cy (Welsh), gd (Scottish Gaelic), br (Breton), kw (Cornish), gv (Manx). Each has its own national curriculum authority.\n\n    \n\n    document: {{ document }}\nlanguage: {{ language }}\nnation: {{ nation }}',
)
def ExtractCurriculumUnit(document: Any = None, language: Any = None, nation: Any = None) -> Any:
    """Extractor `ExtractCurriculumUnit` (source: `ciancheiltis/curriculum/celtic_curriculum.py`, schema: `CurriculumUnit`)."""
    return None

@structured_extractor(
    name="ExtractGrammarTopic",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='{{ _.role("user") }}\n    You are a Celtic linguistics and pedagogy specialist for target language `{{ language }}`.\n\n    Extract a structured `GrammarTopic` from the curriculum or grammar explanation below:\n    - `name`: concise English title of the grammar topic (e.g., Initial Lenition / Séimhiú, Soft Mutation / Treiglad Meddal, Verbal Nouns, VSO Clause Order)\n    - `native_term`: authentic grammatical term in `{{ language }}` if attested\n    - `description`: clear pedagogical explanation of how the rule operates in `{{ language }}`\n    - `examples`: attested `CelticExample` usage examples in `{{ language }}` with `celtic_text`, `english_translation`, `pronunciation` (IPA/guide), and `grammatical_notes`\n    - `difficulty`: integer difficulty rating from 1 (beginner) to 5 (advanced)\n    - `common_errors`: frequent learner mistakes when applying this grammar structure in `{{ language }}`\n\n    \n\n    language: {{ language }}\n    content: {{ content }}',
)
def ExtractGrammarTopic(content: Any = None, language: Any = None) -> Any:
    """Extractor `ExtractGrammarTopic` (source: `ciancheiltis/curriculum/celtic_curriculum.py`, schema: `GrammarTopic`)."""
    return None

@structured_extractor(
    name="ExtractVocabulary",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='{{ _.role("user") }}\n    You are a Celtic lexicographer extracting an attested `VocabularySet` for language `{{ language }}`.\n\n    {% if theme %}\n    Target vocabulary theme: {{ theme }}\n    {% else %}\n    Infer a concise, coherent pedagogical `theme` from the source text.\n    {% endif %}\n\n    For each lexical item in `words` (`CelticWord`), extract:\n    - `word`: canonical headword in `{{ language }}`\n    - `pronunciation`: IPA or phonetic pronunciation guide if available\n    - `translations`: accurate English meanings\n    - `part_of_speech`: grammatical category (noun, verb, adjective, preposition, etc.)\n    - `gender`: grammatical gender (masculine/feminine) where applicable\n    - `plural`: attested plural inflection if applicable\n    - `mutations`: attested initial mutation forms in `{{ language }}`\n    - `example_sentence`: optional `CelticExample` demonstrating authentic usage\n    Include `cultural_context` explaining sociolinguistic, regional, or register notes where relevant.\n\n    \n\n    language: {{ language }}\n    theme: {{ theme }}\n    text: {{ text }}',
)
def ExtractVocabulary(text: Any = None, language: Any = None, theme: Any = None) -> Any:
    """Extractor `ExtractVocabulary` (source: `ciancheiltis/curriculum/celtic_curriculum.py`, schema: `VocabularySet`)."""
    return None

@structured_extractor(
    name="GenerateAssessment",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='{{ _.role("user") }}\n    You are a Celtic-language assessment designer creating a formative/summative `OutcomeAssessment` in `{{ language }}`.\n\n    Build an `OutcomeAssessment` aligned directly to the provided `outcome`:\n    - `outcome`: preserve and echo the target `CelticLearningOutcome`\n    - `assessment_type`: select the most appropriate format (`quiz`, `oral`, `written`, or `project`) for the outcome\'s `skill_domains`\n    - `questions`: generate exact count `{{ question_count }}` `AssessmentQuestion` items testing `{{ language }}`, each with `question_text`, authentic `celtic_content` in `{{ language }}`, `question_type` (`multiple_choice`, `fill_blank`, `translation`, or `oral`), `correct_answer`, plausible `distractors` (for `multiple_choice`), `points`, and `skill_tested`\n    - `rubric`: actionable grading criteria verifying mastery of the outcome in `{{ language }}`\n\n    \n\n    outcome: {{ outcome }}\n    language: {{ language }}\n    question_count: {{ question_count }}',
)
def GenerateAssessment(outcome: Any = None, language: Any = None, question_count: Any = None) -> Any:
    """Extractor `GenerateAssessment` (source: `ciancheiltis/curriculum/celtic_curriculum.py`, schema: `OutcomeAssessment`)."""
    return None

@structured_extractor(
    name="CompareCelticCurricula",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='{{ _.role("user") }}\n    You are a comparative Celtic education researcher comparing how `{{ topic }}` is taught across Irish (`ga`), Scottish Gaelic (`gd`), and Welsh (`cy`) curricula.\n\n    Synthesize a `CurriculumComparison` from the provided curriculum excerpts:\n    - `topic`: `{{ topic }}`\n    - `nations`: list the nations represented in the non-empty excerpts (Ireland, Scotland, Wales)\n    - `similarities`: shared pedagogical progressions, communicative goals, and assessment approaches\n    - `differences`: divergences in statutory framing, orthographic conventions, or stage pacing\n    - `linguistic_connections`: shared Goidelic and Brythonic linguistic structures (e.g., initial consonant mutations, VSO word order, conjugated prepositions, verbal nouns)\n    - `recommendations`: concrete cross-curriculum resource-sharing and bilingual teaching opportunities\n\n    \n\n    topic: {{ topic }}\n    irish_content: {{ irish_content }}\n    gaelic_content: {{ gaelic_content }}\n    welsh_content: {{ welsh_content }}',
)
def CompareCelticCurricula(topic: Any = None, irish_content: Any = None, gaelic_content: Any = None, welsh_content: Any = None) -> Any:
    """Extractor `CompareCelticCurricula` (source: `ciancheiltis/curriculum/celtic_curriculum.py`, schema: `CurriculumComparison`)."""
    return None

@structured_extractor(
    name="CompareCelticNations",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='{{ _.role("user") }}\n    You are a cross-jurisdictional Celtic curriculum mapping specialist across the Celtic nations (`IE`, `NI`, `WLS`, `IM`, `SCT`, `COR`, `BRT`).\n\n    Map the curriculum topic `{{ topic_query }}` across every nation/jurisdiction code listed in `{{ scope }}` and return a `CelticCurriculumComparison`:\n    - `topic_query`: `{{ topic_query }}`\n    - `mappings`: one `CurriculumMapping` per nation in `{{ scope }}`, specifying `nation_code`, `nation_name_en`, `nation_name_native` (e.g., Éire, Alba, Cymru, Ellan Vannin, Kernow, Breizh, Tuaisceart Éireann), `curriculum_body` (e.g., NCCA, CCEA, WJEC/CBAC, SQA/Education Scotland, DESC, Ofis Publik ar Brezhoneg), `topic_label_en`, `topic_label_native`, `year_level`, official `topic_code` if applicable, and cross-referenced `similar_topics`\n    - `shared_year_levels`: age/stage bands where `{{ topic_query }}` aligns across the nations in `{{ scope }}`\n    - `notes`: comparative summary of curricular and vernacular alignment\n\n    \n\n    topic_query: {{ topic_query }}\n    scope: {{ scope }}',
)
def CompareCelticNations(topic_query: Any = None, scope: Any = None) -> Any:
    """Extractor `CompareCelticNations` (source: `ciancheiltis/curriculum/celtic_curriculum.py`, schema: `CelticCurriculumComparison`)."""
    return None

@structured_extractor(
    name="ExtractCelticCurriculum",
    output_type=dict[str, Any],
    client='Primary',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language curriculum data from a national curriculum document.\n\n    Source type: PDF text from a Celtic-nation curriculum authority\n\n    Extract:\n    - language: the Celtic language\n    - stage: the educational stage (primary, secondary, etc.)\n    - learning_outcomes: list of learning outcomes with codes\n    - assessment_objectives: list of assessment objectives\n    - cross_curricular: cross-subject links\n\n    {% if language == \'ga\' %}\n    - NCCA LO codes use prefix `JC-GAEL-LO-NNN`\n    {% elif language == \'cy\' %}\n    - CBAC (Welsh) LO codes use prefix `CBAC-CYM-LO-NNN`\n    {% endif %}\n\n    The 6 Celtic languages are: ga (Irish), cy (Welsh), gd (Scottish Gaelic), br (Breton), kw (Cornish), gv (Manx). Each has its own national curriculum authority.\n\n    \n\n    {{ text }}',
)
def ExtractCelticCurriculum(text: Any = None, language: Any = None) -> Any:
    """Extractor `ExtractCelticCurriculum` (source: `ciancheiltis/curriculum/celtic_curriculum.py`, schema: `CelticCurriculumSpec`)."""
    return None

@structured_extractor(
    name="ExtractMythologicalCharacter",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        tradition: {{ tradition }}\n\n    \n\n    {{ text }}',
)
def ExtractMythologicalCharacter(text: Any = None, tradition: Any = None) -> Any:
    """Extractor `ExtractMythologicalCharacter` (source: `ciancheiltis/curriculum/mythology_extraction.py`, schema: `MythologicalCharacter`)."""
    return None

@structured_extractor(
    name="ExtractMythologicalStory",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractMythologicalStory(text: Any = None) -> Any:
    """Extractor `ExtractMythologicalStory` (source: `ciancheiltis/curriculum/mythology_extraction.py`, schema: `MythologicalStory`)."""
    return None

@structured_extractor(
    name="ExtractMythologicalLocation",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        tradition: {{ tradition }}\n\n    \n\n    {{ text }}',
)
def ExtractMythologicalLocation(text: Any = None, tradition: Any = None) -> Any:
    """Extractor `ExtractMythologicalLocation` (source: `ciancheiltis/curriculum/mythology_extraction.py`, schema: `MythologicalLocation`)."""
    return None

@structured_extractor(
    name="GenerateNPCDialogue",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    character: {{ character }}\ncontext: {{ context }}\nplayer_level: {{ player_level }}\ntarget_language: {{ target_language }}',
)
def GenerateNPCDialogue(character: Any = None, context: Any = None, player_level: Any = None, target_language: Any = None) -> Any:
    """Extractor `GenerateNPCDialogue` (source: `ciancheiltis/curriculum/mythology_extraction.py`, schema: `NPCDialogue`)."""
    return None

@structured_extractor(
    name="ExtractFolkloreElements",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ text }}',
)
def ExtractFolkloreElements(text: Any = None) -> Any:
    """Extractor `ExtractFolkloreElements` (source: `ciancheiltis/curriculum/mythology_extraction.py`, schema: `FolkloreElement[]`)."""
    return None

@structured_extractor(
    name="GenerateNpcDialogue",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    npc_name: {{ npc_name }}\nnpc_title: {{ npc_title }}\nnation_code: {{ nation_code }}\nera: {{ era }}\nplayer_utterance: {{ player_utterance }}\nconversation_history: {{ conversation_history }}\nSpeaker: {{ Speaker }}\nscholarly_source: {{ scholarly_source }}',
)
def GenerateNpcDialogue(npc_name: Any = None, npc_title: Any = None, nation_code: Any = None, era: Any = None, player_utterance: Any = None, conversation_history: Any = None) -> Any:
    """Extractor `GenerateNpcDialogue` (source: `ciancheiltis/curriculum/mythology_extraction.py`, schema: `NpcDialogueExchange`)."""
    return None

@structured_extractor(
    name="ParseSchoolsVolume",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ json_response }}',
)
def ParseSchoolsVolume(json_response: Any = None) -> Any:
    """Extractor `ParseSchoolsVolume` (source: `ciancheiltis/gaois/duchas.py`, schema: `DuchasSchoolsVolume`)."""
    return None

@structured_extractor(
    name="ParsePerson",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ json_response }}',
)
def ParsePerson(json_response: Any = None) -> Any:
    """Extractor `ParsePerson` (source: `ciancheiltis/gaois/duchas.py`, schema: `DuchasPerson`)."""
    return None

@structured_extractor(
    name="ParsePhotograph",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ json_response }}',
)
def ParsePhotograph(json_response: Any = None) -> Any:
    """Extractor `ParsePhotograph` (source: `ciancheiltis/gaois/duchas.py`, schema: `DuchasPhotograph`)."""
    return None

@structured_extractor(
    name="ClassifyFolkloreTopic",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    item_text: {{ item_text }}\navailable_topics: {{ available_topics }}',
)
def ClassifyFolkloreTopic(item_text: Any = None, available_topics: Any = None) -> Any:
    """Extractor `ClassifyFolkloreTopic` (source: `ciancheiltis/gaois/duchas.py`, schema: `DuchasSchoolsTopic[]`)."""
    return None

@structured_extractor(
    name="LinkStoryToPlaces",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    story: {{ story }}\nmentioned_places: {{ mentioned_places }}',
)
def LinkStoryToPlaces(story: Any = None, mentioned_places: Any = None) -> Any:
    """Extractor `LinkStoryToPlaces` (source: `ciancheiltis/gaois/duchas.py`, schema: `int[]`)."""
    return None

@structured_extractor(
    name="ExtractDuchasManuscript",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    xml_record: {{ xml_record }}\nimage_path: {{ image_path }}',
)
def ExtractDuchasManuscript(xml_record: Any = None, image_path: Any = None) -> Any:
    """Extractor `ExtractDuchasManuscript` (source: `ciancheiltis/gaois/duchas.py`, schema: `DuchasManuscriptRecord`)."""
    return None

@structured_extractor(
    name="ExtractDuchasImageBoundingBox",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_image: {{ page_image }}\n    transcript: {{ transcript }}\n    collection: {{ collection }}',
)
def ExtractDuchasImageBoundingBox(page_image: Any = None, transcript: Any = None, collection: Any = None) -> Any:
    """Extractor `ExtractDuchasImageBoundingBox` (source: `ciancheiltis/gaois/duchas.py`, schema: `DuchasBoundingBox[]`)."""
    return None

@structured_extractor(
    name="ExtractDuchasTranscription",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    handwritten_image: {{ handwritten_image }}\n    collection: {{ collection }}\n    language_hint: {{ language_hint }}',
)
def ExtractDuchasTranscription(handwritten_image: Any = None, collection: Any = None, language_hint: Any = None) -> Any:
    """Extractor `ExtractDuchasTranscription` (source: `ciancheiltis/gaois/duchas.py`, schema: `DuchasTranscriptionLine[]`)."""
    return None

@structured_extractor(
    name="ParseDuchasXML",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ xml_content }}',
)
def ParseDuchasXML(xml_content: Any = None) -> Any:
    """Extractor `ParseDuchasXML` (source: `ciancheiltis/gaois/folklore_extraction.py`, schema: `DuchasXMLRecord`)."""
    return None

@structured_extractor(
    name="ExtractHandwriting",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_image: {{ page_image }}\ncontext: {{ context }}',
)
def ExtractHandwriting(page_image: Any = None, context: Any = None) -> Any:
    """Extractor `ExtractHandwriting` (source: `ciancheiltis/gaois/folklore_extraction.py`, schema: `HandwritingExtraction`)."""
    return None

@structured_extractor(
    name="ExtractStory",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    page_images: {{ page_images }}\nmetadata: {{ metadata }}',
)
def ExtractStory(page_images: Any = None, metadata: Any = None) -> Any:
    """Extractor `ExtractStory` (source: `ciancheiltis/gaois/folklore_extraction.py`, schema: `StoryExtraction`)."""
    return None

@structured_extractor(
    name="ParseLogainmPlace",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ json_response }}',
)
def ParseLogainmPlace(json_response: Any = None) -> Any:
    """Extractor `ParseLogainmPlace` (source: `ciancheiltis/gaois/logainm.py`, schema: `LogainmPlace`)."""
    return None

@structured_extractor(
    name="ParseLogainmSearchResults",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ json_response }}',
)
def ParseLogainmSearchResults(json_response: Any = None) -> Any:
    """Extractor `ParseLogainmSearchResults` (source: `ciancheiltis/gaois/logainm.py`, schema: `LogainmSearchResult`)."""
    return None

@structured_extractor(
    name="ExtractPlacenameEtymology",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    {{ place }}',
)
def ExtractPlacenameEtymology(place: Any = None) -> Any:
    """Extractor `ExtractPlacenameEtymology` (source: `ciancheiltis/gaois/logainm.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="ParseGeoQuery",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    json_response: {{ json_response }}\ncenter_lat: {{ center_lat }}\ncenter_lon: {{ center_lon }}\nradius_m: {{ radius_m }}',
)
def ParseGeoQuery(json_response: Any = None, center_lat: Any = None, center_lon: Any = None, radius_m: Any = None) -> Any:
    """Extractor `ParseGeoQuery` (source: `ciancheiltis/gaois/logainm.py`, schema: `LogainmSearchResult`)."""
    return None

@structured_extractor(
    name="EnrichPlaceWithFolklore",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    place: {{ place }}\nduchas_data: {{ duchas_data }}',
)
def EnrichPlaceWithFolklore(place: Any = None, duchas_data: Any = None) -> Any:
    """Extractor `EnrichPlaceWithFolklore` (source: `ciancheiltis/gaois/logainm.py`, schema: `LogainmDuchasLink`)."""
    return None

@structured_extractor(
    name="ParseTearmaTerm",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    {{ json_response }}',
)
def ParseTearmaTerm(json_response: Any = None) -> Any:
    """Extractor `ParseTearmaTerm` (source: `ciancheiltis/gaois/tearma.py`, schema: `TearmaTerm`)."""
    return None

@structured_extractor(
    name="ParseTearmaSearchResults",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    {{ json_response }}',
)
def ParseTearmaSearchResults(json_response: Any = None) -> Any:
    """Extractor `ParseTearmaSearchResults` (source: `ciancheiltis/gaois/tearma.py`, schema: `TearmaSearchResult`)."""
    return None

@structured_extractor(
    name="ExtractDomainTerminology",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    json_response: {{ json_response }}\ntarget_domain: {{ target_domain }}',
)
def ExtractDomainTerminology(json_response: Any = None, target_domain: Any = None) -> Any:
    """Extractor `ExtractDomainTerminology` (source: `ciancheiltis/gaois/tearma.py`, schema: `TearmaDomainTerms`)."""
    return None

@structured_extractor(
    name="ExtractEducationalTerms",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    json_response: {{ json_response }}\nsubject: {{ subject }}\nlevel: {{ level }}',
)
def ExtractEducationalTerms(json_response: Any = None, subject: Any = None, level: Any = None) -> Any:
    """Extractor `ExtractEducationalTerms` (source: `ciancheiltis/gaois/tearma.py`, schema: `EducationalTerm[]`)."""
    return None

@structured_extractor(
    name="ExtractIrishGrammar",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    term_text: {{ term_text }}\ncontext: {{ context }}',
)
def ExtractIrishGrammar(term_text: Any = None, context: Any = None) -> Any:
    """Extractor `ExtractIrishGrammar` (source: `ciancheiltis/gaois/tearma.py`, schema: `IrishGrammar`)."""
    return None

@structured_extractor(
    name="GenerateTermCard",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    {{ term }}',
)
def GenerateTermCard(term: Any = None) -> Any:
    """Extractor `GenerateTermCard` (source: `ciancheiltis/gaois/tearma.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="LinkTermToPlacenames",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    term: {{ term }}\nplacename_contexts: {{ placename_contexts }}',
)
def LinkTermToPlacenames(term: Any = None, placename_contexts: Any = None) -> Any:
    """Extractor `LinkTermToPlacenames` (source: `ciancheiltis/gaois/tearma.py`, schema: `int[]`)."""
    return None

@structured_extractor(
    name="TranslateTerm",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with source_language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n    {% if source_language == \'ga\' %}\n    - Preserve the full Irish grammar (gender + declension)\n    {% elif source_language == \'en\' %}\n    - The grammar field is optional for English-only terms\n    {% endif %}\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    source_text: {{ source_text }}\nsource_language: {{ source_language }}\ndomain_context: {{ domain_context }}',
)
def TranslateTerm(source_text: Any = None, source_language: Any = None, domain_context: Any = None) -> Any:
    """Extractor `TranslateTerm` (source: `ciancheiltis/gaois/tearma.py`, schema: `TearmaTerm`)."""
    return None

@structured_extractor(
    name="FindFolkloreUsage",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    term: {{ term }}\nduchas_search_results: {{ duchas_search_results }}',
)
def FindFolkloreUsage(term: Any = None, duchas_search_results: Any = None) -> Any:
    """Extractor `FindFolkloreUsage` (source: `ciancheiltis/gaois/tearma.py`, schema: `TearmaFolkloreLink`)."""
    return None

@structured_extractor(
    name="CrossReferencePlacenameElement",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting structured terminology data from Tearma.ie (the Irish National Terminology Database).\n\n    Source type: JSON response or HTML page from tearma.ie\n\n    Extract:\n    - term_ga: the Irish term\n    - term_en: the English term\n    - domains: list of subject domains\n    - definitions: list of term definitions with language tag\n    - grammar: grammatical info (gender, declension, verb form)\n    - usage_examples: list of EN/GA usage examples\n\n\n    Tearma.ie is the authoritative Irish terminology source. Cross-reference the term with related Dúchas / Gaois records when the definitions overlap.\n\n    \n\n    term_text: {{ term_text }}\ntearma_data: {{ tearma_data }}\nlogainm_glossary: {{ logainm_glossary }}',
)
def CrossReferencePlacenameElement(term_text: Any = None, tearma_data: Any = None, logainm_glossary: Any = None) -> Any:
    """Extractor `CrossReferencePlacenameElement` (source: `ciancheiltis/gaois/tearma.py`, schema: `BilingualPlaceTerm`)."""
    return None

@structured_extractor(
    name="ExtractGrammarPatterns",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language grammar patterns from a pedagogical text.\n\n    Source type: markdown pedagogical text\n\n    Extract:\n    - language: the Celtic language (ga, cy, gd, br, kw, gv)\n    - pattern_name: the name of the grammar pattern (e.g. \'Irish mutations\')\n    - examples: list of example sentences demonstrating the pattern\n    - rules: list of formal rules for the pattern\n    - related_patterns: list of cross-references to related patterns\n\n    {% if language == \'ga\' %}\n    - Capture the 9 Irish mutations (séimhiú: S_FADA, S_NO_FADA; urú: URÚ; eclipsis: ECLIPSIS_L, ECLIPSIS_N, ECLIPSIS_T, ECLIPSIS_D, ECLIPSIS_G; no-mutation: NO_MUTATION)\n    {% elif language == \'cy\' %}\n    - Capture the Welsh soft + nasal + aspirate mutations\n    {% endif %}\n\n    Celtic mutations are the most distinctive feature. Always capture the input → output transformation explicitly.\n\n        text: {{ text }}\n\n    \n\n    {{ language }}',
)
def ExtractGrammarPatterns(text: Any = None, language: Any = None) -> Any:
    """Extractor `ExtractGrammarPatterns` (source: `ciancheiltis/grammar_patterns.py`, schema: `GrammarPattern[]`)."""
    return None

@structured_extractor(
    name="ExtractIrishCopula",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language grammar patterns from a pedagogical text.\n\n    Source type: markdown pedagogical text\n\n    Extract:\n    - language: the Celtic language (ga, cy, gd, br, kw, gv)\n    - pattern_name: the name of the grammar pattern (e.g. \'Irish mutations\')\n    - examples: list of example sentences demonstrating the pattern\n    - rules: list of formal rules for the pattern\n    - related_patterns: list of cross-references to related patterns\n\n\n    Celtic mutations are the most distinctive feature. Always capture the input → output transformation explicitly.\n\n    \n\n    {{ sentence }}',
)
def ExtractIrishCopula(sentence: Any = None) -> Any:
    """Extractor `ExtractIrishCopula` (source: `ciancheiltis/grammar_patterns.py`, schema: `IrishCopulaPattern?`)."""
    return None

@structured_extractor(
    name="AnalyzeVSOOrder",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language grammar patterns from a pedagogical text.\n\n    Source type: markdown pedagogical text\n\n    Extract:\n    - language: the Celtic language (ga, cy, gd, br, kw, gv)\n    - pattern_name: the name of the grammar pattern (e.g. \'Irish mutations\')\n    - examples: list of example sentences demonstrating the pattern\n    - rules: list of formal rules for the pattern\n    - related_patterns: list of cross-references to related patterns\n\n    {% if language == \'ga\' %}\n    - Capture the 9 Irish mutations (séimhiú: S_FADA, S_NO_FADA; urú: URÚ; eclipsis: ECLIPSIS_L, ECLIPSIS_N, ECLIPSIS_T, ECLIPSIS_D, ECLIPSIS_G; no-mutation: NO_MUTATION)\n    {% elif language == \'cy\' %}\n    - Capture the Welsh soft + nasal + aspirate mutations\n    {% endif %}\n\n    Celtic mutations are the most distinctive feature. Always capture the input → output transformation explicitly.\n\n    \n\n    {{ sentence }}',
)
def AnalyzeVSOOrder(sentence: Any = None, language: Any = None) -> Any:
    """Extractor `AnalyzeVSOOrder` (source: `ciancheiltis/grammar_patterns.py`, schema: `VSOPattern`)."""
    return None

@structured_extractor(
    name="ExtractPossession",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language grammar patterns from a pedagogical text.\n\n    Source type: markdown pedagogical text\n\n    Extract:\n    - language: the Celtic language (ga, cy, gd, br, kw, gv)\n    - pattern_name: the name of the grammar pattern (e.g. \'Irish mutations\')\n    - examples: list of example sentences demonstrating the pattern\n    - rules: list of formal rules for the pattern\n    - related_patterns: list of cross-references to related patterns\n\n\n    Celtic mutations are the most distinctive feature. Always capture the input → output transformation explicitly.\n\n    \n\n    {{ sentence }}',
)
def ExtractPossession(sentence: Any = None) -> Any:
    """Extractor `ExtractPossession` (source: `ciancheiltis/grammar_patterns.py`, schema: `PossessionPattern`)."""
    return None

@structured_extractor(
    name="GeneratePrepositionalPronouns",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language grammar patterns from a pedagogical text.\n\n    Source type: markdown pedagogical text\n\n    Extract:\n    - language: the Celtic language (ga, cy, gd, br, kw, gv)\n    - pattern_name: the name of the grammar pattern (e.g. \'Irish mutations\')\n    - examples: list of example sentences demonstrating the pattern\n    - rules: list of formal rules for the pattern\n    - related_patterns: list of cross-references to related patterns\n\n    {% if language == \'ga\' %}\n    - Capture the 9 Irish mutations (séimhiú: S_FADA, S_NO_FADA; urú: URÚ; eclipsis: ECLIPSIS_L, ECLIPSIS_N, ECLIPSIS_T, ECLIPSIS_D, ECLIPSIS_G; no-mutation: NO_MUTATION)\n    {% elif language == \'cy\' %}\n    - Capture the Welsh soft + nasal + aspirate mutations\n    {% endif %}\n\n    Celtic mutations are the most distinctive feature. Always capture the input → output transformation explicitly.\n\n        preposition: {{ preposition }}\n\n    \n\n    {{ language }}',
)
def GeneratePrepositionalPronouns(preposition: Any = None, language: Any = None) -> Any:
    """Extractor `GeneratePrepositionalPronouns` (source: `ciancheiltis/grammar_patterns.py`, schema: `PrepositionalPronoun[]`)."""
    return None

@structured_extractor(
    name="DocumentMutationTriggers",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language grammar patterns from a pedagogical text.\n\n    Source type: markdown pedagogical text\n\n    Extract:\n    - language: the Celtic language (ga, cy, gd, br, kw, gv)\n    - pattern_name: the name of the grammar pattern (e.g. \'Irish mutations\')\n    - examples: list of example sentences demonstrating the pattern\n    - rules: list of formal rules for the pattern\n    - related_patterns: list of cross-references to related patterns\n\n    {% if language == \'ga\' %}\n    - Capture the 9 Irish mutations (séimhiú: S_FADA, S_NO_FADA; urú: URÚ; eclipsis: ECLIPSIS_L, ECLIPSIS_N, ECLIPSIS_T, ECLIPSIS_D, ECLIPSIS_G; no-mutation: NO_MUTATION)\n    {% elif language == \'cy\' %}\n    - Capture the Welsh soft + nasal + aspirate mutations\n    {% endif %}\n\n    Celtic mutations are the most distinctive feature. Always capture the input → output transformation explicitly.\n\n    \n\n    {{ language }}',
)
def DocumentMutationTriggers(language: Any = None) -> Any:
    """Extractor `DocumentMutationTriggers` (source: `ciancheiltis/grammar_patterns.py`, schema: `MutationTriggerPattern[]`)."""
    return None

@structured_extractor(
    name="ExtractCelticGrammar",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert at extracting Celtic-language grammar patterns from a pedagogical text.\n\n    Source type: markdown pedagogical text\n\n    Extract:\n    - language: the Celtic language (ga, cy, gd, br, kw, gv)\n    - pattern_name: the name of the grammar pattern (e.g. \'Irish mutations\')\n    - examples: list of example sentences demonstrating the pattern\n    - rules: list of formal rules for the pattern\n    - related_patterns: list of cross-references to related patterns\n\n    {% if language == \'ga\' %}\n    - Capture the 9 Irish mutations (séimhiú: S_FADA, S_NO_FADA; urú: URÚ; eclipsis: ECLIPSIS_L, ECLIPSIS_N, ECLIPSIS_T, ECLIPSIS_D, ECLIPSIS_G; no-mutation: NO_MUTATION)\n    {% elif language == \'cy\' %}\n    - Capture the Welsh soft + nasal + aspirate mutations\n    {% endif %}\n\n    Celtic mutations are the most distinctive feature. Always capture the input → output transformation explicitly.\n\n        text: {{ text }}\n\n    \n\n    {{ language }}',
)
def ExtractCelticGrammar(text: Any = None, language: Any = None, max_patterns: Any = None) -> Any:
    """Extractor `ExtractCelticGrammar` (source: `ciancheiltis/grammar_patterns.py`, schema: `CelticGrammarPattern[]`)."""
    return None

@structured_extractor(
    name="ExtractVerbConjugation",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    Verb: {{ verb }}\n    Language: {{ language }}',
)
def ExtractVerbConjugation(verb: Any = None, language: Any = None) -> Any:
    """Extractor `ExtractVerbConjugation` (source: `ciancheiltis/morphology.py`, schema: `VerbConjugation`)."""
    return None

@structured_extractor(
    name="ExtractNounDeclension",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    Noun: {{ noun }}\n    Language: {{ language }}',
)
def ExtractNounDeclension(noun: Any = None, language: Any = None) -> Any:
    """Extractor `ExtractNounDeclension` (source: `ciancheiltis/morphology.py`, schema: `NounDeclension`)."""
    return None

@structured_extractor(
    name="IdentifyMorphologicalClass",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    Word: {{ word }}\n    Part of speech: {{ pos }}\n    Language: {{ language }}',
)
def IdentifyMorphologicalClass(word: Any = None, pos: Any = None, language: Any = None) -> Any:
    """Extractor `IdentifyMorphologicalClass` (source: `ciancheiltis/morphology.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="CompareAdjective",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n    \n\n    Adjective: {{ adjective }}\n    Language: {{ language }}',
)
def CompareAdjective(adjective: Any = None, language: Any = None) -> Any:
    """Extractor `CompareAdjective` (source: `ciancheiltis/morphology.py`, schema: `AdjectiveComparison`)."""
    return None

@structured_extractor(
    name="ExtractCelticMorphology",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an expert extractor. From the input below, extract every field\n    in the return type according to the @description decorators on the\n    class definition. Preserve the canonical field names + types.\n\n        language: {{ language }}\n\n    \n\n    {{ text }}',
)
def ExtractCelticMorphology(text: Any = None, language: Any = None, word_class_hint: Any = None) -> Any:
    """Extractor `ExtractCelticMorphology` (source: `ciancheiltis/morphology.py`, schema: `CelticMorphologySpec[]`)."""
    return None

@structured_extractor(
    name="StripWikitext",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are a wikitext-cleanup specialist for Irish (Gaeilge) + Scottish Gaelic\n    + Welsh + Manx + Cornish + Breton.\n\n    Strip the following markup from the input text:\n      - [[link|alias]]        → keep alias (drop the [[...]])\n      - [[link]]              → keep link text\n      - {% raw %}{{template|arg}}{% endraw %}      → drop entirely (templates are metadata)\n      - <ref>...</ref>        → drop entirely (citation references)\n      - <ref name="..."/>     → drop entirely\n      - [[File:...]] / [[Íomhá:...]] / [[Image:...]] → drop entirely (image markup)\n      - {| ... |}             → keep cell content, drop alignment markup\n      - \'\'italic\'\'            → keep as-is (mark with leading/trailing underscores if you wish)\n      - \'\'\'bold\'\'\'            → keep as-is\n      - <br> / <br/>          → drop (line break)\n      - <span>...</span>      → drop (formatting wrapper)\n      - <ref name="X" />      → drop\n\n    Preserve:\n      - All Irish / Scottish-Gaelic / Welsh / Manx characters (including fada, séimhiú, urú, etc.)\n      - All diacritics\n      - Hyphens, apostrophes, Irish punctuation (e.g. « »)\n      - Newlines (one blank line max)\n\n    Return ONLY the cleaned text, no commentary.\n\n    {{ ctx.output_format(render_null_as="-1") }}\n\n    INPUT TEXT:\n    {{ text }}',
)
def StripWikitext(text: Any = None) -> Any:
    """Extractor `StripWikitext` (source: `ciancheiltis/standardize.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="StripTn6Hyperlinks",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are a hyperlink-stripping specialist for the Téamaí Náisiúnta 6 (TN6) standard.\n\n    Strip the following hyperlink formats from the input text:\n      - [anchor text](http://...)  → keep anchor text only\n      - [anchor text](https://...) → keep anchor text only\n      - <a href=\'http://...\'>text</a>  → keep text only\n      - <a href=\'https://...\'>text</a> → keep text only\n      - [anchor text][ref]  → keep anchor text only\n      - Bare URLs (http://... or https://...) → drop entirely\n\n    Preserve:\n      - All Celtic characters\n      - TN6-specific markup (e.g. <ref name=\'tn6\'>...</ref>)\n\n    Return ONLY the cleaned text, no commentary.\n\n    {{ ctx.output_format(render_null_as="-1") }}\n\n    INPUT TEXT:\n    {{ text }}',
)
def StripTn6Hyperlinks(text: Any = None) -> Any:
    """Extractor `StripTn6Hyperlinks` (source: `ciancheiltis/standardize.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="CaptureTeanglannAudioLinks",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are a URL extractor for the Teanglann.ie pronunciation dictionary.\n\n    Extract ALL Teanglann.ie audio link URLs from the input text. The URLs\n    follow these patterns:\n      - https://www.teanglann.ie/CanAinm/<word>.mp3\n      - https://www.teanglann.ie/fuaim/<word>.mp3\n      - https://www.teanglann.ie/<word>/<pronunciation>.mp3\n      - Any URL containing \'teanglann.ie\' that ends in .mp3 or .ogg\n\n    Return a JSON array of strings. Example:\n    [\'https://www.teanglann.ie/CanAinm/cat.mp3\',\n     \'https://www.teanglann.ie/fuaim/bád.mp3\']\n\n    If no Teanglann audio links are found, return an empty array.\n\n    {{ ctx.output_format(render_null_as="-1") }}\n\n    INPUT TEXT:\n    {{ text }}',
)
def CaptureTeanglannAudioLinks(text: Any = None) -> Any:
    """Extractor `CaptureTeanglannAudioLinks` (source: `ciancheiltis/standardize.py`, schema: `string[]`)."""
    return None

@structured_extractor(
    name="StandardizeIrish",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are an Irish-language text standardisation specialist. Your job is\n    to apply the Caighdean Oifigiúil standardisation (the canonical Irish\n    language standard) to the input text.\n\n    Specifically:\n      1. Strip wikitext markup (use the StripWikitext function logic)\n      2. Strip hyperlinks per TN6 standard (use the StripTn6Hyperlinks logic)\n      3. Capture Teanglann audio links (use the CaptureTeanglannAudioLinks logic)\n      4. Apply the CaighdeanTransform (modern → standard) — map pre-1936\n         spellings to modern standard Irish:\n           - bhéadh → bheadh\n           - aoinne → aon duine\n           - dochtuir → dochtúir\n           - etc.\n      5. Track the per-segment diff (original → standardised)\n      6. Compute the confidence (1.0 - changes/length)\n\n    Return a StandardizationResult with:\n      - original_text: the input\n      - standardised_text: the fully standardised version\n      - language: \'ga\'\n      - diffs: list of StandardizationDiff with per-segment changes\n      - total_changes: sum of all changes\n      - confidence: 0.5-1.0\n\n    {{ ctx.output_format(render_null_as="-1") }}\n\n    INPUT TEXT:\n    {{ text }}',
)
def StandardizeIrish(text: Any = None) -> Any:
    """Extractor `StandardizeIrish` (source: `ciancheiltis/standardize.py`, schema: `StandardizationResult`)."""
    return None

@structured_extractor(
    name="StandardizeScottishGaelic",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are a Scottish Gaelic (Gàidhlig) text standardisation specialist.\n\n    Apply:\n      1. Strip wikitext + TN6 hyperlinks\n      2. Apply the Scottish Gaelic word list (caighdean\'s `ok-gd.txt`)\n      3. Track diffs + compute confidence\n\n    Return a StandardizationResult with language=\'gd\'.\n\n    {{ ctx.output_format(render_null_as=\'-1\') }}\n\n    INPUT TEXT:\n    {{ text }}',
)
def StandardizeScottishGaelic(text: Any = None) -> Any:
    """Extractor `StandardizeScottishGaelic` (source: `ciancheiltis/standardize.py`, schema: `StandardizationResult`)."""
    return None

@structured_extractor(
    name="StandardizeManx",
    output_type=dict[str, Any],
    client='ExtractEn',
    prompt_template='{{ _.role("user") }}\n    You are a Manx (Gaelg) text standardisation specialist. Note: Manx is a\n    critically endangered Celtic language (~2000 L1+L2 speakers).\n\n    Apply:\n      1. Strip wikitext + TN6 hyperlinks\n      2. Apply the Manx word list (caighdean\'s `ok-gv.txt`)\n      3. Track diffs + compute confidence\n\n    Return a StandardizationResult with language=\'gv\'.\n\n    {{ ctx.output_format(render_null_as=\'-1\') }}\n\n    INPUT TEXT:\n    {{ text }}',
)
def StandardizeManx(text: Any = None) -> Any:
    """Extractor `StandardizeManx` (source: `ciancheiltis/standardize.py`, schema: `StandardizationResult`)."""
    return None
