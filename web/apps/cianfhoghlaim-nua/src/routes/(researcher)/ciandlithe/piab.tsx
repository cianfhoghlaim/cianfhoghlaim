import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { CiandlithePersonaShell } from "./_persona-shell";

export const Route = createFileRoute("/ciandlithe/piab" as never)({
  component: CiandlithePiabPage,
});

export function CiandlithePiabPage(): React.ReactElement {
  return (
    <CiandlithePersonaShell
      slug="piab"
      title="Injuries Resolution Board (PIAB) & NI Personal Injury"
      subtitle="Limitation tracking, special damages vouching, and NI Green Book / ROI Judicial Council guideline reference brackets."
      jurisdictions="ROI (IRB/PIAB) · NI (High/County Court)"
      zoneASummary="Comparative overview of personal-injury statutory assessment requirements, limitation clocks, and non-binding damages bracket references."
      statutoryHooks={[
        "ROI: Personal Injuries Assessment Board Acts & 2-year limitation clock",
        "ROI: Judicial Council Personal Injuries Guidelines (2021+)",
        "NI: Limitation (NI) Order 1989 Art. 7 (3-year) & Green Book 6th Edition",
      ]}
      checklist={[
        "Confirm date of incident and date of knowledge with a qualified solicitor.",
        "Compile vouched special damages receipts in the Damages Ledger.",
        "Keep medical reports strictly inside the local encrypted vault.",
      ]}
      zoneBDescription="Use the Damages Ledger and Claim-Element Matrix in /ciandlithe/workbench for local-only drafting and human review."
    />
  );
}

export default CiandlithePiabPage;
