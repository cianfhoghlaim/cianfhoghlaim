# `dlt_sources/common/` — Shared DLT Ingestion Helpers

Shared HTTP client factories (`_http_factories.py`, `http_client.py`), self-hosted Crawl4AI `0.9.6` primary `site_crawler.py` (`OssBrowserRouter`), incremental/deduplication helpers (`incremental.py`, `deduplicator.py`), curriculum URL adapters (`curriculum_registry.py`, `source_adapters.py`), CLI dispatcher (`cli.py`), and destination deprecation shims (`destinations.py`, `named_destinations.py` -> [`../destinations/`](../destinations/)).

## Cross-References

- [`../AGENTS.md`](../AGENTS.md) — `dlt_sources/` architecture overview
- [`../DATA_PLATFORM_ROUTER.md`](../DATA_PLATFORM_ROUTER.md) — Cross-package conventions router
- [`../../packages/dlt-common/`](../../packages/dlt-common/) — Shared `cianfhoghlaim.dlt_common` workspace package
- [`../../.agents/skills/dlt/SKILL.md`](../../.agents/skills/dlt/SKILL.md) — DLT master routing skill
