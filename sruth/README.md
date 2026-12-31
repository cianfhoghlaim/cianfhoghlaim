# `sruth/` — Strictly Isolated Domain Verticals

> **Six bounded domain verticals sharing Cianfhoghlaim's root data, ML, web, cryptographic, and zero-trust infrastructure substrate (`packages/*`, `schemas_src/`, `web/packages/*`, `bonneagar/`) with zero cross-`sruth` imports.**

![5-Domain x 4-Axis Stack Matrix](../docs/assets/architecture/monorepo-5-domain-4-axis-matrix.svg)

---

## 1. Vertical Directory & Specializations

| Vertical | Dedicated README & Rules | Domain Mission & Key Specializations |
|:--|:--|:--|
| **[`cianchosaint/`](cianchosaint/README.md)** | [`README.md`](cianchosaint/README.md) · [`GEMINI.md`](cianchosaint/GEMINI.md) | British Isles cyber defence, Garda/PSNI `H3` roads-policing epicentre cascade, 5-question mast/ADP statutory wizard, zero-code CSV CNI NIS2 atlas, May 2027 electoral simulator, and Shamir + `ML-KEM-768` bastion |
| **[`ciandlithe/`](ciandlithe/README.md)** | [`README.md`](ciandlithe/README.md) · [`GEMINI.md`](ciandlithe/GEMINI.md) | British Isles Law Intelligence Graph (`BLIG v1`: 7 cohorts × 8 nations), fail-closed `osint_ceiling_enforced=True` & `auto_submitted=False` self-rep/clinic dossiers, and local-only `stedding/dlithe_vault/` |
| **[`ciancheiltis/`](ciancheiltis/README.md)** | [`README.md`](ciancheiltis/README.md) · [`GEMINI.md`](ciancheiltis/GEMINI.md) | 7 Celtic & insular vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `uls`), Seanchló HTR → Caighdeán alignment, `Gaois`/`Dúchas`/`CLARIN-UK`/UD treebanks, Apertium grammar gates, and dialect TTS |
| **[`tuatha/`](tuatha/README.md)** | [`README.md`](tuatha/README.md) · [`GEMINI.md`](tuatha/GEMINI.md) | 8-jurisdiction Formative Assessment MMO (`PixiJS v8` 2.5D + `Babylon.js` 3D + `SpacetimeDB`/`wgpu` Rust workspace), 5-Rung Evidence Ladder, `1.5×` Celtic bonus, and Soulbound `CredAnchor.sol` proofs |
| **[`crypteolas/`](crypteolas/README.md)** | [`README.md`](crypteolas/README.md) · [`GEMINI.md`](crypteolas/GEMINI.md) | Sovereign cryptographic verification, Soulbound educational credentials (`packages/web3-credentials`), ERC-4361 SIWE, `x402` HTTP challenges, and quantitative protocol risk analytics |
| **[`gemini_hackathon/`](gemini_hackathon/README.md)** | [`README.md`](gemini_hackathon/README.md) · [`GEMINI.md`](gemini_hackathon/GEMINI.md) | Public Cloud Run & Hugging Face Spaces Gradio studios showcasing UK NCCE row×column learning graphs, 12-principle pedagogy overlays, and cross-jurisdiction Sankey equivalencies |

---

## 2. Hard Isolation & Privacy Laws

1. **Zero Cross-`sruth` Imports:** `sruth/<flow_A>/` **MUST NOT** import from `sruth/<flow_B>/`. Shared abstractions live exclusively in Tier-1 [`../packages/`](../packages/README.md), [`../schemas_src/`](../schemas_src/README.md), or [`../web/packages/`](../web/README.md).
2. **Fail-Closed Zone-B Air-Gap:** Any path touching `stedding/{dlithe_vault,chosaint_vault,identity}/` or `INTRANET_AIRGAP_MODE=1` routes **100% locally** to Unsloth Gemma 4 (`http://127.0.0.1:8888/v1`).
3. **Lean `< 24 KB` Rule Files:** Validated across all `sruth/*/GEMINI.md` files via `python3 scripts/_antigravity_validate.py`.
