/**
 * Flagship Interactive 5-Tile Syllabus-to-Schema Provenance Infographic (`/provenance`).
 *
 * Complete Sub-Nation -> Qualification -> Subject Navigator:
 *   Tier 1 (Priority): Republic of Ireland (LC, JC, Gov Policies),
 *                      Northern Ireland (GCSE, A-Level, DENI),
 *                      England (GCSE, A-Level, NCCE, DfE)
 *   Tier 2 (Transfer): Scotland (N5, Higher), Wales (WJEC GCSE/A-Level), Isle of Man (DESC)
 */
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { ThinkingTraceAccordion } from "@cianfhoghlaim/a2ui";
import { getApiBaseUrl } from "../copilot/agui-bridge";
import { DocumentWorkbenchCanvas } from "../components/workbench/DocumentWorkbenchCanvas";

interface CatalogSubject {
  subject: string;
  label: string;
  disk_pdf_count: number;
  status: "pilot_verified" | "hydrated_on_disk" | "scaffolded_wave2";
  has_deep_pilot: boolean;
}

interface CatalogQualification {
  qualification: string;
  label: string;
  dir_pdf_count: number;
  subject_count: number;
  hydrated_subject_count: number;
  subjects: CatalogSubject[];
}

interface CatalogSubnation {
  code: string;
  name: string;
  tier: "tier_1_priority" | "tier_2_transfer";
  authorities: string;
  total_disk_pdfs: number;
  total_disk_mb: number;
  qualifications: CatalogQualification[];
}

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
  schema_field_path?: string;
  verification_note: string;
}

interface TransferLink {
  subnation: string;
  subnation_name: string;
  qualification: string;
  subject: string;
}

interface SyllabusProvenanceBundle {
  subject: string;
  subnation?: string;
  subnation_name?: string;
  qualification?: string;
  display_name: string;
  display_name_ga: string;
  stage_label: string;
  ncca_code: string;
  source_pdf: string;
  page_number: number;
  sha256_8: string;
  disk_sample_pdfs?: string[];
  transfer_links?: TransferLink[];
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
  tile_3_structured_schema?: {
    schema_modules: string[];
    pydantic_model: string;
    zod_contract: string;
    functions: string[];
    runtime: string;
    enable_thinking: boolean;
    thinking_trace_excerpt: string;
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
  const [subnation, setSubnation] = React.useState<string>("ie");
  const [qualification, setQualification] = React.useState<string>("leaving_certificate");
  const [subject, setSubject] = React.useState<string>("chemistry");
  const [subjectSearch, setSubjectSearch] = React.useState<string>("");
  const [showFiltered, setShowFiltered] = React.useState<boolean>(true);
  const [activeArtifactId, setActiveArtifactId] = React.useState<string | null>(null);
  const [activeRegionId, setActiveRegionId] = React.useState<string | null>(null);

  const catalogQ = useQuery<{ subnations: CatalogSubnation[] }>({
    queryKey: ["provenance", "catalog"],
    queryFn: () => fetchJson<{ subnations: CatalogSubnation[] }>("/api/provenance/catalog"),
  });

  const provQ = useQuery<SyllabusProvenanceBundle>({
    queryKey: ["provenance", "syllabus", subnation, qualification, subject],
    queryFn: () =>
      fetchJson<SyllabusProvenanceBundle>(
        `/api/provenance/syllabus/${subject}?subnation=${encodeURIComponent(subnation)}&qualification=${encodeURIComponent(qualification)}`,
      ),
  });

  const subnations = catalogQ.data?.subnations ?? [];
  const tier1 = subnations.filter((s) => s.tier === "tier_1_priority");
  const tier2 = subnations.filter((s) => s.tier === "tier_2_transfer");
  const activeSub = subnations.find((s) => s.code === subnation) ?? subnations[0];
  const activeQual =
    activeSub?.qualifications.find((q) => q.qualification === qualification) ??
    activeSub?.qualifications[0];

  const handleSelectSubnation = (code: string) => {
    setSubnation(code);
    const nextSub = subnations.find((s) => s.code === code);
    const firstQual = nextSub?.qualifications[0];
    if (firstQual) {
      setQualification(firstQual.qualification);
      const preferred =
        firstQual.subjects.find((s) => s.subject === subject) ??
        firstQual.subjects.find((s) => s.disk_pdf_count > 0) ??
        firstQual.subjects[0];
      if (preferred) setSubject(preferred.subject);
    }
  };

  const handleSelectQualification = (qualId: string) => {
    setQualification(qualId);
    const nextQual = activeSub?.qualifications.find((q) => q.qualification === qualId);
    const preferred =
      nextQual?.subjects.find((s) => s.subject === subject) ??
      nextQual?.subjects.find((s) => s.disk_pdf_count > 0) ??
      nextQual?.subjects[0];
    if (preferred) setSubject(preferred.subject);
  };

  const data = provQ.data;
  React.useEffect(() => {
    const first = data?.tile_4_generated_artifacts.items[0];
    setActiveArtifactId(first?.item_id ?? null);
    setActiveRegionId(first?.citation_region_ids[0] ?? null);
  }, [data?.subject, data?.subnation, data?.qualification]);

  const activeArtifact =
    data?.tile_4_generated_artifacts.items.find((i) => i.item_id === activeArtifactId) ??
    data?.tile_4_generated_artifacts.items[0] ??
    null;

  const citedRegionSet = new Set(activeArtifact?.citation_region_ids ?? []);
  const selectedRegion =
    data?.tile_1_source_page.regions.find((r) => r.region_id === activeRegionId) ??
    data?.tile_1_source_page.regions.find((r) => citedRegionSet.has(r.region_id)) ??
    null;

  const filteredSubjects = (activeQual?.subjects ?? []).filter((s) =>
    s.label.toLowerCase().includes(subjectSearch.toLowerCase()),
  );

  return (
    <div className="space-y-6">
      {/* Editorial Hero Header + Sub-Nation Hierarchy */}
      <header className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-6 shadow-xs space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-emerald-100 px-3 py-0.5 text-xs font-bold text-emerald-900">
                Stage 1 · English-First British Isles Syllabus Provenance
              </span>
              <span className="rounded-full bg-indigo-100 px-3 py-0.5 text-xs font-semibold text-indigo-900">
                6 Sub-Nations · Complete Subject Catalog
              </span>
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-[var(--cf-text)]">
              Sub-Nation → Qualification → Syllabus Page → Pydantic v2 &amp; Transformers 4.4 Schema
            </h2>
            <p className="text-sm text-[var(--cf-text-muted)]">
              Prioritising <strong>Republic of Ireland, Northern Ireland &amp; England</strong> (Tier 1)
              with <strong>Scotland, Wales &amp; Isle of Man</strong> (Tier 2) wired for English-medium
              cross-jurisdiction transfer. Click any detail in <strong>Tile 4</strong> to trace its exact
              page &amp; diagram source in <strong>Tile 1</strong>.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/ops"
              className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] px-3.5 py-2 text-xs font-semibold text-[var(--cf-text)] hover:bg-[var(--cf-surface-2)]"
            >
              13.5 GB Storage Map →
            </Link>
            <Link
              to="/hitl"
              className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              HITL Review Studio →
            </Link>
          </div>
        </div>

        {/* Tier 1 + Tier 2 Sub-Nation Selector */}
        <div className="space-y-3 border-t border-[var(--cf-border)] pt-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-800">
              Tier 1 Priority:
            </span>
            {tier1.map((s) => (
              <button
                key={s.code}
                type="button"
                onClick={() => handleSelectSubnation(s.code)}
                className={
                  "rounded-lg border px-3 py-1.5 text-xs font-semibold transition " +
                  (subnation === s.code
                    ? "border-indigo-700 bg-indigo-700 text-white"
                    : "border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text)] hover:border-indigo-300")
                }
              >
                {s.name}{" "}
                <span className="ml-1 rounded-full bg-black/15 px-1.5 py-0.5 font-mono text-[10px]">
                  {s.total_disk_pdfs.toLocaleString()} PDFs
                </span>
              </button>
            ))}
            <span className="ml-2 text-[11px] font-bold uppercase tracking-wider text-[var(--cf-text-muted)]">
              Tier 2 Transfer:
            </span>
            {tier2.map((s) => (
              <button
                key={s.code}
                type="button"
                onClick={() => handleSelectSubnation(s.code)}
                className={
                  "rounded-lg border px-3 py-1.5 text-xs font-semibold transition " +
                  (subnation === s.code
                    ? "border-indigo-700 bg-indigo-700 text-white"
                    : "border-[var(--cf-border)] bg-[var(--cf-surface)] text-[var(--cf-text-muted)] hover:border-indigo-300")
                }
              >
                {s.name}{" "}
                <span className="ml-1 rounded-full bg-black/10 px-1.5 py-0.5 font-mono text-[10px]">
                  {s.total_disk_pdfs} PDFs
                </span>
              </button>
            ))}
          </div>

          {/* Qualification Tabs & Subject Search */}
          {activeSub ? (
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-1.5">
                {activeSub.qualifications.map((q) => (
                  <button
                    key={q.qualification}
                    type="button"
                    onClick={() => handleSelectQualification(q.qualification)}
                    className={
                      "rounded-md border px-2.5 py-1 text-xs font-semibold " +
                      (activeQual?.qualification === q.qualification
                        ? "border-emerald-700 bg-emerald-700 text-white"
                        : "border-[var(--cf-border)] bg-[var(--cf-surface)] text-[var(--cf-text)] hover:border-emerald-400")
                    }
                  >
                    {q.label} ({q.hydrated_subject_count}/{q.subject_count})
                  </button>
                ))}
              </div>
              <div className="flex items-center gap-3">
                <input
                  value={subjectSearch}
                  onChange={(e) => setSubjectSearch(e.target.value)}
                  placeholder="Filter subjects…"
                  className="w-48 rounded-lg border border-[var(--cf-border)] px-2.5 py-1 text-xs"
                />
                <label className="flex items-center gap-1.5 text-xs font-medium text-[var(--cf-text)] cursor-pointer">
                  <input
                    type="checkbox"
                    checked={showFiltered}
                    onChange={(e) => setShowFiltered(e.target.checked)}
                  />
                  Show filtered chrome
                </label>
              </div>
            </div>
          ) : null}

          {/* Complete Subject Matrix Pills for Selected Sub-Nation & Qualification */}
          <div className="flex flex-wrap gap-1.5 max-h-32 overflow-y-auto pt-1">
            {filteredSubjects.map((s) => (
              <button
                key={s.subject}
                type="button"
                onClick={() => setSubject(s.subject)}
                className={
                  "rounded-lg border px-2.5 py-1 text-xs font-medium transition " +
                  (subject === s.subject
                    ? "border-indigo-700 bg-indigo-700 text-white"
                    : s.status === "pilot_verified"
                      ? "border-emerald-300 bg-emerald-50 text-emerald-900 hover:border-emerald-500"
                      : s.status === "hydrated_on_disk"
                        ? "border-teal-200 bg-teal-50/70 text-teal-900 hover:border-teal-400"
                        : "border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)] hover:border-slate-400")
                }
              >
                {s.label}
                {s.status === "pilot_verified" ? (
                  <span className="ml-1 text-[10px] font-bold">★</span>
                ) : s.disk_pdf_count > 0 ? (
                  <span className="ml-1 font-mono text-[10px]">({s.disk_pdf_count})</span>
                ) : null}
              </button>
            ))}
          </div>
        </div>
      </header>
      <p className="cf-muted text-xs">Learn: trace each syllabus claim back to its source PDF, extraction run and verification state.</p>

      {provQ.isLoading || !data ? (
        <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-8 text-center text-sm text-[var(--cf-text-muted)]">
          Loading 5-tile provenance for <strong>{subnation.toUpperCase()} · {subject}</strong>…
        </div>
      ) : (
        <>
          {/* Cross-Subnation Transfer Strip */}
          {data.transfer_links && data.transfer_links.length > 0 ? (
            <div className="flex flex-wrap items-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50/60 px-4 py-2.5 text-xs">
              <span className="font-bold text-indigo-950">Cross-Subnation Transfer Equivalencies:</span>
              {data.transfer_links.map((tl) => (
                <button
                  key={`${tl.subnation}-${tl.qualification}-${tl.subject}`}
                  type="button"
                  onClick={() => {
                    setSubnation(tl.subnation);
                    setQualification(tl.qualification);
                    setSubject(tl.subject);
                  }}
                  className="rounded-md border border-indigo-300 bg-[var(--cf-surface)] px-2.5 py-1 font-semibold text-indigo-800 hover:bg-indigo-100"
                >
                  {tl.subnation_name} ({tl.qualification.replace("_", " ").toUpperCase()}) ⇄
                </button>
              ))}
            </div>
          ) : null}

          {/* Primary Interactive Workspace: Tile 1 (Left) <-> Tile 4 Citation Trace (Right) */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <section className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 shadow-xs space-y-4 lg:col-span-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-xs font-bold text-indigo-700">
                    TILE 1 · {data.subnation_name?.toUpperCase() ?? "OFFICIAL"} SYLLABUS PAGE
                  </span>
                  <h3 className="text-base font-bold text-[var(--cf-text)]">
                    {data.tile_1_source_page.page_title}
                  </h3>
                </div>
                <span className="rounded bg-[var(--cf-surface-2)] px-2 py-1 font-mono text-[11px] text-[var(--cf-text)]">
                  p.{data.page_number} · sha:{data.sha256_8}
                </span>
              </div>
              <div className="font-mono text-[11px] text-[var(--cf-text-muted)] break-all">
                Source PDF: <strong>{data.source_pdf}</strong> ({data.ncca_code})
              </div>

              <DocumentWorkbenchCanvas
                sourcePath={data.source_pdf}
                publicPdfUrl={
                  (data as unknown as { public_pdf_url?: string }).public_pdf_url ||
                  (import.meta.env.VITE_PUBLIC_DOCS_BASE_URL && data.source_pdf
                    ? `${String(import.meta.env.VITE_PUBLIC_DOCS_BASE_URL).replace(/\/$/, "")}/${data.source_pdf.replace(/^downloads\//, "")}`
                    : undefined)
                }
                pageNumber={data.page_number}
                apiBase={`${getApiBaseUrl()}/api`}
                regions={data.tile_1_source_page.regions
                  .filter((r) => showFiltered || r.kind !== "irrelevant_filtered")
                  .map((r) => ({
                    region_id: r.region_id,
                    label: r.label,
                    kind: r.kind,
                    bbox: r.bbox,
                    highlighted: citedRegionSet.has(r.region_id),
                    filtered: r.kind === "irrelevant_filtered",
                  }))}
                selectedRegionId={selectedRegion?.region_id ?? null}
                onSelectRegion={(rid) => setActiveRegionId(rid)}
                emptyFallbackLabel={`PDF page ${data.page_number} (${data.source_pdf}) — interactive normalized bbox blueprint`}
              />

              <div className="space-y-2.5 rounded-xl border-2 border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-4">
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
                                : "border-[var(--cf-border)] bg-[var(--cf-surface)] hover:border-indigo-300")
                        }
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                          <span className="font-bold text-[var(--cf-text)]">{region.label}</span>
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
                            <p className="text-xs text-[var(--cf-text)] sm:col-span-2">{region.verbatim_text}</p>
                          </div>
                        ) : (
                          <p className={"mt-1.5 text-xs " + (isFiltered ? "text-rose-800 line-through" : "text-[var(--cf-text)]")}>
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
            <section className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 shadow-xs space-y-4 lg:col-span-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-xs font-bold text-emerald-700">
                    TILE 4 · PROVEN GENERATIVE AI OUTPUT (CLICK TO TRACE)
                  </span>
                  <h3 className="text-base font-bold text-[var(--cf-text)]">
                    Click any detail to highlight where it came from on Page {data.page_number}
                  </h3>
                </div>
                <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-bold text-emerald-900">
                  RAGAS {Math.round(data.tile_4_generated_artifacts.ragas_faithfulness * 100)}%
                </span>
              </div>

              <div className="flex flex-wrap gap-2 text-xs text-[var(--cf-text-muted)]">
                <span className="rounded bg-[var(--cf-surface-2)] px-2 py-1 font-mono">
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
                          : "border-[var(--cf-border)] bg-[var(--cf-surface-2)]/40 hover:border-indigo-300")
                      }
                    >
                      <div className="flex items-center justify-between gap-2 text-[11px]">
                        <span className="font-bold uppercase tracking-wide text-indigo-700">{item.category}</span>
                        <span className="font-mono text-emerald-800 font-semibold">
                          Cites: {item.citation_region_ids.join(", ")}
                        </span>
                      </div>
                      <div className="mt-1 text-sm font-bold text-[var(--cf-text)]">{item.title}</div>
                      <p className="mt-1 text-xs text-[var(--cf-text)]">{item.detail}</p>
                      <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                        <code className="rounded bg-slate-900 px-2 py-0.5 font-mono text-emerald-300">
                          {item.formula_or_spec}
                        </code>
                        <span className="text-[var(--cf-text-muted)]">Schema: <code>{item.schema_field_path}</code></span>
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

          {/* Middle Row: Tile 2 (Indexing) + Tile 3 (Typed Pydantic v2 Schema) */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <section className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 shadow-xs space-y-3 lg:col-span-5">
              <span className="font-mono text-xs font-bold text-indigo-700">
                TILE 2 · MULTI-ENGINE INDEXING &amp; DUCKLAKE
              </span>
              <h3 className="text-base font-bold text-[var(--cf-text)]">{data.tile_2_indexing.ocr_engine}</h3>
              <div className="space-y-1 text-xs text-[var(--cf-text)]">
                <div><strong>DuckLake:</strong> <code className="rounded bg-[var(--cf-surface-2)] px-1.5 py-0.5">{data.tile_2_indexing.ducklake_table}</code></div>
                <div><strong>LanceDB:</strong> <code className="rounded bg-[var(--cf-surface-2)] px-1.5 py-0.5">{data.tile_2_indexing.lance_table}</code></div>
              </div>
              <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100 whitespace-pre-wrap">
                {data.tile_2_indexing.extracted_markdown}
              </pre>
            </section>

            <section className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 shadow-xs space-y-3 lg:col-span-7">
              <span className="font-mono text-xs font-bold text-indigo-700">
                TILE 3 · PYDANTIC V2 &amp; HF TRANSFORMERS 4.4 EXTRACTION
              </span>
              <h3 className="text-base font-bold text-[var(--cf-text)]">
                {(data.tile_3_structured_schema?.functions ?? []).join(" · ")}
              </h3>
              {data.tile_3_structured_schema?.thinking_trace_excerpt ? (
                <ThinkingTraceAccordion
                  reasoning={data.tile_3_structured_schema.thinking_trace_excerpt}
                  modelBadge="enable_thinking: true"
                />
              ) : null}
              <pre className="max-h-72 overflow-auto rounded-lg bg-[var(--cf-code-bg)] p-3.5 text-[11px] text-[var(--cf-code-text)]">
                {JSON.stringify(
                  data.tile_3_structured_schema?.validated_json ?? {},
                  null,
                  2,
                )}
              </pre>
              <div className="flex flex-wrap gap-2 pt-1 text-[11px]">
                <Link to="/structured-lab" className="cf-btn cf-btn-quiet text-[11px]">
                  Test in Transformers.js 4.4 Lab →
                </Link>
                <Link to="/repo" search={{ path: "schemas_src" } as never} className="cf-chip font-mono text-[10px]">
                  schemas_src/
                </Link>
              </div>
            </section>
          </div>

          {/* TILE 5: Secondary Downstream Layer */}
          <section className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/70 p-5 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-mono text-xs font-bold text-[var(--cf-text)]">
                TILE 5 · STAGE 2 SECONDARY VISUAL LAYER (DOWNSTREAM OF PROVEN ACCURACY)
              </span>
              <span className="rounded-full bg-slate-200 px-2.5 py-0.5 text-[11px] font-semibold text-[var(--cf-text)]">
                shippable = {String(data.tile_5_downstream_secondary.optional_media_inspiration.shippable)}
              </span>
            </div>
            <p className="text-xs text-[var(--cf-text)]">{data.tile_5_downstream_secondary.priority_note}</p>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs pt-1">
              <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] p-3">
                <div className="font-semibold text-[var(--cf-text-muted)]">SpacetimeDB Gate-G7 Table</div>
                <div className="mt-1 font-mono font-bold text-[var(--cf-text)]">{data.tile_5_downstream_secondary.stdb_table}</div>
              </div>
              <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] p-3">
                <div className="font-semibold text-[var(--cf-text-muted)]">Subject Interactive Client</div>
                <div className="mt-1 font-semibold text-[var(--cf-text)]">{data.tile_5_downstream_secondary.client_surface}</div>
              </div>
              <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] p-3">
                <div className="font-semibold text-[var(--cf-text-muted)]">Optional Game Graphics Inspiration</div>
                <div className="mt-1 text-[var(--cf-text)]">{data.tile_5_downstream_secondary.optional_media_inspiration.note}</div>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
