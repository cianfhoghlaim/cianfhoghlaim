## ADDED Requirements

### Requirement: Northern Ireland Courts, Tribunals, and Equality OSINT Allowlist Coverage

The `ciandlithe-pipeline` capability SHALL provide allowlisted Zone-A DLT ingestion sources under `sruth/ciandlithe/dlt_sources/ciandlithe/northern_ireland/` for Northern Ireland courts, judgments, employment tribunals, disability equality codes, and ombudsman guidance, strictly enforcing `osint_ceiling_enforced = True` and `analyst_review_required = True`.

#### Scenario: NI OSINT sources pass `mise run lint:license` and populate Zone-A storage only

- **GIVEN** NI connectors targeting `courtsni.gov.uk`, `judiciaryni.uk`, `bailii.org` (`[YYYY] NICA`, `NIHC`, `NIQB`), `employmenttribunalsni.org.uk` (OITFET), `equalityni.org` (DDA 1995 codes), and `nipso.org.uk`
- **WHEN** the operator runs `mise run lint:license` and materializes the Northern Ireland public-law DLT sources
- **THEN** every crawled URL SHALL match `dlt_sources/ciandlithe/common/osint_allowlist.yaml` with exit code `0`
- **AND** ingested public records SHALL land in Zone-A destinations (`ciandlithe-osint-ni-roi` Garage S3, `md:ciandlithe`, and CocoIndex `ni_public_law_flow`) without reading or writing any `stedding/dlithe_vault/` tables

### Requirement: Two-Zone Convex and Hono Boundary for `/ciandlithe/workbench`

The `ciandlithe-pipeline` web surface in `web/apps/cianfhoghlaim-nua` SHALL keep Convex tables strictly Zone-A public OSINT while executing all Zone-B `PRIVATE_VAULT` queries, span annotations, claim-element mappings, damages ledgers, and bundle exports exclusively over self-hosted Hono backed by local DuckDB and `ducklake_ciandlithe_private`.

#### Scenario: Public readonly mode blocks all Zone-B vault endpoints while serving Zone-A NI/ROI authorities

- **GIVEN** `PUBLIC_READONLY_MODE=true` or `VITE_PUBLIC_DEMO_MODE=true` on a public deployment, with Convex holding only Zone-A public NI/ROI statutory crosswalks, blank form catalogs, and NI Green Book / ROI Judicial Council damages brackets
- **WHEN** a client requests any Zone-B `/api/sruth/ciandlithe/*` or `/api/render/*` path targeting `dlithe_vault`
- **THEN** Hono middleware SHALL reject the request with HTTP `403` and zero vault metadata leakage
- **AND** Zone-A `/ciandlithe` public NI/ROI statutory and damages-guideline views SHALL continue to render with `analyst_review_required = True` and zero automated court-filing buttons
