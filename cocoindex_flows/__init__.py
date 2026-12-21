"""cianfhoghlaim.cocoindex_flows — Canonical CocoIndex 1.4 App package.

Consolidates all CocoIndex 1.4 flows across 10 clean domain sub-trees:
  - `_shared/`           — shared `@coco.lifespan` (`EMBEDDER`, `LANCE_DB`), `EmbeddingGemma2Embedder` (768-d default), DuckLake reader, RRF query API, CLI
  - `_factory/`          — unified `FlowSpec` / `build_corpus_app` factory
  - `curriculum/`        — British Isles primary, secondary, tertiary, 4-stage BAML, OCR syllabus, government circulars, and Irish law flows
  - `languages/`         — Irish (`gaeilge`, `caighdean`, `canuint`, `gaois`, `tg4_foghlaim`), cross-Celtic, and 10 insular vernacular flows
  - `cultural_heritage/` — heritage sites, cultural claims, Duchas folklore, Hidden Heritages, Celtic mythology
  - `corpus/`            — `ducklake_extracted`, `deep_research`, `leabharlann_corpora`, `leabharlann_archives`, `local_documents`, `root_pdfs`, `unified_code`
  - `media/`             — descriptors, cross-medium compare, power descriptors, comic scholarship, Wheel of Time, retro design, image generation, Celtic assets, Tuatha ingestors, Apple Photos
  - `portfolio/`         — CV credentials, CV segments, artwork, academic history
  - `knowledge_graph/`   — YouTube KG, multihop search, terminology linking, file graph
  - `infrastructure/`    — codebase, API, config, filesystem, storage, AGENTS.md, agent registry, arch docs, Codeolas docs, upstream monitors, R1-R4 conformance

Thin legacy re-export shims (`# not-a-flow: legacy re-export shim`) remain at moved
legacy paths so downstream imports continue working without disruption.
"""

from __future__ import annotations

import ast
from pathlib import Path

__all__ = [
    "CANONICAL_DOMAINS",
    "EMBEDDER",
    "LANCE_DB",
    "RESOLVED_FILE_REGISTRY",
    "RESOLVED_REGISTRY",
    "V1_APPS",
    "lifespan",
    "shared_lifespan",
]

CANONICAL_DOMAINS: tuple[str, ...] = (
    "_shared",
    "_factory",
    "curriculum",
    "languages",
    "cultural_heritage",
    "corpus",
    "media",
    "portfolio",
    "knowledge_graph",
    "infrastructure",
)


def _called_func_name(call: ast.Call) -> str | None:
    """Resolve an `ast.Call` node's dotted function name."""
    func = call.func
    parts: list[str] = []
    while isinstance(func, ast.Attribute):
        parts.append(func.attr)
        func = func.value
    if isinstance(func, ast.Name):
        parts.append(func.id)
        return ".".join(reversed(parts))
    return None


def _discover_v1_apps() -> tuple[str, ...]:
    """Discover all active CocoIndex 1.4 App names across `cocoindex_flows/`.

    Combines AST discovery of active non-shim App modules (`coco.App(coco.AppConfig(name=...))`
    and module-level App handles) with the canonical App -> LanceDB registry in
    `cocoindex_flows._shared.cocoindex_query_api.CANONICAL_APP_TABLE_MAP` (which includes
    factory-generated jurisdiction, Leaving Certificate subject, university, and vernacular Apps).
    """
    from ._shared.cocoindex_query_api import CANONICAL_APP_TABLE_MAP

    cocoindex_root = Path(__file__).parent
    discovered: set[str] = set(CANONICAL_APP_TABLE_MAP.keys())

    skip_files = {
        "__init__.py",
        "_lifespan.py",
        "caighdean_standardize.py",
        "cli.py",
        "cocoindex_query_api.py",
        "cocoindex_v1_conformance.py",
        "ducklake_source.py",
        "embedder.py",
        "lance_blob_v2.py",
        "languages.py",
        "live.py",
        "repo_embedding.py",
        "repo_type_detector.py",
        "reranker.py",
    }

    for path in cocoindex_root.rglob("*.py"):
        if path.name in skip_files or "__pycache__" in path.parts or "_shared" in path.parts:
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if "# not-a-flow:" in source:
            continue
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _called_func_name(node) in {
                "coco.AppConfig",
                "AppConfig",
            }:
                for kw in node.keywords:
                    if kw.arg == "name" and isinstance(kw.value, ast.Constant) and isinstance(
                        kw.value.value, str
                    ):
                        discovered.add(kw.value.value)
            elif (
                isinstance(node, ast.Assign)
                and isinstance(node.value, ast.Call)
                and _called_func_name(node.value) in ("coco.App", "coco.cocoindex.App")
            ):
                for target in node.targets:
                    if isinstance(target, ast.Name) and not target.id.startswith("_"):
                        if target.id != "app":
                            discovered.add(target.id)
                        else:
                            discovered.add(path.stem)

    return tuple(sorted(discovered))


def __getattr__(name: str) -> object:
    """Lazy attribute access — defer heavy CocoIndex runtime imports until needed."""
    if name in {
        "EMBEDDER",
        "LANCE_DB",
        "RESOLVED_FILE_REGISTRY",
        "RESOLVED_REGISTRY",
        "lifespan",
        "shared_lifespan",
    }:
        from ._shared import _lifespan

        return getattr(_lifespan, name)
    if name == "V1_APPS":
        return _discover_v1_apps()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
