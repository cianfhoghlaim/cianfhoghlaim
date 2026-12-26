/**
 * Ciancheiltis — Entire British Isles Vernaculars, Seanchló HTR & Folklore Workbench (`/ciancheiltis`).
 *
 * Covers all 8 insular & Celtic vernaculars (ga, gd, cy, gv, kw, sco, nrf, br) backed by
 * `/api/sruth/ciancheiltis/overview`, Dúchas CBES Seanchló HTR, CLARIN-UK, Logainm cognates,
 * and the Phase 6 Pipecat/MMS-TTS/Chatterbox dialect router.
 */
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { LineageStrip } from "../components/lineage";
import { getApiBaseUrl } from "../copilot/agui-bridge";

interface VernacularItem {
  code: string;
  name: string;
  branch: string;
  regions: string;
  dlt_sources: string[];
  tts_asr: string[];
  toponym_cognates: Record<string, string>;
}

interface HtrSample {
  id: string;
  collection: string;
  county: string;
  dialect: string;
  diplomatic_seanchlo: string;
  caighdean: string;
  english_gloss: string;
  atu_motif: string;
  cer_status?: string;
}

interface CiancheiltisPayload {
  ok: boolean;
  vernacular_count: number;
  vernaculars: VernacularItem[];
  htr_samples: HtrSample[];
  live_counts?: {
    duchas_htr_images: number;
    hitl_heritage_approvals: number;
    tuatha_historical_polities: number;
    tuatha_primary_sources: number;
  };
}

export function CiancheiltisWorkbenchPage(): React.ReactElement {
  const [selectedCode, setSelectedCode] = React.useState<string>("ga");
  const [tab, setTab] = React.useState<"vernaculars" | "htr" | "cognates">("vernaculars");

  const dataQ = useQuery<CiancheiltisPayload>({
    queryKey: ["sruth", "ciancheiltis", "overview"],
    queryFn: async () => {
      const res = await fetch(`${getApiBaseUrl()}/api/sruth/ciancheiltis/overview`, {
        credentials: "include",
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()) as CiancheiltisPayload;
    },
  });

  const vernaculars = dataQ.data?.vernaculars ?? [];
  const active = vernaculars.find((v) => v.code === selectedCode) ?? vernaculars[0] ?? null;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-teal-200 bg-white p-6 shadow-xs">
        <div className="max-w-3xl space-y-1.5">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-700">
            sruth/ciancheiltis · Entire British Isles &amp; Celtic Linguistic Continuum
          </div>
          <h2 className="text-2xl font-bold text-slate-900">
            8-Vernacular Corpus, Dúchas Seanchló HTR, CLARIN-UK &amp; Dialect Audio Studio
          </h2>
          <p className="text-xs leading-relaxed text-slate-600">
            Unites Gaeilge (Munster · Connacht · Ulster), Gàidhlig, Cymraeg, Gaelg, Kernewek,
            Ulster-Scots/Scots, Jèrriais/Guernésiais, and Brezhoneg across Gaois, Dúchas CBES,
            Logainm, Téarma, CLARIN-UK UD treebanks, HiddenHeritages ATU &amp; Túatha&apos;s 1.5× ANAM bonus.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <Link to="/tuatha-atlas" className="rounded-lg bg-teal-700 px-3 py-2 font-semibold text-white hover:bg-teal-800">
            Túatha Dual-World Atlas →
          </Link>
          <Link to="/mmo" className="rounded-lg border border-teal-200 bg-teal-50 px-3 py-2 font-semibold text-teal-900 hover:bg-teal-100">
            1.5× Vernacular MMO
          </Link>
        </div>
      </header>

      <LineageStrip routeId="ciancheiltis" />

      {/* Live Staging Counts */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs text-slate-500">Insular &amp; Celtic Vernaculars</div>
          <div className="mt-1 text-2xl font-bold text-teal-700">{dataQ.data?.vernacular_count ?? 8}</div>
          <div className="text-[11px] text-slate-500">ga · gd · cy · gv · kw · sco · nrf · br</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs text-slate-500">Dúchas Seanchló HTR Crops</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{dataQ.data?.live_counts?.duchas_htr_images ?? 12}</div>
          <div className="text-[11px] text-slate-500">arm1-oci:/srv/stedding/lakehouse/</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs text-slate-500">Historical Polities &amp; Sources</div>
          <div className="mt-1 text-2xl font-bold text-indigo-700">
            {dataQ.data?.live_counts?.tuatha_historical_polities ?? 17} / {dataQ.data?.live_counts?.tuatha_primary_sources ?? 22}
          </div>
          <div className="text-[11px] text-slate-500">tuatha_historical_atlas.duckdb</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs text-slate-500">Dialect TTS &amp; Oral Engine</div>
          <div className="mt-1 text-lg font-bold text-emerald-700">Pipecat + MMS-TTS</div>
          <div className="text-[11px] text-slate-500">mms-tts-gle · aba-tts · Chatterbox</div>
        </div>
      </div>

      {/* Sub-Tabs */}
      <div className="flex flex-wrap gap-2">
        {(
          [
            ["vernaculars", "1. 8-Vernacular British Isles Explorer"],
            ["htr", "2. Seanchló Palaeography & Dúchas HTR"],
            ["cognates", "3. Cross-Vernacular Toponymic Cognates"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={
              "rounded-lg px-3 py-1.5 text-xs font-semibold transition " +
              (tab === id
                ? "bg-slate-900 text-white"
                : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50")
            }
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "vernaculars" ? (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex flex-wrap gap-2">
            {vernaculars.map((v) => (
              <button
                key={v.code}
                type="button"
                onClick={() => setSelectedCode(v.code)}
                className={
                  "rounded-lg border px-3 py-1.5 text-xs font-semibold transition " +
                  (active?.code === v.code
                    ? "border-teal-700 bg-teal-700 text-white"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-white")
                }
              >
                {v.name} ({v.code})
              </button>
            ))}
          </div>

          {active ? (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 rounded-xl border border-teal-200 bg-teal-50/40 p-5 text-xs">
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <h3 className="text-lg font-bold text-slate-900">{active.name}</h3>
                  <span className="rounded-full bg-teal-100 px-2.5 py-0.5 text-[11px] font-semibold text-teal-900">
                    {active.branch}
                  </span>
                </div>
                <p className="text-slate-700">
                  <strong>Geography:</strong> {active.regions}
                </p>
                <p className="text-slate-700">
                  <strong>Speech / TTS / ASR Stack:</strong> {active.tts_asr.join(" · ")}
                </p>
              </div>
              <div className="space-y-2">
                <div className="font-bold text-slate-900">DLT &amp; CLARIN-UK Connectors</div>
                <div className="flex flex-wrap gap-1.5">
                  {active.dlt_sources.map((src) => (
                    <span key={src} className="rounded bg-white border border-teal-200 px-2 py-0.5 font-mono text-[11px] text-teal-900">
                      {src}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          ) : null}
        </section>
      ) : null}

      {tab === "htr" ? (
        <section className="space-y-3">
          {(dataQ.data?.htr_samples ?? []).map((sample) => (
            <div key={sample.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-2.5 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-bold text-slate-900">
                  {sample.collection} — {sample.county} ({sample.dialect})
                </span>
                <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-emerald-900">
                  CER: pending (Track 2 not yet run) · {sample.atu_motif}
                </span>
              </div>
              <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
                <div className="rounded-lg bg-amber-50/70 p-3 border border-amber-200">
                  <div className="text-[10px] font-bold uppercase text-amber-800">Diplomatic Seanchló</div>
                  <div className="mt-1 font-serif text-sm text-slate-900">{sample.diplomatic_seanchlo}</div>
                </div>
                <div className="rounded-lg bg-teal-50/70 p-3 border border-teal-200">
                  <div className="text-[10px] font-bold uppercase text-teal-800">Standardised Caighdeán</div>
                  <div className="mt-1 text-sm text-slate-900">{sample.caighdean}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 border border-slate-200">
                  <div className="text-[10px] font-bold uppercase text-slate-500">English Parallel Gloss</div>
                  <div className="mt-1 text-sm text-slate-700">{sample.english_gloss}</div>
                </div>
              </div>
            </div>
          ))}
        </section>
      ) : null}

      {tab === "cognates" ? (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs overflow-x-auto">
          <h3 className="mb-3 text-base font-bold text-slate-900">
            British Isles &amp; Celtic Toponymic Cognate Matrix (Logainm · Brittonic · Goidelic · Insular)
          </h3>
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2 pr-4">Vernacular</th>
                <th className="py-2 pr-4">Branch</th>
                <th className="py-2 pr-4">Settlement</th>
                <th className="py-2 pr-4">Fort / Stronghold</th>
                <th className="py-2 pr-4">Church / Enclosure</th>
                <th className="py-2">Hill / Mountain</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {vernaculars.map((v) => (
                <tr key={v.code}>
                  <td className="py-2 pr-4 font-semibold text-slate-900">{v.name}</td>
                  <td className="py-2 pr-4 text-slate-600">{v.branch}</td>
                  <td className="py-2 pr-4 font-mono">{v.toponym_cognates.settlement}</td>
                  <td className="py-2 pr-4 font-mono">{v.toponym_cognates.fort}</td>
                  <td className="py-2 pr-4 font-mono">{v.toponym_cognates.church}</td>
                  <td className="py-2 font-mono">{v.toponym_cognates.hill}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ) : null}
    </div>
  );
}
