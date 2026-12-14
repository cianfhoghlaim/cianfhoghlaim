"""5-Nation British Isles Political Party → Leadership Roster → Official Websites → Social Media Timeline Hydrator.

Addresses the full party-entry workflow across all 5 British Isles subnations and
14 priority political parties (completing the earlier Nigel Farage / Reform UK
BIPP v2 case study and filling the ROI & Wales gaps in `politicians/_registry.py`):

  - **Wales (`senedd` / WL)**: Plaid Cymru (+ Senedd Cymru / gov.wales portals)
  - **Scotland (`holyrood` / SC)**: SNP (+ Scottish Parliament / gov.scot portals)
  - **Northern Ireland (`ni_assembly` / NI)**: Sinn Féin (NI), DUP, Alliance Party
    (+ NI Assembly Stormont / northernireland.gov.uk portals)
  - **Republic of Ireland (`roi_dail` / IE)**: Fine Gael, Fianna Fáil, Sinn Féin (ROI),
    Social Democrats, Irish Labour Party (+ Oireachtas API / gov.ie portals)
  - **England / UK Westminster (`uk_hoc` / EN)**: Labour, Reform UK, Conservatives,
    Liberal Democrats (+ UK Parliament Members API / gov.uk / Electoral Commission)

Emits 4 joined DuckLake / DuckDB tables:
  1. `political_parties_master`
  2. `official_jurisdiction_portals`
  3. `political_people_roles`
  4. `political_social_media_timeline`

Licence: BUSL-1.1 · Conservative OSINT posture (`osint_ceiling_enforced=True`,
`analyst_review_required=True`).
"""
from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import structlog

from dlt_sources.official_media.instagram_adfree_collector import (
    InstagramAccountTarget,
    fetch_public_rss_bridge_posts,
)

logger = structlog.get_logger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[5]
DEFAULT_POLITICS_DUCKDB = (
    REPO_ROOT / "stedding" / "lakehouse" / "british_isles_politics.duckdb"
)


@dataclass(frozen=True)
class OfficialPortal:
    portal_id: str
    subnation: str  # WL | SC | NI | IE | EN
    jurisdiction: str
    portal_kind: str  # "parliament_api" | "government" | "electoral_commission" | "press_office"
    name: str
    official_url: str
    open_data_api_url: str | None = None


@dataclass(frozen=True)
class PartyMasterRecord:
    party_id: str
    party_name: str
    subnation: str
    jurisdiction: str
    official_website: str
    press_releases_url: str
    wikipedia_title: str
    instagram_handle: str
    x_handle: str | None = None
    bluesky_handle: str | None = None
    electoral_commission_id: str | None = None
    languages: tuple[str, ...] = ("en",)


@dataclass(frozen=True)
class PoliticianRoleRecord:
    politician_id: str
    canonical_name: str
    party_id: str
    party_name: str
    subnation: str
    jurisdiction: str
    role_title: str
    honorific: str
    constituency: str
    official_profile_url: str
    instagram_handle: str | None = None
    x_handle: str | None = None
    bluesky_handle: str | None = None
    official_website: str | None = None
    parliament_member_id: str | None = None
    osint_ceiling_enforced: bool = True
    analyst_review_required: bool = True


OFFICIAL_SUBNATION_PORTALS: tuple[OfficialPortal, ...] = (
    # Wales
    OfficialPortal("wl_senedd", "WL", "senedd", "parliament_api", "Senedd Cymru / Welsh Parliament", "https://senedd.wales/", "https://business.senedd.wales/"),
    OfficialPortal("wl_gov", "WL", "senedd", "government", "Welsh Government / Llywodraeth Cymru", "https://www.gov.wales/"),
    # Scotland
    OfficialPortal("sc_holyrood", "SC", "holyrood", "parliament_api", "Scottish Parliament / Pàrlamaid na h-Alba", "https://www.parliament.scot/", "https://data.parliament.scot/api/members"),
    OfficialPortal("sc_gov", "SC", "holyrood", "government", "Scottish Government / Riaghaltas na h-Alba", "https://www.gov.scot/"),
    # Northern Ireland
    OfficialPortal("ni_assembly", "NI", "ni_assembly", "parliament_api", "Northern Ireland Assembly (Stormont)", "https://www.niassembly.gov.uk/", "https://data.niassembly.gov.uk/"),
    OfficialPortal("ni_exec", "NI", "ni_assembly", "government", "Northern Ireland Executive", "https://www.northernireland.gov.uk/"),
    OfficialPortal("ni_eoni", "NI", "ni_assembly", "electoral_commission", "Electoral Office for Northern Ireland", "https://www.eoni.org.uk/"),
    # Republic of Ireland
    OfficialPortal("ie_oireachtas", "IE", "roi_dail", "parliament_api", "Houses of the Oireachtas", "https://www.oireachtas.ie/", "https://api.oireachtas.ie/v1/members"),
    OfficialPortal("ie_gov", "IE", "roi_dail", "government", "Government of Ireland (gov.ie)", "https://www.gov.ie/"),
    OfficialPortal("ie_ec", "IE", "roi_dail", "electoral_commission", "An Coimisiún Toghcháin / Electoral Commission Ireland", "https://www.electoralcommission.ie/"),
    # England / UK Westminster
    OfficialPortal("en_parliament", "EN", "uk_hoc", "parliament_api", "UK Parliament (Westminster)", "https://www.parliament.uk/", "https://members-api.parliament.uk/api/Members/Search"),
    OfficialPortal("en_gov", "EN", "uk_hoc", "government", "UK Government (GOV.UK)", "https://www.gov.uk/"),
    OfficialPortal("en_ec", "EN", "uk_hoc", "electoral_commission", "UK Electoral Commission", "https://www.electoralcommission.org.uk/", "https://search.electoralcommission.org.uk/api"),
)


FIVE_NATION_PARTIES: tuple[PartyMasterRecord, ...] = (
    # --- Wales (1) ---
    PartyMasterRecord("plaid-cymru", "Plaid Cymru — Party of Wales", "WL", "senedd", "https://www.partyof.wales/", "https://www.partyof.wales/news", "Plaid Cymru", "plaid_cymru", "Plaid_Cymru", "plaidcymru.bsky.social", "PP-10115", ("cy", "en")),
    # --- Scotland (1) ---
    PartyMasterRecord("snp", "Scottish National Party", "SC", "holyrood", "https://www.snp.org/", "https://www.snp.org/news/", "Scottish National Party", "snp", "theSNP", "snp.org", "PP-10122", ("en", "gd")),
    # --- Northern Ireland (3) ---
    PartyMasterRecord("sinn-fein-ni", "Sinn Féin (Northern Ireland)", "NI", "ni_assembly", "https://www.sinnfein.ie/ni/", "https://www.sinnfein.ie/news/", "Sinn Féin", "sinnfeinbelfast", "sinnfeinireland", None, "PP-10121", ("en", "ga")),
    PartyMasterRecord("dup", "Democratic Unionist Party", "NI", "ni_assembly", "https://mydup.com/", "https://mydup.com/news", "Democratic Unionist Party", "dupofficial", "duponline", None, "PP-10118", ("en",)),
    PartyMasterRecord("alliance-ni", "Alliance Party of Northern Ireland", "NI", "ni_assembly", "https://www.allianceparty.org/", "https://www.allianceparty.org/news", "Alliance Party of Northern Ireland", "allianceparty", "allianceparty", "allianceparty.bsky.social", "PP-10119", ("en",)),
    # --- Republic of Ireland (5) ---
    PartyMasterRecord("fine-gael", "Fine Gael", "IE", "roi_dail", "https://www.finegael.ie/", "https://www.finegael.ie/news/", "Fine Gael", "finegael", "FineGael", None, None, ("en", "ga")),
    PartyMasterRecord("fianna-fail", "Fianna Fáil", "IE", "roi_dail", "https://www.fiannafail.ie/", "https://www.fiannafail.ie/news/", "Fianna Fáil", "fiannafailparty", "fiannafailparty", None, None, ("en", "ga")),
    PartyMasterRecord("sinn-fein-roi", "Sinn Féin (Republic of Ireland)", "IE", "roi_dail", "https://www.sinnfein.ie/", "https://www.sinnfein.ie/news/", "Sinn Féin", "sinnfeinireland", "sinnfeinireland", None, None, ("en", "ga")),
    PartyMasterRecord("social-democrats", "Social Democrats (Ireland)", "IE", "roi_dail", "https://www.socialdemocrats.ie/", "https://www.socialdemocrats.ie/news/", "Social Democrats (Ireland)", "socialdemocrats", "SocDems", "socdems.bsky.social", None, ("en", "ga")),
    PartyMasterRecord("labour-roi", "Irish Labour Party", "IE", "roi_dail", "https://www.labour.ie/", "https://www.labour.ie/news/", "Labour Party (Ireland)", "labourparty_ie", "labour", None, None, ("en", "ga")),
    # --- England / UK Westminster (4) ---
    PartyMasterRecord("labour-uk", "Labour Party (UK)", "EN", "uk_hoc", "https://labour.org.uk/", "https://labour.org.uk/updates/press-releases/", "Labour Party (UK)", "labourparty", "UKLabour", "labour.org.uk", "PP-10116", ("en",)),
    PartyMasterRecord("reform-uk", "Reform UK", "EN", "uk_hoc", "https://www.reformparty.uk/", "https://www.reformparty.uk/news", "Reform UK", "reformpartyuk", "reformparty_uk", None, "PP-7931", ("en",)),
    PartyMasterRecord("conservative-uk", "Conservative and Unionist Party (UK)", "EN", "uk_hoc", "https://www.conservatives.com/", "https://www.conservatives.com/news", "Conservative Party (UK)", "ukconservative", "Conservatives", None, "PP-10125", ("en",)),
    PartyMasterRecord("liberal-democrats-uk", "Liberal Democrats", "EN", "uk_hoc", "https://www.libdems.org.uk/", "https://www.libdems.org.uk/press", "Liberal Democrats", "libdems", "LibDems", "libdems.org.uk", "PP-10117", ("en",)),
)


FIVE_NATION_LEADERSHIP_ROSTER: tuple[PoliticianRoleRecord, ...] = (
    # Wales — Plaid Cymru
    PoliticianRoleRecord("rhun_ap_iorwerth", "Rhun ap Iorwerth", "plaid-cymru", "Plaid Cymru — Party of Wales", "WL", "senedd", "Leader of Plaid Cymru", "MS", "Ynys Môn", "https://senedd.wales/people/rhun-ap-iorwerth-ms/", "rhunapiorwerth", "RhunapIorwerth"),
    PoliticianRoleRecord("liz_saville_roberts", "Liz Saville Roberts", "plaid-cymru", "Plaid Cymru — Party of Wales", "WL", "uk_hoc", "Westminster Group Leader", "MP", "Dwyfor Meirionnydd", "https://www.partyof.wales/liz_saville_roberts", "lizsavilleroberts", "LSRPlaid"),
    PoliticianRoleRecord("llinos_medi", "Llinos Medi", "plaid-cymru", "Plaid Cymru — Party of Wales", "WL", "uk_hoc", "MP", "MP", "Ynys Môn", "https://www.partyof.wales/", "llinosmedi", "LlinosMedi"),
    # Scotland — SNP
    PoliticianRoleRecord("john_swinney", "John Swinney", "snp", "Scottish National Party", "SC", "holyrood", "First Minister of Scotland & SNP Leader", "MSP", "Perthshire North", "https://www.parliament.scot/msps/current-and-previous-msps/john-swinney", "johnswinney", "JohnSwinney"),
    PoliticianRoleRecord("kate_forbes", "Kate Forbes", "snp", "Scottish National Party", "SC", "holyrood", "Deputy First Minister of Scotland", "MSP", "Skye, Lochaber and Badenoch", "https://www.parliament.scot/msps/current-and-previous-msps/kate-forbes", "kateforbesmsp", "_KateForbes"),
    PoliticianRoleRecord("stephen_flynn", "Stephen Flynn", "snp", "Scottish National Party", "SC", "uk_hoc", "SNP Westminster Leader", "MP", "Aberdeen South", "https://www.snp.org/people/stephen-flynn/", "stephenflynnmp", "StephenFlynnSNP"),
    PoliticianRoleRecord("lara_bird", "Lara Bird", "snp", "Scottish National Party", "SC", "holyrood", "MSP (Legacy BIPP Case Study)", "MSP", "East Lothian", "https://www.snp.org/people/lara-bird", None, None),
    # Northern Ireland — Sinn Féin, DUP, Alliance
    PoliticianRoleRecord("michelle_o_neill", "Michelle O'Neill", "sinn-fein-ni", "Sinn Féin (Northern Ireland)", "NI", "ni_assembly", "First Minister of Northern Ireland & Vice President", "MLA", "Mid Ulster", "https://www.niassembly.gov.uk/", "michelleoneillsf", "moneillsf"),
    PoliticianRoleRecord("john_o_dowd", "John O'Dowd", "sinn-fein-ni", "Sinn Féin (Northern Ireland)", "NI", "ni_assembly", "Minister & MLA", "MLA", "Upper Bann", "https://www.niassembly.gov.uk/", "johnodowdsf", "JohnODowdSF"),
    PoliticianRoleRecord("gavin_robinson", "Gavin Robinson", "dup", "Democratic Unionist Party", "NI", "uk_hoc", "Leader of the DUP", "MP", "Belfast East", "https://mydup.com/people/gavin-robinson", "gavinrobinsonmp", "GRobinsonDUP", parliament_member_id="4582"),
    PoliticianRoleRecord("emma_little_pengelly", "Emma Little-Pengelly", "dup", "Democratic Unionist Party", "NI", "ni_assembly", "deputy First Minister of Northern Ireland", "MLA", "Lagan Valley", "https://mydup.com/", "emmalittlepengelly", "little_pengelly"),
    PoliticianRoleRecord("paul_givan", "Paul Givan", "dup", "Democratic Unionist Party", "NI", "ni_assembly", "Minister of Education (NI)", "MLA", "Lagan Valley", "https://mydup.com/people/paul-givan", "paulgivan", "paulgivan"),
    PoliticianRoleRecord("gordon_lyons", "Gordon Lyons", "dup", "Democratic Unionist Party", "NI", "ni_assembly", "Minister for Communities (NI)", "MLA", "East Antrim", "https://mydup.com/people/gordon-lyons", "gordonlyonsmla", "gordonlyons1"),
    PoliticianRoleRecord("naomi_long", "Naomi Long", "alliance-ni", "Alliance Party of Northern Ireland", "NI", "ni_assembly", "Leader of Alliance Party & Minister of Justice", "MLA", "Belfast East", "https://www.allianceparty.org/", "naomi_long_mla", "naomi_long"),
    PoliticianRoleRecord("sorcha_eastwood", "Sorcha Eastwood", "alliance-ni", "Alliance Party of Northern Ireland", "NI", "uk_hoc", "Alliance MP", "MP", "Lagan Valley", "https://www.allianceparty.org/", "sorchaeastwood", "SorchaEastwood"),
    # Republic of Ireland — Fine Gael, Fianna Fáil, Sinn Féin, Social Democrats, Labour
    PoliticianRoleRecord("simon_harris", "Simon Harris", "fine-gael", "Fine Gael", "IE", "roi_dail", "Leader of Fine Gael", "TD", "Wicklow", "https://www.oireachtas.ie/en/members/member/Simon-Harris.D.2011-03-09/", "simonharristd", "SimonHarrisTD"),
    PoliticianRoleRecord("helen_mcentee", "Helen McEntee", "fine-gael", "Fine Gael", "IE", "roi_dail", "Deputy Leader of Fine Gael & Minister", "TD", "Meath East", "https://www.oireachtas.ie/", "helenmcentee", "HMcEntee"),
    PoliticianRoleRecord("micheal_martin", "Micheál Martin", "fianna-fail", "Fianna Fáil", "IE", "roi_dail", "Leader of Fianna Fáil", "TD", "Cork South-Central", "https://www.oireachtas.ie/en/members/member/Micheal-Martin.D.1989-06-29/", "michealmartintd", "MichealMartinTD"),
    PoliticianRoleRecord("jack_chambers", "Jack Chambers", "fianna-fail", "Fianna Fáil", "IE", "roi_dail", "Deputy Leader of Fianna Fáil", "TD", "Dublin West", "https://www.oireachtas.ie/", "jackchamberstd", "jackfchambers"),
    PoliticianRoleRecord("mary_lou_mcdonald", "Mary Lou McDonald", "sinn-fein-roi", "Sinn Féin (Republic of Ireland)", "IE", "roi_dail", "President of Sinn Féin", "TD", "Dublin Central", "https://www.oireachtas.ie/", "maryloumcdonaldsf", "MaryLouMcDonald"),
    PoliticianRoleRecord("pearse_doherty", "Pearse Doherty", "sinn-fein-roi", "Sinn Féin (Republic of Ireland)", "IE", "roi_dail", "Finance Spokesperson & TD", "TD", "Donegal", "https://www.oireachtas.ie/", "pearsedohertysf", "PearseDoherty"),
    PoliticianRoleRecord("holly_cairns", "Holly Cairns", "social-democrats", "Social Democrats (Ireland)", "IE", "roi_dail", "Leader of the Social Democrats", "TD", "Cork South-West", "https://www.oireachtas.ie/", "hollycairnstd", "HollyCairnsTD"),
    PoliticianRoleRecord("cian_o_callaghan", "Cian O'Callaghan", "social-democrats", "Social Democrats (Ireland)", "IE", "roi_dail", "Deputy Leader of the Social Democrats", "TD", "Dublin Bay North", "https://www.oireachtas.ie/", "cianocallaghantd", "OCallaghanCian"),
    PoliticianRoleRecord("ivana_bacik", "Ivana Bacik", "labour-roi", "Irish Labour Party", "IE", "roi_dail", "Leader of the Irish Labour Party", "TD", "Dublin Bay South", "https://www.oireachtas.ie/", "ivanabacik", "ivanabacik"),
    # England / UK Westminster — Labour, Reform UK, Conservatives, Liberal Democrats
    PoliticianRoleRecord("keir_starmer", "Keir Starmer", "labour-uk", "Labour Party (UK)", "EN", "uk_hoc", "Prime Minister & Leader of the Labour Party", "MP", "Holborn and St Pancras", "https://members.parliament.uk/member/4514/contact", "keirstarmer", "Keir_Starmer", parliament_member_id="4514"),
    PoliticianRoleRecord("rachel_reeves", "Rachel Reeves", "labour-uk", "Labour Party (UK)", "EN", "uk_hoc", "Chancellor of the Exchequer", "MP", "Leeds West and Pudsey", "https://members.parliament.uk/", "rachelreevesmp", "RachelReevesMP"),
    PoliticianRoleRecord("nigel_farage", "Nigel Farage", "reform-uk", "Reform UK", "EN", "uk_hoc", "Leader of Reform UK (BIPP v2 Pilot)", "MP", "Clacton", "https://www.reformparty.uk/people/nigel-farage", "nigel_farage", "Nigel_Farage", official_website="https://www.nigelfarage.com", parliament_member_id="4677"),
    PoliticianRoleRecord("richard_tice", "Richard Tice", "reform-uk", "Reform UK", "EN", "uk_hoc", "Deputy Leader of Reform UK", "MP", "Boston and Skegness", "https://www.reformparty.uk/", "richardticemp", "TiceRichard"),
    PoliticianRoleRecord("lee_anderson", "Lee Anderson", "reform-uk", "Reform UK", "EN", "uk_hoc", "Chief Whip of Reform UK", "MP", "Ashfield", "https://www.reformparty.uk/", "leeandersonmp", "LeeAndersonMP_"),
    PoliticianRoleRecord("kemi_badenoch", "Kemi Badenoch", "conservative-uk", "Conservative and Unionist Party (UK)", "EN", "uk_hoc", "Leader of the Opposition & Conservative Leader", "MP", "North West Essex", "https://members.parliament.uk/", "kemibadenoch", "KemiBadenoch"),
    PoliticianRoleRecord("ed_davey", "Ed Davey", "liberal-democrats-uk", "Liberal Democrats", "EN", "uk_hoc", "Leader of the Liberal Democrats", "MP", "Kingston and Surbiton", "https://members.parliament.uk/", "eddaveymp", "EdwardJDavey"),
    PoliticianRoleRecord("daisy_cooper", "Daisy Cooper", "liberal-democrats-uk", "Liberal Democrats", "EN", "uk_hoc", "Deputy Leader of the Liberal Democrats", "MP", "St Albans", "https://members.parliament.uk/", "daisycoopermp", "libdemdaisy"),
)


def _select_parties(party_ids: list[str] | None) -> list[PartyMasterRecord]:
    if not party_ids or "all-14" in party_ids or "all" in party_ids:
        return list(FIVE_NATION_PARTIES)
    wanted = {p.lower().strip() for p in party_ids}
    return [
        p
        for p in FIVE_NATION_PARTIES
        if p.party_id in wanted or p.subnation.lower() in wanted
    ]


@dlt.source(name="british_isles_political_timeline")
def british_isles_political_timeline_source(
    party_ids: list[str] | None = None,
):
    """Hydrate parties, official portals, leadership roles, and ad-free Instagram timelines."""
    selected_parties = _select_parties(party_ids)
    selected_ids = {p.party_id for p in selected_parties}
    selected_subnations = {p.subnation for p in selected_parties}
    selected_people = [r for r in FIVE_NATION_LEADERSHIP_ROSTER if r.party_id in selected_ids]

    @dlt.resource(
        name="political_parties_master",
        write_disposition="merge",
        primary_key=["party_id"],
    )
    def political_parties_master() -> Iterator[dict[str, Any]]:
        now = datetime.now(UTC).isoformat()
        for p in selected_parties:
            row = asdict(p)
            row["languages_json"] = json.dumps(list(row.pop("languages")))
            row["hydrated_at"] = now
            row["osint_ceiling_enforced"] = True
            row["analyst_review_required"] = True
            yield row

    @dlt.resource(
        name="official_jurisdiction_portals",
        write_disposition="merge",
        primary_key=["portal_id"],
    )
    def official_jurisdiction_portals() -> Iterator[dict[str, Any]]:
        for portal in OFFICIAL_SUBNATION_PORTALS:
            if portal.subnation in selected_subnations:
                yield asdict(portal)

    @dlt.resource(
        name="political_people_roles",
        write_disposition="merge",
        primary_key=["politician_id"],
    )
    def political_people_roles() -> Iterator[dict[str, Any]]:
        now = datetime.now(UTC).isoformat()
        for person in selected_people:
            row = asdict(person)
            row["hydrated_at"] = now
            yield row

    @dlt.resource(
        name="political_social_media_timeline",
        write_disposition="merge",
        primary_key=["post_id"],
    )
    def political_social_media_timeline() -> Iterator[dict[str, Any]]:
        targets: list[InstagramAccountTarget] = []
        for p in selected_parties:
            targets.append(
                InstagramAccountTarget(
                    ig_username=p.instagram_handle,
                    owner_name=p.party_name,
                    owner_kind="political_party",
                    party_id=p.party_id,
                    jurisdiction=p.subnation,
                    official_website=p.official_website,
                )
            )
        for person in selected_people:
            if person.instagram_handle:
                targets.append(
                    InstagramAccountTarget(
                        ig_username=person.instagram_handle,
                        owner_name=f"{person.canonical_name} ({person.role_title})",
                        owner_kind="politician",
                        party_id=person.party_id,
                        jurisdiction=person.subnation,
                        official_website=person.official_website or person.official_profile_url,
                    )
                )
        for target in targets:
            for post in fetch_public_rss_bridge_posts(target):
                if post.sponsorship_class == "organic_public_comms":
                    yield post.to_dlt_row()

    return (
        political_parties_master,
        official_jurisdiction_portals,
        political_people_roles,
        political_social_media_timeline,
    )


def run_political_timeline_hydration(
    *,
    party_ids: list[str] | None = None,
    duckdb_path: str | Path = DEFAULT_POLITICS_DUCKDB,
    dataset_name: str = "cianchosaint_politics",
) -> dict[str, Any]:
    """Execute the 5-nation political party & media-timeline DuckDB/DuckLake hydration."""
    db_path = Path(duckdb_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    pipeline = dlt.pipeline(
        pipeline_name="cianchosaint_5nation_politics",
        pipelines_dir=str(db_path.parent / ".dlt_pipelines"),
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name=dataset_name,
    )
    load_info = pipeline.run(british_isles_political_timeline_source(party_ids=party_ids))

    import duckdb

    with duckdb.connect(str(db_path), read_only=True) as con:
        counts = {
            tbl: con.execute(f"SELECT COUNT(*) FROM {dataset_name}.{tbl}").fetchone()[0]
            for tbl in (
                "political_parties_master",
                "official_jurisdiction_portals",
                "political_people_roles",
                "political_social_media_timeline",
            )
        }
    return {
        "duckdb_path": str(db_path),
        "dataset_name": dataset_name,
        "counts": counts,
        "load_info": str(load_info),
    }


__all__ = [
    "DEFAULT_POLITICS_DUCKDB",
    "FIVE_NATION_LEADERSHIP_ROSTER",
    "FIVE_NATION_PARTIES",
    "OFFICIAL_SUBNATION_PORTALS",
    "OfficialPortal",
    "PartyMasterRecord",
    "PoliticianRoleRecord",
    "british_isles_political_timeline_source",
    "run_political_timeline_hydration",
]
