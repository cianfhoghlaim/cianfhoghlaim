# Pure Pydantic v2 & `@structured_extractor` Schemas

> **Zero legacy DSL / Zero legacy agent-wrapper (`GEMINI.md §1`)**: Typed extraction contracts live in root [`schemas_src/extractors/`](../../../../../schemas_src/extractors/).

- [`sruth_cta_disability_welfare.py`](../../../../../schemas_src/extractors/sruth_cta_disability_welfare.py) — `AnonymisedTraumaFunctionalEvidence` (with `PoiAnonymisationGuard` blocking PPSNs/NINos), `CtaDeviceAndMedicineCompliancePlan`, `DepartmentalDiscretionAuditResult`, `ExtractAnonymisedCtaDisabilityDossier`, and `AuditDepartmentalWelfareSubmission`.
- [`sruth_ni_primary_care_mchp.py`](../../../../../schemas_src/extractors/sruth_ni_primary_care_mchp.py) — Zero-egress NI primary-care, EHR probity-fork, and HSC MCHP lexical-firewall contracts pinned to local `UnslothVaultOnly` (`:8888`).
- [`sruth.py`](../../../../../schemas_src/extractors/sruth.py) — `ExtractCompositePilotDossier` cross-linking BLIG v1 litigation nodes with BIPP v2 accountability context.
