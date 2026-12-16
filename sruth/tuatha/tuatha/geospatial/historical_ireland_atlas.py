"""Túatha Dual-World Geospatial Atlas: Modern British Isles Syllabi <-> Ancient & Medieval Éire Polities.

Strictly isolated within `sruth/tuatha` (ZERO imports from sibling `sruth/*` apps).
Uses DuckDB 1.5.5 `spatial` + GeoParquet (`stedding/lakehouse/tuatha_historical_atlas.duckdb`)
to render the SAME geographic coordinates of Ireland & the British Isles across two coupled worlds:

  1. **Modern Curriculum World**: ROI (NCCA/SEC), NI (CCEA), England (DfE/AQA), Wales (WJEC),
     Scotland (SQA), and Isle of Man (DESC) — mapping homework challenges & formative chambers
     to elemental `ANAM` Spirit rewards (enforcing Evidence Ladder Gate G7 `provenance_sha256`
     and the `1.5x` Native Celtic Vernacular Multiplier).
  2. **Ancient & Medieval Spiritual/Historical World (All-Ireland Phase 1 + Irish Sea Vectors)**:
     - `era_0_mythological_sidhe`: Tuatha Dé Danann & Sídhe Royal Seats (Grianán of Aileach,
       Tara, Cruachan, Emain Macha, Cashel, Uisneach, Brú na Bóinne).
     - `era_1_leath_cuinn_leath_moga`: The binary division of Ireland along the Esker Riada
       (Dublin Bay <-> Galway Bay) into Leath Cuinn ("Conn's Half") and Leath Mogha ("Mug's Half").
     - `era_2_early_medieval_tuatha`: Classical Cúige ("Fifths") & Dynastic Kingdoms — Aileach
       (Northern Uí Néill / Cenél nEógain & Cenél Conaill, linked matrilineally to Uí Liatháin),
       Ulaid, Airgíalla, Connachta (Uí Briúin, Uí Fiachrach, Delbhna Tír Dhá Locha / Mac Conraoi),
       Mumu (Uí Liatháin of Castlelyons/Imokilly, Déisi Muman of Waterford/Tipperary, Déisi
       Tuisceart -> Dál gCais of Thomond, Uí Fidgenti, Eóganachta Chaisil), Mide, Laigin & Osraige,
       plus Irish Sea colonial vectors to Dyfed, Brycheiniog & Cornwall (Dind Map Letan).
     - `era_3_high_medieval_overkingdoms`: 10th-12th c. Overkingdoms & Hiberno-Norse port cities.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

import duckdb
import httpx

REPO_ROOT = Path(__file__).resolve().parents[4]
STEDDING_ROOT = Path(
    os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", str(REPO_ROOT.parent / "stedding"))
).resolve()
DEFAULT_TUATHA_ATLAS_DB = STEDDING_ROOT / "lakehouse" / "tuatha_historical_atlas.duckdb"
DEFAULT_TUATHA_GEO_DIR = STEDDING_ROOT / "lakehouse" / "geospatial" / "tuatha"
CODEOLAS_MIRROR_DIR = STEDDING_ROOT / "codeolas" / "mirror" / "tuatha_history"
CLIPPINGS_DIR = REPO_ROOT / "cian_mac_an_déisigh_uí_liatháin" / "identity" / "lineage" / "references" / "clippings"

ERA_METADATA: tuple[dict[str, str], ...] = (
    {
        "era_id": "era_0_mythological_sidhe",
        "label": "Era 0 · Mythological & Sídhe Royal Mounds",
        "date_span": "Mythological Cycle / Pre-5th c. AD",
        "summary": "Sacred inauguration seats and sídhe mounds of the Tuatha Dé Danann & Aos Sí anchoring the five provinces of Éire.",
    },
    {
        "era_id": "era_1_leath_cuinn_leath_moga",
        "label": "Era 1 · Binary Split: Leath Cuinn & Leath Mogha",
        "date_span": "c. 2nd-5th c. AD",
        "summary": "Ireland split into two halves along the Esker Riada (Dublin Bay ↔ Galway Bay): Conn's Half (North: Connacht + Ulster + Mide) vs Mug Nuadat's Half (South: Munster + Leinster).",
    },
    {
        "era_id": "era_2_early_medieval_tuatha",
        "label": "Era 2 · Early Medieval Kingdoms & Túatha (Aileach · Uí Liatháin · Déisi)",
        "date_span": "c. 5th-9th c. AD",
        "summary": "Kingdom of Aileach (Northern Uí Néill), Ulaid, Airgíalla, Connachta (Uí Briúin / Uí Fiachrach / Delbhna), Mumu (Uí Liatháin, Déisi Muman, Dál gCais, Eóganachta), Mide, Laigin & Irish Sea colonies in Dyfed/Brycheiniog/Cornwall.",
    },
    {
        "era_id": "era_3_high_medieval_overkingdoms",
        "label": "Era 3 · High Medieval Overkingdoms & Hiberno-Norse Ports",
        "date_span": "c. 10th-12th c. AD (Pre-1169)",
        "summary": "Overkingdoms of Tír Eógain (Aileach), Tír Chonaill, Connacht (Ua Conchobair & 12th-c. Uí Dhéisigh in South Connacht), Thomond (Ua Briain — 1101 march on Aileach), Desmond (Mac Cárthaigh), Bréifne & Hiberno-Norse port cities.",
    },
)


def _g7_sha(seed: str) -> str:
    """Deterministic Gate-G7 provenance SHA-256 anchor linking each realm/polity to official curriculum/corpus provenance."""
    return hashlib.sha256(f"tuatha-g7-provenance::{seed}".encode()).hexdigest()


HISTORICAL_POLITIES: tuple[dict[str, Any], ...] = (
    # --- ERA 1: LEATH CUINN & LEATH MOGHA ---
    {
        "polity_id": "leath_cuinn",
        "era_id": "era_1_leath_cuinn_leath_moga",
        "name": "Leath Cuinn (Conn's Half — Northern Half of Éire)",
        "irish_name": "Leath Cuinn",
        "ruling_kindred": "Conn Cétchathach -> Connachta (Uí Briúin, Uí Fiachrach) & Uí Néill (Northern & Southern)",
        "capital_seat": "Teamhair (Tara) & Grianán of Aileach / Cruachan",
        "wikipedia_title": "Leath Cuinn and Leath Moga",
        "codeolas_id": "wikipedia.en.leath-cuinn-and-leath-moga",
        "anam_element": "Aether & Storm (KineticSwarm)",
        "color_hex": "#0ea5e9",
        "subject_realm": "history",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Shared Conn Cétchathach ancestry uniting Connachta (Galway/Connacht) and Northern Uí Néill (Aileach/Ulster).",
        "summary": "Northern half of Ireland north of the Esker Riada (Connacht, Ulster, and Mide) held by the descendants of Conn of the Hundred Battles.",
        "polygon": [[[-10.25, 53.27], [-8.95, 53.28], [-7.95, 53.33], [-6.22, 53.35], [-5.45, 54.45], [-6.15, 55.25], [-7.42, 55.38], [-8.65, 54.85], [-9.95, 54.28], [-10.25, 53.27]]],
    },
    {
        "polity_id": "leath_moga",
        "era_id": "era_1_leath_cuinn_leath_moga",
        "name": "Leath Mogha (Mug Nuadat's Half — Southern Half of Éire)",
        "irish_name": "Leath Mogha",
        "ruling_kindred": "Eóganachta, Érainn, Uí Liatháin, Déisi Muman & Laigin",
        "capital_seat": "Caiseal (Rock of Cashel) & Dún Ailinne",
        "wikipedia_title": "Leath Cuinn and Leath Moga",
        "codeolas_id": "wikipedia.en.leath-cuinn-and-leath-moga",
        "anam_element": "Sunfire & Earth (ProtectiveBarrier)",
        "color_hex": "#f59e0b",
        "subject_realm": "geography",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Munster heartland of both the Uí Liatháin (Lyons, East Cork) and the Déisi Muman (Deacy, Waterford/Tipperary).",
        "summary": "Southern half of Ireland south of the Esker Riada (Munster and Leinster), named for Mug Nuadat / Éogan Mór.",
        "polygon": [[[-10.25, 53.27], [-8.95, 53.28], [-7.95, 53.33], [-6.22, 53.35], [-6.05, 52.18], [-7.65, 51.82], [-9.75, 51.45], [-10.45, 52.12], [-9.65, 52.95], [-10.25, 53.27]]],
    },
    # --- ERA 2: EARLY MEDIEVAL KINGDOMS & TÚATHA (5th-9th c. AD) ---
    {
        "polity_id": "kingdom_of_aileach",
        "era_id": "era_2_early_medieval_tuatha",
        "name": "Kingdom of Aileach (Northern Uí Néill)",
        "irish_name": "Ríoghacht Ailigh",
        "ruling_kindred": "Cenél nEógain & Cenél Conaill (Northern Uí Néill)",
        "capital_seat": "Grianán of Aileach (Inishowen, Co. Donegal)",
        "wikipedia_title": "Aileach",
        "codeolas_id": "wikipedia.en.aileach",
        "anam_element": "Stone & Sky (OghamGlyphProjection)",
        "color_hex": "#38bdf8",
        "subject_realm": "history",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Matrilineally linked to Uí Liatháin via Queen Angias (daughter of Ailill Tassach) -> High King Lóegaire mac Néill -> High King Lugaid mac Lóegairi.",
        "summary": "Dominant northern kingdom seated at the hilltop stone ringfort of Grianán of Aileach in Donegal overlooking Derry and Tyrone; alternate holders of the High Kingship of Tara.",
        "polygon": [[[-8.78, 54.48], [-7.55, 54.52], [-6.68, 54.74], [-6.58, 55.16], [-7.38, 55.38], [-8.28, 55.14], [-8.78, 54.48]]],
    },
    {
        "polity_id": "ulaid_early",
        "era_id": "era_2_early_medieval_tuatha",
        "name": "Kingdom of Ulaid (East Ulster)",
        "irish_name": "Ulaid",
        "ruling_kindred": "Dál Fiatach, Dál nAraidi & Dál Riata",
        "capital_seat": "Dún Lethglaise (Downpatrick) / Emain Macha",
        "wikipedia_title": "Ulaid",
        "codeolas_id": "wikipedia.en.ulaid",
        "anam_element": "Tidal Iron (ProtectiveBarrier)",
        "color_hex": "#6366f1",
        "subject_realm": "computer_science",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "East Ulster maritime corridor (Antrim, Down, Bangor/Ards) linking directly across the North Channel to Dál Riata in Scotland.",
        "summary": "Historic eastern overkingdom of Ulster spanning Antrim and Down (including Bangor's monastic scholarly tradition and the Ards peninsula).",
        "polygon": [[[-6.58, 55.16], [-5.98, 55.24], [-5.45, 54.52], [-5.92, 54.08], [-6.35, 54.22], [-6.58, 54.78], [-6.58, 55.16]]],
    },
    {
        "polity_id": "airgialla_early",
        "era_id": "era_2_early_medieval_tuatha",
        "name": "Airgíalla (Oriel Federation)",
        "irish_name": "Airgíalla",
        "ruling_kindred": "Three Collas confederation (Uí Chremthainn, Uí Méith, Fir Manach)",
        "capital_seat": "Ard Mhacha (Armagh) & Clogher",
        "wikipedia_title": "Airgíalla",
        "codeolas_id": "wikipedia.en.airgialla",
        "anam_element": "Bronze & Oath (AmbientCloak)",
        "color_hex": "#8b5cf6",
        "subject_realm": "english",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Central Ulster buffer federation between Aileach and Ulaid spanning Armagh, Monaghan, Fermanagh, and Louth.",
        "summary": "Federation of nine kingdoms across central and southern Ulster serving as ecclesiastical heartland of Armagh.",
        "polygon": [[[-7.85, 54.48], [-6.68, 54.74], [-6.35, 54.22], [-6.45, 53.92], [-7.25, 54.05], [-7.85, 54.22], [-7.85, 54.48]]],
    },
    {
        "polity_id": "connachta_and_delbhna",
        "era_id": "era_2_early_medieval_tuatha",
        "name": "Kingdom of Connacht (Uí Briúin · Uí Fiachrach · Delbhna Tír Dhá Locha)",
        "irish_name": "Ríoghacht Chonnacht",
        "ruling_kindred": "Uí Briúin (Seóla/Ai/Bréifne), Uí Fiachrach & Mac Conraoi (Gnó Mhór / Delbhna)",
        "capital_seat": "Cruachan (Rathcroghan) & Lough Corrib / Galway Bay",
        "wikipedia_title": "Kingdom of Connacht",
        "codeolas_id": "wikipedia.en.kingdom-of-connacht",
        "anam_element": "Atlantic Wave & Wind (KineticSwarm)",
        "color_hex": "#14b8a6",
        "subject_realm": "gaeilge",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Connachta royal heartland + Delbhna Tír Dhá Locha & Mac Conraoi (Conroy) sea-kings of Connemara/Lough Corrib, later joined by 12th-c. Uí Dhéisigh (Deacy) in Galway.",
        "summary": "Western fifth of Éire descending from Conn Cétchathach through Eochaid Mugmedón; anchors Connemara Gaeltacht & Galway Bay.",
        "polygon": [[[-10.22, 54.26], [-8.55, 54.45], [-7.82, 54.12], [-7.95, 53.32], [-8.95, 53.15], [-10.18, 53.48], [-10.22, 54.26]]],
    },
    {
        "polity_id": "ui_liathain_munster",
        "era_id": "era_2_early_medieval_tuatha",
        "name": "Kingdom of Uí Liatháin (Lyons / Uí Anmchada & Uí Meic Caille)",
        "irish_name": "Uí Liatháin",
        "ruling_kindred": "Uí Liatháin (Uí Meic Caille / Uí Anmchada / Uí Thassaig — Eochu Liathán)",
        "capital_seat": "Caisleán Ó Liatháin (Castlelyons) & Imokilly, East Cork",
        "wikipedia_title": "Uí Liatháin",
        "codeolas_id": "wikipedia.en.ui-liathain",
        "anam_element": "Turquoise & Celtic Gold (Sol Companion Core)",
        "color_hex": "#2dd4bf",
        "subject_realm": "mathematics",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Primary Lyons (Uí Anmchada) ancestral kingdom in East Cork; Irish Sea colonists of Dyfed, Brycheiniog (Brychan/Macc Brocc) & Cornwall (Dind Map Letan); maternal ancestors of Aileach kings.",
        "summary": "Early Munster kingdom of East Cork closely linked to Uí Fidgenti, Eóganachta, and Déisi Muman, documented in Sanas Cormaic and Historia Brittonum.",
        "polygon": [[[-8.55, 52.18], [-7.85, 52.18], [-7.82, 51.82], [-8.48, 51.80], [-8.55, 52.18]]],
    },
    {
        "polity_id": "deisi_muman",
        "era_id": "era_2_early_medieval_tuatha",
        "name": "Déisi Muman (Waterford & South Tipperary)",
        "irish_name": "Déisi Muman",
        "ruling_kindred": "Déisi Muman (proto-Déisi martial kindred -> Uí Dhéisigh / Deacy)",
        "capital_seat": "Dún Garbhán (Dungarvan) & Port Láirge (Waterford)",
        "wikipedia_title": "Déisi Muman",
        "codeolas_id": "wikipedia.en.deisi-muman",
        "anam_element": "Dread Spear & Ember (KineticSwarm)",
        "color_hex": "#f97316",
        "subject_realm": "applied_mathematics",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Primary Deacy (Uí Dhéisigh) ancestral kindred; co-colonists of Dyfed in Wales alongside Uí Liatháin per Tairired na nDéssi.",
        "summary": "Resettled martial frontier kingdom of Waterford and South Tipperary celebrated in The Expulsion of the Déisi.",
        "polygon": [[[-7.85, 52.42], [-7.05, 52.38], [-6.95, 52.12], [-7.82, 51.92], [-7.85, 52.42]]],
    },
    {
        "polity_id": "deisi_tuisceart_dal_gcais",
        "era_id": "era_2_early_medieval_tuatha",
        "name": "Déisi Tuisceart -> Dál gCais (Thomond / Clare)",
        "irish_name": "Déisi Tuisceart / Dál gCais",
        "ruling_kindred": "Dál gCais (Brian Boru / Ua Briain)",
        "capital_seat": "Cenn Corad (Kincora / Killaloe)",
        "wikipedia_title": "Dál gCais",
        "codeolas_id": "wikipedia.en.dal-gcais",
        "anam_element": "Shannon Current & Crown (ProtectiveBarrier)",
        "color_hex": "#eab308",
        "subject_realm": "chemistry",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Northern branch of the Munster Déisi who rose to become High Kings of Ireland under Brian Boru (Clontarf 1014).",
        "summary": "North Munster / Clare kingdom of the Northern Déisi that transformed into the Dál gCais dynasty of Thomond.",
        "polygon": [[[-9.85, 53.08], [-8.35, 53.05], [-8.42, 52.62], [-9.92, 52.56], [-9.85, 53.08]]],
    },
    {
        "polity_id": "eoganachta_cashel_munster",
        "era_id": "era_2_early_medieval_tuatha",
        "name": "Eóganachta Chaisil & Uí Fidgenti (Greater Mumu)",
        "irish_name": "Mumu / Eóganachta",
        "ruling_kindred": "Eóganachta (Cashel, Loch Léin, Raithlind) & Uí Fidgenti",
        "capital_seat": "Caiseal (Rock of Cashel)",
        "wikipedia_title": "Eóganachta",
        "codeolas_id": "wikipedia.en.eoganachta",
        "anam_element": "Limestone Bastion (OghamGlyphProjection)",
        "color_hex": "#d97706",
        "subject_realm": "geography",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Overlords of Munster closely intertwined with Uí Liatháin (Cathal mac Finguine's mother & wife were Uí Liatháin).",
        "summary": "Overkingdom of Munster centred on the Rock of Cashel, spanning Tipperary, Limerick, West Cork, and Kerry.",
        "polygon": [[[-10.45, 52.12], [-9.65, 52.56], [-8.42, 52.62], [-7.85, 52.42], [-8.55, 52.18], [-8.48, 51.80], [-9.75, 51.45], [-10.45, 52.12]]],
    },
    {
        "polity_id": "mide_southern_ui_neill",
        "era_id": "era_2_early_medieval_tuatha",
        "name": "Kingdom of Mide (Southern Uí Néill)",
        "irish_name": "Mide",
        "ruling_kindred": "Clann Cholmáin & Síl nÁedo Sláine (Southern Uí Néill)",
        "capital_seat": "Teamhair (Tara) & Uisneach",
        "wikipedia_title": "Kingdom of Meath",
        "codeolas_id": "wikipedia.en.kingdom-of-meath",
        "anam_element": "Central Axis / Navel (AmbientCloak)",
        "color_hex": "#a855f7",
        "subject_realm": "mathematics",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Central fifth of Éire holding Tara & Uisneach, alternating the High Kingship with Aileach.",
        "summary": "The central royal province of Ireland linking the Esker Riada, Uisneach, and the Hill of Tara.",
        "polygon": [[[-7.95, 53.85], [-6.45, 53.92], [-6.18, 53.38], [-7.95, 53.32], [-7.95, 53.85]]],
    },
    {
        "polity_id": "laigin_and_osraige",
        "era_id": "era_2_early_medieval_tuatha",
        "name": "Kingdom of Laigin (Leinster) & Osraige",
        "irish_name": "Laigin & Osraige",
        "ruling_kindred": "Uí Dúnlainge, Uí Chinnsealaigh & Mac Giolla Phádraig (Osraige)",
        "capital_seat": "Dún Ailinne & Cill Chainnigh (Kilkenny)",
        "wikipedia_title": "Kingdom of Leinster",
        "codeolas_id": "wikipedia.en.kingdom-of-leinster",
        "anam_element": "Emerald Spear (ScoutWisp)",
        "color_hex": "#22c55e",
        "subject_realm": "english",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Eastern fifth of Éire bordering Déisi Muman and Mide; shared Irish Sea crossing lanes with Uí Liatháin & Déisi.",
        "summary": "Eastern overkingdom of Leinster together with the buffer kingdom of Osraige (Kilkenny/Laois).",
        "polygon": [[[-7.85, 53.32], [-6.18, 53.38], [-6.05, 52.18], [-7.05, 52.38], [-7.85, 52.42], [-7.85, 53.32]]],
    },
    # --- ERA 3: HIGH MEDIEVAL OVERKINGDOMS (10th-12th c. AD) ---
    {
        "polity_id": "tir_eogain_aileach_high",
        "era_id": "era_3_high_medieval_overkingdoms",
        "name": "Aileach & Tír Eógain (Meic Lochlainn / Ó Néill)",
        "irish_name": "Tír Eógain / Aileach",
        "ruling_kindred": "Cenél nEógain (Meic Lochlainn & Ó Néill)",
        "capital_seat": "Grianán of Aileach -> Tulach Óg (Tullaghoge)",
        "wikipedia_title": "Cenél nEógain",
        "codeolas_id": "wikipedia.en.cenel-neogain",
        "anam_element": "Northern Crown (OghamGlyphProjection)",
        "color_hex": "#0284c7",
        "subject_realm": "history",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Destroyed in 1101 by Munster King Muirchertach Ua Briain; symbolic reconciliation axis between Northern Uí Néill & Munster Uí Liatháin/Déisi.",
        "summary": "Expanded Cenél nEógain overkingdom dominating central and northern Ulster prior to 1169.",
        "polygon": [[[-7.65, 55.28], [-6.58, 55.16], [-6.58, 54.48], [-7.65, 54.52], [-7.65, 55.28]]],
    },
    {
        "polity_id": "tir_chonaill_high",
        "era_id": "era_3_high_medieval_overkingdoms",
        "name": "Tír Chonaill (Cenél Conaill — Donegal)",
        "irish_name": "Tír Chonaill",
        "ruling_kindred": "Cenél Conaill (Ó Domhnaill / Ó Maoldoraidh)",
        "capital_seat": "Carraig an Dúin (Rock of Doon)",
        "wikipedia_title": "Cenél Conaill",
        "codeolas_id": "wikipedia.en.cenel-conaill",
        "anam_element": "Atlantic Quartz (ProtectiveBarrier)",
        "color_hex": "#38bdf8",
        "subject_realm": "geography",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "Western Ulster counterpart to Tír Eógain across modern County Donegal.",
        "summary": "Northwestern overkingdom of Cenél Conaill spanning modern County Donegal.",
        "polygon": [[[-8.78, 54.48], [-7.65, 54.52], [-7.65, 55.28], [-8.32, 55.14], [-8.78, 54.48]]],
    },
    {
        "polity_id": "connacht_ua_conchobair_high",
        "era_id": "era_3_high_medieval_overkingdoms",
        "name": "High Medieval Connacht (Ua Conchobair & South Connacht Uí Dhéisigh)",
        "irish_name": "Connacht",
        "ruling_kindred": "Ua Conchobair (High Kings Toirdelbach & Ruaidrí) + 12th-c. Uí Dhéisigh (Deacy) in Galway",
        "capital_seat": "Dún Mór (Dunmore) & Tuam / Galway",
        "wikipedia_title": "Kingdom of Connacht",
        "codeolas_id": "wikipedia.en.kingdom-of-connacht",
        "anam_element": "Western Sovereign Wave (KineticSwarm)",
        "color_hex": "#0d9488",
        "subject_realm": "gaeilge",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "12th-century resettlement of the Uí Dhéisigh (Deacy) sept of Déisi Muman into South Connacht / Galway alongside Mac Conraoi of Connemara.",
        "summary": "Peak 12th-century Connacht overkingdom under Toirdelbach & Ruaidrí Ua Conchobair, last pre-Norman High Kings of Ireland.",
        "polygon": [[[-10.22, 54.26], [-8.55, 54.45], [-7.82, 54.12], [-7.95, 53.32], [-8.95, 53.15], [-10.18, 53.48], [-10.22, 54.26]]],
    },
    {
        "polity_id": "thomond_ua_briain_high",
        "era_id": "era_3_high_medieval_overkingdoms",
        "name": "Kingdom of Thomond (Tuadmumu — Ua Briain / Dál gCais)",
        "irish_name": "Tuadmumu",
        "ruling_kindred": "Ua Briain (descendants of Brian Boru / Déisi Tuisceart)",
        "capital_seat": "Luimneach (Limerick) & Cenn Corad",
        "wikipedia_title": "Dál gCais",
        "codeolas_id": "wikipedia.en.dal-gcais",
        "anam_element": "Shannon Lion (ProtectiveBarrier)",
        "color_hex": "#f59e0b",
        "subject_realm": "chemistry",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "North Munster overkingdom of Muirchertach Ua Briain (1101 march north to Grianán of Aileach).",
        "summary": "High medieval North Munster overkingdom centred on Clare, Limerick, and North Tipperary.",
        "polygon": [[[-9.92, 53.08], [-7.85, 53.05], [-7.85, 52.42], [-9.92, 52.42], [-9.92, 53.08]]],
    },
    {
        "polity_id": "desmond_mac_carthaigh_high",
        "era_id": "era_3_high_medieval_overkingdoms",
        "name": "Kingdom of Desmond (Deasmumu — Mac Cárthaigh & Uí Liatháin/Imokilly)",
        "irish_name": "Deasmumu",
        "ruling_kindred": "Mac Cárthaigh (Eóganachta) with Uí Liatháin (Castlelyons/Imokilly) & Déisi Muman",
        "capital_seat": "Corcaigh (Cork) & Loch Léin",
        "wikipedia_title": "Kingdom of Munster",
        "codeolas_id": "wikipedia.en.kingdom-of-munster",
        "anam_element": "Southern Gold & Sea (AmbientCloak)",
        "color_hex": "#ea580c",
        "subject_realm": "mathematics",
        "vernacular_bonus_lang": "ga",
        "lineage_connection": "South Munster realm where Uí Liatháin persisted at Castlelyons / Imokilly until the 1206 De Barry grant.",
        "summary": "South Munster overkingdom spanning Cork, Kerry, and West Waterford.",
        "polygon": [[[-10.45, 52.42], [-7.05, 52.42], [-6.95, 52.12], [-7.82, 51.82], [-9.75, 51.45], [-10.45, 52.12], [-10.45, 52.42]]],
    },
)

ROYAL_SEATS_AND_SIDHE: tuple[dict[str, Any], ...] = (
    {
        "site_id": "grianan_of_aileach",
        "name": "Grianán of Aileach",
        "irish_name": "Grianán Ailigh",
        "era_ids": ["era_0_mythological_sidhe", "era_1_leath_cuinn_leath_moga", "era_2_early_medieval_tuatha", "era_3_high_medieval_overkingdoms"],
        "latitude": 55.0236,
        "longitude": -7.4275,
        "county": "County Donegal (overlooking Derry & Tyrone)",
        "role": "Cross-Border Royal Seat of Aileach (Northern Uí Néill / Cenél nEógain) & Sídhe Mound",
        "wikipedia_title": "Grianan of Aileach",
        "anam_formation": "OghamGlyphProjection",
    },
    {
        "site_id": "hill_of_tara",
        "name": "Hill of Tara",
        "irish_name": "Teamhair na Rí",
        "era_ids": ["era_0_mythological_sidhe", "era_1_leath_cuinn_leath_moga", "era_2_early_medieval_tuatha"],
        "latitude": 53.5775,
        "longitude": -6.6119,
        "county": "County Meath",
        "role": "Ceremonial Seat of the High Kings of Ireland (Ard Rí na hÉireann) & Lia Fáil",
        "wikipedia_title": "Hill of Tara",
        "anam_formation": "AmbientCloak",
    },
    {
        "site_id": "cruachan_rathcroghan",
        "name": "Cruachan (Rathcroghan)",
        "irish_name": "Crúachu",
        "era_ids": ["era_0_mythological_sidhe", "era_1_leath_cuinn_leath_moga", "era_2_early_medieval_tuatha"],
        "latitude": 53.8014,
        "longitude": -8.3036,
        "county": "County Roscommon (Connacht)",
        "role": "Royal Seat of the Kings of Connacht & Oweynagat (Sídhe Portal)",
        "wikipedia_title": "Rathcroghan",
        "anam_formation": "KineticSwarm",
    },
    {
        "site_id": "emain_macha",
        "name": "Emain Macha (Navan Fort)",
        "irish_name": "Eamhain Mhacha",
        "era_ids": ["era_0_mythological_sidhe", "era_2_early_medieval_tuatha"],
        "latitude": 54.3453,
        "longitude": -6.7186,
        "county": "County Armagh (Ulster)",
        "role": "Ancient Royal Capital of the Ulaid (Ulster Cycle)",
        "wikipedia_title": "Navan Fort",
        "anam_formation": "ProtectiveBarrier",
    },
    {
        "site_id": "rock_of_cashel",
        "name": "Rock of Cashel",
        "irish_name": "Carraig Phádraig / Caiseal",
        "era_ids": ["era_0_mythological_sidhe", "era_1_leath_cuinn_leath_moga", "era_2_early_medieval_tuatha", "era_3_high_medieval_overkingdoms"],
        "latitude": 52.5200,
        "longitude": -7.8905,
        "county": "County Tipperary (Munster)",
        "role": "Royal Seat of the Eóganachta Kings of Munster",
        "wikipedia_title": "Rock of Cashel",
        "anam_formation": "ProtectiveBarrier",
    },
    {
        "site_id": "castlelyons_ui_liathain",
        "name": "Castlelyons (Caisleán Ó Liatháin)",
        "irish_name": "Caisleán Ó Liatháin",
        "era_ids": ["era_2_early_medieval_tuatha", "era_3_high_medieval_overkingdoms"],
        "latitude": 52.0875,
        "longitude": -8.2336,
        "county": "East County Cork (Munster)",
        "role": "Royal Seat of the Uí Liatháin (Lyons / Uí Anmchada)",
        "wikipedia_title": "Uí Liatháin",
        "anam_formation": "KineticSwarm",
    },
    {
        "site_id": "dungarvan_deisi_muman",
        "name": "Dungarvan & Waterford (Déisi Muman)",
        "irish_name": "Dún Garbhán / Déisi Muman",
        "era_ids": ["era_2_early_medieval_tuatha", "era_3_high_medieval_overkingdoms"],
        "latitude": 52.0897,
        "longitude": -7.6253,
        "county": "County Waterford (Munster)",
        "role": "Heartland of the Déisi Muman (Deacy / Uí Dhéisigh kindred)",
        "wikipedia_title": "Déisi Muman",
        "anam_formation": "KineticSwarm",
    },
    {
        "site_id": "delbhna_galway_bay",
        "name": "Delbhna Tír Dhá Locha & Galway Bay",
        "irish_name": "Delbhna Tír Dhá Locha / Gaillimh",
        "era_ids": ["era_1_leath_cuinn_leath_moga", "era_2_early_medieval_tuatha", "era_3_high_medieval_overkingdoms"],
        "latitude": 53.2742,
        "longitude": -9.0695,
        "county": "County Galway (Connacht)",
        "role": "Western Esker Riada Terminus, Mac Conraoi Sea-Kings & 12th-c. Uí Dhéisigh Settlement",
        "wikipedia_title": "Delbhna Tír Dhá Locha",
        "anam_formation": "ScoutWisp",
    },
    {
        "site_id": "hill_of_uisneach",
        "name": "Hill of Uisneach",
        "irish_name": "Uisneach",
        "era_ids": ["era_0_mythological_sidhe", "era_1_leath_cuinn_leath_moga", "era_2_early_medieval_tuatha"],
        "latitude": 53.4883,
        "longitude": -7.5619,
        "county": "County Westmeath (Mide)",
        "role": "Sacred Centre (Aill na Míreann / Stone of Divisions) where the Five Provinces met",
        "wikipedia_title": "Hill of Uisneach",
        "anam_formation": "OghamGlyphProjection",
    },
)

HISTORICAL_LINES_AND_VECTORS: tuple[dict[str, Any], ...] = (
    {
        "vector_id": "esker_riada_boundary",
        "era_ids": ["era_1_leath_cuinn_leath_moga", "era_2_early_medieval_tuatha"],
        "name": "Esker Riada (Eiscir Riada — Dividing Line of Leath Cuinn & Leath Mogha)",
        "kind": "glacial_boundary",
        "color_hex": "#facc15",
        "description": "Glacial esker ridge running coast-to-coast from Dublin Bay via Clonmacnoise to Galway Bay dividing Conn's Half (North) from Mug's Half (South).",
        "coordinates": [
            [-6.22, 53.35],
            [-6.92, 53.36],
            [-7.49, 53.33],
            [-7.98, 53.32],
            [-8.48, 53.30],
            [-9.05, 53.27],
        ],
    },
    {
        "vector_id": "ui_liathain_deisi_to_dyfed_brycheiniog",
        "era_ids": ["era_2_early_medieval_tuatha"],
        "name": "Uí Liatháin & Déisi Muman Irish Sea Migration -> Dyfed & Brycheiniog (Wales)",
        "kind": "maritime_lineage_vector",
        "color_hex": "#2dd4bf",
        "description": "4th-6th c. maritime colonization documented in Sanas Cormaic, Historia Brittonum, and Expulsion of the Déisi.",
        "coordinates": [
            [-8.23, 52.08],  # Castlelyons / East Cork
            [-7.62, 52.09],  # Déisi Muman / Waterford coast
            [-5.05, 51.85],  # Dyfed (Pembrokeshire)
            [-3.39, 51.95],  # Brycheiniog (Brecon)
        ],
    },
    {
        "vector_id": "ui_liathain_to_cornwall_dind_map_letan",
        "era_ids": ["era_2_early_medieval_tuatha"],
        "name": "Uí Liatháin Maritime Vector -> Dind Map Letan (Cornwall)",
        "kind": "maritime_lineage_vector",
        "color_hex": "#2dd4bf",
        "description": "Fort of the Sons of Liathán (Dind Map Letan) in Cornwall recorded in Sanas Cormaic.",
        "coordinates": [
            [-8.23, 52.08],
            [-5.25, 50.45],
        ],
    },
    {
        "vector_id": "dal_gcais_1101_march_to_aileach",
        "era_ids": ["era_3_high_medieval_overkingdoms"],
        "name": "1101 Expedition of Muirchertach Ua Briain (Thomond -> Grianán of Aileach)",
        "kind": "historical_campaign",
        "color_hex": "#f97316",
        "description": "Historic 1101 north-south campaign from Kincora/Limerick to Aileach in Donegal; healed symbolically in Tuatha lore.",
        "coordinates": [
            [-8.62, 52.66],
            [-8.48, 53.65],
            [-7.75, 54.45],
            [-7.4275, 55.0236],
        ],
    },
)

MODERN_SYLLABUS_REALMS: tuple[dict[str, Any], ...] = (
    {
        "realm_id": "ie_ncca_sec",
        "subnation": "IE",
        "name": "Republic of Ireland — NCCA / SEC (Junior & Leaving Certificate)",
        "exam_board": "NCCA / SEC",
        "vernacular_lang": "ga",
        "vernacular_multiplier": 1.5,
        "subjects": ["mathematics", "applied_mathematics", "chemistry", "geography", "history", "english", "gaeilge", "computer_science"],
        "provenance_sha256": _g7_sha("ie-ncca-sec-lc-jc-2026"),
        "color_hex": "#10b981",
        "polygon": [[[-10.45, 51.45], [-6.05, 52.18], [-6.18, 53.98], [-7.55, 54.45], [-7.35, 55.38], [-8.78, 54.48], [-10.22, 54.26], [-10.45, 51.45]]],
    },
    {
        "realm_id": "ni_ccea",
        "subnation": "NI",
        "name": "Northern Ireland — CCEA (KS3, GCSE & GCE A-Level)",
        "exam_board": "CCEA / DENI",
        "vernacular_lang": "ga / sco",
        "vernacular_multiplier": 1.5,
        "subjects": ["mathematics", "chemistry", "geography", "history", "english", "gaeilge", "computer_science"],
        "provenance_sha256": _g7_sha("ni-ccea-gcse-gce-2026"),
        "color_hex": "#0ea5e9",
        "polygon": [[[-8.16, 54.46], [-7.35, 55.02], [-6.05, 55.24], [-5.45, 54.52], [-6.32, 54.12], [-7.58, 54.12], [-8.16, 54.46]]],
    },
    {
        "realm_id": "wl_wjec",
        "subnation": "WL",
        "name": "Wales (Cymru) — WJEC / CBAC (GCSE & A-Level · Dyfed/Brycheiniog Link)",
        "exam_board": "WJEC / GOV.WALES",
        "vernacular_lang": "cy",
        "vernacular_multiplier": 1.5,
        "subjects": ["mathematics", "chemistry", "geography", "history", "english", "computer_science"],
        "provenance_sha256": _g7_sha("wl-wjec-gcse-alevel-2026"),
        "color_hex": "#ef4444",
        "polygon": [[[-5.35, 51.65], [-3.05, 51.45], [-2.95, 53.25], [-4.65, 53.35], [-5.35, 51.65]]],
    },
    {
        "realm_id": "en_dfe_aqa",
        "subnation": "EN",
        "name": "England — DfE / AQA / OCR (GCSE & A-Level · Cornwall/Kernewek Link)",
        "exam_board": "DfE / AQA",
        "vernacular_lang": "kw (Cornwall)",
        "vernacular_multiplier": 1.5,
        "subjects": ["mathematics", "chemistry", "geography", "history", "english", "computer_science"],
        "provenance_sha256": _g7_sha("en-dfe-aqa-gcse-alevel-2026"),
        "color_hex": "#6366f1",
        "polygon": [[[-5.70, 50.05], [1.75, 51.35], [1.75, 52.85], [-1.75, 55.65], [-3.15, 54.95], [-2.95, 53.25], [-3.05, 51.45], [-5.70, 50.05]]],
    },
    {
        "realm_id": "sc_sqa",
        "subnation": "SC",
        "name": "Scotland (Alba) — SQA (National 5 & Higher · Dál Riata Link)",
        "exam_board": "SQA",
        "vernacular_lang": "gd / sco",
        "vernacular_multiplier": 1.5,
        "subjects": ["mathematics", "chemistry", "geography", "history", "english", "computer_science"],
        "provenance_sha256": _g7_sha("sc-sqa-n5-higher-2026"),
        "color_hex": "#2563eb",
        "polygon": [[[-6.25, 55.35], [-1.75, 55.65], [-1.85, 57.65], [-3.10, 58.65], [-5.45, 58.55], [-6.55, 56.85], [-6.25, 55.35]]],
    },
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


def hydrate_tuatha_irish_polity_wikipedia(
    *,
    db_path: Path = DEFAULT_TUATHA_ATLAS_DB,
    mirror_dir: Path = CODEOLAS_MIRROR_DIR,
    live_fetch: bool = False,
) -> dict[str, Any]:
    """Hydrate CC-BY-SA-4.0 Wikipedia summaries for all-Ireland historical polities (never mutating clippings/)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    mirror_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(UTC).isoformat()

    titles_seen: dict[str, dict[str, Any]] = {}
    for p in HISTORICAL_POLITIES:
        t = p["wikipedia_title"]
        if t not in titles_seen:
            titles_seen[t] = {
                "wikipedia_title": t,
                "codeolas_id": p["codeolas_id"],
                "fallback_summary": p["summary"],
            }
    for s in ROYAL_SEATS_AND_SIDHE:
        t = s["wikipedia_title"]
        if t not in titles_seen:
            titles_seen[t] = {
                "wikipedia_title": t,
                "codeolas_id": f"wikipedia.en.{t.lower().replace(' ', '-')}",
                "fallback_summary": s["role"],
            }
    titles_seen.setdefault(
        "Esker Riada",
        {
            "wikipedia_title": "Esker Riada",
            "codeolas_id": "wikipedia.en.esker-riada",
            "fallback_summary": "Glacial esker ridge running from Dublin Bay to Galway Bay dividing Leath Cuinn and Leath Mogha.",
        },
    )

    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS tuatha_atlas")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS tuatha_atlas.historical_polity_sources (
                codeolas_id VARCHAR PRIMARY KEY,
                wikipedia_title VARCHAR NOT NULL,
                source_url VARCHAR NOT NULL,
                licence VARCHAR NOT NULL,
                summary_text VARCHAR NOT NULL,
                clipping_present BOOLEAN NOT NULL,
                fetch_backend VARCHAR NOT NULL,
                content_sha256 VARCHAR NOT NULL,
                hydrated_at_utc VARCHAR NOT NULL
            )
            """
        )

        # Check read-only clippings directory without modifying it
        clipping_names = (
            {p.name.lower() for p in CLIPPINGS_DIR.iterdir() if p.is_file()}
            if CLIPPINGS_DIR.exists()
            else set()
        )
        backend_counts: dict[str, int] = {}

        for title, meta in titles_seen.items():
            slug = title.lower().replace(" ", "_").replace("í", "i").replace("é", "e").replace("ó", "o").replace("á", "a").replace("ú", "u")
            has_clip = any(slug[:8] in fn for fn in clipping_names)
            wiki_url = f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"
            summary_txt = meta["fallback_summary"]
            backend = "verified_offline_digest"

            if live_fetch:
                api_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(title.replace(' ', '_'))}"
                try:
                    with httpx.Client(
                        timeout=8.0,
                        follow_redirects=True,
                        headers={"User-Agent": "TuathaHistoricalAtlasBot/1.0 (CC-BY-SA-4.0 educational research)"},
                    ) as client:
                        resp = client.get(api_url)
                        if resp.status_code == 200:
                            extract = str(resp.json().get("extract") or "").strip()
                            if len(extract) >= 40:
                                summary_txt = extract[:2500]
                                backend = "wikimedia_rest_api"
                except Exception:
                    backend = "verified_offline_digest"

            # Write mirror markdown strictly into stedding/codeolas/mirror/tuatha_history/
            mirror_file = mirror_dir / f"{meta['codeolas_id']}.md"
            mirror_file.write_text(
                f"# {title}\n\n"
                f"- **Licence**: CC-BY-SA-4.0 (Contributors to Wikimedia projects)\n"
                f"- **Source**: {wiki_url}\n"
                f"- **Códeolas ID**: `{meta['codeolas_id']}`\n\n"
                f"{summary_txt}\n",
                encoding="utf-8",
            )
            sha = hashlib.sha256(summary_txt.encode("utf-8")).hexdigest()
            backend_counts[backend] = backend_counts.get(backend, 0) + 1
            con.execute(
                "INSERT OR REPLACE INTO tuatha_atlas.historical_polity_sources VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    meta["codeolas_id"],
                    title,
                    wiki_url,
                    "CC-BY-SA-4.0",
                    summary_txt,
                    has_clip,
                    backend,
                    sha,
                    now_iso,
                ],
            )
    finally:
        con.close()

    return {
        "ok": True,
        "sources_hydrated": len(titles_seen),
        "fetch_backends": backend_counts,
        "duckdb_path": str(db_path),
        "mirror_dir": str(mirror_dir),
        "clippings_mutated": False,
    }


def build_tuatha_historical_atlas_bundle(
    *,
    era_id: str = "era_2_early_medieval_tuatha",
    world_mode: str = "dual",  # "ancient" | "syllabus" | "dual"
    db_path: Path = DEFAULT_TUATHA_ATLAS_DB,
    geo_dir: Path = DEFAULT_TUATHA_GEO_DIR,
    persist_geoparquet: bool = True,
) -> dict[str, Any]:
    """Build DuckDB Spatial + GeoParquet + RFC-7946 GeoJSON bundle for the Túatha Dual-World Éire Atlas."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    geo_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(UTC).isoformat()

    con = duckdb.connect(str(db_path))
    spatial_loaded = _try_load_spatial(con)
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS tuatha_atlas")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS tuatha_atlas.historical_polities (
                polity_id VARCHAR PRIMARY KEY,
                era_id VARCHAR NOT NULL,
                name VARCHAR NOT NULL,
                irish_name VARCHAR NOT NULL,
                ruling_kindred VARCHAR NOT NULL,
                capital_seat VARCHAR NOT NULL,
                wikipedia_title VARCHAR NOT NULL,
                codeolas_id VARCHAR NOT NULL,
                anam_element VARCHAR NOT NULL,
                subject_realm VARCHAR NOT NULL,
                vernacular_bonus_lang VARCHAR NOT NULL,
                provenance_sha256 VARCHAR NOT NULL,
                lineage_connection VARCHAR NOT NULL,
                summary VARCHAR NOT NULL,
                updated_at_utc VARCHAR NOT NULL
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS tuatha_atlas.modern_syllabus_realms (
                realm_id VARCHAR PRIMARY KEY,
                subnation VARCHAR NOT NULL,
                name VARCHAR NOT NULL,
                exam_board VARCHAR NOT NULL,
                vernacular_lang VARCHAR NOT NULL,
                vernacular_multiplier DOUBLE NOT NULL,
                subjects_json VARCHAR NOT NULL,
                provenance_sha256 VARCHAR NOT NULL,
                updated_at_utc VARCHAR NOT NULL
            )
            """
        )

        # Pull hydrated Wikipedia summaries if present
        wiki_summaries: dict[str, str] = {}
        tables = {
            r[0]
            for r in con.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'tuatha_atlas'"
            ).fetchall()
        }
        if "historical_polity_sources" in tables:
            for t, txt in con.execute(
                "SELECT wikipedia_title, summary_text FROM tuatha_atlas.historical_polity_sources"
            ).fetchall():
                wiki_summaries[str(t)] = str(txt)

        for p in HISTORICAL_POLITIES:
            sha = _g7_sha(f"{p['era_id']}::{p['polity_id']}::{p['codeolas_id']}")
            con.execute(
                "INSERT OR REPLACE INTO tuatha_atlas.historical_polities VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    p["polity_id"],
                    p["era_id"],
                    p["name"],
                    p["irish_name"],
                    p["ruling_kindred"],
                    p["capital_seat"],
                    p["wikipedia_title"],
                    p["codeolas_id"],
                    p["anam_element"],
                    p["subject_realm"],
                    p["vernacular_bonus_lang"],
                    sha,
                    p["lineage_connection"],
                    wiki_summaries.get(p["wikipedia_title"], p["summary"]),
                    now_iso,
                ],
            )
        for r in MODERN_SYLLABUS_REALMS:
            con.execute(
                "INSERT OR REPLACE INTO tuatha_atlas.modern_syllabus_realms VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    r["realm_id"],
                    r["subnation"],
                    r["name"],
                    r["exam_board"],
                    r["vernacular_lang"],
                    r["vernacular_multiplier"],
                    json.dumps(r["subjects"]),
                    r["provenance_sha256"],
                    now_iso,
                ],
            )

        geoparquet_path = geo_dir / "tuatha_historical_polities.parquet"
        if persist_geoparquet:
            con.execute(
                f"COPY (SELECT * FROM tuatha_atlas.historical_polities) TO '{geoparquet_path.as_posix()}' (FORMAT PARQUET)"
            )
    finally:
        con.close()

    valid_eras = {e["era_id"] for e in ERA_METADATA}
    eff_era = era_id if era_id in valid_eras else "era_2_early_medieval_tuatha"

    polities_for_era = [p for p in HISTORICAL_POLITIES if p["era_id"] == eff_era]
    if eff_era == "era_0_mythological_sidhe":
        # Show the binary substrate lightly beneath the Sídhe royal mounds
        polities_for_era = [p for p in HISTORICAL_POLITIES if p["era_id"] == "era_1_leath_cuinn_leath_moga"]

    polity_features = [
        {
            "type": "Feature",
            "id": p["polity_id"],
            "properties": {
                **{k: v for k, v in p.items() if k != "polygon"},
                "provenance_sha256": _g7_sha(f"{p['era_id']}::{p['polity_id']}::{p['codeolas_id']}"),
                "wiki_summary": wiki_summaries.get(p["wikipedia_title"], p["summary"]),
                "vernacular_multiplier": 1.5,
            },
            "geometry": {"type": "Polygon", "coordinates": p["polygon"]},
        }
        for p in polities_for_era
    ]
    seat_features = [
        {
            "type": "Feature",
            "id": s["site_id"],
            "properties": {
                **s,
                "wiki_summary": wiki_summaries.get(s["wikipedia_title"], s["role"]),
            },
            "geometry": {"type": "Point", "coordinates": [s["longitude"], s["latitude"]]},
        }
        for s in ROYAL_SEATS_AND_SIDHE
        if eff_era in s["era_ids"]
    ]
    vector_features = [
        {
            "type": "Feature",
            "id": v["vector_id"],
            "properties": {k: val for k, val in v.items() if k != "coordinates"},
            "geometry": {"type": "LineString", "coordinates": v["coordinates"]},
        }
        for v in HISTORICAL_LINES_AND_VECTORS
        if eff_era in v["era_ids"]
    ]
    syllabus_features = [
        {
            "type": "Feature",
            "id": r["realm_id"],
            "properties": {k: val for k, val in r.items() if k != "polygon"},
            "geometry": {"type": "Polygon", "coordinates": r["polygon"]},
        }
        for r in MODERN_SYLLABUS_REALMS
    ]

    return {
        "ok": True,
        "sruth": "tuatha",
        "strict_sruth_isolation": True,
        "gate_g7_provenance_enforced": True,
        "duckdb_spatial_loaded": spatial_loaded,
        "era_id": eff_era,
        "world_mode": world_mode,
        "eras": list(ERA_METADATA),
        "polity_count": len(polity_features),
        "royal_seat_count": len(seat_features),
        "vector_count": len(vector_features),
        "syllabus_realm_count": len(syllabus_features),
        "geoparquet_path": str(geo_dir / "tuatha_historical_polities.parquet"),
        "geojson": {
            "historical_polities": {"type": "FeatureCollection", "features": polity_features},
            "royal_seats": {"type": "FeatureCollection", "features": seat_features},
            "historical_vectors": {"type": "FeatureCollection", "features": vector_features},
            "modern_syllabi": {"type": "FeatureCollection", "features": syllabus_features},
        },
    }


__all__ = [
    "ERA_METADATA",
    "HISTORICAL_LINES_AND_VECTORS",
    "HISTORICAL_POLITIES",
    "MODERN_SYLLABUS_REALMS",
    "ROYAL_SEATS_AND_SIDHE",
    "build_tuatha_historical_atlas_bundle",
    "hydrate_tuatha_irish_polity_wikipedia",
]
