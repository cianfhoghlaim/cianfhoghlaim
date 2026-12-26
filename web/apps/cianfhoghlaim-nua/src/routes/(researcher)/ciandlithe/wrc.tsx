import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { CiandlithePersonaShell } from "./_persona-shell";

export const Route = createFileRoute("/ciandlithe/wrc" as never)({
  component: CiandlitheWrcPage,
});

export function CiandlitheWrcPage(): React.ReactElement {
  return (
    <CiandlithePersonaShell
      slug="wrc"
      title="Workplace Relations Commission (ROI) & OITFET (NI)"
      subtitle="Equality, disability accommodation, and employment-tribunal evidence assembly across ROI and Northern Ireland."
      jurisdictions="ROI (WRC) · NI (OITFET)"
      zoneASummary="Comparative guidance covering ROI Equal Status / Employment Equality Acts and NI Disability Discrimination Act 1995 (not GB Equality Act 2010)."
      statutoryHooks={[
        "ROI: Equal Status Acts 2000–2018 (2-month notification / 6-month complaint)",
        "ROI: Employment Equality Acts 1998–2021 (WRC adjudication)",
        "NI: Disability Discrimination Act 1995 (NI) & OITFET (3-month primary deadline)",
      ]}
      checklist={[
        "Record exact dates of reasonable accommodation requests and replies.",
        "Link comparator evidence and medical context to specific claim elements.",
        "Double-check statutory notification deadlines before any manual filing.",
      ]}
      zoneBDescription="Organise correspondence threads, workplace policies, and disability adjustment requests locally inside stedding/dlithe_vault/."
    />
  );
}

export default CiandlitheWrcPage;
