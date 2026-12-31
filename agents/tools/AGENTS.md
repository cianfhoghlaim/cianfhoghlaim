# `agents/tools/` — Unified Lakehouse Tool Modules

> Shared Google ADK 2.16+ `FunctionTool` and `BaseToolset` classes backed by canonical LanceDB (`open_lance_store()` + 768-d `EmbeddingGemma2Embedder`) and DuckLake (`lakehouse_connection(attach_lake=True, read_only=True)`).

## Canonical Modules (Consolidated)

| Canonical Module | Back-Compat Shims | Purpose |
|:--|:--|:--|
| `curriculum.py` | `curriculum_search.py`, `curriculum_tools.py` | 8-subnation curriculum search (`search_curriculum`), cross-nation comparison (`compare_curricula`), learning outcomes (`get_learning_outcomes`), subjects (`get_curriculum_subjects`), and `CurriculumSearchTools`. |
| `corpus.py` | `corpus_search.py`, `corpus_tools.py` | Dúchas folklore (`lake.cianfhoghlaim.duchas_folklore`), Gaois (`logainm_placenames`, `ainm_biographies`), CLARIN-UK, LanceDB chunks, and `CorpusSearchTools`. |
| `geospatial.py` | `geospatial_tools.py`, `spatial_query.py` | DuckDB Spatial & Gaeltacht / Celtic region boundaries, deprivation/LSOA queries, nearby schools, and `GeospatialTools`. |
| `statistics.py` | `statistics_query.py` | British Isles education metrics, cohorts (`lake.cianfhoghlaim.*_curriculum_cohorts`), trends, and `StatisticsTools`. |
| `translation.py` | `terminology.py`, `translation_tools.py` | Téarma (`lake.cianfhoghlaim.tearma_terminology`) + 6-Celtic-language translation & grammar validation (`TranslationTools`). |
| `_sync.py` | — | Thread-safe `run_async()` bridge so sync `BaseToolset` methods work cleanly inside running FastAPI/pytest event loops. |

## Usage

```python
from agents.tools.curriculum import compare_curricula, search_curriculum

hits = await search_curriculum("Bitheolaíocht GCE CCEA", language="ga", limit=3)
```

## Cross-References

- [`../AGENTS.md`](../AGENTS.md)
- [`../../.agents/skills/dignified-python/SKILL.md`](../../.agents/skills/dignified-python/SKILL.md)
- [`../../.agents/skills/lancedb/SKILL.md`](../../.agents/skills/lancedb/SKILL.md)
- [`../../.agents/skills/ducklake/SKILL.md`](../../.agents/skills/ducklake/SKILL.md)
