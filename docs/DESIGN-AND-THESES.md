# UI/Game Design Inspiration & Policy Theses

> **Consolidated visual design references, description-only game pattern catalogue, and long-form policy/regulatory theses.**
> Assets directory: [`assets/README.md`](assets/README.md) · Docs hub: [`README.md`](README.md) · Root README: [`../README.md`](../README.md)

## Table of Contents

1. [Product & Game UI Inspiration Guide](#1-product--game-ui-inspiration-guide)
2. [Screenshot Gallery (`docs/assets/ui-inspiration/`)](#2-screenshot-gallery-docsassetsui-inspiration)
3. [Retro Educational Game Design Catalogue (Description-Only)](#3-retro-educational-game-design-catalogue-description-only)
4. [Thesis Index & `AI-Assisted UI/UX and IaC Integration` PDF](#4-thesis-index--ai-assisted-uiux-and-iac-integration-pdf)
5. [Deplatforming Thesis (Executive Summary & Outline)](#5-deplatforming-thesis-executive-summary--outline)
6. [Cross-References](#6-cross-references)

---

## 1. Product & Game UI Inspiration Guide

> Historical design mapping (originally generated 2025-12-30 for Google Stitch). Live frontend apps are now consolidated in `web/apps/cianfhoghlaim-nua/` and `sruth/tuatha` (see [`MONOREPO-AND-SRUTH.md`](MONOREPO-AND-SRUTH.md)).

### Product UI Patterns

| Reference | Key Patterns | Where Applied | Key Design Tokens |
|:--|:--|:--|:--|
| **MotherDuck** | Instant SQL feedback, 3-panel layout (Object Explorer / SQL Notebook / Table Explorer), column sparklines, CTE visualizer | Data exploration, curriculum analytics, monitoring dashboards | `--md-yellow` accent, `--md-neutral-100-900`, semantic success green |
| **PostHog** | Lemon UI chunky depth buttons (`border-b-4` active states), Navigation 3000 resizable panels, live Notebooks (insights + replays + markdown) | Progress dashboards, infra monitoring, resizable multi-column nav | `--posthog-red: #f54e00`, `--posthog-blue: hsl(228, 100%, 56%)`, layered elevation |
| **Duolingo** | Streak system, hearts/lives pacing, staggered snake learning path, tactile 3D buttons (`border-b-4`..`border-b-8`), mascot reaction states | XP/quest progression, Irish learning path, bite-sized feedback loops | `--duo-green: #4ade80`, `--duo-blue: #0ea5e9`, `--duo-rose: #f43f5e` |
| **Khan Academy** | Wonder Blocks system, mastery levels (`Attempted → Familiar → Proficient → Mastered`), detail cells, semantic pills, focus mode | Curriculum mastery tracking, skill unlock trees, content cards | `--khan-blue: #0085a1`, `--khan-green: #71ce7e`, `--khan-yellow: #ffbc00` |

### Game UI Patterns

| Reference | Key Patterns | Celtic Adaptation for `sruth/tuatha` |
|:--|:--|:--|
| **Hades 1 & 2** | Diegetic UI, chiaroscuro portraits, 3-choice vertical boon cards, shadow-first palette (`#1d1d2f`, `#3f3f4b`, `#ff6e61`, gold) | Celtic god boons, skill selection, dialogue HUD, status bars |
| **Clair Obscur: Expedition 33** | Reactive turn-based AP refund, obsidian/black marble/gold leaf materials, brushstroke roughness maps, Belle Époque framing | Insular knotwork (Book of Kells), ink-wash & gold leaf, slate & Ogham stone, uncial/insular display typography |
| **World of Warcraft** | Edit Mode HUD customization, semantic quest icons (Shield = Campaign, Circle = Side, Star = Legendary), map legend filtering, raid frames | Quest tracking, progressive-disclosure map zones, party frames; Druidic (purple/emerald/silver) vs. Celtic Gothic (slate/moss/wicker/bone runes) |
| **BitCraft Online** | Recipe tree crafting UI, Player → Settlement → Empire hierarchy, hex-based territory claims with decay indicators, supply upkeep widgets | Crafting interface, community/clan systems, territory upkeep |

### Shared Celtic Theme Tokens

```css
/* Primary Nations */
--celtic-irish: emerald-600;
--celtic-scottish: blue-600;
--celtic-welsh: red-600;
--celtic-breton: purple-600;

/* UI States */
--celtic-success: emerald-500;
--celtic-warning: amber-500;
--celtic-error: rose-500;
--celtic-info: sky-500;

/* Surfaces (Dark Mode First) */
--celtic-bg-primary: slate-900;
--celtic-bg-secondary: slate-800;
--celtic-bg-tertiary: slate-700;
--celtic-glass: slate-800/90;

/* Typography */
--font-display: "Cinzel", serif;
--font-body: "Inter", sans-serif;
--font-mono: "JetBrains Mono", monospace;
```

### Feature → Inspiration Quick Mapping

- **`tuatha` MMO:** HUD (Hades + WoW), Skill Trees (Clair Obscur + Khan mastery), Quest Tracking (WoW + Duolingo snake path), Dialogue (Hades), Combat UI (Clair Obscur + Hades), XP/Progression (Duolingo + Khan), Menu Aesthetics (Clair Obscur + Hades).
- **Education platform:** Learning Path (Duolingo + Khan), Progress & Content Cards (Khan), Dashboards (PostHog + MotherDuck).
- **Analytics / Web3 / Portal / Code Intel:** Instant SQL, sparklines, column explorer, and CTE visualizations (MotherDuck), resizable panels, notebooks, and source cards (PostHog).

---

## 2. Screenshot Gallery (`docs/assets/ui-inspiration/`)

All 9 reference screenshots live under [`assets/ui-inspiration/`](assets/ui-inspiration/) (indexed in [`assets/README.md`](assets/README.md)):

| Category | Asset | Inspiration Role |
|:--|:--|:--|
| **Product UI** | [`assets/ui-inspiration/motherduck-homepage.png`](assets/ui-inspiration/motherduck-homepage.png) | 3-panel analytics & instant SQL UX |
| **Product UI** | [`assets/ui-inspiration/posthog-homepage.png`](assets/ui-inspiration/posthog-homepage.png) | Lemon UI depth buttons & Navigation 3000 |
| **Product UI** | [`assets/ui-inspiration/duolingo-homepage.png`](assets/ui-inspiration/duolingo-homepage.png) | Streaks, snake path & tactile 3D controls |
| **Product UI** | [`assets/ui-inspiration/khanacademy-homepage.png`](assets/ui-inspiration/khanacademy-homepage.png) | Mastery levels & Wonder Blocks cards |
| **Game UI** | [`assets/ui-inspiration/hades-fight-ui.png`](assets/ui-inspiration/hades-fight-ui.png) | Shadow-first diegetic combat HUD |
| **Game UI** | [`assets/ui-inspiration/hades-boons-ui.png`](assets/ui-inspiration/hades-boons-ui.png) | 3-choice vertical boon selection cards |
| **Game UI** | [`assets/ui-inspiration/clair-obscur-hud.png`](assets/ui-inspiration/clair-obscur-hud.png) | Reactive turn-based combat & material frames |
| **Game UI** | [`assets/ui-inspiration/clair-obscur-skill-tree.png`](assets/ui-inspiration/clair-obscur-skill-tree.png) | Character progression skill tree |
| **Game UI** | [`assets/ui-inspiration/wow-ui-gallery.png`](assets/ui-inspiration/wow-ui-gallery.png) | MMO quest icons, raid frames & map legends |

---

## 3. Retro Educational Game Design Catalogue (Description-Only)

> [!NOTE]
> Superseded as the primary inspiration surface by the canonical [`.agents/skills/media-intel/SKILL.md`](../.agents/skills/media-intel/SKILL.md) skill (`Hades` / `Avatar` / `X-Men` / `Wheel of Time` + retro homage tier). Strictly **description-only (`shippable = false`)** — no copyrighted pixels, panels, frames, or game art are ever shipped.

Historical 5th pipeline design for `retro_design_patterns/`:
1. Headless **libretro cores** (`mesen`, `snes9x`, `gambatte`, `mgba`, `genesis_plus_gx`, `pcsx_rearmed`) capturing scene transitions + 5s intervals from operator-owned ROMs.
2. **SAM3** (`facebook/sam3`) sprite/UI segmentation into typed `SegmentationMask` records.
3. VLM pattern extraction via `ExtractGameDesignPattern(image, game_ctx) -> GameDesignPattern`.
4. Embedding into `cianfhoghlaim.retro.design_patterns` LanceDB table via shared `_lifespan.py`.
5. Subject-conditioned asset generation (**2D:** Flux / Z-Image-Turbo / Qwen-Image / FIBO → `stedding/asset_generation/2d/<subject>/`; **3D:** TRELLIS.2-4B + SAM-3D-Objects → `s3://cianfhoghlaim-asset-v2/3d/<subject>/`).

**v1 starting library:**
- **Number Munchers** (NES / `mesen`) — math drill mapping to `LC-MATHS-LO-2.x`.
- **Oregon Trail** (Apple II / MAME placeholder, out of libretro v1 scope) — history/geography vignettes.
- **Where in the World is Carmen Sandiego?** (Sega Genesis / NES) — geography + detective-puzzle pedagogy.

**Deferred to v2:** NEAT/RL play-agent trajectories, additional retro games, public HuggingFace Spaces showcase.

---

## 4. Thesis Index & `AI-Assisted UI/UX and IaC Integration` PDF

Formerly tracked in `docs/THESES.py`:

| Slug | Title | Type | Published | Location / Status |
|:--|:--|:--|:--|:--|
| `regulating_big_tech_in_british_isles` | *Regulating Big Tech in the British Isles* | PDF | 2026-08-01 | External / sister paper (not present inside `docs/`) |
| `deplatforming_thesis` | *Deplatforming — A British Isles Authority* | Markdown | 2026-08-05 | [Section 5 below](#5-deplatforming-thesis-executive-summary--outline) |
| `ai_assisted_ui_ux_iac` | *AI-Assisted UI/UX and IaC Integration* | PDF | — | [`assets/AI-Assisted-UI-UX-and-IaC-Integration.pdf`](assets/AI-Assisted-UI-UX-and-IaC-Integration.pdf) |

---

## 5. Deplatforming Thesis (Executive Summary & Outline)

**Sister paper to `regulating_big_tech_in_british_isles.pdf`** (per `2026-08-05-official-media-biep-v3-coverage-v1`, closing issue #51).

### Executive Summary

This thesis examines the structural mechanisms by which technology platforms have become de facto public utilities in the British Isles (8 jurisdictions: UK + Crown Dependencies), and proposes a framework for democratic accountability analogous to the regulatory architecture that emerged for railways (19th c.), broadcasting (20th c.), and financial services (post-2008). The central argument is that **deplatforming** — the unilateral removal of users, content, or entire services from platforms — is the 21st-century equivalent of compelling a railway company to refuse service, and requires analogous statutory protections.

### Section Outline

1. **The deplatforming gap** — current law treats platforms as publishers (§230-style) while the practical effect is infrastructure access denial.
2. **Historical analogy: the 1844 Railway Act + 1889 Telegraph Act** — how Britain regulated essential infrastructure in the 19th century.
3. **The 3-tier platform taxonomy** — public square / public utility / publisher (Sarah Wynn-Williams + Cory Doctorow framework).
4. **The 8-jurisdiction survey** — UK + Crown Dependencies: 6+ existing regulators, 0 with explicit deplatforming authority.
5. **Case studies** — Capitol riot deplatformings (Jan 2021), Parler (Jan 2021), Brazilian election deplatformings (2022).
6. **The proposed British Isles Deplatforming Authority (BIDA)** — statutory body with cross-jurisdiction remit, modeled on Ofcom.
7. **The Companies House re-identification problem** — Crown bodies must be distinguishable from registered companies (issue #50).
8. **The HMGCC 12-week rolling window** — institutional mechanism for ongoing public-interest media coordination (issue #49).
9. **Implementation roadmap** — phased 5-year rollout aligned with the BIEP v3 multi-jurisdiction pipeline.
10. **Conclusion** — platforms as the new commons require 21st-century regulatory frameworks.

---

## 6. Cross-References

- Media/game inspiration skill (canonical, `shippable = false`): [`.agents/skills/media-intel/SKILL.md`](../.agents/skills/media-intel/SKILL.md)
- Tuatha MMO skill: [`.agents/skills/tuatha/SKILL.md`](../.agents/skills/tuatha/SKILL.md)
- Asset inventory: [`assets/README.md`](assets/README.md)
- Research briefs & upstream clones: [`research/README.md`](research/README.md)
- Read-only external research corpus: `../../leabharlann/` (never modify)
- Docs hub: [`README.md`](README.md)
