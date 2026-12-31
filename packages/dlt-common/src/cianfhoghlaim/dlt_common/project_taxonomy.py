"""Canonical Project-Wide Vocabulary, Tags, Teams, Intent Routing & Ground-Truth Reconciler.

Derived from `cianfhoghlaim/GEMINI.md`, `openspec/ACTIVE_ROADMAP.md`, and the
bounded `sruth/*` monorepo layout so every Gemini Deep Research export (whether
an actionable architecture blueprint or a contextual policy/policing/political
intelligence dossier) is classified consistently.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class ProjectQuadrant(StrEnum):
    """Canonical top-level quadrants and bounded `sruth/*` verticals."""

    CIANFHOGHLAIM = "cianfhoghlaim"
    BONNEAGAR = "bonneagar"
    MEAISINFHOGHLAIM = "meaisinfhoghlaim"
    CODEOLAS = "codeolas"
    SRUTH_TUATHA = "sruth/tuatha"
    SRUTH_CIANCHOSAINT = "sruth/cianchosaint"
    SRUTH_CIANDLITHE = "sruth/ciandlithe"
    SRUTH_CIANCHEILTIS = "sruth/ciancheiltis"
    SRUTH_GEMINI_HACKATHON = "sruth/gemini_hackathon"
    CROILAR = "croilar"
    LEABHARLANN = "leabharlann"


class ProjectTeam(StrEnum):
    """Operational engineering and domain teams across Cianfhoghlaim."""

    DATA_ENGINEERING = "data_engineering"
    INFRA_DEVOPS = "infra_devops"
    ML_VISION_EDGE = "ml_vision_edge"
    POLICING_DEFENCE_OSINT = "policing_defence_osint"
    LEGAL_CONSTITUTIONAL = "legal_constitutional"
    CURRICULUM_PEDAGOGY = "curriculum_pedagogy"
    CELTIC_LINGUISTICS = "celtic_linguistics"
    GAMIFIED_MEDIA_MMO = "gamified_media_mmo"
    WEB_AGENTIC_UX = "web_agentic_ux"


class ResearchIntentClass(StrEnum):
    """Separates codebase-plan reports from contextual/evidentiary dossiers."""

    CODEBASE_IMPLEMENTATION_PLAN = "codebase_implementation_plan"
    EXTERNAL_CHALLENGE_BLUEPRINT = "external_challenge_blueprint"
    OPERATIONAL_PLAYBOOK_AND_POLICY = "operational_playbook_and_policy"
    CORPUS_AND_CONTEXT_SYNTHESIS = "corpus_and_context_synthesis"
    HYBRID_CONTEXT_AND_ARCHITECTURE = "hybrid_context_and_architecture"


class JurisdictionCode(StrEnum):
    """British Isles & European jurisdiction tags."""

    IE = "IE"
    NI = "NI"
    SC = "SC"
    WL = "WL"
    EN = "EN"
    GB = "GB"
    IM = "IM"
    JE = "JE"
    GG = "GG"
    EU = "EU"


# Keyword lexicons anchored to canonical Irish/Celtic and system names.
QUADRANT_LEXICON: dict[ProjectQuadrant, tuple[str, ...]] = {
    ProjectQuadrant.CIANFHOGHLAIM: (
        "cianfhoghlaim",
        "biep",
        "ncca",
        "sec",
        "ccea",
        "etini",
        "de-ni",
        "directed time",
        "leaving cert",
        "gcse",
        "a-level",
        "education.ni",
        "education.ie",
        "c2k",
        "edis",
        "university of galway",
    ),
    ProjectQuadrant.BONNEAGAR: (
        "bonneagar",
        "pangolin",
        "komodo",
        "infisical",
        "locket",
        "navidrome",
        "beets",
        "gold_standard",
        "arm1-oci",
        "bunchloch",
        "stacks/browser",
        "instagram reader",
        "ublock",
        "compose.yaml",
    ),
    ProjectQuadrant.MEAISINFHOGHLAIM: (
        "meaisinfhoghlaim",
        "unsloth",
        "gemma 4",
        "gemma-4",
        "litert-lm",
        "model_registry",
        "ocr",
        "vlm",
        "htr",
        "embeddinggemma",
        "gguf",
    ),
    ProjectQuadrant.CODEOLAS: (
        "codeolas",
        "llms.txt",
        "source catalog",
        "upstream drift",
        "antigravity.google",
    ),
    ProjectQuadrant.SRUTH_TUATHA: (
        "tuatha",
        "anam",
        "babylon",
        "pixijs",
        "spacetimedb",
        "wgpu",
        "graphic novel",
        "comic",
        "animation",
        "gamified",
        "fibo",
        "media_intel",
        "hades",
    ),
    ProjectQuadrant.SRUTH_CIANCHOSAINT: (
        "cianchosaint",
        "psni",
        "garda",
        "hmgcc",
        "ch-2026-001",
        "road safety",
        "road-harm",
        "gta vi",
        "grand theft auto",
        "bipp",
        "reform uk",
        "farage",
        "plaid cymru",
        "snp",
        "sinn fein",
        "sinn féin",
        "dup",
        "alliance party",
        "fine gael",
        "fianna fail",
        "fianna fáil",
        "osint",
        "cyberchef",
        "gaffer",
        "photogrammetry",
    ),
    ProjectQuadrant.SRUTH_CIANDLITHE: (
        "ciandlithe",
        "blig",
        "brehon",
        "jurisprudence",
        "good friday agreement",
        "statute",
        "courts service",
        "echr",
        "eur-lex",
        "dual citizenship",
        "legal pluralism",
    ),
    ProjectQuadrant.SRUTH_CIANCHEILTIS: (
        "ciancheiltis",
        "gaeilge",
        "gaelic",
        "cymraeg",
        "gaidhlig",
        "ulster scots",
        "tg4",
        "gaois",
        "gabert",
        "minority-language",
    ),
    ProjectQuadrant.SRUTH_GEMINI_HACKATHON: (
        "gemini_hackathon",
        "ncce",
        "gradio",
        "pedagogy overlay",
        "huggingface space",
    ),
    ProjectQuadrant.CROILAR: (
        "croilar",
        "croílár",
        "spotify",
        "apple music",
        "isrc",
        "musicbrainz",
        "music pipeline",
        "instagram",
    ),
    ProjectQuadrant.LEABHARLANN: (
        "leabharlann",
        "zotero",
        "ollscoil",
        "political pdfs",
        "archival",
    ),
}

QUADRANT_TO_EPIC: dict[ProjectQuadrant, str] = {
    ProjectQuadrant.CIANFHOGHLAIM: "epic-03-data-plane-ducklake-lancev2-cocoindex13",
    ProjectQuadrant.BONNEAGAR: "epic-02-bonneagar-unified-stacks-and-komodo-v2",
    ProjectQuadrant.MEAISINFHOGHLAIM: "epic-01-antigravity-gemini-gemma4-substrate",
    ProjectQuadrant.CODEOLAS: "epic-03-data-plane-ducklake-lancev2-cocoindex13",
    ProjectQuadrant.SRUTH_TUATHA: "epic-06-sruth-tuatha-mmo-3d-and-media-intel",
    ProjectQuadrant.SRUTH_CIANCHOSAINT: "epic-07-sruth-cianchosaint-osint-and-bipp-v2",
    ProjectQuadrant.SRUTH_CIANDLITHE: "epic-08-sruth-ciandlithe-blig-and-corpus-ingest",
    ProjectQuadrant.SRUTH_CIANCHEILTIS: "epic-09-sruth-ciancheiltis-roadmap",
    ProjectQuadrant.SRUTH_GEMINI_HACKATHON: "epic-10-sruth-gemini-hackathon-ncce-and-studios",
    ProjectQuadrant.CROILAR: "epic-04-web-tanstack-start-1-agui-1-unification",
    ProjectQuadrant.LEABHARLANN: "epic-05-cianfhoghlaim-tertiary-uog-nui-completion",
}

QUADRANT_TO_TEAM: dict[ProjectQuadrant, ProjectTeam] = {
    ProjectQuadrant.CIANFHOGHLAIM: ProjectTeam.CURRICULUM_PEDAGOGY,
    ProjectQuadrant.BONNEAGAR: ProjectTeam.INFRA_DEVOPS,
    ProjectQuadrant.MEAISINFHOGHLAIM: ProjectTeam.ML_VISION_EDGE,
    ProjectQuadrant.CODEOLAS: ProjectTeam.DATA_ENGINEERING,
    ProjectQuadrant.SRUTH_TUATHA: ProjectTeam.GAMIFIED_MEDIA_MMO,
    ProjectQuadrant.SRUTH_CIANCHOSAINT: ProjectTeam.POLICING_DEFENCE_OSINT,
    ProjectQuadrant.SRUTH_CIANDLITHE: ProjectTeam.LEGAL_CONSTITUTIONAL,
    ProjectQuadrant.SRUTH_CIANCHEILTIS: ProjectTeam.CELTIC_LINGUISTICS,
    ProjectQuadrant.SRUTH_GEMINI_HACKATHON: ProjectTeam.WEB_AGENTIC_UX,
    ProjectQuadrant.CROILAR: ProjectTeam.WEB_AGENTIC_UX,
    ProjectQuadrant.LEABHARLANN: ProjectTeam.DATA_ENGINEERING,
}

JURISDICTION_PATTERNS: dict[JurisdictionCode, tuple[str, ...]] = {
    JurisdictionCode.NI: ("northern ireland", "psni", "ccea", "stormont", "belfast", "etini", "nisra", "ea connect", "dup", "alliance party"),
    JurisdictionCode.IE: ("republic of ireland", "ncca", "leaving cert", "galway", "garda", "oireachtas", "fine gael", "fianna fáil", "fianna fail", "gov.ie"),
    JurisdictionCode.WL: ("wales", "welsh", "senedd", "plaid cymru", "cymraeg", "wjec"),
    JurisdictionCode.SC: ("scotland", "scottish", "holyrood", "snp", "sqa", "gàidhlig"),
    JurisdictionCode.EN: ("england", "london", "westminster", "ofqual", "ncce", "gcse", "reform uk"),
    JurisdictionCode.GB: ("united kingdom", "hmgcc", "companies house", "electoral commission", "uk "),
    JurisdictionCode.EU: ("european union", "eur-lex", "echr", "gdpr"),
}

# Retired terms that older Deep Research snapshots frequently cite; reconciled
# automatically against GEMINI.md before compiling codebase plans.
RETIRED_CONCEPT_RECONCILIATION_MAP: tuple[tuple[str, str, str], ...] = (
    (
        r"\bopencode\.json\b|\b\.opencode\b|\bopencode\b",
        "opencode",
        "Use Google Antigravity (`agy` / `.gemini/mcp_config.template.json` / Paseo `:6767`) instead of retired OpenCode.",
    ),
    (
        r"\bjava[- ]primary\b|\bprimary language.{0,20}\bjava\b|\bspring boot\b",
        "java_primary_assumption",
        "`sruth/cianchosaint/` is Python (`.py`) + TypeScript (`.ts`/`.tsx`) with 0 `.java` files; implement pipelines in `dlt`/`dagster`/`structured` and UI in TanStack Start/Hono.",
    ),
    (
        r"\bgemini-2\.5-pro-deep-research\b|\bgemini-2\.5-pro\b|\bgemini-2\.0\b",
        "legacy_gemini_2_model",
        "Use the 3-tier Gemini 4 chain (`gemini-4-carbon-aistudio` / `gemini-4-neon-aistudio` / `gemini-4-hydrogen-aistudio`) or Interactions API `deep-research-preview-04-2026`.",
    ),
    (
        r"\bllama-swap\b",
        "llama-swap",
        "Use native macOS Unsloth Studio Gemma 4 (`http://localhost:8888/v1`) via `MODEL_REGISTRY` + LiteLLM `:4000`.",
    ),
    (
        r"\bopenchamber\b|\bopenclaw\b|\bhermes-agent\b",
        "retired_agent_ui",
        "Use Paseo (`https://paseo.cianfhoghlaim.ie`, `:6767`) + ADK Web Studio (`:8020`) + `web/apps/cianfhoghlaim-nua/`.",
    ),
    (
        r"\boideachais-web\b",
        "oideachais-web",
        "Consolidated into `web/apps/cianfhoghlaim-nua/` (TanStack Start 1.0 + CopilotKit + AG-UI 1.0).",
    ),
    (
        r"\bop://",
        "1password_op_uri",
        "1Password migration completed; use `infisical://dev-baile/...` in `.infisical.env` hydrated via `mise` / Locket.",
    ),
    (
        r"\bcianfhoghlaim\.data_platform\b",
        "legacy_data_platform_namespace",
        "Use canonical top-level `dlt_sources.*`, `cocoindex_flows.*`, and `orchestration.*` imports.",
    ),
)


@dataclass(frozen=True)
class RetiredReferenceHit:
    """One stale/retired concept detected in a Deep Research document."""

    retired_key: str
    match_count: int
    canonical_replacement: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ResearchClassification:
    """Deterministic taxonomy & intent assignment for a Deep Research document."""

    primary_quadrant: ProjectQuadrant
    secondary_quadrants: list[ProjectQuadrant]
    assigned_teams: list[ProjectTeam]
    research_intent: ResearchIntentClass
    secondary_intents: list[ResearchIntentClass]
    jurisdictions: list[JurisdictionCode]
    taxonomy_tags: list[str]
    reconciled_epic_id: str
    requires_code_change: bool
    temporal_anchors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "primary_quadrant": self.primary_quadrant.value,
            "secondary_quadrants": [q.value for q in self.secondary_quadrants],
            "assigned_teams": [t.value for t in self.assigned_teams],
            "research_intent": self.research_intent.value,
            "secondary_intents": [i.value for i in self.secondary_intents],
            "jurisdictions": [j.value for j in self.jurisdictions],
            "taxonomy_tags": self.taxonomy_tags,
            "reconciled_epic_id": self.reconciled_epic_id,
            "requires_code_change": self.requires_code_change,
            "temporal_anchors": self.temporal_anchors,
        }


_DATE_ANCHOR_RE = re.compile(
    r"\b(?:\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+20\d{2}"
    r"|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+20\d{2}"
    r"|20\d{2}-\d{2}-\d{2}|CH-20\d{2}-\d{3})\b"
)


def detect_retired_references(text: str) -> list[RetiredReferenceHit]:
    """Identify retired repository concepts that must be reconciled before plan execution."""
    hits: list[RetiredReferenceHit] = []
    for pattern, key, replacement in RETIRED_CONCEPT_RECONCILIATION_MAP:
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        if matches:
            hits.append(
                RetiredReferenceHit(
                    retired_key=key,
                    match_count=len(matches),
                    canonical_replacement=replacement,
                )
            )
    return hits


def classify_research_document(
    *,
    title: str,
    text: str,
    file_name: str = "",
) -> ResearchClassification:
    """Deterministically classify a Deep Research export across the project taxonomy."""
    haystack = f"{file_name}\n{title}\n{text[:40_000]}".lower()

    # 1. Score quadrants
    scores: dict[ProjectQuadrant, int] = {}
    matched_tags: list[str] = []
    for quadrant, terms in QUADRANT_LEXICON.items():
        q_score = 0
        for term in terms:
            count = haystack.count(term)
            if count > 0:
                q_score += min(count, 10)
                if term not in matched_tags:
                    matched_tags.append(term.replace(" ", "_"))
        scores[quadrant] = q_score

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    primary_quadrant = ranked[0][0] if ranked and ranked[0][1] > 0 else ProjectQuadrant.CIANFHOGHLAIM
    secondary_quadrants = [q for q, sc in ranked[1:4] if sc >= max(3, ranked[0][1] // 4)]

    # 2. Jurisdictions
    jurisdictions: list[JurisdictionCode] = []
    for jur, terms in JURISDICTION_PATTERNS.items():
        if any(t in haystack for t in terms):
            jurisdictions.append(jur)
    if not jurisdictions:
        jurisdictions = [JurisdictionCode.IE, JurisdictionCode.GB]

    # 3. Teams
    teams: list[ProjectTeam] = []
    for q in [primary_quadrant, *secondary_quadrants]:
        team = QUADRANT_TO_TEAM[q]
        if team not in teams:
            teams.append(team)
    if (
        any(k in haystack for k in ("dlt", "ducklake", "cocoindex", "dagster", "structured"))
        and ProjectTeam.DATA_ENGINEERING not in teams
    ):
        teams.append(ProjectTeam.DATA_ENGINEERING)

    # 4. Intent routing (codebase plan vs challenge vs operational playbook vs context-only)
    has_challenge = any(k in haystack for k in ("hmgcc", "co-creation", "ch-2026-", "trl 6", "trl-6"))
    has_playbook = any(k in haystack for k in ("operational deployment model", "rank-by-rank", "prepare, avoid, prevent", "statutory guardrails"))
    has_code_plan = any(
        k in haystack
        for k in (
            "implementation playbook",
            "re-architecting the data engineering",
            "schemas_src/",
            "dlt_sources/",
            "bonneagar/stacks/",
            "cocoindex",
            "implementation roadmap",
            "integration plan",
            "self-hosted",
        )
    )
    has_context_corpus = any(
        k in haystack
        for k in (
            "thematic taxonomy",
            "political corpus",
            "ethnohistorical",
            "good friday agreement",
            "road-harm",
            "works cited",
        )
    )

    secondary_intents: list[ResearchIntentClass] = []
    if has_challenge:
        intent = ResearchIntentClass.EXTERNAL_CHALLENGE_BLUEPRINT
        if has_code_plan:
            secondary_intents.append(ResearchIntentClass.CODEBASE_IMPLEMENTATION_PLAN)
    elif has_playbook and has_code_plan:
        intent = ResearchIntentClass.HYBRID_CONTEXT_AND_ARCHITECTURE
        secondary_intents.append(ResearchIntentClass.OPERATIONAL_PLAYBOOK_AND_POLICY)
    elif has_playbook:
        intent = ResearchIntentClass.OPERATIONAL_PLAYBOOK_AND_POLICY
    elif has_code_plan and has_context_corpus and "political" in haystack:
        intent = ResearchIntentClass.HYBRID_CONTEXT_AND_ARCHITECTURE
        secondary_intents.append(ResearchIntentClass.CORPUS_AND_CONTEXT_SYNTHESIS)
    elif has_code_plan:
        intent = ResearchIntentClass.CODEBASE_IMPLEMENTATION_PLAN
    else:
        intent = ResearchIntentClass.CORPUS_AND_CONTEXT_SYNTHESIS

    requires_code_change = intent != ResearchIntentClass.CORPUS_AND_CONTEXT_SYNTHESIS

    # 5. Extract temporal anchors (dates / challenge codes)
    anchors = list(dict.fromkeys(_DATE_ANCHOR_RE.findall(f"{title}\n{text[:25_000]}")))[:12]

    return ResearchClassification(
        primary_quadrant=primary_quadrant,
        secondary_quadrants=secondary_quadrants,
        assigned_teams=teams,
        research_intent=intent,
        secondary_intents=secondary_intents,
        jurisdictions=jurisdictions,
        taxonomy_tags=matched_tags[:20],
        reconciled_epic_id=QUADRANT_TO_EPIC[primary_quadrant],
        requires_code_change=requires_code_change,
        temporal_anchors=anchors,
    )


__all__ = [
    "JURISDICTION_PATTERNS",
    "QUADRANT_LEXICON",
    "QUADRANT_TO_EPIC",
    "QUADRANT_TO_TEAM",
    "RETIRED_CONCEPT_RECONCILIATION_MAP",
    "JurisdictionCode",
    "ProjectQuadrant",
    "ProjectTeam",
    "ResearchClassification",
    "ResearchIntentClass",
    "RetiredReferenceHit",
    "classify_research_document",
    "detect_retired_references",
]
