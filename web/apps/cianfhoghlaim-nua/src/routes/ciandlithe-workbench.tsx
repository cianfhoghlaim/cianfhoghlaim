/**
 * Standalone 3-Pane Private Legal, Email-Chronology & Disability Case-Study Workbench (`/ciandlithe-workbench`).
 *
 * Strictly Zone B (`PRIVATE_VAULT`, localhost air-gapped only — all APIs return 403 in PUBLIC_READONLY_MODE):
 *   - Left Pane: Case Study Switcher (University of Galway Dean of Students & MGO, Personal Disability & DA/PIP,
 *     DkIT, QUB, UCL, sibling vault cases) + Modality & Sub-folder Filters + Search
 *   - Center Pane: Reconstructed Chronological Email Timeline (splitting multi-turn Outlook/Gmail PDFs) +
 *     Live Local PDF/Exhibit Renderer (`/api/render/page`)
 *   - Right Pane: Linked Gemini Deep Research Context + Local Gemma 4 (:8888) Analysis + HITL Timeline/Breach
 *     Tagger + 1-Click Schedule of Evidence Markdown/JSON Exporter
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { LineageStrip } from "../components/lineage";
import { getApiBaseUrl } from "../copilot/agui-bridge";

interface CaseSummary {
  case_id: string;
  title: string;
  jurisdiction: string;
  institution: string;
  summary: string;
  statutes: string[];
  artifact_count: number;
  email_turn_count: number;
  deep_research_link_count: number;
  disability_link_count: number;
  legacy_labels_imported: number;
}

interface CaseArtifact {
  artifact_id: string;
  sub_folder: string;
  file_name: string;
  source_path: string;
  modality: string;
  file_ext: string;
  file_size_bytes: number;
  page_count: number;
  case_references: string[];
  procedural_tags: string[];
  legacy_label: string;
}

interface EmailTurn {
  turn_id: string;
  artifact_id: string;
  sub_folder: string;
  source_path: string;
  source_file_name: string;
  source_format: string;
  turn_index: number;
  thread_subject_norm: string;
  raw_subject: string;
  sender: string;
  sender_domain: string;
  recipients: string[];
  sent_at_raw: string;
  sent_at_iso: string | null;
  body_excerpt: string;
  case_references: string[];
  procedural_tags: string[];
  is_institutional: boolean;
}

interface DeepResearchLink {
  link_id: string;
  research_title: string;
  research_file_name: string;
  research_path: string;
  source_origin: string;
  topic_folder: string;
  matched_keywords: string[];
  relevance_score: number;
}

interface CaseDetailResponse {
  ok: boolean;
  case: CaseSummary;
  sub_folders: string[];
  artifacts: CaseArtifact[];
  email_chronology: EmailTurn[];
  deep_research_links: DeepResearchLink[];
  annotations: Array<Record<string, unknown>>;
}

const BREACH_TAG_PRESETS = [
  "QA611 Procedural Breach",
  "Audi Alteram Partem / Natural Justice",
  "Third-Party Misinformation",
  "Equal Status Act Reasonable Accommodation",
  "Disability Context Ignored",
  "GDPR Art. 15 / FOI Delay",
  "Ombudsman / NIPSO Referral",
];

async function apiJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  const data = (await res.json()) as T & { error?: string; message?: string };
  if (!res.ok) throw new Error(data.message ?? data.error ?? `HTTP ${res.status}`);
  return data;
}

export function CiandlitheWorkbenchPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const [caseId, setCaseId] = React.useState<string>("uog_dean_of_students_and_mgo");
  const [modality, setModality] = React.useState<string>("all");
  const [subFolder, setSubFolder] = React.useState<string>("all");
  const [search, setSearch] = React.useState<string>("");
  const [centerTab, setCenterTab] = React.useState<"chronology" | "exhibit">("chronology");
  const [selectedArtifact, setSelectedArtifact] = React.useState<CaseArtifact | null>(null);
  const [renderPage, setRenderPage] = React.useState<number>(1);
  const [statusBanner, setStatusBanner] = React.useState<string>("");

  // HITL annotation form state
  const [verifiedDate, setVerifiedDate] = React.useState<string>("");
  const [actorRole, setActorRole] = React.useState<string>("Dean of Students / Institutional Officer");
  const [selectedBreaches, setSelectedBreaches] = React.useState<string[]>([]);
  const [disabilityLinked, setDisabilityLinked] = React.useState<boolean>(true);
  const [exhibitPriority, setExhibitPriority] = React.useState<string>("key_exhibit");
  const [analystNotes, setAnalystNotes] = React.useState<string>("");
  const [localAnalysis, setLocalAnalysis] = React.useState<Record<string, unknown> | null>(null);

  const casesQ = useQuery<{ ok: boolean; cases: CaseSummary[] }>({
    queryKey: ["ciandlithe-cases"],
    queryFn: () => apiJson<{ ok: boolean; cases: CaseSummary[] }>("/api/sruth/ciandlithe/cases"),
  });

  const detailQ = useQuery<CaseDetailResponse>({
    queryKey: ["ciandlithe-case-detail", caseId, modality, subFolder, search],
    queryFn: () => {
      const qs = new URLSearchParams({ case_id: caseId });
      if (modality !== "all") qs.set("modality", modality);
      if (subFolder !== "all") qs.set("sub_folder", subFolder);
      if (search.trim()) qs.set("search", search.trim());
      return apiJson<CaseDetailResponse>(`/api/sruth/ciandlithe/case-detail?${qs.toString()}`);
    },
  });

  React.useEffect(() => {
    setSubFolder("all");
    setSelectedArtifact(null);
    setLocalAnalysis(null);
  }, [caseId]);

  React.useEffect(() => {
    if (!selectedArtifact && detailQ.data?.artifacts?.length) {
      setSelectedArtifact(detailQ.data.artifacts[0] ?? null);
      setRenderPage(1);
    }
  }, [detailQ.data, selectedArtifact]);

  const annotateMut = useMutation({
    mutationFn: () =>
      apiJson<{ ok: boolean; annotation_id: string }>("/api/sruth/ciandlithe/annotate", {
        method: "POST",
        body: JSON.stringify({
          case_id: caseId,
          artifact_id: selectedArtifact?.artifact_id,
          verified_event_date: verifiedDate,
          actor_role: actorRole,
          breach_tags: selectedBreaches,
          disability_context_linked: disabilityLinked,
          exhibit_priority: exhibitPriority,
          analyst_notes: analystNotes,
        }),
      }),
    onSuccess: (res) => {
      setStatusBanner(`Saved HITL annotation ${res.annotation_id} to local dlithe_vault DuckDB.`);
      void queryClient.invalidateQueries({ queryKey: ["ciandlithe-case-detail", caseId] });
    },
    onError: (err) => setStatusBanner(`Annotation error: ${(err as Error).message}`),
  });

  const analyzeMut = useMutation({
    mutationFn: () =>
      apiJson<Record<string, unknown>>("/api/sruth/ciandlithe/analyze-local", {
        method: "POST",
        body: JSON.stringify({
          case_id: caseId,
          artifact_id: selectedArtifact?.artifact_id,
        }),
      }),
    onSuccess: (res) => {
      setLocalAnalysis(res);
      setStatusBanner(`Local zero-egress analysis complete via ${String(res.backend)}.`);
    },
    onError: (err) => setStatusBanner(`Local analysis error: ${(err as Error).message}`),
  });

  const exportMut = useMutation({
    mutationFn: () =>
      apiJson<{ ok: boolean; markdown_path: string; email_turns_exported: number }>(
        "/api/sruth/ciandlithe/export-schedule",
        {
          method: "POST",
          body: JSON.stringify({ case_id: caseId }),
        },
      ),
    onSuccess: (res) =>
      setStatusBanner(
        `Exported Schedule of Evidence (${res.email_turns_exported} email turns) -> ${res.markdown_path}`,
      ),
    onError: (err) => setStatusBanner(`Export error: ${(err as Error).message}`),
  });

  const toggleBreach = (tag: string) => {
    setSelectedBreaches((prev) =>
      prev.includes(tag) ? prev.filter((x) => x !== tag) : [...prev, tag],
    );
  };

  const renderUrl = selectedArtifact
    ? `${getApiBaseUrl()}/api/render/page?path=${encodeURIComponent(selectedArtifact.source_path)}&page=${renderPage}&dpi=140`
    : "";

  return (
    <div className="flex h-screen flex-col bg-slate-950 text-slate-100">
      {/* Top Bar */}
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 bg-slate-900 px-4 py-2.5">
        <div className="flex items-center gap-3">
          <Link
            to="/ciandlithe"
            className="rounded border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 hover:bg-slate-700"
          >
            ← BLIG v1 Hub
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-sm font-bold text-white">
                Ciandlithe Private Legal, Email-Chronology &amp; Disability Workbench
              </h1>
              <span className="rounded bg-rose-500/20 px-2 py-0.5 text-[10px] font-semibold text-rose-200 ring-1 ring-rose-500/40">
                ZONE B · AIR-GAPPED LOCAL VAULT · GEMMA 4 :8888 ONLY
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              {detailQ.data?.case.institution ?? "Loading local stedding/dlithe_vault cases…"}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => exportMut.mutate()}
            disabled={exportMut.isPending}
            className="rounded-md bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
          >
            {exportMut.isPending ? "Exporting…" : "Export Schedule of Evidence (.md)"}
          </button>
        </div>
      </header>

      <div className="px-4 pt-3">
        <LineageStrip routeId="ciandlithe-workbench" />
      </div>

      {statusBanner ? (
        <div className="border-b border-indigo-800 bg-indigo-950/80 px-4 py-1.5 text-xs text-indigo-200">
          {statusBanner}
        </div>
      ) : null}

      {/* Main 3-Pane Studio */}
      <div className="grid min-h-0 flex-1 grid-cols-12">
        {/* LEFT PANE: Case Switcher + Modality Filters + Exhibit List */}
        <aside className="col-span-3 flex flex-col border-r border-slate-800 bg-slate-900/60 overflow-hidden">
          <div className="border-b border-slate-800 p-3 space-y-2">
            <label className="block text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              Private Case Study ({casesQ.data?.cases.length ?? 0})
            </label>
            <select
              value={caseId}
              onChange={(e) => setCaseId(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-xs text-slate-100"
            >
              {(casesQ.data?.cases ?? []).map((c) => (
                <option key={c.case_id} value={c.case_id}>
                  {c.title} ({c.artifact_count} files · {c.email_turn_count} emails)
                </option>
              ))}
            </select>

            <div className="grid grid-cols-2 gap-1.5">
              <select
                value={modality}
                onChange={(e) => setModality(e.target.value)}
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-[11px] text-slate-200"
              >
                <option value="all">All Modalities</option>
                <option value="email_correspondence">Emails / Printed PDFs</option>
                <option value="pdf_office_document">Official PDFs / Docs</option>
                <option value="visual_av_exhibit">Photos / AV Exhibits</option>
              </select>
              <select
                value={subFolder}
                onChange={(e) => setSubFolder(e.target.value)}
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-[11px] text-slate-200"
              >
                <option value="all">All Subfolders</option>
                {(detailQ.data?.sub_folders ?? []).map((sf) => (
                  <option key={sf} value={sf}>
                    {sf.slice(0, 32)}
                  </option>
                ))}
              </select>
            </div>

            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter exhibits, OMB-..., INT:2025..."
              className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-100 placeholder:text-slate-500"
            />
          </div>

          <div className="flex-1 overflow-y-auto divide-y divide-slate-800/80">
            {(detailQ.data?.artifacts ?? []).map((art) => {
              const active = selectedArtifact?.artifact_id === art.artifact_id;
              return (
                <button
                  key={art.artifact_id}
                  type="button"
                  onClick={() => {
                    setSelectedArtifact(art);
                    setRenderPage(1);
                    setLocalAnalysis(null);
                  }}
                  className={
                    "w-full text-left px-3 py-2.5 transition " +
                    (active ? "bg-indigo-900/50 border-l-2 border-indigo-400" : "hover:bg-slate-800/60")
                  }
                >
                  <div className="flex items-center justify-between text-[10px] text-slate-400">
                    <span className="truncate max-w-[150px]">{art.sub_folder}</span>
                    <span>{art.page_count}p · {art.file_ext}</span>
                  </div>
                  <div className="mt-0.5 text-xs font-medium text-slate-100 truncate">
                    {art.file_name}
                  </div>
                  {art.case_references.length > 0 ? (
                    <div className="mt-1 flex flex-wrap gap-1">
                      {art.case_references.slice(0, 3).map((ref) => (
                        <span
                          key={ref}
                          className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] font-semibold text-amber-300"
                        >
                          {ref}
                        </span>
                      ))}
                    </div>
                  ) : null}
                </button>
              );
            })}
          </div>
        </aside>

        {/* CENTER PANE: Chronological Email Timeline & Local PDF Viewer */}
        <main className="col-span-6 flex flex-col border-r border-slate-800 overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900/40 px-4 py-2">
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setCenterTab("chronology")}
                className={
                  "rounded px-3 py-1 text-xs font-semibold " +
                  (centerTab === "chronology"
                    ? "bg-indigo-600 text-white"
                    : "bg-slate-800 text-slate-300 hover:bg-slate-700")
                }
              >
                Email Chronology ({detailQ.data?.email_chronology.length ?? 0} turns)
              </button>
              <button
                type="button"
                onClick={() => setCenterTab("exhibit")}
                className={
                  "rounded px-3 py-1 text-xs font-semibold " +
                  (centerTab === "exhibit"
                    ? "bg-indigo-600 text-white"
                    : "bg-slate-800 text-slate-300 hover:bg-slate-700")
                }
              >
                Local PDF / Exhibit Viewer
              </button>
            </div>

            {centerTab === "exhibit" && selectedArtifact ? (
              <div className="flex items-center gap-2 text-xs">
                <button
                  type="button"
                  onClick={() => setRenderPage((p) => Math.max(1, p - 1))}
                  className="rounded border border-slate-700 px-2 py-0.5 hover:bg-slate-800"
                >
                  Prev
                </button>
                <span className="text-slate-300">
                  Page {renderPage} / {selectedArtifact.page_count}
                </span>
                <button
                  type="button"
                  onClick={() =>
                    setRenderPage((p) => Math.min(selectedArtifact.page_count, p + 1))
                  }
                  className="rounded border border-slate-700 px-2 py-0.5 hover:bg-slate-800"
                >
                  Next
                </button>
              </div>
            ) : null}
          </div>

          <div className="flex-1 overflow-y-auto p-4">
            {centerTab === "chronology" ? (
              <div className="space-y-3">
                {(detailQ.data?.email_chronology ?? []).map((t) => (
                  <div
                    key={t.turn_id}
                    className="rounded-lg border border-slate-800 bg-slate-900/70 p-3.5 space-y-1.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                      <span className="font-mono font-semibold text-emerald-400">
                        {t.sent_at_iso ? t.sent_at_iso.slice(0, 16).replace("T", " ") : t.sent_at_raw || "Undated"}
                      </span>
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-300">
                        {t.source_file_name} (turn #{t.turn_index + 1})
                      </span>
                    </div>
                    <div className="text-xs font-semibold text-white">{t.thread_subject_norm}</div>
                    <div className="text-[11px] text-indigo-300">
                      From: {t.sender} {t.recipients.length ? `→ ${t.recipients.slice(0, 3).join(", ")}` : ""}
                    </div>
                    <p className="text-xs text-slate-300 leading-relaxed">{t.body_excerpt}</p>
                    {t.procedural_tags.length > 0 ? (
                      <div className="flex flex-wrap gap-1 pt-1">
                        {t.procedural_tags.map((pt) => (
                          <span
                            key={pt}
                            className="rounded bg-rose-500/15 px-1.5 py-0.5 text-[10px] text-rose-200"
                          >
                            {pt}
                          </span>
                        ))}
                      </div>
                    ) : null}
                  </div>
                ))}
              </div>
            ) : selectedArtifact ? (
              <div className="space-y-3">
                <div className="text-xs text-slate-300 font-mono">
                  {selectedArtifact.file_name} ({selectedArtifact.modality})
                </div>
                {selectedArtifact.file_ext === ".pdf" ||
                [".png", ".jpg", ".jpeg", ".heic"].includes(selectedArtifact.file_ext) ? (
                  <img
                    src={renderUrl}
                    alt={selectedArtifact.file_name}
                    className="mx-auto max-h-[78vh] rounded border border-slate-700 bg-white shadow-lg"
                  />
                ) : (
                  <div className="rounded-lg border border-slate-800 bg-slate-900 p-6 text-xs text-slate-400">
                    Non-image exhibit (`{selectedArtifact.file_ext}`) indexed in local DuckDB. Use
                    &ldquo;Run Local Gemma 4 Analysis&rdquo; in the right pane for summary extraction.
                  </div>
                )}
              </div>
            ) : (
              <div className="text-xs text-slate-400">Select an exhibit from the left pane.</div>
            )}
          </div>
        </main>

        {/* RIGHT PANE: Deep Research Linker + Local Gemma 4 + HITL Tagger */}
        <aside className="col-span-3 flex flex-col overflow-y-auto bg-slate-900/50 p-3.5 space-y-4">
          <section className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <div className="flex items-center justify-between">
              <h2 className="text-xs font-bold text-indigo-300 uppercase tracking-wider">
                Local Tier-3 Analysis (:8888)
              </h2>
              <button
                type="button"
                onClick={() => analyzeMut.mutate()}
                disabled={!selectedArtifact || analyzeMut.isPending}
                className="rounded bg-indigo-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
              >
                {analyzeMut.isPending ? "Running…" : "Analyze Exhibit"}
              </button>
            </div>
            {localAnalysis ? (
              <div className="space-y-1 text-xs text-slate-200">
                <div className="text-[10px] font-mono text-emerald-400">
                  Backend: {String(localAnalysis.backend)} · Zero-Egress Verified
                </div>
                <p className="whitespace-pre-wrap text-xs text-slate-300">
                  {String(localAnalysis.analysis_summary ?? "")}
                </p>
              </div>
            ) : (
              <p className="text-[11px] text-slate-400">
                Runs 100% locally on your Mac via Unsloth Gemma 4 (:8888) or deterministic statutory
                extractors — never calls external cloud APIs.
              </p>
            )}
          </section>

          <section className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <h2 className="text-xs font-bold text-amber-300 uppercase tracking-wider">
              HITL Chronology &amp; Breach Tagger
            </h2>
            <input
              type="text"
              value={verifiedDate}
              onChange={(e) => setVerifiedDate(e.target.value)}
              placeholder="Verified Event Date (YYYY-MM-DD)"
              className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100"
            />
            <input
              type="text"
              value={actorRole}
              onChange={(e) => setActorRole(e.target.value)}
              placeholder="Actor / Role"
              className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100"
            />
            <div className="flex flex-wrap gap-1">
              {BREACH_TAG_PRESETS.map((tag) => {
                const on = selectedBreaches.includes(tag);
                return (
                  <button
                    key={tag}
                    type="button"
                    onClick={() => toggleBreach(tag)}
                    className={
                      "rounded border px-1.5 py-0.5 text-[10px] font-medium " +
                      (on
                        ? "border-rose-400 bg-rose-600 text-white"
                        : "border-slate-700 bg-slate-900 text-slate-300 hover:bg-slate-800")
                    }
                  >
                    {tag}
                  </button>
                );
              })}
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={disabilityLinked}
                onChange={(e) => setDisabilityLinked(e.target.checked)}
              />
              Linked to Personal Disability / Medical Context
            </label>
            <select
              value={exhibitPriority}
              onChange={(e) => setExhibitPriority(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100"
            >
              <option value="key_exhibit">Key Exhibit (Primary Schedule)</option>
              <option value="corroborating">Corroborating Context</option>
              <option value="standard">Standard</option>
            </select>
            <textarea
              rows={3}
              value={analystNotes}
              onChange={(e) => setAnalystNotes(e.target.value)}
              placeholder="Analyst notes / procedural discrepancy..."
              className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100"
            />
            <button
              type="button"
              onClick={() => annotateMut.mutate()}
              disabled={!selectedArtifact || annotateMut.isPending}
              className="w-full rounded bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-500 disabled:opacity-50"
            >
              {annotateMut.isPending ? "Saving…" : "Save HITL Annotation to DuckDB"}
            </button>
          </section>

          <section className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <h2 className="text-xs font-bold text-teal-300 uppercase tracking-wider">
              Linked Gemini Deep Research ({detailQ.data?.deep_research_links.length ?? 0})
            </h2>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {(detailQ.data?.deep_research_links ?? []).slice(0, 15).map((dr) => (
                <div
                  key={dr.link_id}
                  className="rounded border border-slate-800 bg-slate-900/80 p-2 text-[11px]"
                >
                  <div className="font-semibold text-slate-100 line-clamp-2">
                    {dr.research_title}
                  </div>
                  <div className="mt-0.5 text-[10px] text-teal-400">
                    {dr.source_origin} · {dr.topic_folder} · score {dr.relevance_score}
                  </div>
                </div>
              ))}
            </div>
          </section>
        </aside>
      </div>
    </div>
  );
}

export default CiandlitheWorkbenchPage;
