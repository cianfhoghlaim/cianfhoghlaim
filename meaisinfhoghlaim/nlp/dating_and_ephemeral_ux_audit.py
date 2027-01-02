"""meaisinfhoghlaim.nlp.dating_and_ephemeral_ux_audit — Stock-vs-Changelog-vs-Captive-UX & Trauma De-Entrapment Engine.

Deterministic, zero-PII analytical suite operating over the bi-temporal knowledge graph in
`dlt_sources.platform_ux_temporal_graph`. Connects four evidentiary layers:
  1. Public stock drawdowns, SEC 10-K/10-Q/S-4 ARPU & payer-churn pressures (`MTCH`, `GRND`, `SNAP`, `BMBL`).
  2. Euphemistic software-update documentation & superseded Help-Center claims (e.g. Tinder's 2016->2019
     Elo desirability reframing, Grindr's 'Explore' global framing, Snapchat's 'celebrating friendships' framing).
  3. Concrete captive UX mechanics:
     - Grindr's erosion of bounded local proximity grids into infinite vertical cascades diluted by distant,
       Explore, Roam, and Boosted tiles + XTRA/Unlimited paywalls.
     - Tinder & Hinge's horizontal variable-ratio intermittent reinforcement + withholding highest-affinity
       matches behind Gold/Platinum/Select/Standouts/Roses paywalls.
     - Snapchat's synthetic friendship inflation (Snapstreaks, paid Streak Restore, Quick Add, Snapchat+
       Solar System planet rankings) and disappearing-message evidentiary voids in sexual-abuse contexts.
  4. `WHO ICD-11 6B41` Complex PTSD Disturbances in Self-Organisation (`DSO` + 4F survival loops),
     Millennial vs Gen Z cohort vulnerability, British Isles statutory school safeguarding curricula
     (ROI NCCA SPHE / Children First, England KCSIE, NI CCEA), UK / ROI / EU regulatory remedies,
     and open-source client/habit de-entrapment controls.

Maintains zero cross-`sruth` imports and zero PII.
"""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from dlt_sources.platform_ux_temporal_graph import (
    CAPTIVE_UX_CHANGES,
    PUBLIC_ISSUERS,
    REGULATORY_AND_DEFENSIVE_COUNTERMEASURES,
    SOFTWARE_UPDATE_DOCS,
    STOCK_AND_ARPU_REGIMES,
)

_ISSUERS_BY_ID: dict[str, dict[str, Any]] = {r["issuer_id"]: r for r in PUBLIC_ISSUERS}
_REGIMES_BY_ID: dict[str, dict[str, Any]] = {r["regime_id"]: r for r in STOCK_AND_ARPU_REGIMES}
_DOCS_BY_ID: dict[str, dict[str, Any]] = {r["doc_id"]: r for r in SOFTWARE_UPDATE_DOCS}


def _days_between(start_iso: str, end_iso: str) -> int:
    d0 = date.fromisoformat(start_iso[:10])
    d1 = date.fromisoformat(end_iso[:10])
    return (d1 - d0).days


# ---------------------------------------------------------------------------
# 1. Temporal Stock -> Update-Doc Euphemism -> Captive UX Alignment Analysis
# ---------------------------------------------------------------------------


def analyze_temporal_stock_doc_ux_alignment(
    *,
    platform_slug: str | None = None,
) -> list[dict[str, Any]]:
    """Join stock/ARPU regimes, software-update docs, captive UX changes, and statutory countermeasures."""
    findings: list[dict[str, Any]] = []
    slug_filter = platform_slug.strip().lower() if platform_slug else None

    for ux in CAPTIVE_UX_CHANGES:
        if slug_filter and ux["platform_slug"] != slug_filter:
            continue

        issuer = _ISSUERS_BY_ID[ux["issuer_id"]]
        regime = _REGIMES_BY_ID[ux["linked_regime_id"]]
        doc = _DOCS_BY_ID[ux["linked_doc_id"]]

        lead_lag_days = _days_between(regime["valid_from"], ux["valid_from"])
        drawdown_mag = min(abs(float(regime["peak_to_trough_drawdown_pct"])) / 100.0, 1.0)
        euphemism_div = float(doc["doc_euphemism_divergence_score"])
        ux_sev = float(ux["severity_score"])

        # Composite [0, 1] Captive Extraction Index weighting stock pressure, doc euphemism, and UX severity
        captive_extraction_index = round(
            0.30 * max(drawdown_mag, 0.50) + 0.35 * euphemism_div + 0.35 * ux_sev,
            3,
        )

        # Detect whether this platform has superseded/rewritten prior algorithmic or UX docs
        superseded_docs = [
            {
                "retired_doc_id": d["doc_id"],
                "retired_title": d["doc_title"],
                "valid_from": d["valid_from"],
                "valid_until": d["valid_until"],
                "superseded_by_doc_id": d["superseded_by_doc_id"],
            }
            for d in SOFTWARE_UPDATE_DOCS
            if d["platform_slug"] == ux["platform_slug"] and d["superseded_by_doc_id"] is not None
        ]

        remedies = [
            f"[{cm['jurisdiction']}] {cm['title']} — {cm['user_de_entrapment_utility']}"
            for cm in REGULATORY_AND_DEFENSIVE_COUNTERMEASURES
            if ux["change_id"] in json.loads(cm["targets_change_ids_json"])
        ]

        findings.append(
            {
                "change_id": ux["change_id"],
                "platform_slug": ux["platform_slug"],
                "issuer_ticker": issuer["ticker"],
                "eu_eea_controller": issuer["eu_eea_controller"],
                "stock_regime_id": regime["regime_id"],
                "stock_drawdown_pct": float(regime["peak_to_trough_drawdown_pct"]),
                "arpu_or_rpp_usd": float(regime["arpu_or_rpp_usd"]),
                "payer_yoy_delta_pct": float(regime["payer_yoy_delta_pct"]),
                "sec_filing_anchor": regime["sec_filing_anchor"],
                "stock_to_ux_lead_lag_days": lead_lag_days,
                "update_doc_id": doc["doc_id"],
                "official_doc_euphemistic_claim": doc["official_euphemistic_claim"],
                "actual_captive_ux_mechanism": ux["captive_monetisation_mechanism"],
                "doc_euphemism_divergence_score": euphemism_div,
                "superseded_prior_docs": superseded_docs,
                "scroll_geometry": ux["scroll_geometry"],
                "captive_extraction_index": captive_extraction_index,
                "icd11_6b41_cptsd_dso_impacts": json.loads(ux["icd11_6b41_cptsd_dso_impacts_json"]),
                "tfsv_and_safeguarding_risks": json.loads(ux["tfsv_and_safeguarding_risks_json"]),
                "generational_cohort_asymmetry": ux["generational_cohort_asymmetry"],
                "regulatory_and_defensive_remedies": remedies,
                "zero_pii_public_audit": True,
            }
        )

    return findings


# ---------------------------------------------------------------------------
# 2. Grindr Proximity-Grid Dilution vs Historic Bounded Local Grid Simulator
# ---------------------------------------------------------------------------


def simulate_grindr_proximity_grid_dilution(
    *,
    historic_2013_local_tiles: int = 150,
    current_free_visible_tiles: int = 30,
    genuine_local_within_2km_tiles: int = 9,
    injected_distant_or_explore_tiles: int = 13,
    boosted_or_interstitial_ad_tiles: int = 8,
) -> dict[str, Any]:
    """Quantify spatial proximity signal-to-noise degradation in Grindr's vertical infinite scroll."""
    total_free = max(
        current_free_visible_tiles,
        genuine_local_within_2km_tiles + injected_distant_or_explore_tiles + boosted_or_interstitial_ad_tiles,
        1,
    )
    historic_signal_ratio = 1.0
    current_local_signal_ratio = round(genuine_local_within_2km_tiles / total_free, 3)
    local_visibility_retention_pct = round(
        (genuine_local_within_2km_tiles / max(historic_2013_local_tiles, 1)) * 100.0,
        2,
    )
    dilution_share = round(
        (injected_distant_or_explore_tiles + boosted_or_interstitial_ad_tiles) / total_free,
        3,
    )

    verdict = (
        "SEVERE_PROXIMITY_DILUTION_AND_CAPTIVE_GRID_PAYWALL"
        if current_local_signal_ratio < 0.50 and local_visibility_retention_pct < 25.0
        else "MODERATE_OR_BOUNDED_LOCAL_GRID"
    )
    return {
        "platform_slug": "grindr",
        "issuer_ticker": "NYSE:GRND",
        "verdict": verdict,
        "historic_2013_local_signal_ratio": historic_signal_ratio,
        "current_local_signal_ratio": current_local_signal_ratio,
        "non_local_and_commercial_dilution_share": dilution_share,
        "local_visibility_retention_vs_2013_pct": local_visibility_retention_pct,
        "scroll_geometry": "infinite_vertical_diluted_grid",
        "statutory_anchors": [
            "Datatilsynet NOK 65M (~€6.5M) GDPR Art. 9 fine for ad-tech GPS + sexual-orientation broadcasting",
            "EU DSA Art. 25 (manipulative interface design) & Art. 27 (recommender parameter transparency)",
            "UK Online Safety Act 2023 age-assurance & CSEA/stalking risk-mitigation duties",
        ],
        "zero_pii_public_audit": True,
    }


# ---------------------------------------------------------------------------
# 3. Tinder & Hinge Variable-Ratio Swipe & High-Affinity Quarantine Simulator
# ---------------------------------------------------------------------------


def simulate_tinder_hinge_affinity_withholding(
    *,
    daily_swipes: int = 100,
    predicted_top_affinity_candidates: int = 10,
    top_affinity_quarantined_behind_paywall: int = 9,
    blurred_likes_you_teaser_count: int = 32,
    estimated_bot_or_distant_teaser_share: float = 0.45,
) -> dict[str, Any]:
    """Quantify paywalled compatibility withholding across Match Group (Tinder Gold/Platinum & Hinge Standouts)."""
    quarantine_ratio = round(
        top_affinity_quarantined_behind_paywall / max(predicted_top_affinity_candidates, 1),
        3,
    )
    free_top_affinity_encounter_prob = round(
        max(predicted_top_affinity_candidates - top_affinity_quarantined_behind_paywall, 0)
        / max(daily_swipes, 1),
        4,
    )
    actionable_organic_teasers = round(
        blurred_likes_you_teaser_count * (1.0 - min(max(estimated_bot_or_distant_teaser_share, 0.0), 1.0)),
        1,
    )
    verdict = (
        "CAPTIVE_AFFINITY_QUARANTINE_AND_VARIABLE_RATIO_PAYWALL"
        if quarantine_ratio >= 0.70
        else "LOW_PAYWALL_INTERFERENCE"
    )
    return {
        "platform_family": "match_group_tinder_hinge",
        "issuer_ticker": "NASDAQ:MTCH",
        "verdict": verdict,
        "top_affinity_paywall_quarantine_ratio": quarantine_ratio,
        "free_deck_top_affinity_encounter_probability": free_top_affinity_encounter_prob,
        "blurred_likes_you_teasers_displayed": blurred_likes_you_teaser_count,
        "estimated_genuinely_local_human_teasers": actionable_organic_teasers,
        "scroll_geometry": "horizontal_binary_card_swipe_and_standouts_gate",
        "statutory_anchors": [
            "FTC v. Match Group ($14M settlement banning deceptive fraud-account 'liked you' upgrade ads & cancellation traps)",
            "DPC Ireland & EU DSA Art. 25 / Art. 27 oversight of MTCH Technology Services Ltd. (Dublin)",
            "UK Digital Markets, Competition and Consumers Act 2024 (DMCCA) subscription-trap protections",
        ],
        "zero_pii_public_audit": True,
    }


# ---------------------------------------------------------------------------
# 4. Snapchat Synthetic Friendship Dilution & Ephemeral Abuse-Evidence Simulator
# ---------------------------------------------------------------------------


def simulate_snapchat_synthetic_friendship_and_ephemeral_risk(
    *,
    active_snapstreaks: int = 45,
    authentic_offline_confidants: int = 4,
    paid_streak_restores_used: int = 3,
    snapchat_plus_solar_system_active: bool = True,
    default_post_view_deletion: bool = True,
    quick_add_stranger_suggestions_enabled: bool = True,
) -> dict[str, Any]:
    """Quantify synthetic streak-obligation friendship dilution and disappearing-evidence safeguarding gaps."""
    synthetic_to_authentic_ratio = round(
        active_snapstreaks / max(authentic_offline_confidants, 1),
        2,
    )
    # Estimate daily cognitive/habit interrupts assuming ~2 streak maintenance checks per active streak
    estimated_daily_streak_obligation_checks = active_snapstreaks * 2
    evidentiary_void_risk = bool(default_post_view_deletion)
    stranger_grooming_surface_high = bool(
        default_post_view_deletion and quick_add_stranger_suggestions_enabled
    )

    verdict = (
        "HIGH_SYNTHETIC_FRIENDSHIP_DILUTION_AND_EPHEMERAL_EVIDENCE_VOID"
        if synthetic_to_authentic_ratio >= 5.0 and evidentiary_void_risk
        else "MODERATE_EPHEMERAL_MESSAGING_RISK"
    )
    return {
        "platform_slug": "snapchat",
        "issuer_ticker": "NYSE:SNAP",
        "verdict": verdict,
        "synthetic_to_authentic_friendship_ratio": synthetic_to_authentic_ratio,
        "estimated_daily_streak_obligation_checks": estimated_daily_streak_obligation_checks,
        "paid_loss_aversion_monetised": paid_streak_restores_used > 0,
        "solar_system_hierarchy_anxiety_active": snapchat_plus_solar_system_active,
        "ephemeral_sexual_abuse_evidentiary_void": evidentiary_void_risk,
        "quick_add_stranger_grooming_vector": stranger_grooming_surface_high,
        "statutory_anchors": [
            "EU DSA VLOP Systemic Risk Duties (Arts. 28, 34-35 — Snap B.V. minor protection & mental wellbeing)",
            "Ireland OSMR Act 2022 (Coimisiún na Meán Online Safety Code) & Coco's Law (2020 intimate-image offences)",
            "UK Online Safety Act 2023 (Ofcom CSEA & Children's Safety Codes) & UK ICO Age Appropriate Design Code",
            "US MDL 3047 product-design negligence rulings on Snapstreaks and adolescent compulsion",
        ],
        "zero_pii_public_audit": True,
    }


# ---------------------------------------------------------------------------
# 5. Trauma-Spectrum (`WHO ICD-11 6B41` c-PTSD `DSO`) & Generational De-Entrapment Plan
# ---------------------------------------------------------------------------


def build_trauma_and_generational_de_entrapment_dossier(
    *,
    platform_slug: str = "grindr",
    cohort: str = "gen_z",  # "millennial" | "gen_z"
    jurisdiction: str = "IE",  # "IE" | "NI" | "UK" | "EU"
    cptsd_dso_considerations: bool = True,
) -> dict[str, Any]:
    """Generate a zero-PII cognitive externalisation, school-safeguarding & defensive-UX plan."""
    slug = platform_slug.strip().lower()
    jur = jurisdiction.strip().upper()
    coh = cohort.strip().lower()

    matches = analyze_temporal_stock_doc_ux_alignment(platform_slug=slug)
    finding = matches[0] if matches else analyze_temporal_stock_doc_ux_alignment()[0]

    safeguarding_map = {
        "IE": (
            "Children First Act 2015, Dept. of Education Child Protection Procedures 2023, "
            "updated NCCA Junior/Senior Cycle SPHE (digital coercion, consent & algorithmic persuasion literacy), "
            "Coimisiún na Meán Online Safety Code, Coco's Law (2020), and DPC Ireland GDPR oversight."
        ),
        "NI": (
            "Co-operating to Safeguard Children and Young People in Northern Ireland (DE NI / CCEA), "
            "Protection from Stalking Act (Northern Ireland) 2022, Domestic Abuse and Civil Proceedings Act (NI) 2021, "
            "and Ofcom UK Online Safety Act 2023."
        ),
        "UK": (
            "Keeping Children Safe in Education (KCSIE — England) / Keeping Learners Safe (Wales) / GIRFEC (Scotland), "
            "Ofcom Online Safety Act 2023 Illegal Harms & Children's Codes, UK ICO Children's Code, and DMCCA 2024."
        ),
        "EU": (
            "EU Digital Services Act Arts. 25 (dark patterns), 27 (recommender transparency), 28 (minor protection), "
            "34-35 (VLOP systemic risk), GDPR Arts. 9/15/20/22, and EU Digital Fairness Act addictive-design reforms."
        ),
    }

    cohort_reframe = (
        "Millennial Baseline Anchor: You witnessed pre-2015 bounded grids, chronological feeds, and streak-free "
        "messaging. The frustration or isolation you feel today is not aging out or personal failure—it reflects "
        f"{finding['issuer_ticker']} responding to a {finding['stock_drawdown_pct']}% stock drawdown regime by "
        "converting formerly free social discovery into an RPP extraction funnel."
        if coh == "millennial"
        else "Gen Z Baseline Anchor: Because you onboarded after 2015, Snapstreaks, infinite vertical grids, and "
        "paywalled 'Standouts/Gold' were presented as how human relationships naturally work. In reality, historical "
        "software-update diffs prove these apps deliberately removed transparent local grids and free compatibility "
        f"to hit {finding['issuer_ticker']} quarterly ARPU targets (${finding['arpu_or_rpp_usd']}/payer)."
    )

    cptsd_reframes = (
        [
            "Externalise Algorithmic Shame (ICD-11 6B41 Negative Self-Concept / Pete Walker 4F): Low match visibility or streak anxiety is an engineered variable-ratio paywall prompt, never an objective measure of human worth.",
            "Protect Autonomic Window of Tolerance (ICD-11 6B41 Affect Dysregulation / James A. Chu SAFER Stage 1): Infinite vertical grids and 24-hour hourglass badges deliberately hijack hypervigilance and fawn-appeasement loops; replacing live notifications with a single 15-minute finite daily window restores pre-2015 bounded utility.",
            "Reclaim Slow Relational Co-Regulation (ICD-11 6B41 Relational Disturbances / Nicholas Carr Deep Attention): Migrate any promising connection off streak/swipe platforms onto zero-algorithm, E2EE asynchronous channels (e.g. Signal) where neither party is monetised as retention inventory.",
        ]
        if cptsd_dso_considerations
        else []
    )

    technical_defences = [
        "Browser Ad & Tracker Isolation: Where web clients exist, access only inside an isolated Firefox profile with declarative classic uBlock Origin (mirroring `dlt_sources/instagram_adfree_collector.py`) to block third-party ad-tech SDKs and sponsored feed filler.",
        "Disarm Loss-Aversion Triggers: Disable OS badge counters, lock-screen previews, 'Likes You' teaser push notifications, Snap Map live broadcasting, and Quick Add stranger discovery.",
        "Statutory Data & Profiling Audit: Submit a GDPR Art. 15 (access) + Art. 20 (JSON portability) + Art. 22 / EU DSA Art. 27 recommender-transparency request to the EU/UK controller to inspect hidden impression/tier flags directly.",
    ]

    return {
        "platform_slug": finding["platform_slug"],
        "issuer_ticker": finding["issuer_ticker"],
        "cohort": coh,
        "jurisdiction": jur,
        "captive_extraction_index": finding["captive_extraction_index"],
        "doc_euphemism_vs_reality": {
            "official_claim": finding["official_doc_euphemistic_claim"],
            "actual_mechanism": finding["actual_captive_ux_mechanism"],
            "divergence_score": finding["doc_euphemism_divergence_score"],
        },
        "generational_reframing": cohort_reframe,
        "cptsd_6b41_trauma_informed_reframing": cptsd_reframes,
        "statutory_and_school_safeguarding_framework": safeguarding_map.get(jur, safeguarding_map["IE"]),
        "technical_and_legal_de_entrapment_actions": technical_defences,
        "zero_pii_public_audit": True,
    }


__all__ = [
    "analyze_temporal_stock_doc_ux_alignment",
    "build_trauma_and_generational_de_entrapment_dossier",
    "simulate_grindr_proximity_grid_dilution",
    "simulate_snapchat_synthetic_friendship_and_ephemeral_risk",
    "simulate_tinder_hinge_affinity_withholding",
]
