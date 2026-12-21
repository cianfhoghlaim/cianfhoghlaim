"""cocoindex_query_api — canonical LanceDB hybrid vector + BM25 RRF search API.

Exposes every CocoIndex 1.4 App as a `search()` Python closure and provides
`hybrid_search_lance_table()` backed by `EmbeddingGemma2Embedder` (`google/embeddinggemma-2`,
768-d Matryoshka, `bfloat16` / CPU `float32` guard, `role="query"` -> `prompt_name="SearchQuery"`),
with `BAAI/bge-m3` (1024-d) strictly opt-in for legacy tables.
"""

from __future__ import annotations

import importlib.util
import os
from collections.abc import Callable
from typing import Any

from cocoindex_flows._shared.embedder import (
    DEFAULT_EMBED_DIM,
    DEFAULT_EMBED_MODEL,
    EmbedderConfig,
    EmbeddingGemma2Embedder,
)

_HAS_LANCEDB = importlib.util.find_spec("lancedb") is not None


def _resolve_lancedb_url() -> str:
    """Resolve the canonical LanceDB URI/URL from environment or `dlt_common`."""
    explicit = os.getenv("CIANFHOGHLAIM_LANCEDB_URL") or os.getenv("LANCEDB_URI")
    if explicit and not explicit.startswith("${"):
        return explicit
    try:
        from cianfhoghlaim.observability.env_config import LANCEDB_URL as env_url

        if env_url and not str(env_url).startswith("${"):
            return str(env_url)
    except Exception:
        pass
    return "data/lancedb"


LANCEDB_URL: str = _resolve_lancedb_url()

# Canonical App name -> LanceDB table name registry
CANONICAL_APP_TABLE_MAP: dict[str, str] = {
    # Ireland Leaving Cycle (BIEP v3)
    "ireland_lc_mathematics_embedding": "cianfhoghlaim.ireland.leaving_cycle.mathematics.untiered_en_chunks",
    "ireland_lc_applied_mathematics_embedding": "cianfhoghlaim.ireland.leaving_cycle.applied_mathematics.untiered_en_chunks",
    "ireland_lc_chemistry_embedding": "cianfhoghlaim.ireland.leaving_cycle.chemistry.untiered_en_chunks",
    "ireland_lc_physics_embedding": "cianfhoghlaim.ireland.leaving_cycle.physics.untiered_en_chunks",
    "ireland_lc_biology_embedding": "cianfhoghlaim.ireland.leaving_cycle.biology.untiered_en_chunks",
    "ireland_lc_geography_embedding": "cianfhoghlaim.ireland.leaving_cycle.geography.untiered_en_chunks",
    "ireland_lc_english_embedding": "cianfhoghlaim.ireland.leaving_cycle.english.untiered_en_chunks",
    "ireland_lc_gaeilge_embedding": "cianfhoghlaim.ireland.leaving_cycle.gaeilge.untiered_ga_chunks",
    "ireland_lc_french_embedding": "cianfhoghlaim.ireland.leaving_cycle.french.untiered_fr_chunks",
    "ireland_lc_history_embedding": "cianfhoghlaim.ireland.leaving_cycle.history.untiered_en_chunks",
    "ireland_lc_business_embedding": "cianfhoghlaim.ireland.leaving_cycle.business.untiered_en_chunks",
    "ireland_lc_accounting_embedding": "cianfhoghlaim.ireland.leaving_cycle.accounting.untiered_en_chunks",
    "ireland_lc_art_embedding": "cianfhoghlaim.ireland.leaving_cycle.art.untiered_en_chunks",
    "ireland_lc_music_embedding": "cianfhoghlaim.ireland.leaving_cycle.music.untiered_en_chunks",
    "ireland_lc_computer_science_embedding": "cianfhoghlaim.ireland.leaving_cycle.computer_science.untiered_en_chunks",
    "ireland_lc_ukrainian_embedding": "cianfhoghlaim.ireland.leaving_cycle.ukrainian.untiered_uk_chunks",
    # Ireland Junior Cycle (BIEP v3)
    "ireland_jc_mathematics_embedding": "cianfhoghlaim.jc.mathematics.year_3_en",
    "ireland_jc_english_embedding": "cianfhoghlaim.jc.english.year_3_en",
    "ireland_jc_gaeilge_embedding": "cianfhoghlaim.jc.gaeilge.year_3_ga",
    "ireland_jc_science_embedding": "cianfhoghlaim.jc.science.year_3_en",
    "ireland_jc_history_embedding": "cianfhoghlaim.jc.irish_history.year_3_en",
    "ireland_jc_geography_embedding": "cianfhoghlaim.jc.geography.year_3_en",
    "ireland_jc_french_embedding": "cianfhoghlaim.jc.french.year_3_en",
    "ireland_jc_business_embedding": "cianfhoghlaim.jc.business_studies.year_3_en",
    # British Isles subnations & NCCE
    "ireland_aistear_embedding": "cianfhoghlaim.ireland.education.aistear",
    "england_ncce_computing_embedding": "cianfhoghlaim.england.ncce.computing.pedagogy_chunks",
    "ncce_learning_graphs_embedding": "cianfhoghlaim.england.ncce.learning_graphs_chunks",
    "en_education_embedding": "cianfhoghlaim.eng.education.primary_en_chunks",
    "ni_education_embedding": "cianfhoghlaim.ni.education.primary_en_chunks",
    "sct_education_embedding": "cianfhoghlaim.sct.education.primary_en_chunks",
    "wls_education_embedding": "cianfhoghlaim.wls.education.primary_cy_chunks",
    "isle_of_man_education_embedding": "cianfhoghlaim.im.education.primary_en_chunks",
    "jersey_education_embedding": "cianfhoghlaim.je.education.primary_en_chunks",
    "guernsey_education_embedding": "cianfhoghlaim.gg.education.primary_en_chunks",
    "CrossSubjectCompetencyEmbedding": "cianfhoghlaim.lc.cross_subject.competencies",
    "GovernmentCircularsEmbedding": "cianfhoghlaim.government.circulars.des_2024_en",
    # Tertiary & Law
    "uog_courses_embedding": "cianfhoghlaim.ireland.uog.courses_chunks",
    "uog_modules_embedding": "cianfhoghlaim.ireland.uog.modules_chunks",
    "UniversityCoursesApp": "university_courses",
    "UniversityModulesApp": "university_modules",
    "UoGExamPapersApp": "uog_exam_papers",
    "UoGOfficialDocsApp": "uog_official_documents",
    "UoGStudentsUnionApp": "uog_students_union_documents",
    "NuiFederationApp": "nui_members",
    "IrelandLegalEmbedding": "ireland_legal_chunks",
    # Vernacular & Celtic languages
    "CelticCurriculumEmbeddingApp": "cianfhoghlaim.celtic.curriculum_chunks",
    "CanuintEmbeddingApp": "cianfhoghlaim.language.canuint_chunks",
    "GaoisEmbeddingApp": "cianfhoghlaim.language.gaois_chunks",
    "UDCelticEmbeddingApp": "cianfhoghlaim.language.ud_celtic_chunks",
    "vernacular_welsh_embedding": "cianfhoghlaim.british_isles.wls.welsh.chunks",
    "vernacular_scottish_gaelic_embedding": "cianfhoghlaim.british_isles.sct.scottish_gaelic.chunks",
    "vernacular_manx_embedding": "cianfhoghlaim.british_isles.im.manx.chunks",
    "vernacular_breton_embedding": "cianfhoghlaim.british_isles.br.breton.chunks",
    "vernacular_cornish_embedding": "cianfhoghlaim.british_isles.eng.cornish.chunks",
    "vernacular_jersey_french_embedding": "cianfhoghlaim.british_isles.je.jersey_french.chunks",
    "vernacular_guernsey_french_embedding": "cianfhoghlaim.british_isles.gg.guernsey_french.chunks",
    "vernacular_ni_irish_embedding": "cianfhoghlaim.british_isles.ni.ni_irish.chunks",
    "vernacular_scots_embedding": "cianfhoghlaim.british_isles.sct.scots.chunks",
    "vernacular_ulster_scots_embedding": "cianfhoghlaim.british_isles.ni.ulster_scots.chunks",
    # Cultural heritage & Corpus
    "culture_heritage_embedding": "culture_heritage_chunks",
    "HeritageEmbeddingApp": "cianfhoghlaim.language.heritage_chunks",
    "hidden_heritages_embedding": "cianfhoghlaim.language.hidden_heritages_chunks",
    "DuchasEmbeddingApp": "cianfhoghlaim.language.duchas_chunks",
    "MythologyEmbedding": "cianfhoghlaim.heritage.celtic_mythology_chunks",
    "ducklake_extracted_embedding": "cianfhoghlaim_extracted_chunks",
    "LeabharlannBooksEmbedding": "leabharlann_books",
    "LeabharlannZoteroEmbedding": "leabharlann_zotero",
    "LeabharlannTakeoutEmbedding": "leabharlann_takeout",
    "LeabharlannInboxEmbedding": "leabharlann_inbox",
    "DeepResearchFlow": "deep_research_chunks",
    "LocalDocumentsEmbeddingApp": "cianfhoghlaim.language.local_documents_chunks",
    "UnifiedEmbedding": "unified_embeddings",
    "CodeEmbedding": "code_embeddings",
    # Media & Tuatha
    "media_descriptors": "media_descriptors_lance",
    "cross_medium_compare": "media_descriptors_cross_medium_lance",
    "media_power_embedding": "media.media_power_descriptors",
    "comic_scholarship_embedding": "media.comic_scholarship_captures",
    "wheel_of_time_embedding": "media.wheel_of_time_chapters",
    "cianfhoghlaim_media_retro_design_embedding": "cianfhoghlaim.media.retro_design_patterns",
    "ImageGenAssetFlow": "cianfhoghlaim.media.image_gen_chunks",
    "tuatha_anam_particles": "cianfhoghlaim.tuatha.anam_particles",
    "tuatha_comic_particles": "cianfhoghlaim.tuatha.comic.particles",
    "tuatha_gba_magic": "cianfhoghlaim.tuatha.gba.magic",
    "tuatha_hades_boons": "cianfhoghlaim.tuatha.hades.boons",
    # Portfolio
    "CvCredentialsIndex": "cv_credentials_chunks",
    "CVEmbedding": "croilar_cv",
    "ArtworkEmbedding": "artwork_embeddings",
    "AcademicHistoryFlow": "cianfhoghlaim_academic_history",
    # Infrastructure
    "codebase_indexing": "codebase_chunks",
    "CodebaseIndex": "codebase_chunks",
    "CodebaseGraph": "codebase_graph",
    "docs_skills_consolidation": "docs_skills_chunks",
    "DocsSkillsConsolidation": "docs_skills_chunks",
    "upstream_blog_monitor": "upstream_blog_chunks",
    "upstream_api_surface": "upstream_api_chunks",
    "ApiIndex": "api_endpoints",
    "ConfigIndex": "config_files",
    "FilesystemIndex": "filesystem_layout",
    "StorageIndex": "storage_backends",
}

BIEP_COCOINDEX_APPS: list[str] = list(CANONICAL_APP_TABLE_MAP.keys())

_QUERY_EMBEDDERS: dict[tuple[str, int], EmbeddingGemma2Embedder] = {}


def _get_query_embedder(
    embedder: str = DEFAULT_EMBED_MODEL,
    dims: int = DEFAULT_EMBED_DIM,
) -> EmbeddingGemma2Embedder:
    resolved_dims = 1024 if embedder == "BAAI/bge-m3" else dims
    key = (embedder, resolved_dims)
    if key not in _QUERY_EMBEDDERS:
        _QUERY_EMBEDDERS[key] = EmbeddingGemma2Embedder(
            EmbedderConfig(model_id=embedder, dims=resolved_dims)
        )
    return _QUERY_EMBEDDERS[key]


def resolve_table_name(app_or_table_name: str) -> str:
    """Resolve an App name (or direct LanceDB table name) to its canonical table name."""
    return CANONICAL_APP_TABLE_MAP.get(app_or_table_name, app_or_table_name)


def get_lancedb_connection(uri: str | None = None) -> Any:
    """Open the canonical LanceDB store (via `dlt_common.open_lance_store` or `lancedb.connect`)."""
    if not _HAS_LANCEDB:
        raise ImportError("lancedb is required. Install with `uv add lancedb`.")
    if uri is None:
        try:
            from cianfhoghlaim.dlt_common import open_lance_store

            return open_lance_store()
        except Exception:
            pass
    import lancedb

    return lancedb.connect(uri or _resolve_lancedb_url())


def get_table(connection: Any, table_name: str) -> Any:
    """Open a LanceDB table by canonical or mapped name."""
    return connection.open_table(resolve_table_name(table_name))


def _table_exists(connection: Any, table_name: str) -> bool:
    try:
        listing = (
            connection.list_tables()
            if hasattr(connection, "list_tables")
            else connection.table_names()
        )
        names = set(getattr(listing, "tables", listing))
        return table_name in names
    except Exception:
        return True


def hybrid_search_lance_table(
    table_name: str,
    query: str,
    *,
    top_k: int = 5,
    where: str | None = None,
    embedder: str = DEFAULT_EMBED_MODEL,
    dims: int = DEFAULT_EMBED_DIM,
    vector_col: str = "embedding",
) -> list[dict[str, Any]]:
    """Run hybrid vector + BM25 RRF search (with graceful dense-vector fallback) on a LanceDB table."""
    if not _HAS_LANCEDB or not query.strip():
        return []
    resolved_table = resolve_table_name(table_name)
    try:
        conn = get_lancedb_connection()
        if not _table_exists(conn, resolved_table):
            return []
        table = conn.open_table(resolved_table)
        q_vec = _get_query_embedder(embedder=embedder, dims=dims).embed(query, role="query")

        # Inspect schema columns to match `embedding` vs `vector`
        schema_names = set(getattr(table.schema, "names", ()))
        actual_vec_col = (
            vector_col
            if vector_col in schema_names
            else ("vector" if "vector" in schema_names else vector_col)
        )

        rows: list[dict[str, Any]]
        try:
            from lancedb.rerankers import RRFReranker

            builder = (
                table.search(query_type="hybrid", vector_column_name=actual_vec_col)
                .vector(q_vec)
                .text(query)
            )
            if where:
                builder = builder.where(where)
            rows = builder.rerank(RRFReranker()).limit(top_k).to_list()
        except Exception:
            builder = table.search(q_vec, vector_column_name=actual_vec_col)
            if where:
                builder = builder.where(where)
            rows = builder.limit(top_k).to_list()

        normalized: list[dict[str, Any]] = []
        for idx, raw in enumerate(rows):
            item = dict(raw) if isinstance(raw, dict) else {"text": str(raw)}
            text_val = (
                item.get("text")
                or item.get("chunk_text")
                or item.get("embedded_text")
                or item.get("content_text")
                or item.get("standardized_text")
                or item.get("description")
                or item.get("segment_text")
                or ""
            )
            score = item.get("_relevance_score")
            if score is None:
                dist = float(item.get("_distance", 0.0) or 0.0)
                score = max(0.0, 1.0 - dist)
            normalized.append(
                {
                    **{k: v for k, v in item.items() if k not in {actual_vec_col, "embedding", "vector"}},
                    "rank": idx + 1,
                    "score": float(score),
                    "text": str(text_val),
                    "source_pdf": str(
                        item.get("source_pdf")
                        or item.get("source_url")
                        or item.get("source_uri")
                        or item.get("filename")
                        or ""
                    ),
                    "table_name": resolved_table,
                }
            )
        return normalized
    except Exception as exc:
        return [{"error": str(exc), "table_name": resolved_table, "query": query}]


async def async_hybrid_search_lance_table(
    table_name: str,
    query: str,
    *,
    top_k: int = 5,
    where: str | None = None,
    embedder: str = DEFAULT_EMBED_MODEL,
    dims: int = DEFAULT_EMBED_DIM,
) -> list[dict[str, Any]]:
    """Async wrapper around `hybrid_search_lance_table` for CocoIndex App `query_*` helpers."""
    results = hybrid_search_lance_table(
        table_name,
        query,
        top_k=top_k,
        where=where,
        embedder=embedder,
        dims=dims,
    )
    return [r for r in results if "error" not in r]


def get_search(
    app_name: str,
    *,
    embedder: str = "google/embeddinggemma-2",
    top_k: int = 5,
) -> Callable[..., list[dict[str, Any]]]:
    """Return a `search(query, *, top_k=..., filter=...)` closure for a CocoIndex App."""
    table_name = resolve_table_name(app_name)

    def search(
        query: str,
        *,
        top_k: int = top_k,
        filter: str | None = None,
    ) -> list[dict[str, Any]]:
        if not _HAS_LANCEDB:
            return [{"error": "lancedb not installed", "app_name": app_name, "query": query}]
        return hybrid_search_lance_table(
            table_name,
            query,
            top_k=top_k,
            where=filter,
            embedder=embedder,
        )

    search.__name__ = f"search_{app_name}"
    search.__doc__ = (
        f"CocoIndex -> LanceDB hybrid RRF search closure for `{app_name}` "
        f"(table: `{table_name}`, embedder: `{embedder}`, default top_k: {top_k})."
    )
    return search


def search_4_stage_factory_app(
    app_name: str,
    query: str,
    *,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Search a 4-stage factory App by name."""
    search = get_search(app_name, top_k=top_k)
    return search(query, top_k=top_k)


__all__ = [
    "BIEP_COCOINDEX_APPS",
    "CANONICAL_APP_TABLE_MAP",
    "LANCEDB_URL",
    "async_hybrid_search_lance_table",
    "get_lancedb_connection",
    "get_search",
    "get_table",
    "hybrid_search_lance_table",
    "resolve_table_name",
    "search_4_stage_factory_app",
]
