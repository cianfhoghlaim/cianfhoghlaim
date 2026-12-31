# Sister-Repo Lift: `ciancheiltis-celtic-structured-lift-v1`

> **One-line summary:** Lift the canonical 8-entry CelticLanguage
> enum + the 7-vernacular Pydantic v2 Structured Output extractors + morphology + grammar
> + Duchas source Pydantic v2 Structured Output from cianfhoghlaim into ciancheiltis (the
> Celtic-language corpus sister repo).

## Source files (cianfhoghlaim)

| # | Source path | Bytes | Description |
|--:|---|--:|---|
| C.1 | `schemas_src/celtic/sources.py` | ~3 KB | The 8-entry `CelticLanguage` enum (ga + cy + gd + br + kw + gv + sga + non_celtic_indo_european) — the canonical Celtic taxonomy. |
| C.2 | `schemas_src/british_isles/_cross/vernacular_languages.py` | ~12 KB | The 7-vernacular Pydantic v2 Structured Output extractors (CY + GD + BR + KW + GV + FR_JE + FR_GG + SCO; 8 extraction functions) — the canonical cross-vernacular extraction surface. |
| C.3 | `schemas_src/celtic/morphology.py` | ~6 KB | The morphology schemas (noun cases, verb conjugations, mutations, lenition, eclipsis). |
| C.4 | `schemas_src/celtic/grammar_patterns.py` | ~7 KB | The grammar pattern extraction (VSO word order, preposition + pronoun concultation, relative clause formation). |
| C.5 | `schemas_src/celtic/gaois/duchas.py` | ~4 KB | The Duchas (Irish folklore + place-name) source Pydantic v2 Structured Output — gaois.ie is the canonical source. |

## Destination files (ciancheiltis)

| # | Destination path | Bytes | Source |
|--:|---|--:|---|
| C.1.dest | `~/dev/ciancheiltis/schemas_src/celtic/sources.py` | ~3 KB | C.1 (lift as-is — canonical taxonomy) |
| C.2.dest | `~/dev/ciancheiltis/schemas_src/_cross/vernacular_languages.py` | ~12 KB | C.2 (lift as-is — canonical cross-vernacular extraction) |
| C.3.dest | `~/dev/ciancheiltis/schemas_src/celtic/morphology.py` | ~6 KB | C.3 (lift as-is — corpus-specific morphology) |
| C.4.dest | `~/dev/ciancheiltis/schemas_src/celtic/grammar_patterns.py` | ~7 KB | C.4 (lift as-is — corpus-specific grammar) |
| C.5.dest | `~/dev/ciancheiltis/schemas_src/celtic/gaois/duchas.py` | ~4 KB | C.5 (lift as-is — corpus-specific Duchas source) |

## Transformation rules

### All 5 files — No transformation

The Celtic-language corpus IS the canonical taxonomy; ciancheiltis
is the home repo for these Pydantic v2 Structured Output files. The cianfhoghlaim versions
were authored here and lifted to the corpus repo. The
correspondence is exact:

| File | Why no transformation |
|---|---|
| C.1 | The `CelticLanguage` enum is the canonical 8-entry taxonomy used everywhere. |
| C.2 | The 7-vernacular Pydantic v2 Structured Output extractors are the canonical cross-vernacular surface. |
| C.3 | Morphology schemas are corpus-specific (cianfhoghlaim has no morphology consumer; ciancheiltis is the only consumer). |
| C.4 | Grammar patterns are corpus-specific. |
| C.5 | Duchas is corpus-specific (gaois.ie is the canonical source). |

The only transformation is the **path**: the cianfhoghlaim source
paths match the ciancheiltis destination paths exactly
(`schemas_src/celtic/{sources,morphology,grammar_patterns}.py` +
`schemas_src/celtic/gaois/duchas.py` + `schemas_src/_cross/vernacular_languages.py`).

## Per-PR step-by-step checklist

### PR #1 — Lift the canonical taxonomy + cross-vernacular extractors (3 items)

- [ ] **1.1** Copy `schemas_src/celtic/sources.py` → `~/dev/ciancheiltis/schemas_src/celtic/sources.py` (no transformation)
- [ ] **1.2** Copy `schemas_src/british_isles/_cross/vernacular_languages.py` → `~/dev/ciancheiltis/schemas_src/_cross/vernacular_languages.py` (no transformation)
- [ ] **1.3** Regenerate the ciancheiltis schemas_src: `cd ~/dev/ciancheiltis && uv run schemas_src.cli generate`

### PR #2 — Lift the morphology + grammar Pydantic v2 Structured Output (4 items)

- [ ] **2.1** Copy `schemas_src/celtic/morphology.py` → `~/dev/ciancheiltis/schemas_src/celtic/morphology.py` (no transformation)
- [ ] **2.2** Copy `schemas_src/celtic/grammar_patterns.py` → `~/dev/ciancheiltis/schemas_src/celtic/grammar_patterns.py` (no transformation)
- [ ] **2.3** Add the morphology + grammar extraction functions to the ciancheiltis `schemas_src` call site (`ciancheiltis/corpus/extract.py`)
- [ ] **2.4** Run `cd ~/dev/ciancheiltis && uv run pytest corpus/tests/test_morphology.py corpus/tests/test_grammar.py -v`

### PR #3 — Lift the Duchas source Pydantic v2 Structured Output + wire to the gaois.ie scraper (5 items)

- [ ] **3.1** Copy `schemas_src/celtic/gaois/duchas.py` → `~/dev/ciancheiltis/schemas_src/celtic/gaois/duchas.py` (no transformation)
- [ ] **3.2** Regenerate the schemas_src: `cd ~/dev/ciancheiltis && uv run schemas_src.cli generate`
- [ ] **3.3** Wire the Duchas Pydantic v2 Structured Output to the gaois.ie scraper in `ciancheiltis/sources/gaois.py`
- [ ] **3.4** Author `ciancheiltis/sources/tests/test_gaois_duchas.py` with the canonical gaois.ie scraping + Duchas extraction tests
- [ ] **3.5** Run `cd ~/dev/ciancheiltis && uv run pytest sources/tests/test_gaois_duchas.py -v`

## What stays behind (explicit)

- **The Phase 1 study-plan + oral-study-plan + certificate
  pipeline** — those are BIEP-specific and stay in cianfhoghlaim.
  ciancheiltis is the Celtic-language corpus sister repo; the BIEP
  ops surface doesn't apply here.
- **The 16 LC Convex tables + 5 jurisdiction tables** — ciancheiltis
  uses a different Convex schema (per the ciancheiltis Web layer).

## Sister-repo hand-off

- Ciancheiltis maintainer receives this lift patch + openspec
  change `2026-09-XX-ciancheiltis-lift-v1.md` (authored in
  `~/dev/ciancheiltis/openspec/changes/`).
- Approximate LOC delta: 380 LOC (~3 KB sources + ~12 KB
  vernaculars + ~6 KB morphology + ~7 KB grammar + ~4 KB Duchas +
  ~20 KB of CI/test scaffolding).
