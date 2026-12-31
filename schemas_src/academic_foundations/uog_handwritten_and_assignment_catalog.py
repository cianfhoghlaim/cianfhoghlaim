"""Typed Pydantic v2 catalog of UoG HDip CS & Honours Mathematics artefacts and SE schematics.

Single source of truth consumed by:
  - `dlt_sources/local/academic_context_source.py` (`academic_abstraction_bridges` resource)
  - `scripts/mcp/design-system-server.py` (MCP #9: `list_se_schematics_and_org_models`,
    `search_academic_foundations`, `map_repo_path_to_academic_modules`)
  - `scripts/hooks/antigravity_context_inject.py` & `dlt_sources/local/dev_pedagogy_source.py`
    (Turn-0 <150 ms SQLite FTS5 auto-recall of academic & schematic foundations)
  - `scripts/leabharlann/context_engine.py` (handwritten schematic search enrichment)

Strictly read-only with respect to `/Users/cianmacandeisigh/dev/leabharlann/`.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ArtefactRole(StrEnum):
    HANDWRITTEN_STUDY_PLAN = "HANDWRITTEN_STUDY_PLAN"
    HANDWRITTEN_SCHEMATIC = "HANDWRITTEN_SCHEMATIC"
    SOLVED_ASSIGNMENT_OR_REPORT = "SOLVED_ASSIGNMENT_OR_REPORT"
    BILINGUAL_GA_STEM = "BILINGUAL_GA_STEM"
    EXAM_OR_LECTURE_REF = "EXAM_OR_LECTURE_REF"


class AcademicSchematicSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    schematic_id: str
    title: str
    module_code: str
    source_artefact: str
    svg_path: str
    generator_script: str = "scripts/docs/generate_se_schematics_svgs.py"
    notation_family: str
    key_constructs: tuple[str, ...]
    repo_targets: tuple[str, ...]


class ModuleToCodebaseBridge(BaseModel):
    model_config = ConfigDict(frozen=True)

    bridge_id: str
    module_code: str
    module_title: str
    programme: str
    timeline_year: str
    source_dir: str
    key_personal_artefacts: tuple[str, ...]
    artefact_role: ArtefactRole
    abstract_principles: tuple[str, ...]
    handwritten_digest: str
    repo_targets: tuple[str, ...]
    keywords: tuple[str, ...] = Field(default_factory=tuple)


CANONICAL_SE_SCHEMATICS: tuple[AcademicSchematicSpec, ...] = (
    AcademicSchematicSpec(
        schematic_id="se_01_sdlc_org_models",
        title="SDLC, 7 Process Methodologies, PMBOK/PRINCE2, CMMI 1–5 & McCall Quality Atlas",
        module_code="CT537",
        source_artefact="ollscoil_na_gaillimhe/software_development/software_engineering_1/se_exam_prep_cian.pdf (pp. 1–5)",
        svg_path="docs/assets/schematics/01-se-sdlc-and-project-organisation-models.svg",
        notation_family="Process & Governance Methodologies",
        key_constructs=(
            "4-Phase Gradual Refinement SDLC",
            "Waterfall",
            "Parallel Development",
            "RAD Phased Development",
            "Prototyping",
            "Throwaway Prototyping",
            "Extreme Programming (XP)",
            "Scrum & Scrum-of-Scrums",
            "PMBOK 5x10",
            "PRINCE2",
            "CMMI Levels 1-5",
            "ISO 9001:2015",
            "McCall 11 Quality Factors",
            "CASE Code Generation Tradeoffs",
        ),
        repo_targets=("docs/REPOSITORY-HISTORY-RETROSPECTIVE.md", "openspec/", "schemas_src/", "bonneagar/"),
    ),
    AcademicSchematicSpec(
        schematic_id="se_02_uml_class",
        title="Formal UML 2.5 Class Diagram — Core Domain & Extraction Hierarchy",
        module_code="CT537",
        source_artefact="ollscoil_na_gaillimhe/software_development/software_engineering_1/se_exam_prep_cian.pdf (pp. 6, 8)",
        svg_path="docs/assets/schematics/02-uml-class-diagram-core-domain.svg",
        notation_family="UML Structural",
        key_constructs=("Generalization", "Composition", "Aggregation", "Multiplicity", "Visibility (+/-/#)", "High Cohesion / Low Coupling"),
        repo_targets=("schemas_src/", "packages/structured-output/", "meaisinfhoghlaim/"),
    ),
    AcademicSchematicSpec(
        schematic_id="se_03_chen_eerd",
        title="Enhanced Entity-Relationship Diagram (Chen / Crow's-Foot EERD) — Unified Lakehouse",
        module_code="CT511",
        source_artefact="ollscoil_na_gaillimhe/software_development/ct511_databases/assignment_2/eerd_ca2_3.pdf",
        svg_path="docs/assets/schematics/03-chen-crowsfoot-eerd-lakehouse.svg",
        notation_family="Chen / EERD Data Modelling",
        key_constructs=("Weak Entity", "Identifying Relationship", "Derived Attribute", "Multivalued Attribute", "Disjoint Specialization (d)", "Overlapping Specialization (o)", "3NF/BCNF"),
        repo_targets=("dlt_sources/", "schemas_src/", "bonneagar/stacks/lakehouse/", "web/apps/cianfhoghlaim-nua/convex/"),
    ),
    AcademicSchematicSpec(
        schematic_id="se_04_uml_use_case",
        title="Formal UML Use Case Diagram & CT537 Page-7 Specification Template",
        module_code="CT537",
        source_artefact="ollscoil_na_gaillimhe/software_development/software_engineering_1/se_exam_prep_cian.pdf (pp. 6–7)",
        svg_path="docs/assets/schematics/04-uml-use-case-diagram-actors-boundaries.svg",
        notation_family="UML Behavioural",
        key_constructs=("System Boundary", "Primary/Secondary Actors", "<<include>>", "<<extend>>", "Preconditions", "Minimal/Success Guarantees", "Extensions"),
        repo_targets=("README.md", "sruth/ciandlithe/", "sruth/cianchosaint/", "sruth/tuatha/", "web/apps/cianfhoghlaim-nua/"),
    ),
    AcademicSchematicSpec(
        schematic_id="se_05_uml_activity",
        title="Formal UML Activity Diagram with 5 Swimlanes, Guards & Parallel Fork/Join Bars",
        module_code="CT537",
        source_artefact="ollscoil_na_gaillimhe/software_development/software_engineering_1/se_exam_prep_cian.pdf (p. 6)",
        svg_path="docs/assets/schematics/05-uml-activity-swimlane-pipeline.svg",
        notation_family="UML Behavioural",
        key_constructs=("Swimlanes", "Decision/Merge Diamonds", "[Guard Conditions]", "Fork/Join Synchronization Bars", "Initial/Final Nodes"),
        repo_targets=("orchestration/", "dlt_sources/", "cocoindex_flows/", "meaisinfhoghlaim/"),
    ),
    AcademicSchematicSpec(
        schematic_id="se_06_uml_sequence",
        title="Formal UML Sequence / Interaction Diagram — 4-Layer Auth -> ADK 2.16 -> AG-UI SSE",
        module_code="CT537",
        source_artefact="ollscoil_na_gaillimhe/software_development/software_engineering_1/se_exam_prep_cian.pdf (p. 6)",
        svg_path="docs/assets/schematics/06-uml-sequence-interaction-agui-auth.svg",
        notation_family="UML Behavioural (Interaction)",
        key_constructs=("Lifelines", "Activation Focus-of-Control Bars", "Synchronous Calls", "Dashed Returns", "alt/loop Combined Fragments"),
        repo_targets=("web/hono-api/", "agents/adk/", "bonneagar/pangolin/", "web/apps/cianfhoghlaim-nua/"),
    ),
    AcademicSchematicSpec(
        schematic_id="se_07_uml_state_machine",
        title="Formal Orthogonal UML Behavioral State Machine — Dual-Zone Security x 5-Rung Evidence",
        module_code="CT537",
        source_artefact="ollscoil_na_gaillimhe/software_development/software_engineering_1/se_exam_prep_cian.pdf (pp. 9–10)",
        svg_path="docs/assets/schematics/07-uml-state-machine-airgap-and-tuatha.svg",
        notation_family="UML Behavioural (State Machine)",
        key_constructs=("Orthogonal Concurrent Regions", "entry/do/exit Actions", "Choice Pseudostate", "Transition Triggers & [Guards]", "Composite State"),
        repo_targets=("bonneagar/locket-shim/", "sruth/tuatha/", "dlt_sources/local/dev_pedagogy_source.py", "observability/"),
    ),
    AcademicSchematicSpec(
        schematic_id="se_08_dfd_component_deploy_caos",
        title="Data Flow Diagram (DFD L0/L1), UML Component Isolation, 3-Node Deployment & CT861 CAOS Memory Hierarchy",
        module_code="CT537+CT861",
        source_artefact="ollscoil_na_gaillimhe/software_development/ct861_computer_architecture_and_operating_systems/athbhreithni_caos.pdf",
        svg_path="docs/assets/schematics/08-dfd-component-deployment-caos-hierarchy.svg",
        notation_family="DFD + UML Component/Deployment + Computer Architecture",
        key_constructs=("DFD External Entities/Processes/Stores", "Component Lollipop/Socket", "3-Node RISC Deployment", "6-Tier CAOS Memory Hierarchy"),
        repo_targets=("bonneagar/", "sruth/", "docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md"),
    ),
)


ACADEMIC_ABSTRACTION_BRIDGES: tuple[ModuleToCodebaseBridge, ...] = (
    ModuleToCodebaseBridge(
        bridge_id="uog_ct537_software_engineering",
        module_code="CT537",
        module_title="Software Engineering Methods",
        programme="HDip in Software Design & Development",
        timeline_year="2021–2022",
        source_dir="ollscoil_na_gaillimhe/software_development/software_engineering_1",
        key_personal_artefacts=("se_exam_prep_cian.pdf", "software_engineering_past_exams/software_eng13_14..19_20.PDF"),
        artefact_role=ArtefactRole.HANDWRITTEN_STUDY_PLAN,
        abstract_principles=(
            "4-phase SDLC gradual refinement, high cohesion & low coupling, 7 process methodologies (Waterfall, Parallel Dev, RAD Phased, Prototyping, Throwaway Prototyping, XP, Scrum-of-Scrums)",
            "PMBOK 5x10, PRINCE2, CMMI 1–5, ISO 9001:2015, McCall 11 Quality Factors, CASE codegen tradeoffs",
            "Full UML schematic suite: Class, Use Case + Spec Template, Activity Swimlanes, Sequence, Orthogonal Behavioral State Machine",
        ),
        handwritten_digest="10-page handwritten study plan & solved UML Class (Library), Orthogonal Coffee-Maker State Machine (18/19 Q3), and Car-Wash State Machine (19/20 Q4a). Explicitly warned that parallel subprojects are not independent and throwaway prototypes expose design flaws before clean rebuild.",
        repo_targets=("docs/assets/schematics/", "docs/REPOSITORY-HISTORY-RETROSPECTIVE.md", "openspec/", "schemas_src/", "web/apps/cianfhoghlaim-nua/"),
        keywords=("diagram", "schematic", "uml", "class", "sequence", "activity", "state", "use case", "sdlc", "waterfall", "scrum", "agile", "pmbok", "cmmi", "quality", "architecture", "project organisation"),
    ),
    ModuleToCodebaseBridge(
        bridge_id="uog_ct511_databases",
        module_code="CT511",
        module_title="Databases",
        programme="HDip in Software Design & Development",
        timeline_year="2021–2022",
        source_dir="ollscoil_na_gaillimhe/software_development/ct511_databases",
        key_personal_artefacts=("assignment_2/eerd_ca2_3.pdf", "assignment_1/ct511_databases_ca1_finished.docx", "assignment_2/databases_ca2_3.docx", "sql_test/sql_test_cian.docx"),
        artefact_role=ArtefactRole.HANDWRITTEN_SCHEMATIC,
        abstract_principles=(
            "Chen EERD modelling: strong vs weak entities, identifying relationships, multivalued/derived/composite attributes, disjoint (d) vs overlapping (o) specialization lattices",
            "3NF/BCNF relational normalization, ACID integrity, deterministic composite primary keys",
        ),
        handwritten_digest="MOM&POP EERD (eerd_ca2_3.pdf) modelling disjoint ORDER(d:ONLINE/INSTORE) & EMPLOYEE(d:HOURLY/SALARIED) and overlapping PRODUCT(o:VINYL/MERCH) & EMPLOYEE(o:SALES/MANAGER) lattices — directly mirrored in ZoneA/ZoneB disjoint shards and DuckLake/LanceDB/Graphiti overlapping indexes.",
        repo_targets=("dlt_sources/", "schemas_src/", "bonneagar/stacks/lakehouse/", "motherduck/", "web/apps/cianfhoghlaim-nua/convex/"),
        keywords=("database", "eerd", "erd", "sql", "schema", "normalization", "ducklake", "postgres", "convex", "table", "entity"),
    ),
    ModuleToCodebaseBridge(
        bridge_id="uog_ct861_caos",
        module_code="CT861",
        module_title="Computer Architecture & Operating Systems",
        programme="HDip in Software Design & Development",
        timeline_year="2021–2022",
        source_dir="ollscoil_na_gaillimhe/software_development/ct861_computer_architecture_and_operating_systems",
        key_personal_artefacts=("athbhreithni_caos.pdf", "assignment_2/ct861_assignment_2_report.docx", "assignment_2/capture1.pcapng", "assignment_2/ping1.pcapng"),
        artefact_role=ArtefactRole.HANDWRITTEN_STUDY_PLAN,
        abstract_principles=(
            "RISC vs CISC power/transistor efficiency for energy-sensitive compute (Apple Silicon M4 Max + ARM64 arm1-oci)",
            "6-tier Memory Hierarchy & locality of reference (SEP/Registers -> 0400 RAM tmpfs -> Unified DRAM -> NVMe -> S3 -> Cold Archive)",
            "Interrupt-driven DMA vs polling (Dagster sensors + Convex WebSockets) & Wireshark packet inspection (Pangolin/Newt WireGuard)",
        ),
        handwritten_digest="8-page handwritten revision synthesis (athbhreithni_caos.pdf) covering Fetch-Execute, pipelining, RISC energy efficiency, addressing modes, interrupts/DMA, adders/flip-flops, and SRAM/DRAM/NVMe/Disk/Tape memory hierarchy.",
        repo_targets=("bonneagar/", "docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md", "bonneagar/locket-shim/", "bonneagar/pangolin/"),
        keywords=("architecture", "risc", "arm64", "apple", "memory", "cache", "tmpfs", "network", "wireguard", "packet", "os", "hardware"),
    ),
    ModuleToCodebaseBridge(
        bridge_id="uog_ct853_algorithmics",
        module_code="CT853",
        module_title="Algorithmics & Logical Methods",
        programme="HDip in Software Design & Development",
        timeline_year="2021–2022",
        source_dir="ollscoil_na_gaillimhe/software_development/ct853_algorithmics",
        key_personal_artefacts=("CT853 Assignment Cian Mac Liatháin.pdf", "Bubble Sort Correctness.pdf", "algorithms-2 2.jpg"),
        artefact_role=ArtefactRole.SOLVED_ASSIGNMENT_OR_REPORT,
        abstract_principles=(
            "Loop invariants, pre/postconditions, formal termination & correctness proofs, asymptotic complexity",
            "Directly operationalized in Antithesis Bombadil Linear Temporal Logic (LTL) invariants, Dagster R1–R6 conformance checks, and PR-STV Droop quota termination",
        ),
        handwritten_digest="Formal correctness & invariant proofs (Bubble Sort Correctness, CT853 Assignment) establishing proof-first verification discipline.",
        repo_targets=("web/apps/cianfhoghlaim-nua/tests/bombadil/", "orchestration/", "tests/", "scripts/"),
        keywords=("algorithm", "proof", "invariant", "correctness", "ltl", "bombadil", "testing", "verification", "complexity"),
    ),
    ModuleToCodebaseBridge(
        bridge_id="uog_ct870_ct874_ct545_programming",
        module_code="CT870+CT874+CT545",
        module_title="Internet Programming, Programming I & Enterprise Java",
        programme="HDip in Software Design & Development",
        timeline_year="2021–2022",
        source_dir="ollscoil_na_gaillimhe/software_development/ct545_enterprise_java_programming",
        key_personal_artefacts=("ct870_internet_programming/Assignment 1..3.docx", "ct874_programming_1/assignment_7/university_class.pdf", "ct545_enterprise_java_programming/assignment_2/assignment2_cian_mac_liath_in/car_showroom.java"),
        artefact_role=ArtefactRole.SOLVED_ASSIGNMENT_OR_REPORT,
        abstract_principles=(
            "Bounded generics, interface polymorphism, producer-consumer thread synchronization (car_showroom.java), and static edge SPA hosting (firebase.json)",
            "Matured into Python 3.13 generic StructuredModel[T], LazyPDFFactory (16 DocumentSource types), async CocoIndex GPU batching, and <75 KiB Cloudflare Workers edge apps",
        ),
        handwritten_digest="Java OOP/generics/concurrency assignments and early Firebase web deployments foreshadowing typed full-stack TanStack Start + Hono/oRPC + Workers edge.",
        repo_targets=("web/apps/cianfhoghlaim-nua/", "web/hono-api/", "meaisinfhoghlaim/document_factory/", "cocoindex_flows/"),
        keywords=("web", "frontend", "java", "oop", "generics", "concurrency", "tanstack", "hono", "workers", "edge"),
    ),
    ModuleToCodebaseBridge(
        bridge_id="uog_cs402_cryptography",
        module_code="CS402",
        module_title="Cryptography",
        programme="Honours Mathematics (UoG)",
        timeline_year="2020–2021",
        source_dir="ollscoil_na_gaillimhe/mata/cs402_cryptography",
        key_personal_artefacts=("Cryptography Exam Prep.pdf", "CS402- Past Paper 2019 Answers.pdf", "Assignment 2/cs402.py", "A2Q2-2.jpg", "EllipticCurves.pdf"),
        artefact_role=ArtefactRole.HANDWRITTEN_STUDY_PLAN,
        abstract_principles=(
            "Finite field arithmetic GF(p), Elliptic Curve Cryptography (ECC), ElGamal, number-theoretic hardness & cryptanalysis",
            "Directly powers Shamir Secret Sharing over GF(2^521-1), hybrid X25519+ML-KEM-768 & Ed25519+ML-DSA-65 PQC, Step-CA PKI, and rclone XSalsa20+Poly1305 encrypted backups",
        ),
        handwritten_digest="Handwritten crypto exam prep, solved 2019 past paper answers, Python cipher scripts (cs402.py), and elliptic-curve / finite-field problem sheets.",
        repo_targets=("sruth/crypteolas/", "packages/web3-credentials/", "sruth/cianchosaint/", "bonneagar/stacks/step-ca/"),
        keywords=("crypto", "cryptography", "shamir", "pqc", "elliptic", "security", "key", "encryption", "signing", "merkle"),
    ),
    ModuleToCodebaseBridge(
        bridge_id="uog_cs4423_networks",
        module_code="CS4423",
        module_title="Complex Networks",
        programme="Honours Mathematics (UoG)",
        timeline_year="2020–2021",
        source_dir="ollscoil_na_gaillimhe/mata/networks",
        key_personal_artefacts=("CS4423 - Networks/CianMacLiatháin_Exam.pdf", "CS4423 - Networks/CianMacLiatháin_Exam 2.pdf", "CS4423 - Networks/Exam Prep.pdf", "CS4423 - Networks/1ai-5.jpg", "CS4423 - Networks/Notebooks/data/ireland.adj"),
        artefact_role=ArtefactRole.HANDWRITTEN_STUDY_PLAN,
        abstract_principles=(
            "Bipartite graph projections, adjacency matrices, BFS shortest paths, degree/eigenvector/betweenness centrality, bow-tie directed graphs, hubs & authorities",
            "Directly powers 8-nation Curriculum Equivalency graphs, Cognee/Memgraph/FalkorDB/Graphiti KGs, and Garda/PSNI H3 CNI NIS2 cascade topology",
        ),
        handwritten_digest="Solved CS4423 exams, handwritten graph derivations (1ai-5.jpg), 9 Jupyter network notebooks, and ireland.adj graph datasets.",
        repo_targets=("cocoindex_flows/", "agents/meaisinfhoghlaim/memory/", "sruth/cianchosaint/", "sruth/tuatha/"),
        keywords=("network", "graph", "centrality", "bipartite", "cognee", "graphiti", "memgraph", "falkordb", "knowledge graph", "cascade"),
    ),
    ModuleToCodebaseBridge(
        bridge_id="uog_st311_st312_statistics",
        module_code="ST311+ST312+ISLP",
        module_title="Applied Statistics I & II + Statistical Learning",
        programme="Honours Mathematics (UoG)",
        timeline_year="2020–2021",
        source_dir="ollscoil_na_gaillimhe/mata/applied_statistics_1",
        key_personal_artefacts=("applied_statistics_report/report1..9_cian_mac_liathain.Rmd", "applied_statistics_2/assignment_2/assignment_2_anova.Rmd", "applied_statistics_2/assignment_3/assignment_3_logistic_regression.Rmd", "applied_statistics_2/st312_11476078_cian_mac_liathain.pdf", "ISLP_labs/Ch02..Ch13.ipynb"),
        artefact_role=ArtefactRole.SOLVED_ASSIGNMENT_OR_REPORT,
        abstract_principles=(
            "Non-parametric tests (Wilcoxon/Sign), multiple regression diagnostics, ANOVA, logistic regression, resampling, regularization & survival analysis",
            "Directly powers 12-party Shannon entropy & discourse statistics, PR-STV/FPTP electoral swing modelling, RAGAS score distributions, and classroom Plickers pre/post evaluation",
        ),
        handwritten_digest="9 full RMarkdown statistical reports, ANOVA/logistic regression assignments, R exam (11476078), and 12 ISLP Python notebooks.",
        repo_targets=("agents/adk/tools/party_discourse_statistics.py", "agents/adk/tools/british_isles_party_analytics.py", "motherduck/", "notebooks/", "observability/"),
        keywords=("statistics", "regression", "anova", "entropy", "inference", "probability", "elections", "ragas", "evaluation", "analytics"),
    ),
    ModuleToCodebaseBridge(
        bridge_id="uog_mp491_mp307_dynamical_modelling",
        module_code="MP491+MP307",
        module_title="Nonlinear Dynamical Systems & Mathematical Modelling II (Queueing & Control)",
        programme="Honours Mathematics (UoG)",
        timeline_year="2020–2021",
        source_dir="ollscoil_na_gaillimhe/mata/non_linear_systems",
        key_personal_artefacts=("cian_mac_liathain_assignment_1.pdf", "cian_mac_liathain_assignment_2.pdf", "summer_exam_11476078_cian_mac_liathain.pdf", "exam_papers/2a2020.jpg", "modelling_2/11476078 MP307.pdf", "modelling_2/Practicals/lab1_queue.ipynb"),
        artefact_role=ArtefactRole.SOLVED_ASSIGNMENT_OR_REPORT,
        abstract_principles=(
            "Phase-plane stability, Hopf bifurcations, M/M/1 & M/M/c queueing theory, and feedback control loops",
            "Directly informs LiteLLM/Pangolin AI Gateway rate & backpressure queues, Tuatha adaptive difficulty equilibrium, Sync Loop convergence, and bi-temporal stock->UX feedback loops",
        ),
        handwritten_digest="Solved MP491 nonlinear dynamics assignments & summer exam (11476078), handwritten phase portrait (2a2020.jpg), and MP307 queueing/population/control labs.",
        repo_targets=("sruth/tuatha/", "bonneagar/stacks/litellm/", "docs/PLATFORM-UX-STOCK-AND-CHANGELOG-TEMPORAL-GRAPH.md", "notebooks/"),
        keywords=("dynamical", "nonlinear", "bifurcation", "queue", "control", "stability", "feedback", "simulation", "modelling"),
    ),
    ModuleToCodebaseBridge(
        bridge_id="uog_ma378_numerical_gaeilge",
        module_code="MA378",
        module_title="Numerical Analysis II / Anailís Uimhriúil",
        programme="Honours Mathematics (UoG)",
        timeline_year="2020–2021",
        source_dir="ollscoil_na_gaillimhe/mata/numerical_analysis_2",
        key_personal_artefacts=("11476078_ma378_exam.pdf", "Anailís Uimhriúil.pdf", "problem_sheets/anail_s_numerical.pdf", "problem_sheets/11476078_problem_sheet_1_final.pdf", "Labs/Lab1_CianMacLiathain.m", "Labs/Lab 2 Cian Mac Liatháin.m"),
        artefact_role=ArtefactRole.BILINGUAL_GA_STEM,
        abstract_principles=(
            "Floating-point conditioning, spline/PCHIP interpolation, iterative convergence bounds, and higher STEM taught/written through Gaeilge (Anailís Uimhriúil)",
            "Directly anchors 4-bit/FP8 quantization error analysis (Unsloth Gemma 4 vs TPU v7), 768-d cosine conditioning, and Cianfhoghlaim's bilingual EN/GA STEM mandate",
        ),
        handwritten_digest="MA378 exam & problem sheets (11476078), MATLAB spline labs, and Irish-medium Anailís Uimhriúil notes proving technical STEM precision in Gaeilge.",
        repo_targets=("sruth/ciancheiltis/", "meaisinfhoghlaim/", "dlt_sources/british_isles/", "notebooks/"),
        keywords=("numerical", "anailis", "gaeilge", "irish", "bilingual", "quantization", "spline", "interpolation", "conditioning"),
    ),
    ModuleToCodebaseBridge(
        bridge_id="uog_bme_education_irish_past",
        module_code="BME+GA101-GF107+PAST",
        module_title="Mathematics & Computing Education, Gaeilge Acadúil & Early Constitutional/Econometric Studies",
        programme="BME / PGCE / UoG Irish & Law-Econ",
        timeline_year="2012–2020",
        source_dir="ollscoil_na_gaillimhe/education",
        key_personal_artefacts=("11476078_educational_autobiography.docx", "3bme1_placement/lesson_planning_and_preparation/lesson_1..15", "4bme1_placement_balefired/", "irish/gf107_an_scríbhneoireacht_acadúil/", "past/The Child agus Bunreacht na hÉireann.doc"),
        artefact_role=ArtefactRole.SOLVED_ASSIGNMENT_OR_REPORT,
        abstract_principles=(
            "49+ structured classroom lesson plans with GeoGebra (.ggb) visual models, Plickers formative assessment loops, academic Irish writing, and constitutional child protection",
            "Directly anchors BIEP v3 8-nation curriculum workflows, 12-principle NCCE pedagogy overlay, Statutory Safeguarding Drawer, and recursive dev_pedagogy_source.py",
        ),
        handwritten_digest="Educational autobiography (11476078), 3BME1/4BME1 lesson portfolios & GeoGebra visual applets, Irish academic modules, and early Bunreacht child-protection essay.",
        repo_targets=("dlt_sources/local/dev_pedagogy_source.py", "dlt_sources/british_isles/", "sruth/ciandlithe/", "sruth/ciancheiltis/", "sruth/tuatha/"),
        keywords=("education", "pedagogy", "lesson", "geogebra", "plickers", "safeguarding", "bunreacht", "curriculum", "gaeilge"),
    ),
)


def search_academic_catalog(query: str, *, limit: int = 8) -> dict[str, Any]:
    """Fast case-insensitive keyword search across all SE schematics and 14-module bridges."""
    tokens = [t.lower() for t in query.replace("/", " ").replace("-", " ").split() if len(t) >= 2]

    def _score(haystack: str) -> int:
        low = haystack.lower()
        return sum(1 for t in tokens if t in low)

    matched_schematics: list[tuple[int, AcademicSchematicSpec]] = []
    for s in CANONICAL_SE_SCHEMATICS:
        blob = " ".join((s.schematic_id, s.title, s.module_code, s.notation_family, *s.key_constructs, *s.repo_targets))
        sc = _score(blob) if tokens else 1
        if sc > 0:
            matched_schematics.append((sc, s))
    matched_schematics.sort(key=lambda x: (-x[0], x[1].schematic_id))

    matched_bridges: list[tuple[int, ModuleToCodebaseBridge]] = []
    for b in ACADEMIC_ABSTRACTION_BRIDGES:
        blob = " ".join(
            (b.module_code, b.module_title, b.programme, b.handwritten_digest, *b.abstract_principles, *b.keywords, *b.repo_targets)
        )
        sc = _score(blob) if tokens else 1
        if sc > 0:
            matched_bridges.append((sc, b))
    matched_bridges.sort(key=lambda x: (-x[0], x[1].bridge_id))

    return {
        "query": query,
        "schematics": [s.model_dump() for _, s in matched_schematics[:limit]],
        "module_bridges": [b.model_dump() for _, b in matched_bridges[:limit]],
    }


def map_repo_path_to_modules(repo_path: str) -> list[dict[str, Any]]:
    """Return every UoG CS/Mathematics module bridge governing a given repository path."""
    norm = repo_path.strip().lstrip("./")
    hits: list[dict[str, Any]] = []
    for b in ACADEMIC_ABSTRACTION_BRIDGES:
        if any(norm.startswith(t.rstrip("/")) or t.rstrip("/").startswith(norm) for t in b.repo_targets):
            hits.append(b.model_dump())
    return hits


def build_fts_lesson_rows() -> list[dict[str, str]]:
    """Generate sanitized SQLite FTS5 rows for Turn-0 PreInvocation auto-recall."""
    rows: list[dict[str, str]] = []
    for s in CANONICAL_SE_SCHEMATICS:
        rows.append(
            {
                "outcome_id": f"acad_sch_{s.schematic_id}",
                "directory_scope": s.repo_targets[0] if s.repo_targets else "docs/assets/schematics/",
                "primm_stage": "MAKE",
                "evidence_rung": f"ACADEMIC_{s.module_code}",
                "pitfall_observed": f"Ad-hoc box diagrams omitting formal {s.notation_family} ({s.module_code}) constructs: {', '.join(s.key_constructs[:4])}",
                "corrective_pattern": f"Apply {s.title} ({s.svg_path}; source {s.source_artefact}) — consult design-system MCP `list_se_schematics_and_org_models`.",
                "recorded_at": "2026-12-31T16:00:00+00:00",
            }
        )
    for b in ACADEMIC_ABSTRACTION_BRIDGES:
        rows.append(
            {
                "outcome_id": f"acad_mod_{b.bridge_id}",
                "directory_scope": b.repo_targets[0] if b.repo_targets else "docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md",
                "primm_stage": "MODIFY",
                "evidence_rung": f"ACADEMIC_{b.module_code}",
                "pitfall_observed": f"Re-inventing or isolating {b.module_title} ({b.module_code}) concepts without grounding in UoG artefacts ({', '.join(b.key_personal_artefacts[:2])})",
                "corrective_pattern": f"Ground in {b.module_code} ({b.timeline_year}): {b.abstract_principles[0]}. Keywords: {', '.join(b.keywords[:6])}.",
                "recorded_at": "2026-12-31T16:00:00+00:00",
            }
        )
    return rows
