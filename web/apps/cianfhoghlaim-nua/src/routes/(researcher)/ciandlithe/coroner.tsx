import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { CiandlithePersonaShell } from "./_persona-shell";

export const Route = createFileRoute("/ciandlithe/coroner" as never)({
  component: CiandlitheCoronerPage,
});

export function CiandlitheCoronerPage(): React.ReactElement {
  return (
    <CiandlithePersonaShell
      slug="coroner"
      title="Coroner & Death Investigation Preparation"
      subtitle="Evidentiary chronologies, medical record completeness checks, and family-prepared witness bundles for ROI & NI coroners."
      jurisdictions="ROI (Coroners Acts) · NI (Coroners Act (NI) 1959)"
      zoneASummary="Public statutory context on coronial reporting thresholds, disclosure requests, and family participation rights without automated filing."
      statutoryHooks={[
        "ROI: Coroners Acts 1962–2024 (statutory reporting & disclosure)",
        "NI: Coroners Act (NI) 1959 & Coroners (Practice and Procedure) Rules",
        "ECHR Art. 2 investigative obligations where engaged",
      ]}
      checklist={[
        "Index hospital, GP, and emergency timelines in strict ISO order.",
        "Flag missing records or unexplained timestamp gaps for disclosure requests.",
        "Maintain complete SHA-256 custody records for every supplied exhibit.",
      ]}
      zoneBDescription="Prepare local-only chronologies and missing-record schedules inside the air-gapped workbench for legal counsel review."
    />
  );
}

export default CiandlitheCoronerPage;
