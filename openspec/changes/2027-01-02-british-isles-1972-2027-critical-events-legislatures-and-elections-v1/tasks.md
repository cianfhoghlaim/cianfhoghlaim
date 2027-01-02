## 1. Códeolas Multi-Modal Legislative, Treaty & Public-Opinion Catalog
- [x] 1.1 Create `packages/codeolas/catalog/british_isles_events_legislatures_and_opinion.yaml` covering Westminster, Oireachtas TV, NI Assembly, Holyrood, Senedd, Liverpool Council, EUR-Lex treaties, Electoral Commissions, and `BES`/`INES`/`NILT`/`BSA`/`Eurobarometer`/`BPC` sources, verified with `codeolas validate`.

## 2. 1972–2027 Critical Events, EEC/EU Weighted Votes & 4-Election Readiness DLT Pipeline
- [x] 2.1 Implement `dlt_sources/british_isles/critical_events_1972_2027_and_elections_source.py` emitting all 5 idempotent `merge` tables (`eu_council_uk_ireland_voting_weights_1973_2020`, `british_isles_critical_events_1972_2027`, `critical_event_multiperspective_statements`, `critical_event_public_opinion_and_referendums`, `upcoming_elections_all_perspectives_readiness`).

## 3. Six-Channel Evidence, Shannon Perspective Balance & Read-Only ADK Tools
- [x] 3.1 Extend `VALID_CHANNELS` in `dlt_sources/british_isles/unified_party_evidence.py` (`legislative_debate`, `executive_statement`, `public_opinion_survey`) with backwards compatibility and add `compute_critical_event_perspective_balance()` in `agents/adk/tools/party_discourse_statistics.py`.
- [x] 3.2 Extend `sruth/cianchosaint/dlt_sources/cianchosaint/politics_lakehouse_hydrator.py` and read-only `?`-parameterized lookup tools in `agents/adk/apps/political_analyst/tools.py`.

## 4. Authoritative Handbook & Automated Verification
- [x] 4.1 Author `sruth/cianchosaint/docs/BRITISH-ISLES-1972-2027-CRITICAL-EVENTS-AND-FOUR-ELECTIONS-DATA-ENGINEERING.md` and link in `SELF_DIRECTED_POLITICAL_RESEARCH.md` and `sruth/cianchosaint/README.md`.
- [x] 4.2 Add `tests/dlt_sources/test_critical_events_1972_2027_and_four_elections.py` and verify via `codeolas validate`, `pytest`, `lint_license.py`, `ruff check`, and `openspec validate --strict`.
