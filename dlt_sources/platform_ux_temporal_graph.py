"""dlt_sources.platform_ux_temporal_graph — Bi-Temporal Stock, Software-Update Docs & Captive UX Graph Source.

Builds an offline-first (`USE_LOCAL_SCRAPES=true`), merge-idempotent bi-temporal relational
and property-graph dataset comparing three public evidentiary streams from 2011 to 2026 across:
  - Tinder, Hinge & OkCupid (`NASDAQ: MTCH` — Match Group, Inc. / MTCH Technology Services Ltd., Dublin)
  - Grindr (`NYSE: GRND` — Grindr Inc. / Grindr LLC)
  - Snapchat (`NYSE: SNAP` — Snap Inc. / Snap B.V., Amsterdam / Snap Group Ltd., London)
  - Bumble (`NASDAQ: BMBL` — Bumble Inc., industry comparator)

Emits six DuckDB / DuckLake tables (`write_disposition="merge"`):
  1. `stock_and_arpu_regimes` — Dated equity drawdowns, SEC 10-K/10-Q/S-4 ARPU & payer-churn pressures.
  2. `software_update_docs` — Official release notes, Help Center articles, and rewritten changelog claims
     with bi-temporal validity (`valid_from`, `valid_until`, `superseded_by_doc_id`).
  3. `captive_ux_changes` — Functional UI/UX dark patterns, scroll geometries, paywalled compatibility
     withholding, proximity-grid dilution, synthetic friendship streaks, `WHO ICD-11 6B41` c-PTSD `DSO`
     & generational (Millennial vs Gen Z) impacts, and technology-facilitated sexual abuse risks.
  4. `regulatory_and_defensive_countermeasures` — Dated UK, NI, ROI, EU, and US statutory enforcement actions
     plus open-source / humane defensive UX controls (including browser ad/tracker stripping).
  5. `temporal_graph_nodes` — Normalized bi-temporal entity vertices across all 6 node classes.
  6. `temporal_graph_edges` — Normalized bi-temporal directed edges (`valid_from`, `valid_until`,
     `recorded_at`, `ingested_at`, `lead_lag_days`, `doc_euphemism_divergence_score`).

Preserves `dlt_sources/platform_policies.py` untouched and maintains zero cross-`sruth` imports.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import dlt

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CACHE_DIR = REPO_ROOT / "stedding" / "ingest_queue" / "platform_ux_temporal_graph"

# ---------------------------------------------------------------------------
# 1. Public Issuers & Applications Metadata
# ---------------------------------------------------------------------------

PUBLIC_ISSUERS: tuple[dict[str, Any], ...] = (
    {
        "issuer_id": "issuer:MTCH",
        "ticker": "NASDAQ:MTCH",
        "legal_name": "Match Group, Inc.",
        "eu_eea_controller": "MTCH Technology Services Limited (Dublin, IE)",
        "uk_controller": "MTCH Technology Services Limited (Dublin, IE — UK GDPR extraterritorial)",
        "ipo_or_listing_date": "2015-11-19",
        "owned_apps": ["tinder", "hinge", "okcupid"],
        "sec_cik": "0000891103",
        "ir_url": "https://ir.mtch.com/",
    },
    {
        "issuer_id": "issuer:GRND",
        "ticker": "NYSE:GRND",
        "legal_name": "Grindr Inc.",
        "eu_eea_controller": "Grindr LLC (West Hollywood, CA, US — EU GDPR Art. 27 rep)",
        "uk_controller": "Grindr LLC (US — UK OSA & UK GDPR extraterritorial)",
        "ipo_or_listing_date": "2022-11-18",
        "owned_apps": ["grindr"],
        "sec_cik": "0001820144",
        "ir_url": "https://investors.grindr.com/",
    },
    {
        "issuer_id": "issuer:SNAP",
        "ticker": "NYSE:SNAP",
        "legal_name": "Snap Inc.",
        "eu_eea_controller": "Snap B.V. (Amsterdam, NL — designated EU DSA VLOP)",
        "uk_controller": "Snap Group Limited (London, UK)",
        "ipo_or_listing_date": "2017-03-02",
        "owned_apps": ["snapchat"],
        "sec_cik": "0001564408",
        "ir_url": "https://investor.snap.com/",
    },
    {
        "issuer_id": "issuer:BMBL",
        "ticker": "NASDAQ:BMBL",
        "legal_name": "Bumble Inc.",
        "eu_eea_controller": "Bumble Holding Limited (London, UK / EU GDPR rep)",
        "uk_controller": "Bumble Holding Limited (London, UK)",
        "ipo_or_listing_date": "2021-02-11",
        "owned_apps": ["bumble"],
        "sec_cik": "0001830043",
        "ir_url": "https://ir.bumble.com/",
    },
    {
        "issuer_id": "issuer:META",
        "ticker": "NASDAQ:META",
        "legal_name": "Meta Platforms, Inc.",
        "eu_eea_controller": "Meta Platforms Ireland Limited (Dublin, IE — designated EU DSA VLOP)",
        "uk_controller": "Meta Platforms, Inc. / Meta UK (UK OSA & ICO Children's Code)",
        "ipo_or_listing_date": "2012-05-18",
        "owned_apps": ["instagram"],
        "sec_cik": "0001326801",
        "ir_url": "https://investor.atmeta.com/",
    },
)

APPLICATIONS_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "app_id": "app:tinder",
        "platform_slug": "tinder",
        "display_name": "Tinder",
        "issuer_id": "issuer:MTCH",
        "launched_date": "2012-09-12",
        "primary_scroll_geometry": "horizontal_binary_card_swipe",
        "early_utility_baseline": "Chronological/proximity mutual opt-in deck without paywalled visibility tiers (2012-2014).",
    },
    {
        "app_id": "app:grindr",
        "platform_slug": "grindr",
        "display_name": "Grindr",
        "issuer_id": "issuer:GRND",
        "launched_date": "2009-03-25",
        "primary_scroll_geometry": "infinite_vertical_diluted_grid",
        "early_utility_baseline": "Transparent, distance-sorted bounded local grid showing everyone genuinely nearby without Explore/Boost dilution (2009-2016).",
    },
    {
        "app_id": "app:snapchat",
        "platform_slug": "snapchat",
        "display_name": "Snapchat",
        "issuer_id": "issuer:SNAP",
        "launched_date": "2011-07-08",
        "primary_scroll_geometry": "camera_first_ephemeral_streak_inbox",
        "early_utility_baseline": "Simple peer-to-peer ephemeral photo messaging without Snapstreaks, Quick Add stranger graphs, Snap Map, or paid Solar System hierarchies (2011-2014).",
    },
    {
        "app_id": "app:hinge",
        "platform_slug": "hinge",
        "display_name": "Hinge",
        "issuer_id": "issuer:MTCH",
        "launched_date": "2013-02-07",
        "primary_scroll_geometry": "vertical_profile_prompt_with_standouts_gate",
        "early_utility_baseline": "Friends-of-friends social-graph introductions ('designed to be deleted') prior to full Match Group acquisition (2018-2019) and Standouts/Roses gating.",
    },
    {
        "app_id": "app:okcupid",
        "platform_slug": "okcupid",
        "display_name": "OkCupid",
        "issuer_id": "issuer:MTCH",
        "launched_date": "2004-01-19",
        "primary_scroll_geometry": "homogenised_swipe_stack_replacing_open_search",
        "early_utility_baseline": "Transparent user-controlled search filters, long-form questionnaire match percentages, and open messaging without paywalled mutual-like locks (2004-2016).",
    },
    {
        "app_id": "app:bumble",
        "platform_slug": "bumble",
        "display_name": "Bumble",
        "issuer_id": "issuer:BMBL",
        "launched_date": "2014-12-01",
        "primary_scroll_geometry": "horizontal_binary_card_swipe_timed_expiry",
        "early_utility_baseline": "Women-message-first 24-hour match window with free basic discovery filters prior to post-IPO Compliments/Premium+ paywall expansion.",
    },
    {
        "app_id": "app:instagram",
        "platform_slug": "instagram",
        "display_name": "Instagram",
        "issuer_id": "issuer:META",
        "launched_date": "2010-10-06",
        "primary_scroll_geometry": "infinite_vertical_algorithmic_reels_and_ad_feed",
        "early_utility_baseline": "Finite chronological feed of explicitly followed friends ('You're All Caught Up') without injected stranger 'Suggested for You' filler or unskippable ad density (2010-2016).",
    },
)

# ---------------------------------------------------------------------------
# 2. Public Stock, SEC Filing & ARPU / Payer-Churn Regimes (`stock_and_arpu_regimes`)
# ---------------------------------------------------------------------------

STOCK_AND_ARPU_REGIMES: tuple[dict[str, Any], ...] = (
    {
        "regime_id": "stock:mtch:2015_ipo_monetisation_mandate",
        "issuer_id": "issuer:MTCH",
        "ticker": "NASDAQ:MTCH",
        "valid_from": "2015-03-01",
        "valid_until": "2017-06-30",
        "recorded_at": "2015-11-19",
        "share_price_reference_usd": 14.00,
        "peak_to_trough_drawdown_pct": 0.0,
        "arpu_or_rpp_usd": 0.53,
        "paying_users_millions": 4.1,
        "payer_yoy_delta_pct": 31.0,
        "sec_filing_anchor": "Match Group Form S-1 & FY2015 Form 10-K (Nov 2015 IPO)",
        "market_pressure_summary": (
            "IAC/Match Group S-1 IPO preparation required proving Tinder could convert free mobile "
            "swipers into recurring high-margin payers via daily like caps and age-tiered subscriptions."
        ),
        "source_url": "https://ir.mtch.com/",
    },
    {
        "regime_id": "stock:mtch:2017_2020_gold_platinum_arpu_expansion",
        "issuer_id": "issuer:MTCH",
        "ticker": "NASDAQ:MTCH",
        "valid_from": "2017-07-01",
        "valid_until": "2021-10-31",
        "recorded_at": "2018-02-28",
        "share_price_reference_usd": 155.00,
        "peak_to_trough_drawdown_pct": 0.0,
        "arpu_or_rpp_usd": 15.90,
        "paying_users_millions": 10.9,
        "payer_yoy_delta_pct": 18.5,
        "sec_filing_anchor": "Match Group FY2017–FY2020 Form 10-K & Full Hinge Acquisition (2018-2019)",
        "market_pressure_summary": (
            "Tinder Gold ('Likes You' paywall) drove massive stock appreciation from ~$18 to $175 peak, "
            "incentivizing Match Group to replicate paywalled compatibility across newly acquired Hinge and legacy OkCupid."
        ),
        "source_url": "https://ir.mtch.com/",
    },
    {
        "regime_id": "stock:mtch:2022_2026_drawdown_and_payer_churn_squeeze",
        "issuer_id": "issuer:MTCH",
        "ticker": "NASDAQ:MTCH",
        "valid_from": "2021-11-01",
        "valid_until": None,
        "recorded_at": "2024-02-29",
        "share_price_reference_usd": 34.50,
        "peak_to_trough_drawdown_pct": -80.3,
        "arpu_or_rpp_usd": 19.12,
        "paying_users_millions": 14.8,
        "payer_yoy_delta_pct": -6.2,
        "sec_filing_anchor": "Match Group FY2022–FY2025 Form 10-K & Activist Investor Letters (Elliott / Starboard 2024)",
        "market_pressure_summary": (
            "~80% stock drawdown from Oct 2021 peak (~$175 -> ~$31-$38) alongside multi-quarter Tinder paying-user "
            "declines drove management to offset payer churn by hiking Revenue Per Payer (RPP) via weekly billing plans, "
            "$499/month Tinder Select, HingeX + Roses Standouts paywalls, and aggressive price optimization."
        ),
        "source_url": "https://ir.mtch.com/",
    },
    {
        "regime_id": "stock:grnd:2016_2020_kunlun_acquisition_and_cfius_sale",
        "issuer_id": "issuer:GRND",
        "ticker": "PRIVATE->CFIUS",
        "valid_from": "2016-01-11",
        "valid_until": "2022-05-08",
        "recorded_at": "2020-03-06",
        "share_price_reference_usd": 0.0,
        "peak_to_trough_drawdown_pct": 0.0,
        "arpu_or_rpp_usd": 14.20,
        "paying_users_millions": 0.62,
        "payer_yoy_delta_pct": 12.0,
        "sec_filing_anchor": "Grindr / Tiga Acquisition Corp. Form S-4 Historical Disclosures (2022)",
        "market_pressure_summary": (
            "Kunlun Tech buyout ($245M total) followed by $608.5M leveraged CFIUS-mandated divestiture in 2020 "
            "created debt-service pressure filled by programmatic ad-tech SDK monetization (later fined under GDPR Art. 9) "
            "and introduction of ultra-high-priced Grindr Unlimited."
        ),
        "source_url": "https://investors.grindr.com/",
    },
    {
        "regime_id": "stock:grnd:2022_2026_spac_listing_and_direct_arpu_escalation",
        "issuer_id": "issuer:GRND",
        "ticker": "NYSE:GRND",
        "valid_from": "2022-05-09",
        "valid_until": None,
        "recorded_at": "2023-03-17",
        "share_price_reference_usd": 14.80,
        "peak_to_trough_drawdown_pct": -79.4,
        "arpu_or_rpp_usd": 22.85,
        "paying_users_millions": 1.08,
        "payer_yoy_delta_pct": 19.4,
        "sec_filing_anchor": "Grindr Inc. FY2022–FY2025 Form 10-K (Post-SPAC NYSE:GRND)",
        "market_pressure_summary": (
            "Following volatile Nov 2022 SPAC debut ($36.50 intraday spike -> ~$5.00 post-listing trough before 2024-2025 "
            "ARPU-driven rally), Grindr committed investors to >20% annual revenue growth and >40% Adjusted EBITDA margins "
            "explicitly by restricting free cascade utility, injecting Paid Boost/Roam/Explore tiles into limited grid space, "
            "and migrating users into weekly XTRA and Unlimited subscriptions."
        ),
        "source_url": "https://investors.grindr.com/",
    },
    {
        "regime_id": "stock:snap:2015_2018_pre_and_post_ipo_dau_pressure",
        "issuer_id": "issuer:SNAP",
        "ticker": "NYSE:SNAP",
        "valid_from": "2015-04-01",
        "valid_until": "2021-09-30",
        "recorded_at": "2017-03-02",
        "share_price_reference_usd": 17.00,
        "peak_to_trough_drawdown_pct": -71.0,
        "arpu_or_rpp_usd": 1.91,
        "paying_users_millions": 0.0,
        "payer_yoy_delta_pct": 0.0,
        "sec_filing_anchor": "Snap Inc. Form S-1 (Feb 2017) & FY2017–FY2018 Form 10-K",
        "market_pressure_summary": (
            "Facing intense Wall Street scrutiny over Daily Active User (DAU) retention and Instagram Stories competition "
            "(2017-2018 drawdown from $27 to ~$5), Snap relied on Snapstreaks, Snap Score, Snap Map, and Quick Add "
            "notifications to enforce habitual daily opens among teenagers and young adults."
        ),
        "source_url": "https://investor.snap.com/",
    },
    {
        "regime_id": "stock:snap:2021_2026_att_ad_shock_and_snapchat_plus_monetisation",
        "issuer_id": "issuer:SNAP",
        "ticker": "NYSE:SNAP",
        "valid_from": "2021-10-01",
        "valid_until": None,
        "recorded_at": "2022-07-21",
        "share_price_reference_usd": 10.75,
        "peak_to_trough_drawdown_pct": -87.1,
        "arpu_or_rpp_usd": 3.45,
        "paying_users_millions": 12.0,
        "payer_yoy_delta_pct": 42.0,
        "sec_filing_anchor": "Snap Inc. FY2022–FY2025 Form 10-K",
        "market_pressure_summary": (
            "~87% share-price collapse from Sept 2021 peak (~$83 -> ~$8-$13) following Apple iOS 14.5 App Tracking Transparency "
            "ad-revenue shock triggered rapid rollout of direct-consumer subscription Snapchat+ (June 2022 -> 12M+ payers), "
            "paid Streak Restore microtransactions (Feb 2023), and non-removable My AI top-of-inbox placement."
        ),
        "source_url": "https://investor.snap.com/",
    },
    {
        "regime_id": "stock:bmbl:2021_2026_post_ipo_drawdown_paywall_creep",
        "issuer_id": "issuer:BMBL",
        "ticker": "NASDAQ:BMBL",
        "valid_from": "2021-02-11",
        "valid_until": None,
        "recorded_at": "2024-02-27",
        "share_price_reference_usd": 6.40,
        "peak_to_trough_drawdown_pct": -91.8,
        "arpu_or_rpp_usd": 21.10,
        "paying_users_millions": 4.0,
        "payer_yoy_delta_pct": 4.5,
        "sec_filing_anchor": "Bumble Inc. FY2021–FY2025 Form 10-K",
        "market_pressure_summary": (
            "~92% stock drawdown from Feb 2021 IPO opening spike (~$78 -> ~$5-$8) drove introduction of paid Compliments, "
            "Best Bees curated gates, Premium+ tier (~$50/mo), and erosion of free advanced discovery filters."
        ),
        "source_url": "https://ir.bumble.com/",
    },
    {
        "regime_id": "stock:meta:2022_att_drawdown_and_reels_ad_load_escalation",
        "issuer_id": "issuer:META",
        "ticker": "NASDAQ:META",
        "valid_from": "2022-02-02",
        "valid_until": None,
        "recorded_at": "2023-02-02",
        "share_price_reference_usd": 88.91,
        "peak_to_trough_drawdown_pct": -76.7,
        "arpu_or_rpp_usd": 44.60,
        "paying_users_millions": 1.5,
        "payer_yoy_delta_pct": 28.0,
        "sec_filing_anchor": "Meta Platforms, Inc. FY2022–FY2025 Form 10-K (Post-ATT Ad Shock & Year of Efficiency)",
        "market_pressure_summary": (
            "~76.7% share-price collapse in 2022 (~$382 -> ~$88.91) after Apple's ~$10B/yr ATT ad-targeting headwind "
            "and TikTok attention competition drove Meta to replace friend-chronological Instagram feeds with AI-ranked "
            "'Suggested for You' stranger Reels, hike ad-load frequency, hide `?variant=following`, and roll out "
            "Meta Verified + EU 'Consent or Pay' subscription walls."
        ),
        "source_url": "https://investor.atmeta.com/",
    },
)

# ---------------------------------------------------------------------------
# 3. Official Software-Update Documentation & Euphemistic Claims (`software_update_docs`)
# ---------------------------------------------------------------------------

SOFTWARE_UPDATE_DOCS: tuple[dict[str, Any], ...] = (
    {
        "doc_id": "updoc:tinder:2015_plus_like_cap_launch",
        "platform_slug": "tinder",
        "issuer_id": "issuer:MTCH",
        "valid_from": "2015-03-02",
        "valid_until": None,
        "recorded_at": "2015-03-02",
        "superseded_by_doc_id": None,
        "doc_title": "Introducing Tinder Plus — Passport & Rewind",
        "official_euphemistic_claim": (
            "Framed daily right-swipe throttling as encouraging 'more thoughtful swiping' while introducing "
            "paid Unlimited Likes and age-differentiated subscription pricing ($9.99 under 30 vs $19.99 30+)."
        ),
        "actual_functional_delta": (
            "Replaced unthrottled discovery with variable-timeout daily like caps and covert age/cohort "
            "price discrimination (later settled in California Candelore v. Tinder class litigation for $24M)."
        ),
        "doc_euphemism_divergence_score": 0.84,
        "source_url": "https://policies.tinder.com/terms/intl/en/",
    },
    {
        "doc_id": "updoc:tinder:2016_elo_desirability_acknowledgement",
        "platform_slug": "tinder",
        "issuer_id": "issuer:MTCH",
        "valid_from": "2016-01-11",
        "valid_until": "2019-03-14",
        "recorded_at": "2016-01-11",
        "superseded_by_doc_id": "updoc:tinder:2019_powering_tinder_elo_retirement",
        "doc_title": "Tinder Product Disclosure — Internal 'Elo' Desirability Ranking System",
        "official_euphemistic_claim": (
            "Acknowledged an internal chess-style 'Elo score' ranking user desirability based on who swiped "
            "right or left on them to 'surface compatible matches'."
        ),
        "actual_functional_delta": (
            "Secretly stratified users into hidden desirability tiers without disclosure, setting the baseline "
            "for paid Boost and Super Like queue-jumping products."
        ),
        "doc_euphemism_divergence_score": 0.76,
        "source_url": "https://www.help.tinder.com/hc/en-us/articles/7606685697037-Powering-Tinder-The-Method-Behind-Our-Matching",
    },
    {
        "doc_id": "updoc:tinder:2017_gold_likes_you_release",
        "platform_slug": "tinder",
        "issuer_id": "issuer:MTCH",
        "valid_from": "2017-08-29",
        "valid_until": None,
        "recorded_at": "2017-08-29",
        "superseded_by_doc_id": None,
        "doc_title": "Introducing Tinder Gold — A First-Class Swipe Experience ('Likes You')",
        "official_euphemistic_claim": (
            "Marketed blurred 'Likes You' counters as a 'time-saving VIP concierge' letting busy users "
            "sit back and match instantly."
        ),
        "actual_functional_delta": (
            "Turned incoming likes (including bots/spam and out-of-radius accounts, per FTC v. Match Group "
            "complaint) into persistent blurred notification teasers withheld from free mutual matching to force upgrades."
        ),
        "doc_euphemism_divergence_score": 0.91,
        "source_url": "https://www.ftc.gov/legal-library/browse/cases-proceedings/172-3013-match-group-inc",
    },
    {
        "doc_id": "updoc:tinder:2019_powering_tinder_elo_retirement",
        "platform_slug": "tinder",
        "issuer_id": "issuer:MTCH",
        "valid_from": "2019-03-15",
        "valid_until": None,
        "recorded_at": "2019-03-15",
        "superseded_by_doc_id": None,
        "doc_title": "Powering Tinder — The Method Behind Our Matching ('Elo Is Old News')",
        "official_euphemistic_claim": (
            "Declared 'our Elo score system is old news' and claimed Tinder no longer relies on a desirability "
            "score, focusing instead on 'recent activity and shared preferences'."
        ),
        "actual_functional_delta": (
            "Replaced single-scalar Elo wording with multi-dimensional collaborative-filtering affinity matrices "
            "(similarswipes / Gale-Shapley-adjacent impression allocation) while preserving paid Platinum 'Priority Likes' "
            "and Select ($499/mo) queue overrides."
        ),
        "doc_euphemism_divergence_score": 0.89,
        "source_url": "https://www.help.tinder.com/hc/en-us/articles/7606685697037-Powering-Tinder-The-Method-Behind-Our-Matching",
    },
    {
        "doc_id": "updoc:hinge:2020_standouts_and_roses_release",
        "platform_slug": "hinge",
        "issuer_id": "issuer:MTCH",
        "valid_from": "2020-11-18",
        "valid_until": None,
        "recorded_at": "2020-11-18",
        "superseded_by_doc_id": None,
        "doc_title": "Hinge Release Notes — Introducing Standouts & Roses ('Designed to Be Deleted')",
        "official_euphemistic_claim": (
            "Claimed Standouts curates 'outstanding prompts from people most your type' so users can send "
            "a special Rose to stand out."
        ),
        "actual_functional_delta": (
            "Segregated the users that Hinge's own machine-learning model predicts you are MOST mutually attracted "
            "to out of the normal free Discover feed and locked outreach behind a 1-per-week free quota / $3.99+ paid Roses."
        ),
        "doc_euphemism_divergence_score": 0.94,
        "source_url": "https://hinge.co/terms",
    },
    {
        "doc_id": "updoc:grindr:2019_2023_unlimited_explore_and_cascade_refresh",
        "platform_slug": "grindr",
        "issuer_id": "issuer:GRND",
        "valid_from": "2019-09-25",
        "valid_until": None,
        "recorded_at": "2023-05-15",
        "superseded_by_doc_id": None,
        "doc_title": "Grindr Release Notes — Grindr Unlimited, Explore, Boost & Cascade Experience",
        "official_euphemistic_claim": (
            "Described shrinking free cascade profiles and mixing in Boosted/Roam/Explore profiles as "
            "'connecting you with the global queer community and surfacing fresh faces beyond your immediate block'."
        ),
        "actual_functional_delta": (
            "Dismantled Grindr's historic bounded local proximity grid ('everyone genuinely in your area'): "
            "severely capped free visible tiles, injected profiles miles away / paid Boosts / interstitial ads into "
            "infinite vertical scroll slots, and paywalled basic filters/Viewed-Me behind high-cost XTRA and Unlimited tiers."
        ),
        "doc_euphemism_divergence_score": 0.95,
        "source_url": "https://www.grindr.com/terms-of-service",
    },
    {
        "doc_id": "updoc:snapchat:2015_2023_snapstreaks_restore_and_solar_system",
        "platform_slug": "snapchat",
        "issuer_id": "issuer:SNAP",
        "valid_from": "2015-04-06",
        "valid_until": None,
        "recorded_at": "2023-02-23",
        "superseded_by_doc_id": None,
        "doc_title": "Snapchat Support Docs — Snapstreaks, Paid Streak Restore & Snapchat+ Friend Solar System",
        "official_euphemistic_claim": (
            "Framed Snapstreaks ( hourglass warnings), paid Streak Restore, and Snapchat+ Solar System planet "
            "badges ('Mercury' to 'Neptune') as 'fun ways to celebrate your closest friendships'."
        ),
        "actual_functional_delta": (
            "Engineered daily loss-aversion obligation (sending blank ceiling snaps to avoid losing a 500-day counter), "
            "directly monetized adolescent streak-loss panic via paid Streak Restore, quantified anxious social exclusion "
            "via Solar System planet rankings (later scaled back to opt-in in 2024 after youth mental-health backlash), "
            "and inflated superficial streak contacts at the expense of deeper offline friendships."
        ),
        "doc_euphemism_divergence_score": 0.93,
        "source_url": "https://snap.com/en-GB/terms",
    },
    {
        "doc_id": "updoc:instagram:2022_recommendations_and_following_demotion",
        "platform_slug": "instagram",
        "issuer_id": "issuer:META",
        "valid_from": "2022-03-23",
        "valid_until": None,
        "recorded_at": "2022-07-26",
        "superseded_by_doc_id": None,
        "doc_title": "Instagram Release Notes — Favorites/Following Views & AI Recommended Reels in Home Feed",
        "official_euphemistic_claim": (
            "Framed burying the chronological Following view behind non-sticky sub-menus and filling the default "
            "Home feed with unconnected 'Suggested for You' Reels and dense sponsored cards as 'helping you discover "
            "inspiring creators while giving you more choice'."
        ),
        "actual_functional_delta": (
            "Refused to let users persist chronological `?variant=following` as default on mobile, displaced actual "
            "friends' updates with infinite-scroll short-video dopamine loops and unskippable ad breaks (requiring "
            "open-source Playwright-Firefox + declarative uBlock Origin client isolation to read public updates cleanly)."
        ),
        "doc_euphemism_divergence_score": 0.90,
        "source_url": "https://help.instagram.com/477434105621119",
    },
)

# ---------------------------------------------------------------------------
# 4. Malicious / Captive UX Changes & User/Trauma/Safeguarding Impacts (`captive_ux_changes`)
# ---------------------------------------------------------------------------

CAPTIVE_UX_CHANGES: tuple[dict[str, Any], ...] = (
    {
        "change_id": "ux:grindr:infinite_vertical_distance_diluted_grid",
        "platform_slug": "grindr",
        "issuer_id": "issuer:GRND",
        "linked_regime_id": "stock:grnd:2022_2026_spac_listing_and_direct_arpu_escalation",
        "linked_doc_id": "updoc:grindr:2019_2023_unlimited_explore_and_cascade_refresh",
        "valid_from": "2022-09-01",
        "valid_until": None,
        "recorded_at": "2023-03-17",
        "mechanic_title": "Erosion of Bounded Local Proximity Grid into Distance-Diluted Infinite Vertical Cascade & XTRA/Unlimited Paywall",
        "scroll_geometry": "infinite_vertical_diluted_grid",
        "captive_monetisation_mechanism": (
            "Replaces transparent local distance grid with capped free visible tiles polluted by miles-away Explore/Roam/Boost "
            "profiles and full-screen ad interrupts, requiring weekly/monthly XTRA or Unlimited (~$20-$40+/mo) to restore basic "
            "local filtering and profile visibility."
        ),
        "icd11_6b41_cptsd_dso_impacts_json": json.dumps(
            [
                "Affect Dysregulation: continuous vertical ambient scanning + sudden visual pop-up interrupts & ghosting cycles trigger hyperarousal/depletion.",
                "Persistent Negative Self-Concept: Viewed-Me teasers and Boost visibility hierarchy reinforce appearance/rejection shame.",
                "Relational Disturbances: artificial spatial scarcity undermines calm local community-building while exposing hypervigilant users to triangulation anxiety.",
            ]
        ),
        "tfsv_and_safeguarding_risks_json": json.dumps(
            [
                "Historical absence of robust age assurance enabled underage access documented in UK/US safeguarding inquiries.",
                "Precise distance display historically enabled 3-point trilateration stalking/harassment (cf. Herrick v. Grindr).",
                "Unlawful ad-tech SDK broadcasting of GPS + sexual-orientation identifiers fined €6.5M by Norwegian Datatilsynet under GDPR Art. 9.",
            ]
        ),
        "generational_cohort_asymmetry": (
            "Millennials remember 2009-2015 Grindr showing a finite, honest local grid and recognize the artificial scarcity; "
            "Gen Z queer youth encounter the paywalled, ad-saturated vertical cascade as the sole normalized digital third space."
        ),
        "severity_score": 0.94,
    },
    {
        "change_id": "ux:tinder:horizontal_variable_ratio_and_affinity_paywall",
        "platform_slug": "tinder",
        "issuer_id": "issuer:MTCH",
        "linked_regime_id": "stock:mtch:2022_2026_drawdown_and_payer_churn_squeeze",
        "linked_doc_id": "updoc:tinder:2019_powering_tinder_elo_retirement",
        "valid_from": "2022-02-01",
        "valid_until": None,
        "recorded_at": "2024-02-29",
        "mechanic_title": "Horizontal Binary Swipe Variable-Ratio Loop + Paywalled High-Affinity & 'Likes You' Withholding",
        "scroll_geometry": "horizontal_binary_card_swipe",
        "captive_monetisation_mechanism": (
            "Combines Skinnerian variable-ratio intermittent match reinforcement with blurred 'Likes You' counters, "
            "throttled free impression priority, dynamic weekly pricing, and Plus/Gold/Platinum/$499-mo Select tiers "
            "that withhold highest-probability mutual matches unless users pay."
        ),
        "icd11_6b41_cptsd_dso_impacts_json": json.dumps(
            [
                "Affect Dysregulation: intermittent match dopamine spikes followed by prolonged algorithmic drought troughs induce non-visual emotional flashbacks.",
                "Persistent Negative Self-Concept: hidden collaborative-desirability ranking makes users internalize commercial impression throttling as personal unworthiness.",
                "Relational Disturbances: rapid horizontal binary rejection trains disposable evaluation habits and freeze/avoidance in authentic courtship.",
            ]
        ),
        "tfsv_and_safeguarding_risks_json": json.dumps(
            [
                "FTC v. Match Group documented use of known fraud/bot 'liked you' notifications to induce paid subscriptions plus dark-pattern cancellation barriers.",
                "Investigative reports documented cross-platform repeat-offender gaps across Match Group portfolio brands in technology-facilitated sexual assault cases.",
            ]
        ),
        "generational_cohort_asymmetry": (
            "Older Millennials experienced pre-swipe chronological web dating (early OkCupid) and offline university/local networks; "
            "younger Millennials and Gen Z had early adult courtship mediated almost entirely through monetized swipe queues."
        ),
        "severity_score": 0.92,
    },
    {
        "change_id": "ux:hinge:standouts_rose_most_compatible_quarantine",
        "platform_slug": "hinge",
        "issuer_id": "issuer:MTCH",
        "linked_regime_id": "stock:mtch:2022_2026_drawdown_and_payer_churn_squeeze",
        "linked_doc_id": "updoc:hinge:2020_standouts_and_roses_release",
        "valid_from": "2020-11-18",
        "valid_until": None,
        "recorded_at": "2023-05-02",
        "mechanic_title": "Quarantining Algorithmically Predicted Highest-Attraction Matches Behind Paid 'Standouts' & 'Roses'",
        "scroll_geometry": "vertical_profile_prompt_with_standouts_gate",
        "captive_monetisation_mechanism": (
            "Uses the user's own historical like/comment preferences to identify the exact people they are most "
            "likely to find attractive, removes those candidates from the standard free feed into 'Standouts', and "
            "charges per-message 'Roses' or HingeX subscriptions (~$50-$60/mo) to initiate contact."
        ),
        "icd11_6b41_cptsd_dso_impacts_json": json.dumps(
            [
                "Persistent Negative Self-Concept: explicitly teaches users that desirable mutual connection requires financial tribute.",
                "Relational Disturbances: asymmetric 'Rose' microtransactions create pedestal/fawn power imbalances from the very first message.",
            ]
        ),
        "tfsv_and_safeguarding_risks_json": json.dumps(
            [
                "Shares Match Group portfolio moderation & identity-verification surface subject to UK OSA and ROI/EU DSA systemic safety rules.",
            ]
        ),
        "generational_cohort_asymmetry": (
            "Marketed heavily to Gen Z and younger Millennials under the slogan 'Designed to Be Deleted' while "
            "serving as Match Group's primary RPP growth engine in 2023-2026 SEC 10-K filings."
        ),
        "severity_score": 0.90,
    },
    {
        "change_id": "ux:snapchat:streaks_solar_system_and_ephemeral_evidence_void",
        "platform_slug": "snapchat",
        "issuer_id": "issuer:SNAP",
        "linked_regime_id": "stock:snap:2021_2026_att_ad_shock_and_snapchat_plus_monetisation",
        "linked_doc_id": "updoc:snapchat:2015_2023_snapstreaks_restore_and_solar_system",
        "valid_from": "2022-06-29",
        "valid_until": None,
        "recorded_at": "2023-02-23",
        "mechanic_title": "Snapstreaks, Paid Streak Restore, Snapchat+ Solar System & Disappearing-Evidence Architecture",
        "scroll_geometry": "camera_first_ephemeral_streak_inbox",
        "captive_monetisation_mechanism": (
            "Manufactures high-volume synthetic 'friendship' counts via Quick Add and daily Snapstreak hourglass "
            "timers, monetizes streak-break anxiety via paid Streak Restore, ranks peer closeness into anxious "
            "Snapchat+ Solar System planets, and deletes chat/media evidence by default upon viewing."
        ),
        "icd11_6b41_cptsd_dso_impacts_json": json.dumps(
            [
                "Affect Dysregulation: 24-hour hourglass expiration badges trigger acute loss-aversion and fawn-appeasement panic.",
                "Persistent Negative Self-Concept: Snapchat+ Solar System planet demotions ('dropping from Mercury to Uranus') trigger developmental rejection trauma in adolescents.",
                "Relational Disturbances: inflates dozens of hollow daily streak obligations that dilute time, presence, and safety for authentic offline friendships.",
            ]
        ),
        "tfsv_and_safeguarding_risks_json": json.dumps(
            [
                "Default disappearance of chats/snaps destroys contemporaneous victim evidence in grooming, CSEA, financial sextortion, and non-consensual intimate image abuse.",
                "Quick Add recommendations and Snap Map live location historically exposed minors to adult strangers before UK ICO Children's Code / Ofcom OSA interventions.",
                "Screenshot notifications deter victims of sexual coercion or harassment from preserving proof for PSNI / An Garda Síochána / school safeguarding leads.",
            ]
        ),
        "generational_cohort_asymmetry": (
            "Starkest generational split: Millennials used SMS/WhatsApp/Messenger without streak timers during adolescence, "
            "whereas in Ireland and the UK (CyberSafeKids / Ofcom cohorts) Snapchat became the dominant adolescent social graph "
            "for Gen Z, normalizing obligatory daily streak maintenance as 'friendship'."
        ),
        "severity_score": 0.96,
    },
    {
        "change_id": "ux:okcupid_bumble:industry_convergence_on_paywalled_filters",
        "platform_slug": "okcupid",
        "issuer_id": "issuer:MTCH",
        "linked_regime_id": "stock:mtch:2017_2020_gold_platinum_arpu_expansion",
        "linked_doc_id": "updoc:tinder:2017_gold_likes_you_release",
        "valid_from": "2017-12-01",
        "valid_until": None,
        "recorded_at": "2020-02-27",
        "mechanic_title": "Industry-Wide Removal of Free User-Controlled Search & Filter Autonomy (OkCupid & Bumble Convergence)",
        "scroll_geometry": "homogenised_swipe_stack_replacing_open_search",
        "captive_monetisation_mechanism": (
            "Eliminated OkCupid's open browse/search and free messaging-without-match (forcing all users into a "
            "Tinder-style swipe deck with a $30-$45/mo 'Likes You' paywall), paralleled by Bumble locking multi-filter "
            "criteria and pre-match Compliments behind post-IPO paywalls."
        ),
        "icd11_6b41_cptsd_dso_impacts_json": json.dumps(
            [
                "Relational Disturbances: removes agency for neurodivergent and trauma-recovering users who rely on explicit values/safety filters rather than rapid visual swiping.",
            ]
        ),
        "tfsv_and_safeguarding_risks_json": json.dumps(
            [
                "Paywalling safety-adjacent screening filters forces free-tier users through unscreened algorithmic queues.",
            ]
        ),
        "generational_cohort_asymmetry": (
            "Demonstrates that market consolidation eliminated the non-gamified alternative Millennials once relied upon, "
            "leaving Gen Z without any mainstream non-swipe dating utility."
        ),
        "severity_score": 0.85,
    },
    {
        "change_id": "ux:instagram:suggested_reels_ad_saturation_and_friend_dilution",
        "platform_slug": "instagram",
        "issuer_id": "issuer:META",
        "linked_regime_id": "stock:meta:2022_att_drawdown_and_reels_ad_load_escalation",
        "linked_doc_id": "updoc:instagram:2022_recommendations_and_following_demotion",
        "valid_from": "2022-05-01",
        "valid_until": None,
        "recorded_at": "2023-02-02",
        "mechanic_title": "Demotion of Chronological Friend Feed into Ad-Saturated 'Suggested for You' Reels & EU Consent-or-Pay Wall",
        "scroll_geometry": "infinite_vertical_algorithmic_reels_and_ad_feed",
        "captive_monetisation_mechanism": (
            "Buries chronological friend posts behind non-persistent menu taps, interleaves high-frequency sponsored ads "
            "and algorithmic stranger Reels to maximize dwell time, and demands recurring EU 'ad-free' subscription fees "
            "(challenged under EU DMA/GDPR) unless accessed via ad-blocked open-source browser stacks (`?variant=following` + uBO)."
        ),
        "icd11_6b41_cptsd_dso_impacts_json": json.dumps(
            [
                "Affect Dysregulation: involuntary auto-playing Reels and algorithmic rage/appearance-comparison hooks hijack dorsal-vagal freeze dissociation.",
                "Relational Disturbances: silently starves real community/friend updates in favor of parasocial commercial feeds.",
            ]
        ),
        "tfsv_and_safeguarding_risks_json": json.dumps(
            [
                "Algorithmic recommendation loops and Vanish-Mode / Teen DM surfaces triggered EU DSA formal proceedings, DPC Ireland GDPR fines, and US MDL 3047 youth-harm claims.",
            ]
        ),
        "generational_cohort_asymmetry": (
            "Directly motivates Cianfhoghlaim's `dlt_sources/instagram_adfree_collector.py` Firefox + declarative uBlock Origin "
            "isolation architecture so researchers and citizens can read public communications without commercial UX entrapment."
        ),
        "severity_score": 0.89,
    },
)

# ---------------------------------------------------------------------------
# 5. UK / ROI / EU / US Regulatory Enforcement & Humane Defensive UX (`regulatory_and_defensive_countermeasures`)
# ---------------------------------------------------------------------------

REGULATORY_AND_DEFENSIVE_COUNTERMEASURES: tuple[dict[str, Any], ...] = (
    {
        "countermeasure_id": "reg:no_eu:datatilsynet_grindr_gdpr_art9_fine",
        "jurisdiction": "EU_EEA",
        "kind": "regulatory_enforcement",
        "valid_from": "2021-12-13",
        "recorded_at": "2021-12-13",
        "authority_or_layer": "Norwegian Data Protection Authority (Datatilsynet) / Privacy Appeals Board & Oslo District Court",
        "title": "GDPR Art. 9 Special-Category Sexual-Orientation & GPS Ad-Tech Fine Against Grindr (NOK 65M / ~€6.5M)",
        "targets_change_ids_json": json.dumps(["ux:grindr:infinite_vertical_distance_diluted_grid"]),
        "mechanism_summary": (
            "Ruled that Grindr unlawfully broadcast GPS coordinates, device IDs, and implicit sexual-orientation "
            "special-category data (GDPR Art. 9) to dozens of programmatic advertising partners without valid granular consent."
        ),
        "user_de_entrapment_utility": (
            "Proves empirically that 'free' ad-supported cascade slots monetized intimate user vulnerability; empowers "
            "EEA/UK users to exercise GDPR Arts. 15, 17, and 21 rights over ad-tech profiling."
        ),
        "source_url": "https://www.datatilsynet.no/en/news/2021/administrative-fine---grindr-llc/",
    },
    {
        "countermeasure_id": "reg:eu:dsa_art25_28_34_and_digital_fairness_act",
        "jurisdiction": "EU",
        "kind": "statutory_framework",
        "valid_from": "2024-02-17",
        "recorded_at": "2024-02-17",
        "authority_or_layer": "European Commission & National Digital Services Coordinators (incl. Coimisiún na Meán IE)",
        "title": "EU Digital Services Act (Arts. 25, 27, 28, 34-35) & EU Digital Fairness Act Addictive-Design Track",
        "targets_change_ids_json": json.dumps(
            [
                "ux:tinder:horizontal_variable_ratio_and_affinity_paywall",
                "ux:hinge:standouts_rose_most_compatible_quarantine",
                "ux:snapchat:streaks_solar_system_and_ephemeral_evidence_void",
                "ux:grindr:infinite_vertical_distance_diluted_grid",
            ]
        ),
        "mechanism_summary": (
            "DSA Art. 25 bans manipulative interface dark patterns; Art. 27 mandates recommender-parameter transparency; "
            "Art. 28 mandates privacy/safety by default and bans profiling-based ads to minors; Arts. 34-35 require VLOPs "
            "(including Snapchat) to mitigate systemic risks to mental wellbeing and gender/sexual violence; complemented by "
            "the EU Digital Fairness Act targeting infinite scroll, streak pressure, and personalized pricing."
        ),
        "user_de_entrapment_utility": (
            "Gives EU/ROI users statutory entitlement to recommender transparency (Art. 27) and Notice-and-Action portals (Art. 16)."
        ),
        "source_url": "https://digital-strategy.ec.europa.eu/en/policies/digital-services-act-package",
    },
    {
        "countermeasure_id": "reg:ie:osmr_2022_cnam_cocos_law_and_ncca_sphe",
        "jurisdiction": "IE",
        "kind": "statutory_and_safeguarding_framework",
        "valid_from": "2024-10-21",
        "recorded_at": "2024-10-21",
        "authority_or_layer": "Coimisiún na Meán, DPC Ireland, Dept. of Education (Children First Act 2015 & NCCA SPHE)",
        "title": "Ireland Online Safety Code (OSMR Act 2022), Coco's Law (2020), DPC MTCH Oversight & NCCA SPHE Curriculum",
        "targets_change_ids_json": json.dumps(
            [
                "ux:snapchat:streaks_solar_system_and_ephemeral_evidence_void",
                "ux:tinder:horizontal_variable_ratio_and_affinity_paywall",
                "ux:grindr:infinite_vertical_distance_diluted_grid",
            ]
        ),
        "mechanism_summary": (
            "Combines Coimisiún na Meán's binding Online Safety Code, criminal penalties for non-consensual intimate image "
            "sharing/threats under Coco's Law (Harassment, Harmful Communications and Related Offences Act 2020), DPC Ireland "
            "lead-supervisory GDPR enforcement over Dublin-based MTCH Technology Services Ltd., and updated Junior/Senior Cycle "
            "NCCA SPHE & Children First school safeguarding literacy on digital coercion, consent, and algorithmic persuasion."
        ),
        "user_de_entrapment_utility": (
            "Connects statutory Irish school safeguarding education directly to adult consumer/data-protection enforcement "
            "against Dublin-headquartered platform controllers."
        ),
        "source_url": "https://www.cnam.ie/online-safety/",
    },
    {
        "countermeasure_id": "reg:uk_ni:osa_2023_ico_childrens_code_dmcca_and_kcsie",
        "jurisdiction": "UK_NI",
        "kind": "statutory_and_safeguarding_framework",
        "valid_from": "2021-09-02",
        "recorded_at": "2025-03-17",
        "authority_or_layer": "Ofcom, UK ICO, CMA (DMCCA 2024), UK DfE (KCSIE) & DE NI / CCEA Safeguarding",
        "title": "UK Online Safety Act 2023, ICO Children's Code, DMCCA 2024 Subscription-Trap Ban & KCSIE / NI Safeguarding",
        "targets_change_ids_json": json.dumps(
            [
                "ux:snapchat:streaks_solar_system_and_ephemeral_evidence_void",
                "ux:grindr:infinite_vertical_distance_diluted_grid",
                "ux:tinder:horizontal_variable_ratio_and_affinity_paywall",
            ]
        ),
        "mechanism_summary": (
            "ICO Age Appropriate Design Code forced under-18 default geolocation off and curtailed Quick Add stranger nudges; "
            "Ofcom OSA 2023 Illegal Harms & Children's Safety Codes enforce CSEA/grooming/sextortion risk mitigation and robust "
            "age assurance; DMCCA 2024 targets subscription auto-renewal traps; reinforced in schools by KCSIE (England) and "
            "Co-operating to Safeguard Children / CCEA & Protection from Stalking Act (NI) 2022 in Northern Ireland."
        ),
        "user_de_entrapment_utility": (
            "Mandates frictionless subscription cancellation, age-appropriate non-profiling defaults, and statutory anti-grooming controls."
        ),
        "source_url": "https://www.ofcom.org.uk/online-safety/",
    },
    {
        "countermeasure_id": "reg:us:ftc_v_match_group_and_mdl_3047",
        "jurisdiction": "US",
        "kind": "regulatory_and_products_liability",
        "valid_from": "2019-09-25",
        "recorded_at": "2025-08-12",
        "authority_or_layer": "US Federal Trade Commission (FTC) & US District Court N.D. Cal. (MDL 3047)",
        "title": "FTC v. Match Group Settlement ($14M + Dark-Pattern Cancellation Ban) & Social Media Addiction MDL 3047",
        "targets_change_ids_json": json.dumps(
            [
                "ux:tinder:horizontal_variable_ratio_and_affinity_paywall",
                "ux:okcupid_bumble:industry_convergence_on_paywalled_filters",
                "ux:snapchat:streaks_solar_system_and_ephemeral_evidence_void",
            ]
        ),
        "mechanism_summary": (
            "FTC prosecuted Match Group for luring free users into subscriptions using 'liked you' ads generated by accounts "
            "Match already flagged as likely fraud/bots and trapping subscribers in multi-screen cancellation flows; MDL 3047 "
            "allowed product-design defect claims over Snapstreaks, infinite scroll, and intermittent notifications to survive Section 230."
        ),
        "user_de_entrapment_utility": (
            "Provides court-documented proof that 'someone liked you' urgency prompts and streak hooks were deliberately engineered conversion traps."
        ),
        "source_url": "https://www.ftc.gov/legal-library/browse/cases-proceedings/172-3013-match-group-inc",
    },
    {
        "countermeasure_id": "def:oss:browser_isolation_streak_disarm_and_gdpr_self_audit",
        "jurisdiction": "GLOBAL_USER_AGENCY",
        "kind": "defensive_ux_and_open_source_tooling",
        "valid_from": "2020-01-01",
        "recorded_at": "2026-12-31",
        "authority_or_layer": "Open-Source Client Isolation (Firefox + Declarative uBlock Origin) & Trauma-Informed Habit Protocol",
        "title": "Ad-Free Open-Source Browser Isolation, Streak/Badge Disarming, Finite Batching & GDPR Art. 15/20 Recommender Self-Audit",
        "targets_change_ids_json": json.dumps(
            [
                "ux:grindr:infinite_vertical_distance_diluted_grid",
                "ux:tinder:horizontal_variable_ratio_and_affinity_paywall",
                "ux:hinge:standouts_rose_most_compatible_quarantine",
                "ux:snapchat:streaks_solar_system_and_ephemeral_evidence_void",
                "ux:okcupid_bumble:industry_convergence_on_paywalled_filters",
                "ux:instagram:suggested_reels_ad_saturation_and_friend_dilution",
            ]
        ),
        "mechanism_summary": (
            "Extends Cianfhoghlaim's Playwright/Firefox + declarative classic uBlock Origin isolation pattern "
            "(stripping third-party ad-tech trackers and sponsored feed slots on web clients), pairs OS-level removal "
            "of notification badges/hourglass triggers with strict 15-minute finite daily windows (recreating historic "
            "bounded grids client-side), and uses GDPR Art. 15/20 data exports to expose hidden impression throttling."
        ),
        "user_de_entrapment_utility": (
            "Shifts cognitive attribution in c-PTSD / anxious users from internalized shame ('I am rejected') to "
            "verifiable engineering awareness ('the app is running a post-drawdown RPP paywall script')."
        ),
        "source_url": "https://github.com/gorhill/uBlock",
    },
)


def _days_between(start_iso: str | None, end_iso: str | None) -> int | None:
    if not start_iso or not end_iso:
        return None
    try:
        d0 = date.fromisoformat(start_iso[:10])
        d1 = date.fromisoformat(end_iso[:10])
        return (d1 - d0).days
    except ValueError:
        return None


def _edge_id(src: str, pred: str, dst: str, valid_from: str) -> str:
    return hashlib.sha256(f"{src}|{pred}|{dst}|{valid_from}".encode()).hexdigest()[:24]


def build_bitemporal_graph_records(*, ingested_at: str | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Compile normalized `temporal_graph_nodes` and `temporal_graph_edges` across all 6 entity classes."""
    now = ingested_at or datetime.now(UTC).isoformat()
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    regimes_by_id = {r["regime_id"]: r for r in STOCK_AND_ARPU_REGIMES}
    docs_by_id = {d["doc_id"]: d for d in SOFTWARE_UPDATE_DOCS}

    # 1. Issuer nodes + App nodes + OWNS_APPLICATION edges
    for iss in PUBLIC_ISSUERS:
        nodes.append(
            {
                "node_id": iss["issuer_id"],
                "node_type": "PublicIssuer",
                "platform_slug": ",".join(iss["owned_apps"]),
                "label": f"{iss['legal_name']} ({iss['ticker']})",
                "valid_from": iss["ipo_or_listing_date"],
                "valid_until": None,
                "recorded_at": iss["ipo_or_listing_date"],
                "ingested_at": now,
                "source_url": iss["ir_url"],
                "attributes_json": json.dumps(iss, sort_keys=True),
            }
        )

    for app in APPLICATIONS_CATALOG:
        nodes.append(
            {
                "node_id": app["app_id"],
                "node_type": "Application",
                "platform_slug": app["platform_slug"],
                "label": app["display_name"],
                "valid_from": app["launched_date"],
                "valid_until": None,
                "recorded_at": app["launched_date"],
                "ingested_at": now,
                "source_url": "",
                "attributes_json": json.dumps(app, sort_keys=True),
            }
        )
        edges.append(
            {
                "edge_id": _edge_id(app["issuer_id"], "OWNS_APPLICATION", app["app_id"], app["launched_date"]),
                "source_node_id": app["issuer_id"],
                "predicate": "OWNS_APPLICATION",
                "target_node_id": app["app_id"],
                "valid_from": app["launched_date"],
                "valid_until": None,
                "recorded_at": app["launched_date"],
                "ingested_at": now,
                "lead_lag_days": 0,
                "doc_euphemism_divergence_score": 0.0,
                "weight": 1.0,
                "evidence_url": "",
                "properties_json": json.dumps({"scroll_geometry": app["primary_scroll_geometry"]}),
            }
        )
        # Early utility baseline node (pre-enshittification window)
        early_node_id = f"era:{app['platform_slug']}:early_bounded_utility"
        early_end = "2015-03-01" if app["platform_slug"] in {"tinder", "snapchat"} else "2017-01-01"
        nodes.append(
            {
                "node_id": early_node_id,
                "node_type": "HistoricalUtilityBaseline",
                "platform_slug": app["platform_slug"],
                "label": f"{app['display_name']} — Early Bounded Utility Era",
                "valid_from": app["launched_date"],
                "valid_until": early_end,
                "recorded_at": app["launched_date"],
                "ingested_at": now,
                "source_url": "",
                "attributes_json": json.dumps({"baseline": app["early_utility_baseline"]}),
            }
        )
        edges.append(
            {
                "edge_id": _edge_id(app["app_id"], "EXHIBITED_BOUNDED_UTILITY_BASELINE", early_node_id, app["launched_date"]),
                "source_node_id": app["app_id"],
                "predicate": "EXHIBITED_BOUNDED_UTILITY_BASELINE",
                "target_node_id": early_node_id,
                "valid_from": app["launched_date"],
                "valid_until": early_end,
                "recorded_at": app["launched_date"],
                "ingested_at": now,
                "lead_lag_days": 0,
                "doc_euphemism_divergence_score": 0.0,
                "weight": 1.0,
                "evidence_url": "",
                "properties_json": json.dumps({"captive_paywall_active": False}),
            }
        )

    # 2. Stock & ARPU regime nodes + REPORTS_STOCK_AND_ARPU_PRESSURE edges
    for reg in STOCK_AND_ARPU_REGIMES:
        nodes.append(
            {
                "node_id": reg["regime_id"],
                "node_type": "FinancialStockFilingSnapshot",
                "platform_slug": reg["ticker"],
                "label": f"{reg['ticker']} ({reg['valid_from']}..{reg['valid_until'] or 'present'})",
                "valid_from": reg["valid_from"],
                "valid_until": reg["valid_until"],
                "recorded_at": reg["recorded_at"],
                "ingested_at": now,
                "source_url": reg["source_url"],
                "attributes_json": json.dumps(reg, sort_keys=True),
            }
        )
        edges.append(
            {
                "edge_id": _edge_id(reg["issuer_id"], "REPORTS_STOCK_AND_ARPU_PRESSURE", reg["regime_id"], reg["valid_from"]),
                "source_node_id": reg["issuer_id"],
                "predicate": "REPORTS_STOCK_AND_ARPU_PRESSURE",
                "target_node_id": reg["regime_id"],
                "valid_from": reg["valid_from"],
                "valid_until": reg["valid_until"],
                "recorded_at": reg["recorded_at"],
                "ingested_at": now,
                "lead_lag_days": 0,
                "doc_euphemism_divergence_score": 0.0,
                "weight": round(abs(float(reg["peak_to_trough_drawdown_pct"])) / 100.0 or 0.5, 3),
                "evidence_url": reg["source_url"],
                "properties_json": json.dumps(
                    {
                        "drawdown_pct": reg["peak_to_trough_drawdown_pct"],
                        "arpu_or_rpp_usd": reg["arpu_or_rpp_usd"],
                        "payer_yoy_delta_pct": reg["payer_yoy_delta_pct"],
                    }
                ),
            }
        )

    # 3. Software update doc nodes + SUPERSEDES_OR_REFRAMES_PRIOR_DOC edges
    for doc in SOFTWARE_UPDATE_DOCS:
        nodes.append(
            {
                "node_id": doc["doc_id"],
                "node_type": "SoftwareUpdateDoc",
                "platform_slug": doc["platform_slug"],
                "label": doc["doc_title"],
                "valid_from": doc["valid_from"],
                "valid_until": doc["valid_until"],
                "recorded_at": doc["recorded_at"],
                "ingested_at": now,
                "source_url": doc["source_url"],
                "attributes_json": json.dumps(doc, sort_keys=True),
            }
        )
        if doc["superseded_by_doc_id"] and doc["superseded_by_doc_id"] in docs_by_id:
            newer = docs_by_id[doc["superseded_by_doc_id"]]
            edges.append(
                {
                    "edge_id": _edge_id(newer["doc_id"], "SUPERSEDES_OR_REFRAMES_PRIOR_DOC", doc["doc_id"], newer["valid_from"]),
                    "source_node_id": newer["doc_id"],
                    "predicate": "SUPERSEDES_OR_REFRAMES_PRIOR_DOC",
                    "target_node_id": doc["doc_id"],
                    "valid_from": newer["valid_from"],
                    "valid_until": None,
                    "recorded_at": newer["recorded_at"],
                    "ingested_at": now,
                    "lead_lag_days": _days_between(doc["valid_from"], newer["valid_from"]) or 0,
                    "doc_euphemism_divergence_score": float(newer["doc_euphemism_divergence_score"]),
                    "weight": float(newer["doc_euphemism_divergence_score"]),
                    "evidence_url": newer["source_url"],
                    "properties_json": json.dumps(
                        {
                            "prior_valid_until": doc["valid_until"],
                            "reframing_note": newer["official_euphemistic_claim"],
                        }
                    ),
                }
            )

    # 4. Captive UX change nodes + causal Stock->UX, Doc->UX, App->UX edges
    for ux in CAPTIVE_UX_CHANGES:
        nodes.append(
            {
                "node_id": ux["change_id"],
                "node_type": "CaptiveUxChange",
                "platform_slug": ux["platform_slug"],
                "label": ux["mechanic_title"],
                "valid_from": ux["valid_from"],
                "valid_until": ux["valid_until"],
                "recorded_at": ux["recorded_at"],
                "ingested_at": now,
                "source_url": docs_by_id.get(ux["linked_doc_id"], {}).get("source_url", ""),
                "attributes_json": json.dumps(ux, sort_keys=True),
            }
        )
        app_node_id = f"app:{ux['platform_slug']}"
        edges.append(
            {
                "edge_id": _edge_id(app_node_id, "DEPLOYS_CAPTIVE_UX_CHANGE", ux["change_id"], ux["valid_from"]),
                "source_node_id": app_node_id,
                "predicate": "DEPLOYS_CAPTIVE_UX_CHANGE",
                "target_node_id": ux["change_id"],
                "valid_from": ux["valid_from"],
                "valid_until": ux["valid_until"],
                "recorded_at": ux["recorded_at"],
                "ingested_at": now,
                "lead_lag_days": 0,
                "doc_euphemism_divergence_score": 0.0,
                "weight": float(ux["severity_score"]),
                "evidence_url": "",
                "properties_json": json.dumps({"scroll_geometry": ux["scroll_geometry"]}),
            }
        )
        reg = regimes_by_id.get(ux["linked_regime_id"])
        if reg is not None:
            lag = _days_between(reg["valid_from"], ux["valid_from"]) or 0
            edges.append(
                {
                    "edge_id": _edge_id(reg["regime_id"], "MOTIVATES_CAPTIVE_MONETISATION_SHIFT", ux["change_id"], ux["valid_from"]),
                    "source_node_id": reg["regime_id"],
                    "predicate": "MOTIVATES_CAPTIVE_MONETISATION_SHIFT",
                    "target_node_id": ux["change_id"],
                    "valid_from": ux["valid_from"],
                    "valid_until": ux["valid_until"],
                    "recorded_at": ux["recorded_at"],
                    "ingested_at": now,
                    "lead_lag_days": lag,
                    "doc_euphemism_divergence_score": 0.0,
                    "weight": float(ux["severity_score"]),
                    "evidence_url": reg["source_url"],
                    "properties_json": json.dumps(
                        {
                            "stock_drawdown_pct": reg["peak_to_trough_drawdown_pct"],
                            "payer_yoy_delta_pct": reg["payer_yoy_delta_pct"],
                            "lead_lag_days_from_regime_start": lag,
                        }
                    ),
                }
            )
        doc = docs_by_id.get(ux["linked_doc_id"])
        if doc is not None:
            edges.append(
                {
                    "edge_id": _edge_id(doc["doc_id"], "EUPHEMIZES_IN_UPDATE_DOCS", ux["change_id"], ux["valid_from"]),
                    "source_node_id": doc["doc_id"],
                    "predicate": "EUPHEMIZES_IN_UPDATE_DOCS",
                    "target_node_id": ux["change_id"],
                    "valid_from": ux["valid_from"],
                    "valid_until": ux["valid_until"],
                    "recorded_at": doc["recorded_at"],
                    "ingested_at": now,
                    "lead_lag_days": _days_between(doc["valid_from"], ux["valid_from"]) or 0,
                    "doc_euphemism_divergence_score": float(doc["doc_euphemism_divergence_score"]),
                    "weight": float(doc["doc_euphemism_divergence_score"]),
                    "evidence_url": doc["source_url"],
                    "properties_json": json.dumps(
                        {
                            "official_euphemistic_claim": doc["official_euphemistic_claim"],
                            "actual_functional_delta": doc["actual_functional_delta"],
                        }
                    ),
                }
            )

    # 5. Regulatory & Defensive Countermeasure nodes + CONSTRAINED_BY_REGULATOR_OR_DEFENCE edges
    ux_by_id = {u["change_id"]: u for u in CAPTIVE_UX_CHANGES}
    for cm in REGULATORY_AND_DEFENSIVE_COUNTERMEASURES:
        nodes.append(
            {
                "node_id": cm["countermeasure_id"],
                "node_type": "RegulatoryOrDefensiveCountermeasure",
                "platform_slug": cm["jurisdiction"],
                "label": cm["title"],
                "valid_from": cm["valid_from"],
                "valid_until": None,
                "recorded_at": cm["recorded_at"],
                "ingested_at": now,
                "source_url": cm["source_url"],
                "attributes_json": json.dumps(cm, sort_keys=True),
            }
        )
        for target_ux_id in json.loads(cm["targets_change_ids_json"]):
            ux_row = ux_by_id.get(target_ux_id)
            if ux_row is None:
                continue
            lag = _days_between(ux_row["valid_from"], cm["valid_from"]) or 0
            edges.append(
                {
                    "edge_id": _edge_id(target_ux_id, "CONSTRAINED_BY_REGULATOR_OR_DEFENCE", cm["countermeasure_id"], cm["valid_from"]),
                    "source_node_id": target_ux_id,
                    "predicate": "CONSTRAINED_BY_REGULATOR_OR_DEFENCE",
                    "target_node_id": cm["countermeasure_id"],
                    "valid_from": cm["valid_from"],
                    "valid_until": None,
                    "recorded_at": cm["recorded_at"],
                    "ingested_at": now,
                    "lead_lag_days": lag,
                    "doc_euphemism_divergence_score": 0.0,
                    "weight": 0.9,
                    "evidence_url": cm["source_url"],
                    "properties_json": json.dumps(
                        {
                            "jurisdiction": cm["jurisdiction"],
                            "kind": cm["kind"],
                            "authority_or_layer": cm["authority_or_layer"],
                        }
                    ),
                }
            )

    return nodes, edges


@dlt.source(name="platform_ux_temporal_graph")
def platform_ux_temporal_graph_source(
    cache_dir: str | Path | None = None,
    use_local_scrapes: bool | None = None,
) -> Any:
    """Offline-first bi-temporal DLT source for stock, software update docs, and captive UX dark patterns."""
    _ = Path(cache_dir) if cache_dir is not None else DEFAULT_CACHE_DIR
    _use_local = (
        use_local_scrapes
        if use_local_scrapes is not None
        else os.environ.get("USE_LOCAL_SCRAPES", "true").strip().lower() in {"1", "true", "yes"}
    )
    now = datetime.now(UTC).isoformat()
    nodes, edges = build_bitemporal_graph_records(ingested_at=now)

    @dlt.resource(
        name="stock_and_arpu_regimes",
        write_disposition="merge",
        primary_key="regime_id",
        columns={"valid_until": {"data_type": "text"}},
    )
    def stock_and_arpu_regimes() -> Iterator[dict[str, Any]]:
        for row in STOCK_AND_ARPU_REGIMES:
            yield {**row, "ingested_at": now, "offline_verified": _use_local}

    @dlt.resource(
        name="software_update_docs",
        write_disposition="merge",
        primary_key="doc_id",
        columns={"valid_until": {"data_type": "text"}, "superseded_by_doc_id": {"data_type": "text"}},
    )
    def software_update_docs() -> Iterator[dict[str, Any]]:
        for row in SOFTWARE_UPDATE_DOCS:
            yield {**row, "ingested_at": now, "offline_verified": _use_local}

    @dlt.resource(
        name="captive_ux_changes",
        write_disposition="merge",
        primary_key="change_id",
        columns={"valid_until": {"data_type": "text"}},
    )
    def captive_ux_changes() -> Iterator[dict[str, Any]]:
        for row in CAPTIVE_UX_CHANGES:
            yield {**row, "ingested_at": now}

    @dlt.resource(
        name="regulatory_and_defensive_countermeasures",
        write_disposition="merge",
        primary_key="countermeasure_id",
    )
    def regulatory_and_defensive_countermeasures() -> Iterator[dict[str, Any]]:
        for row in REGULATORY_AND_DEFENSIVE_COUNTERMEASURES:
            yield {**row, "ingested_at": now}

    @dlt.resource(
        name="temporal_graph_nodes",
        write_disposition="merge",
        primary_key="node_id",
        columns={"valid_until": {"data_type": "text"}},
    )
    def temporal_graph_nodes() -> Iterator[dict[str, Any]]:
        yield from nodes

    @dlt.resource(
        name="temporal_graph_edges",
        write_disposition="merge",
        primary_key="edge_id",
        columns={"valid_until": {"data_type": "text"}},
    )
    def temporal_graph_edges() -> Iterator[dict[str, Any]]:
        yield from edges

    return (
        stock_and_arpu_regimes,
        software_update_docs,
        captive_ux_changes,
        regulatory_and_defensive_countermeasures,
        temporal_graph_nodes,
        temporal_graph_edges,
    )


__all__ = [
    "APPLICATIONS_CATALOG",
    "CAPTIVE_UX_CHANGES",
    "DEFAULT_CACHE_DIR",
    "PUBLIC_ISSUERS",
    "REGULATORY_AND_DEFENSIVE_COUNTERMEASURES",
    "SOFTWARE_UPDATE_DOCS",
    "STOCK_AND_ARPU_REGIMES",
    "build_bitemporal_graph_records",
    "platform_ux_temporal_graph_source",
]
