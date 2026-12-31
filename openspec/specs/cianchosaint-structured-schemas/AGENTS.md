> **Status:** Superseded by `2026-12-28-replace-structured-with-hf-transformers-and-pydantic-v1` (`schemas_src/` + `packages/structured-output/`).

# AGENTS.md — cianchosaint-structured-schemas

## Routing

Per-vertical Pydantic v2 + HF Transformers extraction schemas for the 7 Q3 verticals.
Authored by `cianchosaint-structured-schemas-v1`.

## Quick start

```bash
# Inspect the 4-tier client chain (wholesale-copied from Cianfhoghlaim)
head -90 packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py

# Validate the 8 NEW Pydantic v2 + HF Transformers files
openspec validate cianchosaint-structured-schemas-v1 --strict

# Re-run the Pydantic v2 + HF Transformers runtime (requires schemas_src.cli)
schemas_src.cli validate schemas_src/cianchosaint/
```

## Key sources

- `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` — the canonical 4-tier client chain
- `schemas_src/cianchosaint/processing/` — 6 NEW Pydantic v2 + HF Transformers files
- `schemas_src/cianchosaint/political_parties/political_party_extraction.py` — shared
- `schemas_src/cianchosaint/politics/reform_uk_dossier_extraction.py` — pilot

## Adjacent specs

- `cianchosaint-bootstrap-v2` — the wholesale-copy umbrella
- `cianchosaint-pipeline` — the pipeline umbrella
- `cianchosaint-source-catalogue` — the 17-domain catalogue
- `cianchosaint-reform-uk-pilot-workflow` — uses `ExtractReformUkDossier`

## DO NOT

- DO NOT introduce new Pydantic v2 + HF Transformers clients outside the 4-tier chain.
- DO NOT omit the conservative-posture fields
  (`osint_ceiling_enforced` / `licence_posture` / `analyst_review_required`).
- DO NOT cite source URLs that are NOT on the OSINT allowlist.

## Skill pointers

- `.agents/skills/structured-output/SKILL.md` — Pydantic v2 + HF Transformers schema authoring
