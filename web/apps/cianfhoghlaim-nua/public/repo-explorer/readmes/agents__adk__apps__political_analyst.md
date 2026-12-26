# British Isles Political Analyst — Google ADK App

Zone A (`ClearanceScope.PUBLIC`) conversational research team providing **unbiased, source-attributed, read-only** answers across:
- **Republic of Ireland (`IE`)** — `RoiPoliticalResearchAgent`
- **Northern Ireland (`NI`)** — `NiPoliticalResearchAgent`
- **England / UK (`ENG`)** — `EngUkPoliticalResearchAgent`

## Guarantees
- Strictly read-only (`read_only=True`) and allowlisted DuckDB tables only (`query_politics_duckdb` rejects unknown tables and SQL-like write/injection tokens).
- Equal per-jurisdiction retrieval budgets via `compare_cross_jurisdiction_topic()` and `ParallelAgent("CrossJurisdictionResearchFanOut")`.
- Post-response neutrality & citation guardrail helper (`check_neutrality_and_citations()`).
- Zero partisan ranking, scoring, endorsements, or voting recommendations.

## Running in ADK Web Studio
```bash
uv run adk web agents/adk/apps
```
Select **`political_analyst`** in the UI (defaults to `CIANCHOSAINT_GEMINI_PRO_MODEL=gemini-4-carbon-aistudio` / `CIANCHOSAINT_GEMINI_FLASH_MODEL=gemini-4-neon-aistudio`; offline fallback via local Unsloth Studio Gemma 4 on `:8888`).
