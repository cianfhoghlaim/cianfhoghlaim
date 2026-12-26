// routes/(author)/index.tsx — Author audience landing page:
// Curriculum & BAML Quest Pack authoring studio powered by TanStack Form.

import { CurriculumCard, LearningOutcome } from "@cianfhoghlaim/a2ui";
import { useForm } from "@tanstack/react-form";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";
import { LineageStrip } from "../../components/lineage";

export const Route = createFileRoute("/author/" as never)({
  component: AuthorLandingPage,
});

interface QuestPackDraft {
  title: string;
  jurisdiction: string;
  stage: string;
  subject: string;
  language: "en" | "ga" | "en_and_ga";
  loCode: string;
  loText: string;
  totalMarks: number;
  estimatedMinutes: number;
}

export function AuthorLandingPage(): React.ReactElement {
  const [savedPacks, setSavedPacks] = React.useState<QuestPackDraft[]>([
    {
      title: "Equilibrium & Le Chatelier's Principle Mastery Pack",
      jurisdiction: "Ireland",
      stage: "LC_HL",
      subject: "chemistry",
      language: "en_and_ga",
      loCode: "LC-CHEM-4.2",
      loText:
        "Predict and explain the effect of temperature, pressure, and concentration changes on dynamic chemical equilibria.",
      totalMarks: 50,
      estimatedMinutes: 35,
    },
  ]);

  const form = useForm({
    defaultValues: {
      title: "Calculus Rates of Change Quest Pack",
      jurisdiction: "Ireland",
      stage: "LC_HL",
      subject: "mathematics",
      language: "en_and_ga" as QuestPackDraft["language"],
      loCode: "LC-MATH-3.4",
      loText:
        "Model instantaneous rates of change using first principles and differentiation rules across bilingual contexts.",
      totalMarks: 60,
      estimatedMinutes: 40,
    },
    onSubmit: async ({ value }) => {
      setSavedPacks((prev) => [value, ...prev]);
    },
  });

  return (
    <section className="space-y-6">
      <header>
        <h2 className="text-2xl font-bold text-slate-900">
          Author — Curriculum & BAML Quest Pack Studio
        </h2>
        <p className="mt-2 max-w-3xl text-slate-600">
          Design bilingual formative-assessment quest packs aligned to NCCA,
          WJEC, SQA, CCEA, and DfE learning outcomes. Validated schemas compile
          directly to <code>b.GenerateSubjectQuestPack(...)</code> and persist to
          the Convex <code>quest_packs</code> table.
        </p>
      </header>
      <p className="cf-muted text-xs">Build: author bilingual quest packs that compile from BAML schemas.</p>
      <LineageStrip routeId="author" />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            e.stopPropagation();
            void form.handleSubmit();
          }}
          className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
        >
          <h3 className="text-base font-semibold text-slate-900">
            New BAML Quest Pack Specification
          </h3>

          <form.Field name="title">
            {(field) => (
              <div>
                <label
                  htmlFor="qp-title"
                  className="block text-xs font-medium text-slate-700"
                >
                  Quest Pack Title
                </label>
                <input
                  id="qp-title"
                  type="text"
                  value={field.state.value}
                  onChange={(e) => field.handleChange(e.target.value)}
                  className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
            )}
          </form.Field>

          <div className="grid grid-cols-2 gap-3">
            <form.Field name="jurisdiction">
              {(field) => (
                <div>
                  <label
                    htmlFor="qp-jurisdiction"
                    className="block text-xs font-medium text-slate-700"
                  >
                    Jurisdiction
                  </label>
                  <select
                    id="qp-jurisdiction"
                    value={field.state.value}
                    onChange={(e) => field.handleChange(e.target.value)}
                    className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
                  >
                    <option value="Ireland">Ireland (NCCA)</option>
                    <option value="England">England (DfE / AQA)</option>
                    <option value="Scotland">Scotland (SQA)</option>
                    <option value="Wales">Wales (WJEC / CBAC)</option>
                    <option value="Northern Ireland">Northern Ireland (CCEA)</option>
                  </select>
                </div>
              )}
            </form.Field>

            <form.Field name="subject">
              {(field) => (
                <div>
                  <label
                    htmlFor="qp-subject"
                    className="block text-xs font-medium text-slate-700"
                  >
                    Subject Slug
                  </label>
                  <select
                    id="qp-subject"
                    value={field.state.value}
                    onChange={(e) => field.handleChange(e.target.value)}
                    className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
                  >
                    <option value="mathematics">mathematics</option>
                    <option value="chemistry">chemistry</option>
                    <option value="gaeilge">gaeilge</option>
                    <option value="computer_science">computer_science</option>
                    <option value="history">history</option>
                  </select>
                </div>
              )}
            </form.Field>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <form.Field name="loCode">
              {(field) => (
                <div>
                  <label
                    htmlFor="qp-locode"
                    className="block text-xs font-medium text-slate-700"
                  >
                    LO Code
                  </label>
                  <input
                    id="qp-locode"
                    type="text"
                    value={field.state.value}
                    onChange={(e) => field.handleChange(e.target.value)}
                    className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 font-mono text-sm"
                  />
                </div>
              )}
            </form.Field>

            <form.Field name="totalMarks">
              {(field) => (
                <div>
                  <label
                    htmlFor="qp-marks"
                    className="block text-xs font-medium text-slate-700"
                  >
                    Total Marks
                  </label>
                  <input
                    id="qp-marks"
                    type="number"
                    value={field.state.value}
                    onChange={(e) =>
                      field.handleChange(Number(e.target.value) || 0)
                    }
                    className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
                  />
                </div>
              )}
            </form.Field>

            <form.Field name="language">
              {(field) => (
                <div>
                  <label
                    htmlFor="qp-lang"
                    className="block text-xs font-medium text-slate-700"
                  >
                    Language
                  </label>
                  <select
                    id="qp-lang"
                    value={field.state.value}
                    onChange={(e) =>
                      field.handleChange(
                        e.target.value as QuestPackDraft["language"],
                      )
                    }
                    className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
                  >
                    <option value="en">English (en)</option>
                    <option value="ga">Gaeilge (ga)</option>
                    <option value="en_and_ga">Bilingual (en_and_ga)</option>
                  </select>
                </div>
              )}
            </form.Field>
          </div>

          <form.Field name="loText">
            {(field) => (
              <div>
                <label
                  htmlFor="qp-lotext"
                  className="block text-xs font-medium text-slate-700"
                >
                  Learning Outcome Statement
                </label>
                <textarea
                  id="qp-lotext"
                  rows={3}
                  value={field.state.value}
                  onChange={(e) => field.handleChange(e.target.value)}
                  className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
            )}
          </form.Field>

          <button
            type="submit"
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
          >
            Compile & Stage Quest Pack
          </button>
        </form>

        <div className="space-y-4">
          <h3 className="text-base font-semibold text-slate-900">
            Staged Quest Packs ({savedPacks.length})
          </h3>
          {savedPacks.map((pack, idx) => (
            <div key={`${pack.loCode}-${idx}`} className="space-y-2">
              <CurriculumCard
                componentId={`author-pack-${idx}`}
                title={pack.title}
                nation={pack.jurisdiction}
                level={`${pack.stage} · ${pack.totalMarks} marks · ${pack.language}`}
                subject={pack.subject}
                learningOutcomes={[`${pack.loCode}: ${pack.loText}`]}
              />
              <LearningOutcome
                componentId={`author-lo-${idx}`}
                code={pack.loCode}
                text={pack.loText}
                nation={pack.jurisdiction}
                level={pack.stage}
                subject={pack.subject}
              />
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export default AuthorLandingPage;
