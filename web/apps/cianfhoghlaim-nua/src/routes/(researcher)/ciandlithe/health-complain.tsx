import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { CiandlithePersonaShell } from "./_persona-shell";

export const Route = createFileRoute("/ciandlithe/health-complain" as never)({
  component: CiandlitheHealthComplainPage,
});

export function CiandlitheHealthComplainPage(): React.ReactElement {
  return (
    <CiandlithePersonaShell
      slug="health-complain"
      title="Health Service Complaints (HSE / HSCNI)"
      subtitle="Clinical correspondence chronologies, patient safety escalation ladders, and Ombudsman / NIPSO complaint preparation."
      jurisdictions="ROI (HSE · Ombudsman) · NI (HSCNI · NIPSO)"
      zoneASummary="Zone-A reference for statutory healthcare complaints, subject access requests, and independent review mechanisms across Ireland and Northern Ireland."
      statutoryHooks={[
        "ROI: Health Act 2004 Part 9 (Your Service Your Say) & Office of the Ombudsman",
        "NI: HSC Complaints Procedure & Northern Ireland Public Services Ombudsman (NIPSO)",
        "GDPR Art. 15 / UK GDPR medical record access timelines (1 calendar month)",
      ]}
      checklist={[
        "Track written complaint lodgement dates and acknowledgement clocks.",
        "Separate clinical facts and records from policy/governance questions.",
        "Verify redaction of third-party identifiers prior to sharing drafts.",
      ]}
      zoneBDescription="All personal health records, clinical letters, and GP notes remain strictly local in Zone B with zero cloud API egress."
    />
  );
}

export default CiandlitheHealthComplainPage;
