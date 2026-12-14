# Tasks: 2026-12-13-codeolas-source-tracker-v1

## 1. Lineage corpus
- [x] 1.1 Restore `cian_mac_an_déisigh_uí_liatháin/` from `f4bc2cfcc^` (51 files, byte-identical)
- [x] 1.2 Remove the `cian_mac*/` ignore rule; add `teaching/school_placement/` (162 files, minus RStudio `rproj.user/` state)
- [x] 1.3 Root README *Credentials & Lineage* section + repository-map rows

## 2. Package
- [x] 2.1 `packages/codeolas/` workspace package + root `pyproject.toml` / `uv.lock`
- [x] 2.2 Models + catalog loader (unique ids, kind rules, private ⇒ local-only)
- [x] 2.3 Fetchers: github, docs, wikipedia (+ clipping freshness), local, media
- [x] 2.4 Diff + dlt store (DuckDB default, MotherDuck optional with private redaction) + markdown report
- [x] 2.5 CLI `codeolas validate|list|sync|report|diff`

## 3. Catalog
- [x] 3.1 `software_stack.yaml` (28 repos + 4 docs; dead Firecrawl monitor URLs replaced)
- [x] 3.2 `tuatha_history.yaml` (16 pages, en/ga/cy)
- [x] 3.3 `lineage.yaml` (11 pages incl. Déisi, Uí Liatháin, Kingdom of Dyfed, Teyrnas Dyfed + credential corpus)
- [x] 3.4 `tuatha_media.yaml` (3 private media dirs + tuatha source manifests)
- [x] 3.5 `codeolas_ref:` on the 9 celtic-history stubs

## 4. Tooling & verification
- [x] 4.1 mise tasks `data:codeolas:{validate,sync,test}`
- [x] 4.2 Offline pytest suite (12 tests)
- [x] 4.3 Live sync of all 64 sources, 0 errors; second run reports 0 changes
- [x] 4.4 `.agents/skills/codeolas/SKILL.md`

## 5. Phase 2 (follow-up)
- [ ] 5.1 Dagster asset + daily schedule + release sensor → `package-version-drift`
- [ ] 5.2 CocoIndex v1 App embedding changed docs / Wikipedia extracts into LanceDB `codeolas_chunks`
- [ ] 5.3 Cognee ingestion of `lineage` + `tuatha_history`
- [ ] 5.4 Retire `docs/firecrawl/monitors/upstream_packages/*.yml` or regenerate them from the catalog
