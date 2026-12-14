import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as React from "react";

import { getApiBaseUrl } from "../copilot/agui-bridge";

type HitlDomain = "zotero" | "ipad_exams" | "heritage_htr" | "media_intel";

interface QueueResponse {
  domain: HitlDomain;
  items: Array<Record<string, unknown>>;
  hitl_counts?: Record<string, number>;
}

const SEANCHLO_KEYS = [
  "ḃ",
  "ċ",
  "ḋ",
  "ḟ",
  "ġ",
  "ṁ",
  "ṗ",
  "ṡ",
  "ṫ",
  "⁊",
  "á",
  "é",
  "í",
  "ó",
  "ú",
];

async function apiJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  const data = (await res.json()) as T & { error?: string };
  if (!res.ok) {
    throw new Error(data.error ?? `HTTP ${res.status}`);
  }
  return data;
}

export function HitlStudioPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const [domain, setDomain] = React.useState<HitlDomain>("ipad_exams");
  const [selectedIdx, setSelectedIdx] = React.useState<number>(0);
  const [banner, setBanner] = React.useState<string>("");

  // Editable form states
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

  const [mediaDeity, setMediaDeity] = React.useState("Lugh");
  const [mediaFormation, setMediaFormation] = React.useState("KineticSwarm");
  const [mediaHexes, setMediaHexes] = React.useState("#2DD4BF, #F59E0B");
  const [mediaDeltaE, setMediaDeltaE] = React.useState<Record<string, unknown> | null>(null);

  const queueQ = useQuery<QueueResponse>({
    queryKey: ["hitl", "queue", domain],
    queryFn: () => apiJson<QueueResponse>(`/api/hitl/queue/${domain}?limit=20`),
  });

  const items = queueQ.data?.items ?? [];
  const activeItem = items[selectedIdx] ?? items[0] ?? null;

  // Sync editor fields when switching domain or active item
  React.useEffect(() => {
    setSelectedIdx(0);
    setIpadVal(null);
    setHeritagePreview(null);
    setMediaDeltaE(null);
  }, [domain]);

  React.useEffect(() => {
    if (!activeItem) return;
    if (domain === "zotero") {
      setZoteroTag(String(activeItem.semantic_tag ?? "highlight"));
      setZoteroComment(String(activeItem.author_comment ?? ""));
    } else if (domain === "ipad_exams") {
      setIpadTranscript(String(activeItem.handwritten_transcript ?? ""));
      setIpadLatex(
        Array.isArray(activeItem.latex_steps)
          ? (activeItem.latex_steps as string[]).join("\n")
          : "",
      );
      setIpadChem(
        Array.isArray(activeItem.chemical_equations)
          ? (activeItem.chemical_equations as string[]).join("\n")
          : "",
      );
      setIpadCode(
        Array.isArray(activeItem.code_blocks)
          ? (activeItem.code_blocks as string[]).join("\n")
          : "",
      );
      setIpadMarks(String(activeItem.awarded_marks ?? 8));
      setIpadVal(null);
    } else if (domain === "heritage_htr") {
      setDiplomaticText(String(activeItem.diplomatic_text ?? ""));
      setCaighdeanText(String(activeItem.caighdean_text ?? ""));
      setHeritagePreview(null);
    } else if (domain === "media_intel") {
      setMediaDeity(String(activeItem.celtic_deity ?? "Lugh"));
      setMediaFormation(String(activeItem.anam_formation ?? "KineticSwarm"));
      const hexArr = Array.isArray(activeItem.palette_hex)
        ? (activeItem.palette_hex as string[])
        : ["#2DD4BF", "#F59E0B"];
      setMediaHexes(hexArr.join(", "));
      setMediaDeltaE(null);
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
    if (domain === "zotero") {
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
    zoteroComment,
    zoteroTag,
  ]);

  // Keyboard shortcuts: j (next), k (prev), a (approve) when outside inputs
  React.useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName ?? "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "j" && items.length > 0) {
        setSelectedIdx((prev) => Math.min(items.length - 1, prev + 1));
      } else if (e.key === "k" && items.length > 0) {
        setSelectedIdx((prev) => Math.max(0, prev - 1));
      } else if (e.key === "a") {
        handleApproveCurrent();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [handleApproveCurrent, items.length]);

  const counts = queueQ.data?.hitl_counts ?? {};

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Human-in-the-Loop (HITL) Review Studio
          </h2>
          <p className="mt-1 text-xs text-slate-600">
            Verify &amp; approve multimodal extractions into{" "}
            <code>stedding/lakehouse/hitl_reviews.duckdb</code>. Shortcuts:{" "}
            <kbd className="rounded bg-slate-100 px-1.5 py-0.5 font-mono">j</kbd>/
            <kbd className="rounded bg-slate-100 px-1.5 py-0.5 font-mono">k</kbd> navigate,{" "}
            <kbd className="rounded bg-slate-100 px-1.5 py-0.5 font-mono">a</kbd> approve.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => seedMutation.mutate()}
            disabled={seedMutation.isPending}
            className="rounded-lg bg-emerald-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
          >
            {seedMutation.isPending ? "Seeding…" : "Seed Demo Samples"}
          </button>
          <a
            href="http://localhost:2718"
            target="_blank"
            rel="noreferrer"
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Open Marimo Workbench ↗
          </a>
        </div>
      </header>

      {banner ? (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-900">
          {banner}
        </div>
      ) : null}

      <div className="flex flex-wrap gap-2">
        {(
          [
            ["zotero", "1. Zotero Highlights", counts.zotero ?? 0],
            ["ipad_exams", "2. iPad Bilingual LC Exams", counts.ipad_exams ?? 0],
            ["heritage_htr", "3. Dúchas & HiddenHeritages HTR", counts.heritage_htr ?? 0],
            ["media_intel", "4. Zero-Pixel Media & ANAM", counts.media_intel ?? 0],
          ] as const
        ).map(([id, label, count]) => (
          <button
            key={id}
            type="button"
            onClick={() => setDomain(id)}
            className={
              "rounded-lg border px-3.5 py-2 text-xs font-semibold transition " +
              (domain === id
                ? "border-indigo-600 bg-indigo-600 text-white"
                : "border-slate-200 bg-white text-slate-700 hover:border-indigo-300")
            }
          >
            {label}{" "}
            <span className="ml-1 rounded-full bg-black/10 px-1.5 py-0.5 text-[10px]">
              {count} approved
            </span>
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Left Queue */}
        <aside className="space-y-2 rounded-xl border border-slate-200 bg-white p-4 lg:col-span-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Review Queue ({items.length})
            </h3>
            {queueQ.isFetching ? (
              <span className="text-[11px] text-indigo-600">Refreshing…</span>
            ) : null}
          </div>
          <div className="max-h-[560px] space-y-2 overflow-y-auto pr-1">
            {items.map((item, idx) => {
              const title = String(
                item.paper_name ??
                  item.question_id ??
                  item.item_id ??
                  item.work_slug ??
                  `Item #${idx + 1}`,
              );
              const sub = String(
                item.semantic_tag ??
                  item.subject_slug ??
                  item.dialect ??
                  item.media_class ??
                  "",
              );
              return (
                <button
                  key={`${domain}-${idx}`}
                  type="button"
                  onClick={() => setSelectedIdx(idx)}
                  className={
                    "w-full rounded-lg border p-3 text-left text-xs transition " +
                    (idx === selectedIdx
                      ? "border-indigo-500 bg-indigo-50/70"
                      : "border-slate-200 bg-slate-50/50 hover:border-slate-300")
                  }
                >
                  <div className="font-bold text-slate-900 line-clamp-1">{title}</div>
                  <div className="mt-0.5 text-[11px] text-slate-500">{sub}</div>
                </button>
              );
            })}
            {items.length === 0 ? (
              <p className="text-xs text-slate-500">
                No items queued. Click <strong>Seed Demo Samples</strong> above.
              </p>
            ) : null}
          </div>
        </aside>

        {/* Right Interactive Inspector */}
        <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 lg:col-span-8">
          {!activeItem ? (
            <p className="text-sm text-slate-500">Select an item from the queue to review.</p>
          ) : domain === "zotero" ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900">
                  Read-Only Source: ../leabharlann/zotero/ (Zero Mutations)
                </span>
                <span className="font-mono text-xs text-slate-500">
                  Page {String(activeItem.page_number ?? 1)} · Key{" "}
                  {String(activeItem.storage_key ?? "-")}
                </span>
              </div>
              <h3 className="text-lg font-bold text-slate-900">
                {String(activeItem.paper_name ?? "")}
              </h3>
              <blockquote className="rounded-lg border-l-4 border-amber-400 bg-amber-50/60 p-3 text-sm text-slate-800">
                {String(activeItem.highlighted_text ?? "")}
              </blockquote>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <label className="block text-xs font-semibold text-slate-700">
                  Semantic Tag
                  <select
                    value={zoteroTag}
                    onChange={(e) => setZoteroTag(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  >
                    <option value="definition">definition</option>
                    <option value="methodology">methodology</option>
                    <option value="result">result</option>
                    <option value="critique">critique</option>
                    <option value="citation">citation</option>
                    <option value="highlight">highlight</option>
                  </select>
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  Researcher Synthesis Note
                  <input
                    value={zoteroComment}
                    onChange={(e) => setZoteroComment(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                    placeholder="Add cross-paper synthesis comment…"
                  />
                </label>
              </div>
            </div>
          ) : domain === "ipad_exams" ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-900">
                  Zero-Egress Local Unsloth Gemma 4 (:8888) · Bilingual{" "}
                  {String(activeItem.language_code ?? "ga").toUpperCase()}
                </span>
                <span className="text-xs font-semibold text-slate-600">
                  {String(activeItem.subject_slug ?? "chemistry")} ·{" "}
                  {String(activeItem.question_id ?? "Q1(a)")}
                </span>
              </div>

              {activeItem.layer_a_png_b64 || activeItem.layer_b_png_b64 ? (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div className="rounded-lg border border-slate-200 p-2">
                    <div className="mb-1 text-[11px] font-bold text-slate-600">
                      Layer A — Printed Exam Stem
                    </div>
                    {activeItem.layer_a_png_b64 ? (
                      <img
                        src={`data:image/png;base64,${String(activeItem.layer_a_png_b64)}`}
                        alt="Layer A printed stem"
                        className="max-h-56 w-full rounded object-contain bg-slate-50"
                      />
                    ) : null}
                  </div>
                  <div className="rounded-lg border border-indigo-200 p-2">
                    <div className="mb-1 text-[11px] font-bold text-indigo-700">
                      Layer B — Isolated iPad Handwritten Ink
                    </div>
                    {activeItem.layer_b_png_b64 ? (
                      <img
                        src={`data:image/png;base64,${String(activeItem.layer_b_png_b64)}`}
                        alt="Layer B isolated ink"
                        className="max-h-56 w-full rounded object-contain bg-indigo-50/40"
                      />
                    ) : null}
                  </div>
                </div>
              ) : null}

              <label className="block text-xs font-semibold text-slate-700">
                Handwritten Transcript (NFC Irish Fadas Preserved)
                <textarea
                  rows={3}
                  value={ipadTranscript}
                  onChange={(e) => setIpadTranscript(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 p-2 font-mono text-xs"
                />
              </label>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <label className="block text-xs font-semibold text-slate-700">
                  LaTeX / Algebra Steps (1 per line)
                  <textarea
                    rows={2}
                    value={ipadLatex}
                    onChange={(e) => setIpadLatex(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 p-2 font-mono text-xs"
                  />
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  Chemical Equations (1 per line)
                  <textarea
                    rows={2}
                    value={ipadChem}
                    onChange={(e) => setIpadChem(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 p-2 font-mono text-xs"
                  />
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  Python Code Block (LC CS)
                  <textarea
                    rows={2}
                    value={ipadCode}
                    onChange={(e) => setIpadCode(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 p-2 font-mono text-xs"
                  />
                </label>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <label className="flex items-center gap-2 text-xs font-semibold text-slate-700">
                  Awarded Marks:
                  <input
                    type="number"
                    value={ipadMarks}
                    onChange={(e) => setIpadMarks(e.target.value)}
                    className="w-20 rounded border border-slate-300 px-2 py-1 text-xs"
                  />
                  / {String(activeItem.max_marks ?? 10)}
                </label>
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
                  className="rounded-lg border border-indigo-600 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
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
          ) : domain === "heritage_htr" ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-teal-100 px-2.5 py-0.5 text-[11px] font-semibold text-teal-900">
                  {String(activeItem.source_kind ?? "duchas").toUpperCase()} ·{" "}
                  {String(activeItem.dialect ?? "Connacht")} · ATU{" "}
                  {String(activeItem.atu_number ?? "n/a")}
                </span>
                <button
                  type="button"
                  onClick={() => exportQloraMutation.mutate()}
                  className="rounded-lg border border-teal-600 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800 hover:bg-teal-100"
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
                    className="rounded border border-slate-300 bg-slate-50 px-2 py-1 font-serif text-sm hover:bg-indigo-50"
                    title={`Insert ${ch}`}
                  >
                    {ch}
                  </button>
                ))}
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <label className="block text-xs font-semibold text-slate-700">
                  Diplomatic Seanchló Transcription
                  <textarea
                    rows={4}
                    value={diplomaticText}
                    onChange={(e) => setDiplomaticText(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 p-2 font-serif text-sm"
                  />
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  An Caighdeán Oifigiúil Normalisation
                  <textarea
                    rows={4}
                    value={caighdeanText}
                    onChange={(e) => setCaighdeanText(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 p-2 text-sm"
                  />
                </label>
              </div>

              <button
                type="button"
                onClick={() =>
                  validateMutation.mutate({
                    domain: "heritage_htr",
                    diplomatic_text: diplomaticText,
                  })
                }
                className="rounded-lg border border-indigo-600 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
              >
                Preview Caighdeán Normalisation
              </button>

              {heritagePreview ? (
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                  Seanchló chars detected:{" "}
                  <strong>{String(heritagePreview.seanchlo_char_count ?? 0)}</strong> · Changed:{" "}
                  <strong>{String(heritagePreview.changed ?? false)}</strong>
                </div>
              ) : null}
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-bold text-rose-900">
                  CRRA / S.I. 567/2021 Gate: shippable = false (Zero Pixels Persisted)
                </span>
                <span className="font-mono text-xs text-slate-500">
                  {String(activeItem.media_class ?? "game")} · {String(activeItem.work_slug ?? "")}
                </span>
              </div>
              <p className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                {String(activeItem.power_event ?? activeItem.vfx_vocabulary ?? "")}
              </p>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <label className="block text-xs font-semibold text-slate-700">
                  Celtic Deity Mapping
                  <input
                    value={mediaDeity}
                    onChange={(e) => setMediaDeity(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  />
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  ANAM Formation
                  <input
                    value={mediaFormation}
                    onChange={(e) => setMediaFormation(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  />
                </label>
                <label className="block text-xs font-semibold text-slate-700">
                  Palette Hexes (vs #2DD4BF / #F59E0B)
                  <input
                    value={mediaHexes}
                    onChange={(e) => setMediaHexes(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs"
                  />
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
          )}

          {activeItem ? (
            <div className="flex items-center justify-end gap-3 border-t border-slate-100 pt-4">
              <button
                type="button"
                onClick={handleApproveCurrent}
                disabled={approveMutation.isPending}
                className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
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
