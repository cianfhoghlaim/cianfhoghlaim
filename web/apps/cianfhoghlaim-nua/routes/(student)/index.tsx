// routes/(student)/index.tsx — Student route group landing page.

import { SubjectCardGrid, type SubjectCardData } from "@cianfhoghlaim/a2ui";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import * as React from "react";

export const Route = createFileRoute("/" as never)({
  component: StudentLandingPage,
});

const PHASE_1_SUBJECTS: SubjectCardData[] = [
  {
    slug: "chemistry",
    display_name: "Chemistry",
    display_name_ga: "Ceimic",
    stage: "lc",
    jurisdiction: "ireland",
    ncca_code: "LC-CHEM-LO",
    lo_codes_count: 45,
    past_papers_count: 12,
    marking_schemes_count: 12,
    colour: "#1e80c6",
  },
  {
    slug: "mathematics",
    display_name: "Mathematics",
    display_name_ga: "Matamaitic",
    stage: "lc",
    jurisdiction: "ireland",
    ncca_code: "LC-MATH-LO",
    lo_codes_count: 52,
    past_papers_count: 12,
    marking_schemes_count: 12,
    colour: "#cc9966",
  },
  {
    slug: "gaeilge",
    display_name: "Gaeilge",
    display_name_ga: "Gaeilge",
    stage: "lc",
    jurisdiction: "ireland",
    ncca_code: "LC-GAEL-LO",
    lo_codes_count: 38,
    past_papers_count: 10,
    marking_schemes_count: 10,
    colour: "#28955e",
  },
  {
    slug: "computer_science",
    display_name: "Computer Science",
    display_name_ga: "Ríomheolaíocht",
    stage: "lc",
    jurisdiction: "ireland",
    ncca_code: "LC-COMP-LO",
    lo_codes_count: 42,
    past_papers_count: 8,
    marking_schemes_count: 8,
    colour: "#5a4fcf",
  },
];

function StudentLandingPage(): React.ReactElement {
  const navigate = useNavigate();

  return (
    <section className="space-y-6">
      <header>
        <h2 className="text-2xl font-bold text-slate-900">
          Student — Leaving Certificate & British Isles Syllabi
        </h2>
        <p className="mt-2 text-slate-600">
          Chat-with-syllabus and personalized study-plan surface for Leaving
          Certificate subjects (Chemistry, Mathematics, Gaeilge, Computer
          Science) across all 8 British Isles education jurisdictions.
        </p>
      </header>

      <SubjectCardGrid
        subjects={PHASE_1_SUBJECTS}
        onSelect={(subject) => {
          void navigate({ to: `/lc/${subject.slug}/study-plan` as string });
        }}
      />

      <div className="rounded-lg border border-slate-200 bg-white p-4">
        <h3 className="text-sm font-semibold text-slate-800">
          Platform capabilities
        </h3>
        <ul className="mt-2 space-y-1 text-sm text-slate-600">
          <li>• Live Hono `/api/planner/study-plan` syllabus planner with offline resilience</li>
          <li>• AG-UI 1.0 SSE streaming via `/api/agui/sse` & `/api/agui/run`</li>
          <li>• Canonical 14-table `@cianfhoghlaim/db` Convex persistence</li>
          <li>• A2UI v1.0 catalog provided via `A2UICatalogContext`</li>
        </ul>
      </div>
    </section>
  );
}

export default StudentLandingPage;
