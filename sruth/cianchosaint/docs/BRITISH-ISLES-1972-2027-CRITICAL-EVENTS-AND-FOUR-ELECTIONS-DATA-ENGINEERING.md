# British Isles 1972–2027 Critical Events, EEC/EU Weighted Voting, Legislative Recordings & Four-Horizon Election Data Engineering

> **Scope & Non-Partisan Invariant (`ClearanceScope.PUBLIC`):**
> Offline-first, strictly non-partisan data-engineering architecture tracking key constitutional, digital-state, public-order, and critical-infrastructure events across the British Isles — uniting the **pre-1993 joint UK–Ireland EEC accession & weighted Council voting baseline (`1972–1992`)** with the **34-year arc since 1993 (`1993–2027`)**, official **legislative video/Hansard feeds**, **methodologically disclosed public-opinion surveys**, and **all-perspective readiness across four upcoming elections** (**Liverpool**, **Northern Ireland**, **England / UK**, and **Republic of Ireland**).
>
> - **Zero partisan rankings, scores, ratings, or endorsements.**
> - **Executive civil-service & regulator records (`actor_kind='executive_civil_service'`) are strictly separated from political-party campaign positions (`actor_kind='political_party'`).**
> - **Every disputed political argument carries `contested_claim: True` and early primary-source attribution.**
> - **Zero non-public personal identifiers in public-order or CNI disruption summaries.**

---

## 1. Pre-1993 Baseline: Simultaneous UK & Ireland EEC Accession & Council Weighted Votes (`1973–2020`)

Often under-examined during the 2016–2020 Brexit debates, the United Kingdom and the Republic of Ireland acceded **simultaneously on 1 January 1973** under the 1972 Treaty of Accession (affirmed by `83.10%` Yes in Ireland's May 1972 Third Amendment Referendum and `67.23%` Yes in the UK's June 1975 Referendum). Across five successive treaty regimes prior to 2020, their combined Council of Ministers Qualified Majority Voting (QMV) and blocking-minority shares anchored Common Travel Area (CTA), Single Market (`1986 SEA`), common-law Justice & Home Affairs (`Protocol 21`), and taxation-unanimity coalitions:

| Era ID | Treaty Basis | Voting Rule | UK Units | IE Units | Combined Council Share | Share of Blocking Minority |
|:--|:--|:--|--:|--:|--:|--:|
| `1973_eec_9_accession` | Treaty of Accession 1972 (Art. 148 EEC, `EEC-9`) | QMV `41 / 58` (Block `18`) | `10` votes | `3` votes | **`22.41%`** (`13/58`) | **`72.22%`** (`13/18`) |
| `1986_sea_eec_12` | Single European Act 1986 (`EEC-12` Single Market) | QMV `54 / 76` (Block `23`) | `10` votes | `3` votes | **`17.11%`** (`13/76`) | **`56.52%`** (`13/23`) |
| `1993_maastricht_eu_12_to_15` | Maastricht Treaty (`1 Nov 1993`; `EU-15` scale) | QMV `62 / 87` (Block `26`) | `10` votes | `3` votes | **`14.94%`** (`13/87`) | **`50.00%`** (`13/26`) |
| `2003_nice_treaty_eu_27` | Treaty of Nice (`EU-27` triple majority) | QMV `255 / 345` (Block `91`) | `29` votes | `7` votes | **`10.43%`** (`36/345`) | **`39.56%`** (`36/91`) |
| `2014_lisbon_double_majority_eu_28` | Treaty of Lisbon Art. 16(4) TEU (`EU-28`) | `55%` states + `65%` pop (Block `35%` pop) | `12.80%` pop | `0.91%` pop | **`13.71%`** EU-28 pop | **`39.17%`** (`13.71/35`) |
| `2020_post_brexit_eu_27` | UK Withdrawal Agreement (`31 Jan 2020`, `EU-27`) | `55%` states + `65%` pop (Block `35%` pop) | `0.00%` | `1.18%` pop | **`1.18%`** EU-27 pop | **`3.37%`** (`1.18/35`) |

---

## 2. The 1993–2027 34-Year Critical-Event Ledger (`15` Canonical Events)

Materialized via [`dlt_sources/british_isles/critical_events_1972_2027_and_elections_source.py`](../../../dlt_sources/british_isles/critical_events_1972_2027_and_elections_source.py) into five idempotent DLT merge tables:

1. **Constitutional, EU, Devolution & Referendum Milestones:**
   - **1993:** Maastricht Treaty entry into force (`1 Nov 1993`) & Major–Reynolds Downing Street Declaration (`15 Dec 1993`).
   - **1998:** Belfast / Good Friday Agreement (`71.1%` NI Yes, `94.4%` ROI Yes) & Scotland/Wales devolution settlements.
   - **2008–2009:** **Republic of Ireland Lisbon I (`53.4%` No)** & **Lisbon II (`67.1%` Yes)** — paired with the June 2009 European Council Legal Guarantees codified as a binding primary Treaty Protocol (`OJ L 60, 2013`) on Irish taxation autonomy, constitutional protections, military neutrality, and one Commissioner per Member State.
   - **2010–2013:** Post-2008 financial crisis, ROI EU–IMF–ECB Troika programme (including the `£3.22B` UK bilateral loan), and UK local-government grant restructuring (Liverpool municipal finance context).
   - **2014:** Scottish Independence Referendum (`55.3%` No / `44.7%` Yes, `84.6%` turnout).
   - **2016:** **UK EU Membership Referendum** — contrasting UK overall (`51.89%` Leave) and England (`53.38%` Leave) with **Northern Ireland (`55.78%` Remain)**, **Scotland (`62.00%` Remain)**, and **Liverpool (`58.19%` Remain)**.
   - **2020–2024:** Ireland/Northern Ireland Protocol → **Windsor Framework (`Feb 2023`, Green/Red Lanes & Stormont Brake `CP 806`)** → *Safeguarding the Union* (`Jan 2024`) & Stormont Executive restoration (`Feb 2024`), capturing Unionist (`DUP`, `UUP`, `TUV`), Nationalist (`Sinn Féin`, `SDLP`), and cross-community (`Alliance`) legislative perspectives.
   - **2021–2024:** Liverpool Best Value Inspection (Caller Report), governance transition to Leader & Cabinet, and 64-ward LGBCE boundary reform (`85` seats).
2. **State Digital & Network Infrastructure:**
   - **2011–2012:** **David Cameron Cabinet Office Initiation of the UK Public Services Network (`PSN` / `PSN-P` Government VPN)** — consolidating Whitehall (`GSi`), local council (`GCSx`), policing (`PNN`/`PSN-P`), and Northern Ireland (`NICS`/`PSNI`) extranets onto an accredited encrypted `IPsec`/`MPLS` "network of networks" core, alongside its modern NCSC transition to Internet-First Zero-Trust and UK–Ireland `2025 Liverpool` / `2026 Cork` Summit subsea/interconnector pacts.
3. **2023–2026 Public-Order & Riot Parliamentary/Policing Inquiries:**
   - **Nov 2023 Dublin Riot & 2024–2026 ROI Public-Order Debates:** Oireachtas Justice Committee, Garda Policing Authority, body-worn camera (`Recording Devices Act 2023`), and `Coimisiún na Meán` online-safety evidence alongside cross-party accommodation consultation debates.
   - **July–Aug 2024 Merseyside/Liverpool, England & Belfast Disorder:** HMICFRS, House of Commons Home Affairs Committee, Merseyside Police, and PSNI public-order reviews.
4. **Galway & All-Island Critical-Infrastructure Ransom, Cyber-Extortion & Physical Disruption:**
   - Distinguishes **constitutionally protected peaceful assembly** (`Bunreacht na hÉireann Art. 40.6.1°` / `ECHR Art. 11`) from **unlawful criminal damage, cyber ransomware (`2021 HSE Conti`, `2026 Stryker Handala`), extortion, or physical blockades holding essential water (`Uisce Éireann`), electricity (`EirGrid`), 5G/telecom masts (`ComReg`), arterial transport, or data-centre infrastructure to ransom** (`Criminal Damage Act 1991`, `Communications Regulation Act 2023`, `EU CER Directive 2022/2557`, `NIS2`), while recording both security/utility-continuity and regional grid-demand/civil-liberties legislative contributions.

---

## 3. Códeolas Multi-Modal Legislative Video, Hansard & Scientific Public-Opinion Catalog

Tracked identically to our programming docs and tutorial video sources via [`packages/codeolas/catalog/british_isles_events_legislatures_and_opinion.yaml`](../../../packages/codeolas/catalog/british_isles_events_legislatures_and_opinion.yaml) (`domain: government_politics`, `29` sources):

- **Official Legislative Video / Recording Channels (`youtube_channel`):** UK Parliament, Houses of the Oireachtas / Oireachtas TV (`Dáil`, `Seanad`, Committees), Northern Ireland Assembly (`Stormont`), Scottish Parliament (`Holyrood`), and Senedd Cymru.
- **Official Verbatim Debates & Council Agendas (`docs_site` / `blog_feed`):** UK Hansard, House of Commons Library Research Briefings, Oireachtas Open Data Debates API (bilingual `en`/`ga`), NI Assembly Official Report (`AIMS`), Liverpool City Council ModernGov (`64` wards), and Galway City & County Council Minutes.
- **Primary Treaties & Electoral Regulators (`docs_site`):** `EUR-Lex` (1972 Accession, 1992 Maastricht, 2009/2013 Irish Lisbon Protocol, 2020 Withdrawal Agreement, 2023 Windsor Framework), UK `GOV.UK` (`PSN` compliance & UK–Ireland 2030 Summit), Irish `gov.ie`, UK Electoral Commission, `An Coimisiún Toghcháin`, and `EONI`.
- **Methodologically Disclosed Scientific Public-Opinion Archives (`docs_site`):** British Election Study (`BES`), Irish National Election Study (`INES`), Northern Ireland Life and Times Survey (`NILT`, ARK QUB/UU), NatCen British Social Attitudes (`BSA`), European Commission `Eurobarometer`, and the `British Polling Council` (`BPC` sample-size, fieldwork-window, weighting, and margin-of-error disclosure rules).

---

## 4. Six-Channel Party Evidence & Four-Horizon Upcoming Election Matrix

[`dlt_sources/british_isles/unified_party_evidence.py`](../../../dlt_sources/british_isles/unified_party_evidence.py) supports **6 `PUBLIC`-only channels** (`website`, `instagram`, `deep_research`, `legislative_debate`, `executive_statement`, `public_opinion_survey`) feeding the four upcoming election horizons:

| Horizon ID | Election | Electoral System & Seat Mathematics | All-Perspective Party Coverage | Primary Legislative & Opinion Feeds |
|:--|:--|:--|:--|:--|
| `liverpool_council_2027` | **Liverpool City Council** (`May 2027`) | `64` LGBCE Wards / `85` Councillors (1-, 2- & 3-member plurality `FPTP`, all-out 4-year cycle) | Liverpool Labour, Liverpool Lib Dems, Green Party, Liverpool Community Independents, Liberal Party, Conservatives, Reform UK (`7`) | Liverpool ModernGov, UK Hansard, UK Electoral Commission, `BES`, `BSA`, `BPC` |
| `ni_assembly_2027` | **Northern Ireland Assembly** (`<= May 2027`) | `18` Constituencies × `5` MLAs = `90` Seats (`PR-STV` Droop Quota $\lfloor V/6 \rfloor + 1$; d'Hondt Executive + Opposition) | Sinn Féin, DUP, Alliance, UUP, SDLP, TUV, Green Party NI, PBP (`8`) | NI Assembly TV & Official Report, `EONI`, UK Electoral Commission, `NILT`, `BPC` |
| `uk_general_2029` | **England Local/Mayoral & UK General** (`<= Aug 2029`) | `543` England / `650` UK Commons MPs (`FPTP`) + English Metro Mayors & Councils | Labour, Conservative, Reform UK, Liberal Democrats, Green Party E&W, SNP, Plaid Cymru (`7`) | UK Parliament YouTube, Hansard, Commons Library, Electoral Commission, `BES`, `BSA`, `BPC` |
| `roi_dail_2030` | **Republic of Ireland 35th Dáil** (`<= Jan 2030`) | `43` Multi-Seat Constituencies / `174+` TDs (`PR-STV` Droop Quota $\lfloor V/(S+1) \rfloor + 1$; bilingual `EN`/`GA`) | Fianna Fáil, Fine Gael, Sinn Féin, Social Democrats, Labour, Greens, Independent Ireland, Aontú, PBP-Solidarity, 100% Redress (`10`) | Oireachtas TV & Debates API, Galway Council, `An Coimisiún Toghcháin`, `INES`, `Eurobarometer` |

---

## 5. 15-Second Offline Verification

```bash
USE_LOCAL_SCRAPES=true uv run --no-sync python -c "
from dlt_sources.british_isles.critical_events_1972_2027_and_elections_source import (
    evaluate_all_perspective_event_and_election_balance,
)
from agents.adk.tools.party_discourse_statistics import (
    compute_critical_event_perspective_balance,
)

summary = evaluate_all_perspective_event_and_election_balance()
balance = compute_critical_event_perspective_balance()
print('Events:', summary['critical_event_count'],
      '| 1973 EEC UK+IE Share:', summary['eec_1973_uk_ie_combined_share_pct'], '%',
      '| 2014 Lisbon Block Share:', summary['lisbon_2014_share_of_blocking_minority_pct'], '%',
      '| Lens Entropy (norm):', balance['lens_entropy_normalized'],
      '| Partisan Scoring:', summary['partisan_ranking_or_scoring_applied'])
"
```
