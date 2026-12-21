"""Unified Lakehouse-wired Agent Tools (`agents.tools`).

Canonical domain modules:
  - `agents.tools.curriculum` (merges `curriculum_search` + `curriculum_tools`)
  - `agents.tools.corpus` (merges `corpus_search` + `corpus_tools`)
  - `agents.tools.geospatial` (merges `spatial_query` + `geospatial_tools`)
  - `agents.tools.statistics` (`statistics_query`)
  - `agents.tools.translation` (merges `terminology` + `translation_tools`)
"""
from __future__ import annotations

from .corpus import (
    CorpusSearchTools,
    CorpusStats,
    DictionaryEntry,
    SearchResult,
    get_corpus_stats,
    search_corpus_lancedb,
    search_duchas_collection,
    search_teanglann,
)
from .curriculum import (
    CurriculumComparison,
    CurriculumSearchResult,
    CurriculumSearchTools,
    compare_curricula,
    find_similar_content,
    get_curriculum_subjects,
    get_learning_outcomes,
    search_curriculum,
)
from .geospatial import (
    AreaStatistics,
    GeospatialTools,
    NearbySchool,
    SpatialAggregation,
    calculate_haversine_distance,
    find_nearby_schools,
    get_area_statistics,
    get_deprivation_correlation,
    query_by_area,
)
from .statistics import (
    NationComparison,
    StatisticsResult,
    StatisticsTools,
    TrendData,
    compare_nations,
    get_trend,
    list_available_metrics,
    query_statistics,
)
from .translation import (
    CELTIC_LANGUAGES,
    IRISH_DIALECTS,
    TEARMA_DOMAINS,
    DomainInfo,
    TerminologyEntry,
    TranslationTools,
    compare_terminology,
    get_available_domains,
    get_domain_terms,
    lookup_tearma,
    search_terminology,
    translate_to_english,
    translate_to_irish,
)

__all__ = [
    "CELTIC_LANGUAGES",
    "IRISH_DIALECTS",
    "TEARMA_DOMAINS",
    "AreaStatistics",
    "CorpusSearchTools",
    "CorpusStats",
    "CurriculumComparison",
    "CurriculumSearchResult",
    "CurriculumSearchTools",
    "DictionaryEntry",
    "DomainInfo",
    "GeospatialTools",
    "NationComparison",
    "NearbySchool",
    "SearchResult",
    "SpatialAggregation",
    "StatisticsResult",
    "StatisticsTools",
    "TerminologyEntry",
    "TranslationTools",
    "TrendData",
    "calculate_haversine_distance",
    "compare_curricula",
    "compare_nations",
    "compare_terminology",
    "find_nearby_schools",
    "find_similar_content",
    "get_area_statistics",
    "get_available_domains",
    "get_corpus_stats",
    "get_curriculum_subjects",
    "get_deprivation_correlation",
    "get_domain_terms",
    "get_learning_outcomes",
    "get_trend",
    "list_available_metrics",
    "lookup_tearma",
    "query_by_area",
    "query_statistics",
    "search_corpus_lancedb",
    "search_curriculum",
    "search_duchas_collection",
    "search_teanglann",
    "search_terminology",
    "translate_to_english",
    "translate_to_irish",
]
