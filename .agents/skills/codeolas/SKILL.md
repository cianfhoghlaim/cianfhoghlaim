---
name: codeolas
description: "Códeolas source tracker (packages/codeolas/) — one catalog of every source the project depends on or draws from (GitHub repos, docs sites/llms.txt, Wikipedia pages in en/ga/cy/gd, local files, media/screenshots) with snapshot + diff change tracking into DuckDB and a markdown report. Use when the user asks 'what changed upstream', 'track this repo/docs/Wikipedia page', 'add a source', 'has the Déisi / Uí Liatháin / Dyfed page changed since I clipped it', 'what's new in dlt/dagster/cocoindex', or mentions codeolas, source catalog, clipping freshness. Triggers: 'codeolas', 'codeolas sync', 'source catalog', 'track upstream', 'clipping', 'lineage pages', 'tuatha history sources'."
---

# Códeolas: source catalog + change tracker

**Code:** `packages/codeolas/` (import `cianfhoghlaim.codeolas`, CLI `codeolas`). **Spec:** `openspec/changes/2026-12-13-codeolas-source-tracker-v1/`.

## Quick commands

```bash
mise run codeolas:validate                 # catalog schema + clipping paths
mise run codeolas:sync                     # all 64 sources (~10 s), writes stedding/codeolas/reports/<date>.md
uv run codeolas sync --domain lineage -v   # one domain
uv run codeolas sync --id github.dlt-hub.dlt
uv run codeolas list --domain software_stack
uv run codeolas diff wikipedia.en.deisi
mise run codeolas:test                     # offline pytest suite
```

## Adding a source

1. Choose a catalog file: `software_stack`, `tuatha_history`, `tuatha_media` or `lineage` `.yaml`.
2. Add an entry. `id` must be unique; the convention is `<kind-prefix>.<owner-or-lang>.<slug>`, e.g. `github.dagster-io.dagster`, `wikipedia.cy.teyrnas-dyfed`, `docs.hono.llms`, `media.screenshots`.
3. Locators:
   - github: `owner/repo`
   - docs: an `https://` URL (prefer `llms.txt` or a changelog page)
   - wikipedia: `lang:Title`
   - local/media: a repo-relative or absolute path
4. Run `uv run codeolas validate`, then `uv run codeolas sync --id <id>`.

## Rules

- `private: true` is only valid for `local_path` / `media_dir`. Private content never leaves the machine, and it is redacted when `CODEOLAS_DESTINATION=motherduck`. Anything under `stedding/` (screenshots, comics, captures) MUST be private.
- Media is description-only (`shippable=false`). Track manifests; never commit the files.
- Wikipedia is CC-BY-SA-4.0. Keep `licence:` on entries.
- Clippings live in `cian_mac_an_déisigh_uí_liatháin/identity/lineage/references/clippings/` and are **never auto-overwritten**. The report only flags pages edited since they were clipped.
- A docs URL that starts returning 404 shows up as an `error` change. Replace the URL in the catalog rather than deleting the entry.

## Data

DuckDB `stedding/codeolas/tracker.duckdb`, dataset `codeolas`:

- `sources`: catalog plus `last_status` and `current_version`
- `snapshots`: written only when a fingerprint changes
- `changes`: `new` / `updated` / `error`, with headline, diff and details

## Phase 2 (not built yet)

Dagster schedule + release sensor → `package-version-drift`; CocoIndex → LanceDB `codeolas_chunks`; Cognee ingestion of `lineage` + `tuatha_history`.
