import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { CiandlithePersonaShell } from "./_persona-shell";

export const Route = createFileRoute("/ciandlithe/inquest" as never)({
  component: CiandlitheInquestPage,
});

export function CiandlitheInquestPage(): React.ReactElement {
  return (
    <CiandlithePersonaShell
      slug="inquest"
      title="Statutory Inquest & Article 2 ECHR Checklist"
      subtitle="Hearing-bundle indexing, witness statement cross-referencing, and contradiction tracking for inquest proceedings."
      jurisdictions="ROI · NI"
      zoneASummary="Zone-A procedural overview of inquest scope, properly interested person (PIP) disclosure, and statutory verdict/finding frameworks."
      statutoryHooks={[
        "ROI: Coroners Acts 1962–2024 (Prevention of Future Deaths / recommendations)",
        "NI: Coroners Act (NI) 1959 & Article 2 ECHR procedural duties",
        "Strict non-fault-finding statutory scope reminder",
      ]}
      checklist={[
        "Cross-check witness statements against contemporaneous clinical logs.",
        "Tag unresolved factual contradictions for counsel review.",
        "Export neutral Bates-numbered draft bundles only after human sign-off.",
      ]}
      zoneBDescription="Use Master Chronology and Exhibit Tagger locally to verify page references and witness turn citations."
    />
  );
}

export default CiandlitheInquestPage;
