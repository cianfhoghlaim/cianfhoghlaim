# `cianfhoghlaim-codeolas` — Códeolas source tracker

> *Códeolas* ("code-knowledge"). One catalog of every source the project depends on or draws from, plus a tracker that records **what changed and when**.

| Kind | What is tracked | Fingerprint |
|:--|:--|:--|
| `github_repo` | latest release / tag + 10 most recent commits on the default branch | `rel=…\|head=…` |
| `docs_site` | `llms.txt`, changelogs, any page (HTML normalised to text) | sha256 of text |
| `wikipedia_page` | latest revision + plain-text extract, any language (`en:`, `ga:`, `cy:`, `gd:`…) | revision id |
| `local_path` | file manifest (path, sha256, size) | sha256 of manifest |
| `media_dir` | image/video manifest + dimensions + EXIF date | sha256 of manifest |

Wikipedia pages that have a saved **clipping** (Obsidian-style front-matter `created:`) also report the edits made since the page was clipped.

## Use

```bash
mise run codeolas:validate          # or: uv run codeolas validate
mise run codeolas:sync              # fetch → diff → load → report
uv run codeolas sync --domain lineage
uv run codeolas sync --id wikipedia.en.deisi
uv run codeolas list --domain tuatha_history
uv run codeolas report --days 30 --stdout
uv run codeolas diff wikipedia.en.ui-liathain
```

## Catalog

`catalog/*.yaml`, one list per domain:

| File | Domain | Contents |
|:--|:--|:--|
| `software_stack.yaml` | `software_stack` | 28 GitHub repos + 4 docs sites (dagster, dlt, duckdb, cocoindex, baml, lancedb, adk, copilotkit, hono, pangolin…) |
| `tuatha_history.yaml` | `tuatha_history` | Celtic-history Wikipedia pages (Dyfed, Brehon law, Mabinogion, Ogham…), mirrored by `codeolas_ref:` in `dlt_sources/media_text/celtic_history_research/*/source.yaml` |
| `lineage.yaml` | `lineage` | Déisi, Uí Liatháin, Kingdom of Dyfed / Teyrnas Dyfed and the rest, linked to clippings in `cian_mac_an_déisigh_uí_liatháin/`, plus the credential corpus itself |
| `tuatha_media.yaml` | `tuatha_media` | `stedding/` screenshots, comic captures and comics (**private**, local-only) |

To add a source, append an entry and run `codeolas validate`:

```yaml
- id: wikipedia.cy.deisi          # unique; lowercase [a-z0-9._-]
  kind: wikipedia_page
  domain: lineage
  title: Déisi (Cymraeg)
  locator: "cy:Déisi"
  clipping: path/to/clipping.md   # optional, wikipedia only
  tags: [dyfed]
```

## Storage

| | |
|:--|:--|
| Destination | dlt → `stedding/codeolas/tracker.duckdb`, dataset `codeolas` (tables `sources`, `snapshots`, `changes`) |
| MotherDuck | `CODEOLAS_DESTINATION=motherduck` (uses `cianfhoghlaim.dlt_common.get_motherduck_destination`); `private` sources are redacted to fingerprints + counts |
| Reports | `stedding/codeolas/reports/YYYY-MM-DD.md` |
| Overrides | `CODEOLAS_HOME`, `CODEOLAS_DUCKDB_PATH`, `CODEOLAS_CATALOG_DIR`, `CODEOLAS_REPO_ROOT` |
| GitHub auth | `GITHUB_TOKEN` / `GH_TOKEN`, else the existing `gh auth token` login |

```sql
-- duckdb stedding/codeolas/tracker.duckdb
SELECT source_id, kind, headline, detected_at FROM codeolas.changes ORDER BY detected_at DESC LIMIT 20;
```

Spec: [`openspec/changes/2026-12-13-codeolas-source-tracker-v1/`](../../openspec/changes/2026-12-13-codeolas-source-tracker-v1/proposal.md).

## Deep Research → Multi-Modal Source Plan

To turn Deep Research outputs into structured `codeolas` + `dlt` + Browser-MCP source plans across `cianfhoghlaim`, `sruth/ciandlithe`, and `sruth/cianchosaint`, see:
- **Case Study & Modality Router:** [`docs/architecture/DEEP_RESEARCH_TO_CODEOLAS_SOURCE_PLAN_CASE_STUDY.md`](../../docs/architecture/DEEP_RESEARCH_TO_CODEOLAS_SOURCE_PLAN_CASE_STUDY.md)
- **MLflow Prompt-as-IaC templates:** [`bonneagar/scripts/register_iac_prompts.py`](../../bonneagar/scripts/register_iac_prompts.py) (`codeolas-deep-research-source-planner`, `codeolas-visual-browser-capture`)
