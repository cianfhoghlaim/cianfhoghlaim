/**
 * Cianfhoghlaim — Entire British Isles Education Hub (`/education`).
 *
 * Covers all 8 British Isles subnations (IE, NIR, ENG, SCT, WLS, IMN, JEY, GGY)
 * backed by `/api/curriculum/british-isles/overview` (`british_isles_corpus_manifest.duckdb`
 * 5,194 PDFs + Phase 4 NCCE 48 equivalencies + 26 NI<->ROI crosswalks).
 */
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { LineageStrip } from "../components/lineage";
import { getApiBaseUrl } from "../copilot/agui-bridge";

interface SubnationItem {
  code: string;
  name: string;
  authorities: string;
  stages: string[];
  flagship_qualifications: string;
  vernacular_medium: string;
  hydrated_pdfs: number;
  highlight: string;
}

interface BritishIslesEducationPayload {
  ok: boolean;
  subnation_count: number;
  total_hydrated_pdfs: number;
  ncce_equivalency_pairs: number;
  ni_roi_equivalency_pairs: number;
  subnations: SubnationItem[];
  equivalency_matrix: Array<{
    band: string;
    roi_lc: string;
    ni_eng_alevel: string;
    scotland_sqa: string;
    wales_crown: string;
  }>;
  gemini_decisions_rubric_preview?: {
    model: string;
    capability: string;
  };
}

export function BritishIslesEducationPage(): React.ReactElement {
  const [selectedCode, setSelectedCode] = React.useState<string>("IE");

  const eduQ = useQuery<BritishIslesEducationPayload>({
    queryKey: ["curriculum", "british-isles", "overview"],
    queryFn: async () => {
      const res = await fetch(`${getApiBaseUrl()}/api/curriculum/british-isles/overview`, {
        credentials: "include",
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()) as BritishIslesEducationPayload;
    },
  });

  const subnations = eduQ.data?.subnations ?? [];
  const active = subnations.find((s) => s.code === selectedCode) ?? subnations[0] ?? null;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-emerald-200 bg-white p-6 shadow-xs">
        <div className="max-w-3xl space-y-1.5">
          <div className="text-xs font-bold uppercase tracking-wider text-emerald-700">
            Cianfhoghlaim · Entire British Isles Education Lakehouse (8 Subnations)
          </div>
          <h2 className="text-2xl font-bold text-slate-900">
            British Isles Curriculum, Qualification Cross-Walk &amp; Assessment Hub
          </h2>
          <p className="text-xs leading-relaxed text-slate-600">
            Unifies Republic of Ireland (NCCA/SEC), Northern Ireland (CCEA), England (DfE/Ofqual/NCCE),
            Scotland (SQA CfE), Wales (WJEC AoLEs), Isle of Man (DESC), Jersey (CYPES), and Guernsey
            with Phase 1 Study Plans, Phase 4 NCCE Learning Graphs, Phase 6 Dialect Oral Players,
            Phase 7 7-Stage Certificates &amp; Túatha Formative Realms.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <Link to="/student" className="rounded-lg bg-slate-900 px-3 py-2 font-semibold text-white hover:bg-indigo-700">
            NI + ROI Subject Explorer →
          </Link>
          <Link to="/provenance" className="rounded-lg border border-slate-300 bg-white px-3 py-2 font-semibold text-slate-700 hover:bg-slate-50">
            5-Tile Syllabus Provenance
          </Link>
          <Link to="/ipad-exams" className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 font-semibold text-indigo-800 hover:bg-indigo-100">
            iPad Exam Studio
          </Link>
        </div>
      </header>

      <LineageStrip routeId="education" />

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs text-slate-500">British Isles Subnations</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{eduQ.data?.subnation_count ?? 8}</div>
          <div className="text-[11px] text-emerald-700">IE · NIR · ENG · SCT · WLS · IMN · JEY · GGY</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs text-slate-500">Hydrated Curriculum PDFs</div>
          <div className="mt-1 text-2xl font-bold text-emerald-700">
            {(eduQ.data?.total_hydrated_pdfs ?? 5194).toLocaleString()}
          </div>
          <div className="text-[11px] text-slate-500">british_isles_corpus_manifest.duckdb</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs text-slate-500">NCCE + NI↔ROI Equivalencies</div>
          <div className="mt-1 text-2xl font-bold text-indigo-700">
            {(eduQ.data?.ncce_equivalency_pairs ?? 48) + (eduQ.data?.ni_roi_equivalency_pairs ?? 26)}
          </div>
          <div className="text-[11px] text-slate-500">48 Phase-4 NCCE + 26 NI↔ROI pairs</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs text-slate-500">Gemini Decisions Scoring</div>
          <div className="mt-1 text-lg font-bold text-amber-700">
            {eduQ.data?.gemini_decisions_rubric_preview?.model ?? "gemini-decision-1"}
          </div>
          <div className="text-[11px] text-slate-500">Up to 1,000 calibrated rubric criteria</div>
        </div>
      </div>

      {/* Interactive 8-Subnation Switcher */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
        <div className="flex flex-wrap gap-2">
          {subnations.map((s) => (
            <button
              key={s.code}
              type="button"
              onClick={() => setSelectedCode(s.code)}
              className={
                "rounded-lg border px-3 py-1.5 text-xs font-semibold transition " +
                (active?.code === s.code
                  ? "border-emerald-600 bg-emerald-600 text-white"
                  : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-white")
              }
            >
              {s.code} · {s.name}
            </button>
          ))}
        </div>

        {active ? (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  {active.name} ({active.authorities})
                </h3>
                <div className="text-xs text-slate-600">{active.flagship_qualifications}</div>
              </div>
              <span className="rounded-full bg-emerald-100 px-3 py-1 font-mono text-xs font-bold text-emerald-900">
                {active.hydrated_pdfs.toLocaleString()} Hydrated PDFs
              </span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {active.stages.map((st) => (
                <span key={st} className="rounded-md border border-emerald-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-800">
                  {st}
                </span>
              ))}
            </div>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2 text-xs">
              <div className="rounded-lg bg-white p-3 border border-slate-200">
                <div className="font-semibold text-slate-900">Vernacular &amp; Bilingual Medium</div>
                <p className="mt-1 text-slate-600">{active.vernacular_medium}</p>
              </div>
              <div className="rounded-lg bg-white p-3 border border-slate-200">
                <div className="font-semibold text-slate-900">Staging Lakehouse &amp; A2UI Capabilities</div>
                <p className="mt-1 text-slate-600">{active.highlight}</p>
              </div>
            </div>
          </div>
        ) : null}
      </section>

      {/* Cross-Jurisdiction Qualification & Tariff Equivalency Matrix */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
        <h3 className="text-base font-bold text-slate-900">
          Cross-Jurisdiction Qualification &amp; Grading Equivalency Matrix (EQF / SCQF / CAO / UCAS)
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2 pr-4">Band</th>
                <th className="py-2 pr-4">ROI Leaving Cert</th>
                <th className="py-2 pr-4">NI CCEA / ENG A-Level &amp; GCSE</th>
                <th className="py-2 pr-4">Scotland SQA</th>
                <th className="py-2">Wales WJEC / Crown Dependencies</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {(eduQ.data?.equivalency_matrix ?? []).map((row) => (
                <tr key={row.band}>
                  <td className="py-2.5 pr-4 font-semibold text-slate-900">{row.band}</td>
                  <td className="py-2.5 pr-4">{row.roi_lc}</td>
                  <td className="py-2.5 pr-4">{row.ni_eng_alevel}</td>
                  <td className="py-2.5 pr-4">{row.scotland_sqa}</td>
                  <td className="py-2.5">{row.wales_crown}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
