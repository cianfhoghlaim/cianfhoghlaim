# `sruth/` — Bounded Domain Verticals

`sruth/` houses the strictly isolated domain streams that share the root Cianfhoghlaim data, ML, web, and infrastructure substrate (`packages/*`, `schemas_src/_shared/`, `web/packages/*`, `bonneagar/`) without coupling to one another.

## Active Verticals

| Vertical | README | Antigravity Rules | Domain Scope |
|:--|:--|:--|:--|
| **`ciancheiltis`** | [`ciancheiltis/README.md`](ciancheiltis/README.md) | [`ciancheiltis/GEMINI.md`](ciancheiltis/GEMINI.md) | 7 Celtic & insular vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `uls`), TG4 Foghlaim, CLARIN, Gaois/Crúbadán NLP |
| **`cianchosaint`** | [`cianchosaint/README.md`](cianchosaint/README.md) | [`cianchosaint/GEMINI.md`](cianchosaint/GEMINI.md) | Clearance-scoped OSINT (`ClearanceScope`), HMGCC/CyberChef, road-safety triage, BIPP v2 political accountability |
| **`ciandlithe`** | [`ciandlithe/README.md`](ciandlithe/README.md) | [`ciandlithe/GEMINI.md`](ciandlithe/GEMINI.md) | British Isles Law Intelligence Graph (BLIG v1), statutory & tribunal OSINT, RAGAS legal evals |
| **`crypteolas`** | [`crypteolas/README.md`](crypteolas/README.md) | [`crypteolas/GEMINI.md`](crypteolas/GEMINI.md) | Cryptography & security research vertical |
| **`gemini_hackathon`** | [`gemini_hackathon/README.md`](gemini_hackathon/README.md) | [`gemini_hackathon/GEMINI.md`](gemini_hackathon/GEMINI.md) | Public NCCE & cross-jurisdiction equivalency Gradio/HF Spaces showcases |
| **`tuatha`** | [`tuatha/README.md`](tuatha/README.md) | [`tuatha/GEMINI.md`](tuatha/GEMINI.md) | British Isles Formative Assessment MMO (PixiJS 2.5D + Babylon.js 3D + SpacetimeDB/`wgpu` Rust crates + `ANAM` media-intel) |

## Isolation Contract

1. **No Cross-`sruth` Imports**: Code inside `sruth/<flow_A>/` **must never** import directly from `sruth/<flow_B>/`. Promote shared types or helpers into `schemas_src/_shared/`, `packages/*`, or `web/packages/*`.
2. **Per-Vertical `GEMINI.md`**: Every vertical maintains a concise `GEMINI.md` (`< 24 KB`), validated by `python3 scripts/_antigravity_validate.py`.
3. **Zero-Egress Vaults**: Private vault corpora in `stedding/{identity,dlithe_vault,chosaint_vault}/` must route exclusively to Local Unsloth Studio Gemma 4 (`http://localhost:8888/v1`).

## Auditing Boundaries

```bash
# Validate all sruth/*/GEMINI.md files & workspace rules
python3 scripts/_antigravity_validate.py

# Run parallel boundary audit workflow in Antigravity:
# /run-workflow Run docs/examples/antigravity/workflows/audit_sruth_and_skills.py
```

See [`.agents/rules/sruth-boundaries.md`](../.agents/rules/sruth-boundaries.md) and [`.agents/agents/sruth-boundary-auditor.md`](../.agents/agents/sruth-boundary-auditor.md).
