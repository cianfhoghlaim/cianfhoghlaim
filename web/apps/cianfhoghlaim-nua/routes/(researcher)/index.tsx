// routes/(researcher)/index.tsx — Researcher audience landing page:
// Corpus, DuckLake 1.0 time-travel snapshots & RAGAS analytics overview.

import { DataTable, MarimoEmbed, StatusCard } from "@cianfhoghlaim/a2ui";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

export const Route = createFileRoute("/researcher/")({
  component: ResearcherLandingPage,
});

const CORPUS_RAGAS_ROWS: Array<Record<string, unknown>> = [
  {
    jurisdiction: "Ireland (ie)",
    corpus: "NCCA Senior & Junior Cycle + SEC Papers",
    documents: "4,820",
    ducklake_snapshot: "snap_2026_09_01_ie_v14",
    faithfulness: "0.96",
    answer_relevancy: "0.94",
    context_recall: "0.93",
  },
  {
    jurisdiction: "England (eng)",
    corpus: "DfE KS1–KS4 + AQA / OCR / Edexcel / NCCE",
    documents: "6,340",
    ducklake_snapshot: "snap_2026_09_01_eng_v12",
    faithfulness: "0.95",
    answer_relevancy: "0.93",
    context_recall: "0.92",
  },
  {
    jurisdiction: "Scotland (sct)",
    corpus: "Education Scotland CfE + SQA National 5 / Higher + Gàidhlig",
    documents: "2,910",
    ducklake_snapshot: "snap_2026_09_01_sct_v09",
    faithfulness: "0.94",
    answer_relevancy: "0.92",
    context_recall: "0.91",
  },
  {
    jurisdiction: "Wales (wls)",
    corpus: "Cwricwlwm i Gymru + WJEC / CBAC TGAU & Safon Uwch",
    documents: "2,480",
    ducklake_snapshot: "snap_2026_09_01_wls_v10",
    faithfulness: "0.95",
    answer_relevancy: "0.93",
    context_recall: "0.91",
  },
  {
    jurisdiction: "Northern Ireland (ni)",
    corpus: "CCEA Foundation–KS4, GCSE, GCE + Gaelscoil & Ulster-Scots",
    documents: "1,950",
    ducklake_snapshot: "snap_2026_09_01_ni_v08",
    faithfulness: "0.94",
    answer_relevancy: "0.91",
    context_recall: "0.90",
  },
  {
    jurisdiction: "Crown Dependencies (im, je, gg)",
    corpus: "Isle of Man DESC (Gaelg), Jersey (Jèrriais) & Guernsey (Guernésiais)",
    documents: "1,120",
    ducklake_snapshot: "snap_2026_09_01_crown_v06",
    faithfulness: "0.92",
    answer_relevancy: "0.90",
    context_recall: "0.89",
  },
];

function ResearcherLandingPage(): React.ReactElement {
  const [showNotebook, setShowNotebook] = React.useState(false);

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Researcher — Corpus, DuckLake & RAGAS Analytics
          </h2>
          <p className="mt-2 max-w-3xl text-slate-600">
            Inspect British Isles Education Pipeline (BIEP v3) document corpora,
            DuckLake 1.0 time-travel snapshots, CocoIndex vector embeddings, and
            continuous RAGAS retrieval-evaluation benchmarks across all 8
            jurisdictions.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowNotebook((prev) => !prev)}
          className="rounded-md border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-sm font-medium text-indigo-700 hover:bg-indigo-100"
        >
          {showNotebook ? "Hide Marimo Notebook" : "Launch Marimo Analytics"}
        </button>
      </header>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatusCard
          componentId="corpus-total"
          title="19,620 Indexed Syllabus & Exam PDFs"
          message="Sorted in DuckLake by (subject, board, year, language) with Garage S3 backing."
          status="success"
        />
        <StatusCard
          componentId="ragas-score"
          title="0.94 Mean RAGAS Faithfulness"
          message="Evaluated across EN, GA, CY, GD, GV, Jèrriais, and Guernésiais evaluation sets."
          status="info"
        />
        <StatusCard
          componentId="cocoindex-status"
          title="CocoIndex v1 + Cognee Graph Active"
          message="Live lineage deep-links to source PDF page & BAML extraction trace."
          status="success"
        />
      </div>

      <DataTable
        componentId="biep-corpus-ragas-table"
        title="BIEP v3 Corpus Coverage, DuckLake Snapshots & RAGAS Benchmarks"
        columns={[
          { key: "jurisdiction", label: "Jurisdiction" },
          { key: "corpus", label: "Syllabus & Exam Corpus" },
          { key: "documents", label: "Docs" },
          { key: "ducklake_snapshot", label: "DuckLake Snapshot" },
          { key: "faithfulness", label: "Faithfulness" },
          { key: "answer_relevancy", label: "Relevancy" },
          { key: "context_recall", label: "Recall" },
        ]}
        rows={CORPUS_RAGAS_ROWS}
      />

      {showNotebook ? (
        <MarimoEmbed
          notebookPath="notebooks/biep_v3_ragas_overview.py"
          title="BIEP v3 DuckLake & RAGAS Interactive Notebook"
          subject="mathematics"
          full={false}
        />
      ) : null}
    </section>
  );
}

export default ResearcherLandingPage;
