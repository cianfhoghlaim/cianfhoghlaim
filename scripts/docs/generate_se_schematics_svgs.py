#!/usr/bin/env python3
"""Generate all 8 canonical Software Engineering, Database & CAOS SVG schematics for Cianfhoghlaim.

Grounded directly in Cian Mac an Déisigh / Cian Mac Liatháin's University of Galway
Higher Diploma in Software Design & Development artefacts in `leabharlann/ollscoil_na_gaillimhe/`:
  - CT537 Software Engineering Methods (`software_engineering_1/se_exam_prep_cian.pdf` pp. 1–10
    & `software_eng13_14..19_20.PDF`)
  - CT511 Databases (`ct511_databases/assignment_2/eerd_ca2_3.pdf` — MOM&POP EERD)
  - CT861 Computer Architecture & OS (`ct861_computer_architecture_and_operating_systems/athbhreithni_caos.pdf`)

Outputs 8 deterministic, zero-external-dependency SVGs under `docs/assets/schematics/`:
  1. `01-se-sdlc-and-project-organisation-models.svg`
  2. `02-uml-class-diagram-core-domain.svg`
  3. `03-chen-crowsfoot-eerd-lakehouse.svg`
  4. `04-uml-use-case-diagram-actors-boundaries.svg`
  5. `05-uml-activity-swimlane-pipeline.svg`
  6. `06-uml-sequence-interaction-agui-auth.svg`
  7. `07-uml-state-machine-airgap-and-tuatha.svg`
  8. `08-dfd-component-deployment-caos-hierarchy.svg`
"""

from __future__ import annotations

from html import escape
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "docs" / "assets" / "schematics"

FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"


def _hdr(w: int, h: int, title: str, subtitle: str, badge: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(title)}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#071921"/>
      <stop offset="55%" stop-color="#0b2530"/>
      <stop offset="100%" stop-color="#112f3b"/>
    </linearGradient>
    <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#0f766e"/>
      <stop offset="50%" stop-color="#14b8a6"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
    <marker id="arrT" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2dd4bf"/>
    </marker>
    <marker id="arrG" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#f59e0b"/>
    </marker>
    <marker id="arrB" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/>
    </marker>
    <marker id="triOpen" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="9" markerHeight="9" orient="auto">
      <path d="M 1 1 L 11 6 L 1 11 z" fill="#071921" stroke="#2dd4bf" stroke-width="1.6"/>
    </marker>
    <marker id="diamFill" viewBox="0 0 14 10" refX="12" refY="5" markerWidth="10" markerHeight="8" orient="auto">
      <path d="M 1 5 L 7 1 L 13 5 L 7 9 z" fill="#f59e0b"/>
    </marker>
    <marker id="diamOpen" viewBox="0 0 14 10" refX="12" refY="5" markerWidth="10" markerHeight="8" orient="auto">
      <path d="M 1 5 L 7 1 L 13 5 L 7 9 z" fill="#071921" stroke="#38bdf8" stroke-width="1.5"/>
    </marker>
  </defs>
  <rect width="{w}" height="{h}" rx="16" fill="url(#bg)" stroke="#1e4e5f" stroke-width="2"/>
  <rect x="24" y="16" width="{w - 48}" height="4" rx="2" fill="url(#bar)"/>
  <text x="32" y="46" fill="#f8fafc" font-family="{FONT}" font-size="19" font-weight="800">{escape(title)}</text>
  <text x="32" y="66" fill="#94a3b8" font-family="{FONT}" font-size="12">{escape(subtitle)}</text>
  <rect x="{w - 252}" y="28" width="224" height="24" rx="6" fill="#162e39" stroke="#f59e0b" stroke-width="1.2"/>
  <text x="{w - 140}" y="44" text-anchor="middle" fill="#fbbf24" font-family="{MONO}" font-size="10.5" font-weight="700">{escape(badge)}</text>
"""


def _box(
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    lines: list[str],
    *,
    accent: str = "#14b8a6",
    bg: str = "#0d2b36",
) -> str:
    parts = [
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{bg}" stroke="{accent}" stroke-width="1.5"/>',
        f'  <rect x="{x}" y="{y}" width="{w}" height="26" rx="9" fill="{accent}" fill-opacity="0.20"/>',
        f'  <text x="{x + 10}" y="{y + 18}" fill="#f8fafc" font-family="{FONT}" font-size="12.5" font-weight="700">{escape(title)}</text>',
    ]
    cy = y + 43
    for ln in lines:
        parts.append(
            f'  <text x="{x + 10}" y="{cy}" fill="#cbd5e1" font-family="{FONT}" font-size="11">{escape(ln)}</text>'
        )
        cy += 16
    return "\n".join(parts)


def build_01_sdlc_and_org_models() -> str:
    w, h = 1240, 740
    out = [
        _hdr(
            w,
            h,
            "1. SDLC, 7 Process Methodologies, PMBOK/PRINCE2, CMMI & McCall Quality Atlas",
            "Source: CT537 Software Engineering Methods (se_exam_prep_cian.pdf pp. 1–5) mapped onto Cianfhoghlaim's 7 Sagas (2026)",
            "CT537 · PP. 1–5 · SDLC & ORG",
        ),
        # Band 1: 4-Phase Gradual Refinement SDLC
        f'  <text x="32" y="92" fill="#2dd4bf" font-family="{FONT}" font-size="12" font-weight="800">A. 4-PHASE GRADUAL REFINEMENT SDLC (WHY · WHO · WHAT · WHERE · WHEN · HOW)</text>',
        _box(32, 102, 280, 108, "1. Planning", ["Business value & System Request", "Feasibility (tech, econ, org)", "Workplan & Project Plan", "Repo: openspec/proposal.md"], accent="#14b8a6"),
        _box(334, 102, 280, 108, "2. Analysis", ["Current problems -> new system", "Requirements & Analysis models", "System proposal & tradeoffs", "Repo: 45-file research & specs/"], accent="#38bdf8"),
        _box(636, 102, 280, 108, "3. Design (OOD)", ["Architecture, DB/file & HCI UI", "High cohesion / low coupling", "Encapsulation & DB broker", "Repo: schemas_src + DESIGN.md"], accent="#f59e0b"),
        _box(938, 102, 270, 108, "4. Implementation", ["Build, test & CASE codegen", "Install: Direct/Parallel/Pilot/Phased", "Training, guides & maintenance", "Repo: Komodo + Workers + Bombadil"], accent="#a78bfa"),
        '  <line x1="312" y1="156" x2="331" y2="156" stroke="#2dd4bf" stroke-width="2" marker-end="url(#arrT)"/>',
        '  <line x1="614" y1="156" x2="633" y2="156" stroke="#2dd4bf" stroke-width="2" marker-end="url(#arrT)"/>',
        '  <line x1="916" y1="156" x2="935" y2="156" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrG)"/>',
        # Band 2: All 7 Process Methodologies from pp. 2-3
        f'  <text x="32" y="236" fill="#fbbf24" font-family="{FONT}" font-size="12" font-weight="800">B. ALL 7 PROCESS METHODOLOGIES (STRUCTURED · RAD · AGILE) — HOW CIANFHOGHLAIM LIVED EACH ONE</text>',
        _box(32, 246, 376, 166, "Structured Methodologies (p. 2)", [
            "1. Waterfall: formal sequential deliverables;",
            "   used for security/4-gate Pangolin & CI invariants.",
            "2. Parallel Development: general design -> parallel",
            "   subprojects -> integration.",
            "   Cian's p.2 note: 'subprojects are not independent",
            "   — changes lead to difficult integration'",
            "   -> Lived in Aug-Sep sruth/* split -> Dec merge!",
        ], accent="#38bdf8"),
        _box(432, 246, 376, 166, "Rapid Application Development — RAD (p. 2)", [
            "3. Phased Development: V1 + feedback -> V2...",
            "   -> BIEP v1 -> v2 -> v3 (1,990 cohorts, 8 nations).",
            "4. Prototyping: concurrent quick-and-dirty;",
            "   -> Mar-Apr web/dashboard/ & web/src/.",
            "5. Throwaway Prototyping: analyse -> build throwaway",
            "   to expose flaws -> discard -> clean architecture.",
            "   -> 14 web/apps/* discarded -> cianfhoghlaim-nua!",
        ], accent="#f59e0b"),
        _box(832, 246, 376, 166, "Agile Methodologies (p. 3)", [
            "6. Extreme Programming (XP): communication,",
            "   simplicity, feedback, courage; daily error-free",
            "   tests + user stories -> pytest + Bombadil LTL.",
            "7. Scrum & Scrum-of-Scrums: self-organising teams,",
            "   sprint loops, daily standups, scale-up.",
            "   -> Google Antigravity /swarm + Paseo (:6767)",
            "   parallel Git worktrees + OpenSpec epics 1-10.",
        ], accent="#14b8a6"),
        # Band 3: Quality, Testing, CMMI, PMBOK/PRINCE2 & McCall (pp. 4-5)
        f'  <text x="32" y="438" fill="#a78bfa" font-family="{FONT}" font-size="12" font-weight="800">C. QUALITY (V&amp;V, CMMI 1–5, ISO 9001:2015, McCALL) &amp; PROJECT MANAGEMENT (PMBOK · PRINCE2 · RISK)</text>',
        _box(32, 448, 376, 258, "CMMI Levels 1 -> 5 Mapped to 2026 Sagas", [
            "L1 Initial: Saga 1 (Mar) — ad-hoc commits & scripts",
            "L2 Managed: Saga 2-3 (Apr-Jun) — Infisical + Komodo",
            "L3 Defined: Saga 4 (Jul) — 6-file GOLD_STANDARD &",
            "   centralised MODEL_REGISTRY + dlt_sources/",
            "L4 Quantitatively Managed: Saga 5-6 (Aug-Nov) —",
            "   RAGAS scores, stack-doctor, 52 OpenSpecs triaged",
            "L5 Optimizing: Saga 7 (Dec) — self-healing Sync",
            "   Loops, recursive dev_pedagogy hook & Bombadil LTL",
            "",
            "ISO 9001:2015 (7 Principles): Customer focus,",
            "Leadership, Engagement, Process, Improvement,",
            "Evidence-based decisions, Relationship mgmt.",
        ], accent="#a78bfa"),
        _box(432, 448, 376, 258, "Validation vs Verification, Testing & McCall", [
            "Validation ('Build correct product') vs",
            "Verification ('Build product correctly').",
            "Testing Matrix (p. 4): Unit (Equivalence Partition,",
            "Boundary Value, Decision Tables, State-Transition),",
            "Integration, System, Acceptance; White vs Black box;",
            "Non-Functional: Performance, Security, Usability.",
            "Maintenance: Perfective · Corrective · Adaptive · Prev.",
            "McCall's 11 Quality Factors:",
            " • Revision: Maintainability, Flexibility, Testability",
            " • Transition: Portability, Reusability, Interop",
            " • Operation: Correctness, Reliability, Efficiency,",
            "   Integrity, Usability (4-Layer Auth + Locket v0.4)",
        ], accent="#2dd4bf"),
        _box(832, 448, 376, 258, "PMBOK (5x10), PRINCE2, Estimation & Risk (p. 5)", [
            "PMBOK 5 Process Groups: Initiating -> Planning ->",
            "   Executing -> Monitoring & Controlling -> Closing.",
            "PMBOK 10 Areas: Integration, Scope, Time, Cost,",
            "   Quality, HR, Comms, Risk, Procurement, Stakeholders.",
            "Estimation: Function Points, KLOC, use-case tasks.",
            "Risk Lifecycle: Identification -> Analysis",
            "   (likelihood x consequences) -> Avoidance/Mitigation",
            "   -> Contingency -> Risk Information Sheet.",
            "CASE Codegen Tradeoff (CT537 19/20 Q5b):",
            "   Fast delivery vs DSL lock-in -> resolved by",
            "   retiring BAML for native Pydantic v2 + Zod v4!",
            "Governance: PRINCE2 stage gates = OpenSpec --strict.",
        ], accent="#f59e0b"),
        "</svg>\n",
    ]
    return "\n".join(out)


def _uml_class(x: int, y: int, w: int, name: str, attrs: list[str], ops: list[str], *, stereotype: str = "", accent: str = "#14b8a6") -> str:
    h_head = 38 if stereotype else 26
    h_attr = max(24, len(attrs) * 15 + 10)
    h_ops = max(24, len(ops) * 15 + 10)
    h_tot = h_head + h_attr + h_ops
    parts = [
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h_tot}" rx="6" fill="#0d2b36" stroke="{accent}" stroke-width="1.6"/>',
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h_head}" rx="6" fill="{accent}" fill-opacity="0.22"/>',
    ]
    if stereotype:
        parts.append(f'  <text x="{x + w // 2}" y="{y + 14}" text-anchor="middle" fill="#fbbf24" font-family="{MONO}" font-size="9.5">{escape(stereotype)}</text>')
        parts.append(f'  <text x="{x + w // 2}" y="{y + 30}" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="12" font-weight="700">{escape(name)}</text>')
    else:
        parts.append(f'  <text x="{x + w // 2}" y="{y + 18}" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="12" font-weight="700">{escape(name)}</text>')
    parts.append(f'  <line x1="{x}" y1="{y + h_head}" x2="{x + w}" y2="{y + h_head}" stroke="{accent}" stroke-width="1.1"/>')
    cy = y + h_head + 15
    for a in attrs:
        parts.append(f'  <text x="{x + 8}" y="{cy}" fill="#cbd5e1" font-family="{MONO}" font-size="10">{escape(a)}</text>')
        cy += 15
    y_sep = y + h_head + h_attr
    parts.append(f'  <line x1="{x}" y1="{y_sep}" x2="{x + w}" y2="{y_sep}" stroke="{accent}" stroke-width="1.1"/>')
    cy = y_sep + 15
    for op in ops:
        parts.append(f'  <text x="{x + 8}" y="{cy}" fill="#93c5fd" font-family="{MONO}" font-size="10">{escape(op)}</text>')
        cy += 15
    return "\n".join(parts)


def build_02_uml_class_diagram() -> str:
    w, h = 1220, 680
    out = [
        _hdr(
            w,
            h,
            "2. Formal UML 2.5 Class Diagram — Cianfhoghlaim Core Domain & Extraction Hierarchy",
            "Mirrors CT537 handwritten Library Class Diagram (se_exam_prep_cian.pdf p. 8): visibility (+/-/#), multiplicities, generalization, composition & low coupling",
            "CT537 · P. 6 & P. 8 · UML CLASS",
        ),
        # Base abstract StructuredModel
        _uml_class(
            420,
            92,
            340,
            "StructuredModel",
            ["+ schema_version: str", "+ content_hash: str {id}", "# provenance_uri: str"],
            ["+ to_json_schema() : dict", "+ emit_zod_v4() : str", "+ validate_strict() : bool"],
            stereotype="«abstract · Pydantic v2»",
            accent="#2dd4bf",
        ),
        # Subclasses (Inheritance triangles pointing up)
        _uml_class(
            36,
            274,
            270,
            "CurriculumCohort",
            ["- jurisdiction: JurisdictionCode", "- subject_slug: str", "- vernacular_bonus: float = 1.5", "- level: Literal['HL','OL']"],
            ["+ crosswalk_lo(target) : list", "+ to_ducklake_row() : dict"],
            accent="#14b8a6",
        ),
        _uml_class(
            334,
            274,
            266,
            "TemporalGraphNode",
            ["- node_id: str {id}", "- valid_from: datetime", "- valid_until: datetime?", "- recorded_at: datetime"],
            ["+ is_active_at(t) : bool", "+ diff_window(t1, t2) : dict"],
            accent="#38bdf8",
        ),
        _uml_class(
            628,
            274,
            264,
            "AcademicFoundationBridge",
            ["- module_code: str", "- artefact_role: ArtefactRole", "- year: int", "- target_paths: list[str]"],
            ["+ to_fts_lesson() : dict", "+ resolve_leabharlann_ro() : Path"],
            accent="#f59e0b",
        ),
        _uml_class(
            920,
            274,
            266,
            "SecVaultRecord",
            ["- zone: Literal['ZoneA','ZoneB']", "- zero_egress: bool = True", "- cipher_suite: str"],
            ["+ assert_no_egress() : None", "+ seal_shamir_pqc() : bytes"],
            stereotype="«air-gapped»",
            accent="#a78bfa",
        ),
        # Bottom collaborative classes (Composition, Aggregation, Association)
        _uml_class(
            36,
            492,
            270,
            "LearningOutcome",
            ["+ lo_code: str {id}", "+ text_en: str", "+ text_ga: str?", "+ evidence_rung: int (1..5)"],
            ["+ score_mastery(anam) : float"],
            accent="#14b8a6",
        ),
        _uml_class(
            334,
            492,
            266,
            "StructuredExtractor",
            ["- tier_chain: list[ModelTier]", "- local_endpoint: str = ':8888'"],
            ["+ extract(doc, cls) : T", "+ fallback_local_gemma4() : T"],
            stereotype="«control · google-genai»",
            accent="#38bdf8",
        ),
        _uml_class(
            628,
            492,
            264,
            "LocketSecretProvider",
            ["- scheme: infisical|openbao|bws|op", "- tmpfs_mode: int = 0o400"],
            ["+ hydrate_ram_tmpfs() : Path", "+ failover_ordered() : dict"],
            stereotype="«interface · v0.4.0»",
            accent="#f59e0b",
        ),
        _uml_class(
            920,
            492,
            266,
            "ADKAgentRunner",
            ["- agent_id: str {id}", "- allowed_tools: list[Tool]", "- adk_version: str = '2.16+'"],
            ["+ stream_agui_sse() : AsyncIter", "+ emit_a2ui_patch() : dict"],
            stereotype="«boundary · AG-UI»",
            accent="#a78bfa",
        ),
        # Generalization arrows up to StructuredModel
        '  <polyline points="171,274 171,246 590,246 590,224" fill="none" stroke="#2dd4bf" stroke-width="1.6" marker-end="url(#triOpen)"/>',
        '  <polyline points="467,274 467,246" fill="none" stroke="#2dd4bf" stroke-width="1.6"/>',
        '  <polyline points="760,274 760,246" fill="none" stroke="#2dd4bf" stroke-width="1.6"/>',
        '  <polyline points="1053,274 1053,246 590,246" fill="none" stroke="#2dd4bf" stroke-width="1.6"/>',
        # Composition: CurriculumCohort ◆—— 1..* LearningOutcome
        '  <line x1="171" y1="492" x2="171" y2="416" stroke="#f59e0b" stroke-width="1.8" marker-end="url(#diamFill)"/>',
        f'  <text x="180" y="440" fill="#fbbf24" font-family="{MONO}" font-size="10">1</text>',
        f'  <text x="180" y="482" fill="#fbbf24" font-family="{MONO}" font-size="10">1..* contains</text>',
        # Association: StructuredExtractor -> StructuredModel
        '  <line x1="467" y1="492" x2="467" y2="424" stroke="#38bdf8" stroke-width="1.5" stroke-dasharray="5,3" marker-end="url(#arrB)"/>',
        f'  <text x="476" y="462" fill="#93c5fd" font-family="{MONO}" font-size="10">«produces» 0..*</text>',
        # Association: LocketSecretProvider -> SecVaultRecord
        '  <polyline points="760,492 760,460 1053,460 1053,416" fill="none" stroke="#f59e0b" stroke-width="1.5" marker-end="url(#arrG)"/>',
        f'  <text x="802" y="452" fill="#fbbf24" font-family="{MONO}" font-size="10">hydrates 1..5 providers</text>',
        # Aggregation: ADKAgentRunner ◇—— 1..* StructuredExtractor
        '  <line x1="600" y1="554" x2="920" y2="554" stroke="#38bdf8" stroke-width="1.6" marker-end="url(#diamOpen)"/>',
        f'  <text x="692" y="544" fill="#93c5fd" font-family="{MONO}" font-size="10">1..* invokes (low coupling)</text>',
        f'  <text x="32" y="656" fill="#94a3b8" font-family="{MONO}" font-size="10.5">OOD Invariants (CT537 p.1): High Cohesion (single-responsibility classes) · Low Coupling (zero cross-sruth imports) · Database Broker (DuckLake/Convex)</text>',
        "</svg>\n",
    ]
    return "\n".join(out)


def build_03_chen_eerd() -> str:
    w, h = 1220, 680
    out = [
        _hdr(
            w,
            h,
            "3. Enhanced Entity-Relationship Diagram (Chen / Crow's-Foot EERD) — Unified Lakehouse",
            "Mirrors CT511 MOM&POP EERD (ct511_databases/assignment_2/eerd_ca2_3.pdf): weak entities, derived/multivalued attributes, disjoint (d) & overlapping (o) lattices",
            "CT511 · MOM&POP EERD PATTERN",
        ),
        # Strong Entity: JURISDICTION
        '  <rect x="44" y="130" width="170" height="54" fill="#0d2b36" stroke="#14b8a6" stroke-width="2"/>',
        f'  <text x="129" y="162" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="13" font-weight="800">JURISDICTION</text>',
        # Attributes of JURISDICTION (oval PK underlined + multivalued double oval)
        '  <ellipse cx="88" cy="96" rx="52" ry="16" fill="#0d2b36" stroke="#2dd4bf" stroke-width="1.3"/>',
        f'  <text x="88" y="100" text-anchor="middle" fill="#f8fafc" font-family="{MONO}" font-size="9.5" text-decoration="underline">juris_code</text>',
        '  <ellipse cx="204" cy="96" rx="54" ry="16" fill="#0d2b36" stroke="#2dd4bf" stroke-width="1.3"/>',
        '  <ellipse cx="204" cy="96" rx="49" ry="12" fill="none" stroke="#2dd4bf" stroke-width="1"/>',
        f'  <text x="204" y="100" text-anchor="middle" fill="#cbd5e1" font-family="{MONO}" font-size="9">languages</text>',
        # Relationship diamond: PUBLISHES
        '  <polygon points="310,157 356,129 402,157 356,185" fill="#162e39" stroke="#f59e0b" stroke-width="1.6"/>',
        f'  <text x="356" y="161" text-anchor="middle" fill="#fbbf24" font-family="{FONT}" font-size="10.5" font-weight="700">Publishes</text>',
        '  <line x1="214" y1="157" x2="310" y2="157" stroke="#2dd4bf" stroke-width="1.6"/>',
        '  <line x1="402" y1="157" x2="490" y2="157" stroke="#2dd4bf" stroke-width="1.6"/>',
        f'  <text x="242" y="148" fill="#cbd5e1" font-family="{MONO}" font-size="10">1</text>',
        f'  <text x="456" y="148" fill="#cbd5e1" font-family="{MONO}" font-size="10">1..*</text>',
        # Strong Entity: DOCUMENT_SOURCE
        '  <rect x="490" y="130" width="204" height="54" fill="#0d2b36" stroke="#14b8a6" stroke-width="2"/>',
        f'  <text x="592" y="162" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="13" font-weight="800">DOCUMENT_SOURCE</text>',
        # PK & Derived attribute (dashed oval)
        '  <ellipse cx="534" cy="94" rx="56" ry="16" fill="#0d2b36" stroke="#2dd4bf" stroke-width="1.3"/>',
        f'  <text x="534" y="98" text-anchor="middle" fill="#f8fafc" font-family="{MONO}" font-size="9.5" text-decoration="underline">content_hash</text>',
        '  <ellipse cx="660" cy="94" rx="56" ry="16" fill="#0d2b36" stroke="#38bdf8" stroke-width="1.3" stroke-dasharray="4,3"/>',
        f'  <text x="660" y="98" text-anchor="middle" fill="#93c5fd" font-family="{MONO}" font-size="9">chunk_count</text>',
        # Weak Relationship (double diamond): CONTAINS_CHUNK -> Weak Entity (double rect): TEXT_CHUNK
        '  <polygon points="770,157 820,127 870,157 820,187" fill="#162e39" stroke="#f59e0b" stroke-width="1.6"/>',
        '  <polygon points="778,157 820,132 862,157 820,182" fill="none" stroke="#f59e0b" stroke-width="1.1"/>',
        f'  <text x="820" y="161" text-anchor="middle" fill="#fbbf24" font-family="{FONT}" font-size="10" font-weight="700">Contains</text>',
        '  <line x1="694" y1="157" x2="770" y2="157" stroke="#2dd4bf" stroke-width="1.6"/>',
        '  <line x1="870" y1="157" x2="964" y2="157" stroke="#f59e0b" stroke-width="2.6"/>',
        '  <rect x="964" y="128" width="212" height="58" fill="#0d2b36" stroke="#f59e0b" stroke-width="1.8"/>',
        '  <rect x="970" y="134" width="200" height="46" fill="none" stroke="#f59e0b" stroke-width="1.1"/>',
        f'  <text x="1070" y="162" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="12.5" font-weight="800">TEXT_CHUNK (Weak)</text>',
        '  <ellipse cx="1070" cy="94" rx="74" ry="16" fill="#0d2b36" stroke="#f59e0b" stroke-width="1.2" stroke-dasharray="3,2"/>',
        f'  <text x="1070" y="98" text-anchor="middle" fill="#fbbf24" font-family="{MONO}" font-size="9">partial: chunk_idx</text>',
        # Disjoint Specialization (d) under DOCUMENT_SOURCE: ZONE_A_PUBLIC vs ZONE_B_AIRGAP
        '  <line x1="592" y1="184" x2="592" y2="242" stroke="#2dd4bf" stroke-width="2.4"/>',
        '  <circle cx="592" cy="258" r="16" fill="#162e39" stroke="#f59e0b" stroke-width="2"/>',
        f'  <text x="592" y="263" text-anchor="middle" fill="#fbbf24" font-family="{FONT}" font-size="13" font-weight="800">d</text>',
        '  <line x1="578" y1="268" x2="430" y2="334" stroke="#2dd4bf" stroke-width="1.6"/>',
        '  <line x1="606" y1="268" x2="754" y2="334" stroke="#f59e0b" stroke-width="1.6"/>',
        f'  <text x="466" y="298" fill="#2dd4bf" font-family="{MONO}" font-size="10">"ZoneA" (Public)</text>',
        f'  <text x="688" y="298" fill="#fbbf24" font-family="{MONO}" font-size="10">"ZoneB" (AirGap)</text>',
        '  <rect x="318" y="334" width="224" height="58" fill="#0d2b36" stroke="#2dd4bf" stroke-width="1.8"/>',
        f'  <text x="430" y="359" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="12" font-weight="700">ZONE_A_PUBLIC_SHARD</text>',
        f'  <text x="430" y="378" text-anchor="middle" fill="#94a3b8" font-family="{MONO}" font-size="9.5">Gemini 4 / Workers / MotherDuck</text>',
        '  <rect x="642" y="334" width="224" height="58" fill="#0d2b36" stroke="#f59e0b" stroke-width="1.8"/>',
        f'  <text x="754" y="359" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="12" font-weight="700">ZONE_B_VAULT_SHARD</text>',
        f'  <text x="754" y="378" text-anchor="middle" fill="#fbbf24" font-family="{MONO}" font-size="9.5">stedding/ · SEP L4 · Gemma 4 :8888</text>',
        # Overlapping Specialization (o) under TEXT_CHUNK: DENSE_VEC / BM25_FTS / BITEMPORAL_EPISODE
        '  <line x1="1070" y1="186" x2="1070" y2="242" stroke="#38bdf8" stroke-width="2"/>',
        '  <circle cx="1070" cy="258" r="16" fill="#162e39" stroke="#38bdf8" stroke-width="2"/>',
        f'  <text x="1070" y="263" text-anchor="middle" fill="#38bdf8" font-family="{FONT}" font-size="13" font-weight="800">o</text>',
        '  <line x1="1055" y1="268" x2="950" y2="334" stroke="#38bdf8" stroke-width="1.5"/>',
        '  <line x1="1070" y1="274" x2="1070" y2="412" stroke="#38bdf8" stroke-width="1.5"/>',
        '  <line x1="1085" y1="268" x2="1140" y2="334" stroke="#a78bfa" stroke-width="1.5"/>',
        '  <rect x="892" y="334" width="128" height="46" fill="#0d2b36" stroke="#38bdf8" stroke-width="1.5"/>',
        f'  <text x="956" y="361" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11" font-weight="700">LANCE_VEC_768D</text>',
        '  <rect x="1044" y="334" width="144" height="46" fill="#0d2b36" stroke="#a78bfa" stroke-width="1.5"/>',
        f'  <text x="1116" y="361" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11" font-weight="700">GRAPHITI_EPISODE</text>',
        '  <rect x="974" y="412" width="192" height="46" fill="#0d2b36" stroke="#2dd4bf" stroke-width="1.5"/>',
        f'  <text x="1070" y="439" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11" font-weight="700">BM25_FTS_RRF_INDEX</text>',
        # Legend & 3NF/BCNF mapping box
        _box(
            44,
            458,
            840,
            190,
            "CT511 Database Normalization & Multi-Store Physical Mapping (3NF / BCNF -> DuckLake + Postgres 16 + Convex + Graphiti)",
            [
                "• Disjoint Specialization (d): A DOCUMENT_SOURCE is EXCLUSIVELY ZoneA (cloud/edge eligible) OR ZoneB (air-gapped local vault) — enforced by ZeroEgressViolationError.",
                "• Overlapping Specialization (o): A single TEXT_CHUNK simultaneously participates in LanceDB 768-d Dense Vectors, BM25 FTS RRF, and Graphiti Bi-Temporal Episodes.",
                "• Weak Entity & Identifying Relationship: TEXT_CHUNK has partial key (chunk_idx) + owner PK (content_hash) -> composite deterministic PK for idempotent dlt merge.",
                "• Multivalued Attributes (double oval): JURISDICTION.languages normalized into bridge table jurisdiction_languages (1.5x Celtic vernacular bonus lookup).",
                "• Derived Attributes (dashed oval): chunk_count, RAGAS faithfulness, and Shannon entropy computed dynamically via DuckDB/Ibis views without update anomalies.",
                "• Direct Academic Lineage: Extends Cian's CT511 MOM&POP EERD (COMPANY->STORE->PRODUCT(o:VINYL/MERCH), ORDER(d:ONLINE/INSTORE), EMPLOYEE(d & o)).",
            ],
            accent="#14b8a6",
        ),
        "</svg>\n",
    ]
    return "\n".join(out)


def build_04_uml_use_case() -> str:
    w, h = 1220, 680
    out = [
        _hdr(
            w,
            h,
            "4. Formal UML Use Case Diagram & CT537 Page-7 Textual Specification Template",
            "Mirrors CT537 Use Case & Boundary Modelling (se_exam_prep_cian.pdf pp. 6–7 & 19/20 Q2a): Actors, System Boundary, «include» / «extend» & Formal Spec",
            "CT537 · PP. 6–7 · USE CASE",
        ),
        # System Boundary
        '  <rect x="210" y="92" width="526" height="552" rx="12" fill="#092029" stroke="#2dd4bf" stroke-width="2"/>',
        f'  <text x="473" y="116" text-anchor="middle" fill="#2dd4bf" font-family="{FONT}" font-size="13" font-weight="800">«system» Cianfhoghlaim Sovereign Platform Boundary</text>',
        # Left Primary Actors (stick-figure badges)
        _box(24, 128, 160, 74, "Actor: Learner", ["LC/JC/GCSE/SQA/Tuatha", "Bilingual EN/GA/CY/GD"], accent="#14b8a6"),
        _box(24, 224, 160, 74, "Actor: Educator", ["Gaelscoil / C2k / UK", "Mastery & Lesson Prep"], accent="#38bdf8"),
        _box(24, 320, 160, 74, "Actor: Litigant", ["Self-Representing", "BLIG v1 + Vault Review"], accent="#f59e0b"),
        _box(24, 416, 160, 74, "Actor: Analyst", ["Garda/PSNI/CNI AirGap", "Electoral & H3 OSINT"], accent="#f43f5e"),
        _box(24, 512, 160, 74, "Actor: SRE / Dev", ["Komodo · Pangolin", "OpenSpec · Antigravity"], accent="#a78bfa"),
        # Use Case Ovals inside boundary
        '  <ellipse cx="364" cy="172" rx="124" ry="28" fill="#0d2b36" stroke="#14b8a6" stroke-width="1.6"/>',
        f'  <text x="364" y="176" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11.5" font-weight="700">UC1: Cross-Walk 8-Nation LO</text>',
        '  <ellipse cx="364" cy="256" rx="124" ry="28" fill="#0d2b36" stroke="#38bdf8" stroke-width="1.6"/>',
        f'  <text x="364" y="260" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11.5" font-weight="700">UC2: Run Tuatha / Oral Drill</text>',
        '  <ellipse cx="364" cy="346" rx="124" ry="28" fill="#0d2b36" stroke="#f59e0b" stroke-width="1.6"/>',
        f'  <text x="364" y="350" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11.5" font-weight="700">UC3: Audit Vault &amp; Statutes</text>',
        '  <ellipse cx="364" cy="440" rx="124" ry="28" fill="#0d2b36" stroke="#f43f5e" stroke-width="1.6"/>',
        f'  <text x="364" y="444" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11.5" font-weight="700">UC4: Run H3 / Election Sim</text>',
        '  <ellipse cx="364" cy="534" rx="124" ry="28" fill="#0d2b36" stroke="#a78bfa" stroke-width="1.6"/>',
        f'  <text x="364" y="538" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11.5" font-weight="700">UC5: Deploy 4-Gate GitOps</text>',
        # Included / Extended shared use cases on right side of boundary
        '  <ellipse cx="622" cy="214" rx="96" ry="26" fill="#162e39" stroke="#2dd4bf" stroke-width="1.5"/>',
        f'  <text x="622" y="218" text-anchor="middle" fill="#2dd4bf" font-family="{FONT}" font-size="10.5" font-weight="700">Verify 4-Layer Auth</text>',
        '  <ellipse cx="622" cy="346" rx="96" ry="26" fill="#162e39" stroke="#fbbf24" stroke-width="1.5"/>',
        f'  <text x="622" y="350" text-anchor="middle" fill="#fbbf24" font-family="{FONT}" font-size="10.5" font-weight="700">Enforce Zero-Egress</text>',
        '  <ellipse cx="622" cy="486" rx="96" ry="26" fill="#162e39" stroke="#a78bfa" stroke-width="1.5"/>',
        f'  <text x="622" y="490" text-anchor="middle" fill="#c4b5fd" font-family="{FONT}" font-size="10.5" font-weight="700">Apply 1.5x Celtic Bonus</text>',
        # Actor -> UC links
        '  <line x1="184" y1="165" x2="240" y2="172" stroke="#14b8a6" stroke-width="1.5"/>',
        '  <line x1="184" y1="175" x2="240" y2="250" stroke="#14b8a6" stroke-width="1.5"/>',
        '  <line x1="184" y1="260" x2="240" y2="178" stroke="#38bdf8" stroke-width="1.5"/>',
        '  <line x1="184" y1="260" x2="240" y2="256" stroke="#38bdf8" stroke-width="1.5"/>',
        '  <line x1="184" y1="355" x2="240" y2="346" stroke="#f59e0b" stroke-width="1.5"/>',
        '  <line x1="184" y1="450" x2="240" y2="440" stroke="#f43f5e" stroke-width="1.5"/>',
        '  <line x1="184" y1="546" x2="240" y2="534" stroke="#a78bfa" stroke-width="1.5"/>',
        # Include / Extend dashed arrows
        '  <line x1="488" y1="178" x2="530" y2="206" stroke="#2dd4bf" stroke-width="1.3" stroke-dasharray="4,3" marker-end="url(#arrT)"/>',
        '  <line x1="488" y1="346" x2="526" y2="346" stroke="#f59e0b" stroke-width="1.3" stroke-dasharray="4,3" marker-end="url(#arrG)"/>',
        '  <line x1="488" y1="432" x2="546" y2="368" stroke="#f59e0b" stroke-width="1.3" stroke-dasharray="4,3" marker-end="url(#arrG)"/>',
        '  <line x1="560" y1="468" x2="424" y2="282" stroke="#a78bfa" stroke-width="1.3" stroke-dasharray="4,3" marker-end="url(#arrB)"/>',
        f'  <text x="488" y="180" fill="#2dd4bf" font-family="{MONO}" font-size="9">«include»</text>',
        f'  <text x="488" y="338" fill="#fbbf24" font-family="{MONO}" font-size="9">«include»</text>',
        f'  <text x="518" y="424" fill="#c4b5fd" font-family="{MONO}" font-size="9">«extend»</text>',
        # Right Column: CT537 Page 7 Formal Use Case Description Template!
        _box(
            758,
            92,
            436,
            552,
            "CT537 Page-7 Use Case Description Template (UC3: Vault Audit)",
            [
                "Use Case: UC3 — Audit Private Vault Against UK/ROI Statutes",
                "Scope: Cianfhoghlaim / sruth/ciandlithe (BLIG v1)",
                "Level: User Goal (Subfunction: Enforce Zero-Egress)",
                "Primary Actor: Self-Representing Litigant / Legal Reviewer",
                "Stakeholders & Interests:",
                "  - Claimant: affordable, accurate statutory citations",
                "  - Regulator (DPC/GDPR): zero PII cloud egress",
                "  - Court / Tribunal: human-verified, non-auto-submitted",
                "Preconditions:",
                "  - Apple SEP FileVault unlocked; stedding/dlithe_vault/ mounted",
                "  - Local Unsloth Gemma 4 (:8888) healthy; INTRANET_AIRGAP=1",
                "Minimal Guarantees (Fail-Closed):",
                "  - ZeroEgressViolationError aborts any outbound API/OTEL call",
                "  - auto_submitted=False strictly enforced on all forms",
                "Success Guarantees:",
                "  - Chronology & FACTS-grounded statute links persisted locally",
                "Main Success Scenario:",
                "  1. Actor selects local bundle in stedding/dlithe_vault/",
                "  2. System runs Docling (:5001) + local Gemma 4 (:8888)",
                "  3. System cross-references read-only DuckLake statutes",
                "  4. System renders reviewable dossier with page citations",
                "Extensions:",
                "  2a. Cloud model requested -> Guard raises ZeroEgressError",
                "  3a. Statute amended -> Graphiti returns valid_from window",
                "Secondary System Actors: Pocket ID v3 · Locket v0.4 · Gemma 4",
            ],
            accent="#f59e0b",
        ),
        "</svg>\n",
    ]
    return "\n".join(out)


def build_05_uml_activity_swimlanes() -> str:
    w, h = 1220, 660
    out = [
        _hdr(
            w,
            h,
            "5. Formal UML Activity Diagram with Swimlanes, Guards & Parallel Fork/Join Bars",
            "Mirrors CT537 Behavioural Activity Modelling (se_exam_prep_cian.pdf p. 6 & 19/20 Q3a): 5 swimlanes across Ingestion -> VLM -> Dagster -> Memory -> Edge",
            "CT537 · P. 6 · ACTIVITY SWIMLANE",
        ),
    ]
    lanes = [
        (28, 224, "1. Crawl4AI / Cache", "#14b8a6"),
        (262, 224, "2. VLM/OCR & Pydantic", "#38bdf8"),
        (496, 224, "3. dlt & Dagster RAGAS", "#f59e0b"),
        (730, 224, "4. DuckLake & Memory", "#a78bfa"),
        (964, 228, "5. Convex & Edge UI", "#2dd4bf"),
    ]
    for lx, lw, label, col in lanes:
        out.append(f'  <rect x="{lx}" y="90" width="{lw}" height="540" rx="8" fill="#092029" stroke="{col}" stroke-width="1.3"/>')
        out.append(f'  <rect x="{lx}" y="90" width="{lw}" height="28" rx="8" fill="{col}" fill-opacity="0.22"/>')
        out.append(f'  <text x="{lx + lw // 2}" y="109" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11.5" font-weight="700">{escape(label)}</text>')

    # Initial node
    out.extend([
        '  <circle cx="140" cy="144" r="10" fill="#2dd4bf"/>',
        '  <line x1="140" y1="154" x2="140" y2="176" stroke="#2dd4bf" stroke-width="1.8" marker-end="url(#arrT)"/>',
        # Action 1
        '  <rect x="46" y="178" width="188" height="44" rx="14" fill="#0d2b36" stroke="#14b8a6" stroke-width="1.5"/>',
        f'  <text x="140" y="204" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11">Check Local Scrape Cache</text>',
        # Decision Diamond: Zone-B?
        '  <polygon points="140,248 192,276 140,304 88,276" fill="#162e39" stroke="#f59e0b" stroke-width="1.6"/>',
        f'  <text x="140" y="280" text-anchor="middle" fill="#fbbf24" font-family="{FONT}" font-size="10.5" font-weight="700">Zone-B?</text>',
        '  <line x1="140" y1="222" x2="140" y2="246" stroke="#2dd4bf" stroke-width="1.6" marker-end="url(#arrT)"/>',
        # Branch [Zone-A] -> Tier 1 Gemini 4, Branch [Zone-B] -> Local Gemma 4 :8888
        '  <polyline points="192,276 236,276 236,204 282,204" fill="none" stroke="#2dd4bf" stroke-width="1.6" marker-end="url(#arrT)"/>',
        '  <polyline points="140,304 140,362 282,362" fill="none" stroke="#f59e0b" stroke-width="1.6" marker-end="url(#arrG)"/>',
        f'  <text x="202" y="266" fill="#2dd4bf" font-family="{MONO}" font-size="9.5">[Zone-A]</text>',
        f'  <text x="150" y="348" fill="#fbbf24" font-family="{MONO}" font-size="9.5">[Zone-B air-gap]</text>',
        # Lane 2 actions
        '  <rect x="284" y="180" width="180" height="48" rx="14" fill="#0d2b36" stroke="#38bdf8" stroke-width="1.5"/>',
        f'  <text x="374" y="201" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11">Docling + Gemini 4 Neon</text>',
        f'  <text x="374" y="217" text-anchor="middle" fill="#93c5fd" font-family="{MONO}" font-size="9.5">response_json_schema</text>',
        '  <rect x="284" y="338" width="180" height="48" rx="14" fill="#0d2b36" stroke="#f59e0b" stroke-width="1.5"/>',
        f'  <text x="374" y="359" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11">Docling + Gemma 4 :8888</text>',
        f'  <text x="374" y="375" text-anchor="middle" fill="#fbbf24" font-family="{MONO}" font-size="9.5">ZeroEgress Guard</text>',
        # Merge into Pydantic v2 validation
        '  <rect x="284" y="446" width="180" height="48" rx="14" fill="#0d2b36" stroke="#2dd4bf" stroke-width="1.6"/>',
        f'  <text x="374" y="467" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11">Validate Pydantic v2</text>',
        f'  <text x="374" y="483" text-anchor="middle" fill="#cbd5e1" font-family="{MONO}" font-size="9.5">schemas_src/ (900)</text>',
        '  <polyline points="374,228 374,324 374,338" fill="none" stroke="none"/>',
        '  <polyline points="464,204 478,204 478,470 466,470" fill="none" stroke="#38bdf8" stroke-width="1.5" marker-end="url(#arrB)"/>',
        '  <line x1="374" y1="386" x2="374" y2="444" stroke="#f59e0b" stroke-width="1.5" marker-end="url(#arrG)"/>',
        # Lane 3: dlt merge -> RAGAS decision
        '  <line x1="464" y1="470" x2="516" y2="470" stroke="#2dd4bf" stroke-width="1.6" marker-end="url(#arrT)"/>',
        '  <rect x="518" y="446" width="180" height="48" rx="14" fill="#0d2b36" stroke="#f59e0b" stroke-width="1.5"/>',
        f'  <text x="608" y="467" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11">dlt Merge Materialise</text>',
        f'  <text x="608" y="483" text-anchor="middle" fill="#cbd5e1" font-family="{MONO}" font-size="9.5">content_hash PK</text>',
        '  <line x1="608" y1="446" x2="608" y2="334" stroke="#f59e0b" stroke-width="1.6" marker-end="url(#arrG)"/>',
        '  <polygon points="608,274 676,304 608,334 540,304" fill="#162e39" stroke="#f59e0b" stroke-width="1.6"/>',
        f'  <text x="608" y="308" text-anchor="middle" fill="#fbbf24" font-family="{FONT}" font-size="10.5" font-weight="700">RAGAS Pass?</text>',
        # Reject loop
        '  <rect x="518" y="164" width="180" height="44" rx="14" fill="#2f1717" stroke="#f43f5e" stroke-width="1.5"/>',
        f'  <text x="608" y="190" text-anchor="middle" fill="#fca5a5" font-family="{FONT}" font-size="11">Quarantine &amp; Langfuse Log</text>',
        '  <line x1="608" y1="274" x2="608" y2="210" stroke="#f43f5e" stroke-width="1.5" marker-end="url(#arrG)"/>',
        f'  <text x="616" y="246" fill="#fca5a5" font-family="{MONO}" font-size="9.5">[fail]</text>',
        # Lane 4: Parallel Fork Bar -> 3 concurrent writes -> Join Bar
        '  <line x1="676" y1="304" x2="746" y2="304" stroke="#2dd4bf" stroke-width="1.8" marker-end="url(#arrT)"/>',
        f'  <text x="684" y="295" fill="#2dd4bf" font-family="{MONO}" font-size="9.5">[pass]</text>',
        '  <rect x="748" y="182" width="188" height="7" rx="2" fill="#f59e0b"/>',
        f'  <text x="842" y="175" text-anchor="middle" fill="#fbbf24" font-family="{MONO}" font-size="9.5">FORK (parallel sync)</text>',
        '  <rect x="756" y="220" width="172" height="42" rx="12" fill="#0d2b36" stroke="#14b8a6" stroke-width="1.4"/>',
        f'  <text x="842" y="245" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="10.5">DuckLake / Iceberg Commit</text>',
        '  <rect x="756" y="282" width="172" height="42" rx="12" fill="#0d2b36" stroke="#38bdf8" stroke-width="1.4"/>',
        f'  <text x="842" y="307" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="10.5">CocoIndex -> LanceDB 768d</text>',
        '  <rect x="756" y="344" width="172" height="42" rx="12" fill="#0d2b36" stroke="#a78bfa" stroke-width="1.4"/>',
        f'  <text x="842" y="369" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="10.5">Cognee &amp; Graphiti Episode</text>',
        '  <rect x="748" y="422" width="188" height="7" rx="2" fill="#f59e0b"/>',
        f'  <text x="842" y="444" text-anchor="middle" fill="#fbbf24" font-family="{MONO}" font-size="9.5">JOIN (all 3 committed)</text>',
        # Lane 5: Publish Convex + Workers Edge -> Final Node
        '  <line x1="936" y1="425" x2="984" y2="425" stroke="#2dd4bf" stroke-width="1.8" marker-end="url(#arrT)"/>',
        '  <rect x="986" y="398" width="184" height="52" rx="14" fill="#0d2b36" stroke="#2dd4bf" stroke-width="1.5"/>',
        f'  <text x="1078" y="420" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11">Push Convex &amp; Edge JSON</text>',
        f'  <text x="1078" y="436" text-anchor="middle" fill="#94a3b8" font-family="{MONO}" font-size="9.5">Bombadil LTL Verify</text>',
        '  <line x1="1078" y1="450" x2="1078" y2="546" stroke="#2dd4bf" stroke-width="1.8" marker-end="url(#arrT)"/>',
        # UML Final Activity Node (bullseye)
        '  <circle cx="1078" cy="566" r="14" fill="none" stroke="#2dd4bf" stroke-width="2"/>',
        '  <circle cx="1078" cy="566" r="8" fill="#2dd4bf"/>',
        "</svg>\n",
    ])
    return "\n".join(out)


def build_06_uml_sequence() -> str:
    w, h = 1220, 680
    out = [
        _hdr(
            w,
            h,
            "6. Formal UML Sequence / Interaction Diagram — 4-Layer Auth -> ADK 2.16 -> AG-UI SSE",
            "Mirrors CT537 Interaction/Sequence Modelling (se_exam_prep_cian.pdf p. 6 & 19/20 Q2b): lifelines, focus-of-control activation bars, alt/loop frames & returns",
            "CT537 · P. 6 · SEQUENCE DIAGRAM",
        ),
    ]
    lifelines = [
        (90, "Browser UI\n(TanStack+A2UI)", "#2dd4bf"),
        (285, "Pangolin EE +\nPocket ID / TinyAuth", "#f59e0b"),
        (495, "Hono/oRPC :4010\n+ Locket v0.4 tmpfs", "#38bdf8"),
        (715, "Google ADK 2.16+\nAgent Fleet", "#a78bfa"),
        (930, "DuckLake +\nLanceDB / Graphiti", "#14b8a6"),
        (1125, "Self-Hosted\nConvex :3210", "#fbbf24"),
    ]
    for lx, label, col in lifelines:
        l1, l2 = label.split("\n")
        out.append(f'  <rect x="{lx - 76}" y="92" width="152" height="44" rx="7" fill="#0d2b36" stroke="{col}" stroke-width="1.6"/>')
        out.append(f'  <text x="{lx}" y="111" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="11" font-weight="700">{escape(l1)}</text>')
        out.append(f'  <text x="{lx}" y="127" text-anchor="middle" fill="#94a3b8" font-family="{MONO}" font-size="9.5">{escape(l2)}</text>')
        out.append(f'  <line x1="{lx}" y1="136" x2="{lx}" y2="636" stroke="#334155" stroke-width="1.4" stroke-dasharray="6,5"/>')

    # Activation focus-of-control bars
    bars = [
        (84, 162, 444, "#2dd4bf"),
        (279, 174, 82, "#f59e0b"),
        (489, 214, 344, "#38bdf8"),
        (709, 276, 260, "#a78bfa"),
        (924, 314, 118, "#14b8a6"),
        (1119, 466, 92, "#fbbf24"),
    ]
    for bx, by, bh, col in bars:
        out.append(f'  <rect x="{bx}" y="{by}" width="12" height="{bh}" rx="2" fill="{col}" fill-opacity="0.32" stroke="{col}" stroke-width="1.2"/>')

    def _msg(x1: int, x2: int, y: int, label: str, *, dashed: bool = False, col: str = "#2dd4bf") -> str:
        arr = "arrT" if col == "#2dd4bf" else ("arrG" if col == "#f59e0b" else "arrB")
        ds = ' stroke-dasharray="5,4"' if dashed else ""
        tx = (x1 + x2) // 2
        return (
            f'  <line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{col}" stroke-width="1.6"{ds} marker-end="url(#{arr})"/>\n'
            f'  <text x="{tx}" y="{y - 6}" text-anchor="middle" fill="#e2e8f0" font-family="{MONO}" font-size="10">{escape(label)}</text>'
        )

    out.extend([
        _msg(96, 279, 180, "1. HTTPS + WebAuthn Passkey / PKCE S256", col="#f59e0b"),
        _msg(291, 489, 218, "2. ForwardAuth + Remote-User + Step-CA mTLS", col="#f59e0b"),
        _msg(501, 709, 282, "3. oRPC invoke(ctx, Locket 0400 tmpfs creds)", col="#38bdf8"),
        # alt combined fragment (Zone-A vs Zone-B)
        '  <rect x="650" y="302" width="340" height="142" rx="6" fill="none" stroke="#f59e0b" stroke-width="1.3" stroke-dasharray="5,3"/>',
        '  <rect x="650" y="302" width="142" height="20" rx="4" fill="#f59e0b" fill-opacity="0.25"/>',
        f'  <text x="658" y="316" fill="#fbbf24" font-family="{MONO}" font-size="9.5" font-weight="700">alt [Zone-A / Zone-B]</text>',
        _msg(721, 924, 348, "4a. [Zone-A] SQL + lance_scan() + Gemini 4", col="#2dd4bf"),
        '  <line x1="650" y1="370" x2="990" y2="370" stroke="#f59e0b" stroke-width="1" stroke-dasharray="4,4"/>',
        _msg(721, 924, 396, "4b. [Zone-B] Local DuckDB + Gemma 4 :8888", col="#f59e0b"),
        _msg(924, 721, 428, "5. Verified rows + SHA-256 citation anchors", dashed=True, col="#2dd4bf"),
        # loop combined fragment (AG-UI SSE stream)
        '  <rect x="66" y="458" width="1086" height="122" rx="6" fill="none" stroke="#38bdf8" stroke-width="1.3" stroke-dasharray="5,3"/>',
        '  <rect x="66" y="458" width="176" height="20" rx="4" fill="#38bdf8" fill-opacity="0.25"/>',
        f'  <text x="74" y="472" fill="#93c5fd" font-family="{MONO}" font-size="9.5" font-weight="700">loop [AG-UI 1.0 SSE deltas]</text>',
        _msg(721, 1119, 496, "6. Persist reactive study/audit mutation (dual-OIDC JWT)", col="#f59e0b"),
        _msg(709, 501, 526, "7. Stream TEXT_DELTA + STATE_DELTA + A2UI surface", dashed=True, col="#38bdf8"),
        _msg(489, 96, 558, "8. Render CopilotKit v2 + bounded @cianfhoghlaim/a2ui", dashed=True, col="#2dd4bf"),
        _msg(1119, 96, 602, "9. Convex WebSocket live reactive subscription update", dashed=True, col="#f59e0b"),
        "</svg>\n",
    ])
    return "\n".join(out)


def build_07_uml_state_machine() -> str:
    w, h = 1220, 680
    out = [
        _hdr(
            w,
            h,
            "7. Formal Orthogonal UML Behavioral State Machine — Dual-Zone Security × 5-Rung Evidence",
            "Mirrors CT537 handwritten Orthogonal Coffee-Maker & Car-Wash State Machines (se_exam_prep_cian.pdf pp. 9–10): concurrent regions, entry/do/exit & [guards]",
            "CT537 · PP. 9–10 · STATE MACHINE",
        ),
        # Outer composite state: ActivePlatformRuntime
        '  <rect x="32" y="92" width="1156" height="556" rx="16" fill="#092029" stroke="#2dd4bf" stroke-width="2"/>',
        '  <line x1="32" y1="126" x2="1188" y2="126" stroke="#2dd4bf" stroke-width="1.3"/>',
        f'  <text x="52" y="114" fill="#f8fafc" font-family="{FONT}" font-size="13.5" font-weight="800">ActivePlatformRuntime (Orthogonal Composite State — Dashed Divider Separates Concurrent Regions)</text>',
        # Dashed orthogonal divider at y=384
        '  <line x1="32" y1="384" x2="1188" y2="384" stroke="#fbbf24" stroke-width="2" stroke-dasharray="10,7"/>',
        # REGION A (top): Dual-Zone Security & Locket v0.4 Failover
        f'  <text x="52" y="150" fill="#fbbf24" font-family="{MONO}" font-size="11" font-weight="700">REGION A — DUAL-ZONE SECURITY &amp; LOCKET v0.4.0 SECRET LIFECYCLE</text>',
        '  <circle cx="72" cy="242" r="9" fill="#2dd4bf"/>',
        '  <line x1="81" y1="242" x2="122" y2="242" stroke="#2dd4bf" stroke-width="1.8" marker-end="url(#arrT)"/>',
        _box(124, 186, 210, 114, "Locked / Cold Boot", ["entry / zero /run/secrets", "do / await Pocket ID SEP", "exit / verify Locket URI"], accent="#94a3b8"),
        '  <line x1="334" y1="242" x2="394" y2="242" stroke="#2dd4bf" stroke-width="1.8" marker-end="url(#arrT)"/>',
        f'  <text x="364" y="232" text-anchor="middle" fill="#cbd5e1" font-family="{MONO}" font-size="9">hydrate</text>',
        _box(396, 186, 216, 114, "Hydrating (Infisical)", ["entry / mount 0400 tmpfs", "do / fetch infisical://", "timeout [>5s] -> OpenBao"], accent="#38bdf8"),
        # Choice pseudostate diamond
        '  <polygon points="694,218 726,242 694,266 662,242" fill="#162e39" stroke="#fbbf24" stroke-width="1.8"/>',
        '  <line x1="612" y1="242" x2="660" y2="242" stroke="#2dd4bf" stroke-width="1.8" marker-end="url(#arrT)"/>',
        # Upper branch: Zone-A Cloud Eligible
        '  <polyline points="694,218 694,186 812,186" fill="none" stroke="#2dd4bf" stroke-width="1.6" marker-end="url(#arrT)"/>',
        f'  <text x="756" y="178" text-anchor="middle" fill="#2dd4bf" font-family="{MONO}" font-size="9.5">[zone==A]</text>',
        _box(814, 152, 344, 90, "ZoneA_Cloud_Eligible", ["entry / enable Gemini 4 + Workers", "do / enforce osint_allowlist.yaml"], accent="#14b8a6"),
        # Lower branch: Zone-B Air-Gap Sealed
        '  <polyline points="694,266 694,308 812,308" fill="none" stroke="#f59e0b" stroke-width="1.8" marker-end="url(#arrG)"/>',
        f'  <text x="756" y="326" text-anchor="middle" fill="#fbbf24" font-family="{MONO}" font-size="9.5">[zone==B || vault]</text>',
        _box(814, 266, 344, 94, "ZoneB_AirGap_Sealed", ["entry / block WAN &amp; cloud OTEL", "do / route ONLY Gemma 4 :8888", "cloud_call / raise ZeroEgressError"], accent="#f59e0b"),
        # Failover self-loop note under Hydrating
        '  <path d="M 504 300 C 504 348, 396 348, 396 300" fill="none" stroke="#f59e0b" stroke-width="1.4" stroke-dasharray="4,3" marker-end="url(#arrG)"/>',
        f'  <text x="452" y="352" text-anchor="middle" fill="#fbbf24" font-family="{MONO}" font-size="9">[infisical_down] / failover openbao://</text>',
        # REGION B (bottom): 5-Rung Evidence Ladder & Verification Lifecycle
        f'  <text x="52" y="410" fill="#2dd4bf" font-family="{MONO}" font-size="11" font-weight="700">REGION B — 5-RUNG FORMATIVE EVIDENCE LADDER (TUATHA &amp; DEV_PEDAGOGY PRIMM)</text>',
        '  <circle cx="72" cy="516" r="9" fill="#2dd4bf"/>',
        '  <line x1="81" y1="516" x2="112" y2="516" stroke="#2dd4bf" stroke-width="1.8" marker-end="url(#arrT)"/>',
        _box(114, 456, 178, 120, "R1: Hypothesis", ["entry / PRIMM Predict", "do / log intent &amp; scope", "guard: [plan_drafted]"], accent="#14b8a6"),
        _box(322, 456, 182, 120, "R2: Plan Critiqued", ["entry / OpenSpec check", "do / review &amp; refine", "guard: [user_approved]"], accent="#38bdf8"),
        _box(534, 456, 186, 120, "R3: Static &amp; Unit", ["do / ruff + tsc + pytest", "do / schemas_src check", "guard: [0_failures]"], accent="#f59e0b"),
        _box(750, 456, 186, 120, "R4: PBT &amp; RAGAS", ["do / Bombadil LTL fuzz", "do / stack-doctor 0 CRIT", "guard: [ragas >= 0.85]"], accent="#a78bfa"),
        _box(966, 456, 188, 120, "R5: GitOps Attested", ["entry / Komodo + Edge", "do / emit CredAnchor", "exit / archive proof"], accent="#2dd4bf"),
        '  <line x1="292" y1="516" x2="319" y2="516" stroke="#2dd4bf" stroke-width="1.8" marker-end="url(#arrT)"/>',
        '  <line x1="504" y1="516" x2="531" y2="516" stroke="#38bdf8" stroke-width="1.8" marker-end="url(#arrB)"/>',
        '  <line x1="720" y1="516" x2="747" y2="516" stroke="#f59e0b" stroke-width="1.8" marker-end="url(#arrG)"/>',
        '  <line x1="936" y1="516" x2="963" y2="516" stroke="#2dd4bf" stroke-width="1.8" marker-end="url(#arrT)"/>',
        # Regression fallback arrow R4 -> R2
        '  <polyline points="843,576 843,618 413,618 413,578" fill="none" stroke="#f43f5e" stroke-width="1.4" stroke-dasharray="5,3" marker-end="url(#arrG)"/>',
        f'  <text x="628" y="611" text-anchor="middle" fill="#fca5a5" font-family="{MONO}" font-size="9.5">[invariant_violated] / record corrective lesson -> active_lessons_cache.db</text>',
        "</svg>\n",
    ]
    return "\n".join(out)


def build_08_dfd_component_deployment_caos() -> str:
    w, h = 1240, 720
    out = [
        _hdr(
            w,
            h,
            "8. Data Flow Diagram (DFD L0/L1), UML Component Isolation, Deployment & CT861 CAOS Memory Hierarchy",
            "Combines CT537 Component/Deployment/DFD schematics with Cian's CT861 handwritten Athbhreithniú CAOS (RISC energy + 6-tier memory hierarchy)",
            "CT537 + CT861 · DFD / DEPLOY / CAOS",
        ),
        # Top half left: DFD Level 1
        _box(
            28,
            92,
            586,
            282,
            "A. Data Flow Diagram (DFD Level 1 — External Entities, Processes, Data Flows & Stores)",
            [
                "[E1: 8 Ministries / Statutes] --(PDFs / HTML)--> (P1: Crawl4AI + 4-Path VLM OCR)",
                "[E2: Local Vaults / MobileSync] --(Zone-B AirGap)--> (P1: Docling + Gemma 4 :8888)",
                "(P1) --(Typed Pydantic v2 JSON)--> (P2: dlt Merge + Dagster RAGAS Gate)",
                "(P2) --(Parquet / Arrow)--> [D1: DuckLake + Garage S3 + Lakekeeper Iceberg]",
                "(P2) --(768-d Embeddings)--> [D2: LanceDB RRF + Cognee + Graphiti FalkorDB]",
                "[D1 + D2] --(Federated lance_scan SQL)--> (P3: ADK 2.16 Agents & Edge Builder)",
                "(P3) --(AG-UI SSE / <75 KiB JSON)--> [E3: Learners, Teachers, Litigants, Analysts]",
                "",
                "DFD Conservation Law: Zero unvalidated flows bypass P2; Zero Zone-B flows reach E3-public.",
            ],
            accent="#14b8a6",
        ),
        # Top half right: UML Component Isolation
        _box(
            634,
            92,
            578,
            282,
            "B. UML Component Diagram («component» Lollipop/Socket Isolation Law)",
            [
                "«component» packages/* + schemas_src/ (900 Pydantic v2 + Zod v4)",
                "   └── provides lollipop ○── IModelRegistry, IDltCommon, IStructuredOutput",
                "",
                "Bounded Vertical Components (consume ○ via socket ⊂ — NEVER import each other):",
                "   • «component» cianfhoghlaim-biep   ⊂── schemas_src, dlt_common",
                "   • «component» sruth/cianchosaint   ⊂── schemas_src, civic_resolver",
                "   • «component» sruth/ciandlithe     ⊂── schemas_src, dlt_common",
                "   • «component» sruth/ciancheiltis   ⊂── schemas_src, model_registry",
                "   • «component» sruth/tuatha         ⊂── schemas_src, web3_credentials",
                "   • «component» sruth/crypteolas     ⊂── web3_credentials (Shamir/PQC)",
                "Static CI Enforcement: zero cross-sruth import graph violations.",
            ],
            accent="#38bdf8",
        ),
        # Bottom half left: 3-Node RISC/ARM64 Deployment Diagram
        _box(
            28,
            396,
            586,
            290,
            "C. UML Deployment Diagram (3 RISC/ARM64 Nodes — CT861 RISC Energy Rationale)",
            [
                "«device · Apple Silicon RISC» bunchloch (MacBook Pro M4 Max · 128 GB @ 546 GB/s)",
                "   ├── Apple SEP L4 Microkernel (Passkeys + FileVault) & ./stedding/ Zone-B",
                "   └── Unsloth Gemma 4 (:8888 Metal) · Docling (:5001) · Crawl4AI (:11235)",
                "          ║ Outbound-Only Newt 1.23 WireGuard (Zero Open Laptop Ports)",
                "«executionEnv · Linux ARM64» arm1-oci (Oracle Cloud 24/7 · ufw + DOCKER-USER)",
                "   ├── Pangolin EE 1.29 + Pocket ID v3 + TinyAuth v5.2 + Step-CA mTLS",
                "   ├── Multi-Provider Locket v0.4.0 (0400 RAM tmpfs) + Infisical -> OpenBao",
                "   └── Forgejo v11 · Komodo v2.4 (116 stacks) · Shared Lakehouse · Convex :3210",
                "          ║ Pull-Based Edge Deploy (Zone-A Public Snapshots Only)",
                "«edge · V8 Isolates» Cloudflare Workers (demo.cianfhoghlaim.ie · $0/mo)",
            ],
            accent="#f59e0b",
        ),
        # Bottom half right: CT861 CAOS 6-Tier Memory Hierarchy mapped to Cianfhoghlaim!
        _box(
            634,
            396,
            578,
            290,
            "D. CT861 Athbhreithniú CAOS — 6-Tier Memory Hierarchy Mapped to Platform Storage",
            [
                "Tier 1 · Registers / SEP L4  | Sub-ns  | Hardware passkeys, FileVault SKP, EMTE",
                "Tier 2 · L1/L2/L3 & RAM tmpfs| ns      | Locket v0.4.0 0400 /run/secrets (volatile)",
                "Tier 3 · Unified DRAM (128GB)| 546GB/s | DuckDB 1.5.5 Arrow zero-copy & Gemma 4 KV",
                "Tier 4 · Local NVMe SSD      | us      | LanceDB 768-d FTS/ANN & SQLite FTS5 hook",
                "Tier 5 · Object Store (S3)   | ms      | Garage S3 v2.3 (7 buckets) + Lakekeeper",
                "Tier 6 · Cold Archive / Tape | s-min   | Nightly rclone XSalsa20+Poly1305 -> 20TB",
                "",
                "Direct Lineage from Cian's CT861 Handwritten Notes (athbhreithni_caos.pdf):",
                "  • 'Energy-sensitive devices use RISC' -> Apple M4 Max + ARM64 arm1-oci",
                "  • 'Locality of reference + write-back cache' -> CocoIndex memo + local scrapes",
                "  • 'Interrupt-driven DMA vs polling' -> Dagster sensors + reactive Convex WS",
            ],
            accent="#a78bfa",
        ),
        "</svg>\n",
    ]
    return "\n".join(out)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    targets = {
        "01-se-sdlc-and-project-organisation-models.svg": build_01_sdlc_and_org_models(),
        "02-uml-class-diagram-core-domain.svg": build_02_uml_class_diagram(),
        "03-chen-crowsfoot-eerd-lakehouse.svg": build_03_chen_eerd(),
        "04-uml-use-case-diagram-actors-boundaries.svg": build_04_uml_use_case(),
        "05-uml-activity-swimlane-pipeline.svg": build_05_uml_activity_swimlanes(),
        "06-uml-sequence-interaction-agui-auth.svg": build_06_uml_sequence(),
        "07-uml-state-machine-airgap-and-tuatha.svg": build_07_uml_state_machine(),
        "08-dfd-component-deployment-caos-hierarchy.svg": build_08_dfd_component_deployment_caos(),
    }
    for fname, svg in targets.items():
        p = OUT_DIR / fname
        p.write_text(svg, encoding="utf-8")
        print(f"Wrote {p.relative_to(REPO_ROOT)} ({len(svg):,} bytes)")


if __name__ == "__main__":
    main()
