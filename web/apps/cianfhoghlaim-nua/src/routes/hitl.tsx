import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { getApiBaseUrl } from "../copilot/agui-bridge";
import { DocumentWorkbenchCanvas } from "../components/workbench/DocumentWorkbenchCanvas";
import { MultiModelDiffPane } from "../components/workbench/MultiModelDiffPane";
import { LineageStrip } from "../components/lineage";

type HitlDomain =
  | "syllabus_provenance"
  | "media_intel"
  | "ipad_exams"
  | "heritage_htr"
  | "zotero"
  | "deep_research"
  | "apple_photos";

interface QueueResponse {
  domain: HitlDomain;
  items: Array<Record<string, unknown>>;
  hitl_counts?: Record<string, number>;
}

const SEANCHLO_KEYS = ["ḃ", "ċ", "ḋ", "ḟ", "ġ", "ṁ", "ṗ", "ṡ", "ṫ", "⁊", "á", "é", "í", "ó", "ú"];

async function apiJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  const data = (await res.json()) as T & { error?: string };
  if (!res.ok) throw new Error(data.error ?? `HTTP ${res.status}`);
  return data;
}

export function HitlStudioPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const [domain, setDomain] = React.useState<HitlDomain>("syllabus_provenance");
  const [showDeferredRoadmap, setShowDeferredRoadmap] = React.useState<boolean>(true);
  const [selectedIdx, setSelectedIdx] = React.useState<number>(0);
  const [banner, setBanner] = React.useState<string>("");
  const [drawnBbox, setDrawnBbox] = React.useState<[number, number, number, number] | null>(null);
  const [votedWinner, setVotedWinner] = React.useState<string | null>(null);
  const [drClaimStatus, setDrClaimStatus] = React.useState<string>("verified");
  const [drStaleFix, setDrStaleFix] = React.useState<string>("");
  const [photoRoute, setPhotoRoute] = React.useState<string>("paperless_ngx");
  const [photoPlateGold, setPhotoPlateGold] = React.useState<string>("");
  const [photoCorrespondent, setPhotoCorrespondent] = React.useState<string>("State Examinations Commission");

  // Stage 1 Syllabus Provenance state
  const [syllabusDecision, setSyllabusDecision] = React.useState<string>("keep_relevant");
  const [syllabusNote, setSyllabusNote] = React.useState<string>("");

  // Stage 2 Media-Intel state
  const [mediaDeity, setMediaDeity] = React.useState("Lugh");
  const [mediaFormation, setMediaFormation] = React.useState("KineticSwarm");
  const [mediaHexes, setMediaHexes] = React.useState("#2DD4BF, #F59E0B");
  const [mediaDeltaE, setMediaDeltaE] = React.useState<Record<string, unknown> | null>(null);

  // Stage 3 Deferred Research Roadmap state (HTR + Zotero)
  const [zoteroTag, setZoteroTag] = React.useState("methodology");
  const [zoteroComment, setZoteroComment] = React.useState("");
  const [ipadTranscript, setIpadTranscript] = React.useState("");
  const [ipadLatex, setIpadLatex] = React.useState("");
  const [ipadChem, setIpadChem] = React.useState("");
  const [ipadCode, setIpadCode] = React.useState("");
  const [ipadMarks, setIpadMarks] = React.useState("8");
  const [ipadVal, setIpadVal] = React.useState<Record<string, unknown> | null>(null);
  const [diplomaticText, setDiplomaticText] = React.useState("");
  const [caighdeanText, setCaighdeanText] = React.useState("");
  const [heritagePreview, setHeritagePreview] = React.useState<Record<string, unknown> | null>(null);

  const queueQ = useQuery<QueueResponse>({
    queryKey: ["hitl", "queue", domain],
    queryFn: () => apiJson<QueueResponse>(`/api/hitl/queue/${domain}?limit=20`),
  });

  const items = queueQ.data?.items ?? [];
  const activeItem = items[selectedIdx] ?? items[0] ?? null;

  React.useEffect(() => {
    setSelectedIdx(0);
    setIpadVal(null);
    setHeritagePreview(null);
    setMediaDeltaE(null);
  }, [domain]);

  React.useEffect(() => {
    if (!activeItem) return;
    if (domain === "syllabus_provenance") {
      setSyllabusDecision(
        activeItem.kind === "irrelevant_filtered" ? "confirm_filtered" : "keep_relevant",
      );
      setSyllabusNote(String(activeItem.filter_reason ?? ""));
    } else if (domain === "media_intel") {
      setMediaDeity(String(activeItem.celtic_deity ?? "Lugh"));
      setMediaFormation(String(activeItem.anam_formation ?? "KineticSwarm"));
      const hexArr = Array.isArray(activeItem.palette_hex)
        ? (activeItem.palette_hex as string[])
        : ["#2DD4BF", "#F59E0B"];
      setMediaHexes(hexArr.join(", "));
      setMediaDeltaE(null);
    } else if (domain === "zotero") {
      setZoteroTag(String(activeItem.semantic_tag ?? "highlight"));
      setZoteroComment(String(activeItem.author_comment ?? ""));
    } else if (domain === "ipad_exams") {
      setIpadTranscript(String(activeItem.handwritten_transcript ?? ""));
      setIpadLatex(Array.isArray(activeItem.latex_steps) ? (activeItem.latex_steps as string[]).join("\n") : "");
      setIpadChem(Array.isArray(activeItem.chemical_equations) ? (activeItem.chemical_equations as string[]).join("\n") : "");
      setIpadCode(Array.isArray(activeItem.code_blocks) ? (activeItem.code_blocks as string[]).join("\n") : "");
      setIpadMarks(String(activeItem.awarded_marks ?? 8));
      setIpadVal(null);
    } else if (domain === "heritage_htr") {
      setDiplomaticText(String(activeItem.diplomatic_text ?? ""));
      setCaighdeanText(String(activeItem.caighdean_text ?? ""));
      setHeritagePreview(null);
    }
  }, [activeItem, domain]);

  const seedMutation = useMutation({
    mutationFn: () => apiJson<Record<string, unknown>>("/api/hitl/seed-demo", { method: "POST" }),
    onSuccess: () => {
      setBanner("Demo samples seeded into stedding/ + observability_lineage.duckdb.");
      void queryClient.invalidateQueries({ queryKey: ["hitl"] });
    },
    onError: (err: Error) => setBanner(`Seed failed: ${err.message}`),
  });

  const validateMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      apiJson<Record<string, unknown>>("/api/hitl/validate", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: (data) => {
      if (domain === "ipad_exams") setIpadVal(data);
      else if (domain === "heritage_htr") {
        setHeritagePreview(data);
        if (typeof data.caighdean_text === "string") setCaighdeanText(data.caighdean_text);
      } else if (domain === "media_intel") setMediaDeltaE(data);
    },
  });

  const approveMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      apiJson<Record<string, unknown>>("/api/hitl/approve", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: (data) => {
      setBanner(`Approved ${String(data.id ?? "")} into stedding/lakehouse/hitl_reviews.duckdb.`);
      void queryClient.invalidateQueries({ queryKey: ["hitl"] });
    },
    onError: (err: Error) => setBanner(`Approval failed: ${err.message}`),
  });

  const exportQloraMutation = useMutation({
    mutationFn: () =>
      apiJson<{ output_path: string; exported_count: number }>("/api/hitl/export-qlora", {
        method: "POST",
      }),
    onSuccess: (data) => {
      setBanner(`Exported ${data.exported_count} approved HTR pairs to ${data.output_path}`);
    },
  });

  const handleApproveCurrent = React.useCallback(() => {
    if (!activeItem) return;
    if (domain === "syllabus_provenance") {
      approveMutation.mutate({
        domain: "syllabus_provenance",
        region_id: activeItem.region_id ?? `reg_${selectedIdx}`,
        subject: activeItem.subject ?? "chemistry",
        source_pdf: activeItem.source_pdf ?? "",
        page_number: activeItem.page_number ?? 1,
        kind: activeItem.kind ?? "relevant_text",
        label: activeItem.label ?? "",
        verbatim_text: activeItem.verbatim_text ?? "",
        reviewer_decision: syllabusDecision,
        reviewer_note: syllabusNote,
      });
    } else if (domain === "media_intel") {
      approveMutation.mutate({
        domain: "media_intel",
        descriptor_id: activeItem.descriptor_id ?? `med_${selectedIdx}`,
        media_class: activeItem.media_class ?? "game",
        work_slug: activeItem.work_slug ?? "hades2",
        celtic_deity: mediaDeity,
        anam_formation: mediaFormation,
        vfx_vocabulary: activeItem.vfx_vocabulary ?? "radial_burst",
        power_event: activeItem.power_event ?? "",
        palette_hex: mediaHexes.split(",").map((s) => s.trim()).filter(Boolean),
        shippable: false,
      });
    } else if (domain === "zotero") {
      approveMutation.mutate({
        domain: "zotero",
        annotation_id: activeItem.annotation_id ?? `zot_${selectedIdx}`,
        paper_name: activeItem.paper_name ?? "",
        storage_key: activeItem.storage_key ?? "",
        page_number: activeItem.page_number ?? 1,
        semantic_tag: zoteroTag,
        highlighted_text: activeItem.highlighted_text ?? "",
        author_comment: zoteroComment,
      });
    } else if (domain === "ipad_exams") {
      approveMutation.mutate({
        domain: "ipad_exams",
        script_id: activeItem.script_id ?? `ipad_${selectedIdx}`,
        subject_slug: activeItem.subject_slug ?? "chemistry",
        language_code: activeItem.language_code ?? "ga",
        question_id: activeItem.question_id ?? "Ceist 1(a)",
        edited_transcript: ipadTranscript,
        latex_steps: ipadLatex.split("\n").map((s) => s.trim()).filter(Boolean),
        chemical_equations: ipadChem.split("\n").map((s) => s.trim()).filter(Boolean),
        code_blocks: ipadCode.trim() ? [ipadCode] : [],
        awarded_marks: Number.parseFloat(ipadMarks) || 0,
        max_marks: Number(activeItem.max_marks ?? 10),
      });
    } else if (domain === "heritage_htr") {
      approveMutation.mutate({
        domain: "heritage_htr",
        item_id: activeItem.item_id ?? `htr_${selectedIdx}`,
        source_kind: activeItem.source_kind ?? "duchas",
        collection: activeItem.collection ?? "cbes",
        dialect: activeItem.dialect ?? "Connacht",
        atu_number: activeItem.atu_number ?? "",
        diplomatic_text: diplomaticText,
        caighdean_text: caighdeanText,
      });
    } else if (domain === "deep_research") {
      void apiJson("/api/hitl/deep-research/verify", {
        method: "POST",
        body: JSON.stringify({
          verification_id: activeItem.verification_id,
          source_path: activeItem.source_path,
          citation_url: activeItem.citation_url,
          link_bbox: drawnBbox ?? activeItem.bbox,
          claim_status: drClaimStatus,
          stale_term_resolution: drStaleFix,
        }),
      })
        .then(() => {
          setBanner("Approved Deep Research citation verification -> DuckDB.");
          void queryClient.invalidateQueries({ queryKey: ["hitl"] });
        })
        .catch((err) => setBanner(`Deep Research save failed: ${String(err)}`));
    } else if (domain === "apple_photos") {
      void apiJson("/api/hitl/photo-route", {
        method: "POST",
        body: JSON.stringify({
          photo_id: activeItem.photo_id,
          file_path: activeItem.file_path,
          predicted_route: activeItem.predicted_route,
          corrected_route: photoRoute,
          paperless_correspondent: photoCorrespondent,
          plate_text_raw: activeItem.plate_text_raw,
          plate_text_gold: photoPlateGold,
          crop_bbox: drawnBbox ?? activeItem.crop_bbox,
          approved_for_downstream: true,
        }),
      })
        .then(() => {
          setBanner("Approved Apple Photos routing decision -> DuckDB gate.");
          void queryClient.invalidateQueries({ queryKey: ["hitl"] });
        })
        .catch((err) => setBanner(`Apple Photos save failed: ${String(err)}`));
    }
  }, [
    activeItem,
    approveMutation,
    caighdeanText,
    diplomaticText,
    domain,
    ipadChem,
    ipadCode,
    ipadLatex,
    ipadMarks,
    ipadTranscript,
    mediaDeity,
    mediaFormation,
    mediaHexes,
    selectedIdx,
    syllabusDecision,
    syllabusNote,
    zoteroComment,
    zoteroTag,
  ]);

  React.useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName ?? "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "j" && items.length > 0) setSelectedIdx((p) => Math.min(items.length - 1, p + 1));
      else if (e.key === "k" && items.length > 0) setSelectedIdx((p) => Math.max(0, p - 1));
      else if (e.key === "a") handleApproveCurrent();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [handleApproveCurrent, items.length]);

  const counts = queueQ.data?.hitl_counts ?? {};

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div>
          <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-900">
            Stage 1 Primary: English-First Syllabus &amp; Diagram Verification
          </span>
          <h2 className="mt-1.5 text-2xl font-bold text-slate-900">
            Human-in-the-Loop (HITL) Review Studio
          </h2>
          <p className="mt-1 text-xs text-slate-600">
            Verify extracted syllabus text spans and relevant diagrams first into{" "}
            <code>stedding/lakehouse/hitl_reviews.duckdb</code>. Shortcuts:{" "}
            <kbd className="rounded bg-slate-100 px-1.5 py-0.5 font-mono">j</kbd>/
            <kbd className="rounded bg-slate-100 px-1.5 py-0.5 font-mono">k</kbd> navigate,{" "}
            <kbd className="rounded bg-slate-100 px-1.5 py-0.5 font-mono">a</kbd> approve.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/provenance"
            className="rounded-lg border border-indigo-300 bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigo-800 hover:bg-indigo-100"
          >
            ← 5-Tile Provenance View
          </Link>
          <button
            type="button"
            onClick={() => seedMutation.mutate()}
            disabled={seedMutation.isPending}
            className="rounded-lg bg-emerald-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
          >
            {seedMutation.isPending ? "Seeding…" : "Seed Demo Samples"}
          </button>
        </div>
      </header>
      <p className="cf-muted text-xs">Build: human-in-the-loop verification of extracted syllabus content before it is trusted.</p>
      <LineageStrip routeId="hitl" />

      {queueQ.isError ? (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-900">
          Failed to load HITL queue ({domain}): {queueQ.error instanceof Error ? queueQ.error.message : String(queueQ.error)}
        </div>
      ) : null}

      {banner ? (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-900">
          {banner}
        </div>
      ) : null}

      {/* Stage 1 + Stage 2 Primary Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setDomain("syllabus_provenance")}
            className={
              "rounded-lg border px-3.5 py-2 text-xs font-semibold transition " +
              (domain === "syllabus_provenance"
                ? "border-indigo-700 bg-indigo-700 text-white"
                : "border-slate-200 bg-white text-slate-700 hover:border-indigo-300")
            }
          >
            Stage 1 · Syllabus &amp; Diagram Provenance{" "}
            <span className="ml-1 rounded-full bg-black/15 px-1.5 py-0.5 text-[10px]">
              {counts.syllabus_provenance ?? 0} approved
            </span>
          </button>
          <button
            type="button"
            onClick={() => setDomain("media_intel")}
            className={
              "rounded-lg border px-3.5 py-2 text-xs font-semibold transition " +
              (domain === "media_intel"
                ? "border-indigo-700 bg-indigo-700 text-white"
                : "border-slate-200 bg-white text-slate-700 hover:border-indigo-300")
            }
          >
            Stage 2 · Optional Game Visuals (Secondary){" "}
            <span className="ml-1 rounded-full bg-black/15 px-1.5 py-0.5 text-[10px]">
              {counts.media_intel ?? 0} approved
            </span>
          </button>
        </div>

        <button
          type="button"
          onClick={() => setShowDeferredRoadmap((v) => !v)}
          className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-900 hover:bg-amber-100"
        >
          {showDeferredRoadmap ? "Hide" : "Show"} Phase 3 · Deferred HTR &amp; Zotero Roadmap
        </button>
      </div>

      {/* Stage 3 Opt-In Deferred Research Roadmap Drawer */}
      {showDeferredRoadmap ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4 space-y-3">
          <div className="text-xs text-amber-950">
            <strong>Phase 3 · Research &amp; HTR Roadmap (Opt-In / Deferred):</strong> Handwritten Text
            Recognition (English/Irish/Scottish datasets) and Zotero tertiary research are intentionally
            deferred behind Stage 1 English-first syllabus extraction accuracy. All backends remain active
            below for research prototyping.
          </div>
          <div className="flex flex-wrap gap-2">
            {(
              [
                ["ipad_exams", "iPad Handwritten LC Exams", counts.ipad_exams ?? 0],
                ["heritage_htr", "Dúchas & HiddenHeritages Seanchló HTR", counts.heritage_htr ?? 0],
                ["zotero", "Zotero Tertiary Highlights", counts.zotero ?? 0],
                ["deep_research", "Deep Research Citations", counts.deep_research ?? 0],
                ["apple_photos", "Apple Photos Triage & OCR", counts.apple_photos ?? 0],
              ] as const
            ).map(([id, label, count]) => (
              <button
                key={id}
                type="button"
                onClick={() => setDomain(id)}
                className={
                  "rounded-lg border px-3 py-1.5 text-xs font-semibold " +
                  (domain === id
                    ? "border-amber-700 bg-amber-700 text-white"
                    : "border-amber-300 bg-white text-amber-900 hover:bg-amber-100")
                }
              >
                {label} ({count} approved)
              </button>
            ))}
          </div>
        </div>
      ) : null}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Left Queue */}
        <aside className="space-y-2 rounded-2xl border border-slate-200 bg-white p-4 lg:col-span-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-600">
              Review Queue ({items.length})
            </h3>
            {queueQ.isFetching ? <span className="text-[11px] text-indigo-600">Refreshing…</span> : null}
          </div>
          <div className="max-h-[540px] space-y-2 overflow-y-auto pr-1">
            {items.map((item, idx) => {
              const title = String(
                item.label ?? item.paper_name ?? item.question_id ?? item.item_id ?? item.work_slug ?? `Item #${idx + 1}`,
              );
              const sub = String(
                item.subject
                  ? `${String(item.subject)} · p.${String(item.page_number ?? 1)} · ${String(item.kind ?? "")}`
                  : (item.semantic_tag ?? item.subject_slug ?? item.dialect ?? item.media_class ?? ""),
              );
              return (
                <button
                  key={`${domain}-${idx}`}
                  type="button"
                  onClick={() => setSelectedIdx(idx)}
                  className={
                    "w-full rounded-lg border p-3 text-left text-xs transition " +
                    (idx === selectedIdx
                      ? "border-indigo-600 bg-indigo-50/70"
                      : "border-slate-200 bg-slate-50/50 hover:border-slate-300")
                  }
                >
                  <div className="font-bold text-slate-900 line-clamp-1">{title}</div>
                  <div className="mt-0.5 text-[11px] text-slate-600">{sub}</div>
                </button>
              );
            })}
          </div>
        </aside>

        {/* Right Interactive Inspector */}
        <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 lg:col-span-8">
          {!activeItem ? (
            <p className="text-sm text-slate-500">Select an item from the queue to review.</p>
          ) : domain === "syllabus_provenance" ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-bold text-indigo-900">
                  {String(activeItem.display_name ?? activeItem.subject ?? "")} · p.
                  {String(activeItem.page_number ?? 1)} · {String(activeItem.ncca_code ?? "")}
                </span>
                <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-700">
                  {String(activeItem.kind ?? "")}
                </span>
              </div>
              <h3 className="text-lg font-bold text-slate-900">{String(activeItem.label ?? "")}</h3>
              <div className="font-mono text-xs text-slate-600">
                Source PDF: <code>{String(activeItem.source_pdf ?? "")}</code>
              </div>
              <DocumentWorkbenchCanvas
                sourcePath={String(activeItem.source_pdf ?? "")}
                pageNumber={Number(activeItem.page_number ?? 1)}
                apiBase={`${getApiBaseUrl()}/api`}
                regions={[
                  {
                    region_id: String(activeItem.region_id ?? "syl_1"),
                    label: String(activeItem.label ?? "Syllabus Region"),
                    kind: String(activeItem.kind ?? "relevant_text"),
                    bbox: (drawnBbox ??
                      (activeItem.bbox && typeof activeItem.bbox === "object"
                        ? activeItem.bbox
                        : [0.05, 0.14, 0.92, 0.48])) as
                      | [number, number, number, number]
                      | { x: number; y: number; w: number; h: number },
                    highlighted: true,
                    filtered: String(activeItem.kind ?? "") === "irrelevant_filtered",
                  },
                ]}
                onDrawBBox={(box) => {
                  setDrawnBbox(box);
                  void apiJson("/api/hitl/region", {
                    method: "POST",
                    body: JSON.stringify({
                      domain: "syllabus_provenance",
                      source_path: String(activeItem.source_pdf ?? ""),
                      page_number: Number(activeItem.page_number ?? 1),
                      bbox: box,
                      region_kind: String(activeItem.kind ?? "relevant_text"),
                      raw_ocr_text: String(activeItem.verbatim_text ?? ""),
                      edited_text: String(activeItem.verbatim_text ?? ""),
                    }),
                  })
                    .then(() => setBanner("Saved refined syllabus bounding box -> DuckDB."))
                    .catch((err) => setBanner(`Save bbox failed: ${String(err)}`));
                }}
              />
              <blockquote className="rounded-lg border-l-4 border-indigo-500 bg-slate-50 p-3 text-sm text-slate-800">
                {String(activeItem.verbatim_text ?? "")}
              </blockquote>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <label className="block text-xs font-semibold text-slate-700">
                  Reviewer Classification Gate
                  <select
                    value={syllabusDecision}
                    onChange={(e) => setSyllabusDecision(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  >
                    <option value="keep_relevant">Keep — Relevant Syllabus Text / Diagram</option>
                    <option value="confirm_filtered">Filter Out — Irrelevant Page Chrome</option>
                    <option value="flag_needs_rescan">Flag — Re-Index with Vision Ensemble</option>
                  </select>
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  Provenance / Citation Note
                  <input
                    value={syllabusNote}
                    onChange={(e) => setSyllabusNote(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                    placeholder="Confirm diagram/text relevance for BAML schema…"
                  />
                </label>
              </div>
            </div>
          ) : domain === "media_intel" ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-bold text-rose-900">
                  Secondary Visual Layer · shippable = false (Zero Pixels Persisted)
                </span>
                <span className="font-mono text-xs text-slate-600">
                  {String(activeItem.media_class ?? "game")} · {String(activeItem.work_slug ?? "")}
                </span>
              </div>
              <p className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                {String(activeItem.power_event ?? activeItem.vfx_vocabulary ?? "")}
              </p>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <label className="block text-xs font-semibold text-slate-700">
                  Celtic Deity Mapping
                  <input value={mediaDeity} onChange={(e) => setMediaDeity(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  ANAM Formation
                  <input value={mediaFormation} onChange={(e) => setMediaFormation(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  Palette Hexes
                  <input value={mediaHexes} onChange={(e) => setMediaHexes(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs" />
                </label>
              </div>
              <button
                type="button"
                onClick={() =>
                  validateMutation.mutate({
                    domain: "media_intel",
                    palette_hex: mediaHexes.split(",").map((s) => s.trim()).filter(Boolean),
                  })
                }
                className="rounded-lg border border-indigo-600 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
              >
                Compute CIE76 ΔE Against ANAM Anchors
              </button>
              {mediaDeltaE ? (
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                  Min ΔE: <strong>{String(mediaDeltaE.min_delta_e ?? "-")}</strong> · Gate Passed:{" "}
                  <strong>{String(mediaDeltaE.passed_gate ?? false)}</strong>
                </div>
              ) : null}
            </div>
          ) : domain === "zotero" ? (
            <div className="space-y-4">
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900">
                Phase 3 Deferred · Read-Only ../leabharlann/zotero/
              </span>
              <h3 className="text-lg font-bold text-slate-900">{String(activeItem.paper_name ?? "")}</h3>
              <blockquote className="rounded-lg border-l-4 border-amber-400 bg-amber-50/60 p-3 text-sm text-slate-800">
                {String(activeItem.highlighted_text ?? "")}
              </blockquote>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <label className="block text-xs font-semibold text-slate-700">
                  Semantic Tag
                  <select value={zoteroTag} onChange={(e) => setZoteroTag(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs">
                    <option value="definition">definition</option>
                    <option value="methodology">methodology</option>
                    <option value="result">result</option>
                    <option value="critique">critique</option>
                    <option value="highlight">highlight</option>
                  </select>
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  Researcher Synthesis Note
                  <input value={zoteroComment} onChange={(e) => setZoteroComment(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
                </label>
              </div>
            </div>
          ) : domain === "ipad_exams" ? (
            <div className="space-y-4">
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900">
                Dual-Layer Apple Pencil Ink · Local Unsloth Gemma 4 (:8888)
              </span>
              <DocumentWorkbenchCanvas
                imageDataUrl={
                  activeItem.layer_a_png_b64
                    ? `data:image/png;base64,${String(activeItem.layer_a_png_b64)}`
                    : undefined
                }
                overlayDataUrl={
                  activeItem.isolated_ink_png_b64
                    ? `data:image/png;base64,${String(activeItem.isolated_ink_png_b64)}`
                    : undefined
                }
                overlayLabel="Isolated Ink Layer"
                apiBase={`${getApiBaseUrl()}/api`}
                regions={
                  drawnBbox
                    ? [{ region_id: "drawn_ink", label: "Selected Ink Box", kind: "ink_annotation", bbox: drawnBbox }]
                    : []
                }
                onDrawBBox={(box) => {
                  setDrawnBbox(box);
                  void apiJson("/api/hitl/region", {
                    method: "POST",
                    body: JSON.stringify({
                      domain: "ipad_exams",
                      source_path: String(activeItem.script_id ?? "ipad_script"),
                      bbox: box,
                      region_kind: "ink_annotation",
                      raw_ocr_text: ipadTranscript,
                      edited_text: ipadTranscript,
                    }),
                  }).then(() => setBanner("Saved iPad ink bounding box to DuckDB."));
                }}
              />
              <label className="block text-xs font-semibold text-slate-700">
                Handwritten Transcript
                <textarea rows={3} value={ipadTranscript} onChange={(e) => setIpadTranscript(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 p-2 font-mono text-xs" />
              </label>
              <div className="flex flex-wrap items-center gap-3">
                <input type="number" value={ipadMarks} onChange={(e) => setIpadMarks(e.target.value)} className="w-20 rounded border border-slate-300 px-2 py-1 text-xs" />
                <button
                  type="button"
                  onClick={() =>
                    validateMutation.mutate({
                      domain: "ipad_exams",
                      subject_slug: activeItem.subject_slug ?? "chemistry",
                      language_code: activeItem.language_code ?? "ga",
                      transcript: ipadTranscript,
                      latex_steps: ipadLatex.split("\n").map((s) => s.trim()).filter(Boolean),
                      chemical_equations: ipadChem.split("\n").map((s) => s.trim()).filter(Boolean),
                      code_blocks: ipadCode.trim() ? [ipadCode] : [],
                    })
                  }
                  className="rounded-lg border border-indigo-600 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700"
                >
                  Re-Validate (SymPy / Chem / AST / Fada)
                </button>
              </div>
              {ipadVal ? (
                <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 text-[11px] text-emerald-300">
                  {JSON.stringify(ipadVal, null, 2)}
                </pre>
              ) : null}
            </div>
          ) : domain === "deep_research" ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-teal-100 px-2.5 py-0.5 text-[11px] font-semibold text-teal-900">
                  Deep Research Citation &amp; Stale-Term Verification
                </span>
                <button
                  type="button"
                  onClick={() =>
                    void apiJson<{ output_path: string; exported_count: number }>(
                      "/api/hitl/export-gold/deep_research_verified",
                      { method: "POST" },
                    ).then((r) => setBanner(`Exported ${r.exported_count} Deep Research verifications -> ${r.output_path}`))
                  }
                  className="rounded-lg border border-teal-600 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800"
                >
                  Export Verified JSONL
                </button>
              </div>
              <DocumentWorkbenchCanvas
                sourcePath={String(activeItem.source_path ?? "")}
                pageNumber={Number(activeItem.page_number ?? 1)}
                apiBase={`${getApiBaseUrl()}/api`}
                regions={[
                  {
                    region_id: String(activeItem.verification_id ?? "dr_1"),
                    label: String(activeItem.title ?? "Citation Region"),
                    kind: "citation_link",
                    bbox: (Array.isArray(activeItem.bbox)
                      ? activeItem.bbox
                      : [0.06, 0.14, 0.92, 0.42]) as [number, number, number, number],
                    highlighted: true,
                  },
                ]}
                onDrawBBox={(box) => setDrawnBbox(box)}
              />
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <label className="block text-xs font-semibold text-slate-700">
                  Claim Status
                  <select
                    value={drClaimStatus}
                    onChange={(e) => setDrClaimStatus(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  >
                    <option value="verified">Verified against official source</option>
                    <option value="needs_update">Needs update / stale reference</option>
                    <option value="unsupported">Unsupported claim</option>
                  </select>
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  Stale Term Resolution
                  <input
                    value={drStaleFix}
                    onChange={(e) => setDrStaleFix(e.target.value)}
                    placeholder="e.g. Replace MinIO with Garage S3 (:3900)"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  />
                </label>
              </div>
              <button
                type="button"
                onClick={() =>
                  void apiJson("/api/hitl/deep-research/verify", {
                    method: "POST",
                    body: JSON.stringify({
                      verification_id: activeItem.verification_id,
                      source_path: activeItem.source_path,
                      citation_url: activeItem.citation_url,
                      link_bbox: drawnBbox ?? activeItem.bbox,
                      claim_status: drClaimStatus,
                      stale_term_resolution: drStaleFix,
                    }),
                  }).then(() => {
                    setBanner("Saved Deep Research citation verification to DuckDB.");
                    void queryClient.invalidateQueries({ queryKey: ["hitl"] });
                  })
                }
                className="rounded-lg bg-teal-700 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-800"
              >
                Save Citation Verification
              </button>
            </div>
          ) : domain === "apple_photos" ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-cyan-100 px-2.5 py-0.5 text-[11px] font-semibold text-cyan-900">
                  Apple Photos Zero-Egress Triage · Paperless-NGX &amp; Plate Crop Gate
                </span>
                <button
                  type="button"
                  onClick={() =>
                    void apiJson<{ output_path: string; exported_count: number }>(
                      "/api/hitl/export-gold/apple_photos_paperless_queue",
                      { method: "POST" },
                    ).then((r) => setBanner(`Exported ${r.exported_count} approved photo routes -> ${r.output_path}`))
                  }
                  className="rounded-lg border border-cyan-600 bg-cyan-50 px-3 py-1.5 text-xs font-semibold text-cyan-800"
                >
                  Export Approved Paperless Queue
                </button>
              </div>
              <DocumentWorkbenchCanvas
                sourcePath={String(activeItem.file_path ?? "")}
                apiBase={`${getApiBaseUrl()}/api`}
                regions={[
                  {
                    region_id: String(activeItem.photo_id ?? "ph_1"),
                    label: photoRoute === "vehicle_observations" ? "Plate Crop" : "Document Quad",
                    kind: photoRoute === "vehicle_observations" ? "plate_crop" : "document_quad",
                    bbox: (drawnBbox ??
                      (Array.isArray(activeItem.crop_bbox)
                        ? activeItem.crop_bbox
                        : [0.15, 0.2, 0.85, 0.8])) as [number, number, number, number],
                    highlighted: true,
                  },
                ]}
                onDrawBBox={(box) => setDrawnBbox(box)}
              />
              <MultiModelDiffPane
                baselineLabel="Raw OCR / Plate Read"
                editedLabel="Verified Gold"
                baselineText={String(activeItem.plate_text_raw || activeItem.file_name || "")}
                editedText={photoPlateGold || String(activeItem.plate_text_gold || activeItem.file_name || "")}
                candidates={
                  Array.isArray(activeItem.candidates)
                    ? (activeItem.candidates as Array<{ model_id: string; text: string }>)
                    : []
                }
                votedWinner={votedWinner}
                onVoteComparison={(winner) => {
                  setVotedWinner(winner);
                  void apiJson("/api/hitl/compare", {
                    method: "POST",
                    body: JSON.stringify({
                      domain: "apple_photos",
                      region_id: String(activeItem.photo_id ?? ""),
                      model_a: "docling-serve",
                      model_b: "gemma4-e4b-local",
                      winner,
                    }),
                  }).then(() => setBanner(`Recorded model comparison vote (${winner}) in DuckDB.`));
                }}
              />
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <label className="block text-xs font-semibold text-slate-700">
                  Routing Destination
                  <select
                    value={photoRoute}
                    onChange={(e) => setPhotoRoute(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                  >
                    <option value="paperless_ngx">Paperless-NGX (Document Scan)</option>
                    <option value="vehicle_observations">Vehicle Observations (Plate OCR)</option>
                    <option value="archive">Personal Archive Only</option>
                    <option value="skip">Skip / Exclude</option>
                  </select>
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  Paperless Correspondent
                  <input
                    value={photoCorrespondent}
                    onChange={(e) => setPhotoCorrespondent(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                  />
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  Gold Plate Text (if vehicle)
                  <input
                    value={photoPlateGold}
                    onChange={(e) => setPhotoPlateGold(e.target.value)}
                    placeholder="e.g. 241-D-12345"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 font-mono text-xs"
                  />
                </label>
              </div>
              <button
                type="button"
                onClick={() =>
                  void apiJson("/api/hitl/photo-route", {
                    method: "POST",
                    body: JSON.stringify({
                      photo_id: activeItem.photo_id,
                      file_path: activeItem.file_path,
                      predicted_route: activeItem.predicted_route,
                      corrected_route: photoRoute,
                      paperless_correspondent: photoCorrespondent,
                      plate_text_raw: activeItem.plate_text_raw,
                      plate_text_gold: photoPlateGold,
                      crop_bbox: drawnBbox ?? activeItem.crop_bbox,
                      approved_for_downstream: true,
                    }),
                  }).then(() => {
                    setBanner("Approved Apple Photos routing decision -> DuckDB gate.");
                    void queryClient.invalidateQueries({ queryKey: ["hitl"] });
                  })
                }
                className="rounded-lg bg-cyan-700 px-4 py-2 text-xs font-semibold text-white hover:bg-cyan-800"
              >
                Approve Downstream Route
              </button>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900">
                  Seanchló HTR Workbench · {String(activeItem.source_kind ?? "duchas").toUpperCase()}
                </span>
                <button
                  type="button"
                  onClick={() => exportQloraMutation.mutate()}
                  className="rounded-lg border border-teal-600 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800"
                >
                  Export Approved QLoRA JSONL
                </button>
              </div>
              <div className="flex flex-wrap gap-1">
                {SEANCHLO_KEYS.map((ch) => (
                  <button
                    key={ch}
                    type="button"
                    onClick={() => setDiplomaticText((prev) => `${prev}${ch}`)}
                    className="rounded border border-slate-300 bg-slate-50 px-2 py-1 font-serif text-sm"
                  >
                    {ch}
                  </button>
                ))}
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <textarea rows={4} value={diplomaticText} onChange={(e) => setDiplomaticText(e.target.value)} className="w-full rounded-lg border border-slate-300 p-2 font-serif text-sm" />
                <textarea rows={4} value={caighdeanText} onChange={(e) => setCaighdeanText(e.target.value)} className="w-full rounded-lg border border-slate-300 p-2 text-sm" />
              </div>
              <MultiModelDiffPane
                baselineLabel="Diplomatic / Raw HTR"
                editedLabel="Caighdeán Oifigiúil"
                baselineText={diplomaticText}
                editedText={caighdeanText}
              />
              <button
                type="button"
                onClick={() => validateMutation.mutate({ domain: "heritage_htr", diplomatic_text: diplomaticText })}
                className="rounded-lg border border-indigo-600 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700"
              >
                Preview Caighdeán Normalisation
              </button>
              {heritagePreview ? (
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                  Seanchló chars: <strong>{String(heritagePreview.seanchlo_char_count ?? 0)}</strong>
                </div>
              ) : null}
            </div>
          )}

          {activeItem ? (
            <div className="flex items-center justify-end gap-3 border-t border-slate-100 pt-4">
              <button
                type="button"
                onClick={handleApproveCurrent}
                disabled={approveMutation.isPending}
                className="rounded-lg bg-indigo-700 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-800 disabled:opacity-50"
              >
                {approveMutation.isPending ? "Saving…" : "Approve & Persist to DuckDB (a)"}
              </button>
            </div>
          ) : null}
        </section>
      </div>
    </div>
  );
}
