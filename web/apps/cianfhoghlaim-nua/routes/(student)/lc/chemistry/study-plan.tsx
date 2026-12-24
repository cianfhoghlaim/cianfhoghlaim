// routes/(student)/lc/chemistry/study-plan.tsx — Chemistry study plan page.

import {
  ExamPaperCardGrid,
  KCWeightsBar,
  StudyPlanCard,
  WeekTimeline,
} from "@cianfhoghlaim/a2ui";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { useStudyPlan } from "../../../../src/hooks/useStudyPlan";

export const Route = createFileRoute("/lc/chemistry/study-plan" as never)({
  component: ChemistryStudyplanPage,
});

function ChemistryStudyplanPage(): React.ReactElement {
  const { data, loading, error, request } = useStudyPlan("chemistry");
  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-6 p-6">
      <h1 className="text-2xl font-bold text-slate-900">
        Chemistry — Study plan
      </h1>
      <p className="text-slate-600">
        Chemistry study plan generator (LC Higher Level) powered by{" "}
        <code>/api/planner/study-plan</code> on the Hono API gateway.
      </p>

      <StudyPlanCard
        data={data}
        loading={loading}
        error={error}
        onRequestPlan={() => {
          void request({ duration_weeks: 12, language: "en" });
        }}
      />

      {data ? (
        <section className="space-y-4">
          <h2 className="text-lg font-semibold text-slate-800">
            Weekly themes
          </h2>
          <WeekTimeline
            weeks={data.weeks_plan ?? []}
            onSelectWeek={() => undefined}
          />
          {data.kc_weights && data.kc_weights.length > 0 ? (
            <KCWeightsBar items={data.kc_weights} title="Key competencies" />
          ) : null}
          {data.recommended_past_papers &&
          data.recommended_past_papers.length > 0 ? (
            <ExamPaperCardGrid papers={data.recommended_past_papers} />
          ) : null}
        </section>
      ) : null}
    </div>
  );
}
