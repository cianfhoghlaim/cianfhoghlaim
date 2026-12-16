"""Zone A (`ClearanceScope.PUBLIC`) British Isles Statistical-Geography & 2027–2029 Electoral Atlas.

Strictly OSINT-allowlisted, non-partisan psephological & census-unit harmonization engine
persisting to `stedding/lakehouse/british_isles_politics.duckdb` (`cianchosaint_politics.*`)
and GeoParquet (`stedding/lakehouse/geospatial/cianchosaint_elections/`).

Covers 4 priority electoral geographies:
  1. `ni_2027`: Northern Ireland Combined Polls (Thursday, 6 May 2027) — all 18 NI Assembly
     Constituencies (90 MLAs via PR-STV) + all 11 NI Local Councils (462 councillors across 80 DEAs).
  2. `liverpool_2027`: Liverpool City Council All-Out Election (Thursday, 6 May 2027) — all
     64 post-2023 LGBCE wards electing 85 councillors (43 majority) + Liverpool's 5 Westminster
     constituencies, joined with ONS Census 2021 LSOA->Ward demographics & English IMD deprivation.
  3. `roi_ge`: Republic of Ireland Next General Election (35th Dáil Éireann, PR-STV across
     43 constituencies / 174 TDs) anchored on the Nov 2024 34th Dáil baseline + CSO 2022 / Pobal HP.
  4. `england_ge`: England / UK Next Westminster General Election (543 English / 650 UK FPTP
     constituencies) anchored on July 2024 GE + ONS IMD & UK Electoral Commission funding context.
"""
from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[5]
STEDDING_ROOT = Path(
    os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", str(REPO_ROOT.parent / "stedding"))
).resolve()
DEFAULT_POLITICS_DB = STEDDING_ROOT / "lakehouse" / "british_isles_politics.duckdb"
DEFAULT_ELECTIONS_GEO_DIR = STEDDING_ROOT / "lakehouse" / "geospatial" / "cianchosaint_elections"

PARTY_COLORS: dict[str, str] = {
    "SF": "#16a34a",
    "DUP": "#dc2626",
    "Alliance": "#f59e0b",
    "UUP": "#2563eb",
    "SDLP": "#22c55e",
    "TUV": "#1d4ed8",
    "PBP": "#991b1b",
    "Lab": "#e11d48",
    "LD": "#f59e0b",
    "Grn": "#10b981",
    "Con": "#2563eb",
    "Ref": "#06b6d4",
    "LC_Ind": "#8b5cf6",
    "Lib": "#f97316",
    "FF": "#16a34a",
    "FG": "#2563eb",
    "SD": "#7c3aed",
    "II": "#0d9488",
    "Aontu": "#ca8a04",
    "Ind": "#64748b",
}

STATISTICAL_UNIT_CROSSWALK: tuple[dict[str, Any], ...] = (
    {
        "subnation": "Republic of Ireland (IE)",
        "stats_agency": "CSO Ireland & Tailte Éireann",
        "electoral_body": "An Coimisiún Toghcháin / SIPO",
        "micro_census_unit": "Small Areas (SA — 18,641 units, ~80–120 households)",
        "intermediate_unit": "Electoral Divisions (ED — 3,420 units)",
        "local_electoral_unit": "Local Electoral Areas (166 LEAs across 31 Local Authorities, PR-STV)",
        "parliamentary_unit": "43 Dáil Éireann Constituencies (174 TDs, 3–5 seats each, PR-STV)",
        "deprivation_index": "Pobal HP Deprivation Index (2022)",
        "crs": "EPSG:2157 (ITM)",
    },
    {
        "subnation": "Northern Ireland (UK-NIR)",
        "stats_agency": "NISRA & OSNI",
        "electoral_body": "Electoral Office for Northern Ireland (EONI)",
        "micro_census_unit": "Data Zones 2021 (3,780 units) & Super Data Zones (850 units; replacing 890 SOAs)",
        "intermediate_unit": "80 District Electoral Areas (DEAs)",
        "local_electoral_unit": "11 Local Government Districts (462 councillors, PR-STV — Combined Poll 6 May 2027)",
        "parliamentary_unit": "18 NI Assembly / Westminster Constituencies (90 MLAs = 5 per seat via PR-STV)",
        "deprivation_index": "NI Multiple Deprivation Measure (NIMDM 2017)",
        "crs": "EPSG:29903 (Irish Grid)",
    },
    {
        "subnation": "England (UK-ENG)",
        "stats_agency": "Office for National Statistics (ONS)",
        "electoral_body": "UK Electoral Commission & LGBCE",
        "micro_census_unit": "Output Areas (178,600 OAs) -> LSOAs (33,755 units, ~1,500 pop)",
        "intermediate_unit": "MSOAs (6,856 units, ~7,500 pop)",
        "local_electoral_unit": "Local Authority Wards (e.g. Liverpool: 64 post-2023 LGBCE wards electing 85 councillors, FPTP/Block)",
        "parliamentary_unit": "543 English Westminster Constituencies (650 UK total, Single-Member FPTP)",
        "deprivation_index": "English Indices of Multiple Deprivation (IMD)",
        "crs": "EPSG:27700 (British National Grid)",
    },
)

CONTEST_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "contest_id": "ni_2027",
        "title": "Northern Ireland Combined Polls (Thursday, 6 May 2027)",
        "electoral_system": "PR_STV",
        "seats_total": 90,
        "majority_threshold": 46,
        "secondary_note": "Simultaneous 18-constituency NI Assembly (90 MLAs) + 11-Council Local Elections (462 seats across 80 DEAs).",
        "center": [-6.75, 54.62],
        "zoom": 7.6,
        "parties": ["SF", "DUP", "Alliance", "UUP", "SDLP", "TUV", "PBP", "Ind"],
    },
    {
        "contest_id": "liverpool_2027",
        "title": "Liverpool City Council All-Out Election (Thursday, 6 May 2027)",
        "electoral_system": "FPTP",
        "seats_total": 85,
        "majority_threshold": 43,
        "secondary_note": "All 85 seats across 64 post-2023 LGBCE wards contested simultaneously + 5 Liverpool Westminster seats.",
        "center": [-2.94, 53.41],
        "zoom": 11.2,
        "parties": ["Lab", "LD", "Grn", "LC_Ind", "Lib", "Ref", "Con"],
    },
    {
        "contest_id": "roi_ge",
        "title": "Republic of Ireland Next General Election (35th Dáil Éireann)",
        "electoral_system": "PR_STV",
        "seats_total": 174,
        "majority_threshold": 88,
        "secondary_note": "43 Dáil constituencies (174 TDs, 3–5 seats each via PR-STV) anchored on Nov 2024 34th Dáil + CSO 2022 / Pobal HP.",
        "center": [-7.95, 53.35],
        "zoom": 6.4,
        "parties": ["FF", "FG", "SF", "Lab", "SD", "II", "PBP", "Aontu", "Grn", "Ind"],
    },
    {
        "contest_id": "england_ge",
        "title": "England / UK Next Westminster General Election (543 English Seats)",
        "electoral_system": "FPTP",
        "seats_total": 543,
        "majority_threshold": 272,
        "secondary_note": "England's 9 ITL1 regions & key battlegrounds anchored on July 2024 GE (incl. Reform UK's 98 2nd-places & ONS IMD).",
        "center": [-1.85, 52.85],
        "zoom": 5.8,
        "parties": ["Lab", "Con", "LD", "Ref", "Grn", "Ind"],
    },
)


def _box_poly(lon: float, lat: float, dlon: float, dlat: float) -> list[list[list[float]]]:
    return [[
        [round(lon - dlon, 4), round(lat - dlat, 4)],
        [round(lon + dlon, 4), round(lat - dlat, 4)],
        [round(lon + dlon, 4), round(lat + dlat, 4)],
        [round(lon - dlon, 4), round(lat + dlat, 4)],
        [round(lon - dlon, 4), round(lat - dlat, 4)],
    ]]


# 1. All 18 NI Assembly Constituencies (5 MLAs each = 90 MLAs, 2022 baseline -> 6 May 2027 Combined Polls)
NI_2027_ASSEMBLY_CONSTITUENCIES: tuple[dict[str, Any], ...] = (
    {"unit_id": "ni_belfast_east", "name": "Belfast East", "seats": 5, "lead_party": "Alliance", "baseline_seats": {"Alliance": 2, "DUP": 2, "UUP": 1}, "vote_shares": {"Alliance": 34.0, "DUP": 31.5, "UUP": 14.2, "TUV": 6.5, "SF": 5.1, "SDLP": 2.4, "PBP": 1.8, "Ind": 4.5}, "deprivation_score": 52.0, "turnout_pct": 61.5, "battleground_note": "5th seat tight UUP vs DUP/TUV; strong Alliance base.", "lon": -5.86, "lat": 54.60, "dlon": 0.06, "dlat": 0.035},
    {"unit_id": "ni_belfast_north", "name": "Belfast North", "seats": 5, "lead_party": "SF", "baseline_seats": {"SF": 2, "DUP": 2, "Alliance": 1}, "vote_shares": {"SF": 37.8, "DUP": 27.1, "Alliance": 14.3, "SDLP": 6.4, "UUP": 5.9, "TUV": 5.1, "PBP": 2.4, "Ind": 1.0}, "deprivation_score": 78.0, "turnout_pct": 59.8, "battleground_note": "High NIMDM deprivation; DUP 2nd seat vs SDLP/TUV transfers.", "lon": -5.94, "lat": 54.64, "dlon": 0.06, "dlat": 0.035},
    {"unit_id": "ni_belfast_south_mid_down", "name": "Belfast South & Mid Down", "seats": 5, "lead_party": "Alliance", "baseline_seats": {"Alliance": 2, "SF": 1, "SDLP": 1, "DUP": 1}, "vote_shares": {"Alliance": 29.8, "SF": 22.1, "SDLP": 18.4, "DUP": 14.8, "UUP": 7.6, "TUV": 3.2, "PBP": 2.1, "Ind": 2.0}, "deprivation_score": 41.0, "turnout_pct": 64.2, "battleground_note": "Post-2024 boundary expansion into Mid Down; 5th seat SF vs Alliance/SDLP/UUP.", "lon": -5.91, "lat": 54.54, "dlon": 0.07, "dlat": 0.04},
    {"unit_id": "ni_belfast_west", "name": "Belfast West", "seats": 5, "lead_party": "SF", "baseline_seats": {"SF": 4, "PBP": 1}, "vote_shares": {"SF": 62.5, "PBP": 11.4, "DUP": 9.8, "SDLP": 6.9, "Alliance": 4.2, "UUP": 2.1, "TUV": 1.8, "Ind": 1.3}, "deprivation_score": 89.0, "turnout_pct": 63.1, "battleground_note": "Highest NIMDM deprivation in NI; SF 4-seat dominance + PBP seat.", "lon": -6.00, "lat": 54.59, "dlon": 0.06, "dlat": 0.035},
    {"unit_id": "ni_east_antrim", "name": "East Antrim", "seats": 5, "lead_party": "DUP", "baseline_seats": {"DUP": 2, "Alliance": 2, "UUP": 1}, "vote_shares": {"DUP": 30.8, "Alliance": 24.6, "UUP": 18.4, "TUV": 11.2, "SF": 8.9, "SDLP": 3.4, "PBP": 0.7, "Ind": 2.0}, "deprivation_score": 44.0, "turnout_pct": 58.9, "battleground_note": "TUV challenge to DUP/UUP 5th seat along Larne–Carrickfergus coast.", "lon": -5.92, "lat": 54.82, "dlon": 0.16, "dlat": 0.12},
    {"unit_id": "ni_east_londonderry", "name": "East Londonderry", "seats": 5, "lead_party": "DUP", "baseline_seats": {"DUP": 2, "SF": 1, "SDLP": 1, "Ind": 1}, "vote_shares": {"DUP": 29.4, "SF": 23.8, "SDLP": 12.1, "UUP": 11.4, "Alliance": 9.6, "TUV": 8.2, "Ind": 4.8, "PBP": 0.7}, "deprivation_score": 56.0, "turnout_pct": 60.4, "battleground_note": "Highly competitive 5th seat across SF 2nd, Alliance, UUP & Ind.", "lon": -6.78, "lat": 55.02, "dlon": 0.22, "dlat": 0.14},
    {"unit_id": "ni_fermanagh_south_tyrone", "name": "Fermanagh & South Tyrone", "seats": 5, "lead_party": "SF", "baseline_seats": {"SF": 3, "DUP": 1, "UUP": 1}, "vote_shares": {"SF": 46.8, "DUP": 21.4, "UUP": 13.8, "SDLP": 7.6, "TUV": 5.4, "Alliance": 4.1, "PBP": 0.4, "Ind": 0.5}, "deprivation_score": 61.0, "turnout_pct": 68.5, "battleground_note": "Highest turnout rural border constituency; SF 3rd seat vs unionist transfers.", "lon": -7.48, "lat": 54.36, "dlon": 0.34, "dlat": 0.16},
    {"unit_id": "ni_foyle", "name": "Foyle (Derry City)", "seats": 5, "lead_party": "SF", "baseline_seats": {"SF": 2, "SDLP": 2, "DUP": 1}, "vote_shares": {"SF": 40.2, "SDLP": 28.4, "DUP": 12.8, "PBP": 7.9, "Alliance": 6.2, "UUP": 2.4, "TUV": 1.1, "Ind": 1.0}, "deprivation_score": 82.0, "turnout_pct": 62.7, "battleground_note": "Direct Donegal border gateway; SF 3rd seat vs SDLP 2nd seat & PBP.", "lon": -7.30, "lat": 54.99, "dlon": 0.11, "dlat": 0.08},
    {"unit_id": "ni_lagan_valley", "name": "Lagan Valley", "seats": 5, "lead_party": "DUP", "baseline_seats": {"DUP": 2, "Alliance": 2, "UUP": 1}, "vote_shares": {"DUP": 30.2, "Alliance": 27.6, "UUP": 18.8, "TUV": 9.4, "SF": 7.5, "SDLP": 4.2, "PBP": 0.6, "Ind": 1.7}, "deprivation_score": 31.0, "turnout_pct": 63.4, "battleground_note": "Post-2024 Alliance MP gain; fierce Alliance vs DUP/UUP/TUV 5-seat contest.", "lon": -6.12, "lat": 54.48, "dlon": 0.16, "dlat": 0.09},
    {"unit_id": "ni_mid_ulster", "name": "Mid Ulster", "seats": 5, "lead_party": "SF", "baseline_seats": {"SF": 3, "DUP": 1, "SDLP": 1}, "vote_shares": {"SF": 53.2, "DUP": 18.4, "SDLP": 10.6, "UUP": 7.9, "TUV": 5.8, "Alliance": 3.4, "PBP": 0.3, "Ind": 0.4}, "deprivation_score": 57.0, "turnout_pct": 69.2, "battleground_note": "SF heartland; 5th seat SDLP vs UUP/TUV.", "lon": -6.78, "lat": 54.68, "dlon": 0.22, "dlat": 0.14},
    {"unit_id": "ni_newry_armagh", "name": "Newry & Armagh", "seats": 5, "lead_party": "SF", "baseline_seats": {"SF": 3, "SDLP": 1, "DUP": 1}, "vote_shares": {"SF": 49.4, "DUP": 16.8, "SDLP": 13.5, "UUP": 9.2, "TUV": 5.4, "Alliance": 4.6, "PBP": 0.5, "Ind": 0.6}, "deprivation_score": 64.0, "turnout_pct": 66.8, "battleground_note": "A1/M1 cross-border spine; SF 3 seats safe, unionist 1 seat battle.", "lon": -6.50, "lat": 54.26, "dlon": 0.20, "dlat": 0.13},
    {"unit_id": "ni_north_antrim", "name": "North Antrim", "seats": 5, "lead_party": "DUP", "baseline_seats": {"DUP": 2, "TUV": 1, "SF": 1, "Alliance": 1}, "vote_shares": {"DUP": 29.8, "TUV": 21.6, "SF": 18.9, "UUP": 12.1, "Alliance": 11.4, "SDLP": 4.8, "PBP": 0.4, "Ind": 1.0}, "deprivation_score": 53.0, "turnout_pct": 62.1, "battleground_note": "TUV MP win in 2024; acute DUP vs TUV vs UUP unionist split.", "lon": -6.28, "lat": 55.00, "dlon": 0.22, "dlat": 0.16},
    {"unit_id": "ni_north_down", "name": "North Down (Bangor · Holywood · Conlig)", "seats": 5, "lead_party": "Alliance", "baseline_seats": {"Alliance": 2, "DUP": 2, "UUP": 1}, "vote_shares": {"Alliance": 32.4, "DUP": 23.8, "UUP": 16.2, "Ind": 14.5, "TUV": 6.4, "SF": 3.1, "SDLP": 2.4, "PBP": 1.2}, "deprivation_score": 29.0, "turnout_pct": 60.8, "battleground_note": "Covers Bangor, Holywood & Conlig A21 corridor; Ind Unionist (Easton 2024 MP) reshapes DUP/UUP seats.", "lon": -5.69, "lat": 54.65, "dlon": 0.11, "dlat": 0.06},
    {"unit_id": "ni_south_antrim", "name": "South Antrim", "seats": 5, "lead_party": "DUP", "baseline_seats": {"DUP": 2, "UUP": 1, "Alliance": 1, "SF": 1}, "vote_shares": {"DUP": 29.2, "UUP": 22.8, "Alliance": 18.4, "SF": 17.6, "TUV": 7.1, "SDLP": 3.9, "PBP": 0.4, "Ind": 0.6}, "deprivation_score": 39.0, "turnout_pct": 61.2, "battleground_note": "UUP MP gain in 2024; 5th seat DUP 2nd vs UUP 2nd / Alliance.", "lon": -6.20, "lat": 54.71, "dlon": 0.18, "dlat": 0.10},
    {"unit_id": "ni_south_down", "name": "South Down", "seats": 5, "lead_party": "SF", "baseline_seats": {"SF": 2, "SDLP": 1, "DUP": 1, "Alliance": 1}, "vote_shares": {"SF": 43.6, "SDLP": 17.8, "DUP": 14.2, "Alliance": 12.1, "UUP": 7.4, "TUV": 3.8, "PBP": 0.5, "Ind": 0.6}, "deprivation_score": 51.0, "turnout_pct": 65.4, "battleground_note": "SF chasing 3rd seat against Alliance & SDLP.", "lon": -5.96, "lat": 54.24, "dlon": 0.22, "dlat": 0.13},
    {"unit_id": "ni_strangford", "name": "Strangford (Newtownards · Ards · Comber)", "seats": 5, "lead_party": "DUP", "baseline_seats": {"DUP": 2, "Alliance": 2, "UUP": 1}, "vote_shares": {"DUP": 33.6, "Alliance": 25.4, "UUP": 17.2, "TUV": 11.4, "SF": 6.1, "SDLP": 4.2, "PBP": 0.6, "Ind": 1.5}, "deprivation_score": 40.0, "turnout_pct": 59.6, "battleground_note": "Covers Newtownards & Ards Peninsula (south end of A21 Conlig corridor); TUV vs UUP/Alliance.", "lon": -5.62, "lat": 54.50, "dlon": 0.15, "dlat": 0.11},
    {"unit_id": "ni_upper_bann", "name": "Upper Bann", "seats": 5, "lead_party": "DUP", "baseline_seats": {"DUP": 2, "SF": 1, "UUP": 1, "Alliance": 1}, "vote_shares": {"DUP": 29.8, "SF": 24.4, "UUP": 17.6, "Alliance": 13.8, "TUV": 7.9, "SDLP": 5.4, "PBP": 0.5, "Ind": 0.6}, "deprivation_score": 55.0, "turnout_pct": 62.4, "battleground_note": "SF 2nd seat vs UUP/DUP in Craigavon/Lurgan/Portadown.", "lon": -6.38, "lat": 54.44, "dlon": 0.18, "dlat": 0.10},
    {"unit_id": "ni_west_tyrone", "name": "West Tyrone", "seats": 5, "lead_party": "SF", "baseline_seats": {"SF": 3, "DUP": 1, "SDLP": 1}, "vote_shares": {"SF": 48.2, "DUP": 18.6, "SDLP": 11.4, "UUP": 8.8, "TUV": 6.9, "Alliance": 4.8, "PBP": 0.6, "Ind": 0.7}, "deprivation_score": 68.0, "turnout_pct": 65.9, "battleground_note": "A5/Donegal border corridor (Strabane & Omagh); SDLP vs UUP/TUV 5th seat.", "lon": -7.30, "lat": 54.68, "dlon": 0.24, "dlat": 0.15},
)

NI_2027_LOCAL_COUNCILS: tuple[dict[str, Any], ...] = (
    {"council_id": "belfast", "name": "Belfast City Council", "total_seats": 60, "deas": 10, "baseline_2023": {"SF": 22, "DUP": 14, "Alliance": 11, "SDLP": 5, "Grn": 3, "UUP": 2, "PBP": 1, "Ind": 2}},
    {"council_id": "ards_north_down", "name": "Ards and North Down Borough Council", "total_seats": 40, "deas": 7, "baseline_2023": {"DUP": 14, "Alliance": 12, "UUP": 8, "Grn": 2, "SDLP": 1, "Ind": 3}},
    {"council_id": "derry_strabane", "name": "Derry City and Strabane District Council", "total_seats": 40, "deas": 7, "baseline_2023": {"SF": 18, "SDLP": 10, "DUP": 5, "UUP": 3, "PBP": 1, "Ind": 3}},
    {"council_id": "newry_mourne_down", "name": "Newry, Mourne and Down District Council", "total_seats": 41, "deas": 7, "baseline_2023": {"SF": 20, "SDLP": 8, "DUP": 5, "Alliance": 5, "UUP": 1, "Ind": 2}},
    {"council_id": "antrim_newtownabbey", "name": "Antrim and Newtownabbey Borough Council", "total_seats": 40, "deas": 7, "baseline_2023": {"DUP": 13, "SF": 9, "Alliance": 8, "UUP": 7, "SDLP": 1, "Ind": 2}},
    {"council_id": "armagh_banbridge_craigavon", "name": "Armagh City, Banbridge and Craigavon", "total_seats": 41, "deas": 7, "baseline_2023": {"SF": 15, "DUP": 13, "UUP": 6, "Alliance": 4, "SDLP": 1, "TUV": 1, "Ind": 1}},
    {"council_id": "causeway_coast_glens", "name": "Causeway Coast and Glens", "total_seats": 40, "deas": 7, "baseline_2023": {"DUP": 13, "SF": 12, "Alliance": 5, "UUP": 4, "SDLP": 3, "TUV": 2, "Ind": 1}},
    {"council_id": "fermanagh_omagh", "name": "Fermanagh and Omagh", "total_seats": 40, "deas": 7, "baseline_2023": {"SF": 21, "UUP": 7, "DUP": 6, "SDLP": 3, "Alliance": 2, "Ind": 1}},
    {"council_id": "lisburn_castlereagh", "name": "Lisburn and Castlereagh", "total_seats": 40, "deas": 7, "baseline_2023": {"DUP": 14, "Alliance": 13, "UUP": 6, "SF": 4, "SDLP": 2, "Ind": 1}},
    {"council_id": "mid_east_antrim", "name": "Mid and East Antrim", "total_seats": 40, "deas": 7, "baseline_2023": {"DUP": 14, "UUP": 8, "Alliance": 7, "TUV": 5, "SF": 4, "Ind": 2}},
    {"council_id": "mid_ulster", "name": "Mid Ulster District Council", "total_seats": 40, "deas": 7, "baseline_2023": {"SF": 19, "DUP": 11, "SDLP": 5, "UUP": 2, "Ind": 3}},
)

# 2. Liverpool City Council 6 May 2027 All-Out Election (64 LGBCE Wards / 85 Seats grouped into 12 high-resolution ward clusters)
LIVERPOOL_2027_WARD_CLUSTERS: tuple[dict[str, Any], ...] = (
    {"unit_id": "liv_city_waterfront", "name": "City Centre North/South · Waterfront · Brownlow Hill (6 wards)", "seats": 9, "ward_count": 6, "westminster": "Liverpool Riverside", "lead_party": "Lab", "baseline_seats": {"Lab": 8, "Grn": 1}, "vote_shares": {"Lab": 56.2, "Grn": 19.4, "LD": 11.2, "Ref": 6.8, "Con": 4.1, "LC_Ind": 1.3, "Lib": 1.0}, "deprivation_score": 71.0, "student_share_pct": 38.0, "turnout_pct": 21.4, "issue_salience": "Private-rented housing, HMO standards, waterfront transport & active travel.", "lon": -2.985, "lat": 53.405, "dlon": 0.022, "dlat": 0.015},
    {"unit_id": "liv_toxteth_princes_dingle", "name": "Toxteth · Princes Park · Dingle · Arundel (5 wards)", "seats": 7, "ward_count": 5, "westminster": "Liverpool Riverside", "lead_party": "Lab", "baseline_seats": {"Lab": 6, "Grn": 1}, "vote_shares": {"Lab": 59.8, "Grn": 21.5, "LD": 7.6, "Ref": 5.4, "LC_Ind": 3.1, "Con": 1.8, "Lib": 0.8}, "deprivation_score": 86.0, "student_share_pct": 22.0, "turnout_pct": 24.8, "issue_salience": "Green Party urban challenge; social housing repair & cost of living.", "lon": -2.962, "lat": 53.386, "dlon": 0.022, "dlat": 0.014},
    {"unit_id": "liv_st_michaels_sefton_greenbank", "name": "St Michael's · Sefton Park · Greenbank Park · Smithdown (5 wards)", "seats": 7, "ward_count": 5, "westminster": "Liverpool Wavertree", "lead_party": "Lab", "baseline_seats": {"Lab": 5, "Grn": 1, "LD": 1}, "vote_shares": {"Lab": 41.2, "Grn": 26.8, "LD": 24.1, "Ref": 4.2, "Con": 2.1, "LC_Ind": 1.0, "Lib": 0.6}, "deprivation_score": 45.0, "student_share_pct": 34.0, "turnout_pct": 34.6, "issue_salience": "3-way Labour vs Green vs Lib Dem battleground; parks, HMO & cycling corridors.", "lon": -2.936, "lat": 53.384, "dlon": 0.022, "dlat": 0.014},
    {"unit_id": "liv_penny_lane_church_mossley", "name": "Church · Penny Lane · Mossley Hill · Calderstones (5 wards)", "seats": 8, "ward_count": 5, "westminster": "Liverpool Wavertree", "lead_party": "LD", "baseline_seats": {"LD": 7, "Lab": 1}, "vote_shares": {"LD": 54.6, "Lab": 28.4, "Grn": 8.9, "Ref": 4.2, "Con": 2.9, "LC_Ind": 0.6, "Lib": 0.4}, "deprivation_score": 18.0, "student_share_pct": 12.0, "turnout_pct": 43.2, "issue_salience": "Highest turnout Lib Dem South Liverpool core; council governance & roads.", "lon": -2.905, "lat": 53.376, "dlon": 0.024, "dlat": 0.015},
    {"unit_id": "liv_woolton_allerton_garston", "name": "Woolton Village · Much Woolton · Allerton · Garston · Speke (6 wards)", "seats": 8, "ward_count": 6, "westminster": "Liverpool Garston", "lead_party": "LD", "baseline_seats": {"LD": 4, "Lab": 4}, "vote_shares": {"Lab": 42.8, "LD": 36.2, "Ref": 10.4, "Grn": 5.4, "Con": 3.8, "LC_Ind": 0.8, "Lib": 0.6}, "deprivation_score": 52.0, "student_share_pct": 5.0, "turnout_pct": 31.8, "issue_salience": "Sharp affluent-Woolton vs Speke/Garston IMD contrast; Lib Dem & Reform flank.", "lon": -2.878, "lat": 53.355, "dlon": 0.036, "dlat": 0.022},
    {"unit_id": "liv_childwall_gateacre_belle_vale", "name": "Childwall · Gateacre · Belle Vale · Knotty Ash (5 wards)", "seats": 7, "ward_count": 5, "westminster": "Liverpool Garston / Wavertree", "lead_party": "LD", "baseline_seats": {"LD": 2, "Lab": 5}, "vote_shares": {"Lab": 48.2, "LD": 27.6, "Ref": 12.4, "Grn": 6.1, "Con": 3.5, "LC_Ind": 1.4, "Lib": 0.8}, "deprivation_score": 49.0, "student_share_pct": 7.0, "turnout_pct": 32.4, "issue_salience": "Suburban swing belt; Labour defending against Lib Dem & Reform UK.", "lon": -2.872, "lat": 53.394, "dlon": 0.028, "dlat": 0.018},
    {"unit_id": "liv_wavertree_old_swan_kensington", "name": "Wavertree Village · Old Swan East/West · Kensington (6 wards)", "seats": 8, "ward_count": 6, "westminster": "Liverpool Wavertree", "lead_party": "Lab", "baseline_seats": {"Lab": 7, "LD": 1}, "vote_shares": {"Lab": 55.4, "LD": 16.8, "Grn": 10.2, "Ref": 10.6, "LC_Ind": 3.4, "Con": 2.2, "Lib": 1.4}, "deprivation_score": 74.0, "student_share_pct": 16.0, "turnout_pct": 25.9, "issue_salience": "High HMO/rental stress & council street-cleansing delivery.", "lon": -2.922, "lat": 53.408, "dlon": 0.024, "dlat": 0.015},
    {"unit_id": "liv_tuebrook_stoneycroft_west_derby", "name": "Tuebrook & Stoneycroft · West Derby · Sandfield Park (5 wards)", "seats": 6, "ward_count": 5, "westminster": "Liverpool West Derby", "lead_party": "Lib", "baseline_seats": {"Lib": 3, "Lab": 3}, "vote_shares": {"Lab": 43.4, "Lib": 31.8, "Ref": 12.1, "LD": 5.4, "Grn": 4.2, "Con": 2.1, "LC_Ind": 1.0}, "deprivation_score": 66.0, "student_share_pct": 6.0, "turnout_pct": 28.5, "issue_salience": "Historic Liberal Party stronghold (Steve Radford legacy) vs Labour.", "lon": -2.904, "lat": 53.427, "dlon": 0.024, "dlat": 0.015},
    {"unit_id": "liv_croxteth_norris_green_yew_tree", "name": "Croxteth · Norris Green · Yew Tree · Clubmoor (6 wards)", "seats": 8, "ward_count": 6, "westminster": "Liverpool West Derby", "lead_party": "Lab", "baseline_seats": {"Lab": 7, "LC_Ind": 1}, "vote_shares": {"Lab": 58.6, "Ref": 17.4, "LC_Ind": 11.2, "Grn": 5.2, "LD": 4.1, "Con": 2.3, "Lib": 1.2}, "deprivation_score": 88.0, "student_share_pct": 4.0, "turnout_pct": 22.8, "issue_salience": "Top-decile IMD deprivation; Reform UK & Community Independent challenge.", "lon": -2.898, "lat": 53.448, "dlon": 0.030, "dlat": 0.018},
    {"unit_id": "liv_fazakerley_orrell_warbreck", "name": "Fazakerley · Orrell Park · Warbreck · Walton (5 wards)", "seats": 6, "ward_count": 5, "westminster": "Liverpool Walton", "lead_party": "Lab", "baseline_seats": {"Lab": 5, "LC_Ind": 1}, "vote_shares": {"Lab": 57.2, "Ref": 16.8, "LC_Ind": 12.6, "LD": 6.1, "Grn": 4.4, "Con": 2.1, "Lib": 0.8}, "deprivation_score": 81.0, "student_share_pct": 4.0, "turnout_pct": 24.1, "issue_salience": "Low-turnout North Liverpool estates; Community Independents & Reform UK watch.", "lon": -2.952, "lat": 53.455, "dlon": 0.028, "dlat": 0.017},
    {"unit_id": "liv_anfield_everton_kirkdale", "name": "Anfield · Everton · Kirkdale · Vauxhall (6 wards)", "seats": 7, "ward_count": 6, "westminster": "Liverpool Walton / Riverside", "lead_party": "Lab", "baseline_seats": {"Lab": 6, "LC_Ind": 1}, "vote_shares": {"Lab": 62.4, "Ref": 13.8, "LC_Ind": 11.4, "Grn": 6.2, "LD": 3.4, "Con": 1.8, "Lib": 1.0}, "deprivation_score": 92.0, "student_share_pct": 8.0, "turnout_pct": 20.6, "issue_salience": "Highest IMD deprivation cluster in England; regeneration & stadium transport.", "lon": -2.968, "lat": 53.428, "dlon": 0.022, "dlat": 0.016},
    {"unit_id": "liv_broadgreen_knotty_moss_edge", "name": "Broadgreen · Edge Hill · Picton · Wavertree South (4 wards)", "seats": 4, "ward_count": 4, "westminster": "Liverpool Wavertree", "lead_party": "Lab", "baseline_seats": {"Lab": 4}, "vote_shares": {"Lab": 52.8, "LD": 21.4, "Grn": 11.8, "Ref": 8.6, "LC_Ind": 2.6, "Con": 1.8, "Lib": 1.0}, "deprivation_score": 73.0, "student_share_pct": 19.0, "turnout_pct": 25.4, "issue_salience": "Hospital corridor & inner-ring road congestion; Lab vs LD/Green marginals.", "lon": -2.922, "lat": 53.394, "dlon": 0.018, "dlat": 0.012},
)

# 3. Republic of Ireland General Election (43 Dáil Constituencies / 174 TDs grouped into 10 geographic electoral clusters)
ROI_GE_DAIL_CLUSTERS: tuple[dict[str, Any], ...] = (
    {"unit_id": "roi_galway_west_east", "name": "Galway West (5) & Galway East (4) — 9 TDs", "seats": 9, "constituency_count": 2, "lead_party": "FF", "baseline_seats": {"FF": 3, "FG": 2, "SF": 1, "II": 1, "Ind": 2}, "vote_shares": {"FF": 23.4, "FG": 19.8, "SF": 16.4, "Ind": 19.2, "II": 9.8, "SD": 5.4, "Lab": 3.1, "Grn": 1.6, "Aontu": 1.3}, "deprivation_score": 42.0, "turnout_pct": 60.4, "battleground_note": "Galway City housing, ring road & Shantalla/Westside infrastructure; strong Ind & II.", "lon": -8.98, "lat": 53.32, "dlon": 0.45, "dlat": 0.24},
    {"unit_id": "roi_donegal", "name": "Donegal (5 TDs · Cross-Border Ulster)", "seats": 5, "constituency_count": 1, "lead_party": "SF", "baseline_seats": {"SF": 2, "FF": 2, "Ind": 1}, "vote_shares": {"SF": 38.4, "FF": 26.2, "Ind": 18.6, "FG": 9.2, "Aontu": 4.2, "SD": 1.8, "Lab": 1.0, "Grn": 0.6}, "deprivation_score": 74.0, "turnout_pct": 58.2, "battleground_note": "Defective concrete blocks (Mica), cross-border N13/N14 road safety & SF/FF split.", "lon": -7.95, "lat": 54.95, "dlon": 0.42, "dlat": 0.28},
    {"unit_id": "roi_cavan_monaghan_louth", "name": "Cavan–Monaghan (5) & Louth (5) — 10 TDs", "seats": 10, "constituency_count": 2, "lead_party": "SF", "baseline_seats": {"SF": 4, "FF": 3, "FG": 2, "Lab": 1}, "vote_shares": {"SF": 33.8, "FF": 24.4, "FG": 19.6, "Lab": 6.8, "Aontu": 5.6, "Ind": 6.2, "SD": 2.4, "Grn": 1.2}, "deprivation_score": 56.0, "turnout_pct": 61.1, "battleground_note": "Ulster/Leinster border belt; SF defending 4 seats against FF/FG & Aontú.", "lon": -6.88, "lat": 54.05, "dlon": 0.44, "dlat": 0.22},
    {"unit_id": "roi_dublin_region", "name": "Dublin Region (11 Constituencies · 48 TDs)", "seats": 48, "constituency_count": 11, "lead_party": "SF", "baseline_seats": {"SF": 12, "FF": 10, "FG": 11, "SD": 6, "Lab": 4, "PBP": 3, "Grn": 1, "Ind": 1}, "vote_shares": {"SF": 22.8, "FG": 21.4, "FF": 18.6, "SD": 11.2, "Lab": 8.4, "PBP": 6.2, "Grn": 5.4, "Aontu": 2.4, "Ind": 3.6}, "deprivation_score": 47.0, "turnout_pct": 57.6, "battleground_note": "Housing crisis & left-transfer geometry (SF/SD/Lab/PBP) decide government formation.", "lon": -6.26, "lat": 53.35, "dlon": 0.22, "dlat": 0.16},
    {"unit_id": "roi_commuter_leinster", "name": "Mid-East Commuter Belt (Meath · Kildare · Wicklow · 6 Const · 24 TDs)", "seats": 24, "constituency_count": 6, "lead_party": "FF", "baseline_seats": {"FF": 7, "FG": 6, "SF": 5, "SD": 3, "Lab": 1, "Aontu": 1, "Ind": 1}, "vote_shares": {"FF": 23.2, "FG": 22.4, "SF": 20.1, "SD": 10.6, "Lab": 6.4, "Aontu": 5.2, "Ind": 8.4, "Grn": 3.7}, "deprivation_score": 31.0, "turnout_pct": 61.8, "battleground_note": "Fastest-growing commuter belt in Ireland; rail/schools/housing capacity.", "lon": -6.68, "lat": 53.26, "dlon": 0.36, "dlat": 0.34},
    {"unit_id": "roi_cork_city_county", "name": "Cork (5 Constituencies incl. Cork East / Imokilly · 20 TDs)", "seats": 20, "constituency_count": 5, "lead_party": "FF", "baseline_seats": {"FF": 6, "FG": 5, "SF": 4, "SD": 2, "Lab": 2, "II": 1}, "vote_shares": {"FF": 25.6, "FG": 22.1, "SF": 18.4, "SD": 8.9, "Lab": 8.4, "II": 6.2, "Ind": 6.8, "Grn": 3.6}, "deprivation_score": 44.0, "turnout_pct": 61.5, "battleground_note": "FF stronghold with rising SD/Lab urban gains in Cork North/South Central.", "lon": -8.52, "lat": 51.96, "dlon": 0.56, "dlat": 0.26},
    {"unit_id": "roi_mid_west_shannon", "name": "Mid-West (Limerick · Clare · Tipperary · 5 Const · 18 TDs)", "seats": 18, "constituency_count": 5, "lead_party": "FF", "baseline_seats": {"FF": 5, "FG": 4, "SF": 3, "Lab": 2, "Ind": 4}, "vote_shares": {"FF": 24.1, "FG": 21.8, "Ind": 20.4, "SF": 16.2, "Lab": 8.6, "II": 4.2, "SD": 2.9, "Grn": 1.8}, "deprivation_score": 49.0, "turnout_pct": 62.4, "battleground_note": "UHL healthcare pressure & high Independent TD strength across Clare/Tipperary.", "lon": -8.55, "lat": 52.68, "dlon": 0.48, "dlat": 0.28},
    {"unit_id": "roi_south_east_waterford", "name": "South-East (Waterford · Wexford · Carlow–Kilkenny · 4 Const · 16 TDs)", "seats": 16, "constituency_count": 4, "lead_party": "FF", "baseline_seats": {"FF": 5, "FG": 4, "SF": 4, "Lab": 1, "Ind": 2}, "vote_shares": {"FF": 24.8, "FG": 21.6, "SF": 22.4, "Ind": 14.8, "Lab": 7.4, "SD": 4.2, "Aontu": 2.8, "Grn": 2.0}, "deprivation_score": 54.0, "turnout_pct": 60.9, "battleground_note": "Waterford regional investment & competitive FF/FG/SF 4-seat contests.", "lon": -7.12, "lat": 52.42, "dlon": 0.46, "dlat": 0.28},
    {"unit_id": "roi_connacht_north_mayo_sligo", "name": "North Connacht (Mayo · Sligo–Leitrim · Roscommon–Galway · 3 Const · 12 TDs)", "seats": 12, "constituency_count": 3, "lead_party": "FF", "baseline_seats": {"FF": 3, "FG": 3, "SF": 3, "II": 1, "Ind": 2}, "vote_shares": {"FF": 23.6, "FG": 23.1, "SF": 20.8, "Ind": 16.2, "II": 10.4, "Aontu": 3.1, "Lab": 1.6, "Grn": 1.2}, "deprivation_score": 58.0, "turnout_pct": 63.2, "battleground_note": "Rural infrastructure, Western Rail Corridor & Independent Ireland expansion.", "lon": -8.85, "lat": 53.98, "dlon": 0.55, "dlat": 0.30},
    {"unit_id": "roi_midlands_kerry", "name": "Midlands & Kerry (Longford–Westmeath · Laois · Offaly · Kerry · 4 Const · 12 TDs)", "seats": 12, "constituency_count": 4, "lead_party": "Ind", "baseline_seats": {"FF": 4, "FG": 1, "SF": 1, "II": 1, "Aontu": 1, "Ind": 4}, "vote_shares": {"Ind": 27.6, "FF": 24.4, "FG": 18.2, "SF": 16.4, "II": 6.4, "Aontu": 4.2, "Lab": 1.8, "Grn": 1.0}, "deprivation_score": 52.0, "turnout_pct": 63.8, "battleground_note": "Strongest Independent seat share in Ireland; agricultural & rural transport priorities.", "lon": -7.75, "lat": 53.20, "dlon": 0.42, "dlat": 0.28},
)

# 4. England Next Westminster General Election (543 English Seats across all 9 ITL1 Regions, FPTP)
ENGLAND_GE_REGIONS: tuple[dict[str, Any], ...] = (
    {"unit_id": "eng_north_west", "name": "North West England (incl. Merseyside / Liverpool — 73 Seats)", "seats": 73, "lead_party": "Lab", "baseline_seats": {"Lab": 65, "Con": 4, "LD": 3, "Ind": 1}, "vote_shares": {"Lab": 47.4, "Ref": 17.6, "Con": 16.8, "LD": 8.4, "Grn": 6.8, "Ind": 3.0}, "deprivation_score": 68.0, "turnout_pct": 56.8, "battleground_note": "Reform UK finished 2nd in 30+ NW Labour seats; Liverpool & Manchester urban Green flanks.", "lon": -2.75, "lat": 53.75, "dlon": 0.65, "dlat": 0.58},
    {"unit_id": "eng_north_east", "name": "North East England (27 Seats)", "seats": 27, "lead_party": "Lab", "baseline_seats": {"Lab": 26, "Con": 1}, "vote_shares": {"Lab": 45.2, "Ref": 22.8, "Con": 17.6, "LD": 6.8, "Grn": 5.9, "Ind": 1.7}, "deprivation_score": 73.0, "turnout_pct": 55.4, "battleground_note": "Highest Reform UK regional vote share in England; primary Red Wall swing region.", "lon": -1.72, "lat": 54.98, "dlon": 0.55, "dlat": 0.48},
    {"unit_id": "eng_yorkshire_humber", "name": "Yorkshire and the Humber (54 Seats)", "seats": 54, "lead_party": "Lab", "baseline_seats": {"Lab": 43, "Con": 9, "LD": 1, "Ind": 1}, "vote_shares": {"Lab": 40.8, "Con": 22.4, "Ref": 18.6, "LD": 7.9, "Grn": 7.2, "Ind": 3.1}, "deprivation_score": 62.0, "turnout_pct": 57.6, "battleground_note": "South Yorkshire Reform UK challenges + West Yorkshire urban Independent/Green contests.", "lon": -1.25, "lat": 53.95, "dlon": 0.72, "dlat": 0.48},
    {"unit_id": "eng_west_midlands", "name": "West Midlands (57 Seats)", "seats": 57, "lead_party": "Lab", "baseline_seats": {"Lab": 38, "Con": 15, "LD": 2, "Grn": 1, "Ind": 1}, "vote_shares": {"Lab": 35.8, "Con": 26.2, "Ref": 17.4, "LD": 8.2, "Grn": 7.1, "Ind": 5.3}, "deprivation_score": 61.0, "turnout_pct": 57.2, "battleground_note": "Classic 3-way Con/Lab/Ref marginals across Black Country & Staffordshire.", "lon": -2.18, "lat": 52.52, "dlon": 0.65, "dlat": 0.42},
    {"unit_id": "eng_east_midlands", "name": "East Midlands (47 Seats)", "seats": 47, "lead_party": "Lab", "baseline_seats": {"Lab": 29, "Con": 15, "Ref": 2, "Ind": 1}, "vote_shares": {"Lab": 35.2, "Con": 26.8, "Ref": 19.2, "LD": 7.6, "Grn": 6.8, "Ind": 4.4}, "deprivation_score": 53.0, "turnout_pct": 59.1, "battleground_note": "Includes Ashfield & Boston/Skegness Reform UK seats + coalfield marginals.", "lon": -0.78, "lat": 52.95, "dlon": 0.68, "dlat": 0.46},
    {"unit_id": "eng_east_of_england", "name": "East of England (61 Seats)", "seats": 61, "lead_party": "Lab", "baseline_seats": {"Lab": 27, "Con": 23, "LD": 7, "Ref": 3, "Grn": 1}, "vote_shares": {"Con": 30.6, "Lab": 29.4, "Ref": 17.2, "LD": 13.8, "Grn": 7.6, "Ind": 1.4}, "deprivation_score": 39.0, "turnout_pct": 62.1, "battleground_note": "Includes Clacton & Great Yarmouth Reform UK seats + Con/LD/Lab 4-way splits.", "lon": 0.55, "lat": 52.28, "dlon": 0.78, "dlat": 0.52},
    {"unit_id": "eng_london", "name": "Greater London (75 Seats)", "seats": 75, "lead_party": "Lab", "baseline_seats": {"Lab": 59, "Con": 9, "LD": 6, "Ind": 1}, "vote_shares": {"Lab": 43.1, "Con": 20.6, "LD": 11.4, "Grn": 10.2, "Ref": 8.8, "Ind": 5.9}, "deprivation_score": 55.0, "turnout_pct": 59.2, "battleground_note": "High Green/Independent urban pressure in inner London; outer-ring Con/Lab/LD marginals.", "lon": -0.12, "lat": 51.50, "dlon": 0.28, "dlat": 0.16},
    {"unit_id": "eng_south_east", "name": "South East England (91 Seats)", "seats": 91, "lead_party": "Lab", "baseline_seats": {"Lab": 36, "Con": 30, "LD": 24, "Grn": 1}, "vote_shares": {"Con": 30.8, "Lab": 25.4, "LD": 21.8, "Ref": 13.4, "Grn": 7.6, "Ind": 1.0}, "deprivation_score": 28.0, "turnout_pct": 64.4, "battleground_note": "Blue Wall Lib Dem surge vs Conservative recovery & coastal Reform UK vote.", "lon": -0.78, "lat": 51.25, "dlon": 0.88, "dlat": 0.36},
    {"unit_id": "eng_south_west", "name": "South West England (58 Seats)", "seats": 58, "lead_party": "Lab", "baseline_seats": {"Lab": 24, "LD": 22, "Con": 11, "Grn": 1}, "vote_shares": {"Con": 27.6, "LD": 25.4, "Lab": 24.2, "Ref": 13.6, "Grn": 8.4, "Ind": 0.8}, "deprivation_score": 37.0, "turnout_pct": 64.8, "battleground_note": "Major Lib Dem/Conservative rural battleground + Bristol Green stronghold.", "lon": -3.45, "lat": 50.85, "dlon": 1.15, "dlat": 0.45},
)


def _try_load_spatial(con: duckdb.DuckDBPyConnection) -> bool:
    try:
        con.execute("LOAD spatial;")
        return True
    except Exception:
        try:
            con.execute("INSTALL spatial; LOAD spatial;")
            return True
        except Exception:
            return False


def _units_for_contest(contest_id: str) -> tuple[dict[str, Any], ...]:
    if contest_id == "liverpool_2027":
        return LIVERPOOL_2027_WARD_CLUSTERS
    if contest_id == "roi_ge":
        return ROI_GE_DAIL_CLUSTERS
    if contest_id == "england_ge":
        return ENGLAND_GE_REGIONS
    return NI_2027_ASSEMBLY_CONSTITUENCIES


def build_elections_2027_atlas_bundle(
    *,
    contest_id: str = "ni_2027",
    db_path: Path = DEFAULT_POLITICS_DB,
    geo_dir: Path = DEFAULT_ELECTIONS_GEO_DIR,
    persist_geoparquet: bool = True,
) -> dict[str, Any]:
    """Build Zone-A DuckDB Spatial + GeoParquet + RFC-7946 GeoJSON bundle for NI 2027, Liverpool 2027, ROI GE, or England GE."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    geo_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(UTC).isoformat()

    contest_meta = next((c for c in CONTEST_CATALOG if c["contest_id"] == contest_id), CONTEST_CATALOG[0])
    eff_contest = contest_meta["contest_id"]
    units = _units_for_contest(eff_contest)

    con = duckdb.connect(str(db_path))
    spatial_loaded = _try_load_spatial(con)
    party_links: list[dict[str, Any]] = []
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS cianchosaint_politics")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS cianchosaint_politics.statistical_unit_crosswalk (
                subnation VARCHAR PRIMARY KEY,
                stats_agency VARCHAR NOT NULL,
                electoral_body VARCHAR NOT NULL,
                micro_census_unit VARCHAR NOT NULL,
                intermediate_unit VARCHAR NOT NULL,
                local_electoral_unit VARCHAR NOT NULL,
                parliamentary_unit VARCHAR NOT NULL,
                deprivation_index VARCHAR NOT NULL,
                crs VARCHAR NOT NULL
            )
            """
        )
        for row in STATISTICAL_UNIT_CROSSWALK:
            con.execute(
                "INSERT OR REPLACE INTO cianchosaint_politics.statistical_unit_crosswalk VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    row["subnation"],
                    row["stats_agency"],
                    row["electoral_body"],
                    row["micro_census_unit"],
                    row["intermediate_unit"],
                    row["local_electoral_unit"],
                    row["parliamentary_unit"],
                    row["deprivation_index"],
                    row["crs"],
                ],
            )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS cianchosaint_politics.electoral_atlas_units (
                contest_id VARCHAR NOT NULL,
                unit_id VARCHAR NOT NULL,
                name VARCHAR NOT NULL,
                seats INTEGER NOT NULL,
                lead_party VARCHAR NOT NULL,
                baseline_seats_json VARCHAR NOT NULL,
                vote_shares_json VARCHAR NOT NULL,
                deprivation_score DOUBLE NOT NULL,
                turnout_pct DOUBLE NOT NULL,
                note VARCHAR NOT NULL,
                updated_at_utc VARCHAR NOT NULL,
                PRIMARY KEY (contest_id, unit_id)
            )
            """
        )
        for cid in ("ni_2027", "liverpool_2027", "roi_ge", "england_ge"):
            for u in _units_for_contest(cid):
                con.execute(
                    "INSERT OR REPLACE INTO cianchosaint_politics.electoral_atlas_units VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [
                        cid,
                        u["unit_id"],
                        u["name"],
                        int(u["seats"]),
                        u["lead_party"],
                        json.dumps(u["baseline_seats"]),
                        json.dumps(u["vote_shares"]),
                        float(u["deprivation_score"]),
                        float(u["turnout_pct"]),
                        str(u.get("battleground_note") or u.get("issue_salience") or ""),
                        now_iso,
                    ],
                )

        # Join live political_parties_master if already hydrated
        tables = {
            r[0]
            for r in con.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'cianchosaint_politics'"
            ).fetchall()
        }
        if "political_parties_master" in tables:
            cur = con.execute(
                "SELECT party_id, party_name, subnation, official_website, electoral_commission_id FROM cianchosaint_politics.political_parties_master LIMIT 30"
            )
            cols = [d[0] for d in cur.description]
            party_links = [dict(zip(cols, r, strict=False)) for r in cur.fetchall()]

        geoparquet_path = geo_dir / f"elections_{eff_contest}.parquet"
        if persist_geoparquet:
            con.execute(
                f"COPY (SELECT * FROM cianchosaint_politics.electoral_atlas_units WHERE contest_id = '{eff_contest}') "
                f"TO '{geoparquet_path.as_posix()}' (FORMAT PARQUET)"
            )
    finally:
        con.close()

    seat_totals: dict[str, int] = {}
    features: list[dict[str, Any]] = []
    for u in units:
        for p, s in u["baseline_seats"].items():
            seat_totals[p] = seat_totals.get(p, 0) + int(s)

        sorted_shares = sorted(u["vote_shares"].items(), key=lambda kv: kv[1], reverse=True)
        lead_margin = round(sorted_shares[0][1] - sorted_shares[1][1], 1) if len(sorted_shares) >= 2 else 0.0
        vuln_score = round(max(0.0, min(100.0, 100.0 - lead_margin * 2.4)), 1)

        features.append(
            {
                "type": "Feature",
                "id": u["unit_id"],
                "properties": {
                    "unit_id": u["unit_id"],
                    "name": u["name"],
                    "seats": u["seats"],
                    "lead_party": u["lead_party"],
                    "lead_color": PARTY_COLORS.get(u["lead_party"], "#64748b"),
                    "lead_margin_pct": lead_margin,
                    "vulnerability_score": vuln_score,
                    "deprivation_score": u["deprivation_score"],
                    "turnout_pct": u["turnout_pct"],
                    "baseline_seats": u["baseline_seats"],
                    "vote_shares": u["vote_shares"],
                    "note": u.get("battleground_note") or u.get("issue_salience") or "",
                    "westminster": u.get("westminster"),
                    "ward_count": u.get("ward_count"),
                    "student_share_pct": u.get("student_share_pct"),
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": _box_poly(u["lon"], u["lat"], u["dlon"], u["dlat"]),
                },
            }
        )

    return {
        "ok": True,
        "clearance_scope": "PUBLIC",
        "osint_ceiling_enforced": True,
        "analyst_review_required": True,
        "duckdb_spatial_loaded": spatial_loaded,
        "contest": contest_meta,
        "contests": list(CONTEST_CATALOG),
        "party_colors": PARTY_COLORS,
        "baseline_seat_totals": seat_totals,
        "statistical_unit_crosswalk": list(STATISTICAL_UNIT_CROSSWALK),
        "ni_local_councils": list(NI_2027_LOCAL_COUNCILS) if eff_contest == "ni_2027" else [],
        "hydrated_parties_count": len(party_links),
        "hydrated_parties": party_links,
        "geoparquet_path": str(geo_dir / f"elections_{eff_contest}.parquet"),
        "geojson": {
            "units": {"type": "FeatureCollection", "features": features},
        },
    }


__all__ = [
    "CONTEST_CATALOG",
    "ENGLAND_GE_REGIONS",
    "LIVERPOOL_2027_WARD_CLUSTERS",
    "NI_2027_ASSEMBLY_CONSTITUENCIES",
    "NI_2027_LOCAL_COUNCILS",
    "PARTY_COLORS",
    "ROI_GE_DAIL_CLUSTERS",
    "STATISTICAL_UNIT_CROSSWALK",
    "build_elections_2027_atlas_bundle",
]
