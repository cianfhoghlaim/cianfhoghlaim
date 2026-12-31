"""Reorganized read-only academic context source over selected UoG & Zotero modules.

Maps 7 read-only hard-copy collections in ``leabharlann/`` (never mutated, never
copied into Git) into thematic Cianfhoghlaim pillars aligned with the lakehouse,
OCR/HTR, Celtic NLP, graph, and formative-assessment subsystems:

  - ``ollscoil_na_gaillimhe/mata/applied_statistics_1``
  - ``ollscoil_na_gaillimhe/mata/applied_statistics_2``
  - ``ollscoil_na_gaillimhe/mata/non_linear_systems``
  - ``ollscoil_na_gaillimhe/mata/numerical_analysis_2``
  - ``ollscoil_na_gaillimhe/mata/modelling_2``
  - ``ollscoil_na_gaillimhe/mata/networks``
  - ``zotero``

Every resource emits a canonical GitHub mirror URL pointing to
``https://github.com/cianfhoghlaim/leabharlann/blob/leabharlann-main/...``.

Usage:
    uv run python -m dlt_sources.local.academic_context_source --write-docs
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shutil
from collections import defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import dlt

from dlt_sources.local.leabharlann_mirror import (
    LEABHARLANN_DEFAULT_BRANCH,
    LEABHARLANN_GITHUB_BASE,
    scan_leabharlann_collection,
    to_leabharlann_mirror_url,
)

DEFAULT_LEABHARLANN_ROOT = Path("/Users/cianmacandeisigh/dev/leabharlann")
DEFAULT_DOC_OUTPUT = Path("docs/research/ACADEMIC-CONTEXT-SOURCE.md")

ACADEMIC_SOURCE_DIRS: tuple[str, ...] = (
    # Honours Mathematics & Mathematical Science (UoG)
    "ollscoil_na_gaillimhe/mata/applied_statistics_1",
    "ollscoil_na_gaillimhe/mata/applied_statistics_2",
    "ollscoil_na_gaillimhe/mata/ISLP_labs",
    "ollscoil_na_gaillimhe/mata/cs402_cryptography",
    "ollscoil_na_gaillimhe/mata/maple",
    "ollscoil_na_gaillimhe/mata/non_linear_systems",
    "ollscoil_na_gaillimhe/mata/numerical_analysis_2",
    "ollscoil_na_gaillimhe/mata/modelling_2",
    "ollscoil_na_gaillimhe/mata/networks",
    # Higher Diploma in Software Design & Development (UoG)
    "ollscoil_na_gaillimhe/software_development/software_engineering_1",
    "ollscoil_na_gaillimhe/software_development/ct511_databases",
    "ollscoil_na_gaillimhe/software_development/ct853_algorithmics",
    "ollscoil_na_gaillimhe/software_development/ct861_computer_architecture_and_operating_systems",
    "ollscoil_na_gaillimhe/software_development/ct870_internet_programming",
    "ollscoil_na_gaillimhe/software_development/ct874_programming_1",
    "ollscoil_na_gaillimhe/software_development/ct545_enterprise_java_programming",
    # Education, Gaeilge & Early Law/Econometrics + Zotero
    "ollscoil_na_gaillimhe/education",
    "ollscoil_na_gaillimhe/irish",
    "ollscoil_na_gaillimhe/past",
    "zotero",
)


@dataclass(frozen=True)
class AcademicDomain:
    """One Cianfhoghlaim-aligned thematic pillar reorganizing academic hard copies."""

    domain_id: str
    title: str
    description: str
    source_modules: tuple[str, ...]
    cianfhoghlaim_targets: tuple[str, ...]
    related_skills: tuple[str, ...]


ACADEMIC_DOMAINS: tuple[AcademicDomain, ...] = (
    AcademicDomain(
        domain_id="statistical_inference_and_modelling",
        title="Statistical Inference, Regression & Comparative Analytics",
        description=(
            "Foundational and applied statistical inference, GLMs, regression, "
            "experimental design, and uncertainty quantification."
        ),
        source_modules=(
            "ollscoil_na_gaillimhe/mata/applied_statistics_1",
            "ollscoil_na_gaillimhe/mata/applied_statistics_2",
        ),
        cianfhoghlaim_targets=(
            "agents/adk/tools/party_discourse_statistics.py",
            "agents/adk/tools/british_isles_party_analytics.py",
            "motherduck/",
            "notebooks/",
        ),
        related_skills=("duckdb", "ibis", "marimo", "ragas"),
    ),
    AcademicDomain(
        domain_id="dynamical_systems_and_simulation",
        title="Dynamical Systems, Numerical Methods & Simulation",
        description=(
            "Nonlinear dynamics, bifurcations (MP491), numerical analysis and "
            "Anailís Uimhriúil (MA378), and applied mathematical modelling."
        ),
        source_modules=(
            "ollscoil_na_gaillimhe/mata/non_linear_systems",
            "ollscoil_na_gaillimhe/mata/numerical_analysis_2",
            "ollscoil_na_gaillimhe/mata/modelling_2",
        ),
        cianfhoghlaim_targets=(
            "sruth/tuatha/",
            "sruth/cianchosaint/",
            "notebooks/",
            "dlt_sources/geospatial/",
        ),
        related_skills=("tuatha", "duckdb", "marimo"),
    ),
    AcademicDomain(
        domain_id="networks_and_knowledge_graphs",
        title="Complex Networks, Graph Theory & Knowledge Graphs",
        description=(
            "Complex network topology, centrality, community structure (CS4423), "
            "graph algorithms, and GraphRAG / temporal knowledge graphs."
        ),
        source_modules=("ollscoil_na_gaillimhe/mata/networks",),
        cianfhoghlaim_targets=(
            "cocoindex_flows/",
            "orchestration/defs/3_model_lifecycle/",
            "agents/adk/",
            "sruth/tuatha/",
        ),
        related_skills=("memgraph", "graphiti", "cognee", "falkordb", "agent-memory-systems"),
    ),
    AcademicDomain(
        domain_id="ocr_htr_and_document_ai",
        title="OCR, Handwriting Recognition & Document AI (Zotero)",
        description=(
            "Academic literature on handwritten text recognition (HTR), layout "
            "understanding, multimodal VLMs, and structured exam/PDF extraction."
        ),
        source_modules=("zotero",),
        cianfhoghlaim_targets=(
            "meaisinfhoghlaim/",
            "schemas_src/",
            "dlt_sources/british_isles/",
            "orchestration/defs/2_materials/",
        ),
        related_skills=("structured", "tuatha-asset-generation", "centralized-registry"),
    ),
    AcademicDomain(
        domain_id="irish_and_low_resource_nlp",
        title="Irish, Celtic & Low-Resource NLP (Zotero)",
        description=(
            "Research papers on Irish language models (gaBERT), Celtic NLP, "
            "hallucination/confabulation in Irish, and low-resource text simplification."
        ),
        source_modules=("zotero",),
        cianfhoghlaim_targets=(
            "sruth/ciancheiltis/",
            "sruth/tuatha/",
            "dlt_sources/british_isles/",
        ),
        related_skills=("cianfhoghlaim-nua-v6-era", "unsloth", "huggingface"),
    ),
    AcademicDomain(
        domain_id="llm_systems_agents_and_federated",
        title="LLM Systems, Agents, RAG & General CS Literature (Zotero)",
        description=(
            "General Zotero research papers covering federated learning, RAG, "
            "agentic evaluation, embeddings, and ML systems."
        ),
        source_modules=("zotero",),
        cianfhoghlaim_targets=(
            "agents/adk/",
            "cocoindex_flows/",
            "dlt_sources/",
            "observability/",
        ),
        related_skills=("google-adk", "cocoindex", "ragas", "mlflow", "langfuse"),
    ),
    AcademicDomain(
        domain_id="software_engineering_and_schematics",
        title="Software Engineering Methods, SDLC, UML & Database EERD (CT537 · CT511)",
        description=(
            "HDip Software Engineering Methods (CT537) & Databases (CT511): 7 process "
            "methodologies, PMBOK/PRINCE2/CMMI/McCall, UML Class/Use-Case/Activity/Sequence/State "
            "schematics, and Chen EERD normalization lattices."
        ),
        source_modules=(
            "ollscoil_na_gaillimhe/software_development/software_engineering_1",
            "ollscoil_na_gaillimhe/software_development/ct511_databases",
        ),
        cianfhoghlaim_targets=(
            "docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md",
            "docs/assets/schematics/",
            "schemas_src/",
            "openspec/",
            "dlt_sources/",
        ),
        related_skills=("openspec", "schema-codegen", "structured-output", "ducklake"),
    ),
    AcademicDomain(
        domain_id="computer_architecture_algorithms_and_systems",
        title="Computer Architecture, OS, Algorithmics & Full-Stack OOP (CT861 · CT853 · CT870 · CT874 · CT545)",
        description=(
            "HDip Computer Architecture & OS (Athbhreithniú CAOS: RISC energy, 6-tier memory "
            "hierarchy, DMA/interrupts), Algorithmics formal correctness proofs, and Java/Web engineering."
        ),
        source_modules=(
            "ollscoil_na_gaillimhe/software_development/ct861_computer_architecture_and_operating_systems",
            "ollscoil_na_gaillimhe/software_development/ct853_algorithmics",
            "ollscoil_na_gaillimhe/software_development/ct870_internet_programming",
            "ollscoil_na_gaillimhe/software_development/ct874_programming_1",
            "ollscoil_na_gaillimhe/software_development/ct545_enterprise_java_programming",
        ),
        cianfhoghlaim_targets=(
            "bonneagar/",
            "web/apps/cianfhoghlaim-nua/",
            "web/apps/cianfhoghlaim-nua/tests/bombadil/",
            "meaisinfhoghlaim/",
        ),
        related_skills=("pangolin", "bombadil-ui-testing", "tanstack-start", "dignified-python"),
    ),
    AcademicDomain(
        domain_id="cryptography_and_number_theory",
        title="Cryptography, Finite Fields & Elliptic Curves (CS402)",
        description=(
            "Honours Mathematics CS402 Cryptography: finite fields GF(p), ECC, ElGamal, "
            "cryptanalysis, and number-theoretic foundations for Shamir & post-quantum security."
        ),
        source_modules=("ollscoil_na_gaillimhe/mata/cs402_cryptography",),
        cianfhoghlaim_targets=(
            "sruth/crypteolas/",
            "packages/web3-credentials/",
            "sruth/cianchosaint/",
            "bonneagar/stacks/step-ca/",
        ),
        related_skills=("secrets-management", "better-auth", "pangolin"),
    ),
    AcademicDomain(
        domain_id="educational_research_and_pedagogy",
        title="Mathematics & Computing Pedagogy, Gaeilge Acadúil & Early Constitutional Studies",
        description=(
            "UoG BME/PGCE lesson portfolios, GeoGebra visual models, Plickers action research, "
            "Gaeilge academic writing (GA101–GF107), and Bunreacht child-protection foundations."
        ),
        source_modules=(
            "ollscoil_na_gaillimhe/education",
            "ollscoil_na_gaillimhe/irish",
            "ollscoil_na_gaillimhe/past",
        ),
        cianfhoghlaim_targets=(
            "dlt_sources/local/dev_pedagogy_source.py",
            "dlt_sources/british_isles/",
            "sruth/ciancheiltis/",
            "sruth/ciandlithe/",
            "sruth/tuatha/",
        ),
        related_skills=("cianfhoghlaim-nua-v6-era", "tuatha", "per-jurisdiction-education-pdf-ingestion"),
    ),
)

_DOMAIN_BY_ID: dict[str, AcademicDomain] = {d.domain_id: d for d in ACADEMIC_DOMAINS}

_MODULE_TO_DOMAIN: dict[str, str] = {
    "ollscoil_na_gaillimhe/mata/applied_statistics_1": "statistical_inference_and_modelling",
    "ollscoil_na_gaillimhe/mata/applied_statistics_2": "statistical_inference_and_modelling",
    "ollscoil_na_gaillimhe/mata/ISLP_labs": "statistical_inference_and_modelling",
    "ollscoil_na_gaillimhe/mata/cs402_cryptography": "cryptography_and_number_theory",
    "ollscoil_na_gaillimhe/mata/maple": "dynamical_systems_and_simulation",
    "ollscoil_na_gaillimhe/mata/non_linear_systems": "dynamical_systems_and_simulation",
    "ollscoil_na_gaillimhe/mata/numerical_analysis_2": "dynamical_systems_and_simulation",
    "ollscoil_na_gaillimhe/mata/modelling_2": "dynamical_systems_and_simulation",
    "ollscoil_na_gaillimhe/mata/networks": "networks_and_knowledge_graphs",
    "ollscoil_na_gaillimhe/software_development/software_engineering_1": "software_engineering_and_schematics",
    "ollscoil_na_gaillimhe/software_development/ct511_databases": "software_engineering_and_schematics",
    "ollscoil_na_gaillimhe/software_development/ct853_algorithmics": "computer_architecture_algorithms_and_systems",
    "ollscoil_na_gaillimhe/software_development/ct861_computer_architecture_and_operating_systems": "computer_architecture_algorithms_and_systems",
    "ollscoil_na_gaillimhe/software_development/ct870_internet_programming": "computer_architecture_algorithms_and_systems",
    "ollscoil_na_gaillimhe/software_development/ct874_programming_1": "computer_architecture_algorithms_and_systems",
    "ollscoil_na_gaillimhe/software_development/ct545_enterprise_java_programming": "computer_architecture_algorithms_and_systems",
    "ollscoil_na_gaillimhe/education": "educational_research_and_pedagogy",
    "ollscoil_na_gaillimhe/irish": "irish_and_low_resource_nlp",
    "ollscoil_na_gaillimhe/past": "educational_research_and_pedagogy",
}

_OCR_RE = re.compile(
    r"(handwrit|ocr|htr|nougat|docling|trocr|layout|pdf|optical|qalam|document.?recogn|essay.?recogn|glyph|text.?recogn|table)",
    re.IGNORECASE,
)
_IRISH_RE = re.compile(
    r"(irish|gaeilge|gabert|celtic|welsh|gaelic|manx|cornish|breton|cltw|estonian|low.?resource|minority.?lang|simplification|multilingual|dialect|bilingual)",
    re.IGNORECASE,
)
_GRAPH_RE = re.compile(
    r"(graph|network|knowledge.?graph|citation|gnn|pagerank|community|centrality|topology)",
    re.IGNORECASE,
)
_STATS_RE = re.compile(
    r"(statistic|regression|bayesian|inference|causal|variance|glm|probabil|entropy|stochastic|monte.?carlo)",
    re.IGNORECASE,
)


def classify_academic_domain(source_module: str, rel_path: str) -> str:
    """Classify a file path from the 7 academic sources into a Cianfhoghlaim pillar."""
    if source_module in _MODULE_TO_DOMAIN:
        return _MODULE_TO_DOMAIN[source_module]

    name = Path(rel_path).stem
    if _IRISH_RE.search(name):
        return "irish_and_low_resource_nlp"
    if _OCR_RE.search(name):
        return "ocr_htr_and_document_ai"
    if _GRAPH_RE.search(name):
        return "networks_and_knowledge_graphs"
    if _STATS_RE.search(name):
        return "statistical_inference_and_modelling"
    return "llm_systems_agents_and_federated"


def _resource_id(rel_path: str) -> str:
    return hashlib.sha256(rel_path.encode("utf-8")).hexdigest()[:20]


def _extract_year(filename: str) -> int | None:
    m = re.search(r"\b(19|20)\d{2}\b", filename)
    if m:
        year = int(m.group(0))
        if 1950 <= year <= 2030:
            return year
    return None


@dataclass(frozen=True)
class AcademicResourceRow:
    """One metadata row pointing to a read-only hard copy in ``leabharlann/``."""

    resource_id: str
    domain_id: str
    source_module: str
    rel_path: str
    filename: str
    extension: str
    size_kb: float
    year_hint: int | None
    local_doc_path: str | None
    mirror_url: str
    cianfhoghlaim_targets: str

    def to_dlt_row(self) -> dict[str, Any]:
        return asdict(self)


def _unique_dest_filename(dest_dir: Path, filename: str, rel_path: str) -> str:
    """Avoid overwriting distinct PDFs that share a basename inside a pillar."""
    candidate = dest_dir / filename
    if not candidate.exists():
        return filename
    stem = Path(filename).stem
    suffix = Path(filename).suffix
    short_hash = hashlib.sha256(rel_path.encode("utf-8")).hexdigest()[:6]
    return f"{stem}__{short_hash}{suffix}"


def build_academic_resources(
    leabharlann_root: str | Path = DEFAULT_LEABHARLANN_ROOT,
    *,
    branch: str = LEABHARLANN_DEFAULT_BRANCH,
    source_dirs: Sequence[str] = ACADEMIC_SOURCE_DIRS,
    local_pdfs_root: str | Path | None = None,
) -> list[AcademicResourceRow]:
    """Read-only scan of the 7 selected academic collections into pillar-grouped rows."""
    root = Path(leabharlann_root)
    pdfs_root = Path(local_pdfs_root) if local_pdfs_root else None
    rows: list[AcademicResourceRow] = []

    for rel_dir in source_dirs:
        entries = scan_leabharlann_collection(root, rel_dir)
        for entry in entries:
            rel_path = entry.rel_path
            domain_id = classify_academic_domain(rel_dir, rel_path)
            domain = _DOMAIN_BY_ID[domain_id]
            filename = Path(rel_path).name
            ext = Path(rel_path).suffix.lower()
            local_doc_path: str | None = None
            if pdfs_root is not None and ext == ".pdf":
                local_doc_path = f"docs/academic/{domain_id}/{filename}"
            rows.append(
                AcademicResourceRow(
                    resource_id=_resource_id(rel_path),
                    domain_id=domain_id,
                    source_module=rel_dir,
                    rel_path=rel_path,
                    filename=filename,
                    extension=ext,
                    size_kb=round(float(entry.size_bytes) / 1024.0, 1),
                    year_hint=_extract_year(filename),
                    local_doc_path=local_doc_path,
                    mirror_url=to_leabharlann_mirror_url(rel_path, branch=branch),
                    cianfhoghlaim_targets=", ".join(domain.cianfhoghlaim_targets),
                )
            )
    rows.sort(key=lambda r: (r.domain_id, r.source_module, r.rel_path.lower()))
    return rows


def copy_pdfs_to_docs_academic(
    leabharlann_root: str | Path,
    dest_root: str | Path,
    resources: Sequence[AcademicResourceRow],
) -> tuple[list[AcademicResourceRow], int]:
    """Copy PDFs read-only from ``leabharlann/`` into ``dest_root/<domain_id>/``."""
    src_root = Path(leabharlann_root)
    out_root = Path(dest_root)
    updated: list[AcademicResourceRow] = []
    copied_count = 0
    assigned: dict[tuple[str, str], str] = {}

    for row in resources:
        if row.extension != ".pdf":
            updated.append(row)
            continue
        domain_dir = out_root / row.domain_id
        domain_dir.mkdir(parents=True, exist_ok=True)
        src_file = src_root / row.rel_path
        key = (row.domain_id, row.filename.lower())
        if key in assigned:
            dest_name = _unique_dest_filename(domain_dir, row.filename, row.rel_path)
        else:
            dest_name = row.filename
            assigned[key] = row.rel_path
        dest_file = domain_dir / dest_name
        if not dest_file.exists() or dest_file.stat().st_size != src_file.stat().st_size:
            shutil.copy2(src_file, dest_file)
            copied_count += 1
        updated.append(
            AcademicResourceRow(
                resource_id=row.resource_id,
                domain_id=row.domain_id,
                source_module=row.source_module,
                rel_path=row.rel_path,
                filename=row.filename,
                extension=row.extension,
                size_kb=row.size_kb,
                year_hint=row.year_hint,
                local_doc_path=f"docs/academic/{row.domain_id}/{dest_name}",
                mirror_url=row.mirror_url,
                cianfhoghlaim_targets=row.cianfhoghlaim_targets,
            )
        )
    return updated, copied_count


def render_docs_academic_readme(resources: Sequence[AcademicResourceRow]) -> str:
    """Render ``docs/academic/README.md`` indexing all 6 reorganized PDF pillars."""
    by_domain: dict[str, list[AcademicResourceRow]] = defaultdict(list)
    for row in resources:
        if row.extension == ".pdf":
            by_domain[row.domain_id].append(row)

    total_pdfs = sum(len(v) for v in by_domain.values())
    total_mb = sum(r.size_kb for v in by_domain.values() for r in v) / 1024.0
    lines = [
        "# Academic Reference PDFs (`docs/academic/`)",
        "",
        f"Reorganized **read-only hard copies** (**{total_pdfs} PDFs**, **{total_mb:.1f} MB**) copied from `leabharlann/` into **6 Cianfhoghlaim-aligned thematic pillars**. Originals remain untouched in [`leabharlann`]({LEABHARLANN_GITHUB_BASE}) (`{LEABHARLANN_DEFAULT_BRANCH}`).",
        "",
        "Full cross-linked catalog (including non-PDF lab files and DLT schema): [`../research/ACADEMIC-CONTEXT-SOURCE.md`](../research/ACADEMIC-CONTEXT-SOURCE.md).",
        "",
        "| Pillar Directory | PDFs | Size (MB) | Primary Cianfhoghlaim Targets |",
        "| --- | ---: | ---: | --- |",
    ]
    for domain in ACADEMIC_DOMAINS:
        items = by_domain.get(domain.domain_id, [])
        mb = sum(r.size_kb for r in items) / 1024.0
        targets = ", ".join(f"`{t}`" for t in domain.cianfhoghlaim_targets)
        lines.append(
            f"| [`{domain.domain_id}/`]({domain.domain_id}/) — {domain.title} | {len(items)} | {mb:.1f} | {targets} |"
        )
    lines.extend(
        [
            "",
            "## Regenerate & Reload Context",
            "",
            "```bash",
            "uv run python -m dlt_sources.local.academic_context_source --copy-pdfs-to docs/academic --write-docs --load-duckdb stedding/lakehouse/academic_context.duckdb",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


@dlt.source(name="academic_context")
def academic_context_source(
    leabharlann_root: str | Path = DEFAULT_LEABHARLANN_ROOT,
    *,
    branch: str = LEABHARLANN_DEFAULT_BRANCH,
    local_pdfs_root: str | Path | None = None,
):
    """Offline-first DLT source exposing reorganized academic hard-copy metadata."""
    resources = build_academic_resources(
        leabharlann_root,
        branch=branch,
        local_pdfs_root=local_pdfs_root,
    )

    @dlt.resource(
        name="academic_domains",
        write_disposition="merge",
        primary_key=["domain_id"],
    )
    def academic_domains() -> Iterator[dict[str, Any]]:
        for d in ACADEMIC_DOMAINS:
            yield {
                "domain_id": d.domain_id,
                "title": d.title,
                "description": d.description,
                "source_modules": list(d.source_modules),
                "cianfhoghlaim_targets": list(d.cianfhoghlaim_targets),
                "related_skills": list(d.related_skills),
            }

    @dlt.resource(
        name="academic_resources",
        write_disposition="merge",
        primary_key=["resource_id"],
    )
    def academic_resources() -> Iterator[dict[str, Any]]:
        for row in resources:
            yield row.to_dlt_row()

    @dlt.resource(
        name="academic_abstraction_bridges",
        write_disposition="merge",
        primary_key=["bridge_id"],
    )
    def academic_abstraction_bridges() -> Iterator[dict[str, Any]]:
        from schemas_src.academic_foundations import ACADEMIC_ABSTRACTION_BRIDGES

        for bridge in ACADEMIC_ABSTRACTION_BRIDGES:
            yield bridge.model_dump()

    @dlt.resource(
        name="canonical_se_schematics",
        write_disposition="merge",
        primary_key=["schematic_id"],
    )
    def canonical_se_schematics() -> Iterator[dict[str, Any]]:
        from schemas_src.academic_foundations import CANONICAL_SE_SCHEMATICS

        for spec in CANONICAL_SE_SCHEMATICS:
            yield spec.model_dump()

    return (
        academic_domains,
        academic_resources,
        academic_abstraction_bridges,
        canonical_se_schematics,
    )


def render_academic_context_markdown(
    resources: Sequence[AcademicResourceRow],
    *,
    branch: str = LEABHARLANN_DEFAULT_BRANCH,
) -> str:
    """Render a clean, Git-safe Markdown handbook with zero local ``/Users/`` paths."""
    by_domain: dict[str, list[AcademicResourceRow]] = defaultdict(list)
    for row in resources:
        by_domain[row.domain_id].append(row)

    total_pdfs = sum(1 for r in resources if r.extension == ".pdf")
    total_mb = sum(r.size_kb for r in resources) / 1024.0

    lines: list[str] = [
        "# Academic Context Source (Reorganized UoG Modules & Zotero)",
        "",
        f"> **Read-only hard-copy mirror:** All links point to [`{LEABHARLANN_GITHUB_BASE}`]({LEABHARLANN_GITHUB_BASE}) on branch `{branch}`. Zero PDFs are copied into `cianfhoghlaim`, and zero files in `leabharlann/` are mutated.",
        "",
        f"**Summary:** **{len(resources)}** resources (**{total_pdfs}** PDFs, **{total_mb:.1f} MB** hard-copy total) reorganized from **7** source collections into **6** Cianfhoghlaim-aligned thematic pillars via [`dlt_sources/local/academic_context_source.py`](../../dlt_sources/local/academic_context_source.py).",
        "",
        "## Thematic Pillars Overview",
        "",
        "| Pillar | Resources | PDFs | Primary Cianfhoghlaim Targets | Related Skills |",
        "| --- | ---: | ---: | --- | --- |",
    ]

    for domain in ACADEMIC_DOMAINS:
        items = by_domain.get(domain.domain_id, [])
        pdfs = sum(1 for r in items if r.extension == ".pdf")
        targets = ", ".join(f"`{t}`" for t in domain.cianfhoghlaim_targets)
        skills = ", ".join(f"`{s}`" for s in domain.related_skills)
        lines.append(
            f"| [{domain.title}](#{domain.domain_id.replace('_', '-')}) | {len(items)} | {pdfs} | {targets} | {skills} |"
        )

    lines.extend(
        [
            "",
            "## Source Collections Included",
            "",
            *[
                f"- [`{src}`]({to_leabharlann_mirror_url(src, branch=branch, is_dir=True)})"
                for src in ACADEMIC_SOURCE_DIRS
            ],
            "",
            "## How to Load Locally as Context (DuckDB)",
            "",
            "```bash",
            "uv run python -m dlt_sources.local.academic_context_source --write-docs",
            "```",
            "",
            "DLT tables emitted (idempotent `merge`): `academic_context.academic_domains` (PK `domain_id`) and `academic_context.academic_resources` (PK `resource_id`, with `mirror_url`, `domain_id`, `year_hint`, and `cianfhoghlaim_targets`).",
            "",
        ]
    )

    for domain in ACADEMIC_DOMAINS:
        items = by_domain.get(domain.domain_id, [])
        anchor = domain.domain_id.replace("_", "-")
        lines.extend(
            [
                f"## {domain.title} {{#{anchor}}}",
                "",
                domain.description,
                "",
                f"- **Informs:** {', '.join(f'`{t}`' for t in domain.cianfhoghlaim_targets)}",
                f"- **Skills:** {', '.join(f'`{s}`' for s in domain.related_skills)}",
                f"- **Source modules:** {', '.join(f'`{m}`' for m in domain.source_modules)}",
                "",
                "| File | Local Copy | Source Collection | Type | Size (KB) | Year |",
                "| --- | --- | --- | --- | ---: | ---: |",
            ]
        )
        for row in items:
            safe_name = row.filename.replace("|", "\\|")
            ext = row.extension or "(none)"
            yr = str(row.year_hint) if row.year_hint else "—"
            src_short = row.source_module.removeprefix("ollscoil_na_gaillimhe/mata/")
            if row.local_doc_path:
                rel_from_research = row.local_doc_path.replace("docs/", "../", 1)
                local_cell = f"[PDF]({rel_from_research.replace(' ', '%20')})"
            else:
                local_cell = "—"
            lines.append(
                f"| [{safe_name}]({row.mirror_url}) | {local_cell} | `{src_short}` | `{ext}` | {row.size_kb:.1f} | {yr} |"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build reorganized academic context metadata & Markdown handbook from read-only leabharlann/.",
    )
    parser.add_argument(
        "--leabharlann-root",
        default=str(DEFAULT_LEABHARLANN_ROOT),
        help="Path to read-only leabharlann worktree.",
    )
    parser.add_argument(
        "--write-docs",
        action="store_true",
        help="Write docs/research/ACADEMIC-CONTEXT-SOURCE.md.",
    )
    parser.add_argument(
        "--copy-pdfs-to",
        default=None,
        help="Copy PDFs read-only into pillar subdirs (e.g. docs/academic) and write README.md.",
    )
    parser.add_argument(
        "--load-duckdb",
        default=None,
        help="Optional destination DuckDB path (e.g. stedding/lakehouse/academic_context.duckdb).",
    )
    parser.add_argument(
        "--output-md",
        default=str(DEFAULT_DOC_OUTPUT),
        help="Output Markdown handbook path.",
    )
    args = parser.parse_args(argv)

    resources = build_academic_resources(
        args.leabharlann_root,
        local_pdfs_root=args.copy_pdfs_to,
    )
    if args.copy_pdfs_to:
        dest_root = Path(args.copy_pdfs_to)
        resources, copied = copy_pdfs_to_docs_academic(
            args.leabharlann_root,
            dest_root,
            resources,
        )
        readme_path = dest_root / "README.md"
        readme_path.write_text(render_docs_academic_readme(resources), encoding="utf-8")
        print(f"Copied {copied} PDF(s) into {dest_root} and wrote {readme_path}")

    by_domain: dict[str, int] = defaultdict(int)
    for r in resources:
        by_domain[r.domain_id] += 1

    print(f"Scanned {len(resources)} academic resources across {len(ACADEMIC_SOURCE_DIRS)} collections:")
    for domain in ACADEMIC_DOMAINS:
        print(f"  {domain.domain_id}: {by_domain[domain.domain_id]}")

    if args.write_docs:
        out_path = Path(args.output_md)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(render_academic_context_markdown(resources), encoding="utf-8")
        print(f"Wrote {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")

    if args.load_duckdb:
        db_path = Path(args.load_duckdb)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        pipelines_dir = db_path.parent / ".dlt_academic_context"
        pipelines_dir.mkdir(parents=True, exist_ok=True)
        pipeline = dlt.pipeline(
            pipeline_name="academic_context",
            destination=dlt.destinations.duckdb(str(db_path)),
            dataset_name="academic_catalog",
            pipelines_dir=str(pipelines_dir),
        )
        load_info = pipeline.run(
            academic_context_source(
                args.leabharlann_root,
                local_pdfs_root=args.copy_pdfs_to,
            )
        )
        print(f"Loaded into {db_path} (load_id={load_info.loads_ids[-1] if load_info.loads_ids else None})")

    return 0


__all__ = [
    "ACADEMIC_DOMAINS",
    "ACADEMIC_SOURCE_DIRS",
    "AcademicDomain",
    "AcademicResourceRow",
    "academic_context_source",
    "build_academic_resources",
    "classify_academic_domain",
    "render_academic_context_markdown",
]

if __name__ == "__main__":
    raise SystemExit(main())
