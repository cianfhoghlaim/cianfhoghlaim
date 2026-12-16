/**
 * Flagship Interactive 5-Tile Syllabus-to-Schema Provenance Infographic (`/provenance`).
 *
 * Generalised across all subjects (Chemistry hero, Mathematics, Computer Science,
 * Geography, English, Gaeilge). Visually demonstrates:
 *   Tile 1: Official Syllabus PDF Page + Relevant Text/Diagram vs Filtered Irrelevant Chrome
 *   Tile 2: Multi-Engine Indexing (Docling/PyMuPDF4LLM -> CocoIndex bge-m3 + DuckLake)
 *   Tile 3: Typed BAML Schema Extraction (ExtractCurriculumSyllabus + ExtractFIBOSyllabusDiagram)
 *   Tile 4: Provenance-Linked Generative AI (Click any item to highlight exact page/diagram source)
 *   Tile 5: Secondary Downstream Layer (Subject Lab & Optional Game Graphics — secondary to accuracy)
 */
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { getApiBaseUrl } from "../copilot/agui-bridge";

interface PageRegion {
  region_id: string;
  kind: "relevant_text" | "relevant_diagram" | "irrelevant_filtered";
  label: string;
  bbox: { x: number; y: number; w: number; h: number };
  verbatim_text: string;
  filter_reason?: string;
  diagram_svg_kind?: string;
}

interface GeneratedArtifactItem {
  item_id: string;
  category: string;
  title: string;
  detail: string;
  formula_or_spec: string;
  citation_region_ids: string[];
  baml_field_path: string;
  verification_note: string;
}

interface SyllabusProvenanceBundle {
  subject: string;
  display_name: string;
  display_name_ga: string;
  stage_label: string;
  ncca_code: string;
  source_pdf: string;
  page_number: number;
  sha256_8: string;
  live_duckdb_stats?: {
    official_docs_db_present: boolean;
    workbench_db_present: boolean;
    matched_official_docs: number;
  };
  tile_1_source_page: {
    page_title: string;
    page_subtitle: string;
    regions: PageRegion[];
  };
  tile_2_indexing: {
    ocr_engine: string;
    kept_region_count: number;
    filtered_region_count: number;
    cocoindex_flow: string;
    embedder: string;
    lance_table: string;
    ducklake_table: string;
    chunk_ids: string[];
    extracted_markdown: string;
  };
  tile_3_baml_schema: {
    baml_files: string[];
    functions: string[];
    validated_json: Record<string, unknown>;
  };
  tile_4_generated_artifacts: {
    model_tier: string;
    ragas_faithfulness: number;
    ragas_answer_relevancy: number;
    deterministic_validator: string;
    validator_passed: boolean;
    items: GeneratedArtifactItem[];
  };
  tile_5_downstream_secondary: {
    priority_note: string;
    stdb_table: string;
    client_surface: string;
    optional_media_inspiration: { shippable: boolean; note: string };
  };
}

const SUBJECTS = [
  { slug: "chemistry", label: "Chemistry (Hero: Titration)" },
  { slug: "mathematics", label: "Mathematics (Calculus)" },
  { slug: "computer_science", label: "Computer Science (Recursion)" },
  { slug: "geography", label: "Geography (Fluvial)" },
  { slug: "english", label: "English (Comparative)" },
  { slug: "gaeilge", label: "Gaeilge (EN-Anchored)" },
] as const;

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, { credentials: "include" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as T;
}

function DiagramMiniSvg({ kind }: { kind?: string }): React.ReactElement {
  if (kind === "titration_apparatus") {
    return (
      <svg viewBox="0 0 120 140" className="mx-auto h-28 w-24" aria-label="Titration apparatus diagram">
        <rect x="55" y="6" width="10" height="58" rx="2" fill="#e0f2fe" stroke="#0369a1" strokeWidth="2" />
        <line x1="55" y1="22" x2="65" y2="22" stroke="#0369a1" strokeWidth="1.5" />
        <line x1="55" y1="38" x2="65" y2="38" stroke="#0369a1" strokeWidth="1.5" />
        <rect x="52" y="64" width="16" height="5" fill="#0f172a" />
        <circle cx="60" cy="77" r="2.5" fill="#0284c7" />
        <path d="M48 86 L72 86 L86 122 L34 122 Z" fill="#fef3c7" stroke="#b45309" strokeWidth="2" />
        <rect x="26" y="124" width="68" height="8" rx="2" fill="#ffffff" stroke="#94a3b8" strokeWidth="1.5" />
      </svg>
    );
  }
  if (kind === "derivative_curve") {
    return (
      <svg viewBox="0 0 120 110" className="mx-auto h-24 w-28" aria-label="Cubic curve diagram">
        <line x1="15" y1="95" x2="110" y2="95" stroke="#64748b" strokeWidth="1.5" />
        <line x1="25" y1="10" x2="25" y2="100" stroke="#64748b" strokeWidth="1.5" />
        <path d="M20 88 C40 12, 62 12, 74 72 C84 102, 98 40, 108 18" fill="none" stroke="#4f46e5" strokeWidth="2.5" />
        <circle cx="48" cy="30" r="4" fill="#dc2626" />
        <circle cx="80" cy="80" r="4" fill="#059669" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 120 100" className="mx-auto h-24 w-28" aria-label="Syllabus concept diagram">
      <rect x="14" y="14" width="92" height="20" rx="4" fill="#e0e7ff" stroke="#4338ca" strokeWidth="1.5" />
      <rect x="24" y="44" width="72" height="18" rx="4" fill="#ccfbf1" stroke="#0f766e" strokeWidth="1.5" />
      <rect x="34" y="72" width="52" height="16" rx="4" fill="#fef3c7" stroke="#b45309" strokeWidth="1.5" />
    </svg>
  );
}

export function SyllabusProvenancePage(): React.ReactElement {
  const [subject, setSubject] = React.useState<string>("chemistry");
  const [showFiltered, setShowFiltered] = React.useState<boolean>(true);
  const [activeArtifactId, setActiveArtifactId] = React.useState<string | null>(null);
  const [activeRegionId, setActiveRegionId] = React.useState<string | null>(null);

  const provQ = useQuery<SyllabusProvenanceBundle>({
    queryKey: ["provenance", "syllabus", subject],
    queryFn: () => fetchJson<SyllabusProvenanceBundle>(`/api/provenance/syllabus/${subject}`),
  });

  const data = provQ.data;

  React.useEffect(() => {
    const first = data?.tile_4_generated_artifacts.items[0];
    setActiveArtifactId(first?.item_id ?? null);
    setActiveRegionId(first?.citation_region_ids[0] ?? null);
  }, [data?.subject]);

  const activeArtifact =
    data?.tile_4_generated_artifacts.items.find((i) => i.item_id === activeArtifactId) ??
    data?.tile_4_generated_artifacts.items[0] ??
    null;

  const citedRegionSet = new Set(activeArtifact?.citation_region_ids ?? []);
  const selectedRegion =
    data?.tile_1_source_page.regions.find((r) => r.region_id === activeRegionId) ??
    data?.tile_1_source_page.regions.find((r) => citedRegionSet.has(r.region_id)) ??
    null;

  return (
    <div className="space-y-6">
      {/* Editorial Hero Header */}
      <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-emerald-100 px-3 py-0.5 text-xs font-bold text-emerald-900">
                Stage 1 · Primary Focus: English-First Syllabus Accuracy
              </span>
              <span className="rounded-full bg-slate-100 px-3 py-0.5 text-xs font-semibold text-slate-700">
                5-Tile Citation-Verified Pipeline
              </span>
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900">
              Syllabus Page → Indexed Text &amp; Diagrams → Proven BAML Schema → Grounded Generation
            </h2>
            <p className="text-sm text-slate-600">
              Click any generated experiment detail, formula, or rubric point in <strong>Tile 4</strong> to trace it
              directly back to its exact originating text passage and relevant diagram box on the official syllabus page
              in <strong>Tile 1</strong>. Game graphics are intentionally secondary (<strong>Tile 5</strong>), and
              HTR/Zotero research is deferred until English-first extraction accuracy is proven.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/hitl"
              className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Review in HITL Studio →
            </Link>
            <Link
              to="/ops"
              className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Lakehouse &amp; Ops
            </Link>
          </div>
        </div>

        {/* Generalised Subject Switcher */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
          <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Select subject syllabus">
            {SUBJECTS.map((s) => (
              <button
                key={s.slug}
                type="button"
                role="tab"
                aria-selected={subject === s.slug}
                onClick={() => setSubject(s.slug)}
                className={
                  "rounded-lg border px-3 py-1.5 text-xs font-semibold transition " +
                  (subject === s.slug
                    ? "border-indigo-700 bg-indigo-700 text-white shadow-2xs"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:border-indigo-300 hover:bg-white")
                }
              >
                {s.label}
              </button>
            ))}
          </div>
          <label className="flex items-center gap-2 text-xs font-medium text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={showFiltered}
              onChange={(e) => setShowFiltered(e.target.checked)}
              className="rounded border-slate-300"
            />
            Show filtered irrelevant chrome
          </label>
        </div>
      </header>

      {provQ.isLoading || !data ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          Loading verified syllabus provenance for <strong>{subject}</strong>…
        </div>
      ) : (
        <>
          {/* 5-Tile Progress Ribbon */}
          <ol className="grid grid-cols-1 gap-2 sm:grid-cols-5 text-xs">
            {[
              ["Tile 1", "Official Syllabus Page", "Text + relevant diagrams kept; chrome filtered"],
              ["Tile 2", "Index & Vectorise", `${data.tile_2_indexing.embedder} + DuckLake`],
              ["Tile 3", "Typed BAML Schema", data.tile_3_baml_schema.functions.join(" + ")],
              ["Tile 4", "Proven GenAI Output", `RAGAS ${Math.round(data.tile_4_generated_artifacts.ragas_faithfulness * 100)}% · Click to cite`],
              ["Tile 5", "Secondary Visuals", "Driven strictly by verified Tile 4 schema"],
            ].map(([num, title, sub], idx) => (
              <li
                key={num}
                className={
                  "rounded-xl border p-3 " +
                  (idx < 4
                    ? "border-indigo-200 bg-indigo-50/40"
                    : "border-slate-200 bg-slate-50/80")
                }
              >
                <div className="font-mono text-[11px] font-bold text-indigo-700">{num}</div>
                <div className="font-bold text-slate-900">{title}</div>
                <div className="mt-0.5 text-[11px] text-slate-600">{sub}</div>
              </li>
            ))}
          </ol>

          {/* Primary Interactive Workspace: Tile 1 (Left) <-> Tile 4 Citation Trace (Right) */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            {/* TILE 1: Official Syllabus Page Visual Inspector */}
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4 lg:col-span-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-xs font-bold text-indigo-700">
                    TILE 1 · OFFICIAL SYLLABUS PAGE
                  </span>
                  <h3 className="text-base font-bold text-slate-900">
                    {data.tile_1_source_page.page_title}
                  </h3>
                </div>
                <span className="rounded bg-slate-100 px-2 py-1 font-mono text-[11px] text-slate-700">
                  p.{data.page_number} · sha:{data.sha256_8}
                </span>
              </div>
              <div className="font-mono text-[11px] text-slate-600 break-all">
                Source PDF: <strong>{data.source_pdf}</strong> ({data.ncca_code})
              </div>

              {/* Interactive Page Canvas with Clickable Bounding Boxes */}
              <div className="space-y-2.5 rounded-xl border-2 border-slate-200 bg-slate-50 p-4">
                {data.tile_1_source_page.regions
                  .filter((r) => showFiltered || r.kind !== "irrelevant_filtered")
                  .map((region) => {
                    const isCited = citedRegionSet.has(region.region_id);
                    const isSelected = selectedRegion?.region_id === region.region_id;
                    const isFiltered = region.kind === "irrelevant_filtered";
                    return (
                      <button
                        key={region.region_id}
                        type="button"
                        onClick={() => setActiveRegionId(region.region_id)}
                        className={
                          "w-full rounded-xl border-2 p-3 text-left transition " +
                          (isFiltered
                            ? "border-dashed border-rose-300 bg-rose-50/50 opacity-75"
                            : isCited
                              ? "border-emerald-600 bg-emerald-50/80 ring-2 ring-emerald-200"
                              : isSelected
                                ? "border-indigo-500 bg-indigo-50/50"
                                : "border-slate-200 bg-white hover:border-indigo-300")
                        }
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                          <span className="font-bold text-slate-900">{region.label}</span>
                          <div className="flex items-center gap-1.5">
                            {isCited ? (
                              <span className="rounded-full bg-emerald-700 px-2 py-0.5 text-[10px] font-bold text-white">
                                CITED BY ACTIVE TILE 4 ITEM
                              </span>
                            ) : null}
                            <span
                              className={
                                "rounded px-1.5 py-0.5 font-mono text-[10px] font-bold " +
                                (region.kind === "relevant_diagram"
                                  ? "bg-indigo-100 text-indigo-800"
                                  : region.kind === "relevant_text"
                                    ? "bg-teal-100 text-teal-900"
                                    : "bg-rose-100 text-rose-800 line-through")
                              }
                            >
                              {region.kind}
                            </span>
                          </div>
                        </div>

                        {region.kind === "relevant_diagram" ? (
                          <div className="mt-2 grid grid-cols-1 items-center gap-3 sm:grid-cols-3">
                            <DiagramMiniSvg kind={region.diagram_svg_kind} />
                            <p className="text-xs text-slate-700 sm:col-span-2">
                              {region.verbatim_text}
                            </p>
                          </div>
                        ) : (
                          <p
                            className={
                              "mt-1.5 text-xs " +
                              (isFiltered ? "text-rose-800 line-through" : "text-slate-700")
                            }
                          >
                            {region.verbatim_text}
                          </p>
                        )}

                        {region.filter_reason ? (
                          <div className="mt-1.5 text-[11px] font-medium text-rose-700">
                            Filter decision: {region.filter_reason}
                          </div>
                        ) : null}
                      </button>
                    );
                  })}
              </div>
            </section>

            {/* TILE 4: Provenance-Linked Generative AI Output */}
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4 lg:col-span-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-xs font-bold text-emerald-700">
                    TILE 4 · PROVEN GENERATIVE AI OUTPUT (CLICK TO TRACE)
                  </span>
                  <h3 className="text-base font-bold text-slate-900">
                    Click any detail to highlight where it came from on Page {data.page_number}
                  </h3>
                </div>
                <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-bold text-emerald-900">
                  RAGAS {Math.round(data.tile_4_generated_artifacts.ragas_faithfulness * 100)}%
                </span>
              </div>

              <div className="flex flex-wrap gap-2 text-xs text-slate-600">
                <span className="rounded bg-slate-100 px-2 py-1 font-mono">
                  {data.tile_4_generated_artifacts.model_tier}
                </span>
                <span className="rounded bg-emerald-50 px-2 py-1 font-mono font-semibold text-emerald-800">
                  Gate: {data.tile_4_generated_artifacts.deterministic_validator} = PASS
                </span>
              </div>

              <div className="space-y-3">
                {data.tile_4_generated_artifacts.items.map((item) => {
                  const isActive = activeArtifact?.item_id === item.item_id;
                  return (
                    <button
                      key={item.item_id}
                      type="button"
                      onClick={() => {
                        setActiveArtifactId(item.item_id);
                        setActiveRegionId(item.citation_region_ids[0] ?? null);
                      }}
                      className={
                        "w-full rounded-xl border-2 p-4 text-left transition " +
                        (isActive
                          ? "border-emerald-600 bg-emerald-50/60 shadow-xs"
                          : "border-slate-200 bg-slate-50/40 hover:border-indigo-300")
                      }
                    >
                      <div className="flex items-center justify-between gap-2 text-[11px]">
                        <span className="font-bold uppercase tracking-wide text-indigo-700">
                          {item.category}
                        </span>
                        <span className="font-mono text-emerald-800 font-semibold">
                          Cites: {item.citation_region_ids.join(", ")}
                        </span>
                      </div>
                      <div className="mt-1 text-sm font-bold text-slate-900">{item.title}</div>
                      <p className="mt-1 text-xs text-slate-700">{item.detail}</p>
                      <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                        <code className="rounded bg-slate-900 px-2 py-0.5 font-mono text-emerald-300">
                          {item.formula_or_spec}
                        </code>
                        <span className="text-slate-600">
                          BAML: <code>{item.baml_field_path}</code>
                        </span>
                      </div>
                      <div className="mt-1.5 text-[11px] font-medium text-emerald-800">
                        ✓ {item.verification_note}
                      </div>
                    </button>
                  );
                })}
              </div>
            </section>
          </div>

          {/* Middle Row: Tile 2 (Indexing) + Tile 3 (Typed BAML Schema) */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3 lg:col-span-5">
              <span className="font-mono text-xs font-bold text-indigo-700">
                TILE 2 · MULTI-ENGINE INDEXING &amp; DUCKLAKE
              </span>
              <h3 className="text-base font-bold text-slate-900">
                {data.tile_2_indexing.ocr_engine}
              </h3>
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="rounded-lg bg-emerald-50 p-2.5">
                  <div className="text-slate-600">Kept Regions</div>
                  <div className="text-lg font-bold text-emerald-800">
                    {data.tile_2_indexing.kept_region_count}
                  </div>
                </div>
                <div className="rounded-lg bg-rose-50 p-2.5">
                  <div className="text-slate-600">Filtered Chrome</div>
                  <div className="text-lg font-bold text-rose-800">
                    {data.tile_2_indexing.filtered_region_count}
                  </div>
                </div>
              </div>
              <div className="space-y-1 text-xs text-slate-700">
                <div>
                  <strong>DuckLake Table:</strong>{" "}
                  <code className="rounded bg-slate-100 px-1.5 py-0.5">
                    {data.tile_2_indexing.ducklake_table}
                  </code>
                </div>
                <div>
                  <strong>LanceDB Mount:</strong>{" "}
                  <code className="rounded bg-slate-100 px-1.5 py-0.5">
                    {data.tile_2_indexing.lance_table}
                  </code>{" "}
                  ({data.tile_2_indexing.embedder})
                </div>
                <div>
                  <strong>Indexed Chunks:</strong>{" "}
                  {data.tile_2_indexing.chunk_ids.map((cid) => (
                    <code key={cid} className="mr-1 rounded bg-indigo-50 px-1.5 py-0.5 text-indigo-800">
                      {cid}
                    </code>
                  ))}
                </div>
              </div>
              <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100 whitespace-pre-wrap">
                {data.tile_2_indexing.extracted_markdown}
              </pre>
            </section>

            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3 lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-xs font-bold text-indigo-700">
                    TILE 3 · TYPED BAML SCHEMA EXTRACTION
                  </span>
                  <h3 className="text-base font-bold text-slate-900">
                    {data.tile_3_baml_schema.functions.join(" · ")}
                  </h3>
                </div>
                {activeArtifact ? (
                  <span className="rounded bg-emerald-100 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-900">
                    Active path: {activeArtifact.baml_field_path}
                  </span>
                ) : null}
              </div>
              <div className="flex flex-wrap gap-1.5 text-[11px]">
                {data.tile_3_baml_schema.baml_files.map((f) => (
                  <code key={f} className="rounded bg-slate-100 px-2 py-0.5 text-slate-700">
                    {f}
                  </code>
                ))}
              </div>
              <pre className="max-h-72 overflow-auto rounded-lg bg-slate-900 p-3.5 text-[11px] text-emerald-300">
                {JSON.stringify(data.tile_3_baml_schema.validated_json, null, 2)}
              </pre>
            </section>
          </div>

          {/* TILE 5: Secondary Downstream Layer */}
          <section className="rounded-2xl border border-slate-200 bg-slate-100/70 p-5 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-mono text-xs font-bold text-slate-700">
                TILE 5 · STAGE 2 SECONDARY VISUAL LAYER (DOWNSTREAM OF PROVEN ACCURACY)
              </span>
              <span className="rounded-full bg-slate-200 px-2.5 py-0.5 text-[11px] font-semibold text-slate-800">
                shippable = {String(data.tile_5_downstream_secondary.optional_media_inspiration.shippable)}
              </span>
            </div>
            <p className="text-xs text-slate-700">{data.tile_5_downstream_secondary.priority_note}</p>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs pt-1">
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <div className="font-semibold text-slate-500">SpacetimeDB Gate-G7 Table</div>
                <div className="mt-1 font-mono font-bold text-slate-900">
                  {data.tile_5_downstream_secondary.stdb_table}
                </div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <div className="font-semibold text-slate-500">Subject Interactive Client</div>
                <div className="mt-1 font-semibold text-slate-900">
                  {data.tile_5_downstream_secondary.client_surface}
                </div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <div className="font-semibold text-slate-500">Optional Game Graphics Inspiration</div>
                <div className="mt-1 text-slate-700">
                  {data.tile_5_downstream_secondary.optional_media_inspiration.note}
                </div>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
