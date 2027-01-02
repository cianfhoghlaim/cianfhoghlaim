/**
 * `/cianfhoghlaim` — Separated Pillar 1: British Isles Education, Curricula & 8 Celtic Vernaculars.
 *
 * Unifies `/education`, `/ciancheiltis`, `/provenance`, `/tuatha-atlas`, and `/ipad-exams`
 * into one fast, zero-dead-endpoint Emerald & Gold master-detail workspace hydrated
 * directly from `/edge-snapshots/showcase.v1.json`, `tuatha-atlas.v1.json`, and
 * `cianfhoghlaim_education_subnations.parquet`.
 */
import { useQuery } from "@tanstack/react-query";
import { Link, useRouterState } from "@tanstack/react-router";
import * as React from "react";

import { AtlasSection } from "../components/demo/sections";
import { Track1Sample } from "../components/education/Track1Sample";
import { FrozenDuckLakeWasmExplorer } from "../components/lakehouse/FrozenDuckLakeWasmExplorer";
import {
  type PillarTabDescriptor,
  PillarWorkspaceShell,
} from "../components/stitch/PillarWorkspaceShell";
import {
  ciancheiltisOverviewOptions,
  educationOverviewOptions,
} from "../lib/edge-data/snapshot-client";

type CianfhoghlaimTab = "curricula" | "provenance" | "languages" | "atlas" | "sql";
const VALID_TABS: readonly CianfhoghlaimTab[] = [
  "curricula",
  "provenance",
  "languages",
  "atlas",
  "sql",
];

/** Schematic geographic coordinates for the 8 British Isles jurisdictions SVG map. */
const SUBNATION_MAP_NODES: ReadonlyArray<{
  code: string;
  short: string;
  cx: number;
  cy: number;
  r: number;
}> = [
  { code: "SCT", short: "Scotland", cx: 195, cy: 62, r: 30 },
  { code: "NIR", short: "N. Ireland", cx: 118, cy: 132, r: 24 },
  { code: "IE", short: "Ireland", cx: 82, cy: 185, r: 34 },
  { code: "IMN", short: "Isle of Man", cx: 162, cy: 150, r: 16 },
  { code: "WLS", short: "Wales", cx: 176, cy: 222, r: 24 },
  { code: "ENG", short: "England", cx: 235, cy: 210, r: 36 },
  { code: "GGY", short: "Guernsey", cx: 198, cy: 300, r: 15 },
  { code: "JEY", short: "Jersey", cx: 238, cy: 312, r: 15 },
];

export function CianfhoghlaimPillarPage({
  defaultTab = "curricula",
}: {
  defaultTab?: CianfhoghlaimTab;
}): React.ReactElement {
  const searchStr = useRouterState({ select: (s) => s.location.searchStr });
  const initialTab = React.useMemo<CianfhoghlaimTab>(() => {
    const t = new URLSearchParams(searchStr).get("tab") as CianfhoghlaimTab | null;
    return t && VALID_TABS.includes(t) ? t : defaultTab;
  }, [searchStr, defaultTab]);

  const [activeTab, setActiveTab] = React.useState<CianfhoghlaimTab>(initialTab);
  const [selectedJur, setSelectedJur] = React.useState<string>("IE");
  const [selectedLang, setSelectedLang] = React.useState<string>("ga");

  React.useEffect(() => {
    setActiveTab(initialTab);
  }, [initialTab]);

  const handleSelectTab = (id: string) => {
    const next = (VALID_TABS.includes(id as CianfhoghlaimTab) ? id : "curricula") as CianfhoghlaimTab;
    setActiveTab(next);
    if (typeof window !== "undefined") {
      const url = new URL(window.location.href);
      url.searchParams.set("tab", next);
      window.history.replaceState(null, "", url.pathname + url.search);
    }
  };

  const eduQ = useQuery(educationOverviewOptions());
  const langQ = useQuery(ciancheiltisOverviewOptions());

  const subnations = eduQ.data?.subnations ?? [];
  const activeSub =
    subnations.find((s) => s.code === selectedJur) ?? subnations[0] ?? null;

  const vernaculars = langQ.data?.vernaculars ?? [];
  const activeVern =
    vernaculars.find((v) => v.code === selectedLang) ?? vernaculars[0] ?? null;

  const tabs: PillarTabDescriptor[] = [
    {
      id: "curricula",
      label: "8-Subnation Map & Parity",
      badge: "8",
      summary:
        "Click any jurisdiction on the schematic map to inspect official exam boards, school stages, bilingual provision, and CAO/UCAS/SCQF grading parity.",
      render: () => (
        <div className="space-y-6">
          {/* Split Interactive British Isles Schematic Map + Active Jurisdiction Detail */}
          <div className="grid grid-cols-1 gap-5 rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-4 sm:p-5 lg:grid-cols-[310px_minmax(0,1fr)]">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="cf-eyebrow">Click a Jurisdiction</span>
                <span className="font-mono text-[10px] text-[var(--cf-text-muted)]">
                  8 British Isles Systems
                </span>
              </div>
              <svg
                viewBox="0 0 310 345"
                className="mx-auto h-auto w-full max-w-[290px] rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/70 p-2"
                role="img"
                aria-label="Interactive schematic map of the 8 British Isles education jurisdictions"
              >
                {/* Cross-sea parity lines */}
                <line x1="82" y1="185" x2="118" y2="132" stroke="var(--cf-border)" strokeDasharray="3 3" />
                <line x1="118" y1="132" x2="195" y2="62" stroke="var(--cf-border)" strokeDasharray="3 3" />
                <line x1="118" y1="132" x2="235" y2="210" stroke="var(--cf-border)" strokeDasharray="3 3" />
                <line x1="82" y1="185" x2="176" y2="222" stroke="var(--cf-border)" strokeDasharray="3 3" />
                <line x1="235" y1="210" x2="238" y2="312" stroke="var(--cf-border)" strokeDasharray="3 3" />
                <line x1="235" y1="210" x2="198" y2="300" stroke="var(--cf-border)" strokeDasharray="3 3" />

                {SUBNATION_MAP_NODES.map((node) => {
                  const row = subnations.find((s) => s.code === node.code);
                  const isSel = activeSub?.code === node.code;
                  const hasGemmaSpecs = (row?.extracted_markdown_docs ?? 0) > 0;
                  return (
                    <g
                      key={node.code}
                      onClick={() => setSelectedJur(node.code)}
                      className="cursor-pointer"
                    >
                      {hasGemmaSpecs ? (
                        <circle
                          cx={node.cx}
                          cy={node.cy}
                          r={node.r + 4}
                          fill="none"
                          stroke="var(--cf-gold)"
                          strokeWidth="1"
                          strokeDasharray="2.5 2.5"
                          opacity={isSel ? 0.95 : 0.55}
                        />
                      ) : null}
                      <circle
                        cx={node.cx}
                        cy={node.cy}
                        r={node.r}
                        fill={isSel ? "var(--cf-accent)" : "var(--cf-surface)"}
                        stroke={isSel ? "var(--cf-gold)" : "var(--cf-accent)"}
                        strokeWidth={isSel ? "2.5" : "1.25"}
                      />
                      <text
                        x={node.cx}
                        y={node.cy - 2}
                        textAnchor="middle"
                        fontSize="11"
                        fontWeight="700"
                        fill={isSel ? "var(--cf-surface)" : "var(--cf-text)"}
                      >
                        {node.code}
                      </text>
                      <text
                        x={node.cx}
                        y={node.cy + 11}
                        textAnchor="middle"
                        fontSize="8.5"
                        fill={isSel ? "var(--cf-surface)" : "var(--cf-text-muted)"}
                      >
                        {row ? `${row.hydrated_pdfs}` : node.short}
                      </text>
                    </g>
                  );
                })}
              </svg>
              <p className="text-center font-mono text-[9.5px] text-[var(--cf-text-muted)]">
                Dashed gold ring = live Docling + Gemma 4 specs &amp; 768-d vectors
              </p>
            </div>

            {/* Selected Subnation Editorial Detail */}
            <div className="flex flex-col justify-between space-y-4">
              <div className="flex flex-wrap gap-1.5">
                {subnations.map((s) => {
                  const sel = activeSub?.code === s.code;
                  return (
                    <button
                      key={s.code}
                      type="button"
                      onClick={() => setSelectedJur(s.code)}
                      style={
                        sel
                          ? { background: "var(--cf-accent)", color: "var(--cf-surface)" }
                          : undefined
                      }
                      className={`cursor-pointer rounded-full px-2.5 py-1 text-xs font-semibold transition ${
                        sel
                          ? ""
                          : "border border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)] hover:text-[var(--cf-text)]"
                      }`}
                    >
                      {s.code} · {s.name}
                    </button>
                  );
                })}
              </div>

              {activeSub ? (
                <div className="space-y-3">
                  <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[var(--cf-border)] pb-2.5">
                    <div>
                      <h2 className="cf-display text-xl font-bold text-[var(--cf-text)]">
                        {activeSub.name}
                      </h2>
                      <p className="text-xs text-[var(--cf-text-muted)]">
                        Statutory Authorities: <strong className="text-[var(--cf-text)]">{activeSub.authorities}</strong>
                      </p>
                    </div>
                    <span className="cf-chip cf-chip-accent font-mono text-xs tabular-nums">
                      {activeSub.hydrated_pdfs.toLocaleString()} official PDFs indexed
                    </span>
                  </div>

                  <div className="space-y-1">
                    <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--cf-text-muted)]">
                      Progression Stages &amp; Flagship Qualifications ({activeSub.flagship_qualifications})
                    </div>
                    <div className="flex flex-wrap gap-1.5 pt-0.5">
                      {activeSub.stages.map((st) => (
                        <span key={st} className="cf-chip text-xs">
                          {st}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                    <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/70 px-2.5 py-2">
                      <div className="font-mono text-sm font-bold tabular-nums text-[var(--cf-text)]">
                        {activeSub.hydrated_pdfs.toLocaleString()}
                      </div>
                      <div className="text-[10px] uppercase tracking-wider text-[var(--cf-text-muted)]">
                        PDFs Hydrated
                      </div>
                    </div>
                    <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/70 px-2.5 py-2">
                      <div className="font-mono text-sm font-bold tabular-nums text-[var(--cf-text)]">
                        {(activeSub.extracted_markdown_docs ?? 0).toLocaleString()}
                      </div>
                      <div className="text-[10px] uppercase tracking-wider text-[var(--cf-text-muted)]">
                        Markdown Docs
                      </div>
                    </div>
                    <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/70 px-2.5 py-2">
                      <div className="font-mono text-sm font-bold tabular-nums text-[var(--cf-accent)]">
                        {(activeSub.structured_specs_count ?? 0).toLocaleString()}
                      </div>
                      <div className="text-[10px] uppercase tracking-wider text-[var(--cf-text-muted)]">
                        Pydantic v2 Specs
                      </div>
                    </div>
                    <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/70 px-2.5 py-2">
                      <div className="font-mono text-sm font-bold tabular-nums text-[var(--cf-gold)]">
                        {(activeSub.indexed_chunks_count ?? 0).toLocaleString()}
                      </div>
                      <div className="text-[10px] uppercase tracking-wider text-[var(--cf-text-muted)]">
                        768-d Vectors
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-3 border-t border-[var(--cf-border)] pt-3 text-xs sm:grid-cols-2">
                    <div className="border-l-2 pl-3" style={{ borderColor: "var(--cf-accent)" }}>
                      <div className="font-bold text-[var(--cf-text)]">Language &amp; Bilingual Medium</div>
                      <p className="mt-0.5 text-[var(--cf-text-muted)]">{activeSub.vernacular_medium}</p>
                    </div>
                    <div className="border-l-2 pl-3" style={{ borderColor: "var(--cf-gold)" }}>
                      <div className="font-bold text-[var(--cf-text)]">Platform Capabilities</div>
                      <p className="mt-0.5 text-[var(--cf-text-muted)]">{activeSub.highlight}</p>
                    </div>
                  </div>
                </div>
              ) : (
                <p className="text-xs text-[var(--cf-text-muted)]">Loading subnation profiles…</p>
              )}

              <div className="flex flex-wrap gap-2 border-t border-[var(--cf-border)] pt-3 text-xs">
                <Link to="/student" className="cf-btn text-xs">
                  NI + ROI Subject Explorer →
                </Link>
                <Link to="/educator" className="cf-btn cf-btn-quiet text-xs">
                  Cross-Border Subject Parity
                </Link>
                <Link to="/structured-lab" className="cf-btn cf-btn-quiet text-xs">
                  Structured Schema Lab
                </Link>
                <Link to="/ipad-exams" className="cf-btn cf-btn-quiet text-xs">
                  Blank SEC Exam Booklets
                </Link>
              </div>
            </div>
          </div>

          {/* De-boxed Equivalency Table */}
          <div className="space-y-2.5">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h3 className="cf-display text-lg font-bold text-[var(--cf-text)]">
                Cross-Jurisdiction Grading &amp; Tariff Equivalency (CAO · UCAS · SCQF · EQF)
              </h3>
              <span className="font-mono text-xs text-[var(--cf-text-muted)]">
                74 mapped qualification pairs
              </span>
            </div>
            <div className="overflow-x-auto rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)]">
              <table className="w-full min-w-[680px] text-left text-xs">
                <thead className="border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text)]">
                  <tr>
                    <th className="px-3.5 py-2.5 font-semibold">Achievement Band</th>
                    <th className="px-3.5 py-2.5 font-semibold">ROI Leaving Cert</th>
                    <th className="px-3.5 py-2.5 font-semibold">NI CCEA / England A-Level</th>
                    <th className="px-3.5 py-2.5 font-semibold">Scotland SQA</th>
                    <th className="px-3.5 py-2.5 font-semibold">Wales WJEC / Crown Deps</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--cf-border)]/70">
                  {(eduQ.data?.equivalency_matrix ?? []).map((row) => (
                    <tr key={row.band} className="hover:bg-[var(--cf-surface-2)]/40">
                      <td className="px-3.5 py-2.5 font-semibold text-[var(--cf-text)]">
                        {row.band}
                      </td>
                      <td className="px-3.5 py-2.5 font-mono text-[11px] text-[var(--cf-accent)]">
                        {row.roi_lc}
                      </td>
                      <td className="px-3.5 py-2.5 text-[var(--cf-text-muted)]">
                        {row.ni_eng_alevel}
                      </td>
                      <td className="px-3.5 py-2.5 text-[var(--cf-text-muted)]">
                        {row.scotland_sqa}
                      </td>
                      <td className="px-3.5 py-2.5 text-[var(--cf-text-muted)]">
                        {row.wales_crown}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ),
    },
    {
      id: "provenance",
      label: "5-Tile Syllabus Provenance",
      badge: "PDF→Pydantic",
      summary:
        "Every generated learning outcome, study plan week, or rubric criterion traces back to an exact official syllabus page and SHA-256 digest.",
      render: () => (
        <div className="space-y-5">
          <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="cf-eyebrow">Zero-Hallucination Extraction Chain</span>
                <h2 className="cf-display text-xl font-bold text-[var(--cf-text)]">
                  How Official Exam-Board PDFs Become Verified Study Plans
                </h2>
              </div>
              <Link to="/provenance" className="cf-btn cf-btn-quiet text-xs">
                Full 5-Tile Studio ↗
              </Link>
            </div>

            <ol className="grid grid-cols-1 gap-3 sm:grid-cols-5">
              {[
                {
                  t: "Tile 1 · Source PDF",
                  d: `${(eduQ.data?.total_hydrated_pdfs ?? 5615).toLocaleString()} official NCCA, SEC, CCEA, DfE, OCR, SQA & WJEC PDFs with SHA-256 digests.`,
                },
                {
                  t: "Tile 2 · OCR & Markdown",
                  d: `Docling-Serve (:5001 /v1alpha/convert/file) + PyMuPDF4LLM + Gemma 4 Vision OCR (${(eduQ.data?.total_extracted_markdown_docs ?? 208).toLocaleString()} sidecars).`,
                },
                {
                  t: "Tile 3 · Pydantic v2 + HF",
                  d: `Zero-BAML ${eduQ.data?.pipeline_runtime?.models_count ?? 923} models & ${eduQ.data?.pipeline_runtime?.extractors_count ?? 570} typed extractors via local Metal Gemma 4 E4B (:8888).`,
                },
                {
                  t: "Tile 4 · 768-d LanceDB",
                  d: `CocoIndex 1.4 flows embed ${(eduQ.data?.total_indexed_chunks ?? 2494).toLocaleString()} chunks with google/embeddinggemma-2 + BM25 FTS.`,
                },
                {
                  t: "Tile 5 · DuckLake Edge",
                  d: "6 promoted Zone-A tables & zstd HTTP-206 Parquets hydrated into bilingual EN/GA A2UI surfaces.",
                },
              ].map((tile) => (
                <li
                  key={tile.t}
                  className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/60 p-3 text-xs"
                >
                  <div className="font-bold text-[var(--cf-accent)]">{tile.t}</div>
                  <p className="mt-1 leading-relaxed text-[var(--cf-text-muted)]">{tile.d}</p>
                </li>
              ))}
            </ol>

            {/* Live Per-Jurisdiction Extraction & Vector Coverage Matrix */}
            <div className="overflow-x-auto rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)]">
              <table className="w-full min-w-[620px] text-left text-xs">
                <thead className="border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text)]">
                  <tr>
                    <th className="px-3.5 py-2 font-semibold">Jurisdiction</th>
                    <th className="px-3.5 py-2 font-semibold text-right">Official PDFs</th>
                    <th className="px-3.5 py-2 font-semibold text-right">Markdown Sidecars</th>
                    <th className="px-3.5 py-2 font-semibold text-right">Pydantic v2 Specs</th>
                    <th className="px-3.5 py-2 font-semibold text-right">768-d Vectors</th>
                    <th className="px-3.5 py-2 font-semibold">Primary Extractor</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--cf-border)]/70">
                  {subnations.map((s) => {
                    const extractorLabel =
                      s.code === "IE"
                        ? "ExtractLC6Syllabus"
                        : s.code === "NIR"
                          ? "ExtractNorthernIrelandSubjectSpec"
                          : s.code === "ENG"
                            ? "ExtractEnglandSubjectSpec"
                            : s.code === "SCT"
                              ? "ExtractScotlandSubjectSpec"
                              : s.code === "WLS"
                                ? "ExtractWalesSubjectSpec"
                                : "Baseline Typed Schema";
                    return (
                      <tr key={s.code} className="hover:bg-[var(--cf-surface-2)]/40">
                        <td className="px-3.5 py-2 font-semibold text-[var(--cf-text)]">
                          <code className="mr-1.5 font-mono text-[10px] text-[var(--cf-accent)]">
                            {s.code}
                          </code>
                          {s.name}
                        </td>
                        <td className="px-3.5 py-2 text-right font-mono tabular-nums text-[var(--cf-text)]">
                          {s.hydrated_pdfs.toLocaleString()}
                        </td>
                        <td className="px-3.5 py-2 text-right font-mono tabular-nums text-[var(--cf-text-muted)]">
                          {(s.extracted_markdown_docs ?? 0).toLocaleString()}
                        </td>
                        <td className="px-3.5 py-2 text-right font-mono tabular-nums text-[var(--cf-accent)]">
                          {(s.structured_specs_count ?? 0).toLocaleString()}
                        </td>
                        <td className="px-3.5 py-2 text-right font-mono tabular-nums text-[var(--cf-gold)]">
                          {(s.indexed_chunks_count ?? 0).toLocaleString()}
                        </td>
                        <td className="px-3.5 py-2 font-mono text-[10.5px] text-[var(--cf-text-muted)]">
                          {extractorLabel}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          <Track1Sample />
        </div>
      ),
    },
    {
      id: "languages",
      label: "8 Celtic & Insular Languages",
      badge: "8",
      summary:
        "Ciancheiltis unites Gaeilge, Gàidhlig, Cymraeg, Gaelg, Kernewek, Scots/Ulster-Scots, Jèrriais/Guernésiais, and Brezhoneg with Seanchló handwriting transcription.",
      render: () => (
        <div className="space-y-5">
          <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="cf-eyebrow">sruth/ciancheiltis · Linguistic Continuum</span>
                <h2 className="cf-display text-xl font-bold text-[var(--cf-text)]">
                  8 Insular &amp; Celtic Vernaculars, Dialect TTS &amp; Toponym Cognates
                </h2>
              </div>
              <span className="cf-chip cf-chip-gold font-mono text-[11px]">
                1.5× Túatha Vernacular Bonus
              </span>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {vernaculars.map((v) => {
                const sel = activeVern?.code === v.code;
                return (
                  <button
                    key={v.code}
                    type="button"
                    onClick={() => setSelectedLang(v.code)}
                    style={
                      sel
                        ? { background: "var(--cf-accent)", color: "var(--cf-surface)" }
                        : undefined
                    }
                    className={`cursor-pointer rounded-full px-3 py-1 text-xs font-semibold transition ${
                      sel
                        ? ""
                        : "border border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)] hover:text-[var(--cf-text)]"
                    }`}
                  >
                    <code className="mr-1 font-mono text-[10px]">{v.code}</code>
                    {v.name}
                  </button>
                );
              })}
            </div>

            {activeVern ? (
              <div className="grid grid-cols-1 gap-4 border-t border-[var(--cf-border)] pt-4 text-xs md:grid-cols-3">
                <div className="space-y-1">
                  <div className="font-bold text-[var(--cf-text)]">{activeVern.name}</div>
                  <div className="text-[var(--cf-text-muted)]">
                    Branch: <strong>{activeVern.branch}</strong> · {activeVern.regions}
                  </div>
                  <div className="pt-1 flex flex-wrap gap-1">
                    {activeVern.tts_asr.map((m) => (
                      <span key={m} className="cf-chip font-mono text-[10px]">
                        {m}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="space-y-1">
                  <div className="font-bold text-[var(--cf-text)]">Ingested Corpus Pipelines</div>
                  <div className="flex flex-wrap gap-1 pt-0.5">
                    {activeVern.dlt_sources.map((src) => (
                      <span key={src} className="cf-chip font-mono text-[10px]">
                        {src}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="space-y-1">
                  <div className="font-bold text-[var(--cf-text)]">Place-Name Cognates</div>
                  <dl className="grid grid-cols-2 gap-x-3 gap-y-1 pt-0.5">
                    {Object.entries(activeVern.toponym_cognates).map(([k, val]) => (
                      <div key={k} className="flex justify-between gap-1 border-b border-[var(--cf-border)]/50 pb-0.5">
                        <dt className="capitalize text-[var(--cf-text-muted)]">{k}</dt>
                        <dd className="font-semibold text-[var(--cf-accent)]">{val}</dd>
                      </div>
                    ))}
                  </dl>
                </div>
              </div>
            ) : null}
          </div>

          {/* Dúchas Seanchló HTR Samples */}
          {(langQ.data?.htr_samples ?? []).length > 0 ? (
            <div className="space-y-2.5">
              <h3 className="cf-display text-lg font-bold text-[var(--cf-text)]">
                Dúchas Schools&apos; Collection (1937–39) — Seanchló Handwriting Transcription
              </h3>
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                {(langQ.data?.htr_samples ?? []).map((sample) => (
                  <article
                    key={sample.id}
                    className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-4 text-xs space-y-2"
                  >
                    <div className="flex items-center justify-between text-[11px] text-[var(--cf-text-muted)]">
                      <span className="font-semibold text-[var(--cf-text)]">
                        {sample.county} ({sample.dialect})
                      </span>
                      <span className="cf-chip font-mono text-[10px]">{sample.atu_motif}</span>
                    </div>
                    <div className="rounded-lg bg-[var(--cf-surface-2)] p-2.5 font-serif text-sm text-[var(--cf-text)]">
                      {sample.diplomatic_seanchlo}
                    </div>
                    <p className="text-[var(--cf-text)]">
                      <strong>Caighdeán:</strong> {sample.caighdean}
                    </p>
                    <p className="text-[var(--cf-text-muted)]">
                      <strong>Gloss:</strong> &ldquo;{sample.english_gloss}&rdquo;
                    </p>
                  </article>
                ))}
              </div>
            </div>
          ) : null}
        </div>
      ),
    },
    {
      id: "atlas",
      label: "Túatha Historical & Syllabus Atlas",
      badge: "4 Eras",
      summary:
        "Maps the exact same British Isles coordinates across 4 historical/mythological Irish & Celtic eras and modern NCCA/CCEA/SQA/WJEC syllabus realms.",
      render: () => (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-4 text-xs">
            <div>
              <strong className="text-sm text-[var(--cf-text)]">
                Interactive MapLibre Dual-World Geospatial Canvas
              </strong>
              <p className="text-[var(--cf-text-muted)]">
                Browse the 4 historical eras below or open the full-bleed MapLibre GL vector map.
              </p>
            </div>
            <div className="flex gap-2">
              <Link to="/tuatha-atlas" className="cf-btn text-xs">
                Open Full MapLibre Atlas →
              </Link>
              <Link to="/mmo" className="cf-btn cf-btn-quiet text-xs">
                2.5D MMO Realms
              </Link>
            </div>
          </div>
          <AtlasSection />
        </div>
      ),
    },
    {
      id: "sql",
      label: "DuckLake Education SQL",
      badge: "Parquet",
      summary:
        "Query the promoted cianfhoghlaim_education_subnations.parquet Frozen DuckLake table directly from Cloudflare edge assets.",
      render: () => <FrozenDuckLakeWasmExplorer vertical="cianfhoghlaim" />,
    },
  ];

  return (
    <PillarWorkspaceShell
      pillar="cianfhoghlaim"
      pillarTagline="8 Jurisdictions · 8 Languages · Official PDF Provenance"
      title="British Isles Education, Curricula & Celtic Languages"
      audience="Students & Parents · Secondary Teachers · Celtic Linguists"
      lead={
        <>
          Compare school qualifications, CAO/UCAS/SCQF grading bands, official exam papers, and{" "}
          <strong>8 insular &amp; Celtic languages</strong> across Ireland, Northern Ireland,
          England, Scotland, Wales, Isle of Man, Jersey, and Guernsey.
        </>
      }
      metrics={[
        {
          label: "Subnations",
          value: eduQ.data?.subnation_count ?? 8,
          sub: "IE · NI · EN · SC · WL + 3",
        },
        {
          label: "Official PDFs",
          value: (eduQ.data?.total_hydrated_pdfs ?? 5615).toLocaleString(),
          sub: `${(eduQ.data?.total_extracted_markdown_docs ?? 208).toLocaleString()} Markdown sidecars`,
        },
        {
          label: "Gemma 4 Specs",
          value: (eduQ.data?.total_structured_specs ?? 87).toLocaleString(),
          sub: `${eduQ.data?.pipeline_runtime?.extractors_count ?? 570} typed extractors`,
        },
        {
          label: "768-d Vectors",
          value: (eduQ.data?.total_indexed_chunks ?? 2494).toLocaleString(),
          sub: "EmbeddingGemma-2 LanceDB",
        },
        {
          label: "Parity Pairs",
          value:
            (eduQ.data?.ncce_equivalency_pairs ?? 48) +
            (eduQ.data?.ni_roi_equivalency_pairs ?? 26),
          sub: "48 NCCE + 26 NI↔ROI",
        },
      ]}
      tabs={tabs}
      activeTabId={activeTab}
      onSelectTab={handleSelectTab}
      architectureSteps={[
        {
          stage: "Unified DLT Corpus",
          detail: "Cache-first NCCA, SEC, CCEA, DfE, OCR, SQA & WJEC scrapers (5,615 PDFs).",
          repoPath: "dlt_sources/british_isles",
        },
        {
          stage: "Pydantic v2 + Gemma 4",
          detail: "Zero-BAML 923 models & 570 typed extractors running on local Metal E4B (:8888).",
          repoPath: "schemas_src",
        },
        {
          stage: "CocoIndex 1.4 & Ciancheiltis",
          detail: "Dedicated NI/ENG/IE flows (2,494 768-d vectors) + 8 Celtic vernaculars & Túatha atlas.",
          repoPath: "cocoindex_flows/british_isles",
        },
        {
          stage: "Frozen DuckLake Edge",
          detail: "6 promoted Zone-A tables & zstd HTTP-206 Parquets synced to arm1-oci & Workers.",
          repoPath: "packages/dlt-common",
        },
      ]}
    />
  );
}

export default CianfhoghlaimPillarPage;
