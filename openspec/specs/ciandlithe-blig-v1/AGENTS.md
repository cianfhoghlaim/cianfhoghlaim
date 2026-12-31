# ciandlithe-blig-v1 — Agent Routing

| Spec | Path |
|:--|:--|
| spec.md | [./spec.md](./spec.md) |

## Quick orientation

`ciandlithe-blig-v1` is the British Isles Law Intelligence Graph that composes BLIP v1 (civil-litigation) with BIPP v2 (political-accountability).

## Routing table

| I want to... | Look at... |
|:--|:--|
| View the composite pilot dossier + political-accountability context | `agents/ciandlithe/tools/composite_pilot.py` |
| Cross-reference a BLIP v1 cohort with BIPP v2 | `schemas_src/ciandlithe/case_studies/reform_civil_suit_dossier.py` |
| View the BIPP v2 source-of-truth | `../ciandlithe-blip-v1/` (planned) |