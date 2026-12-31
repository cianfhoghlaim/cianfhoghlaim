# `agents/adk/apps/` — Google ADK Web Studio App Matrix (`:8020`)

All **17** subdirectories expose a `root_agent` discovered by Google ADK Web Studio (`http://127.0.0.1:8020/list-apps`).

```bash
# Start ADK Web Studio locally (loopback-only)
mise run devops:adk-web:local
```

> **Routing note:** `root` (`cian_root_agent`) currently delegates to the education/geospatial subset (`lc_subject`, `jc_subject`, `geospatial`). For infrastructure, repo research, and operator workflows, select **`infra_orchestrator`**, **`operator_hub`**, or **`dev_env`** directly in ADK Web Studio.

| App | Model (LiteLLM) | Tools / Sub-Agents | Zone / Privacy | Backing Pipelines & DBs | Sample Prompt |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`infra_orchestrator`** | `gemini-4-hydrogen-aistudio` | `13` tools (+ opt-in `MCPToolset`) | Zone-A/B guarded (`:8888` for vault) | `infra_catalog.duckdb`, `dlt_sources/bonneagar/{stack_source_plans,browser_sessions,game_captures}.py`, `ccc`, MLflow Prompt Registry, iPad/DocuSeal | *"Which `bonneagar` stacks are OCI-ready and matched to `codeolas`?"* |
| **`operator_hub`** | `gemini-4-neon-aistudio` (or `local`) | `5` tools | Zone-B (`AI_OPERATOR_LOCAL_ONLY=1` → `:8888`) | `dlt_sources/bonneagar/interactive_workflows.py`, `scripts/ai_provider_migration.py` | *"Check readiness of all 12 interactive workflows without deleting anything."* |
| **`dev_env`** | `gemini-4-neon-aistudio` | `8` tools | Zone-A (repo/dev) | `agents/adk/tools/dev_env.py` (`ccc`, `drift_detect`, `hf_best_model`, `openspec`, `mise`) | *"Run `openspec_list_specs` and check skill lint status."* |
| **`research`** | `SequentialAgent` (sub-agents) | `3` sub-agents (`planner`, `loop`, `composer`) | Zone-A (public research) | `agents/adk/research/research_agent.py` | *"Compare Leaving Cert and A-Level Mathematics calculus strands."* |
| **`root`** | `gemini-4-neon-aistudio` | `3` sub-agents (`lc_subject`, `jc_subject`, `geospatial`) | Zone-A | `agents/adk/orchestrators/root_agent.py` | *"Route me to the Leaving Cert syllabus extractor."* |
| **`lc_subject`** | `gemini-4-neon-aistudio` | `12` Pydantic v2 + HF Transformers tools (+ retrieval) | Zone-A | `schemas_src/british_isles/`, `dlt_sources/british_isles/republic_of_ireland/education/`, `cocoindex_flows/british_isles/` | *"Extract learning outcomes from this Leaving Cert Maths syllabus."* |
| **`jc_subject`** | `gemini-4-neon-aistudio` | `5` Pydantic v2 + HF Transformers tools (+ retrieval) | Zone-A | Same British Isles education dirs as `lc_subject` | *"Parse this Junior Cycle CBA descriptor into structured JSON."* |
| **`curriculum`** | `gemini-4-neon-aistudio` | `4` tools | Zone-A | DuckLake `lake.education.subjects` (`agents/tools/curriculum.py`) | *"Find learning outcomes overlapping between LC and GCSE Chemistry."* |
| **`translation`** | `gemini-4-neon-aistudio` | `3` tools | Zone-A | `agents/adk/domain/translation_agent.py` (EN + 6 Celtic languages) | *"Translate this curriculum objective accurately into Irish (ga)."* |
| **`geospatial`** | `gemini-4-neon-aistudio` | `4` tools | Zone-A (GPS-gated) | `agents/tools/geospatial.py`, `stedding/lakehouse/geospatial/` | *"Summarize regional school coverage statistics across Connacht."* |
| **`personal_archive`** | `gemini-4-neon-aistudio` | `10` tools | **Zone-B zero-egress** | `stedding/lakehouse/leabharlann_index.duckdb`, `dlt_sources/local/` | *"Search my local module archive metadata for notes on linear algebra."* |
| **`email_triage`** | Tier-3 `:8888` (cloud env-gated) | `4` tools | **Zone-B zero-egress** | `dlt_sources/local/` email inbox | *"Triage unread inbox subjects into action/reference categories locally."* |
| **`media_intel`** | `gemini-4-neon-aistudio` | `7` tools | `shippable: false` | `agents/adk/tools/comic_stack_tools.py`, `stedding/lakehouse/media_comics.duckdb` | *"Inspect design-pattern descriptors for the local media library."* |
| **`political_analyst`** | `gemini-4-carbon-aistudio` (LiteLLM) | `4` tools | Zone-A (OSINT ceiling) | `agents/adk/apps/political_analyst/tools.py`, `stedding/lakehouse/british_isles_politics.duckdb` | *"Compare public education policy references across IE and UK parliaments."* |
| **`education_research`** | `SequentialAgent` + `LoopAgent` | `google_search` + planner/evaluator/composer | Zone-A (public research) | `agents/adk/research/education_research_agent.py` | *"Compare OECD and British Isles senior secondary policy frameworks."* |
| **`bunchloch_research`** | `SequentialAgent` (Hunter → Gatherer → Analyst) | `5` Lakehouse tools | Zone-A/B local | `agents/adk/research/bunchloch_research_agent.py` | *"Find prerequisite chains and notes across my local CS/Gaeilge archive."* |
| **`agui_curriculum`** | `gemini-4-neon-aistudio` (`BuiltInPlanner`) | `3` AG-UI 1.0 SSE tools | Zone-A | `agents/adk/curriculum/agui_curriculum_agent.py` | *"Stream Junior Cycle Maths learning outcomes for CopilotKit."* |

## Opt-In ADK `MCPToolset` Flags

By default `agents/adk/tools/mcp_toolsets.py` returns `[]` so ADK Web starts with zero external side effects. Opt in explicitly:

- `ADK_ENABLE_CRAWL4AI_MCP=1` — attaches local Crawl4AI `0.9.6` Streamable HTTP (`http://127.0.0.1:11235/mcp`).
- `ADK_ENABLE_CODEOLAS_MCP=1` — attaches local Códeolas stdio MCP server.

Interactive Chrome CDP (`:9222`) is **never** attached autonomously to ADK agents.
