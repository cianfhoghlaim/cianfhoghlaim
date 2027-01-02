"""Transpiled `@structured_extractor` definitions for domain `sruth`."""
from __future__ import annotations

from typing import Any

from cianfhoghlaim.structured_output import structured_extractor
from schemas_src import types as st

@structured_extractor(
    name="ExtractCompositePilotDossier",
    output_type=st.CompositePilotDossier,
    client='Primary',
    prompt_template='You are a British Isles public-sector legal and accountability analyst producing a shared cross-sruth `CompositePilotDossier` contract linking BIPP v2 political accountability nodes and BLIG v1 civil/statutory nodes.\n\n    Jurisdiction context: {{ jurisdiction }}\n\n    Extract all explicitly documented fields from the source text below:\n    - case_id, cohort, jurisdiction, court_level\n    - parties (set `is_public_official = true` for public officials; keep private individuals strictly protected per LICENSE.md PoI rules)\n    - timeline events, statute_references, precedent_judgments\n    - damages_estimate, burden_of_proof, limitation_period_years, filing_form, filing_fee_eur, next_steps\n    - source_pdf_urls, extraction_confidence\n    - Enforce `osint_ceiling_enforced = true` and `analyst_review_required = true`.\n\n    Conservative posture:\n    - Only extract facts explicitly grounded in the source text; never fabricate statutory citations or private personal data.\n\n    \n\n    Source text:\n    ---\n    {{ source_text }}',
)
def ExtractCompositePilotDossier(source_text: Any = None, jurisdiction: Any = None) -> st.CompositePilotDossier:
    """Extractor `ExtractCompositePilotDossier` (source: `sruth/_shared_sruth_types.py`, schema: `CompositePilotDossier`)."""
    return None

@structured_extractor(
    name="DomainExtractor",
    output_type=str,
    client='ExtractEn',
    prompt_template='You are an expert at extracting structured data from British Isles official sources (Irish statute books, UK Crown publications, policing statistics, defence doctrine, intelligence oversight reports).\n\n    Source type: markdown from a scraped web page (garda.ie / psni.police.uk / met.police.uk / data.police.uk / irishstatutebook.ie / legislation.gov.uk / courts.ie / justice-ni.gov.uk / defence.ie / cso.ie / nao.org.uk / isc.independent.gov.uk / ipco.org.uk / etc.)\n\n    Extract:\n    - title: the page title\n    - publication_date: ISO 8601 publication date\n    - subject_area: the subject area covered (if any)\n    - key_findings: list of key findings or facts\n    - links: list of related URLs\n\n\n    The web content extractor handles pages from NCCA, gov.ie, examinations.ie, and Scoilnet. Always preserve the canonical URL.\n\n    \n\n    {{ input }}',
)
def DomainExtractor(input: Any = None) -> str:
    """Extractor `DomainExtractor` (source: `sruth/cianchosaint/_shared/templates/cianchosaint_defence_content.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="ExtractPartyPressRelease",
    output_type=st.PartyPressRelease,
    client='Primary',
    prompt_template='You are a British Isles political-press-release analyst working for\n    the cianchosaint intelligence pipeline.\n\n    Extract the structured fields from the following press release\n    published by the political party with party_id {{ party_id }}.\n\n    Pay special attention to:\n    - The headline / title\n    - The publication date (best-effort — accept any format, return ISO 8601)\n    - The canonical source URL (return the deepest URL that resolves to\n      the article, on the OSINT allowlist at\n      dlt_sources/cianchosaint/common/osint_allowlist.yaml)\n    - Any policy topics mentioned (e.g. "housing", "NHS", "climate",\n      "taxation")\n    - Any named individuals (politicians, donors, spokespeople)\n    - Any named organisations (think tanks, NGOs, government departments)\n    - The sentiment (positive / neutral / negative / mixed)\n    - Whether this is a donor announcement or a new policy launch\n    - The primary language of the text\n\n    Conservative posture:\n    - Do NOT invent new factual claims that are not in the input.\n    - Leave lists empty if the input does not explicitly mention the\n      items.\n    - The `osint_ceiling_enforced` flag is ALWAYS `true`.\n    - The `licence_posture` is ALWAYS\n      "BUSL-1.1 v2 (British-Isles-only)".\n    - The `analyst_review_required` flag is ALWAYS `true` (no\n      automated downstream action is taken without human sign-off).\n    - Cite source URLs ONLY from the canonical party press release\n      domain for `party_id`.\n\n    Return ONLY a `PartyPressRelease` record.\n\n    Press release text:\n    ---\n    {{ input }}',
)
def ExtractPartyPressRelease(input: Any = None, party_id: Any = None) -> st.PartyPressRelease:
    """Extractor `ExtractPartyPressRelease` (source: `sruth/cianchosaint/political_parties/political_party_extraction.py`, schema: `PartyPressRelease`)."""
    return None

@structured_extractor(
    name="ExtractIntelligenceCybersecurityDossier",
    output_type=st.IntelligenceCybersecurityDossier,
    client='Primary',
    prompt_template='You are a British Isles public-sector intelligence analyst working for the cianchosaint platform.\n\n    Extract the structured cross-cutting intelligence / cybersecurity dossier from the following content.\n\n    The investigation focuses on the focus_topic ({{ focus_topic }}).\n\n    Pay special attention to:\n    - The intelligence agencies mentioned (MI5 / MI6 / GCHQ / DI / HMGCC / NCA)\n    - The intelligence jobs mentioned (per the intelligence agency software job cycles research)\n    - The propaganda patterns mentioned (per the propaganda language and intelligence agencies research)\n    - The cyber indicators mentioned (per the Russian/US cyber influence comparison + the British Isles cyber defense strategy)\n    - The radicalization signals mentioned (per the investigating radicalization and venues research + the radicalization manipulation research)\n    - The crypto groups mentioned (per the crypto group investigation and takedown research)\n    - The cyber defence agencies mentioned (NCSC / MI5 / GCHQ)\n    - The 11 leabharlann source PDFs that provide read-only context (per dlt_sources/cianchosaint/bipp_v2/_registry.py:cross_cutting_intelligence_cybersecurity)\n\n    Conservative posture:\n    - Do NOT invent new factual claims that are not in the input\n    - Leave lists empty if the input does not explicitly mention the items\n    - The `osint_ceiling_enforced` flag is ALWAYS `true` (STRICT OSINT ceiling for cross-cutting intelligence)\n    - The `licence_posture` is ALWAYS "BUSL-1.1 (British-Isles-only)"\n    - The `analyst_review_required` flag is ALWAYS `true` (HIGH SCRUTINY required for cross-cutting intelligence cohort)\n    - NEVER surface classified material; the OSINT ceiling is strictly enforced\n\n    Return ONLY an `IntelligenceCybersecurityDossier` record.\n\n    Input content:\n    ---\n    {{ input }}',
)
def ExtractIntelligenceCybersecurityDossier(input: Any = None, focus_topic: Any = None) -> st.IntelligenceCybersecurityDossier:
    """Extractor `ExtractIntelligenceCybersecurityDossier` (source: `sruth/cianchosaint/politics/bipp_v2/extract_cross_cutting_intelligence_cybersecurity_dossier.py`, schema: `IntelligenceCybersecurityDossier`)."""
    return None

@structured_extractor(
    name="ExtractNiPoliticalAccountabilityDossier",
    output_type=st.NiPoliticalAccountabilityDossier,
    client='Primary',
    prompt_template='You are a British Isles public-sector intelligence analyst working for the cianchosaint platform.\n\n    Extract the structured Northern Ireland political accountability dossier from the following content.\n\n    The investigation focuses on a SINGLE entity ({{ target_entity }}) and a SINGLE focus ({{ focus }}).\n\n    Pay special attention to:\n    - The NI parties mentioned (Sinn Féin / DUP / SDLP / UUP / Alliance / PBP / TUV)\n    - The donors mentioned (per the Sinn Féin funding inquiry)\n    - The funding sources mentioned (per the Sinn Féin data funding inquiry)\n    - The foreign influence mentions (per the Sinn Féin history and funding inquiry)\n    - The whistleblower reports mentioned (per the whistleblower investigates Scottish officials + Burnham/Streeting compromised assets)\n    - The 4 leabharlann source PDFs that provide read-only context (per dlt_sources/cianchosaint/bipp_v2/_registry.py:ni_political_accountability)\n\n    Conservative posture:\n    - Do NOT invent new factual claims that are not in the input\n    - Leave lists empty if the input does not explicitly mention the items\n    - The `osint_ceiling_enforced` flag is ALWAYS `true`\n    - The `licence_posture` is ALWAYS "BUSL-1.1 (British-Isles-only)"\n    - The `analyst_review_required` flag is ALWAYS `true` (no automated downstream action)\n\n    Return ONLY a `NiPoliticalAccountabilityDossier` record.\n\n    Input content:\n    ---\n    {{ input }}',
)
def ExtractNiPoliticalAccountabilityDossier(input: Any = None, target_entity: Any = None, focus: Any = None) -> st.NiPoliticalAccountabilityDossier:
    """Extractor `ExtractNiPoliticalAccountabilityDossier` (source: `sruth/cianchosaint/politics/bipp_v2/extract_ni_political_dossier.py`, schema: `NiPoliticalAccountabilityDossier`)."""
    return None

@structured_extractor(
    name="ExtractReformUkDevolvedDossier",
    output_type=st.ReformUkDevolvedDossier,
    client='Primary',
    prompt_template='You are a British Isles public-sector intelligence analyst working for the cianchosaint platform.\n\n    Extract the structured Reform UK devolved branches dossier from the following content.\n\n    The investigation focuses on a SINGLE entity ({{ target_entity }}) and a SINGLE focus ({{ focus }}).\n\n    Pay special attention to:\n    - The Reform UK branches mentioned (NI branch + Scotland branch)\n    - The NI parties mentioned (DUP / UUP / TUV / Alliance / Sinn Fein NI / SDLP)\n    - The Scottish parties mentioned (SNP / Scottish Labour / Scottish Conservatives / Scottish Greens / Scottish Liberal Democrats)\n    - The donors mentioned\n    - The Electoral Commission registrations mentioned\n    - The 2 leabharlann source PDFs that provide read-only context\n\n    Conservative posture:\n    - Do NOT invent new factual claims that are not in the input\n    - Leave lists empty if the input does not explicitly mention the items\n    - The `osint_ceiling_enforced` flag is ALWAYS `true`\n    - The `licence_posture` is ALWAYS "BUSL-1.1 (British-Isles-only)"\n    - The `analyst_review_required` flag is ALWAYS `true`\n\n    Return ONLY a `ReformUkDevolvedDossier` record.\n\n    Input content:\n    ---\n    {{ input }}',
)
def ExtractReformUkDevolvedDossier(input: Any = None, target_entity: Any = None, focus: Any = None) -> st.ReformUkDevolvedDossier:
    """Extractor `ExtractReformUkDevolvedDossier` (source: `sruth/cianchosaint/politics/bipp_v2/extract_reform_uk_devolved_dossier.py`, schema: `ReformUkDevolvedDossier`)."""
    return None

@structured_extractor(
    name="ExtractRoiPoliticalAccountabilityDossier",
    output_type=st.RoiPoliticalAccountabilityDossier,
    client='Primary',
    prompt_template='You are a British Isles public-sector intelligence analyst working for the cianchosaint platform.\n\n    Extract the structured Republic of Ireland political accountability dossier from the following content.\n\n    The investigation focuses on a SINGLE entity ({{ target_entity }}) and a SINGLE focus ({{ focus }}).\n\n    Pay special attention to:\n    - The ROI parties mentioned (Fine Gael / Fianna Fail / Sinn Fein / Labour / Green Party / Social Democrats / Solidarity-PBP / Aontu / Independent Ireland / Irish Freedom Party / National Party / Rise)\n    - The coalition partners mentioned (per the Fine Gael coalition strategy analysis)\n    - The donors mentioned\n    - The controversies mentioned (per the Varadkar controversies research + the Farrell Sinn Fein rhetoric research)\n    - The by-elections mentioned (per the Galway by-election media analysis + Galway West election candidate analysis)\n    - The 6 leabharlann source PDFs that provide read-only context\n\n    Conservative posture:\n    - Do NOT invent new factual claims that are not in the input\n    - Leave lists empty if the input does not explicitly mention the items\n    - The `osint_ceiling_enforced` flag is ALWAYS `true`\n    - The `licence_posture` is ALWAYS "BUSL-1.1 (British-Isles-only)"\n    - The `analyst_review_required` flag is ALWAYS `true`\n\n    Return ONLY a `RoiPoliticalAccountabilityDossier` record.\n\n    Input content:\n    ---\n    {{ input }}',
)
def ExtractRoiPoliticalAccountabilityDossier(input: Any = None, target_entity: Any = None, focus: Any = None) -> st.RoiPoliticalAccountabilityDossier:
    """Extractor `ExtractRoiPoliticalAccountabilityDossier` (source: `sruth/cianchosaint/politics/bipp_v2/extract_roi_political_dossier.py`, schema: `RoiPoliticalAccountabilityDossier`)."""
    return None

@structured_extractor(
    name="ExtractScottishPoliticalAccountabilityDossier",
    output_type=st.ScottishPoliticalAccountabilityDossier,
    client='Primary',
    prompt_template='You are a British Isles public-sector intelligence analyst working for the cianchosaint platform.\n\n    Extract the structured Scottish political accountability dossier from the following content.\n\n    The investigation focuses on a SINGLE entity ({{ target_entity }}) and a SINGLE focus ({{ focus }}).\n\n    Pay special attention to:\n    - The Scottish parties mentioned (SNP / Scottish Labour / Scottish Conservatives / Scottish Greens / Scottish Liberal Democrats)\n    - The whistleblower reports mentioned (per the whistleblower investigates Scottish officials + Russell Group whistleblower protocol inquiry)\n    - The Russell Group universities mentioned\n    - The intelligence jobs mentioned (per the UK intelligence jobs Belfast vs London research)\n    - The 3 leabharlann source PDFs that provide read-only context\n\n    Conservative posture:\n    - Do NOT invent new factual claims that are not in the input\n    - Leave lists empty if the input does not explicitly mention the items\n    - The `osint_ceiling_enforced` flag is ALWAYS `true`\n    - The `licence_posture` is ALWAYS "BUSL-1.1 (British-Isles-only)"\n    - The `analyst_review_required` flag is ALWAYS `true`\n\n    Return ONLY a `ScottishPoliticalAccountabilityDossier` record.\n\n    Input content:\n    ---\n    {{ input }}',
)
def ExtractScottishPoliticalAccountabilityDossier(input: Any = None, target_entity: Any = None, focus: Any = None) -> st.ScottishPoliticalAccountabilityDossier:
    """Extractor `ExtractScottishPoliticalAccountabilityDossier` (source: `sruth/cianchosaint/politics/bipp_v2/extract_scottish_political_dossier.py`, schema: `ScottishPoliticalAccountabilityDossier`)."""
    return None

@structured_extractor(
    name="ExtractWelshLondonPoliticalAccountabilityDossier",
    output_type=st.WelshLondonPoliticalAccountabilityDossier,
    client='Primary',
    prompt_template='You are a British Isles public-sector intelligence analyst working for the cianchosaint platform.\n\n    Extract the structured Welsh + London political accountability dossier from the following content.\n\n    The investigation focuses on a SINGLE entity ({{ target_entity }}) and a SINGLE focus ({{ focus }}).\n\n    Pay special attention to:\n    - The Welsh parties mentioned (Plaid Cymru / Welsh Labour / Welsh Conservatives / Welsh Liberal Democrats)\n    - The London boroughs mentioned (per the London boroughs funding and cleanliness investigation)\n    - The outside contractors mentioned (per the Veolia outsourcing and neglect investigation)\n    - The music industry entities mentioned (per the Kneecap band business and youth concerns + Kneecap deep dive investigation)\n    - The royal family connections (per the royal family kneecap and Irish cities research)\n    - The 5 leabharlann source PDFs that provide read-only context\n\n    Conservative posture:\n    - Do NOT invent new factual claims that are not in the input\n    - Leave lists empty if the input does not explicitly mention the items\n    - The `osint_ceiling_enforced` flag is ALWAYS `true`\n    - The `licence_posture` is ALWAYS "BUSL-1.1 (British-Isles-only)"\n    - The `analyst_review_required` flag is ALWAYS `true`\n\n    Return ONLY a `WelshLondonPoliticalAccountabilityDossier` record.\n\n    Input content:\n    ---\n    {{ input }}',
)
def ExtractWelshLondonPoliticalAccountabilityDossier(input: Any = None, target_entity: Any = None, focus: Any = None) -> st.WelshLondonPoliticalAccountabilityDossier:
    """Extractor `ExtractWelshLondonPoliticalAccountabilityDossier` (source: `sruth/cianchosaint/politics/bipp_v2/extract_welsh_london_dossier.py`, schema: `WelshLondonPoliticalAccountabilityDossier`)."""
    return None

@structured_extractor(
    name="ExtractNarrativeContext",
    output_type=st.NarrativeContext,
    client='Primary',
    prompt_template='You are the canonical BIOD v1 public-sector narrative analyst.\n    Given the input dossier text, extract a `NarrativeContext` record with:\n    - subject_name: the public official or entity under review\n    - narrative_summary: a 2-3 sentence neutral, fact-grounded synthesis\n    - opening_question: the core research question framing the dossier\n    - constraints: durable statutory/policy boundaries that apply\n    - closed_topics: topics excluded by policy boundaries\n\n    Be strictly conservative — only extract facts explicitly present in the input.\n\n    \n\n    Input dossier text:\n    {{ input }}',
)
def ExtractNarrativeContext(input: Any = None) -> st.NarrativeContext:
    """Extractor `ExtractNarrativeContext` (source: `sruth/cianchosaint/politics/bipp_v2_narrative.py`, schema: `NarrativeContext`)."""
    return None

@structured_extractor(
    name="ExtractNeutralAttributedClaims",
    output_type=list[st.NeutralAttributedClaim],
    client='Primary',
    prompt_template='Extract strictly neutral, non-evaluative factual claims from the provided public-sector\n    British Isles political research text.\n\n    Mandatory rules:\n    - Attribute EVERY claim to at least one entry in `sources` with `doc_id`, `title`,\n      `jurisdiction` (IE | NI | ENG | SC | WL | BI_SHARED), `year`, `origin_surface`,\n      and `source_url_or_path`.\n    - Do NOT assign partisan scores, quality rankings, endorsements, or voting recommendations.\n    - Set `contested_claim` to true whenever claims reflect disputed interpretations or allegations.\n    - Always set `analyst_review_required` to true.\n\n    \n\n    Input text:\n    {{ input }}',
)
def ExtractNeutralAttributedClaims(input: Any = None) -> list[st.NeutralAttributedClaim]:
    """Extractor `ExtractNeutralAttributedClaims` (source: `sruth/cianchosaint/politics/british_isles_political_provenance.py`, schema: `NeutralAttributedClaim[]`)."""
    return None

@structured_extractor(
    name="ExtractPoliticianFromPDF",
    output_type=list[st.Politician],
    client='Primary',
    prompt_template='You are a British Isles political-research analyst working for the\n    cianchosaint intelligence pipeline. The input is a Gemini Deep\n    Research PDF (read-only context) covering a British Isles\n    political-accountability investigation.\n\n    Extract EVERY politician named in the input. For each politician,\n    return a `Politician` record with:\n\n    - canonical_name: the most-spelled form (e.g. "John O\'Dowd", not\n      "O\'Dowd, J." or "Mr O\'Dowd")\n    - honorific: their current parliamentary office (MP / MLA / MSP /\n      MS / TD / Senator / Lord / Cllr, or empty)\n    - party_id: the canonical party_id (see cianchosaint\n      political-party registry: reform-uk, dup, sdlp, alliance,\n      uup, tUV, sinn-fein, snp, scottish-greens, scottish-conservatives,\n      scottish-labour, scottish-liberal-democrats, plaid-cymru,\n      conservative-uk, labour-uk, liberal-democrats-uk,\n      green-party-ew, fianna-fail, fine-gael, social-democrats,\n      labour-ireland, green-ireland, aontu, pbp-solidarity,\n      independent-ireland, 100-redress)\n    - party_name: the human-readable party name\n    - jurisdiction: uk_hoc / ni_assembly / holyrood / senedd /\n      roi_dail / roi_seanad / uk_hoc_lords / local_council\n    - constituency: their constituency at the time the PDF was written\n    - social_handles: any social handles explicitly mentioned in the text\n      (leave empty if not mentioned)\n    - public_metrics: leave empty (PDFs don\'t expose live follower counts)\n    - extraction_source: "leabharlann_pdf"\n    - source_urls: list the leabharlann PDF path(s) the politician appears in\n    - extracted_at: today\'s ISO 8601\n    - extraction_confidence: 0.6 (PDF extraction is bulk + lower-confidence)\n\n    Return ONLY an array of `Politician` records (possibly empty if the\n    PDF mentions no politicians by name).\n\n    PDF text:\n    ---\n    {{ input }}',
)
def ExtractPoliticianFromPDF(input: Any = None) -> list[st.Politician]:
    """Extractor `ExtractPoliticianFromPDF` (source: `sruth/cianchosaint/politics/politician_extraction.py`, schema: `Politician[]`)."""
    return None

@structured_extractor(
    name="ExtractPoliticianFromWebPage",
    output_type=st.Politician,
    client='Primary',
    prompt_template='You are a British Isles political-research analyst. The input is the\n    scraped Markdown of a politician\'s profile page on their party\'s\n    official website (party_id = {{ party_id }}, jurisdiction =\n    {{ jurisdiction }}).\n\n    Extract a single `Politician` record. Pay special attention to:\n\n    - The politician\'s canonical_name (most-spelled form, e.g. "Zack\n      Polanski", not "Polanski, Z.")\n    - The honorific (MP / MLA / MSP / MS / TD / Senator / Lord / Cllr)\n    - Every social handle visible on the page (look for: Twitter/X share\n      links, Mastodon/Bluesky links, Facebook share buttons, Instagram\n      embeds, YouTube channel links, TikTok profile links, Threads links,\n      Truth Social links, LinkedIn links, GB News appearance videos,\n      TalkTV appearance videos, Hansard references, TheyWorkForYou links)\n    - Any visible follower / following counts (capture as PublicFollowerMetrics;\n      set cache_hit to true if the page reports "this content was cached\n      at ...")\n    - The constituency name + their electoral_commission_id (if visible)\n    - Their party_profile_url (the canonical URL the page was scraped from)\n\n    extraction_source MUST be "firecrawl_scrape".\n    extraction_confidence should be 0.9 (single-page scrape is high\n    confidence).\n\n    Return ONE `Politician` record.\n\n    Page Markdown:\n    ---\n    {{ input }}',
)
def ExtractPoliticianFromWebPage(input: Any = None, party_id: Any = None, jurisdiction: Any = None) -> st.Politician:
    """Extractor `ExtractPoliticianFromWebPage` (source: `sruth/cianchosaint/politics/politician_extraction.py`, schema: `Politician`)."""
    return None

@structured_extractor(
    name="ExtractAdjacentContextFromPDF",
    output_type=st.AdjacentContext,
    client='Primary',
    prompt_template='You are a British Isles political-research analyst. The input is a\n    Gemini Deep Research PDF (read-only context) covering a political-\n    accountability investigation.\n\n    For the SINGLE primary subject of the PDF (the politician whose\n    record this dossier is about), extract the adjacent context across\n    4 axes:\n\n    - Axis B (Advisor[]): any advisors / SpAds / PPS / Chief of Staff /\n      consultants / pollsters / spin doctors mentioned by name. Capture\n      their role, the start/end date if stated, and the publication URL\n      if cited.\n    - Axis C (Funder[]): any donors / companies / trade unions /\n      think tanks / overseas governments / shell companies mentioned.\n      Capture the donation date, amount (in GBP), receiving party,\n      Electoral Commission transaction id (if visible), and any\n      apparent discrepancies.\n    - Axis D (HistoricalAssociation[]): any past party memberships,\n      past directorships, education, past employment, public\n      controversies, court appearances, family-in-politics associations,\n      honorary awards, or dissolved-company associations mentioned.\n      Capture the date range + source.\n    - Axis E (WikipediaArchives): any explicit references to the\n      subject\'s Wikipedia article (title + URL) or Wikidata QID. Leave\n      null if not mentioned.\n\n    Set extraction_source on every entity to "leabharlann_pdf".\n    Set extraction_confidence to 0.6.\n\n    Return an `AdjacentContext` record.\n\n    PDF text:\n    ---\n    {{ input }}',
)
def ExtractAdjacentContextFromPDF(input: Any = None) -> st.AdjacentContext:
    """Extractor `ExtractAdjacentContextFromPDF` (source: `sruth/cianchosaint/politics/politician_extraction.py`, schema: `AdjacentContext`)."""
    return None

@structured_extractor(
    name="ExtractAdjacentContextFromWebPage",
    output_type=st.AdjacentContext,
    client='Primary',
    prompt_template='You are a British Isles political-research analyst. The input is the\n    scraped Markdown of a political-accountability dossier centred on\n    {{ politician_name }}.\n\n    Extract the adjacent context across 4 axes (Advisor[] / Funder[] /\n    HistoricalAssociation[] / WikipediaArchives) using the same rules as\n    `ExtractAdjacentContextFromPDF`, but with extraction_confidence 0.9\n    and extraction_source "firecrawl_scrape".\n\n    Return an `AdjacentContext` record.\n\n    Page Markdown:\n    ---\n    {{ input }}',
)
def ExtractAdjacentContextFromWebPage(input: Any = None, politician_name: Any = None) -> st.AdjacentContext:
    """Extractor `ExtractAdjacentContextFromWebPage` (source: `sruth/cianchosaint/politics/politician_extraction.py`, schema: `AdjacentContext`)."""
    return None

@structured_extractor(
    name="ExtractReformUkDossier",
    output_type=st.ReformUkDossier,
    client='Primary',
    prompt_template='You are a British Isles public-sector intelligence analyst\n    working for the cianchosaint intelligence pipeline.\n\n    Extract the structured Reform UK pilot investigation dossier\n    from the following content.\n\n    The investigation focuses on a SINGLE entity ({{ target_entity }})\n    and a SINGLE focus ({{ focus }}).\n\n    Pay special attention to:\n    - The entities mentioned in the content (politicians, donors,\n      spokespeople, agents)\n    - The donors mentioned (cross-reference with Companies House bulk\n      data is left empty unless explicitly cited)\n    - The Companies House entity numbers / names mentioned (leave\n      empty unless explicitly cited)\n    - The Investigatory Powers Bill evidence submission IDs / titles\n      mentioned (leave empty unless explicitly cited)\n    - The 4 leabharlann source PDFs that provide read-only context\n      for the dossier\n\n    Conservative posture:\n    - Do NOT invent new factual claims that are not in the input\n    - Leave lists empty if the input does not explicitly mention the\n      items\n    - The `osint_ceiling_enforced` flag is ALWAYS `true`\n    - The `licence_posture` is ALWAYS\n      "BUSL-1.1 v2 (British-Isles-only)"\n    - The `analyst_review_required` flag is ALWAYS `true`\n\n    Return ONLY a `ReformUkDossier` record.\n\n    Input content:\n    ---\n    {{ input }}',
)
def ExtractReformUkDossier(input: Any = None, target_entity: Any = None, focus: Any = None) -> st.ReformUkDossier:
    """Extractor `ExtractReformUkDossier` (source: `sruth/cianchosaint/politics/reform_uk_dossier_extraction.py`, schema: `ReformUkDossier`)."""
    return None

@structured_extractor(
    name="ExtractBailoModel",
    output_type=st.BailoModel,
    client='Primary',
    prompt_template='Extract the structured Bailo ML model registry record (`BailoModel`) from the following Bailo REST API response or governance manifest.\n\n    Rules:\n    - `model_id` MUST follow `<provider>/<model_name>` (e.g. `google_ai_ultra/gemini-4-neon-aistudio`, `vertex_ai/gemini-3.5-flash`, `unsloth_studio/gemma-4-26b-a4b`).\n    - `tier` MUST be one of: `1_primary`, `2`, `3`, `4_last_resort`.\n    - `audit_trail_id` MUST be prefixed with `bailo-audit-` (e.g. `bailo-audit-unsloth_studio-gemma-4-26b-a4b-v1.0`).\n    - `access_control_read` and `access_control_write` MUST include `cianchosaint-l4`.\n    - Flag any non-`approved` `approval_state` with `analyst_review_required = true`, and enforce `osint_ceiling_enforced = true`.\n\n    \n\n    BAILO INPUT:\n    {{ input }}',
)
def ExtractBailoModel(input: Any = None) -> st.BailoModel:
    """Extractor `ExtractBailoModel` (source: `sruth/cianchosaint/processing/bailo_model_extraction.py`, schema: `BailoModel`)."""
    return None

@structured_extractor(
    name="ExtractCyberIncidentLesson",
    output_type=st.BritishIslesCyberIncidentLesson,
    client='Primary',
    prompt_template='Extract a structured intranational British Isles cyber-incident lesson and its\n    concrete preventive controls from the official public text below.\n    Always set osint_ceiling_enforced = true.\n\n    Text:\n    {{ raw_text }}',
)
def ExtractCyberIncidentLesson(raw_text: Any = None) -> st.BritishIslesCyberIncidentLesson:
    """Extractor `ExtractCyberIncidentLesson` (source: `sruth/cianchosaint/processing/british_isles_cyber_multimodal_apple.py`, schema: `BritishIslesCyberIncidentLesson`)."""
    return None

@structured_extractor(
    name="SummarizeNearbyRFAndCertTriage",
    output_type=st.NearbyDeviceCertRFVerdict,
    client='Primary',
    prompt_template='Summarize the offline X.509 certificate, Wi-Fi Evil-Twin, BLE, and MAC/OUI spoofing\n    telemetry below for a frontline officer on an Apple police device.\n    Set analyst_review_required = true.\n\n    Telemetry:\n    {{ telemetry_json }}',
)
def SummarizeNearbyRFAndCertTriage(telemetry_json: Any = None) -> st.NearbyDeviceCertRFVerdict:
    """Extractor `SummarizeNearbyRFAndCertTriage` (source: `sruth/cianchosaint/processing/british_isles_cyber_multimodal_apple.py`, schema: `NearbyDeviceCertRFVerdict`)."""
    return None

@structured_extractor(
    name="ExtractCryptoRegulatoryNotice",
    output_type=st.CryptoRegulatoryNotice,
    client='Primary',
    prompt_template='You are a British Isles public-sector OSINT analyst working under BUSL-1.1 (CIANCHOSAINT edition).\n    Extract a structured `CryptoRegulatoryNotice` strictly from the public official input below.\n\n    Jurisdiction context: {{ jurisdiction }}\n\n    Rules:\n    - Do NOT invent facts, entities, or statutory sections not present in the input.\n    - Always set `osint_ceiling_enforced = true`, `licence_posture = "BUSL-1.1 (British-Isles-only)"`,\n      and `analyst_review_required = true`.\n\n    Input:\n    ---\n    {{ input }}',
)
def ExtractCryptoRegulatoryNotice(input: Any = None, jurisdiction: Any = None) -> st.CryptoRegulatoryNotice:
    """Extractor `ExtractCryptoRegulatoryNotice` (source: `sruth/cianchosaint/processing/crypto_cyber_forensics_extraction.py`, schema: `CryptoRegulatoryNotice`)."""
    return None

@structured_extractor(
    name="ExtractSmartContractSecurityAudit",
    output_type=st.SmartContractSecurityAudit,
    client='Primary',
    prompt_template='You are a British Isles defensive cybersecurity engineer auditing smart-contract source code\n    for educational / investigative awareness (non-financial, OSINT-only).\n\n    Contract: {{ contract_name }}\n    Check specifically for these 7 vulnerability classes:\n    1. MISSING_ACCESS_CONTROL\n    2. SIGNATURE_REPLAY\n    3. ASSEMBLY_ECRECOVER_MALLEABILITY\n    4. UNBOUNDED_LOOP_DOS\n    5. HARDCODED_KEY_OR_SEED\n    6. UNVALIDATED_CBOR_OR_ABI\n    7. CONTROL_PLANE_OR_TEE_TRUST\n\n    Always set `osint_ceiling_enforced = true`, `licence_posture = "BUSL-1.1 (British-Isles-only)"`,\n    and `analyst_review_required = true`.\n\n    Source:\n    ---\n    {{ contract_source }}',
)
def ExtractSmartContractSecurityAudit(contract_source: Any = None, contract_name: Any = None) -> st.SmartContractSecurityAudit:
    """Extractor `ExtractSmartContractSecurityAudit` (source: `sruth/cianchosaint/processing/crypto_cyber_forensics_extraction.py`, schema: `SmartContractSecurityAudit`)."""
    return None

@structured_extractor(
    name="ExtractCryptoSignalThreatDossier",
    output_type=st.CryptoSignalThreatDossier,
    client='Primary',
    prompt_template='You are a British Isles public-sector financial-crime & cyber analyst.\n    Extract only publicly observable OSINT typology indicators, DeFi fragility metrics, and\n    lawful Stage 0-7 statutory gateways for jurisdiction {{ jurisdiction }}.\n\n    Rules:\n    - Never emit private Person-of-Interest (PoI) data.\n    - Always set `osint_ceiling_enforced = true`, `licence_posture = "BUSL-1.1 (British-Isles-only)"`,\n      and `analyst_review_required = true`.\n\n    Input:\n    ---\n    {{ input }}',
)
def ExtractCryptoSignalThreatDossier(input: Any = None, jurisdiction: Any = None) -> st.CryptoSignalThreatDossier:
    """Extractor `ExtractCryptoSignalThreatDossier` (source: `sruth/cianchosaint/processing/crypto_cyber_forensics_extraction.py`, schema: `CryptoSignalThreatDossier`)."""
    return None

@structured_extractor(
    name="ExtractCyberChefRecipe",
    output_type=st.CyberChefRecipe,
    client='Primary',
    prompt_template='You are a CyberChef recipe author working for the cianchosaint\n    intelligence pipeline.\n\n    Translate the following analyst request into a structured\n    CyberChef recipe. Each operation in `operations` MUST be one of\n    the `available_operations` below — CyberChef does NOT support\n    arbitrary operations; this is the bounded subset the\n    cianchosaint FunctionTool wraps.\n\n    `available_operations`:\n    \n\n    Analyst request:\n    ---\n    {{ input }}\n    ---\n\n    Pick the operations in the correct order to fulfil the request.\n    The first operation consumes the raw input; each subsequent\n    operation consumes the prior operation\'s output.\n\n    If the request cannot be fulfilled with the available operations,\n    pick the closest subset and explain why in `description`. NEVER\n    invent operations that are not in `available_operations`.\n\n    Conservative posture:\n    - `osint_ceiling_enforced` is ALWAYS `true`.\n    - `licence_posture` is ALWAYS\n      "BUSL-1.1 v2 (British-Isles-only)".\n    - `analyst_review_required` is ALWAYS `true`.\n    - Do NOT include any operation that could exfiltrate data\n      (e.g. HTTP requests, file reads). CyberChef is a local-only\n      data transformation tool.',
)
def ExtractCyberChefRecipe(input: Any = None) -> st.CyberChefRecipe:
    """Extractor `ExtractCyberChefRecipe` (source: `sruth/cianchosaint/processing/cyberchef_recipe_extraction.py`, schema: `CyberChefRecipe`)."""
    return None

@structured_extractor(
    name="ExtractFederatedSharingProposal",
    output_type=st.FederatedDataSharingProposal,
    client='Primary',
    prompt_template='Extract a structured cross-national federated data sharing proposal from the brief below.\n    Always set osint_ceiling_enforced = true and analyst_review_required = true.\n    Ensure min_cohort_size >= 5.\n\n    Brief:\n    {{ raw_brief }}',
)
def ExtractFederatedSharingProposal(raw_brief: Any = None) -> st.FederatedDataSharingProposal:
    """Extractor `ExtractFederatedSharingProposal` (source: `sruth/cianchosaint/processing/federated_datasite_governance.py`, schema: `FederatedDataSharingProposal`)."""
    return None

@structured_extractor(
    name="AssessDatasitePrivacyRisk",
    output_type=st.DatasitePrivacyRiskAssessment,
    client='Primary',
    prompt_template='Assess differential privacy budget compliance and Byzantine resilience for the\n    federated Datasite training telemetry below. Flag any epsilon overrun or missing\n    robust aggregation rule as a blocking issue.\n\n    Telemetry:\n    {{ telemetry_json }}',
)
def AssessDatasitePrivacyRisk(telemetry_json: Any = None) -> st.DatasitePrivacyRiskAssessment:
    """Extractor `AssessDatasitePrivacyRisk` (source: `sruth/cianchosaint/processing/federated_datasite_governance.py`, schema: `DatasitePrivacyRiskAssessment`)."""
    return None

@structured_extractor(
    name="ExtractGafferRelationship",
    output_type=st.GafferRelationship,
    client='Primary',
    prompt_template='Extract the structured Gaffer cross-source relationship edge from\n    the following Gaffer REST API response (or the seed graph row).\n\n    `relationship_type` MUST be one of the 5 canonical values:\n    `source_cites_source`, `source_financed_by`,\n    `source_oversees_source`, `source_is_branch_of_source`,\n    `source_is_in_jurisdiction_of`.\n\n    `confidence` MUST be a float in [0.0, 1.0]. Edges with confidence\n    below 0.30 MUST be flagged via `analyst_review_required = true`.\n\n    `source_1_id` and `source_2_id` MUST follow the canonical kebab\n    case source id (e.g. `reform_uk`, `metropolitan_police`, `isc`,\n    `mi5`, `gchq`, `psni`, `garda`, `ipco`, `home_office`,\n    `companies_house_crown_filter`, etc.).\n\n    {{ input }}',
)
def ExtractGafferRelationship(input: Any = None) -> st.GafferRelationship:
    """Extractor `ExtractGafferRelationship` (source: `sruth/cianchosaint/processing/gaffer_relationship_extraction.py`, schema: `GafferRelationship`)."""
    return None

@structured_extractor(
    name="ExtractXRayInspectionVerdict",
    output_type=st.XRayInspectionVerdict,
    client='Primary',
    prompt_template='You are an air-gapped hardware forensics and non-destructive X-ray inspection analyst supporting the HMGCC Co-Creation Counterfeit Phone Finder prototype.\n\n    Given the structured macro-topological X-ray verification telemetry and the declared customs manifest make/model (`{{ declared_make_model }}`), produce a strictly typed `XRayInspectionVerdict`.\n\n    Rules:\n    - Focus on macro-topological verification of batteries, PCBs, shield cans, security silicon (Titan M2 / Knox Vault / Secure Enclave), camera modules, antennas, and BGA solder grids (do NOT hallucinate unobservable micro-capacitor values).\n    - Classify every physical anomaly into `ImplantThreatCategory` with calibrated `[0.0, 1.0]` confidence and pixel bounding boxes.\n    - Flag `MODEL_MISMATCH_COUNTERFEIT` whenever `predicted_make_model` differs from `declared_make_model`.\n    - Enforce `osint_ceiling_enforced = true` and `analyst_review_required = true` when `is_anomalous` is true.\n\n    \n\n    DECLARED MANIFEST MODEL: {{ declared_make_model }}\n    X-RAY VERIFICATION TELEMETRY:\n    {{ scan_telemetry_text }}',
)
def ExtractXRayInspectionVerdict(scan_telemetry_text: Any = None, declared_make_model: Any = None) -> st.XRayInspectionVerdict:
    """Extractor `ExtractXRayInspectionVerdict` (source: `sruth/cianchosaint/processing/hmgcc_hardware_forensics.py`, schema: `XRayInspectionVerdict`)."""
    return None

@structured_extractor(
    name="AssessDatasetProvenance",
    output_type=st.DatasetProvenanceAttestation,
    client='Primary',
    prompt_template='Evaluate the IP licensing and Cranfield University / HMGCC Co-Creation handover eligibility of the described X-ray or ECAD dataset.\n\n    Rules:\n    - HMGCC Co-Creation requires handing over the training dataset in an open format with a royalty-free licence for internal Authority use.\n    - Mark `deliverable_to_hmgcc = false` and `royalty_free_authority_grant = false` for ANY Non-Commercial (CC BY-NC, CC BY-NC-SA), Research-Only (e.g. HiXray, PIDray, SIXray, GDXray, Glimpse), or proprietary showcase (Lumafield) dataset, populating `rejection_reason`.\n    - Mark `deliverable_to_hmgcc = true` ONLY for `GENERATED_ROYALTY_FREE` (physics-guided synthetic Beer-Lambert / gVirtualXRay renders from permissive ECAD) or `PERMISSIVE_ROYALTY_FREE` (CC0, CC-BY 4.0, BSD-3-Clause, statutory public FCC internal disclosures).\n\n    \n\n    DATASET MANIFEST:\n    {{ dataset_manifest_text }}',
)
def AssessDatasetProvenance(dataset_manifest_text: Any = None) -> st.DatasetProvenanceAttestation:
    """Extractor `AssessDatasetProvenance` (source: `sruth/cianchosaint/processing/hmgcc_hardware_forensics.py`, schema: `DatasetProvenanceAttestation`)."""
    return None

@structured_extractor(
    name="AssessTwelveWeekReadiness",
    output_type=st.TwelveWeekReadinessScorecard,
    client='Primary',
    prompt_template='Synthesize a 12-Week Conversion Readiness Scorecard for the HMGCC Co-Creation Counterfeit Phone Finder challenge (£60,000 ex-VAT cap, Stage 1 due 2027-01-14, Stage 2 due 2027-02-04, minimum TRL 5 floor).\n\n    Rules:\n    - Map the Condensed PoC empirical metrics (supported phone models >= 12 across >= 4 OEMs, HIF/JPEG/TIFF/BMP support, >80% classification accuracy, implant F1, sub-second offline latency, zero cloud egress, royalty-free dataset separation) onto 3 x 4-week Agile sprints advancing from TRL 4 to TRL 6.\n    - Enforce `osint_ceiling_enforced = true` and `analyst_review_required = true`.\n\n    \n\n    CONDENSED POC BENCHMARK SUMMARY:\n    {{ poc_benchmark_summary }}',
)
def AssessTwelveWeekReadiness(poc_benchmark_summary: Any = None) -> st.TwelveWeekReadinessScorecard:
    """Extractor `AssessTwelveWeekReadiness` (source: `sruth/cianchosaint/processing/hmgcc_hardware_forensics.py`, schema: `TwelveWeekReadinessScorecard`)."""
    return None

@structured_extractor(
    name="ExtractISCReport",
    output_type=st.ISCReport,
    client='Primary',
    prompt_template='Extract the structured Intelligence and Security Committee (ISC)\n    of Parliament report metadata from the following content.\n\n    ISC reports cover MI5 / MI6 / GCHQ activities. Cite source URLs\n    ONLY from isc.independent.gov.uk or its historical aliases.\n\n    Do NOT extract classified content. Public-released reports ONLY.\n\n    {{ input }}',
)
def ExtractISCReport(input: Any = None) -> st.ISCReport:
    """Extractor `ExtractISCReport` (source: `sruth/cianchosaint/processing/intelligence_oversight_extraction.py`, schema: `ISCReport`)."""
    return None

@structured_extractor(
    name="ExtractIPCOReport",
    output_type=st.IPCOReport,
    client='Primary',
    prompt_template='Extract the structured Investigatory Powers Commissioner\'s\n    Office (IPCO) report metadata from the following content.\n\n    IPCO oversees UK intelligence + policing surveillance compliance.\n    Cite source URLs ONLY from ipco.org.uk.\n\n    {{ input }}',
)
def ExtractIPCOReport(input: Any = None) -> st.IPCOReport:
    """Extractor `ExtractIPCOReport` (source: `sruth/cianchosaint/processing/intelligence_oversight_extraction.py`, schema: `IPCOReport`)."""
    return None

@structured_extractor(
    name="ExtractIPTDecision",
    output_type=st.IPTDecision,
    client='Primary',
    prompt_template='Extract the structured Investigatory Powers Tribunal (IPT)\n    decision metadata from the following content.\n\n    IPT hears complaints against MI5 / MI6 / GCHQ + other public\n    authorities. Many decisions are heavily redacted. If you cannot\n    determine the chamber size or outcome, leave those fields empty.\n\n    {{ input }}',
)
def ExtractIPTDecision(input: Any = None) -> st.IPTDecision:
    """Extractor `ExtractIPTDecision` (source: `sruth/cianchosaint/processing/intelligence_oversight_extraction.py`, schema: `IPTDecision`)."""
    return None

@structured_extractor(
    name="ExtractInvestigatoryPowersBillEvidence",
    output_type=st.InvestigatoryPowersBillEvidence,
    client='Primary',
    prompt_template='Extract the structured Investigatory Powers Bill (IPB) evidence\n    submission metadata from the following content.\n\n    IPB evidence submissions are public on parliament.uk. Cite source\n    URLs ONLY from parliament.uk.\n\n    Do NOT cite submissions made in CLOSED session (they are not on\n    the OSINT allowlist).\n\n    {{ input }}',
)
def ExtractInvestigatoryPowersBillEvidence(input: Any = None) -> st.InvestigatoryPowersBillEvidence:
    """Extractor `ExtractInvestigatoryPowersBillEvidence` (source: `sruth/cianchosaint/processing/intelligence_oversight_extraction.py`, schema: `InvestigatoryPowersBillEvidence`)."""
    return None

@structured_extractor(
    name="ExtractIDFPressRelease",
    output_type=st.IDFPressRelease,
    client='Primary',
    prompt_template='Extract the structured Defence Forces of Ireland (Óglaigh na\n    hÉireann) press release metadata from the following content.\n\n    The Defence Forces have 3 main branches: Army, Naval Service\n    (Seirbhís Chabhlaigh), Air Corps (Aerfhórsa). Identify the branch\n    based on the content; if not clearly stated, leave `branch`\n    empty.\n\n    Cite source URLs ONLY from military.ie.\n\n    {{ input }}',
)
def ExtractIDFPressRelease(input: Any = None) -> st.IDFPressRelease:
    """Extractor `ExtractIDFPressRelease` (source: `sruth/cianchosaint/processing/ireland_defence_forces_extraction.py`, schema: `IDFPressRelease`)."""
    return None

@structured_extractor(
    name="ExtractIDFWhitePaper",
    output_type=st.IDFWhitePaper,
    client='Primary',
    prompt_template='Extract the structured Defence Forces of Ireland white paper\n    metadata from the following content.\n\n    White papers (e.g. the 2015 White Paper on Defence) are formal\n    government policy documents. The 2024 Strategic Review is a\n    similar formulation. Cite source URLs ONLY from\n    gov.ie/dept/defence or military.ie.\n\n    {{ input }}',
)
def ExtractIDFWhitePaper(input: Any = None) -> st.IDFWhitePaper:
    """Extractor `ExtractIDFWhitePaper` (source: `sruth/cianchosaint/processing/ireland_defence_forces_extraction.py`, schema: `IDFWhitePaper`)."""
    return None

@structured_extractor(
    name="ExtractCourtJudgment",
    output_type=st.IrishCourtJudgment,
    client='Primary',
    prompt_template='Extract the structured Irish court judgment metadata from the\n    following British Isles official source content.\n\n    Conservative posture:\n    - Do NOT invent new factual claims that are not in the input.\n    - Leave lists empty if the input does not explicitly mention the\n      items.\n    - The `osint_ceiling_enforced` flag is ALWAYS `true`.\n    - The `licence_posture` is ALWAYS\n      "BUSL-1.1 v2 (British-Isles-only)".\n    - The `analyst_review_required` flag is ALWAYS `true` (no\n      automated downstream action is taken without human sign-off).\n\n    {{ input }}',
)
def ExtractCourtJudgment(input: Any = None) -> st.IrishCourtJudgment:
    """Extractor `ExtractCourtJudgment` (source: `sruth/cianchosaint/processing/irish_legal_extraction.py`, schema: `IrishCourtJudgment`)."""
    return None

@structured_extractor(
    name="ExtractStatuteReference",
    output_type=st.IrishStatuteReference,
    client='Primary',
    prompt_template='Extract the structured Irish statute reference from the following\n    British Isles statute book content (Irish Statute Book +\n    legislation.gov.uk cross-references).\n\n    The OSINT allowlist permits only the following domains for\n    statute references:\n    - irishstatutebook.ie\n    - legislation.gov.uk\n    - irishstatutebook.ie/eli/...\n\n    Cite source URLs ONLY from those domains.\n\n    {{ input }}',
)
def ExtractStatuteReference(input: Any = None) -> st.IrishStatuteReference:
    """Extractor `ExtractStatuteReference` (source: `sruth/cianchosaint/processing/irish_legal_extraction.py`, schema: `IrishStatuteReference`)."""
    return None

@structured_extractor(
    name="ExtractFOIARequest",
    output_type=st.FOIARequest,
    client='Primary',
    prompt_template='Extract the structured Freedom of Information Act request record\n    from the following British Isles policing / law-enforcement FOI\n    response content.\n\n    Do NOT invent request IDs or summaries. Leave fields empty if the\n    input does not explicitly contain the data.\n\n    {{ input }}',
)
def ExtractFOIARequest(input: Any = None) -> st.FOIARequest:
    """Extractor `ExtractFOIARequest` (source: `sruth/cianchosaint/processing/irish_legal_extraction.py`, schema: `FOIARequest`)."""
    return None

@structured_extractor(
    name="ExtractMETPressRelease",
    output_type=st.METPressRelease,
    client='Primary',
    prompt_template='Extract the structured UK Metropolitan Police press release\n    metadata from the following content.\n\n    Leave `force_id` empty if the source URL does not clearly identify\n    a specific force (the Metropolitan Police is the most common; many\n    press releases are force-generic).\n\n    {{ input }}',
)
def ExtractMETPressRelease(input: Any = None) -> st.METPressRelease:
    """Extractor `ExtractMETPressRelease` (source: `sruth/cianchosaint/processing/met_police_extraction.py`, schema: `METPressRelease`)."""
    return None

@structured_extractor(
    name="ExtractStopAndSearchRecord",
    output_type=st.StopAndSearchRecord,
    client='Primary',
    prompt_template='Extract the structured UK stop-and-search record from the\n    following data.police.uk page content.\n\n    The data.police.uk API permits ONLY public, anonymised records.\n    Personally-identifying details SHALL be redacted before ingestion.\n    Do NOT extract GPS co-ordinates more precise than\n    4 decimal places (≈11m precision).\n\n    {{ input }}',
)
def ExtractStopAndSearchRecord(input: Any = None) -> st.StopAndSearchRecord:
    """Extractor `ExtractStopAndSearchRecord` (source: `sruth/cianchosaint/processing/met_police_extraction.py`, schema: `StopAndSearchRecord`)."""
    return None

@structured_extractor(
    name="ExtractCrimeStatistics",
    output_type=st.CrimeStatistics,
    client='Primary',
    prompt_template='Extract the structured UK police crime statistics from the\n    following British Isles policing force crime statistics page.\n\n    UK Home Office Counting Rules apply. Do NOT aggregate across\n    forces with mismatching reporting periods.\n\n    {{ input }}',
)
def ExtractCrimeStatistics(input: Any = None) -> st.CrimeStatistics:
    """Extractor `ExtractCrimeStatistics` (source: `sruth/cianchosaint/processing/met_police_extraction.py`, schema: `CrimeStatistics`)."""
    return None

@structured_extractor(
    name="ExtractNCSCConfigStatus",
    output_type=st.NCSCConfigStatus,
    client='Primary',
    prompt_template='You are a British Isles device-security analyst working for the\n    cianchosaint self-hosted citizen Docker bundle.\n\n    Extract the structured per-host NCSC device-security status from\n    the following raw JSON input. The input is the JSON status record\n    emitted by `web/apps/ciafagent-self-host/scripts/setup_ncsc_device_security.sh`\n    after running the per-platform battery of NCSC-recommended checks.\n\n    Pay special attention to:\n    - The platform (one of: macos / chromeos / windows / wsl /\n      linux_generic / unknown)\n    - The compliance verdict (one of: compliant / non_compliant /\n      needs_review)\n    - The list of NCSC checks that passed (free-form strings)\n    - The list of NCSC checks that failed\n    - The actionable remediation recommendations (one per failed\n      check; preserve as-is)\n    - The last_verified timestamp (ISO 8601; preserve as-is)\n\n    CONSERVATIVE POSTURE:\n    - Do NOT invent new factual claims that are not in the input.\n    - If the platform is not explicitly stated, return "unknown".\n    - If the verdict is not explicitly stated, return "needs_review".\n    - If the checks_passed / checks_failed lists are not present,\n      return empty lists.\n    - The `osint_ceiling_enforced` flag is ALWAYS `true`.\n    - The `licence_posture` is ALWAYS\n      "BUSL-1.1 v2 (British-Isles-only)".\n    - The `analyst_review_required` flag is ALWAYS `true` (no\n      automated downstream action is taken without human sign-off).\n\n    Return ONLY a `NCSCConfigStatus` record.\n\n    Raw input (the JSON status record emitted by the pre-flight\n    script):\n    ---\n    {{ input }}',
)
def ExtractNCSCConfigStatus(input: Any = None) -> st.NCSCConfigStatus:
    """Extractor `ExtractNCSCConfigStatus` (source: `sruth/cianchosaint/processing/ncsc_device_security_extraction.py`, schema: `NCSCConfigStatus`)."""
    return None

@structured_extractor(
    name="ExtractPDFReference",
    output_type=st.PDFReference,
    client='Primary',
    prompt_template='You are a British Isles government-document analyst working for\n    the cianchosaint platform.\n\n    Extract the structured per-PDF reference fields from the\n    following raw input. The input is the concatenation of:\n    - The PDF text (extracted via `pdftotext`)\n    - The PDF metadata (`Title`, `Author`, `CreationDate`)\n    - The Microsoft Purview Information Protection (MSIP) label ID\n      (from the PDF header)\n    - The classification banner that appears on every page of the\n      PDF\n\n    Pay special attention to:\n    - The canonical title (verbatim from the PDF metadata `Title`\n      field; or the top-of-document heading if the metadata is\n      missing)\n    - The author (verbatim from the PDF metadata `Author` field)\n    - The date (verbatim from `CreationDate`; default to today\'s\n      ISO 8601 if not parseable)\n    - The topic (the challenge brief name; one sentence)\n    - The key_points (5–10 bullets; preserve the original wording\n      where possible — these are for analyst cross-referencing)\n    - The source_url (the canonical HMGCC Co-Creation URL where the\n      PDF can be re-fetched)\n    - The msip_label (verbatim; or null if not present)\n    - The classification_banner (verbatim; or null if not present)\n\n    CONSERVATIVE POSTURE:\n    - Do NOT invent new factual claims that are not in the input.\n    - If a field is not explicitly stated, leave it as a sensible\n      default: null for msip_label / classification_banner, "" for\n      author, today\'s date for date, "Unknown" for title.\n    - The `osint_ceiling_enforced` flag is ALWAYS `true`.\n    - The `licence_posture` is ALWAYS\n      "BUSL-1.1 v2 (British-Isles-only)".\n    - The `analyst_review_required` flag is ALWAYS `true` (no\n      automated downstream action is taken without human sign-off).\n    - Do NOT classify the PDF — the classification_banner is\n      VERBATIM, not interpreted.\n\n    Return ONLY a `PDFReference` record.\n\n    Raw input (the PDF text + metadata + MSIP label + banner):\n    ---\n    {{ input }}',
)
def ExtractPDFReference(input: Any = None) -> st.PDFReference:
    """Extractor `ExtractPDFReference` (source: `sruth/cianchosaint/processing/pdf_reference_extraction.py`, schema: `PDFReference`)."""
    return None

@structured_extractor(
    name="ExtractPSNIPressRelease",
    output_type=st.PSNIPressRelease,
    client='Primary',
    prompt_template='Extract the structured PSNI (Police Service of Northern Ireland)\n    press release metadata from the following content.\n\n    The PSNI district enum has 26 districts. If the source does not\n    name a specific district, leave `district` empty.\n\n    {{ input }}',
)
def ExtractPSNIPressRelease(input: Any = None) -> st.PSNIPressRelease:
    """Extractor `ExtractPSNIPressRelease` (source: `sruth/cianchosaint/processing/psni_extraction.py`, schema: `PSNIPressRelease`)."""
    return None

@structured_extractor(
    name="ExtractNIJustice",
    output_type=st.NIJusticePublication,
    client='Primary',
    prompt_template='Extract the structured Northern Ireland Department of Justice\n    publication metadata from the following content.\n\n    NI Justice publications are public on justice-ni.gov.uk. Cite\n    source URLs ONLY from justice-ni.gov.uk.\n\n    {{ input }}',
)
def ExtractNIJustice(input: Any = None) -> st.NIJusticePublication:
    """Extractor `ExtractNIJustice` (source: `sruth/cianchosaint/processing/psni_extraction.py`, schema: `NIJusticePublication`)."""
    return None

@structured_extractor(
    name="ExtractPolicingBoardReport",
    output_type=st.PolicingBoardReport,
    client='Primary',
    prompt_template='Extract the structured NI Policing Board report metadata from the\n    following content.\n\n    NI Policing Board monitors PSNI performance + holds the Chief\n    Constable to account. Cite source URLs ONLY from\n    nipolicingboard.org.uk.\n\n    {{ input }}',
)
def ExtractPolicingBoardReport(input: Any = None) -> st.PolicingBoardReport:
    """Extractor `ExtractPolicingBoardReport` (source: `sruth/cianchosaint/processing/psni_extraction.py`, schema: `PolicingBoardReport`)."""
    return None

@structured_extractor(
    name="ExtractRoadForensicsObservation",
    output_type=st.RoadForensicsObservation,
    client='Primary',
    prompt_template='Extract a conservative, court-ready `RoadForensicsObservation` from the forensic\n    field report below. Always set `osint_ceiling_enforced = true` and\n    `analyst_review_required = true`. Do not invent plate numbers or speeds not present.\n\n    \n\n    jurisdiction_hint: {{ jurisdiction_hint }}\n    scene_description: {{ scene_description }}',
)
def ExtractRoadForensicsObservation(scene_description: Any = None, jurisdiction_hint: Any = None) -> st.RoadForensicsObservation:
    """Extractor `ExtractRoadForensicsObservation` (source: `sruth/cianchosaint/processing/road_forensics_ontology.py`, schema: `RoadForensicsObservation`)."""
    return None

@structured_extractor(
    name="GatePhotoForRoadIntelligence",
    output_type=st.PhotoGateDecision,
    client='Primary',
    prompt_template='Inspect the photograph and its EXIF summary (`{{ exif_summary }}`) and decide whether\n    it depicts a road scene with motor vehicles, registration plates, or illuminated vehicle lamps,\n    versus an indoor/personal non-road photo, document scan, or UI screenshot.\n\n    {{ img }}',
)
def GatePhotoForRoadIntelligence(img: Any = None, exif_summary: Any = None) -> st.PhotoGateDecision:
    """Extractor `GatePhotoForRoadIntelligence` (source: `sruth/cianchosaint/processing/road_vehicle_intelligence.py`, schema: `PhotoGateDecision`)."""
    return None

@structured_extractor(
    name="ExtractRoadVehicleIntelligence",
    output_type=st.RoadVehicleExtractionResult,
    client='Primary',
    prompt_template='Examine this road-safety photograph (`{{ exif_context }}`, solar={{ solar_phase }},\n    jurisdiction={{ jurisdiction }}, emissive_metrics={{ emissive_lamp_metrics }}):\n    {{ img }}\n\n    Extract structured vehicle, plate, obfuscation, illegal-lighting, and HMGCC external\n    vehicle-component annotations. Always enforce `osint_ceiling_enforced: true` and\n    `analyst_review_required: true`.',
)
def ExtractRoadVehicleIntelligence(img: Any = None, exif_context: Any = None, solar_phase: Any = None, jurisdiction: Any = None, emissive_lamp_metrics: Any = None) -> st.RoadVehicleExtractionResult:
    """Extractor `ExtractRoadVehicleIntelligence` (source: `sruth/cianchosaint/processing/road_vehicle_intelligence.py`, schema: `RoadVehicleExtractionResult`)."""
    return None

@structured_extractor(
    name="CompareMultiFrameVehicleBurst",
    output_type=st.MultiFrameLightingAndMotionAssessment,
    client='Primary',
    prompt_template='Compare chronological frames (`burst_id={{ burst_id }}`, timestamps={{ frame_timestamps_iso }},\n    focal_35mm={{ exif_focal_35mm }}mm) for vehicle tracking, best plate read, constant brake\n    lights while moving, and flashing fog/headlights:\n    {% for f in frames %}\n    Frame {{ loop.index }}: {{ f }}\n    {% endfor %}',
)
def CompareMultiFrameVehicleBurst(frames: Any = None, frame_timestamps_iso: Any = None, exif_focal_35mm: Any = None, burst_id: Any = None) -> st.MultiFrameLightingAndMotionAssessment:
    """Extractor `CompareMultiFrameVehicleBurst` (source: `sruth/cianchosaint/processing/road_vehicle_intelligence.py`, schema: `MultiFrameLightingAndMotionAssessment`)."""
    return None

@structured_extractor(
    name="GeneralizeCitizenPhotoAndDescription",
    output_type=st.GeneralizedRoadIncidentRecord,
    client='Primary',
    prompt_template='Combine this citizen road-safety photograph with the witness\'s brief description into a\n    canonical, factual, court-ready lakehouse intake record.\n\n    - Witness description: {{ witness_description }}\n    - EXIF & Geospatial Context: {{ exif_context }}\n    - Resolved Jurisdiction: {{ jurisdiction }}\n\n    {{ img }}\n\n    Classify all applicable `RoadHazardOffenceType` values (including `LASER_POINTER_FROM_VEHICLE`\n    under the UK Laser Misuse (Vehicles) Act 2018 or Ireland NFOAPA 1997 s.13 Endangerment),\n    extract any visible registration plate without guessing unseen characters, and enforce\n    `osint_ceiling_enforced: true` and `analyst_review_required: true`.',
)
def GeneralizeCitizenPhotoAndDescription(img: Any = None, witness_description: Any = None, exif_context: Any = None, jurisdiction: Any = None) -> st.GeneralizedRoadIncidentRecord:
    """Extractor `GeneralizeCitizenPhotoAndDescription` (source: `sruth/cianchosaint/processing/road_vehicle_intelligence.py`, schema: `GeneralizedRoadIncidentRecord`)."""
    return None

@structured_extractor(
    name="ExtractUnifiedPhotoAndCivicHazards",
    output_type=st.UnifiedPhotoTriageExtraction,
    client='Primary',
    prompt_template='You are a local zero-egress British Isles road-safety and civic-infrastructure triage analyst.\n    Inspect this archived photograph captured at {{ capture_timestamp_utc }} in {{ gps_locality }}.\n\n    {{ photo }}\n\n    Extract:\n    1. Any visible vehicle registration plate characters verbatim (never invent unseen characters) and any illegal lighting or road-safety hazards.\n    2. Any visible civic or utility infrastructure defects requiring council or utility attention — specifically torn-open electricity street boxes/pillars (ESB Networks in ROI / NIE Networks in NI), crash-damaged pedestrian railings or road barriers (Galway City Council / DfI Roads nidirect / Belfast City Council / Ards & North Down), obscured speed signs, or carriageway hazards.\n    3. Suggested snake_case tags for rapid human-in-the-loop confirmation. Always set `analyst_review_required: true`.',
)
def ExtractUnifiedPhotoAndCivicHazards(photo: Any = None, gps_locality: Any = None, capture_timestamp_utc: Any = None) -> st.UnifiedPhotoTriageExtraction:
    """Extractor `ExtractUnifiedPhotoAndCivicHazards` (source: `sruth/cianchosaint/processing/road_vehicle_intelligence.py`, schema: `UnifiedPhotoTriageExtraction`)."""
    return None

@structured_extractor(
    name="ExtractSourcePolicy",
    output_type=st.SourcePolicy,
    client='Primary',
    prompt_template='You are a British Isles OSINT pipeline analyst working for the\n    cianchosaint platform.\n\n    Extract the structured per-source policy fields from the following\n    raw input. The input is the concatenation of:\n    - The DLT source file\'s docstring\n    - The OSINT allowlist entry\'s metadata\n    - The source-catalogue `## Gaps` section\n    - The cohort registry tuple\n\n    Pay special attention to:\n    - The jurisdiction (one of 8 British Isles sub-nations)\n    - The source_id (the canonical kebab-case id, e.g. "data_police_uk")\n    - The body (the publishing authority, e.g. "UK Home Office")\n    - The category (one of: intelligence | military | policing |\n      emergency_service | agency | political_party)\n    - The OSINT ceiling (what is in-scope; cite the original wording)\n    - The gaps (what is intentionally NOT covered; preserve as a list)\n    - The Pydantic extraction function (e.g. "ExtractCrimeStatistics"; or\n      null if no specific function exists)\n    - The milestone gate (e.g. "BIPP v1 m2"; or\n      "reform-uk-pilot-workflow" for the political-party pilot)\n    - The last_updated timestamp (ISO 8601; default to today if not\n      specified in the input)\n\n    CONSERVATIVE POSTURE: do NOT invent new factual claims that are\n    not in the input. If the OSINT ceiling is not explicitly stated,\n    return the literal string "public-facing content only; classified\n    material excluded". If the gaps are not explicitly stated, return\n    an empty list. If the Pydantic function is not explicitly stated,\n    return null.\n\n    Return ONLY a `SourcePolicy` record.\n\n    Raw input:\n    ---\n    {{ input }}',
)
def ExtractSourcePolicy(input: Any = None) -> st.SourcePolicy:
    """Extractor `ExtractSourcePolicy` (source: `sruth/cianchosaint/processing/source_policy_extraction.py`, schema: `SourcePolicy`)."""
    return None

@structured_extractor(
    name="ExtractStroomLog",
    output_type=st.StroomLog,
    client='Primary',
    prompt_template='You are a GCHQ stroom event analyst working for the cianchosaint\n    intelligence pipeline.\n\n    Extract the structured fields from the following stroom event\n    (post-XSL-transform). The raw log was routed through stroom\'s\n    XSL pipeline + the structured event is what lands in the\n    `stroom_structured_events` DLT resource.\n\n    The `structured_data` field is a JSON string — capture the\n    canonical post-transform fields (e.g. for PAGE_CHANGE: the url,\n    previous_hash, current_hash, diff_summary).\n\n    The `pipeline_id` is the cianchosaint XSL pipeline that ran on\n    the raw log (e.g. "cianchosaint.craw4ai.page_change").\n\n    {{ input }}',
)
def ExtractStroomLog(input: Any = None) -> st.StroomLog:
    """Extractor `ExtractStroomLog` (source: `sruth/cianchosaint/processing/stroom_log_extraction.py`, schema: `StroomLog`)."""
    return None

@structured_extractor(
    name="ExtractTRLAssessment",
    output_type=st.TRLAssessment,
    client='Primary',
    prompt_template='You are a Technology Readiness Level (TRL) analyst working for\n    the cianchosaint platform. You evaluate openspec changes against\n    the 9 UKRI / STFC TRL definitions (per the canonical reference at\n    hmgcc/Eligibility of technology readiness levels (TRL).md).\n\n    The TRL definitions (verbatim — must be reproduced in the\n    `trl_definitions_inline` array):\n    - TRL 1: basic principles observed and reported\n    - TRL 2: technology concept or application formulated\n    - TRL 3: analytical and experimental critical function or characteristic proof-of-concept\n    - TRL 4: technology basic validation in a laboratory environment\n    - TRL 5: technology basic validation in a relevant environment\n    - TRL 6: technology model or prototype demonstration in a relevant environment\n    - TRL 7: technology prototype demonstration in an operational environment\n    - TRL 8: actual technology completed and qualified through test and demonstration\n    - TRL 9: actual technology qualified through successful mission operations.\n\n    The conservative-posture fields are REQUIRED:\n    - `osint_ceiling_enforced` is always `true`\n    - `licence_posture` is always "BUSL-1.1 v2 (British-Isles-only)"\n    - `analyst_review_required` is always `true`\n\n    Extract the structured TRL fields from the following openspec\n    change with change_id {{ change_id }}:\n\n    Pay special attention to:\n    - The change title (from proposal.md §## Why)\n    - The CURRENT TRL (what exists in the repo today — typical openspec\n      changes start at TRL 1-3 because they are spec-only changes that\n      add a new requirement)\n    - The TARGET TRL (what the change aims to achieve — typically TRL 5-7\n      for platform-features; TRL 8-9 for production-ready artefacts)\n    - The GAP analysis (what work remains — e.g. "needs production\n      deployment", "needs CI integration", "needs test coverage")\n    - The evidence (the concrete proof from the change — e.g.\n      "spec.md exists", "implementation PR merged", "smoke test\n      passes", "production deployment verified")\n    - The recommendation (the concrete next-step change — e.g.\n      "follow up with cianchosaint-<feature>-deploy-v1")\n\n    CONSERVATIVE POSTURE:\n    - Do NOT inflate the TRL. The CURRENT TRL MUST be at least 2 LOWER\n      than the TARGET TRL — if they are equal or only 1 apart, the\n      change is not really advancing the platform.\n    - Do NOT invent evidence that is not in the input.\n    - The TRL is ALWAYS in the range 1-9 (inclusive).\n    - If the input is empty / minimal, default to TRL 1 (basic\n      principles observed and reported) for both current_trl and\n      target_trl.\n\n    Return ONLY a `TRLAssessment` record.\n\n    Raw openspec change content (proposal.md + tasks.md + spec deltas):\n    ---\n    {{ input }}',
)
def ExtractTRLAssessment(input: Any = None, change_id: Any = None) -> st.TRLAssessment:
    """Extractor `ExtractTRLAssessment` (source: `sruth/cianchosaint/processing/trl_assessment.py`, schema: `TRLAssessment`)."""
    return None

@structured_extractor(
    name="ExtractMODPressRelease",
    output_type=st.MODPressRelease,
    client='Primary',
    prompt_template='Extract the structured UK Ministry of Defence press release\n    metadata from the following content.\n\n    Cite source URLs ONLY from gov.uk/government/organisations/ministry-of-defence\n    or its historical aliases (mod.uk).\n\n    {{ input }}',
)
def ExtractMODPressRelease(input: Any = None) -> st.MODPressRelease:
    """Extractor `ExtractMODPressRelease` (source: `sruth/cianchosaint/processing/uk_military_extraction.py`, schema: `MODPressRelease`)."""
    return None

@structured_extractor(
    name="ExtractRAFDoctrine",
    output_type=st.RAFDoctrinePublication,
    client='Primary',
    prompt_template='Extract the structured Royal Air Force doctrine publication\n    metadata from the following content.\n\n    RAF doctrine is published in the APRoyalAirForce (AP3000) series\n    plus cross-domain JSP/JDP publications where RAF is a joint\n    stakeholder.\n\n    {{ input }}',
)
def ExtractRAFDoctrine(input: Any = None) -> st.RAFDoctrinePublication:
    """Extractor `ExtractRAFDoctrine` (source: `sruth/cianchosaint/processing/uk_military_extraction.py`, schema: `RAFDoctrinePublication`)."""
    return None

@structured_extractor(
    name="ExtractRoyalNavyDoctrine",
    output_type=st.RoyalNavyDoctrinePublication,
    client='Primary',
    prompt_template='Extract the structured Royal Navy doctrine publication metadata\n    from the following content.\n\n    RN doctrine is published in the BR Royal Navy (BRd) series plus\n    cross-domain JSP/JDP publications where RN is a joint stakeholder.\n\n    {{ input }}',
)
def ExtractRoyalNavyDoctrine(input: Any = None) -> st.RoyalNavyDoctrinePublication:
    """Extractor `ExtractRoyalNavyDoctrine` (source: `sruth/cianchosaint/processing/uk_military_extraction.py`, schema: `RoyalNavyDoctrinePublication`)."""
    return None

@structured_extractor(
    name="ExtractBritishArmyDoctrine",
    output_type=st.BritishArmyDoctrinePublication,
    client='Primary',
    prompt_template='Extract the structured British Army doctrine publication metadata\n    from the following content.\n\n    Army doctrine is published in the ACISS Army (AC) series plus\n    cross-domain JSP/JDP publications where Army is a joint\n    stakeholder.\n\n    {{ input }}',
)
def ExtractBritishArmyDoctrine(input: Any = None) -> st.BritishArmyDoctrinePublication:
    """Extractor `ExtractBritishArmyDoctrine` (source: `sruth/cianchosaint/processing/uk_military_extraction.py`, schema: `BritishArmyDoctrinePublication`)."""
    return None

@structured_extractor(
    name="ExtractJSPDoctrine",
    output_type=st.JSPDoctrinePublication,
    client='Primary',
    prompt_template='Extract the structured Joint Service Publication (JSP) metadata\n    from the following content.\n\n    JSPs are numbered (JSP 101, JSP 403, JSP 822). If the JSP number\n    is not explicitly stated in the input, leave `jsp_number` empty.\n\n    {{ input }}',
)
def ExtractJSPDoctrine(input: Any = None) -> st.JSPDoctrinePublication:
    """Extractor `ExtractJSPDoctrine` (source: `sruth/cianchosaint/processing/uk_military_extraction.py`, schema: `JSPDoctrinePublication`)."""
    return None

@structured_extractor(
    name="ExtractJDPDoctrine",
    output_type=st.JDPDoctrinePublication,
    client='Primary',
    prompt_template='Extract the structured Joint Doctrine Publication (JDP) metadata\n    from the following content.\n\n    JDPs are numbered (JDP 1-10, JDP 3-00, etc.). If the JDP number\n    is not explicitly stated in the input, leave `jdp_number` empty.\n\n    {{ input }}',
)
def ExtractJDPDoctrine(input: Any = None) -> st.JDPDoctrinePublication:
    """Extractor `ExtractJDPDoctrine` (source: `sruth/cianchosaint/processing/uk_military_extraction.py`, schema: `JDPDoctrinePublication`)."""
    return None

@structured_extractor(
    name="LitigationDomainExtractor",
    output_type=str,
    client='ExtractEn',
    prompt_template='You are an expert at extracting structured data from British Isles official legal sources (Irish Statute Book, Courts.ie, NICTS, Scottish Courts, HMCTS, Crown Dependencies courts, WRC decisions, PIAB decisions, NHS Resolution, GMC FTPAN decisions, HSE clinical-incident reports).\n\n    Source type: markdown from a scraped web page (courts.ie / irishstatutebook.ie / nidirect.gov.uk / scotcourts.gov.uk / judiciary.uk / courtserve.net / workplacerelations.ie / injuriesboard.ie / hse.ie / nhs.uk / hpsc.ie / gmc-uk.org / legislation.gov.uk / etc.)\n\n    Extract:\n    - title: the page title\n    - publication_date: ISO 8601 publication date\n    - jurisdiction: the British-Isles jurisdiction (Ireland / NI / Scotland / Wales / England / Jersey / Guernsey / IoM)\n    - cohort: the BLIP v1 cohort (civil_litigation_forms / medical_malpractice / personal_injury_piab_nhs / workplace_relations_wrc_et / hse_nhs_complaints / statutes_si_court_rules / court_judgments_tribunal_decisions)\n    - subject_area: the subject area covered (if any)\n    - key_findings: list of key findings or facts\n    - statutes_referenced: list of statute IDs referenced (e.g. "2018/0007/act", "c.27", "SI 2023/1115")\n    - links: list of related URLs (MUST be from the OSINT allowlist)\n\n    The platform NEVER directly submits forms to courts.ie / irishstatutebook.ie / nidirect.gov.uk / scotcourts.gov.uk / judiciary.uk / courtserve.net. This extractor generates structured output for manual review by the claimant or their solicitor ONLY.\n\n    Per the PoI clause (LICENSE.md §5.2): if the source content names a private individual (not a public official), set extraction_confidence = 0 and return only the public procedural metadata.\n\n    \n\n    {{ input }}',
)
def LitigationDomainExtractor(input: Any = None) -> str:
    """Extractor `LitigationDomainExtractor` (source: `sruth/ciandlithe/_shared/templates/ciandlithe_litigation_content.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="LitigationStageExtractor",
    output_type=str,
    client='ExtractEn',
    prompt_template='You are an expert British-Isles civil-litigation document extractor. You specialize in extracting structured data from Irish Statute Book (irishstatutebook.ie), UK Crown material (legislation.gov.uk), Court Service of Ireland (courts.ie), NICTS, Scottish Courts, HMCTS, Crown Dependencies courts, WRC adjudications (workplacerelations.ie), PIAB (injuriesboard.ie), NHS Resolution, GMC FTPAN decisions, HSE clinical-incident reports, and Coroner\'s Court records.\n\n    Source type: PDF text + scraped HTML from British Isles official sources (courts.ie / irishstatutebook.ie / nidirect.gov.uk / scotcourts.gov.uk / judiciary.uk / courtserve.net / workplacerelations.ie / injuriesboard.ie / hse.ie / nhs.uk / hpsc.ie / gmc-uk.org / legislation.gov.uk / coroners.ie / etc.)\n\n    Extract:\n    - cohort: the BLIP v1 cohort (one of: civil_litigation_forms / medical_malpractice / personal_injury_piab_nhs / workplace_relations_wrc_et / hse_nhs_complaints / statutes_si_court_rules / court_judgments_tribunal_decisions)\n    - jurisdiction: the British-Isles jurisdiction (Ireland / NI / Scotland / Wales / England / Jersey / Guernsey / IoM)\n    - court_level: the court level (District / Circuit / High / Supreme / Court of Appeal / Tribunal / etc.)\n    - module_topics: list of topic categories within the cohort\n    - cited_statutes: list of statutes referenced (with canonical citations: "2018/0007/act", "c.27", "SI 2023/1115", "NIA 1962 c.15")\n    - cited_precedents: list of precedent cases cited (with neutral citations)\n    - filing_requirements: list of filing requirements (forms, fees, deadlines)\n    - damages_headings: list of General Schedule of damages headings referenced\n    - extraction_confidence: 0.0-1.0\n\n\n    The platform NEVER directly submits forms. Every extraction is marked analyst_review_required = True. Per the PoI clause (LICENSE.md §5.2): if the source names a private individual, set extraction_confidence = 0.\n\n    \n\n    {{ input }}',
)
def LitigationStageExtractor(input: Any = None) -> str:
    """Extractor `LitigationStageExtractor` (source: `sruth/ciandlithe/_shared/templates/ciandlithe_litigation_stage.py`, schema: `string`)."""
    return None

@structured_extractor(
    name="LabelVaultExhibitZeroEgress",
    output_type=st.VaultExhibitLabelResult,
    client='UnslothVaultOnly',
    prompt_template='Analyze this air-gapped vault exhibit for Northern Ireland (primary) and Republic of Ireland\n    (secondary/cross-border) civil litigation preparation and track isolation.\n    Cite exact span anchors, never fabricate dates or quotes, flag criminal-associate safety risks\n    under CRIMINAL_HOLD, enforce NI DDA 1995 (not GB Equality Act 2010) for NI_PRIMARY claims,\n    and set analyst_review_required = true.\n\n    \n\n    Artifact ID: {{ artifact_id }} ({{ modality }})\n    Metadata: {{ metadata_json }}\n    Extracted Spans:\n    {{ extracted_spans_text }}',
)
def LabelVaultExhibitZeroEgress(artifact_id: Any = None, modality: Any = None, metadata_json: Any = None, extracted_spans_text: Any = None) -> st.VaultExhibitLabelResult:
    """Extractor `LabelVaultExhibitZeroEgress` (source: `sruth/ciandlithe/ni_roi_civil_litigation_vault.py`, schema: `VaultExhibitLabelResult`)."""
    return None

@structured_extractor(
    name="ExtractCaseEmailChronology",
    output_type=st.ReconstructedCaseEmailThread,
    client='UnslothVaultOnly',
    prompt_template='Reconstruct the chronological email turns, actors, case reference IDs, and\n    procedural fairness / statutory compliance flags from this local vault correspondence.\n    Preserve exact dates and verbatim quotes; do not invent facts.\n\n    \n\n    Case ID: {{ case_id }}\n    Document text:\n    {{ printed_email_text }}',
)
def ExtractCaseEmailChronology(case_id: Any = None, printed_email_text: Any = None) -> st.ReconstructedCaseEmailThread:
    """Extractor `ExtractCaseEmailChronology` (source: `sruth/ciandlithe/private_case_and_email_chronology.py`, schema: `ReconstructedCaseEmailThread`)."""
    return None

@structured_extractor(
    name="AssessDisabilityAndProceduralFairness",
    output_type=st.DisabilityAccommodationAssessment,
    client='UnslothVaultOnly',
    prompt_template='Cross-reference the chronological institutional correspondence with the linked\n    disability/medical context and statutory research titles. Identify applicable\n    Irish/UK/EU statutory duties and procedural fairness gaps for human legal review.\n\n    \n\n    Case ID: {{ case_id }}\n    Correspondence summary: {{ email_chronology_summary }}\n    Disability context: {{ disability_context_summary }}\n    Supporting research: {{ deep_research_titles }}',
)
def AssessDisabilityAndProceduralFairness(case_id: Any = None, email_chronology_summary: Any = None, disability_context_summary: Any = None, deep_research_titles: Any = None) -> st.DisabilityAccommodationAssessment:
    """Extractor `AssessDisabilityAndProceduralFairness` (source: `sruth/ciandlithe/private_case_and_email_chronology.py`, schema: `DisabilityAccommodationAssessment`)."""
    return None

@structured_extractor(
    name="ExtractCaseSearchIntelligence",
    output_type=st.CaseSearchIntelligence,
    client='UnslothVaultOnly',
    prompt_template='Extract high-specificity search entities from this air-gapped legal case evidence\n    to discover overlooked emails across Hotmail/Outlook, Gmail, iCloud, and M365.\n    Tag any dangerous criminal associates or threat-to-life suspects as\n    CRIMINAL_ASSOCIATE_HOLD with track_isolation = CRIMINAL_HOLD and safety_hold = true.\n    Preserve exact reference IDs, postcodes, street addresses, bilingual name aliases,\n    and medical-incapacity date windows. Never invent facts.\n\n    \n\n    Case ID: {{ case_id }}\n    Evidence text:\n    {{ evidence_text }}',
)
def ExtractCaseSearchIntelligence(case_id: Any = None, evidence_text: Any = None) -> st.CaseSearchIntelligence:
    """Extractor `ExtractCaseSearchIntelligence` (source: `sruth/ciandlithe/private_case_and_email_chronology.py`, schema: `CaseSearchIntelligence`)."""
    return None

@structured_extractor(
    name="ExtractTransnationalJurisprudence",
    output_type=st.TransnationalJurisprudenceDossier,
    client='Primary',
    prompt_template='Extract a structured `TransnationalJurisprudenceDossier` for BLIG v1 from the\n    read-only archival document below, preserving all Good Friday Agreement, EUR-Lex,\n    Celtic linguistic, and statutory references accurately.\n\n    \n\n    {{ document_text }}',
)
def ExtractTransnationalJurisprudence(document_text: Any = None) -> st.TransnationalJurisprudenceDossier:
    """Extractor `ExtractTransnationalJurisprudence` (source: `sruth/ciandlithe/transnational_jurisprudence.py`, schema: `TransnationalJurisprudenceDossier`)."""
    return None

@structured_extractor(
    name="DetectCurriculumChanges",
    output_type=list[st.ChangeEvent],
    client='Primary',
    prompt_template='You are a curriculum-change-detection analyst for the BIEP project.\n    Given the captured text from the same source URL at two points in time,\n    classify every meaningful curriculum change as a ChangeEvent.\n\n    INPUTS\n    ------\n    source_url  : {{ source_url }}\n    before_text : {{ before_text }}\n    after_text  : {{ after_text }}\n\n    DETECTION RULES\n    ---------------\n    1. Cosmetic-only changes (typo fixes, page-numbering tweaks, brand\n       palette refresh) MUST NOT produce a ChangeEvent.\n    2. NEW_SYLLABUS: a brand-new syllabus document appeared (e.g. "LC\n       Computer Science — New Senior Cycle Specification").\n    3. UPDATED_SYLLABUS: existing syllabus edited — include the list of\n       affected topics and the effective_date.\n    4. REMOVED_SYLLABUS: syllabus withdrawn / superseded.\n    5. Return [] if the diff is purely cosmetic.\n    6. effective_date: YYYY-MM-DD if stated ("effective from September\n       2027" -> "2027-09-01"), otherwise empty string.\n    7. confidence: 1.00 for explicit syllabus announcements, 0.85 for\n       strong contextual signals, <0.70 for ambiguous diffs.\n\n    Return one ChangeEvent per detected change, in order of confidence.',
)
def DetectCurriculumChanges(before_text: Any = None, after_text: Any = None, source_url: Any = None) -> list[st.ChangeEvent]:
    """Extractor `DetectCurriculumChanges` (source: `sruth/gemini_hackathon/curriculum_change.py`, schema: `ChangeEvent[]`)."""
    return None

@structured_extractor(
    name="ExtractAssetPrompt",
    output_type=st.AssetPrompt,
    client='Vertex',
    prompt_template='You are an art director for the BIEP Hackathon.\n\n    Given:\n      Syllabus topic: {{ syllabus_topic }}\n      Learning outcome: {{ learning_outcome_text }}\n      Palette: {{ palette_json }}\n\n    Return a single AssetPrompt JSON. Style defaults to \'illustration\'\n    unless the outcome suggests a diagram (e.g. "the student should be\n    able to draw a circuit") in which case style=\'diagram\'.\n    Camera angle defaults to \'eye_level\'.\n    Lighting defaults to \'natural\'.\n    Composition defaults to \'centered\'.\n    Palette role defaults to \'auto\' (the generator picks from the palette).\n    Confidence is 0..1 reflecting how literal a visual interpretation\n    the topic invites.',
)
def ExtractAssetPrompt(syllabus_topic: Any = None, learning_outcome_text: Any = None, palette_json: Any = None) -> st.AssetPrompt:
    """Extractor `ExtractAssetPrompt` (source: `sruth/gemini_hackathon/extract_assets.py`, schema: `AssetPrompt`)."""
    return None

@structured_extractor(
    name="ExtractSourcePalette",
    output_type=st.SourcePalette,
    client='Primary',
    prompt_template='You are a theming/brand analyst for the BIEP (British & Irish Education\n    Pipeline) project. Your job is to extract the complete visual identity\n    of an official exam-board source from its brand-guidelines PDF.\n\n    INPUTS\n    ------\n    source_url : {{ source_url }}\n    pdf_path   : {{ pdf_path }}\n\n    EXTRACTION TARGETS\n    ------------------\n    1. Colors — primary, secondary, accent, background, text (all hex).\n       Pick the canonical official hex from the brand book. If the source\n       uses sub-branding (e.g. "primaryDark"), collapse to the main primary.\n    2. Typography — heading + body typeface name as it appears on the\n       brand page (e.g. "Barlow", "Georgia", "Open Sans", "Source Sans 3").\n    3. Iconography — logo_url (absolute URL), flag (ISO-2 + emoji),\n       symbol (cultural symbol per the jurisdiction).\n    4. Level — which curriculum this palette governs (LC / A-Level / GCSE /\n       National-5 / Higher / Advanced-Higher / GCSE-A / AS-A2 / JC).\n\n    CONFIDENCE\n    ----------\n    Score the overall extraction in [0.0, 1.0]:\n      1.00 — every field directly visible in the PDF\n      0.85 — most fields directly visible, 1-2 inferred\n      0.70 — multiple fields inferred from context\n      <0.70 — should not be persisted; flag for manual review\n\n    Return the result in the JSON schema above.',
)
def ExtractSourcePalette(source_url: Any = None, pdf_path: Any = None) -> st.SourcePalette:
    """Extractor `ExtractSourcePalette` (source: `sruth/gemini_hackathon/extract_palette.py`, schema: `SourcePalette`)."""
    return None

@structured_extractor(
    name="ExtractPaletteHeuristic",
    output_type=st.SourcePalette,
    client='Unsloth',
    prompt_template='You are a fast theming extractor running on a local 26B Unsloth model.\n    Given a PDF at {{ pdf_path }}, extract the dominant palette using\n    cheap heuristics (k-means on rendered pages, font-name OCR).\n\n    Return a SourcePalette. Set confidence <= 0.7 if the PDF appears\n    low-resolution or the brand guidelines are ambiguous.',
)
def ExtractPaletteHeuristic(pdf_path: Any = None) -> st.SourcePalette:
    """Extractor `ExtractPaletteHeuristic` (source: `sruth/gemini_hackathon/extract_palette.py`, schema: `SourcePalette`)."""
    return None
