import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { CiandlithePersonaShell } from "./_persona-shell";

export const Route = createFileRoute("/ciandlithe/legal-aid" as never)({
  component: CiandlitheLegalAidPage,
});

export function CiandlitheLegalAidPage(): React.ReactElement {
  return (
    <CiandlithePersonaShell
      slug="legal-aid"
      title="Legal Aid Board (ROI) & LSA NI Application Prep"
      subtitle="Organise case summaries, key exhibit schedules, and means/merits supporting documents prior to solicitor intake."
      jurisdictions="ROI (Legal Aid Board) · NI (LSA NI)"
      zoneASummary="Public guidance on civil legal aid eligibility frameworks, merits tests, and supporting documentation expectations in ROI and NI."
      statutoryHooks={[
        "ROI: Civil Legal Aid Act 1995 & Legal Aid Board Law Centres",
        "NI: Access to Justice (NI) Order 2003 & Legal Services Agency NI (LSA NI)",
        "Early evidence summary & statutory limitation urgency notes",
      ]}
      checklist={[
        "Prepare a concise 1-page timeline highlighting upcoming limitation dates.",
        "List top 10 corroborating exhibits with page counts and dates.",
        "Keep financial/means paperwork strictly in local encrypted storage.",
      ]}
      zoneBDescription="Assemble a clean, analyst-reviewed Schedule of Evidence in /ciandlithe/workbench before attending your legal aid consultation."
    />
  );
}

export default CiandlitheLegalAidPage;
