# Legacy Alias Notice — `cocoindex_flows/biep_parity/`

Canonical 4-stage BIEP CocoIndex 1.4 factories now live under [`../curriculum/`](../curriculum/__init__.py):

- [`../curriculum/four_stage_extraction.py`](../curriculum/four_stage_extraction.py) — 4-stage BAML extraction dispatch (`lc`, `jc`, `gcse`, `alevel`)
- [`../curriculum/four_stage_factory.py`](../curriculum/four_stage_factory.py) — 4-stage CocoIndex 1.4 App factory
- [`../curriculum/ireland/lc_subjects.py`](../curriculum/ireland/lc_subjects.py) — 15 Leaving Certificate subjects bilingual factory & `search_<subject>` closures
- [`../curriculum/baml_integration.py`](../curriculum/baml_integration.py) — `@baml_extraction_flow` decorator & runtime metrics helpers
- [`../curriculum/_factory.py`](../curriculum/_factory.py) — 8-subnation British Isles education factory

All modules in `cocoindex_flows/biep_parity/` remain active re-export shims. See [`../AGENTS.md`](../AGENTS.md) and [`../LEGACY_ALIASES.md`](../LEGACY_ALIASES.md).
