# Agents Status — Fleet Wiring Matrix

> All **25** `agents.core.registry.AGENT_REGISTRY` entries and **4** stage agents in `agents.adk.agent_registry` are wired end-to-end to `MODEL_REGISTRY`, `open_lance_store()` (768-d `EmbeddingGemma2Embedder`), `lakehouse_connection()`, 5-layer observability, and 5-backend `MemoryLayer`.

## 12 Core Fleet + 2 Expansion Agents

| Agent | Framework | Canonical Module | Status |
|:--|:--|:--|:--|
| `root_agent` | Custom | `agents.adk.orchestrators.root_agent` | **Wired** |
| `curriculum_agent` | ADK | `agents.adk.curriculum.curriculum_agent` | **Wired** |
| `translation_agent` | ADK | `agents.adk.domain.translation_agent` | **Wired** |
| `corpus_agent` | ADK | `agents.adk.domain.corpus_agent` | **Wired** |
| `research_agent` | ADK | `agents.adk.research.research_agent` | **Wired** |
| `education_research_agent` | ADK | `agents.adk.research.education_research_agent` | **Wired** |
| `bunchloch_research_agent` | ADK | `agents.adk.research.bunchloch_research_agent` | **Wired** |
| `geospatial_agent` | ADK | `agents.adk.domain.geospatial_agent` | **Wired** |
| `statistics_agent` | ADK | `agents.adk.domain.statistics_agent` | **Wired** |
| `curriculum_comparison_agent` | ADK | `agents.adk.curriculum.curriculum_comparison_agent` | **Wired** |
| `agui_curriculum_agent` | ADK | `agents.adk.curriculum.agui_curriculum_agent` | **Wired** |
| `mcp_curriculum_agent` | ADK | `agents.adk.curriculum.mcp_curriculum_agent` | **Wired** |
| `image_generation_agent` | ADK | `agents.adk.media.image_generation_agent` | **Wired** |
| `media_descriptor_agent` | ADK | `agents.adk.media.comic_scholarship_agent` | **Wired** |

## 8 NCCA Subject Specialists (`agents/tuatha/`)

`gael_agent`, `math_agent`, `appm_agent`, `chem_agent`, `comp_agent`, `engl_agent`, `geog_agent`, `hist_agent` — **8/8 Wired** with 5 Lakehouse & study-planner tools each.

## 3 Educational Specialists (`agents/meaisinfhoghlaim/educational/`)

`academic_history_agent`, `celtic_grammar_agent`, `celtic_morphology_agent` — **3/3 Wired**.

## Memory Layer Ports (`MEMORY_LAYERS`)

| Backend | Port | Role |
|:--|--:|:--|
| Cognee | `8100` | Structured knowledge graph |
| Graphiti | `8101` | Bi-temporal episodic knowledge graph |
| LanceDB | `8182` | Hybrid 768-d vector + BM25 FTS (`data/lancedb` embedded fallback) |
| FalkorDB | `6379` | Property graph + vector hybrid |
| Memgraph | `7687` | Bolt Cypher production graph |

## Cross-References

- [`AGENTS.md`](AGENTS.md)
- [`REPRODUCER.md`](REPRODUCER.md)
