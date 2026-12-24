// routes/(student)/lc/gaeilge/study-plan.tsx — Gaeilge study plan page.

import {
  ExamPaperCardGrid,
  KCWeightsBar,
  StudyPlanCard,
  WeekTimeline,
} from "@cianfhoghlaim/a2ui";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { useStudyPlan } from "../../../../src/hooks/useStudyPlan";

export const Route = createFileRoute("/lc/gaeilge/study-plan" as never)({
  component: GaeilgeStudyplanPage,
});

function GaeilgeStudyplanPage(): React.ReactElement {
  const { data, loading, error, request } = useStudyPlan("gaeilge");
  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-6 p-6">
      <h1 className="text-2xl font-bold text-slate-900">
        Gaeilge — Study plan
      </h1>
      <p className="text-slate-600">
        Gaeilge study plan generator (LC Higher Level) with Irish dialect
        dispatch (Connacht / Munster / Ulster / Standard) via{" "}
        <code>/api/planner/study-plan</code>.
      </p>

      <StudyPlanCard
        data={data}
        loading={loading}
        error={error}
        onRequestPlan={() => {
          void request({
            duration_weeks: 16,
            dialect: "connacht",
            language: "en_and_ga",
          });
        }}
      />

      {data ? (
        <section className="space-y-4">
          <h2 className="text-lg font-semibold text-slate-800">
            Seachtainí (Weekly themes)
          </h2>
          <WeekTimeline weeks={data.weeks_plan ?? []} />
          {data.kc_weights && data.kc_weights.length > 0 ? (
            <KCWeightsBar items={data.kc_weights} title="Príomh-inniúlachtaí" />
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
