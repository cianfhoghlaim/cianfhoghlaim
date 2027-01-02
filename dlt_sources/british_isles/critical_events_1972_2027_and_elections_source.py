"""Offline-first British Isles 1972-2027 Critical Events, EEC/EU Weighted Council Votes,
Multi-Perspective Legislative/Executive/Party Statements, Scientific Public Opinion &
Four-Horizon Upcoming Election Readiness DLT Pipeline.

Covers:
  1. `eu_council_uk_ireland_voting_weights_1973_2020`:
     Quantitative treaty-by-treaty Council of Ministers Qualified Majority Voting (QMV) &
     blocking-minority shares from UK & Ireland's simultaneous 1 Jan 1973 EEC accession
     (`13/58 = 22.41%` combined Council weight, `72.22%` of the 18-vote blocking minority)
     through the Single European Act, Maastricht (1993), Nice, Lisbon Double-Majority,
     and Post-2020 Brexit EU-27.
  2. `british_isles_critical_events_1972_2027`:
     15 milestone constitutional, digital-state (`2011 Cameron PSN VPN`), EU/Brexit/Windsor
     Framework, public-order riot, and Galway/all-island critical-infrastructure ransom &
     disruption events spanning the 1972-1992 EEC baseline and the 1993-2027 34-year arc.
  3. `critical_event_multiperspective_statements`:
     Primary-source-attributed statements across 4 distinct lenses (`legislative_debate`,
     `executive_statement`, `party_position`, `oversight_or_civic_body`) with explicit
     `contested_claim` flags and zero partisan rankings.
  4. `critical_event_public_opinion_and_referendums`:
     Official referendum returns + methodologically disclosed academic/accredited surveys
     (`BES`, `INES`, `NILT`, `BSA`, `Eurobarometer`, `BPC`-standard polls) carrying
     `sample_size_n`, `fieldwork_window`, and `margin_of_error_pct`.
  5. `upcoming_elections_all_perspectives_readiness`:
     All-perspective data-engineering readiness across Liverpool City Council (`May 2027`),
     Northern Ireland Assembly (`<= May 2027`), England Local & UK General (`<= Aug 2029`),
     and Republic of Ireland 35th Dáil (`<= 2030`).

Strict Neutrality & Governance Invariants:
  - Zero partisan scores, ratings, rankings, or endorsements.
  - Executive civil-service/regulator records (`actor_kind='executive_civil_service'`) are
    strictly separated from political party campaign statements (`actor_kind='political_party'`).
  - Public-order and CNI disruption records cite only published parliamentary, policing,
    statutory, and regulator sources (zero non-public personal identifiers).
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt
import duckdb

PUBLIC_CLEARANCE_SCOPE = "PUBLIC"

# ---------------------------------------------------------------------------
# 1. Pre-1993 Joint EEC Accession -> 2020 Post-Brexit Council Voting Weights
# ---------------------------------------------------------------------------

EU_COUNCIL_UK_IRELAND_VOTING_WEIGHTS: tuple[dict[str, Any], ...] = (
    {
        "era_id": "1973_eec_9_accession",
        "treaty_basis": "Treaty of Accession 1972 (effective 1 Jan 1973 — Art. 148 EEC)",
        "effective_year": 1973,
        "member_state_count": 9,
        "voting_rule": "Weighted Council Votes (QMV = 41 / 58; Blocking Minority = 18)",
        "uk_votes_or_pop_pct": 10.0,
        "ie_votes_or_pop_pct": 3.0,
        "council_total_units": 58.0,
        "qmv_threshold_units": 41.0,
        "blocking_minority_units": 18.0,
        "strategic_significance": (
            "Simultaneous accession of the UK (10 votes, co-equal with West Germany, France & Italy) "
            "and Ireland (3 votes) gave the two Common Travel Area states 22.41% of total EEC Council "
            "weight and 72.22% of a blocking minority on day one."
        ),
        "source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ:L:1972:073:TOC",
    },
    {
        "era_id": "1986_sea_eec_12",
        "treaty_basis": "Single European Act 1986 / Iberian Enlargement (EEC-12)",
        "effective_year": 1986,
        "member_state_count": 12,
        "voting_rule": "Weighted Council Votes (QMV = 54 / 76; Blocking Minority = 23)",
        "uk_votes_or_pop_pct": 10.0,
        "ie_votes_or_pop_pct": 3.0,
        "council_total_units": 76.0,
        "qmv_threshold_units": 54.0,
        "blocking_minority_units": 23.0,
        "strategic_significance": (
            "Expanded QMV to complete the 1992 Single Market (championed by UK Commissioner Lord Cockfield "
            "and backed by Dublin); UK + Ireland held 17.11% of Council votes and 56.52% of a blocking minority."
        ),
        "source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:11986U/TXT",
    },
    {
        "era_id": "1993_maastricht_eu_12_to_15",
        "treaty_basis": "Treaty on European Union (Maastricht, effective 1 Nov 1993; EU-15 from 1995)",
        "effective_year": 1993,
        "member_state_count": 15,
        "voting_rule": "Weighted Council Votes (EU-15 QMV = 62 / 87; Blocking Minority = 26)",
        "uk_votes_or_pop_pct": 10.0,
        "ie_votes_or_pop_pct": 3.0,
        "council_total_units": 87.0,
        "qmv_threshold_units": 62.0,
        "blocking_minority_units": 26.0,
        "strategic_significance": (
            "1993 birth-year constitutional transition from EEC to European Union; UK & Ireland retained "
            "14.94% combined weight (50.0% of an EU-15 blocking minority) plus shared CTA border opt-outs."
        ),
        "source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:11992M/TXT",
    },
    {
        "era_id": "2003_nice_treaty_eu_27",
        "treaty_basis": "Treaty of Nice (2001/2003, EU-27 post-2007 enlargement)",
        "effective_year": 2007,
        "member_state_count": 27,
        "voting_rule": "Triple-Majority Nice Weighted Votes (QMV = 255 / 345; Blocking Minority = 91)",
        "uk_votes_or_pop_pct": 29.0,
        "ie_votes_or_pop_pct": 7.0,
        "council_total_units": 345.0,
        "qmv_threshold_units": 255.0,
        "blocking_minority_units": 91.0,
        "strategic_significance": (
            "Re-weighted votes ahead of Central/Eastern European enlargement: UK (29, maximum tier) + "
            "Ireland (7) held 36/345 votes (10.43%) and 39.56% of the 91-vote blocking threshold."
        ),
        "source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:12001C/TXT",
    },
    {
        "era_id": "2014_lisbon_double_majority_eu_28",
        "treaty_basis": "Treaty of Lisbon Art. 16(4) TEU (Double-Majority QMV from 1 Nov 2014, EU-28)",
        "effective_year": 2014,
        "member_state_count": 28,
        "voting_rule": "55% of Member States (16/28) + 65% of EU Population (Blocking Minority = 35% pop across >=4 states)",
        "uk_votes_or_pop_pct": 12.80,
        "ie_votes_or_pop_pct": 0.91,
        "council_total_units": 100.0,
        "qmv_threshold_units": 65.0,
        "blocking_minority_units": 35.0,
        "strategic_significance": (
            "Often omitted in 2016 referendum debate: UK (12.80% EU pop) + Ireland (0.91%) supplied 13.71% "
            "of EU-28 population — 39.17% of the 35% blocking minority — anchoring open-trade, digital-services, "
            "tax-unanimity, and Protocol 21 common-law JHA coalitions alongside Nordic/Dutch states."
        ),
        "source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:12012M/TXT",
    },
    {
        "era_id": "2020_post_brexit_eu_27",
        "treaty_basis": "UK Withdrawal Agreement (effective 31 Jan 2020 — EU-27 Lisbon Double-Majority)",
        "effective_year": 2020,
        "member_state_count": 27,
        "voting_rule": "55% of Member States (15/27) + 65% of EU-27 Population (Blocking Minority = 35% pop)",
        "uk_votes_or_pop_pct": 0.0,
        "ie_votes_or_pop_pct": 1.18,
        "council_total_units": 100.0,
        "qmv_threshold_units": 65.0,
        "blocking_minority_units": 35.0,
        "strategic_significance": (
            "Following UK exit, Westminster lost direct QMV co-legislator status while Ireland (1.18% of EU-27 "
            "population, 3.37% of a population blocking minority) became the largest native English-speaking "
            "common-law EU member, pivoting toward New Hanseatic League / Nordic alliances."
        ),
        "source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:12019W/TXT(02)",
    },
)


# ---------------------------------------------------------------------------
# 2. 15 Critical British Isles Events (1972-1992 Baseline + 1993-2027 34-Yr Arc)
# ---------------------------------------------------------------------------

CRITICAL_EVENTS_1972_2027: tuple[dict[str, Any], ...] = (
    {
        "event_id": "evt_1973_joint_uk_ie_eec_accession",
        "year": 1973,
        "era_window": "pre_1993_eec_foundation",
        "category": "PRE_1993_JOINT_EEC_ACCESSION_AND_WEIGHTED_VOTES",
        "jurisdictions": ["BI_SHARED", "IE", "EN", "NI", "SC", "WL"],
        "title": "Simultaneous UK & Republic of Ireland Accession to the European Communities (1 Jan 1973)",
        "summary": (
            "Following the 1972 Treaty of Accession, Ireland's Third Amendment Referendum (83.1% Yes), "
            "and the UK European Communities Act 1972 (affirmed by 67.2% Yes in the June 1975 UK referendum), "
            "both states entered the EEC together with 13/58 (22.41%) combined Council voting weight."
        ),
        "primary_source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ:L:1972:073:TOC",
        "linked_election_horizons": ["ni_assembly_2027", "uk_general_2029", "roi_dail_2030"],
    },
    {
        "event_id": "evt_1993_maastricht_and_downing_street_declaration",
        "year": 1993,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "CONSTITUTIONAL_TREATY_AND_REFERENDUM",
        "jurisdictions": ["BI_SHARED", "IE", "NI", "EN"],
        "title": "Maastricht Treaty Entry into Force (1 Nov 1993) & Downing Street Declaration (15 Dec 1993)",
        "summary": (
            "Established the European Union Single Market/EMU pillars alongside Prime Minister John Major "
            "and Taoiseach Albert Reynolds's joint Downing Street Declaration setting the self-determination "
            "and consent principles that anchored the Northern Ireland peace process."
        ),
        "primary_source_url": "https://www.gov.ie/en/publication/downing-street-declaration/",
        "linked_election_horizons": ["ni_assembly_2027", "roi_dail_2030"],
    },
    {
        "event_id": "evt_1998_good_friday_agreement_and_devolution",
        "year": 1998,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "CONSTITUTIONAL_TREATY_AND_REFERENDUM",
        "jurisdictions": ["BI_SHARED", "NI", "IE", "SC", "WL", "EN"],
        "title": "Belfast / Good Friday Agreement (10 April 1998) & UK Devolution Settlements",
        "summary": (
            "Approved simultaneously by voters in Northern Ireland (71.1% Yes) and the Republic of Ireland "
            "(94.4% Yes, Nineteenth Amendment), creating Strand 1 Stormont power-sharing, Strand 2 North-South "
            "Ministerial Council, and Strand 3 British-Irish Council alongside Scotland & Wales devolution."
        ),
        "primary_source_url": "https://www.gov.uk/government/publications/the-belfast-agreement",
        "linked_election_horizons": ["ni_assembly_2027", "uk_general_2029", "roi_dail_2030"],
    },
    {
        "event_id": "evt_2008_2009_ireland_lisbon_referendums_and_protocol",
        "year": 2009,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "CONSTITUTIONAL_TREATY_AND_REFERENDUM",
        "jurisdictions": ["IE", "BI_SHARED"],
        "title": "Republic of Ireland Lisbon I Rejection (2008), Binding EU Legal Guarantees & Lisbon II Approval (2009)",
        "summary": (
            "Irish voters rejected Lisbon I (53.4% No, June 2008) over taxation, military neutrality, and "
            "commissioner representation; after securing the June 2009 European Council Legal Guarantees "
            "(codified as primary EU Treaty Protocol in OJ L 60, 2013), voters passed Lisbon II (67.1% Yes, Oct 2009)."
        ),
        "primary_source_url": "https://eur-lex.europa.eu/eli/prot/2013/106/oj/eng",
        "linked_election_horizons": ["roi_dail_2030"],
    },
    {
        "event_id": "evt_2010_2013_financial_crisis_troika_and_uk_austerity",
        "year": 2010,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "CONSTITUTIONAL_TREATY_AND_REFERENDUM",
        "jurisdictions": ["IE", "EN", "NI"],
        "title": "Post-2008 Banking Crisis: ROI EU-IMF-ECB Troika Programme (2010-2013) & UK Local-Grant Restructuring",
        "summary": (
            "Ireland entered the €67.5B EU-IMF programme (including a £3.22B bilateral UK Treasury loan) "
            "reshaping Irish party competition, while post-2010 UK Revenue Support Grant reductions reshaped "
            "municipal budgets in northern English cities including Liverpool City Council."
        ),
        "primary_source_url": "https://www.oireachtas.ie/en/debates/",
        "linked_election_horizons": ["liverpool_council_2027", "uk_general_2029", "roi_dail_2030"],
    },
    {
        "event_id": "evt_2011_cameron_public_services_network_vpn",
        "year": 2011,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "STATE_DIGITAL_AND_NETWORK_INFRASTRUCTURE",
        "jurisdictions": ["EN", "NI", "SC", "WL"],
        "title": "David Cameron Cabinet Office Initiation of the UK Public Services Network (PSN / PSN-P VPN, 2011-2012)",
        "summary": (
            "Launched under the Cameron Coalition Cabinet Office ICT Strategy alongside GDS (GOV.UK) to unify "
            "fragmented Whitehall, local-council (GCSx), policing (PNN/PSN-P), and Northern Ireland (NICS/PSNI) "
            "extranets over an accredited encrypted MPLS/IPsec 'network of networks' core — now transitioning to NCSC Internet-First Zero-Trust."
        ),
        "primary_source_url": "https://www.gov.uk/guidance/public-services-network-psn-compliance",
        "linked_election_horizons": ["liverpool_council_2027", "ni_assembly_2027", "uk_general_2029"],
    },
    {
        "event_id": "evt_2014_scottish_independence_referendum",
        "year": 2014,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "CONSTITUTIONAL_TREATY_AND_REFERENDUM",
        "jurisdictions": ["SC", "EN", "NI", "WL"],
        "title": "Scottish Independence Referendum (18 September 2014 — 55.3% No / 44.7% Yes, 84.6% Turnout)",
        "summary": (
            "Conducted under the Edinburgh Agreement (s.30 Order), reshaping UK-wide constitutional, Barnett "
            "fiscal-formula, and English-devolution (EVEL / Metro Mayors) debates."
        ),
        "primary_source_url": "https://commonslibrary.parliament.uk/",
        "linked_election_horizons": ["uk_general_2029", "ni_assembly_2027"],
    },
    {
        "event_id": "evt_2016_uk_eu_brexit_referendum_and_ni_liverpool_remain",
        "year": 2016,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "CONSTITUTIONAL_TREATY_AND_REFERENDUM",
        "jurisdictions": ["EN", "NI", "SC", "WL", "IE"],
        "title": "UK EU Membership Referendum (23 June 2016): UK 51.9% Leave vs Northern Ireland 55.8% & Liverpool 58.2% Remain",
        "summary": (
            "While the UK overall voted 51.89% Leave to 48.11% Remain (England 53.4% Leave, Wales 52.5% Leave), "
            "Northern Ireland voted 55.78% Remain, Scotland voted 62.00% Remain, and Liverpool voted 58.19% Remain — "
            "triggering the Irish land-border, customs, and Council-voting realignment."
        ),
        "primary_source_url": "https://search.electoralcommission.org.uk/",
        "linked_election_horizons": ["liverpool_council_2027", "ni_assembly_2027", "uk_general_2029", "roi_dail_2030"],
    },
    {
        "event_id": "evt_2020_2024_ni_protocol_windsor_framework_and_stormont_return",
        "year": 2023,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "CONSTITUTIONAL_TREATY_AND_REFERENDUM",
        "jurisdictions": ["NI", "EN", "IE", "BI_SHARED"],
        "title": "Ireland/NI Protocol (2020), Windsor Framework & Stormont Brake (Feb 2023) & Executive Restoration (Feb 2024)",
        "summary": (
            "Reformed post-Brexit NI dual-market goods rules via Green/Red Lanes, VAT/state-aid adjustments, "
            "the Democratic Scrutiny Committee & Stormont Brake (CP 806), and the Jan 2024 'Safeguarding the Union' "
            "Command Paper restoring the four-party Stormont Executive."
        ),
        "primary_source_url": "https://www.gov.uk/government/publications/the-windsor-framework",
        "linked_election_horizons": ["ni_assembly_2027", "uk_general_2029", "roi_dail_2030"],
    },
    {
        "event_id": "evt_2021_2024_liverpool_caller_inspection_and_64_ward_reform",
        "year": 2023,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "CONSTITUTIONAL_TREATY_AND_REFERENDUM",
        "jurisdictions": ["EN"],
        "title": "Liverpool Best Value Inspection (2021), Abolition of Mayoralty & 64-Ward LGBCE Reform (2023-2024)",
        "summary": (
            "Following the March 2021 Max Caller inspection and temporary MHCLG Commissioners oversight (concluded "
            "June 2024), Liverpool transitioned back to a Leader & Cabinet model across 64 new LGBCE wards (85 seats) ahead of May 2027."
        ),
        "primary_source_url": "https://councillors.liverpool.gov.uk/",
        "linked_election_horizons": ["liverpool_council_2027", "uk_general_2029"],
    },
    {
        "event_id": "evt_2023_2026_roi_public_order_and_dublin_riot_inquiries",
        "year": 2023,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "PUBLIC_ORDER_AND_CIVIC_DISORDER",
        "jurisdictions": ["IE"],
        "title": "Republic of Ireland Public-Order Inquiries: Nov 2023 Dublin Riot & 2024-2026 Accommodation/Policing Debates",
        "summary": (
            "Examined in Oireachtas Justice Committee hearings and Policing Authority / Garda reviews covering "
            "public-order policing equipment, body-worn cameras (Recording Devices Act 2023), online incitement "
            "enforcement (Coimisiún na Meán), local consultation on accommodation, and community safety."
        ),
        "primary_source_url": "https://www.oireachtas.ie/en/debates/",
        "linked_election_horizons": ["roi_dail_2030"],
    },
    {
        "event_id": "evt_2024_2026_uk_ni_summer_disorder_and_parliamentary_reviews",
        "year": 2024,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "PUBLIC_ORDER_AND_CIVIC_DISORDER",
        "jurisdictions": ["EN", "NI"],
        "title": "July-August 2024 Merseyside/Liverpool, England & Belfast Disorder and HMICFRS / Home Affairs Reviews",
        "summary": (
            "Documented by HMICFRS, the House of Commons Home Affairs Committee, Merseyside Police, and PSNI "
            "reviews addressing rapid viral misinformation following the Southport attack, violent disorder in "
            "Walton/Liverpool, towns across England, and Belfast, criminal-justice sentencing, and community cohesion funding."
        ),
        "primary_source_url": "https://hansard.parliament.uk/",
        "linked_election_horizons": ["liverpool_council_2027", "ni_assembly_2027", "uk_general_2029"],
    },
    {
        "event_id": "evt_2021_2026_galway_and_roi_critical_infrastructure_ransom_and_disruption",
        "year": 2026,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "CRITICAL_INFRASTRUCTURE_RANSOM_AND_DISRUPTION",
        "jurisdictions": ["IE", "BI_SHARED"],
        "title": "Galway & All-Island Critical-Infrastructure Extortion, Cyber Ransomware & Physical Disruption Debates",
        "summary": (
            "Spans cyber-extortion against public/medical infrastructure (2021 HSE Conti ransomware; 2026 Cork "
            "Stryker Handala wiper) alongside physical interference, sabotage, or ransom-style blockades affecting "
            "water (Uisce Éireann), grid/substations (EirGrid), 5G/telecom masts (ComReg), data centres, and "
            "arterial corridors in Galway and nationwide — contrasting constitutional peaceful protest (Art. 40.6.1°) "
            "against Criminal Damage Act 1991, Communications Regulation Act 2023, and EU CER / NIS2 offences."
        ),
        "primary_source_url": "https://www.gov.ie/en/news/",
        "linked_election_horizons": ["roi_dail_2030", "ni_assembly_2027"],
    },
    {
        "event_id": "evt_2025_2026_uk_ireland_summits_liverpool_and_cork",
        "year": 2026,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "STATE_DIGITAL_AND_NETWORK_INFRASTRUCTURE",
        "jurisdictions": ["BI_SHARED", "EN", "IE", "NI"],
        "title": "UK-Ireland 2030 Summits (Liverpool March 2025 & Cork March 2026): ~£1B Energy/Telecom Pact & Subsea MoU",
        "summary": (
            "Institutionalized annual Starmer-Martin bilateral summits launching a refreshed Defence & Subsea "
            "Cable MoU, ~£937M-£1B+ energy/interconnector and AI/cloud investments, and cross-border policing/cyber coordination."
        ),
        "primary_source_url": "https://www.gov.uk/government/publications/uk-ireland-2030-joint-statement",
        "linked_election_horizons": ["liverpool_council_2027", "ni_assembly_2027", "uk_general_2029", "roi_dail_2030"],
    },
    {
        "event_id": "evt_2024_2025_uk_and_roi_general_election_baselines",
        "year": 2024,
        "era_window": "1993_2027_thirty_year_arc",
        "category": "CONSTITUTIONAL_TREATY_AND_REFERENDUM",
        "jurisdictions": ["EN", "IE", "NI", "SC", "WL"],
        "title": "2024 UK General Election (July 2024) & 34th Dáil General Election (Nov 2024) Multi-Party Fragmentation Baselines",
        "summary": (
            "Established the electoral baselines entering the 2027-2030 cycle: a five-party vote-share landscape in "
            "England/UK (Labour, Conservative, Reform UK, Liberal Democrats, Greens) and a multi-pillar 174-TD Dáil "
            "in Ireland (Fianna Fáil, Sinn Féin, Fine Gael, Social Democrats, Labour, Independent Ireland, Greens, Aontú, PBP, Independents)."
        ),
        "primary_source_url": "https://www.electoralcommission.ie/",
        "linked_election_horizons": ["liverpool_council_2027", "ni_assembly_2027", "uk_general_2029", "roi_dail_2030"],
    },
)


# ---------------------------------------------------------------------------
# 3. Balanced Multi-Perspective Primary Statements (4 Mandatory Lenses)
# ---------------------------------------------------------------------------

CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS: tuple[dict[str, Any], ...] = (
    # Pre-1993 EEC & Brexit Council Weighting perspectives
    {
        "statement_id": "stmt_eec_1973_joint_leverage_exec",
        "event_id": "evt_1973_joint_uk_ie_eec_accession",
        "source_lens": "executive_statement",
        "actor_kind": "executive_civil_service",
        "speaker_or_body": "Treaty of Accession 1972 Art. 148 EEC & DFA Ireland White Paper",
        "jurisdiction": "BI_SHARED",
        "perspective_summary": (
            "Codified 10 weighted Council votes for the UK and 3 for Ireland (13/58 = 22.41%), enabling "
            "joint accession while preserving the Common Travel Area."
        ),
        "contested_claim": False,
        "source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ:L:1972:073:TOC",
    },
    {
        "statement_id": "stmt_brexit_2016_leave_sovereignty_perspective",
        "event_id": "evt_2016_uk_eu_brexit_referendum_and_ni_liverpool_remain",
        "source_lens": "party_position",
        "actor_kind": "political_party",
        "speaker_or_body": "UK Leave Campaign / Conservative Leave MPs & Reform/UKIP",
        "jurisdiction": "EN",
        "perspective_summary": (
            "Argued in Commons debates that QMV expansion since Maastricht/Lisbon eroded Westminster "
            "parliamentary sovereignty, border policy control, and independent trade-treaty authority."
        ),
        "contested_claim": True,
        "source_url": "https://hansard.parliament.uk/",
    },
    {
        "statement_id": "stmt_brexit_2016_remain_council_weight_perspective",
        "event_id": "evt_2016_uk_eu_brexit_referendum_and_ni_liverpool_remain",
        "source_lens": "legislative_debate",
        "actor_kind": "political_party",
        "speaker_or_body": "Cross-Party Remain MPs / NI Remain Parties (SF, SDLP, Alliance, UUP) & Oireachtas EU Committee",
        "jurisdiction": "BI_SHARED",
        "perspective_summary": (
            "Highlighted Northern Ireland's 55.8% and Liverpool's 58.2% Remain votes, warning that leaving "
            "forfeited UK-Irish 13.7% double-majority blocking leverage over single-market rules while creating Irish Sea/land-border friction."
        ),
        "contested_claim": True,
        "source_url": "https://commonslibrary.parliament.uk/",
    },
    # Lisbon I & II perspectives
    {
        "statement_id": "stmt_lisbon_2008_no_sovereignty_concern",
        "event_id": "evt_2008_2009_ireland_lisbon_referendums_and_protocol",
        "source_lens": "party_position",
        "actor_kind": "political_party",
        "speaker_or_body": "2008 Dáil No-Campaign Speakers (Sinn Féin, Socialist/PBP & Civic No Groups)",
        "jurisdiction": "IE",
        "perspective_summary": (
            "Contended in Dáil debates that Lisbon I risked Ireland's permanent Commissioner, corporate-tax "
            "autonomy, worker protections, and military neutrality."
        ),
        "contested_claim": True,
        "source_url": "https://www.oireachtas.ie/en/debates/",
    },
    {
        "statement_id": "stmt_lisbon_2009_protocol_yes_guarantee",
        "event_id": "evt_2008_2009_ireland_lisbon_referendums_and_protocol",
        "source_lens": "executive_statement",
        "actor_kind": "executive_civil_service",
        "speaker_or_body": "European Council Decision (June 2009) & Irish Protocol (OJ L 60, 2013)",
        "jurisdiction": "IE",
        "perspective_summary": (
            "Bound all EU states in primary Treaty law that Lisbon makes zero change to EU taxation competence, "
            "Irish constitutional protections, or Ireland's traditional policy of military neutrality, retaining one Commissioner per state."
        ),
        "contested_claim": False,
        "source_url": "https://eur-lex.europa.eu/eli/prot/2013/106/oj/eng",
    },
    # Cameron PSN VPN perspectives
    {
        "statement_id": "stmt_psn_2011_cabinet_office_launch",
        "event_id": "evt_2011_cameron_public_services_network_vpn",
        "source_lens": "executive_statement",
        "actor_kind": "executive_civil_service",
        "speaker_or_body": "UK Cabinet Office & NCSC PSN Guidance",
        "jurisdiction": "EN",
        "perspective_summary": (
            "Consolidated duplicated government WAN contracts into an accredited encrypted IPsec/MPLS VPN "
            "fabric connecting central departments, councils, policing, and Northern Ireland agencies, before "
            "NCSC recommended migrating to zero-trust internet-first controls."
        ),
        "contested_claim": False,
        "source_url": "https://www.gov.uk/guidance/public-services-network-psn-compliance",
    },
    # Windsor Framework multi-party NI perspectives
    {
        "statement_id": "stmt_windsor_2023_unionist_scrutiny",
        "event_id": "evt_2020_2024_ni_protocol_windsor_framework_and_stormont_return",
        "source_lens": "legislative_debate",
        "actor_kind": "political_party",
        "speaker_or_body": "Stormont Unionist Perspectives (DUP 'Safeguarding the Union' vs TUV Opposition)",
        "jurisdiction": "NI",
        "perspective_summary": (
            "DUP backed the Jan 2024 UK Internal Market / Green-Lane reforms to restore Stormont while "
            "continuing to press on EU law applicability; TUV opposed the Framework as retaining an Irish Sea regulatory border."
        ),
        "contested_claim": True,
        "source_url": "https://aims.niassembly.gov.uk/officialreport/officialreport.aspx",
    },
    {
        "statement_id": "stmt_windsor_2023_nationalist_and_alliance_view",
        "event_id": "evt_2020_2024_ni_protocol_windsor_framework_and_stormont_return",
        "source_lens": "legislative_debate",
        "actor_kind": "political_party",
        "speaker_or_body": "Stormont Nationalist & Cross-Community Perspectives (Sinn Féin, SDLP & Alliance)",
        "jurisdiction": "NI",
        "perspective_summary": (
            "Emphasised protecting the all-island economy, avoiding any North-South land border, leveraging "
            "dual UK-EU market access for NI manufacturers, and reforming Stormont institutional stability."
        ),
        "contested_claim": True,
        "source_url": "https://aims.niassembly.gov.uk/officialreport/officialreport.aspx",
    },
    # Public-order riots & Galway/ROI Critical-Infrastructure Ransom perspectives
    {
        "statement_id": "stmt_riots_2024_policing_and_select_committee",
        "event_id": "evt_2024_2026_uk_ni_summer_disorder_and_parliamentary_reviews",
        "source_lens": "oversight_or_civic_body",
        "actor_kind": "executive_civil_service",
        "speaker_or_body": "House of Commons Home Affairs Committee, HMICFRS & PSNI Public-Order Reviews",
        "jurisdiction": "EN",
        "perspective_summary": (
            "Documented mutual-aid policing surge demands, rapid online rumour amplification, swift criminal "
            "charging of violent rioters, and parallel multi-party debates over migration policy, deprivation, and platform duties."
        ),
        "contested_claim": False,
        "source_url": "https://hansard.parliament.uk/",
    },
    {
        "statement_id": "stmt_galway_roi_cni_ransom_statutory_boundary",
        "event_id": "evt_2021_2026_galway_and_roi_critical_infrastructure_ransom_and_disruption",
        "source_lens": "executive_statement",
        "actor_kind": "executive_civil_service",
        "speaker_or_body": "Oireachtas Statute Book, NCSC-IE & CRU / ComReg Critical-Infrastructure Mandates",
        "jurisdiction": "IE",
        "perspective_summary": (
            "Distinguishes peaceful assembly protected by Bunreacht Art. 40.6.1° from unlawful criminal damage, "
            "extortion, ransomware, or physical obstruction holding water, grid, telecom-mast, or data-centre "
            "infrastructure to ransom under the Criminal Damage Act 1991, Communications Regulation Act 2023, and EU CER/NIS2."
        ),
        "contested_claim": False,
        "source_url": "https://www.oireachtas.ie/en/debates/",
    },
    {
        "statement_id": "stmt_galway_roi_cni_multi_party_and_civil_liberties_debate",
        "event_id": "evt_2021_2026_galway_and_roi_critical_infrastructure_ransom_and_disruption",
        "source_lens": "legislative_debate",
        "actor_kind": "political_party",
        "speaker_or_body": "Dáil Éireann & Galway Council Multi-Party & Civil-Liberties Contributions",
        "jurisdiction": "IE",
        "perspective_summary": (
            "Captures contrasting Dáil & council positions: government/security emphasis on protecting essential "
            "Galway/national utilities and energy security vs opposition & civil-liberties scrutiny of data-centre "
            "grid demand (21%+ CSO metered power), regional balanced development, and proportionate protest policing."
        ),
        "contested_claim": True,
        "source_url": "https://www.galwaycity.ie/",
    },
)


# ---------------------------------------------------------------------------
# 4. Official Referendum Counts & Methodologically Disclosed Public Opinion
# ---------------------------------------------------------------------------

CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS: tuple[dict[str, Any], ...] = (
    {
        "observation_id": "op_1972_ie_eec_referendum_official",
        "event_id": "evt_1973_joint_uk_ie_eec_accession",
        "jurisdiction": "IE",
        "instrument_type": "official_referendum_count",
        "organization_or_study": "Returning Officer / Dept. of Housing & Local Gov Ireland (Third Amendment)",
        "fieldwork_window": "1972-05-10",
        "sample_size_n": 1264278,
        "margin_of_error_pct": 0.0,
        "sampling_method": "full_electorate_ballot_70_9pct_turnout",
        "bpc_or_academic_accredited": True,
        "headline_metrics": {"yes_pct": 83.10, "no_pct": 16.90, "turnout_pct": 70.88},
        "source_url": "https://www.electoralcommission.ie/",
    },
    {
        "observation_id": "op_1975_uk_ec_referendum_official",
        "event_id": "evt_1973_joint_uk_ie_eec_accession",
        "jurisdiction": "EN",
        "instrument_type": "official_referendum_count",
        "organization_or_study": "House of Commons Library Official 1975 EC Referendum Certified Totals",
        "fieldwork_window": "1975-06-05",
        "sample_size_n": 25903194,
        "margin_of_error_pct": 0.0,
        "sampling_method": "full_electorate_ballot_64_6pct_turnout",
        "bpc_or_academic_accredited": True,
        "headline_metrics": {"yes_remain_pct": 67.23, "no_leave_pct": 32.77, "ni_yes_pct": 52.14},
        "source_url": "https://commonslibrary.parliament.uk/",
    },
    {
        "observation_id": "op_2008_2009_ie_lisbon_1_and_2_official_and_eurobarometer",
        "event_id": "evt_2008_2009_ireland_lisbon_referendums_and_protocol",
        "jurisdiction": "IE",
        "instrument_type": "official_referendum_plus_post_vote_academic_survey",
        "organization_or_study": "Irish Referendum Returning Officer + Flash Eurobarometer 245 / 284 (Ireland)",
        "fieldwork_window": "2008-06-12 to 2009-10-02",
        "sample_size_n": 2002,
        "margin_of_error_pct": 2.2,
        "sampling_method": "certified_ballot_plus_probability_telephone_survey",
        "bpc_or_academic_accredited": True,
        "headline_metrics": {
            "lisbon_1_2008_no_pct": 53.40,
            "lisbon_2_2009_yes_pct": 67.13,
            "cited_legal_guarantees_and_economic_context": True,
        },
        "source_url": "https://europa.eu/eurobarometer/screen/home",
    },
    {
        "observation_id": "op_2016_brexit_uk_ni_scotland_liverpool_official",
        "event_id": "evt_2016_uk_eu_brexit_referendum_and_ni_liverpool_remain",
        "jurisdiction": "BI_SHARED",
        "instrument_type": "official_referendum_count",
        "organization_or_study": "UK Electoral Commission Certified 2016 EU Referendum Count",
        "fieldwork_window": "2016-06-23",
        "sample_size_n": 33577342,
        "margin_of_error_pct": 0.0,
        "sampling_method": "full_electorate_ballot_72_2pct_turnout",
        "bpc_or_academic_accredited": True,
        "headline_metrics": {
            "uk_leave_pct": 51.89,
            "england_leave_pct": 53.38,
            "northern_ireland_remain_pct": 55.78,
            "scotland_remain_pct": 62.00,
            "liverpool_remain_pct": 58.19,
        },
        "source_url": "https://search.electoralcommission.org.uk/",
    },
    {
        "observation_id": "op_nilt_windsor_framework_and_constitutional_attitudes",
        "event_id": "evt_2020_2024_ni_protocol_windsor_framework_and_stormont_return",
        "jurisdiction": "NI",
        "instrument_type": "academic_probability_social_survey",
        "organization_or_study": "Northern Ireland Life and Times Survey (NILT — ARK QUB & Ulster University)",
        "fieldwork_window": "2024-09-01 to 2025-12-15",
        "sample_size_n": 1200,
        "margin_of_error_pct": 2.8,
        "sampling_method": "stratified_random_address_probability_sample",
        "bpc_or_academic_accredited": True,
        "headline_metrics": {
            "tracks_unionist_nationalist_and_neither_cohorts": True,
            "top_voter_salience_issues": ["nhs_waiting_lists", "cost_of_living", "stormont_stability", "windsor_framework_trade"],
        },
        "source_url": "https://www.ark.ac.uk/nilt/",
    },
    {
        "observation_id": "op_bes_and_ines_2024_2026_issue_salience",
        "event_id": "evt_2024_2025_uk_and_roi_general_election_baselines",
        "jurisdiction": "BI_SHARED",
        "instrument_type": "academic_election_panel_and_bpc_disclosed_series",
        "organization_or_study": "British Election Study (BES) + Irish National Election Study (INES) + NatCen BSA",
        "fieldwork_window": "2024-07-04 to 2026-12-01",
        "sample_size_n": 30000,
        "margin_of_error_pct": 1.0,
        "sampling_method": "multi_wave_panel_and_random_probability_post_election_study",
        "bpc_or_academic_accredited": True,
        "headline_metrics": {
            "uk_top_salience": ["cost_of_living_economy", "nhs_social_care", "immigration_borders", "housing_crime"],
            "roi_top_salience": ["housing_supply_rents", "cost_of_living", "healthcare_capacity", "infrastructure_migration"],
        },
        "source_url": "https://www.britishelectionstudy.com/",
    },
)


# ---------------------------------------------------------------------------
# 5. Four-Horizon Upcoming Election All-Perspective Data-Engineering Matrix
# ---------------------------------------------------------------------------

UPCOMING_ELECTIONS_ALL_PERSPECTIVES_READINESS: tuple[dict[str, Any], ...] = (
    {
        "election_horizon_id": "liverpool_council_2027",
        "title": "Liverpool City Council All-Out Local Election",
        "jurisdiction": "EN",
        "expected_date_or_ceiling": "2027-05-06",
        "electoral_system_and_math": "64 LGBCE Wards / 85 Councillors (1-, 2- & 3-member plurality FPTP; all-out 4-year cycle)",
        "contesting_parties_all_perspectives": [
            "liverpool-labour",
            "liverpool-lib-dems",
            "green-party-ew",
            "liverpool-community-ind",
            "liberal-party",
            "conservative-uk",
            "reform-uk",
        ],
        "legislative_and_official_sources": [
            "leg.docs.liverpool-council-moderngov",
            "leg.docs.uk-hansard",
            "api.uk-electoral-commission",
        ],
        "public_opinion_and_census_sources": [
            "opinion.docs.british-election-study",
            "opinion.docs.natcen-british-social-attitudes",
            "opinion.docs.british-polling-council",
        ],
        "linked_historical_event_ids": [
            "evt_2010_2013_financial_crisis_troika_and_uk_austerity",
            "evt_2016_uk_eu_brexit_referendum_and_ni_liverpool_remain",
            "evt_2021_2024_liverpool_caller_inspection_and_64_ward_reform",
            "evt_2024_2026_uk_ni_summer_disorder_and_parliamentary_reviews",
        ],
    },
    {
        "election_horizon_id": "ni_assembly_2027",
        "title": "Northern Ireland Assembly (& 11 Local Councils) Election",
        "jurisdiction": "NI",
        "expected_date_or_ceiling": "2027-05-06",
        "electoral_system_and_math": "18 Constituencies x 5 MLAs = 90 Seats (PR-STV Droop Quota: floor(V / 6) + 1; d'Hondt Executive + Official Opposition)",
        "contesting_parties_all_perspectives": [
            "sinn-fein-ni",
            "dup",
            "alliance-ni",
            "uup",
            "sdlp",
            "tuv",
            "green-party-ni",
            "pbp-solidarity",
        ],
        "legislative_and_official_sources": [
            "leg.youtube.ni-assembly",
            "leg.docs.ni-assembly-hansard",
            "reg.docs.ni-eoni",
            "api.uk-electoral-commission",
        ],
        "public_opinion_and_census_sources": [
            "opinion.docs.ni-life-and-times",
            "opinion.docs.british-polling-council",
        ],
        "linked_historical_event_ids": [
            "evt_1973_joint_uk_ie_eec_accession",
            "evt_1998_good_friday_agreement_and_devolution",
            "evt_2016_uk_eu_brexit_referendum_and_ni_liverpool_remain",
            "evt_2020_2024_ni_protocol_windsor_framework_and_stormont_return",
            "evt_2024_2026_uk_ni_summer_disorder_and_parliamentary_reviews",
        ],
    },
    {
        "election_horizon_id": "uk_general_2029",
        "title": "England Local/Mayoral Cycles (2027-2028) & Next UK General Election",
        "jurisdiction": "EN",
        "expected_date_or_ceiling": "2029-08-15",
        "electoral_system_and_math": "543 England Constituencies / 650 UK House of Commons MPs (Single-Member FPTP) + English Metro Mayors & Councils",
        "contesting_parties_all_perspectives": [
            "labour-uk",
            "conservative-uk",
            "reform-uk",
            "liberal-democrats-uk",
            "green-party-ew",
            "snp",
            "plaid-cymru",
        ],
        "legislative_and_official_sources": [
            "leg.youtube.uk-parliament",
            "leg.docs.uk-hansard",
            "leg.blog.uk-commons-library",
            "api.uk-electoral-commission",
        ],
        "public_opinion_and_census_sources": [
            "opinion.docs.british-election-study",
            "opinion.docs.natcen-british-social-attitudes",
            "opinion.docs.british-polling-council",
        ],
        "linked_historical_event_ids": [
            "evt_1973_joint_uk_ie_eec_accession",
            "evt_2011_cameron_public_services_network_vpn",
            "evt_2014_scottish_independence_referendum",
            "evt_2016_uk_eu_brexit_referendum_and_ni_liverpool_remain",
            "evt_2024_2026_uk_ni_summer_disorder_and_parliamentary_reviews",
            "evt_2025_2026_uk_ireland_summits_liverpool_and_cork",
        ],
    },
    {
        "election_horizon_id": "roi_dail_2030",
        "title": "Republic of Ireland Next General Election (35th Dáil Éireann)",
        "jurisdiction": "IE",
        "expected_date_or_ceiling": "2030-01-29",
        "electoral_system_and_math": "43 Multi-Seat Constituencies / 174+ TDs (PR-STV Droop Quota: floor(V / (S + 1)) + 1; bilingual EN/GA Oireachtas corpus)",
        "contesting_parties_all_perspectives": [
            "fianna-fail",
            "fine-gael",
            "sinn-fein-roi",
            "social-democrats",
            "labour-roi",
            "green-party-ie",
            "independent-ireland",
            "aontu",
            "pbp-solidarity",
            "100-redress",
        ],
        "legislative_and_official_sources": [
            "leg.youtube.oireachtas-tv",
            "leg.docs.oireachtas-debates-api",
            "leg.docs.galway-city-council",
            "reg.docs.ie-electoral-commission",
        ],
        "public_opinion_and_census_sources": [
            "opinion.docs.irish-national-election-study",
            "opinion.docs.eurobarometer",
        ],
        "linked_historical_event_ids": [
            "evt_1973_joint_uk_ie_eec_accession",
            "evt_2008_2009_ireland_lisbon_referendums_and_protocol",
            "evt_2010_2013_financial_crisis_troika_and_uk_austerity",
            "evt_2016_uk_eu_brexit_referendum_and_ni_liverpool_remain",
            "evt_2023_2026_roi_public_order_and_dublin_riot_inquiries",
            "evt_2021_2026_galway_and_roi_critical_infrastructure_ransom_and_disruption",
            "evt_2025_2026_uk_ireland_summits_liverpool_and_cork",
        ],
    },
)


def _sha256_record(payload: dict[str, Any]) -> str:
    canonical = repr(sorted(payload.items())).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def compute_uk_ireland_council_voting_trajectory() -> list[dict[str, Any]]:
    """Compute exact UK, Ireland, and combined CTA Council share & blocking-minority fractions."""
    now = datetime.now(UTC).isoformat()
    rows: list[dict[str, Any]] = []
    for item in EU_COUNCIL_UK_IRELAND_VOTING_WEIGHTS:
        uk_v = float(item["uk_votes_or_pop_pct"])
        ie_v = float(item["ie_votes_or_pop_pct"])
        total = float(item["council_total_units"])
        block = float(item["blocking_minority_units"])
        combined = round(uk_v + ie_v, 4)
        uk_share_pct = round((uk_v / total) * 100.0, 2)
        ie_share_pct = round((ie_v / total) * 100.0, 2)
        combined_share_pct = round((combined / total) * 100.0, 2)
        blocking_share_pct = round((combined / block) * 100.0, 2) if block > 0 else 0.0
        row = {
            **item,
            "combined_uk_ie_units": combined,
            "uk_council_share_pct": uk_share_pct,
            "ie_council_share_pct": ie_share_pct,
            "combined_uk_ie_council_share_pct": combined_share_pct,
            "combined_share_of_blocking_minority_pct": blocking_share_pct,
            "clearance_scope": PUBLIC_CLEARANCE_SCOPE,
            "ingested_at_utc": now,
        }
        row["record_sha256"] = _sha256_record(row)
        rows.append(row)
    return rows


def evaluate_all_perspective_event_and_election_balance() -> dict[str, Any]:
    """Audit perspective diversity (Shannon entropy across lenses) & 4-election party coverage."""
    lens_counts: dict[str, int] = {}
    for stmt in CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS:
        lens = str(stmt["source_lens"])
        lens_counts[lens] = lens_counts.get(lens, 0) + 1

    total_stmt = sum(lens_counts.values())
    shannon_nats = 0.0
    for count in lens_counts.values():
        if count > 0 and total_stmt > 0:
            p = count / float(total_stmt)
            shannon_nats -= p * math.log(p)

    max_nats = math.log(len(lens_counts)) if len(lens_counts) > 1 else 1.0
    norm_entropy = round(shannon_nats / max_nats, 4) if max_nats > 0 else 0.0

    weights = compute_uk_ireland_council_voting_trajectory()
    w_1973 = next(r for r in weights if r["era_id"] == "1973_eec_9_accession")
    w_2014 = next(r for r in weights if r["era_id"] == "2014_lisbon_double_majority_eu_28")
    w_2020 = next(r for r in weights if r["era_id"] == "2020_post_brexit_eu_27")

    return {
        "critical_event_count": len(CRITICAL_EVENTS_1972_2027),
        "pre_1993_baseline_events": sum(1 for e in CRITICAL_EVENTS_1972_2027 if e["year"] < 1993),
        "since_1993_arc_events": sum(1 for e in CRITICAL_EVENTS_1972_2027 if e["year"] >= 1993),
        "statement_count": total_stmt,
        "source_lens_counts": lens_counts,
        "source_lens_shannon_entropy_nats": round(shannon_nats, 4),
        "source_lens_normalized_balance": norm_entropy,
        "public_opinion_benchmark_count": len(CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS),
        "all_surveys_methodologically_disclosed": all(
            int(r["sample_size_n"]) > 0 and r["bpc_or_academic_accredited"] is True
            for r in CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS
        ),
        "eec_1973_uk_ie_combined_share_pct": w_1973["combined_uk_ie_council_share_pct"],
        "eec_1973_share_of_blocking_minority_pct": w_1973["combined_share_of_blocking_minority_pct"],
        "lisbon_2014_share_of_blocking_minority_pct": w_2014["combined_share_of_blocking_minority_pct"],
        "post_brexit_2020_ie_only_share_of_blocking_minority_pct": w_2020["combined_share_of_blocking_minority_pct"],
        "upcoming_election_horizons": [
            {
                "election_horizon_id": h["election_horizon_id"],
                "jurisdiction": h["jurisdiction"],
                "expected_date_or_ceiling": h["expected_date_or_ceiling"],
                "contesting_party_count": len(h["contesting_parties_all_perspectives"]),
            }
            for h in UPCOMING_ELECTIONS_ALL_PERSPECTIVES_READINESS
        ],
        "partisan_ranking_or_scoring_applied": False,
        "executive_separated_from_parties": True,
        "clearance_scope": PUBLIC_CLEARANCE_SCOPE,
    }


@dlt.resource(
    name="eu_council_uk_ireland_voting_weights_1973_2020",
    write_disposition="merge",
    primary_key="era_id",
)
def eu_council_uk_ireland_voting_weights_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield 1973-2020 UK & Ireland EEC/EU Council voting-weight and blocking-minority rows."""
    _ = use_local_scrapes
    yield from compute_uk_ireland_council_voting_trajectory()


@dlt.resource(
    name="british_isles_critical_events_1972_2027",
    write_disposition="merge",
    primary_key="event_id",
)
def british_isles_critical_events_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield 1972-2027 British Isles critical constitutional, digital-state, public-order & CNI events."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for item in CRITICAL_EVENTS_1972_2027:
        row = {
            **item,
            "clearance_scope": PUBLIC_CLEARANCE_SCOPE,
            "ingested_at_utc": now,
        }
        row["record_sha256"] = _sha256_record(row)
        yield row


@dlt.resource(
    name="critical_event_multiperspective_statements",
    write_disposition="merge",
    primary_key="statement_id",
)
def critical_event_multiperspective_statements_resource(
    *,
    use_local_scrapes: bool = True,
) -> Iterator[dict[str, Any]]:
    """Yield primary-attributed legislative, executive, cross-party & oversight statements."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for item in CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS:
        row = {
            **item,
            "clearance_scope": PUBLIC_CLEARANCE_SCOPE,
            "ingested_at_utc": now,
        }
        row["record_sha256"] = _sha256_record(row)
        yield row


@dlt.resource(
    name="critical_event_public_opinion_and_referendums",
    write_disposition="merge",
    primary_key="observation_id",
)
def critical_event_public_opinion_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield official referendum counts and sample-disclosed academic/accredited survey benchmarks."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for item in CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS:
        row = {
            **item,
            "clearance_scope": PUBLIC_CLEARANCE_SCOPE,
            "ingested_at_utc": now,
        }
        row["record_sha256"] = _sha256_record(row)
        yield row


@dlt.resource(
    name="upcoming_elections_all_perspectives_readiness",
    write_disposition="merge",
    primary_key="election_horizon_id",
)
def upcoming_elections_all_perspectives_resource(*, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:
    """Yield 4-horizon upcoming election data-engineering readiness rows (Liverpool, NI, England/UK, ROI)."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for item in UPCOMING_ELECTIONS_ALL_PERSPECTIVES_READINESS:
        row = {
            **item,
            "contesting_party_count": len(item["contesting_parties_all_perspectives"]),
            "clearance_scope": PUBLIC_CLEARANCE_SCOPE,
            "ingested_at_utc": now,
        }
        row["record_sha256"] = _sha256_record(row)
        yield row


@dlt.source(name="critical_events_1972_2027_and_elections")
def critical_events_1972_2027_and_elections_source(*, use_local_scrapes: bool = True) -> list[Any]:
    """5-table offline-first DLT source for British Isles 1972-2027 critical events & 4 upcoming elections."""
    return [
        eu_council_uk_ireland_voting_weights_resource(use_local_scrapes=use_local_scrapes),
        british_isles_critical_events_resource(use_local_scrapes=use_local_scrapes),
        critical_event_multiperspective_statements_resource(use_local_scrapes=use_local_scrapes),
        critical_event_public_opinion_resource(use_local_scrapes=use_local_scrapes),
        upcoming_elections_all_perspectives_resource(use_local_scrapes=use_local_scrapes),
    ]


def materialize_critical_events_duckdb(
    duckdb_path: str,
    *,
    dataset_schema: str = "critical_events_elections",
) -> dict[str, int]:
    """Materialize all 5 tables directly into a local DuckDB file without external network calls."""
    con = duckdb.connect(duckdb_path)
    try:
        con.execute(f'CREATE SCHEMA IF NOT EXISTS "{dataset_schema}"')
        tables = {
            "eu_council_uk_ireland_voting_weights_1973_2020": list(
                eu_council_uk_ireland_voting_weights_resource(use_local_scrapes=True)
            ),
            "british_isles_critical_events_1972_2027": list(
                british_isles_critical_events_resource(use_local_scrapes=True)
            ),
            "critical_event_multiperspective_statements": list(
                critical_event_multiperspective_statements_resource(use_local_scrapes=True)
            ),
            "critical_event_public_opinion_and_referendums": list(
                critical_event_public_opinion_resource(use_local_scrapes=True)
            ),
            "upcoming_elections_all_perspectives_readiness": list(
                upcoming_elections_all_perspectives_resource(use_local_scrapes=True)
            ),
        }
        counts: dict[str, int] = {}
        for tbl_name, rows in tables.items():
            con.execute(f'DROP TABLE IF EXISTS "{dataset_schema}"."{tbl_name}"')
            import json as _json

            cols = list(rows[0].keys())
            col_defs = ", ".join(f'"{c}" VARCHAR' for c in cols)
            con.execute(f'CREATE TABLE "{dataset_schema}"."{tbl_name}" ({col_defs})')
            placeholders = ", ".join("?" for _ in cols)
            serialized = [
                tuple(
                    _json.dumps(v) if isinstance(v, (dict, list)) else str(v)
                    for v in (r[c] for c in cols)
                )
                for r in rows
            ]
            con.executemany(
                f'INSERT INTO "{dataset_schema}"."{tbl_name}" VALUES ({placeholders})',
                serialized,
            )
            counts[tbl_name] = len(rows)
        return counts
    finally:
        con.close()


__all__ = [
    "CRITICAL_EVENTS_1972_2027",
    "CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS",
    "CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS",
    "EU_COUNCIL_UK_IRELAND_VOTING_WEIGHTS",
    "UPCOMING_ELECTIONS_ALL_PERSPECTIVES_READINESS",
    "british_isles_critical_events_resource",
    "compute_uk_ireland_council_voting_trajectory",
    "critical_event_multiperspective_statements_resource",
    "critical_event_public_opinion_resource",
    "critical_events_1972_2027_and_elections_source",
    "eu_council_uk_ireland_voting_weights_resource",
    "evaluate_all_perspective_event_and_election_balance",
    "materialize_critical_events_duckdb",
    "upcoming_elections_all_perspectives_resource",
]
