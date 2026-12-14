"""Cross-jurisdiction British Isles Curriculum Equivalency Graph & Pedagogy Overlay.

Builds a deterministic equivalency graph across the 5 primary British Isles
awarding jurisdictions:

1. ``IE_NCCA`` — Ireland: NCCA / SEC Leaving Certificate (QQI Level 5)
2. ``NI_CCEA`` — Northern Ireland: CCEA GCSE / GCE AS & A-Level (RQF Levels 2-3)
3. ``EN_NCCE`` — England: DfE / NCCE / Ofqual GCSE & A-Level (RQF Levels 2-3)
4. ``SC_SQA``  — Scotland: SQA / Education Scotland National 5, Higher & Advanced Higher (SCQF 5-7)
5. ``WL_WJEC`` — Wales: WJEC / CBAC GCSE & GCE A-Level (CQFW Levels 2-3)

Overlays a 5-dimension Pedagogy Rubric informed by the read-only Aigne brief
(``docs/research/leabharlann_briefs/aigne_pedagogy_brief.md``; clinical and
``neurogenesis/`` PDFs remain strictly air-gapped and excluded).

Outputs deterministic JSON, Mermaid ``flowchart`` strings, and A2UI / Gradio
payloads with zero network or external database dependencies.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass

PEDAGOGY_BRIEF_SOURCE = "docs/research/leabharlann_briefs/aigne_pedagogy_brief.md"
AIRGAP_POLICY_NOTE = (
    "Informed by safe teacher-researcher & cognitive pedagogy sources in leabharlann/aigne/; "
    "clinical and neurogenesis/ PDFs are air-gapped and excluded."
)


@dataclass(frozen=True)
class JurisdictionSpec:
    """Canonical metadata for a British Isles awarding jurisdiction."""

    code: str
    name: str
    iso_code: str
    awarding_bodies: tuple[str, ...]
    qualification_framework: str
    senior_qualifications: tuple[str, ...]
    vernacular_languages: tuple[str, ...]


@dataclass(frozen=True)
class PedagogyDimension:
    """Single dimension of the Aigne-informed pedagogy overlay rubric."""

    dimension_id: str
    title: str
    title_ga: str
    source_anchor: str
    guiding_question: str
    formative_action: str


@dataclass(frozen=True)
class CurriculumNode:
    """A qualification-level subject node within one jurisdiction."""

    node_id: str
    jurisdiction: str
    subject: str
    stage: str
    level: str
    title: str
    title_ga: str
    framework_level: str
    learning_outcomes: tuple[str, ...]
    pedagogy_tags: tuple[str, ...]


@dataclass(frozen=True)
class EquivalencyEdge:
    """A directed equivalency or progression relation between two curriculum nodes."""

    source_id: str
    target_id: str
    relation: str
    confidence: float
    rationale: str
    shared_concepts: tuple[str, ...]


JURISDICTIONS: tuple[JurisdictionSpec, ...] = (
    JurisdictionSpec(
        code="IE_NCCA",
        name="Ireland (NCCA / SEC Leaving Certificate)",
        iso_code="IE",
        awarding_bodies=("NCCA", "SEC", "DES"),
        qualification_framework="NFQ / QQI",
        senior_qualifications=("Leaving Certificate HL", "Leaving Certificate OL"),
        vernacular_languages=("ga", "en"),
    ),
    JurisdictionSpec(
        code="NI_CCEA",
        name="Northern Ireland (CCEA)",
        iso_code="GB-NIR",
        awarding_bodies=("CCEA", "DE"),
        qualification_framework="RQF (Northern Ireland)",
        senior_qualifications=("GCSE", "GCE AS-Level", "GCE A-Level"),
        vernacular_languages=("en", "ga", "sco"),
    ),
    JurisdictionSpec(
        code="EN_NCCE",
        name="England (DfE / NCCE / Ofqual)",
        iso_code="GB-ENG",
        awarding_bodies=("DfE", "NCCE", "Ofqual", "AQA", "OCR", "Pearson"),
        qualification_framework="RQF (England)",
        senior_qualifications=("GCSE", "A-Level", "NCCE KS4/KS5 Pathways"),
        vernacular_languages=("en", "kw"),
    ),
    JurisdictionSpec(
        code="SC_SQA",
        name="Scotland (SQA / Education Scotland)",
        iso_code="GB-SCT",
        awarding_bodies=("SQA", "Education Scotland"),
        qualification_framework="SCQF",
        senior_qualifications=("National 5", "Higher", "Advanced Higher"),
        vernacular_languages=("en", "gd", "sco"),
    ),
    JurisdictionSpec(
        code="WL_WJEC",
        name="Wales (WJEC / CBAC)",
        iso_code="GB-WLS",
        awarding_bodies=("WJEC", "CBAC", "Qualifications Wales"),
        qualification_framework="CQFW",
        senior_qualifications=("GCSE", "GCE AS-Level", "GCE A-Level"),
        vernacular_languages=("cy", "en"),
    ),
)


PEDAGOGY_RUBRIC: tuple[PedagogyDimension, ...] = (
    PedagogyDimension(
        dimension_id="critical_reflection",
        title="Teacher-Researcher Critical Reflection",
        title_ga="Machnamh Criticiúil an Mhúinteora-Taighdeora",
        source_anchor="Introduction to Critical Reflection and Action for Teacher Researchers",
        guiding_question="How does the learner test assumptions against evidence and revise their model?",
        formative_action="Prompt a 3-sentence reflection after each worked solution or lab artefact.",
    ),
    PedagogyDimension(
        dimension_id="deep_attention",
        title="Deep Attention & Linear Synthesis",
        title_ga="Aird Dhomhain agus Sintéis Líneach",
        source_anchor="The Shallows - What the Internet Is Doing to Our Brains",
        guiding_question="Does the task sustain uninterrupted reasoning rather than fragmented skimming?",
        formative_action="Chunk derivations into distraction-free 12-minute deep-focus sprints.",
    ),
    PedagogyDimension(
        dimension_id="self_regulation",
        title="Self-Regulation & Anti-Procrastination",
        title_ga="Féinrialú agus Frith-Chur ar Athlá",
        source_anchor="Procrastination, Health, and Well-Being (Sirois & Pychyl, 2016)",
        guiding_question="Are micro-milestones scoped to lower emotional friction and avoidance?",
        formative_action="Offer a 2-minute 'first-step' warm-up card before graded exam questions.",
    ),
    PedagogyDimension(
        dimension_id="resilience_growth",
        title="Mastery Resilience & Psychological Safety",
        title_ga="Athléimneacht Mháistreachta agus Sábháilteacht",
        source_anchor="From Surviving to Thriving; Rebuilding Shattered Lives",
        guiding_question="Does formative feedback reframe errors as diagnostic evidence rather than failure?",
        formative_action="Pair every misconception tag with a supportive worked counter-example.",
    ),
    PedagogyDimension(
        dimension_id="contemplative_flow",
        title="Inquiry-Led Flow & Non-Dogmatic Curiosity",
        title_ga="Sreabhadh Fiosrúcháin agus Aigne Oscailte",
        source_anchor="Tao: The Watercourse Way; Buddhism without Beliefs",
        guiding_question="Does the activity invite open-ended exploration alongside syllabus rigour?",
        formative_action="Include one open 'what-if' cross-border comparison prompt per unit.",
    ),
)


_CANONICAL_NODES: tuple[CurriculumNode, ...] = (
    # Computer Science / Computing across all 5 jurisdictions
    CurriculumNode(
        node_id="ie_ncca_cs_lc_hl",
        jurisdiction="IE_NCCA",
        subject="computer_science",
        stage="senior_cycle",
        level="Leaving Cert HL",
        title="Leaving Certificate Computer Science (Higher Level)",
        title_ga="Ríomheolaíocht na hArdteistiméireachta (Ardleibhéal)",
        framework_level="NFQ Level 5",
        learning_outcomes=(
            "ALT1: Interactive Information Systems",
            "ALT2: Analytics & Data Representation",
            "ALT3: Modelling and Simulation",
            "ALT4: Embedded Systems & Algorithms",
        ),
        pedagogy_tags=("critical_reflection", "deep_attention", "contemplative_flow"),
    ),
    CurriculumNode(
        node_id="ni_ccea_cs_alevel",
        jurisdiction="NI_CCEA",
        subject="computer_science",
        stage="post_16",
        level="GCE A-Level",
        title="CCEA GCE Software Systems Development / Digital Technology",
        title_ga="Forbairt Córas Bogearraí CCEA (Ardleibhéal A)",
        framework_level="RQF Level 3",
        learning_outcomes=(
            "AS1: Introduction to Object-Oriented Development",
            "AS2: Event-Driven Programming",
            "A2-1: Systems Approaches & Database Concepts",
            "A2-2: Implementing Solutions",
        ),
        pedagogy_tags=("critical_reflection", "self_regulation", "resilience_growth"),
    ),
    CurriculumNode(
        node_id="en_ncce_cs_ks4_ks5",
        jurisdiction="EN_NCCE",
        subject="computer_science",
        stage="ks4_ks5",
        level="NCCE / GCSE & A-Level",
        title="England NCCE Learning Graph (GCSE & A-Level Computer Science)",
        title_ga="Graf Foghlama NCCE Shasana (Ríomheolaíocht GCSE & A-Level)",
        framework_level="RQF Levels 2-3",
        learning_outcomes=(
            "NCCE-AL: Algorithms & Complexity",
            "NCCE-PG: Programming & Paradigms",
            "NCCE-DI: Data, Information & Representation",
            "NCCE-NW: Computer Systems & Networks",
        ),
        pedagogy_tags=("deep_attention", "critical_reflection", "resilience_growth"),
    ),
    CurriculumNode(
        node_id="sc_sqa_cs_higher",
        jurisdiction="SC_SQA",
        subject="computer_science",
        stage="senior_phase",
        level="Higher / Advanced Higher",
        title="SQA Higher & Advanced Higher Computing Science",
        title_ga="Eolaíocht Ríomhaireachta SQA (Higher / Advanced Higher)",
        framework_level="SCQF Levels 6-7",
        learning_outcomes=(
            "SDD: Software Design and Development",
            "CS: Computer Systems Architecture",
            "DDD: Database Design and Development",
            "WDD: Web Design and Development",
        ),
        pedagogy_tags=("critical_reflection", "self_regulation", "contemplative_flow"),
    ),
    CurriculumNode(
        node_id="wl_wjec_cs_alevel",
        jurisdiction="WL_WJEC",
        subject="computer_science",
        stage="post_16",
        level="GCE A-Level",
        title="WJEC / CBAC GCE A-Level Computer Science",
        title_ga="Ríomheolaíocht WJEC / CBAC (Ardleibhéal A)",
        framework_level="CQFW Level 3",
        learning_outcomes=(
            "Unit 1: Fundamentals of Computer Science",
            "Unit 2: Practical Programming to Solve Problems",
            "Unit 3: Programming and System Development",
            "Unit 4: Computer Architecture, Data & Communication",
        ),
        pedagogy_tags=("deep_attention", "resilience_growth", "self_regulation"),
    ),
    # Mathematics across all 5 jurisdictions
    CurriculumNode(
        node_id="ie_ncca_math_lc_hl",
        jurisdiction="IE_NCCA",
        subject="mathematics",
        stage="senior_cycle",
        level="Leaving Cert HL",
        title="Leaving Certificate Mathematics (Higher Level)",
        title_ga="Matamaitic na hArdteistiméireachta (Ardleibhéal)",
        framework_level="NFQ Level 5",
        learning_outcomes=(
            "Strand 1: Statistics and Probability",
            "Strand 2: Geometry and Trigonometry",
            "Strand 3: Number & Complex Numbers",
            "Strand 4-5: Algebra & Calculus",
        ),
        pedagogy_tags=("deep_attention", "resilience_growth", "self_regulation"),
    ),
    CurriculumNode(
        node_id="ni_ccea_math_alevel",
        jurisdiction="NI_CCEA",
        subject="mathematics",
        stage="post_16",
        level="GCE A-Level",
        title="CCEA GCE A-Level Mathematics",
        title_ga="Matamaitic CCEA (Ardleibhéal A)",
        framework_level="RQF Level 3",
        learning_outcomes=(
            "AS1: Pure Mathematics",
            "AS2: Applied Mathematics (Mechanics & Statistics)",
            "A2-1: Pure Mathematics (Calculus & Proofs)",
            "A2-2: Applied Mathematics",
        ),
        pedagogy_tags=("deep_attention", "critical_reflection"),
    ),
    CurriculumNode(
        node_id="en_ncce_math_alevel",
        jurisdiction="EN_NCCE",
        subject="mathematics",
        stage="ks5",
        level="GCSE / A-Level",
        title="England DfE / Ofqual Mathematics (GCSE Higher -> A-Level)",
        title_ga="Matamaitic Shasana (GCSE -> A-Level)",
        framework_level="RQF Levels 2-3",
        learning_outcomes=(
            "Pure: Proof, Functions, Differentiation & Integration",
            "Statistics: Sampling, Distributions & Hypothesis Testing",
            "Mechanics: Kinematics, Forces & Moments",
        ),
        pedagogy_tags=("deep_attention", "self_regulation"),
    ),
    CurriculumNode(
        node_id="sc_sqa_math_higher",
        jurisdiction="SC_SQA",
        subject="mathematics",
        stage="senior_phase",
        level="Higher / Advanced Higher",
        title="SQA Higher & Advanced Higher Mathematics",
        title_ga="Matamaitic SQA (Higher / Advanced Higher)",
        framework_level="SCQF Levels 6-7",
        learning_outcomes=(
            "Algebraic & Trigonometric Skills",
            "Geometric & Vector Skills",
            "Calculus: Differentiation & Integration",
        ),
        pedagogy_tags=("deep_attention", "resilience_growth"),
    ),
    CurriculumNode(
        node_id="wl_wjec_math_alevel",
        jurisdiction="WL_WJEC",
        subject="mathematics",
        stage="post_16",
        level="GCE A-Level",
        title="WJEC / CBAC GCE A-Level Mathematics",
        title_ga="Matamaitic WJEC / CBAC (Ardleibhéal A)",
        framework_level="CQFW Level 3",
        learning_outcomes=(
            "Unit 1 & 3: Pure Mathematics A & B",
            "Unit 2 & 4: Applied Mathematics A & B",
        ),
        pedagogy_tags=("self_regulation", "resilience_growth"),
    ),
)


_CANONICAL_EDGES: tuple[EquivalencyEdge, ...] = (
    # Computer Science cross-jurisdiction bridge
    EquivalencyEdge(
        source_id="ie_ncca_cs_lc_hl",
        target_id="en_ncce_cs_ks4_ks5",
        relation="equivalent",
        confidence=0.91,
        rationale="NCCA LC CS HL aligns strongly with NCCE KS4-KS5 algorithms, data representation, and programming strands.",
        shared_concepts=("algorithms", "data_representation", "python_programming", "embedded_systems"),
    ),
    EquivalencyEdge(
        source_id="ie_ncca_cs_lc_hl",
        target_id="ni_ccea_cs_alevel",
        relation="partial_overlap",
        confidence=0.84,
        rationale="Shared software development lifecycle and database modelling; CCEA emphasizes OOP/C# whereas NCCA emphasises Python/JS + embedded ALT4.",
        shared_concepts=("software_engineering", "databases", "testing"),
    ),
    EquivalencyEdge(
        source_id="en_ncce_cs_ks4_ks5",
        target_id="sc_sqa_cs_higher",
        relation="equivalent",
        confidence=0.89,
        rationale="SQA Higher/Advanced Higher Computing Science maps cleanly onto NCCE software design, computer systems, and web/database graphs.",
        shared_concepts=("algorithms", "computer_architecture", "databases", "web_systems"),
    ),
    EquivalencyEdge(
        source_id="en_ncce_cs_ks4_ks5",
        target_id="wl_wjec_cs_alevel",
        relation="equivalent",
        confidence=0.94,
        rationale="Ofqual/DfE subject content underpins both England NCCE A-Level pathways and WJEC/CBAC Computer Science.",
        shared_concepts=("algorithms", "architecture", "programming", "data_structures"),
    ),
    EquivalencyEdge(
        source_id="sc_sqa_cs_higher",
        target_id="wl_wjec_cs_alevel",
        relation="partial_overlap",
        confidence=0.86,
        rationale="Both cover structured programming, relational databases, and system architecture at SCQF 6-7 / CQFW 3.",
        shared_concepts=("programming", "databases", "architecture"),
    ),
    EquivalencyEdge(
        source_id="ni_ccea_cs_alevel",
        target_id="wl_wjec_cs_alevel",
        relation="equivalent",
        confidence=0.85,
        rationale="Post-16 GCE A-Level qualification parity across RQF and CQFW Level 3.",
        shared_concepts=("software_engineering", "databases", "project_lifecycle"),
    ),
    # Mathematics cross-jurisdiction bridge
    EquivalencyEdge(
        source_id="ie_ncca_math_lc_hl",
        target_id="en_ncce_math_alevel",
        relation="partial_overlap",
        confidence=0.87,
        rationale="LC HL covers core calculus, statistics, and complex numbers bridging GCSE Higher through AS/A-Level Pure & Stats.",
        shared_concepts=("calculus", "probability_statistics", "algebra", "trigonometry"),
    ),
    EquivalencyEdge(
        source_id="ie_ncca_math_lc_hl",
        target_id="ni_ccea_math_alevel",
        relation="partial_overlap",
        confidence=0.86,
        rationale="Cross-border Irish/NI university matriculation alignment for calculus, algebra, and applied statistics.",
        shared_concepts=("calculus", "statistics", "proof"),
    ),
    EquivalencyEdge(
        source_id="en_ncce_math_alevel",
        target_id="sc_sqa_math_higher",
        relation="equivalent",
        confidence=0.90,
        rationale="SQA Higher + Advanced Higher Mathematics aligns with A-Level Pure Calculus, Vectors, and Proof.",
        shared_concepts=("calculus", "vectors", "algebra", "proof"),
    ),
    EquivalencyEdge(
        source_id="en_ncce_math_alevel",
        target_id="wl_wjec_math_alevel",
        relation="equivalent",
        confidence=0.95,
        rationale="Shared Pure & Applied A-Level Mathematics core across England and Wales.",
        shared_concepts=("calculus", "statistics", "mechanics", "proof"),
    ),
)


def score_pedagogy_overlay(node: CurriculumNode) -> dict[str, object]:
    """Compute a deterministic Aigne pedagogy overlay summary for a curriculum node."""
    rubric_by_id = {dim.dimension_id: dim for dim in PEDAGOGY_RUBRIC}
    active_dimensions = [
        {
            "dimension_id": dim_id,
            "title": rubric_by_id[dim_id].title,
            "title_ga": rubric_by_id[dim_id].title_ga,
            "formative_action": rubric_by_id[dim_id].formative_action,
            "weight": round(1.0 / max(len(node.pedagogy_tags), 1), 3),
        }
        for dim_id in node.pedagogy_tags
        if dim_id in rubric_by_id
    ]
    return {
        "node_id": node.node_id,
        "jurisdiction": node.jurisdiction,
        "coverage_ratio": round(len(active_dimensions) / len(PEDAGOGY_RUBRIC), 3),
        "active_dimensions": active_dimensions,
        "brief_source": PEDAGOGY_BRIEF_SOURCE,
        "airgap_policy": AIRGAP_POLICY_NOTE,
    }


@dataclass(frozen=True)
class EquivalencyGraph:
    """Deterministic British Isles Curriculum Equivalency Graph."""

    jurisdictions: tuple[JurisdictionSpec, ...]
    nodes: tuple[CurriculumNode, ...]
    edges: tuple[EquivalencyEdge, ...]
    pedagogy_rubric: tuple[PedagogyDimension, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0.0",
            "pedagogy_brief_source": PEDAGOGY_BRIEF_SOURCE,
            "airgap_policy": AIRGAP_POLICY_NOTE,
            "jurisdictions": [asdict(j) for j in self.jurisdictions],
            "nodes": [asdict(n) for n in self.nodes],
            "edges": [asdict(e) for e in self.edges],
            "pedagogy_rubric": [asdict(p) for p in self.pedagogy_rubric],
            "pedagogy_overlays": [score_pedagogy_overlay(n) for n in self.nodes],
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True, ensure_ascii=False)

    def to_mermaid(self, direction: str = "LR") -> str:
        """Render the equivalency graph as a deterministic Mermaid flowchart."""
        lines: list[str] = [f"flowchart {direction}"]
        nodes_by_jur: dict[str, list[CurriculumNode]] = {}
        for node in self.nodes:
            nodes_by_jur.setdefault(node.jurisdiction, []).append(node)

        for jur in self.jurisdictions:
            jur_nodes = nodes_by_jur.get(jur.code, [])
            if not jur_nodes:
                continue
            lines.append(f'  subgraph {jur.code}["{jur.name}"]')
            for node in jur_nodes:
                label = f"{node.title} ({node.framework_level})"
                lines.append(f'    {node.node_id}["{label}"]')
            lines.append("  end")

        for edge in self.edges:
            pct = round(edge.confidence * 100)
            lines.append(
                f'  {edge.source_id} -->|"{edge.relation} ({pct}%)"| {edge.target_id}'
            )

        return "\n".join(lines) + "\n"

    def to_a2ui_payload(self) -> dict[str, object]:
        """Emit an A2UI v0.9 / Gradio-ready payload with graph + Mermaid + pedagogy."""
        return {
            "component": "CurriculumEquivalencyBridge",
            "version": "0.9",
            "jurisdiction_count": len(self.jurisdictions),
            "node_count": len(self.nodes),
            "edge_count": len(self.edges),
            "mermaid": self.to_mermaid(),
            "graph": self.to_dict(),
        }


def build_equivalency_graph(
    subjects: Sequence[str] | None = None,
) -> EquivalencyGraph:
    """Build the deterministic 5-jurisdiction British Isles equivalency graph."""
    if subjects is None:
        selected_nodes = _CANONICAL_NODES
    else:
        wanted = {s.strip().lower() for s in subjects}
        selected_nodes = tuple(n for n in _CANONICAL_NODES if n.subject in wanted)

    node_ids = {n.node_id for n in selected_nodes}
    selected_edges = tuple(
        e for e in _CANONICAL_EDGES if e.source_id in node_ids and e.target_id in node_ids
    )
    return EquivalencyGraph(
        jurisdictions=JURISDICTIONS,
        nodes=selected_nodes,
        edges=selected_edges,
        pedagogy_rubric=PEDAGOGY_RUBRIC,
    )


def find_equivalents(graph: EquivalencyGraph, node_id: str) -> list[dict[str, object]]:
    """Return all cross-jurisdiction equivalents connected to `node_id`, sorted by confidence."""
    nodes_by_id = {n.node_id: n for n in graph.nodes}
    matches: list[dict[str, object]] = []
    for edge in graph.edges:
        if edge.source_id == node_id and edge.target_id in nodes_by_id:
            peer = nodes_by_id[edge.target_id]
        elif edge.target_id == node_id and edge.source_id in nodes_by_id:
            peer = nodes_by_id[edge.source_id]
        else:
            continue
        matches.append(
            {
                "peer_node_id": peer.node_id,
                "peer_jurisdiction": peer.jurisdiction,
                "peer_title": peer.title,
                "relation": edge.relation,
                "confidence": edge.confidence,
                "rationale": edge.rationale,
                "shared_concepts": list(edge.shared_concepts),
            }
        )
    matches.sort(key=lambda item: (-float(item["confidence"]), str(item["peer_node_id"])))
    return matches


__all__ = [
    "AIRGAP_POLICY_NOTE",
    "JURISDICTIONS",
    "PEDAGOGY_BRIEF_SOURCE",
    "PEDAGOGY_RUBRIC",
    "CurriculumNode",
    "EquivalencyEdge",
    "EquivalencyGraph",
    "JurisdictionSpec",
    "PedagogyDimension",
    "build_equivalency_graph",
    "find_equivalents",
    "score_pedagogy_overlay",
]
