import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { CiandlithePersonaShell } from "./_persona-shell";

export const Route = createFileRoute("/ciandlithe/self-rep" as never)({
  component: CiandlitheSelfRepPage,
});

export function CiandlitheSelfRepPage(): React.ReactElement {
  return (
    <CiandlithePersonaShell
      slug="self-rep"
      title="Self-Represented Litigant (Litigant in Person)"
      subtitle="Structured exhibit indexing, neutral chronology drafting, and RCJ (NI) 1980 Order 24 discovery preparation for personal litigants in ROI & NI."
      jurisdictions="ROI · NI"
      zoneASummary="Public guidance on court rules, procedural fairness (audi alteram partem), limitation clocks, and non-automated Order 24 discovery lists."
      statutoryHooks={[
        "RCJ (NI) 1980 Order 24 — List of Documents (Part I Disclosed / Part II Privileged)",
        "Rules of the Superior Courts (ROI) — Discovery & Chronology Conventions",
        "Limitation (NI) Order 1989 (3-yr PI / 6-yr contract-tort) vs ROI 2-yr PIAB clock",
      ]}
      checklist={[
        "Verify every exhibit date and custody hash in the Exhibit Tagger.",
        "Build a dated, neutral Master Chronology before drafting pleadings.",
        "Segregate CRIMINAL_HOLD material from civil Part I discovery.",
      ]}
      zoneBDescription="Use the local air-gapped workbench (:8888) to tag private PDFs, printed emails, and audio transcripts before preparing draft bundles for human review."
    />
  );
}

export default CiandlitheSelfRepPage;
