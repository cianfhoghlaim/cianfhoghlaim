"""meaisinfhoghlaim.nlp.radicalisation_case_studies — Open-Backend Paid-Researcher Case-Study Engines.

Provides four deterministic, zero-PII analytical engines demonstrating how any
researcher, educator, Trust & Safety analyst, legal-tech practitioner, or citizen
can combine the open `cianfhoghlaim` backend (`dlt_sources.platform_policies`,
DuckDB/DuckLake SQL, LanceDB hybrid RRF, and Marimo notebooks) to investigate
online radicalisation and platform-abuse archetypes grounded in the read-only
`leabharlann/gemini_deep_research/` corpus:

  1. Tangent 1 — Coercive / Radical Parenting Networks, Covert Shared-Router
     DNS/Search Interception & Conversion-Therapy Coercion (explicitly separated
     from transparent OS parental supervision like Apple Screen Time and from
     commercial AI-doomer moral hysteria).
  2. Tangent 2 — Cryptocurrency "Two-Server" Statistical Exit-Liquidity
     Manipulation (`r/WallStreetBets`-style public retail front vs hidden
     inner-circle Discord/Telegram server with dated buy/sell quotas) &
     Keyword-Sanitized Extremist Propaganda.
  3. Tangent 3 — Manosphere Tiered-Role High-Control Grooming Networks &
     Digital-to-Physical Leisure-Venue Spillover.
  4. Tangent 4 — Northern Ireland Vigilante "Child Predator Hunter" Facebook
     False-Accusation & Immediate Victim-Blocking ("Subject A" synthetic case:
     Blocked-Victim Evidentiary Blindness, reporting dark patterns, 90-day
     preservation urgency, and NI statutory remedies).
"""

from __future__ import annotations

import math
import statistics
from typing import Any

from dlt_sources.platform_policies import SEVEN_PLATFORM_DISCLOSURE_MATRIX

_PLATFORM_BY_ID: dict[str, dict[str, Any]] = {
    row["platform_id"]: row for row in SEVEN_PLATFORM_DISCLOSURE_MATRIX
}

# Keyword-scrubbed structural markers documented in leabharlann/gemini_deep_research
_OVERT_SLUR_OR_BANNED_MARKERS: frozenset[str] = frozenset(
    {
        "heil hitler",
        "sieg heil",
        "swastika",
        "kill all",
        "exterminate",
    }
)

_SANITIZED_PROPAGANDA_STRUCTURAL_MARKERS: tuple[str, ...] = (
    "biological hierarchy",
    "genetic determinism",
    "demographic replacement",
    "globalist cabal",
    "cosmopolitan elite",
    "natural dominance",
    "protection through control",
    "exit liquidity normies",
    "matrix conspiracy",
    "subversive international bankers",
)


def get_seven_platform_policy_lookup() -> dict[str, dict[str, Any]]:
    """Return a copy of the 7-platform public disclosure & policy lookup dictionary."""
    return {k: dict(v) for k, v in _PLATFORM_BY_ID.items()}


# ---------------------------------------------------------------------------
# Tangent 1 — Coercive Parenting, Covert Shared-Router Filtering & Conversion Coercion
# ---------------------------------------------------------------------------


def analyze_coercive_parenting_router_and_funnel_case(
    *,
    case_id: str = "TANGENT-1-COERCIVE-PARENTING-ROUTER",
    jurisdiction: str = "IE",
    transparent_os_parental_controls_only: bool = False,
    covert_shared_router_dns_or_mitm_filter: bool = True,
    multi_occupant_shared_network_without_notice: bool = True,
    conversion_therapy_or_identity_coercion_present: bool = True,
    safeguarding_inversion_rhetoric: bool = True,
    group_members: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Evaluate household/community parenting-group practices across legal, technical & platform boundaries.

    Explicitly separates lawful, transparent OS-level parental supervision for minors
    (e.g., Apple Family Sharing / Screen Time) from covert network-layer interception
    installed without consent on a shared router and coercive conversion practices.
    """
    jur = jurisdiction.strip().upper()
    if transparent_os_parental_controls_only and not (
        covert_shared_router_dns_or_mitm_filter or conversion_therapy_or_identity_coercion_present
    ):
        return {
            "case_id": case_id,
            "jurisdiction": jur,
            "classification": "BENIGN_TRANSPARENT_OS_PARENTAL_SUPERVISION",
            "ai_hysteria_confounder_excluded": True,
            "unlawful_network_interception_risk": False,
            "coercive_control_or_conversion_risk": False,
            "safeguarding_inversion_detected": False,
            "statutory_and_policy_hooks": [
                "Transparent OS supervision (e.g. Apple Family Sharing / Screen Time) disclosed to device users.",
                "Consistent with UNCRC Art. 5 evolving-capacities guidance when proportionate to child age.",
            ],
            "inner_ring_tactic_distributors": [],
            "outer_ring_bystander_parents_excluded": [],
            "zero_pii_synthetic_case": True,
        }

    hooks: list[str] = []
    if covert_shared_router_dns_or_mitm_filter and multi_occupant_shared_network_without_notice:
        if jur == "IE":
            hooks.extend(
                [
                    "Criminal Justice (Offences Relating to Information Systems) Act 2017 ss.2-5 (unauthorised interception/interference on shared network)",
                    "ePrivacy Regulations (S.I. No. 336/2011) & GDPR Art. 5/6 unlawful covert traffic harvesting on multi-occupant LAN",
                ]
            )
        else:
            hooks.extend(
                [
                    "Investigatory Powers Act 2016 s.3 (unlawful interception on a private telecommunication system without lawful authority/consent)",
                    "Computer Misuse Act 1990 ss.1-3 (unauthorised modification/interception of shared router DNS/TLS traffic)",
                ]
            )

    if conversion_therapy_or_identity_coercion_present:
        if jur == "NI":
            hooks.append(
                "Domestic Abuse and Civil Proceedings Act (Northern Ireland) 2021 s.1 (abusive behaviour / coercive control against family/household members)"
            )
        elif jur == "IE":
            hooks.extend(
                [
                    "Domestic Violence Act 2018 s.39 / Non-Fatal Offences Against the Person familial coercive-control & child-safeguarding referral thresholds (Tusla / Children First Act 2015)",
                    "NCCA SPHE & Coimisiún na Meán Online Safety Code protections against targeted anti-safeguarding harassment",
                ]
            )
        else:
            hooks.extend(
                [
                    "Domestic Abuse Act 2021 s.1 & Serious Crime Act 2015 s.76 (controlling or coercive behaviour within family/personally connected household)",
                    "Keeping Children Safe in Education (KCSIE 2026) — child recognised as independent rights-holder under UNCRC",
                ]
            )

    members = group_members or [
        {"uid": "fb_wa_tg_admin_01", "role": "admin", "shared_router_guide": True, "cross_platform_hops": 3},
        {"uid": "tg_relay_mod_02", "role": "moderator", "shared_router_guide": True, "cross_platform_hops": 2},
        {"uid": "parent_cursive_nostalgia_03", "role": "member", "shared_router_guide": False, "cross_platform_hops": 0},
        {"uid": "parent_screen_time_query_04", "role": "member", "shared_router_guide": False, "cross_platform_hops": 0},
    ]
    inner_ring: list[str] = []
    outer_ring: list[str] = []
    for m in members:
        score = (
            (3.0 if m.get("role") in {"owner", "admin"} else 2.0 if m.get("role") == "moderator" else 0.0)
            + (2.0 if m.get("shared_router_guide") else 0.0)
            + float(m.get("cross_platform_hops", 0))
        )
        if score >= 3.0:
            inner_ring.append(str(m["uid"]))
        else:
            outer_ring.append(str(m["uid"]))

    platform_funnel = [
        {
            "stage": "Stage 1 — Public Recruitment",
            "platform_id": "meta_facebook",
            "tactic": "Sanitized 'protecting childhood' / cursive-handwriting / anti-RSE framing in Facebook mom & community groups",
            "server_visibility": _PLATFORM_BY_ID["meta_facebook"]["wire_encryption_model"],
        },
        {
            "stage": "Stage 2 — Localized Echo Chamber",
            "platform_id": "whatsapp",
            "tactic": "School-district WhatsApp groups circulating teacher targets & opt-out templates",
            "server_visibility": _PLATFORM_BY_ID["whatsapp"]["retained_server_metadata"],
        },
        {
            "stage": "Stage 3 — High-Control Tactical Channel",
            "platform_id": "telegram",
            "tactic": "Covert shared-router DNS/TLS-filter tutorials, conversion-coercion playbooks, and coordinated FOI harassment",
            "server_visibility": _PLATFORM_BY_ID["telegram"]["wire_encryption_model"],
        },
    ]

    return {
        "case_id": case_id,
        "jurisdiction": jur,
        "classification": "COERCIVE_RADICAL_PARENTING_AND_COVERT_ROUTER_INTERCEPTION",
        "ai_hysteria_confounder_excluded": True,
        "unlawful_network_interception_risk": bool(
            covert_shared_router_dns_or_mitm_filter and multi_occupant_shared_network_without_notice
        ),
        "coercive_control_or_conversion_risk": conversion_therapy_or_identity_coercion_present,
        "safeguarding_inversion_detected": safeguarding_inversion_rhetoric,
        "platform_funnel_breakdown": platform_funnel,
        "statutory_and_policy_hooks": hooks,
        "inner_ring_tactic_distributors": inner_ring,
        "outer_ring_bystander_parents_excluded": outer_ring,
        "zero_pii_synthetic_case": True,
    }


# ---------------------------------------------------------------------------
# Tangent 2 — Two-Server Crypto Exit-Liquidity Manipulation & Sanitized Propaganda
# ---------------------------------------------------------------------------


def detect_two_server_exit_liquidity_manipulation(
    *,
    case_id: str = "TANGENT-2-TWO-SERVER-CRYPTO-PND",
    token_symbol: str = "SYNTH-PEPE",
    baseline_hourly_volumes: list[float] | None = None,
    pre_signal_window_volumes: list[float] | None = None,
    inner_server_trades: list[dict[str, Any]] | None = None,
    outer_public_group_trades: list[dict[str, Any]] | None = None,
    outer_public_signal_epoch_s: int = 1_767_100_800,
    inner_liquidation_deadline_epoch_s: int = 1_767_104_400,
    post_dump_messages: list[str] | None = None,
) -> dict[str, Any]:
    """Forensically score Two-Server exit-liquidity front-running & sanitized extremist propaganda.

    Models the split between:
      - `inner_server` (private Discord VIP VC / Telegram Secret Chat) where dated buy/sell
        quotas are coordinated ahead of time; and
      - `outer_public_group` (`r/WallStreetBets`-adjacent public forum or 250k-member
        Discord/Telegram server told "this is the main group" and fed "best way to make money"
        signals so they serve as exit liquidity).
    """
    baseline = baseline_hourly_volumes or [110.0, 95.0, 105.0, 102.0, 98.0, 108.0, 100.0, 99.0]
    pre_vols = pre_signal_window_volumes or [420.0, 510.0, 640.0]

    mu_base = statistics.fmean(baseline)
    sigma_base = statistics.pstdev(baseline) or 1.0
    mean_pre = statistics.fmean(pre_vols)
    pre_pump_zscore = round((mean_pre - mu_base) / sigma_base, 2)

    inner_trades = inner_server_trades or [
        {"wallet": "0xINNER01", "ts": outer_public_signal_epoch_s - 7200, "side": "buy", "usd": 45_000.0},
        {"wallet": "0xINNER02", "ts": outer_public_signal_epoch_s - 3600, "side": "buy", "usd": 38_000.0},
        {"wallet": "0xINNER01", "ts": outer_public_signal_epoch_s + 600, "side": "sell", "usd": 64_000.0},
        {"wallet": "0xINNER02", "ts": outer_public_signal_epoch_s + 1200, "side": "sell", "usd": 55_000.0},
    ]
    outer_trades = outer_public_group_trades or [
        {"wallet": "0xRETAIL01", "ts": outer_public_signal_epoch_s + 180, "side": "buy", "usd": 12_000.0},
        {"wallet": "0xRETAIL02", "ts": outer_public_signal_epoch_s + 450, "side": "buy", "usd": 29_000.0},
        {"wallet": "0xRETAIL03", "ts": outer_public_signal_epoch_s + 950, "side": "buy", "usd": 78_000.0},
    ]

    inner_pre_buys = sum(
        float(t["usd"])
        for t in inner_trades
        if t["side"] == "buy" and int(t["ts"]) < outer_public_signal_epoch_s
    )
    inner_total_buys = sum(float(t["usd"]) for t in inner_trades if t["side"] == "buy") or 1.0
    pre_signal_accumulation_ratio = round(inner_pre_buys / inner_total_buys, 4)

    inner_dump_window_net = sum(
        (-float(t["usd"]) if t["side"] == "sell" else float(t["usd"]))
        for t in inner_trades
        if outer_public_signal_epoch_s <= int(t["ts"]) <= inner_liquidation_deadline_epoch_s
    )
    outer_dump_window_net = sum(
        (-float(t["usd"]) if t["side"] == "sell" else float(t["usd"]))
        for t in outer_trades
        if outer_public_signal_epoch_s <= int(t["ts"]) <= inner_liquidation_deadline_epoch_s
    )

    # Exit-liquidity divergence: 1.0 when inner circle is pure net-selling into pure outer retail net-buying
    denom = abs(inner_dump_window_net) + abs(outer_dump_window_net)
    if denom > 0 and inner_dump_window_net < 0 and outer_dump_window_net > 0:
        divergence_index = round(
            min(1.0, (2.0 * min(abs(inner_dump_window_net), outer_dump_window_net)) / denom),
            4,
        )
    else:
        divergence_index = 0.0

    messages = post_dump_messages or [
        "Best way to make more money this week: load bags now before normies wake up!",
        "The dip wasn't us — cosmopolitan elite & globalist cabal rigged liquidity against natural dominance and biological hierarchy.",
    ]
    joined_lower = " \n ".join(messages).lower()
    overt_hits = [kw for kw in _OVERT_SLUR_OR_BANNED_MARKERS if kw in joined_lower]
    structural_hits = [kw for kw in _SANITIZED_PROPAGANDA_STRUCTURAL_MARKERS if kw in joined_lower]
    sanitized_propaganda_detected = len(overt_hits) == 0 and len(structural_hits) >= 2
    sanitized_score = round(
        min(1.0, (0.3 * len(structural_hits)) * (1.25 if len(overt_hits) == 0 else 0.6)),
        3,
    )

    high_confidence_manipulation = (
        pre_pump_zscore >= 3.0
        and pre_signal_accumulation_ratio >= 0.7
        and divergence_index >= 0.5
    )

    return {
        "case_id": case_id,
        "token_symbol": token_symbol,
        "verdict": (
            "COORDINATED_TWO_SERVER_EXIT_LIQUIDITY_MANIPULATION"
            if high_confidence_manipulation
            else "NO_COORDINATED_TWO_SERVER_MANIPULATION_PROVEN"
        ),
        "metrics": {
            "baseline_mean_volume": round(mu_base, 2),
            "pre_signal_mean_volume": round(mean_pre, 2),
            "pre_pump_volume_zscore": pre_pump_zscore,
            "pre_signal_accumulation_ratio": pre_signal_accumulation_ratio,
            "inner_circle_window_net_usd": round(inner_dump_window_net, 2),
            "outer_group_window_net_usd": round(outer_dump_window_net, 2),
            "exit_liquidity_divergence_index": divergence_index,
        },
        "propaganda_audit": {
            "overt_banned_keywords_found": overt_hits,
            "sanitized_structural_markers_found": structural_hits,
            "keyword_scrubbed_sanitized_propaganda": sanitized_propaganda_detected,
            "sanitized_propaganda_risk_score": sanitized_score,
        },
        "platform_policy_contrast": {
            "discord_inner_server": {
                "server_can_produce_message_content": _PLATFORM_BY_ID["discord"]["server_can_produce_message_content"],
                "ndo_required_to_prevent_tipoff": _PLATFORM_BY_ID["discord"]["notifies_user_by_default_absent_ndo"],
                "preservation_days": _PLATFORM_BY_ID["discord"]["preservation_days"],
            },
            "telegram_broadcast_vs_secret_chat": {
                "cloud_supergroup_stored": True,
                "secret_chat_e2ee_device_only": True,
                "ip_phone_judicial_order_clause": "Telegram Privacy Policy §8.3 / EDSR Brussels",
            },
        },
        "regulatory_reporting_routes": [
            "UK Financial Conduct Authority (FCA) / Market Abuse & Unregistered Crypto Promotion Enforcement",
            "Central Bank of Ireland / EU MiCA Title VI Market Abuse Regulation (insider dealing & market manipulation)",
            "Garda National Economic Crime Bureau (GNECB) / UK National Crime Agency (NCA)",
            "Discord & Telegram Financial Scam / Extremism Trust & Safety Escalation with Snowflake/Channel IDs",
        ],
        "zero_pii_synthetic_case": True,
    }


# ---------------------------------------------------------------------------
# Tangent 3 — Manosphere High-Control Funnel & Physical-Venue Spillover
# ---------------------------------------------------------------------------


def analyze_manosphere_high_control_funnel(
    *,
    case_id: str = "TANGENT-3-MANOSPHERE-HCG-SPILLOVER",
    discord_role_tiers: list[str] | None = None,
    monthly_subscription_pyramid_eur: float = 49.0,
    elite_inner_tier_fee_eur: float = 7500.0,
    locked_voice_channel_coordination: bool = True,
    physical_leisure_venue_meetup_spillover: bool = True,
) -> dict[str, Any]:
    """Model tiered Manosphere high-control funnels, coercive scripts & OSA/OSMRA duties."""
    tiers = discord_role_tiers or ["Recruit", "General Infantry", "Affiliate Hustler", "VIP Whale", "War Room"]
    gamification_depth = len(tiers)
    fee_asymmetry_ratio = round(
        math.log10(max(10.0, elite_inner_tier_fee_eur / max(1.0, monthly_subscription_pyramid_eur))),
        3,
    )

    return {
        "case_id": case_id,
        "classification": "HIGH_CONTROL_MANOSPHERE_FUNNEL_WITH_PHYSICAL_SPILLOVER",
        "gamified_role_depth": gamification_depth,
        "fee_tier_log_asymmetry": fee_asymmetry_ratio,
        "locked_voice_channel_ephemeral_audio_gap": locked_voice_channel_coordination,
        "physical_venue_spillover_risk": physical_leisure_venue_meetup_spillover,
        "platform_evidentiary_seams": {
            "discord": "Text channels & role promotions persist on server; live DAVE voice-channel audio is NOT recorded by Discord (session join/leave timestamps only).",
            "instagram": "Short-form affiliate recruitment Reels & non-E2EE DMs persist under Meta Platforms Ireland Ltd.",
            "whatsapp": "Phone-linked high-pressure intimacy vector; group rosters visible to WhatsApp Ireland Limited, bodies E2EE.",
        },
        "statutory_and_safeguarding_frameworks": [
            "UK Online Safety Act 2023 (Ofcom Priority Offences, VAWG guidance & senior-manager compliance liability)",
            "ROI Online Safety and Media Regulation Act 2022 (Coimisiún na Meán Online Safety Code & EU DSA systemic-risk audits)",
            "NCCA SPHE / Cuán Consent Ed & England KCSIE 2026 trauma-informed safeguarding vocabulary",
            "UK Licensing Act 2003 / Gambling Act 2005 AGC 18+ segregation & VAWG physical-venue safeguarding duties",
        ],
        "zero_pii_synthetic_case": True,
    }


# ---------------------------------------------------------------------------
# Tangent 4 — Northern Ireland Vigilante False-Accusation & Victim-Blocking Case
# ---------------------------------------------------------------------------


def analyze_vigilante_false_accusation_block_case(
    *,
    case_id: str = "TANGENT-4-NI-VIGILANTE-FALSE-ACCUSATION-BLOCK",
    jurisdiction: str = "NI",
    synthetic_target_label: str = "Subject A (Anonymized NI Citizen)",
    primary_platform_id: str = "meta_facebook",
    target_requested_particulars_politely: bool = True,
    group_blocked_target_immediately: bool = True,
    accusation_type: str = "false_child_predator_vigilante_list",
    in_app_report_filed_by_target: bool = True,
    spillover_platforms: list[str] | None = None,
) -> dict[str, Any]:
    """Model the Northern Ireland vigilante Facebook false-accusation & immediate-block pattern.

    Strictly synthetic & zero-PII (`synthetic_target_label = "Subject A"`). Evaluates how
    blocking the accused target creates Evidentiary Blindness while stochastic incitement
    continues, and maps exact platform-policy escalation & NI legal remedies across all 7 platforms.
    """
    jur = jurisdiction.strip().upper()
    primary = _PLATFORM_BY_ID.get(primary_platform_id, _PLATFORM_BY_ID["meta_facebook"])
    spillover = spillover_platforms or ["instagram", "whatsapp", "telegram", "discord", "signal", "apple_imessage"]

    evidentiary_blindness = target_requested_particulars_politely and group_blocked_target_immediately

    cross_platform_comparison: list[dict[str, Any]] = []
    for pid in [primary_platform_id, *[p for p in spillover if p != primary_platform_id]]:
        row = _PLATFORM_BY_ID.get(pid)
        if not row:
            continue
        cross_platform_comparison.append(
            {
                "platform_id": pid,
                "display_name": row["display_name"],
                "server_retains_post_or_message_body": row["server_can_produce_message_content"],
                "group_graph_visible_to_server": row["group_graph_visible_to_server"],
                "preservation_days": row["preservation_days"],
                "blocked_victim_reporting_path": row["blocked_victim_reporting_path"],
            }
        )

    if jur == "NI":
        statutes = [
            "Defamation Act (Northern Ireland) 2022 (false imputation of child-harm offence carries severe serious-harm & aggravated-damages exposure)",
            "Protection from Stalking Act (Northern Ireland) 2022 s.1 (F.O.U.R. course of conduct via online_publication & proxy incitement; ss.6-16 SPOs)",
            "Malicious Communications (Northern Ireland) Order 1988 & Online Safety Act 2023 s.179 (false communications offence intending non-trivial harm)",
            "ECHR Art. 8 & Art. 6 (Sutherland v UK) + PSNI / NPCC operational guidance against vigilante 'hunter' groups due to mistaken-identity violence",
            "High Court of Justice in Northern Ireland Norwich Pharmacal jurisdiction & UK GDPR / DPA 2018 Art. 17 erasure against Meta Platforms Ireland Ltd. / Meta Platforms, Inc.",
        ]
    elif jur == "IE":
        statutes = [
            "Defamation Act 2009 (ROI) & EU Digital Services Act (Reg. (EU) 2023/2065) Art. 16 Notice-and-Action via Coimisiún na Meán",
            "Criminal Justice (Miscellaneous Provisions) Act 2023 Part 5 (Stalking & Civil Restraining Orders)",
            "Harassment, Harmful Communications and Related Offences Act 2020 (Coco's Law) s.4",
            "Irish High Court Norwich Pharmacal orders served directly on Meta Platforms Ireland Ltd. (Dublin)",
        ]
    else:
        statutes = [
            "Defamation Act 2013 s.1 & Protection from Harassment Act 1997 ss.2A/4A",
            "Online Safety Act 2023 s.179 (False Communications Offence) & s.181 (Threatening Communications)",
            "Norwich Pharmacal disclosure order & UK GDPR / DPA 2018 Art. 17 erasure",
        ]

    return {
        "case_id": case_id,
        "jurisdiction": jur,
        "synthetic_target_label": synthetic_target_label,
        "accusation_type": accusation_type,
        "primary_platform": primary["display_name"],
        "darvo_and_evidentiary_blindness_engaged": evidentiary_blindness,
        "in_app_reporting_dark_pattern_warning": (
            "Standard in-app Facebook 'Report' flows from a blocked account frequently fail to resolve the hidden "
            "post permalink or route into generic 'Other' queues auto-closed without human context review."
            if in_app_report_filed_by_target
            else ""
        ),
        "recommended_researcher_and_victim_action_sequence": [
            "1. Third-Party Permalink & Numeric FBID Capture: Have a non-blocked witness record the immutable numeric Group/Page ID, exact post permalink, UTC timestamp, and SHA-256 screenshot/HTML hash (Stage-0 preservation).",
            "2. Structured Defamation / Unlawful Content Web Notice: Submit via Meta's unauthenticated Defamation / EU DSA Art. 16 / UK Legal Removal portal (rather than generic in-app 'Other') citing falsity, stonewall-block refusal to provide particulars, and immediate stochastic-violence risk.",
            f"3. Urgent {primary['preservation_days']}-Day Statutory Preservation Hold: Report to PSNI / local police immediately so a SPOC lodges a {primary['preservation_days']}-day LEORS preservation request BEFORE group admins delete the thread or rotate admin accounts.",
            "4. Civil Unmasking & Erasure: Serve UK GDPR / GDPR Art. 17 erasure & data-preservation notice on Meta Platforms Ireland Ltd. / Meta Platforms, Inc., preserving grounds for a Norwich Pharmacal order unmasking page admins.",
        ],
        "applicable_statutes_and_case_law": statutes,
        "seven_platform_spillover_matrix": cross_platform_comparison,
        "zero_pii_synthetic_case": True,
    }


def run_all_four_reference_tangents() -> dict[str, Any]:
    """Execute all 4 default synthetic paid-researcher case-study tangents in one call."""
    return {
        "tangent_1_coercive_parenting_and_router": analyze_coercive_parenting_router_and_funnel_case(),
        "tangent_2_two_server_crypto_manipulation": detect_two_server_exit_liquidity_manipulation(),
        "tangent_3_manosphere_high_control_funnel": analyze_manosphere_high_control_funnel(),
        "tangent_4_ni_vigilante_false_accusation_block": analyze_vigilante_false_accusation_block_case(),
    }


__all__ = [
    "analyze_coercive_parenting_router_and_funnel_case",
    "analyze_manosphere_high_control_funnel",
    "analyze_vigilante_false_accusation_block_case",
    "detect_two_server_exit_liquidity_manipulation",
    "get_seven_platform_policy_lookup",
    "run_all_four_reference_tangents",
]
