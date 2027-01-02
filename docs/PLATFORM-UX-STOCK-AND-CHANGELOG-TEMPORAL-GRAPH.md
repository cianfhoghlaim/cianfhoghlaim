# Bi-Temporal Knowledge Graph: Public Stock Pressure, Software-Update Docs & Captive UX Dark Patterns (2011–2026)

> **Open Backend Guide (`cianfhoghlaim`)**: Runs 100% offline (`USE_LOCAL_SCRAPES=true`, zero API keys or external network calls required) across `dlt` → `DuckDB` / `DuckLake` → `Graphiti 0.32.1` (`EpisodeType.json` bi-temporal episodes) → `Pydantic v2 + @structured_extractor` → `CocoIndex 1.4` (`LanceDB` hybrid RRF) → `Códeolas` diff tracking → `Marimo` reactive workbench.
>
> **Zero-PII & Read-Only Corpus Law**: All analyses operate strictly on public SEC `10-K`/`10-Q`/`S-4` disclosures, official software-update / Help-Center documentation, published regulatory rulings, and clinical/safeguarding frameworks (`WHO ICD-11 6B41`, NCCA `SPHE` / `Children First`, `KCSIE`, NI `CCEA`). Zero personal identifiers or `./stedding/` vault artifacts are stored or egressed.

---

## 1. Quick Start — Materialising & Querying the Bi-Temporal Graph Offline

```bash
# 1. Validate the Códeolas upstream change-tracking catalog (Tinder/MTCH, Grindr/GRND, Snap/SNAP, Bumble/BMBL & UK/ROI/EU regulators)
uv run codeolas validate

# 2. Materialise all 6 bi-temporal tables into local DuckDB / DuckLake via DLT merge
USE_LOCAL_SCRAPES=true uv run python -m dlt_sources.common.cli run-pipeline --source platform_ux_temporal_graph

# 3. Compare a pre-gamification point-in-time graph slice (2013) against today's paywalled regime (2026)
uv run python -c "
import json
from agents.meaisinfhoghlaim.memory.platform_ux_temporal_graph_sync import diff_temporal_graph_windows
print(json.dumps(diff_temporal_graph_windows('2013-06-01', '2026-06-01', platform_slug='grindr'), indent=2))
"

# 4. Run the deterministic stock-vs-changelog-vs-trauma de-entrapment suite
uv run python -c "
import json
from meaisinfhoghlaim.nlp.dating_and_ephemeral_ux_audit import (
    analyze_temporal_stock_doc_ux_alignment,
    build_trauma_and_generational_de_entrapment_dossier,
)
print(json.dumps(analyze_temporal_stock_doc_ux_alignment(), indent=2))
print(json.dumps(build_trauma_and_generational_de_entrapment_dossier(platform_slug='grindr', cohort='millennial', jurisdiction='IE'), indent=2))
"

# 5. Launch the interactive Marimo bi-temporal workbench
uv run python -m notebooks.cli edit 47_platform_ux_stock_temporal_graph
```

---

## 2. Bi-Temporal Graph Schema (`[valid_from, valid_until)` × `recorded_at` × `ingested_at`)

Every node in `temporal_graph_nodes` and every directed relationship in `temporal_graph_edges` carries **four temporal coordinates**:
- `valid_from` ($t_{\text{valid\_from}}$): When the equity regime, software-update documentation claim, or UX mechanic became active in the real world.
- `valid_until` ($t_{\text{valid\_until}}$): When that utility baseline or documentation claim ended or was superseded (`NULL` if still active).
- `recorded_at` ($t_{\text{recorded}}$): When the public SEC filing, release note, or regulator decision was published.
- `ingested_at` ($t_{\text{ingested}}$): When the record entered the Cianfhoghlaim lakehouse.

```mermaid
flowchart LR
    ISS["PublicIssuer (NASDAQ:MTCH, NYSE:GRND, NYSE:SNAP, NASDAQ:BMBL)"]
    STK["FinancialStockFilingSnapshot (Drawdown %, ARPU/RPP, Payer Churn)"]
    DOC["SoftwareUpdateDoc (Euphemistic Release Notes & Superseded Claims)"]
    UX["CaptiveUxChange (Scroll Geometry, Affinity Quarantine, Proximity Dilution, Streaks)"]
    REG["RegulatoryOrDefensiveCountermeasure (UK OSA, ROI CnaM/SPHE, EU DSA/GDPR Art.9, Firefox+uBO)"]

    ISS -->|"REPORTS_STOCK_AND_ARPU_PRESSURE"| STK
    STK -->|"MOTIVATES_CAPTIVE_MONETISATION_SHIFT (lead_lag_days)"| UX
    DOC -->|"EUPHEMIZES_IN_UPDATE_DOCS (divergence_score)"| UX
    DOC -->|"SUPERSEDES_OR_REFRAMES_PRIOR_DOC"| DOC
    UX -->|"CONSTRAINED_BY_REGULATOR_OR_DEFENCE"| REG
```

---

## 3. Cross-Platform Temporal Evidence Matrix: Stock Pressure vs Update Docs vs Captive UX

| Platform & Public Issuer | Equity / SEC Filing Regime | Official Software-Update Doc Framing | Actual Captive UX Change & Scroll Geometry | Documented Safeguarding / TFSV & Privacy Rulings |
| :--- | :--- | :--- | :--- | :--- |
| **Grindr** (`NYSE: GRND` — `Grindr Inc.`) | **2016–2020** Kunlun buyout + \$608.5M leveraged CFIUS divestiture; **Nov 2022 SPAC listing** (`~79%` post-spike drawdown before 2024–2025 ARPU-led rally; `>20%` revenue & `>40%` EBITDA margin targets, RPP `~\$22.85`). | Framed `Explore`, `Boost`, and cascade refreshes as *"connecting you with the global queer community and surfacing fresh faces beyond your immediate block."* (`Divergence: 0.95`) | **Infinite Vertical Distance-Diluted Grid**: Dismantled the historic bounded local grid ("everyone genuinely nearby"); capped free visible tiles, injected miles-away/Explore/Boost/ad tiles into limited screen slots, and gated basic filters/views behind **XTRA** & **Unlimited** (`~\$20–\$40+/mo`). | **Datatilsynet NOK 65M (`~€6.5M`) GDPR Art. 9 fine** for broadcasting GPS + special-category sexual-orientation data to ad-tech SDKs; historic precise-distance trilateration & underage age-assurance gaps. |
| **Tinder** (`NASDAQ: MTCH` — `Match Group, Inc.` / `MTCH Technology Services Ltd.`, Dublin) | **Nov 2015 IPO** monetization mandate; **2021–2026 `~80.3%` stock drawdown** (`~\$175` → `~\$31–\$38`) + multi-quarter Tinder payer declines offset by RPP hikes (`\$19.12`), weekly plans & **\$499/mo Select**. | **2015**: Daily like limits encourage *"more thoughtful swiping"*. **2017**: Gold `'Likes You'` is a *"time-saving concierge"*. **2019**: *"Elo is old news"* Help-Center rewrite (`Divergence: 0.89–0.91`). | **Horizontal Binary Swipe Variable-Ratio Loop**: Replaces scalar Elo wording with collaborative-filtering desirability matrices while withholding incoming likes and priority impressions behind **Plus / Gold / Platinum / Select / Boosts** and cohort-optimized pricing. | **`FTC v. Match Group` (\$14M settlement + dark-pattern ban)**: Match used known fraud/bot `"liked you"` notifications to sell subscriptions and obstructed cancellation; cross-brand repeat-offender gaps. |
| **Hinge & OkCupid** (`NASDAQ: MTCH` portfolio) | **2018–2019** full Hinge acquisition; positioned in 2023–2026 `MTCH` `10-K` filings as primary RPP growth engine compensating for Tinder payer churn. | Hinge marketed `"Designed to Be Deleted"` while framing **Standouts & Roses** (Nov 2020) as *"curating outstanding prompts from people most your type."* (`Divergence: 0.94`) | **Paywalled Compatibility Quarantine**: Hinge isolates the exact candidates its ML model predicts you are *most* attracted to into `Standouts` behind paid **Roses / HingeX**; OkCupid stripped free open search into a homogenised swipe paywall. | Subject to **DPC Ireland** lead-supervisory GDPR profiling rules (`MTCH Dublin`) and **EU DSA Art. 25 / Art. 27** recommender-transparency mandates. |
| **Snapchat** (`NYSE: SNAP` — `Snap Inc.` / `Snap B.V.`, Amsterdam / `Snap Group Ltd.`, London) | **2017–2018** post-IPO DAU pressure (`-71%` drawdown); **2021–2026 `~87.1%` drawdown** (`~\$83` → `~\$8–\$13`) after Apple iOS `14.5` ATT ad shock, driving **Snapchat+** (`12M+` payers) & paid **Streak Restore**. | Framed **Snapstreaks**, hourglass warnings, paid **Streak Restore** (2023), and **Snapchat+ Solar System** planet badges (`Mercury`..`Neptune`) as *"fun ways to celebrate your closest friendships."* (`Divergence: 0.93`) | **Camera-First Ephemeral Streak Inbox**: Manufactures dozens of daily loss-aversion streak obligations and `Quick Add` stranger links that dilute authentic offline friendships, monetizes streak-break panic, and ranks peer closeness into anxious planet tiers. | **Ephemeral Evidentiary Void**: Default post-view deletion & screenshot alerts undermine victim evidence in grooming, CSEA, sextortion & intimate-image abuse; designated **EU DSA VLOP**; **UK ICO Children's Code** & **US MDL 3047** design-defect scrutiny. |

---

## 4. Trauma Spectrum (`WHO ICD-11 6B41` Complex PTSD `DSO`), Generational Cohorts & Defensive De-Entrapment

Grounded bibliographically in `leabharlann/aigne/` (Pete Walker 2013 *4F survival loops*; James A. Chu 2011 *SAFER relational trauma stabilisation*; Read, Mosher & Bentall *social determinants*; Nicholas Carr *The Shallows*) and our British Isles safeguarding matrix:

1. **Affect Dysregulation (`ICD-11 6B41 DSO-1`)**:
   - Variable-ratio swipe troughs, infinite vertical proximity cascades, and 24-hour Snapstreak hourglass warnings exploit dopaminergic anticipation paired with cortisol rejection/loss spikes — triggering non-visual emotional flashbacks.
2. **Persistent Negative Self-Concept (`ICD-11 6B41 DSO-2`)**:
   - Hidden collaborative-desirability tiers (`Tinder`/`Hinge` Standouts) and explicit social-ranking badges (`Snapchat+` Solar System) induce users to misattribute **post-drawdown corporate RPP extraction** as personal unlovability or social demotion.
3. **Relational Disturbances (`ICD-11 6B41 DSO-3`) & Generational Baseline Asymmetry**:
   - **Millennials** experienced pre-2015 bounded proximity grids, open web search, and streak-free messaging, providing a historical memory anchor that exposes modern degradation; **Gen Z** onboarded during adolescent neurodevelopment directly into Streaks, Quick Add, and paywalled swipe queues with zero pre-captive baseline.
4. **UK, Republic of Ireland & EU Statutory + Technical De-Entrapment**:
   - **Republic of Ireland**: *OSMR Act 2022* (`Coimisiún na Meán` Online Safety Code), *Coco's Law* (2020), DPC Ireland GDPR oversight over `MTCH Dublin`, *Children First Act 2015*, and NCCA updated *SPHE* digital-coercion & algorithmic-persuasion literacy.
   - **United Kingdom & Northern Ireland**: *Online Safety Act 2023* (Ofcom Illegal Harms & Children's Safety Codes), UK ICO *Children's Code*, *DMCCA 2024* (banning subscription traps), *KCSIE* (England), and *Co-operating to Safeguard Children* / CCEA + *Protection from Stalking Act (NI) 2022* (Northern Ireland).
   - **European Union**: *DSA* Arts. 25 (dark patterns), 27 (recommender transparency), 28 (minors), 34–35 (VLOP mental-wellbeing & gender/sexual-violence risk mitigation), *GDPR* Arts. 9/15/20/22, and *EU Digital Fairness Act*.
   - **Client-Side & Habit Autonomy**: Isolate web-client usage inside Firefox + declarative classic `uBlock Origin` (mirroring `dlt_sources/instagram_adfree_collector.py`), disable OS badge/hourglass notifications, enforce a single 15-minute finite daily window (recreating historic bounded utility client-side), and migrate real human connections rapidly onto non-monetised E2EE channels (`Signal`).

---

## 5. Meta / Instagram Ad-Free UX Bridge & Zero-Egress GDPR Art. 15/20 Personal Takeout Self-Audit

### 5.1 Bridging `instagram_adfree_collector.py` into the Bi-Temporal Stock Graph (`NASDAQ: META`)
The bi-temporal graph also links **Meta Platforms, Inc. (`NASDAQ: META` / `Meta Platforms Ireland Ltd.`, Dublin)** (`stock:meta:2022_att_drawdown_and_reels_ad_load_escalation`, `-76.7%` 2022 drawdown following Apple's ATT ad-targeting shock) to Instagram's demotion of the chronological Following feed (`updoc:instagram:2022_recommendations_and_following_demotion`) and saturation with `"Suggested for You"` stranger Reels, dense sponsored slots, and EU `"Consent or Pay"` walls (`ux:instagram:suggested_reels_ad_saturation_and_friend_dilution`) — showing why open-source Playwright-Firefox + declarative `uBlock Origin` isolation (`?variant=following`) is a direct defensive countermeasure against post-drawdown feed extraction.

### 5.2 Zero-Egress Local GDPR Art. 15/20 Personal Takeout Auditor (`dlt_sources/gdpr_app_takeout_self_audit.py`)
Users who exercise **GDPR Art. 15 (access)** and **Art. 20 (JSON data portability)** with Tinder (`data.json`), Grindr (`grindr_gdpr_export.json`), or Snapchat (`json/friends.json`, `snap_history.json`) can audit their own algorithmic throttling locally with **zero PII retained** and **zero network egress**:

```bash
# Materialise synthetic reference self-audit summaries offline (or pass an unindexed local export_dir in Python)
USE_LOCAL_SCRAPES=true uv run python -m dlt_sources.common.cli run-pipeline --source gdpr_app_takeout_self_audit
```

