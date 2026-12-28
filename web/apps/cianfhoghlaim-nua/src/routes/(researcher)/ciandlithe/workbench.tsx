/**
 * Standalone 5-Workspace Private Legal, Email-Chronology & Disability Studio (`/ciandlithe/workbench`).
 *
 * Strictly Zone B (`PRIVATE_VAULT`, localhost air-gapped only — all APIs return 403 in PUBLIC_READONLY_MODE):
 *   1. Exhibit Tagger (keyset-paginated artifacts + Local PDF Renderer + Gemma 4 :8888 + HITL Tagger)
 *   2. Master Chronology (multi-turn reconstructed email timeline + procedural tags)
 *   3. NI/ROI Claim-Element Matrix (DDA 1995 vs GB Equality Act 2010 guard + limitation clocks)
 *   4. Damages Ledger (NI Green Book 6th Ed. / ROI JC PI Guidelines brackets + analyst_review_required)
 *   5. Dual-Bundle Exporter (NI RCJ Order 24 Part I/II + Sealed Criminal-Referral Pack; zero auto-submission)
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import * as React from "react";

import { getApiBaseUrl } from "../../../copilot/agui-bridge";
import {
  type ApplicationPlan,
  ApplicationStepsTimelinePanel,
  type TrackSummary,
} from "./components/ApplicationStepsTimelinePanel";
import { CaseVisualiserPanel } from "./components/CaseVisualiserPanel";
import { ControlPanePanel } from "./components/ControlPanePanel";
import {
  type CivilRewardsSummary,
  ConvictionsAndRewardsPanel,
  type CriminalConvictionRow,
} from "./components/ConvictionsAndRewardsPanel";
import { DuckTriadAnalyserPanel } from "./components/DuckTriadAnalyserPanel";
import { EmailDiscoveryAndStatsPanel } from "./components/EmailDiscoveryAndStatsPanel";
import {
  type CianchosaintOverview,
  PortfolioOverviewPanel,
  type PortfolioResponse,
} from "./components/PortfolioOverviewPanel";
import {
  type SchemaOverviewResponse,
  SchemaVisualizerPanel,
} from "./components/SchemaVisualizerPanel";

export const Route = createFileRoute("/ciandlithe/workbench" as never)({
  component: CiandlitheWorkbenchStudioPage,
});

const IS_PUBLIC_DEMO =
  (import.meta as unknown as { env?: Record<string, string | undefined> }).env
    ?.VITE_PUBLIC_DEMO_MODE === "true";

type WorkspaceTab =
  | "portfolio"
  | "exhibit_tagger"
  | "master_chronology"
  | "claim_matrix"
  | "application_steps"
  | "convictions_rewards"
  | "schema_map"
  | "dual_bundle_exporter"
  | "email_discovery_stats"
  | "control_pane"
  | "visualiser"
  | "analyser";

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

interface ArtifactsPageResponse {
  ok: boolean;
  case_id: string;
  items: CaseArtifact[];
  next_cursor: string | null;
  has_more: boolean;
  limit: number;
  total_count: number;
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

interface BundleExportResponse {
  ok: boolean;
  bundle_type?: string;
  status?: string;
  analyst_review_required: boolean;
  automated_submission_allowed: boolean;
  track_isolation?: string;
  message?: string;
  markdown_path?: string;
}

const WORKSPACES: Array<{ id: WorkspaceTab; label: string; subtitle: string }> = [
  { id: "control_pane", label: "★ Control Pane", subtitle: "12-gate flight + 8 email" },
  { id: "portfolio", label: "0. All-Cases Portfolio", subtitle: "All civil + criminal vault" },
  { id: "exhibit_tagger", label: "1. Exhibit Tagger", subtitle: "Keyset vault + HITL + :8888" },
  { id: "master_chronology", label: "2. Master Chronology", subtitle: "Multi-turn email timeline" },
  { id: "visualiser", label: "★ Visualiser", subtitle: "Swimlane + graph + heatmap" },
  { id: "analyser", label: "★ Analyser & NB", subtitle: "Duck Triad SQL + Marimo" },
  { id: "claim_matrix", label: "3. NI/ROI Claim Matrix", subtitle: "DDA 1995 vs Equal Status" },
  { id: "application_steps", label: "4. Draft Steps & Time", subtitle: "Gantt + limitation clocks" },
  { id: "convictions_rewards", label: "5. Convictions & Rewards", subtitle: "Max penalties + damages" },
  { id: "schema_map", label: "6. DuckDB / DuckLake", subtitle: "Live ER map + 3 planes" },
  { id: "dual_bundle_exporter", label: "7. Dual-Bundle Exporter", subtitle: "Order 24 + Criminal Pack" },
  { id: "email_discovery_stats", label: "8. Email Loop & Stats", subtitle: "Queries + hits + quantum" },
];

const BREACH_TAG_PRESETS = [
  "QA611 Procedural Breach",
  "Audi Alteram Partem / Natural Justice",
  "Third-Party Misinformation",
  "Equal Status Act Reasonable Accommodation",
  "NI DDA 1995 Reasonable Adjustment",
  "Disability Context Ignored",
  "GDPR Art. 15 / FOI Delay",
  "Ombudsman / NIPSO Referral",
];

const CLAIM_ELEMENT_MATRIX = [
  {
    element: "Disability Status & Protected Characteristic",
    roiBasis: "Equal Status Acts 2000–2018 s.2 / Employment Equality Acts / Disability Act 2005",
    niBasis: "Disability Discrimination Act 1995 (NI) s.1 & SENDO (NOT GB Equality Act 2010)",
    limitation: "ROI: 2 months notify / 6 months WRC · NI: 3 months IT/FET (6 months goods/services)",
    status: "analyst_review_required",
  },
  {
    element: "Duty to Make Reasonable Accommodation / Adjustments",
    roiBasis: "Equal Status Acts s.4(1) / Higher Education QA611 Procedures",
    niBasis: "DDA 1995 s.6 / s.21 / s.28T (Substantial Disadvantage test)",
    limitation: "Document written request date + institutional response lag",
    status: "analyst_review_required",
  },
  {
    element: "Procedural Fairness / Natural Justice",
    roiBasis: "Audi alteram partem · Universities Act 1997 · Office of the Ombudsman",
    niBasis: "Common law judicial review · NIPSO · University Statutes",
    limitation: "ROI: 3 months JR · NI: promptly and in any event within 3 months (RCJ Order 53)",
    status: "analyst_review_required",
  },
  {
    element: "Personal Injury / Neurological / Psychiatric Harm",
    roiBasis: "Civil Liability Acts · Injuries Resolution Board (PIAB) authorisation",
    niBasis: "Limitation (NI) Order 1989 Art. 7 (Personal Injury)",
    limitation: "ROI: 2 years (PIAB clock stop) · NI: 3 years from date of knowledge",
    status: "analyst_review_required",
  },
  {
    element: "Data Protection / SAR / FOI Delays",
    roiBasis: "EU GDPR Art. 15 & Data Protection Act 2018 (DPC) / FOI Act 2014 (OIC)",
    niBasis: "UK GDPR & DPA 2018 (ICO) / FOIA 2000",
    limitation: "1 calendar month (extendable by 2 months with notice)",
    status: "analyst_review_required",
  },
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

export function CiandlitheWorkbenchStudioPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const [workspace, setWorkspace] = React.useState<WorkspaceTab>("portfolio");
  const [caseId, setCaseId] = React.useState<string>("uog_dean_of_students_and_mgo");
  // Application steps & projections state
  const [selectedTrackId, setSelectedTrackId] = React.useState<string>("ni_high_court_kbd");
  const [projJurisdiction, setProjJurisdiction] = React.useState<string>("NI");
  const [eventDateIso, setEventDateIso] = React.useState<string>("");
  const [dokDateIso, setDokDateIso] = React.useState<string>("");
  const [selectedHeads, setSelectedHeads] = React.useState<string[]>([]);
  const [specialDamages, setSpecialDamages] = React.useState<number>(0);
  const [aggravatedUpliftPct, setAggravatedUpliftPct] = React.useState<number>(0);
  const [convictionFilter, setConvictionFilter] = React.useState<string>("ALL");
  const [offenceSearch, setOffenceSearch] = React.useState<string>("");
  const [modality, setModality] = React.useState<string>("all");
  const [subFolder, setSubFolder] = React.useState<string>("all");
  const [search, setSearch] = React.useState<string>("");
  const [cursor, setCursor] = React.useState<string>("");
  const [loadedArtifacts, setLoadedArtifacts] = React.useState<CaseArtifact[]>([]);
  const [selectedArtifact, setSelectedArtifact] = React.useState<CaseArtifact | null>(null);
  const [renderPage, setRenderPage] = React.useState<number>(1);
  const [statusBanner, setStatusBanner] = React.useState<string>("");
  const [chronologyFilter, setChronologyFilter] = React.useState<string>("");

  // HITL annotation form state
  const [verifiedDate, setVerifiedDate] = React.useState<string>("");
  const [actorRole, setActorRole] = React.useState<string>("Dean of Students / Institutional Officer");
  const [selectedBreaches, setSelectedBreaches] = React.useState<string[]>([]);
  const [disabilityLinked, setDisabilityLinked] = React.useState<boolean>(true);
  const [exhibitPriority, setExhibitPriority] = React.useState<string>("key_exhibit");
  const [analystNotes, setAnalystNotes] = React.useState<string>("");
  const [localAnalysis, setLocalAnalysis] = React.useState<Record<string, unknown> | null>(null);

  // Dual-bundle confirmation checkboxes
  const [confirmOrder24Review, setConfirmOrder24Review] = React.useState<boolean>(false);
  const [confirmCriminalReview, setConfirmCriminalReview] = React.useState<boolean>(false);
  const [lastExportResult, setLastExportResult] = React.useState<BundleExportResponse | null>(null);

  const casesQ = useQuery<{ ok: boolean; cases: CaseSummary[] }>({
    queryKey: ["ciandlithe-cases"],
    enabled: !IS_PUBLIC_DEMO,
    queryFn: () => apiJson<{ ok: boolean; cases: CaseSummary[] }>("/api/sruth/ciandlithe/cases"),
  });

  const portfolioQ = useQuery<PortfolioResponse>({
    queryKey: ["ciandlithe-portfolio"],
    enabled: !IS_PUBLIC_DEMO,
    queryFn: () => apiJson<PortfolioResponse>("/api/sruth/ciandlithe/portfolio"),
  });

  const policingQ = useQuery<CianchosaintOverview>({
    queryKey: ["cianchosaint-overview-isolated"],
    enabled: !IS_PUBLIC_DEMO,
    retry: false,
    queryFn: () => apiJson<CianchosaintOverview>("/api/sruth/cianchosaint/overview"),
  });

  const schemaQ = useQuery<SchemaOverviewResponse>({
    queryKey: ["ciandlithe-schema-overview"],
    enabled: !IS_PUBLIC_DEMO && workspace === "schema_map",
    queryFn: () =>
      apiJson<SchemaOverviewResponse>("/api/sruth/ciandlithe/schema-overview"),
  });

  interface CaseProjectionsResponse {
    ok: boolean;
    available_tracks: TrackSummary[];
    application_plan: ApplicationPlan;
    civil_rewards: CivilRewardsSummary;
    criminal_convictions: { items: CriminalConvictionRow[] };
  }

  const projectionsQ = useQuery<CaseProjectionsResponse>({
    queryKey: [
      "ciandlithe-case-projections",
      caseId,
      projJurisdiction,
      selectedTrackId,
      eventDateIso,
      dokDateIso,
      selectedHeads,
      specialDamages,
      aggravatedUpliftPct,
      convictionFilter,
      offenceSearch,
    ],
    enabled:
      !IS_PUBLIC_DEMO &&
      (workspace === "application_steps" || workspace === "convictions_rewards"),
    queryFn: () =>
      apiJson<CaseProjectionsResponse>("/api/sruth/ciandlithe/case-projections", {
        method: "POST",
        body: JSON.stringify({
          case_id: caseId,
          jurisdiction: projJurisdiction,
          track_type: selectedTrackId,
          event_date_iso: eventDateIso || undefined,
          date_of_knowledge_iso: dokDateIso || undefined,
          selected_heads: selectedHeads.length > 0 ? selectedHeads : undefined,
          special_damages_total: specialDamages,
          aggravated_uplift_pct: aggravatedUpliftPct,
          conviction_jurisdiction: convictionFilter,
          offence_filter: offenceSearch || undefined,
        }),
      }),
  });

  const toggleHead = React.useCallback((headKey: string) => {
    setSelectedHeads((prev) =>
      prev.includes(headKey) ? prev.filter((k) => k !== headKey) : [...prev, headKey],
    );
  }, []);

  const handleSelectPortfolioCase = React.useCallback(
    (nextCaseId: string, targetTab?: string) => {
      setCaseId(nextCaseId);
      if (targetTab) {
        setWorkspace(targetTab as WorkspaceTab);
      }
    },
    [],
  );

  const detailQ = useQuery<CaseDetailResponse>({
    queryKey: ["ciandlithe-case-detail", caseId, modality, subFolder, search],
    enabled: !IS_PUBLIC_DEMO,
    queryFn: () => {
      const qs = new URLSearchParams({ case_id: caseId });
      if (modality !== "all") qs.set("modality", modality);
      if (subFolder !== "all") qs.set("sub_folder", subFolder);
      if (search.trim()) qs.set("search", search.trim());
      return apiJson<CaseDetailResponse>(`/api/sruth/ciandlithe/case-detail?${qs.toString()}`);
    },
  });

  const artifactsQ = useQuery<ArtifactsPageResponse>({
    queryKey: ["ciandlithe-artifacts-page", caseId, modality, subFolder, search, cursor],
    enabled: !IS_PUBLIC_DEMO,
    queryFn: () => {
      const qs = new URLSearchParams({ case_id: caseId, limit: "50" });
      if (cursor) qs.set("cursor", cursor);
      if (modality !== "all") qs.set("modality", modality);
      if (subFolder !== "all") qs.set("sub_folder", subFolder);
      if (search.trim()) qs.set("search", search.trim());
      return apiJson<ArtifactsPageResponse>(`/api/sruth/ciandlithe/artifacts?${qs.toString()}`);
    },
  });

  React.useEffect(() => {
    setSubFolder("all");
    setCursor("");
    setLoadedArtifacts([]);
    setSelectedArtifact(null);
    setLocalAnalysis(null);
  }, [caseId]);

  React.useEffect(() => {
    setCursor("");
    setLoadedArtifacts([]);
  }, [modality, subFolder, search]);

  React.useEffect(() => {
    if (!artifactsQ.data?.items) return;
    if (!cursor) {
      setLoadedArtifacts(artifactsQ.data.items);
    } else {
      setLoadedArtifacts((prev) => {
        const seen = new Set(prev.map((a) => a.artifact_id));
        const merged = [...prev];
        for (const item of artifactsQ.data.items) {
          if (!seen.has(item.artifact_id)) merged.push(item);
        }
        return merged;
      });
    }
  }, [artifactsQ.data, cursor]);

  const displayedArtifacts =
    loadedArtifacts.length > 0 ? loadedArtifacts : (detailQ.data?.artifacts ?? []);

  React.useEffect(() => {
    if (!selectedArtifact && displayedArtifacts.length > 0) {
      setSelectedArtifact(displayedArtifacts[0] ?? null);
      setRenderPage(1);
    }
  }, [displayedArtifacts, selectedArtifact]);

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

  const exportScheduleMut = useMutation({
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
    onError: (err) => setStatusBanner(`Schedule export error: ${(err as Error).message}`),
  });

  const exportOrder24Mut = useMutation({
    mutationFn: () =>
      apiJson<BundleExportResponse>("/api/sruth/ciandlithe/export-order24", {
        method: "POST",
        body: JSON.stringify({
          case_id: caseId,
          include_part_ii_privileged: true,
          bates_prefix: "DLITHE",
          analyst_confirmed: confirmOrder24Review,
        }),
      }),
    onSuccess: (res) => {
      setLastExportResult(res);
      setStatusBanner(
        `Order 24 export prepared (analyst_review_required=${String(res.analyst_review_required)}, zero auto-submission).`,
      );
    },
    onError: (err) => setStatusBanner(`Order 24 export error: ${(err as Error).message}`),
  });

  const exportCriminalMut = useMutation({
    mutationFn: () =>
      apiJson<BundleExportResponse>("/api/sruth/ciandlithe/export-criminal-pack", {
        method: "POST",
        body: JSON.stringify({
          case_id: caseId,
          target_agency: "PSNI/PPS_or_Garda",
          analyst_confirmed: confirmCriminalReview,
        }),
      }),
    onSuccess: (res) => {
      setLastExportResult(res);
      setStatusBanner(
        `Sealed criminal-referral pack prepared (analyst_review_required=${String(res.analyst_review_required)}, zero auto-submission).`,
      );
    },
    onError: (err) => setStatusBanner(`Criminal pack export error: ${(err as Error).message}`),
  });

  const toggleBreach = (tag: string) => {
    setSelectedBreaches((prev) =>
      prev.includes(tag) ? prev.filter((x) => x !== tag) : [...prev, tag],
    );
  };

  if (IS_PUBLIC_DEMO) {
    return (
      <div className="min-h-screen bg-slate-950 p-8 text-slate-100">
        <div className="mx-auto max-w-2xl rounded-xl border border-rose-500/40 bg-slate-900 p-6 space-y-4">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-rose-300">
            Zone B · Private Air-Gapped Vault Blocked in Public Demo Mode
          </div>
          <h1 className="text-xl font-bold text-white">
            /ciandlithe/workbench is Local Workstation Only
          </h1>
          <p className="text-sm text-slate-300">
            This 5-workspace legal &amp; disability workbench operates exclusively against local{" "}
            <code>stedding/dlithe_vault/</code> and Tier-3 Gemma 4 (<code>:8888</code>). All private
            endpoints return HTTP 403 in <code>PUBLIC_READONLY_MODE</code> /{" "}
            <code>VITE_PUBLIC_DEMO_MODE</code>.
          </p>
          <p className="text-xs text-amber-300">
            Policy: <strong>analyst_review_required</strong> · Zero automated court submission.
          </p>
          <Link
            to={"/ciandlithe" as never}
            className="inline-block rounded-md bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
          >
            ← Return to Zone-A BLIG v1 Hub
          </Link>
        </div>
      </div>
    );
  }

  const renderUrl = selectedArtifact
    ? `${getApiBaseUrl()}/api/render/page?path=${encodeURIComponent(selectedArtifact.source_path)}&page=${renderPage}&dpi=140`
    : "";

  const filteredTurns = (detailQ.data?.email_chronology ?? []).filter((t) => {
    const q = chronologyFilter.trim().toLowerCase();
    if (!q) return true;
    return (
      t.thread_subject_norm.toLowerCase().includes(q) ||
      t.sender.toLowerCase().includes(q) ||
      t.body_excerpt.toLowerCase().includes(q) ||
      t.source_file_name.toLowerCase().includes(q)
    );
  });

  const [themeMode, setThemeMode] = React.useState<"dark" | "light">("dark");

  const cpMetaQ = useQuery<{
    sql_presets?: Array<{ id: string; label: string; description: string; sql: string }>;
    marimo_notebooks?: Array<{ id: string; title: string; rel_path: string; role: string; port: string }>;
  }>({
    queryKey: ["ciandlithe-control-pane-meta"],
    queryFn: async () => {
      const res = await fetch(`${getApiBaseUrl()}/api/sruth/ciandlithe/control-pane?skip_probe=true`);
      if (!res.ok) return {};
      return res.json();
    },
    staleTime: 60_000,
  });

  React.useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const inInput = target?.tagName === "INPUT" || target?.tagName === "TEXTAREA" || target?.tagName === "SELECT";
      if (!e.shiftKey || inInput) return;
      const k = e.key.toLowerCase();
      if (k === "c") setWorkspace("control_pane");
      else if (k === "v") setWorkspace("visualiser");
      else if (k === "a") setWorkspace("analyser");
      else if (k === "n") setWorkspace("email_discovery_stats");
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  return (
    <div
      className={`flex h-screen flex-col ${themeMode === "light" ? "light" : "dark"}`}
      style={{ backgroundColor: "var(--cf-bg)", color: "var(--cf-text)" }}
    >
      {/* Top Bar */}
      <header
        className="flex flex-wrap items-center justify-between gap-3 border-b px-4 py-2.5"
        style={{ borderColor: "var(--cf-border)", backgroundColor: "var(--cf-surface)" }}
      >
        <div className="flex items-center gap-3">
          <Link
            to={"/ciandlithe" as never}
            className="cf-btn-quiet text-xs"
          >
            ← BLIG v1 Hub
          </Link>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="cf-display text-sm font-bold" style={{ color: "var(--cf-text)" }}>
                Ciandlithe Duck Triad Legal Workbench
              </h1>
              <span
                className="rounded px-2 py-0.5 text-[10px] font-semibold"
                style={{ backgroundColor: "var(--cf-danger-bg)", color: "var(--cf-danger-text)" }}
              >
                ZONE B · AIR-GAPPED · GEMMA 4 :8888
              </span>
              <span
                className="rounded px-2 py-0.5 text-[10px] font-semibold"
                style={{ backgroundColor: "var(--cf-warn-bg)", color: "var(--cf-warn-text)" }}
              >
                analyst_review_required · NO AUTO-SUBMIT
              </span>
            </div>
            <p className="text-[11px]" style={{ color: "var(--cf-text-muted)" }}>
              {detailQ.data?.case.institution ?? "Connecting local stedding/dlithe_vault cases…"} · Hotkeys: Shift+C/V/A/N
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setThemeMode((m) => (m === "dark" ? "light" : "dark"))}
            className="cf-btn-quiet text-xs"
            aria-label="Toggle light or dark theme"
          >
            {themeMode === "dark" ? "Light Parchment" : "Dark Sea-Ink"}
          </button>
          <select
            aria-label="Select private case study"
            value={caseId}
            onChange={(e) => setCaseId(e.target.value)}
            className="rounded border px-2.5 py-1.5 text-xs"
            style={{
              borderColor: "var(--cf-border)",
              backgroundColor: "var(--cf-surface-2)",
              color: "var(--cf-text)",
            }}
          >
            {(casesQ.data?.cases ?? []).map((c) => (
              <option key={c.case_id} value={c.case_id}>
                {c.title} ({c.artifact_count} files)
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => exportScheduleMut.mutate()}
            disabled={exportScheduleMut.isPending}
            className="cf-btn text-xs disabled:opacity-50"
          >
            {exportScheduleMut.isPending ? "Exporting…" : "Export Schedule (.md)"}
          </button>
        </div>
      </header>

      {/* Mobile-Safe Workspace Switcher Bar (`overflow-x-auto` at 375px) */}
      <nav
        aria-label="Workbench workspaces"
        className="flex items-center gap-1.5 overflow-x-auto border-b px-4 py-2"
        style={{ borderColor: "var(--cf-border)", backgroundColor: "var(--cf-surface-2)" }}
      >
        {WORKSPACES.map((ws) => {
          const active = workspace === ws.id;
          return (
            <button
              key={ws.id}
              type="button"
              onClick={() => setWorkspace(ws.id)}
              className="shrink-0 min-h-[40px] rounded-md border px-3 py-1.5 text-left text-xs transition"
              style={
                active
                  ? {
                      borderColor: "var(--cf-accent)",
                      backgroundColor: "var(--cf-accent)",
                      color: "#ffffff",
                    }
                  : {
                      borderColor: "var(--cf-border)",
                      backgroundColor: "var(--cf-surface)",
                      color: "var(--cf-text)",
                    }
              }
            >
              <div className="font-semibold">{ws.label}</div>
              <div
                className="text-[10px]"
                style={{ color: active ? "rgba(255,255,255,0.85)" : "var(--cf-text-muted)" }}
              >
                {ws.subtitle}
              </div>
            </button>
          );
        })}
      </nav>

      {statusBanner ? (
        <div className="border-b border-indigo-800 bg-indigo-950/80 px-4 py-1.5 text-xs text-indigo-200">
          {statusBanner}
        </div>
      ) : null}

      {/* WORKSPACE 0: All-Cases Civil & Criminal Portfolio */}
      {workspace === "portfolio" ? (
        <PortfolioOverviewPanel
          portfolio={portfolioQ.data ?? null}
          portfolioLoading={portfolioQ.isLoading}
          portfolioError={portfolioQ.error ? (portfolioQ.error as Error).message : null}
          policingOverview={policingQ.data ?? null}
          activeCaseId={caseId}
          onSelectCase={handleSelectPortfolioCase}
        />
      ) : null}

      {/* WORKSPACE 1: Exhibit Tagger */}
      {workspace === "exhibit_tagger" ? (
        <div className="grid min-h-0 flex-1 grid-cols-12">
          <aside className="col-span-3 flex flex-col border-r border-slate-800 bg-slate-900/60 overflow-hidden">
            <div className="border-b border-slate-800 p-3 space-y-2">
              <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                <span>Exhibits ({artifactsQ.data?.total_count ?? displayedArtifacts.length})</span>
                <span>Keyset · limit 50</span>
              </div>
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
              {displayedArtifacts.map((art) => {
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
              {artifactsQ.data?.has_more && artifactsQ.data.next_cursor ? (
                <div className="p-3">
                  <button
                    type="button"
                    onClick={() => setCursor(artifactsQ.data?.next_cursor ?? "")}
                    disabled={artifactsQ.isFetching}
                    className="w-full rounded border border-indigo-500/50 bg-indigo-950/60 px-3 py-1.5 text-xs font-semibold text-indigo-200 hover:bg-indigo-900/70 disabled:opacity-50"
                  >
                    {artifactsQ.isFetching ? "Loading next page…" : "Load More (next cursor)"}
                  </button>
                </div>
              ) : null}
            </div>
          </aside>

          <main className="col-span-6 flex flex-col border-r border-slate-800 overflow-hidden">
            <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900/40 px-4 py-2 text-xs">
              <span className="font-mono text-slate-300 truncate">
                {selectedArtifact?.file_name ?? "No exhibit selected"}
              </span>
              {selectedArtifact ? (
                <div className="flex items-center gap-2">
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
              {selectedArtifact ? (
                selectedArtifact.file_ext === ".pdf" ||
                [".png", ".jpg", ".jpeg", ".heic", ".webp"].includes(selectedArtifact.file_ext) ? (
                  <img
                    src={renderUrl}
                    alt={selectedArtifact.file_name}
                    className="mx-auto max-h-[75vh] rounded border border-slate-700 bg-white shadow-lg"
                  />
                ) : (
                  <div className="rounded-lg border border-slate-800 bg-slate-900 p-6 text-xs text-slate-400">
                    Non-image exhibit (`{selectedArtifact.file_ext}`) indexed locally. Use Local Tier-3
                    Analysis (:8888) on the right to extract summary notes.
                  </div>
                )
              ) : (
                <div className="text-xs text-slate-400">Select an exhibit from the left pane.</div>
              )}
            </div>
          </main>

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
                  Zero-egress local analysis via Unsloth Gemma 4 (:8888) or deterministic extractors.
                </p>
              )}
            </section>

            <section className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/70 p-3">
              <h2 className="text-xs font-bold text-amber-300 uppercase tracking-wider">
                HITL Breach Tagger (analyst_review_required)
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
                Linked to Disability / Medical Context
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
                {annotateMut.isPending ? "Saving…" : "Save HITL Annotation"}
              </button>
            </section>
          </aside>
        </div>
      ) : null}

      {/* WORKSPACE 2: Master Chronology */}
      {workspace === "master_chronology" ? (
        <main className="flex-1 overflow-y-auto p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-white">
                Master Chronology ({filteredTurns.length} reconstructed email turns)
              </h2>
              <p className="text-xs text-slate-400">
                Multi-turn Outlook/Gmail/HTML timeline ordered chronologically with procedural breach tags.
              </p>
            </div>
            <input
              type="text"
              value={chronologyFilter}
              onChange={(e) => setChronologyFilter(e.target.value)}
              placeholder="Filter subject, sender, body..."
              className="w-72 rounded border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-100"
            />
          </div>
          <div className="space-y-3">
            {filteredTurns.map((t) => (
              <div
                key={t.turn_id}
                className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-1.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                  <span className="font-mono font-semibold text-emerald-400">
                    {t.sent_at_iso ? t.sent_at_iso.slice(0, 16).replace("T", " ") : t.sent_at_raw || "Undated"}
                  </span>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-300">
                    {t.source_file_name} (turn #{t.turn_index + 1})
                  </span>
                </div>
                <div className="text-sm font-semibold text-white">{t.thread_subject_norm}</div>
                <div className="text-xs text-indigo-300">
                  From: {t.sender}{" "}
                  {t.recipients.length ? `→ ${t.recipients.slice(0, 3).join(", ")}` : ""}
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
        </main>
      ) : null}

      {/* WORKSPACE 3: NI/ROI Claim-Element Matrix */}
      {workspace === "claim_matrix" ? (
        <main className="flex-1 overflow-y-auto p-5 space-y-4">
          <div className="rounded-lg border border-amber-500/40 bg-amber-950/30 p-3 text-xs text-amber-200">
            <strong>Statutory Guard:</strong> Northern Ireland uses <strong>DDA 1995 (NI)</strong>{" "}
            — NOT GB Equality Act 2010. Limitation periods differ sharply (NI 3-yr / 6-yr vs ROI
            2-yr / PIAB). All rows require human verification (<code>analyst_review_required</code>).
          </div>
          <div className="overflow-x-auto rounded-lg border border-slate-800">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-300 uppercase tracking-wider text-[10px]">
                <tr>
                  <th className="p-3">Claim Element</th>
                  <th className="p-3">ROI Statutory Basis</th>
                  <th className="p-3">NI Statutory Basis</th>
                  <th className="p-3">Limitation Clock</th>
                  <th className="p-3">Review Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 bg-slate-950">
                {CLAIM_ELEMENT_MATRIX.map((row) => (
                  <tr key={row.element}>
                    <td className="p-3 font-semibold text-white">{row.element}</td>
                    <td className="p-3 text-emerald-200">{row.roiBasis}</td>
                    <td className="p-3 text-indigo-200">{row.niBasis}</td>
                    <td className="p-3 text-slate-300">{row.limitation}</td>
                    <td className="p-3">
                      <span className="rounded bg-amber-500/20 px-2 py-0.5 text-[10px] font-semibold text-amber-200">
                        {row.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </main>
      ) : null}

      {/* WORKSPACE 4: Draft Application Processing Steps & Estimatory Timeline */}
      {workspace === "application_steps" ? (
        <ApplicationStepsTimelinePanel
          caseId={caseId}
          availableTracks={projectionsQ.data?.available_tracks ?? []}
          selectedTrackId={selectedTrackId}
          onTrackChange={(nextTrack) => setSelectedTrackId(nextTrack)}
          eventDateIso={eventDateIso}
          onEventDateChange={setEventDateIso}
          dokDateIso={dokDateIso}
          onDokDateChange={setDokDateIso}
          plan={projectionsQ.data?.application_plan ?? null}
          loading={projectionsQ.isLoading}
        />
      ) : null}

      {/* WORKSPACE 5: Maximum Criminal Convictions & Maximum Civil Rewards */}
      {workspace === "convictions_rewards" ? (
        <ConvictionsAndRewardsPanel
          jurisdiction={projJurisdiction}
          onJurisdictionChange={(nextJur) => {
            setProjJurisdiction(nextJur);
            setSelectedHeads([]);
          }}
          selectedHeads={selectedHeads}
          onToggleHead={toggleHead}
          specialDamages={specialDamages}
          onSpecialDamagesChange={setSpecialDamages}
          aggravatedUpliftPct={aggravatedUpliftPct}
          onAggravatedUpliftChange={setAggravatedUpliftPct}
          civilRewards={projectionsQ.data?.civil_rewards ?? null}
          criminalMatrix={projectionsQ.data?.criminal_convictions?.items ?? []}
          convictionFilter={convictionFilter}
          onConvictionFilterChange={setConvictionFilter}
          offenceSearch={offenceSearch}
          onOffenceSearchChange={setOffenceSearch}
        />
      ) : null}

      {/* WORKSPACE 6: Centralized DuckDB / DuckLake Schema Map */}
      {workspace === "schema_map" ? (
        <SchemaVisualizerPanel
          data={schemaQ.data ?? null}
          loading={schemaQ.isLoading}
          error={schemaQ.error ? (schemaQ.error as Error).message : null}
        />
      ) : null}

      {workspace === "control_pane" ? (
        <ControlPanePanel activeCaseId={caseId} />
      ) : null}

      {workspace === "visualiser" ? (
        <CaseVisualiserPanel activeCaseId={caseId} />
      ) : null}

      {workspace === "analyser" ? (
        <DuckTriadAnalyserPanel
          presets={cpMetaQ.data?.sql_presets ?? []}
          notebooks={cpMetaQ.data?.marimo_notebooks ?? []}
        />
      ) : null}

      {workspace === "email_discovery_stats" ? (
        <EmailDiscoveryAndStatsPanel caseId={caseId} />
      ) : null}

      {/* WORKSPACE 7: Dual-Bundle Exporter */}
      {workspace === "dual_bundle_exporter" ? (
        <main className="flex-1 overflow-y-auto p-5 space-y-5">
          <div className="rounded-lg border border-rose-500/40 bg-rose-950/30 p-3 text-xs text-rose-200">
            <strong>Hard Track Isolation &amp; Zero Automated Submission:</strong> Exporting creates
            local review drafts only (<code>analyst_review_required</code>). This system never
            files, serves, or submits documents to any court, tribunal, PSNI, PPS, or Garda portal.
          </div>

          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            {/* Civil Order 24 Exporter */}
            <section className="rounded-xl border border-indigo-500/40 bg-slate-900 p-5 space-y-4">
              <div>
                <span className="rounded bg-indigo-600/30 px-2 py-0.5 text-[10px] font-semibold text-indigo-200">
                  CIVIL TRACK · RCJ (NI) 1980 ORDER 24
                </span>
                <h3 className="mt-2 text-base font-bold text-white">
                  Order 24 List of Documents &amp; Bates Bundle
                </h3>
                <p className="mt-1 text-xs text-slate-300">
                  Generates Part I (Disclosed) and Part II (Privileged / Withheld) drafts for{" "}
                  <code>{caseId}</code>. Hard-blocks <code>CRIMINAL_HOLD</code> exhibits from civil
                  Part I.
                </p>
              </div>
              <label className="flex items-start gap-2 text-xs text-slate-200">
                <input
                  type="checkbox"
                  checked={confirmOrder24Review}
                  onChange={(e) => setConfirmOrder24Review(e.target.checked)}
                  className="mt-0.5"
                />
                I confirm this export is a local draft requiring human legal review
                (<code>analyst_review_required</code>) and will not be auto-submitted.
              </label>
              <button
                type="button"
                onClick={() => exportOrder24Mut.mutate()}
                disabled={!confirmOrder24Review || exportOrder24Mut.isPending}
                className="w-full rounded-md bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500 disabled:opacity-40"
              >
                {exportOrder24Mut.isPending ? "Preparing Order 24 Draft…" : "Prepare Order 24 Draft Export"}
              </button>
            </section>

            {/* Sealed Criminal Referral Pack */}
            <section className="rounded-xl border border-rose-500/40 bg-slate-900 p-5 space-y-4">
              <div>
                <span className="rounded bg-rose-600/30 px-2 py-0.5 text-[10px] font-semibold text-rose-200">
                  CRIMINAL TRACK · ONE-WAY SEALED REFERRAL
                </span>
                <h3 className="mt-2 text-base font-bold text-white">
                  PSNI / PPS (or Garda) Criminal-Referral Pack
                </h3>
                <p className="mt-1 text-xs text-slate-300">
                  One-way sealed bundle draft for <code>{caseId}</code>. Hard-blocks{" "}
                  <code>OPPONENT_DISCOVERY</code> and privileged civil strategy from the criminal
                  referral pack.
                </p>
              </div>
              <label className="flex items-start gap-2 text-xs text-slate-200">
                <input
                  type="checkbox"
                  checked={confirmCriminalReview}
                  onChange={(e) => setConfirmCriminalReview(e.target.checked)}
                  className="mt-0.5"
                />
                I confirm this export is a local sealed draft requiring human review
                (<code>analyst_review_required</code>) and will not be auto-submitted.
              </label>
              <button
                type="button"
                onClick={() => exportCriminalMut.mutate()}
                disabled={!confirmCriminalReview || exportCriminalMut.isPending}
                className="w-full rounded-md bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-500 disabled:opacity-40"
              >
                {exportCriminalMut.isPending ? "Preparing Sealed Pack…" : "Prepare Sealed Criminal-Referral Draft"}
              </button>
            </section>
          </div>

          {lastExportResult ? (
            <pre className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900 p-4 text-xs text-emerald-300">
              {JSON.stringify(lastExportResult, null, 2)}
            </pre>
          ) : null}
        </main>
      ) : null}
    </div>
  );
}

export default CiandlitheWorkbenchStudioPage;
