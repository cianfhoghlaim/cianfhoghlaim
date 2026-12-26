import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { getApiBaseUrl } from "../copilot/agui-bridge";
import {
  ApplePencilExamCanvas,
  type CapturedStroke,
} from "../components/workbench/ApplePencilExamCanvas";
import { LineageStrip } from "../components/lineage";

interface BlankBooklet {
  booklet_id: string;
  subject_slug: string;
  exam_year: number;
  level: string;
  paper_part: string;
  language_code: string;
  sec_code: string;
  bilingual_pair_id: string;
  page_count: number;
  clean_filename: string;
  staged_path: string;
  webdav_url: string;
  partner_booklet?: {
    booklet_id: string;
    language_code: string;
    clean_filename: string;
    staged_path: string;
  } | null;
}

interface CatalogResponse {
  ok: boolean;
  blank_count: number;
  completed_count: number;
  blank_booklets: BlankBooklet[];
  completed_artefacts: Array<Record<string, unknown>>;
}

interface ZoneResponse {
  ok: boolean;
  zone: string;
  writeback_enabled: boolean;
  webdav_url: string;
  webdav_healthy: boolean;
  unsloth_gemma4_8888_healthy: boolean;
  zero_egress_enforced: boolean;
}

export function IpadExamsStudioPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const apiBase = getApiBaseUrl();
  const [subjectFilter, setSubjectFilter] = React.useState<string>("");
  const [langFilter, setLangFilter] = React.useState<string>("");
  const [selectedBookletId, setSelectedBookletId] = React.useState<string>("");
  const [pageNumber, setPageNumber] = React.useState<number>(1);
  const [strokes, setStrokes] = React.useState<CapturedStroke[]>([]);
  const [showPartner, setShowPartner] = React.useState<boolean>(false);
  const [banner, setBanner] = React.useState<string>("");
  const [edgeFallback, setEdgeFallback] = React.useState<boolean>(false);
  const [edgeNote, setEdgeNote] = React.useState<string>("");

  const zoneQ = useQuery<ZoneResponse | null>({
    queryKey: ["ipad-exams", "connection-zone"],
    queryFn: async () => {
      const res = await fetch(`${apiBase}/api/ipad-exams/connection-zone`, { credentials: "include" });
      if (!res.ok) return null;
      return (await res.json()) as ZoneResponse;
    },
  });

  const catalogQ = useQuery<CatalogResponse>({
    queryKey: ["ipad-exams", "catalog", subjectFilter, langFilter],
    queryFn: async () => {
      const p = new URLSearchParams();
      if (subjectFilter) p.set("subject", subjectFilter);
      if (langFilter) p.set("language", langFilter);
      const res = await fetch(`${apiBase}/api/ipad-exams/catalog?${p.toString()}`, {
        credentials: "include",
      });
      if (res.status === 403) {
        const edgeRes = await fetch(`/api/edge/blank-exams?${p.toString()}`);
        if (!edgeRes.ok) throw new Error(`HTTP ${res.status}`);
        const edgeData = (await edgeRes.json()) as {
          items?: Array<Record<string, unknown>>;
          note?: string;
        };
        setEdgeFallback(true);
        setEdgeNote(
          edgeData.note ??
            "Read-only public edge catalog. Connect Pangolin VPN for Apple Pencil writeback.",
        );
        const mapped: BlankBooklet[] = (edgeData.items ?? []).map((item) => {
          const r2Key = typeof item.r2_key === "string" ? item.r2_key.replace(/^\/+/, "") : "";
          const docsUrl = typeof item.oci_docs_url === "string" ? item.oci_docs_url : "";
          return {
            booklet_id: String(item.booklet_id ?? ""),
            subject_slug: String(item.subject_slug ?? ""),
            exam_year: Number(item.exam_year ?? 0),
            level: String(item.level ?? ""),
            paper_part: String(item.paper_part ?? ""),
            language_code: String(item.language_code ?? ""),
            sec_code: String(item.sec_code ?? ""),
            bilingual_pair_id: String(item.bilingual_pair_id ?? ""),
            page_count: Number(item.page_count ?? 1),
            clean_filename: String(item.clean_filename ?? ""),
            staged_path: "",
            webdav_url: r2Key ? `/edge-docs/${r2Key}` : docsUrl,
            partner_booklet: null,
          };
        });
        return {
          ok: true,
          blank_count: mapped.length,
          completed_count: 0,
          blank_booklets: mapped,
          completed_artefacts: [],
        };
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setEdgeFallback(false);
      setEdgeNote("");
      return (await res.json()) as CatalogResponse;
    },
  });

  const booklets = catalogQ.data?.blank_booklets ?? [];
  const activeBooklet =
    booklets.find((b) => b.booklet_id === selectedBookletId) ?? booklets[0] ?? null;

  // Draft recovery per booklet in localStorage
  React.useEffect(() => {
    if (!activeBooklet) return;
    setPageNumber(1);
    const saved = window.localStorage.getItem(`lc_ipad_draft:${activeBooklet.booklet_id}`);
    if (saved) {
      try {
        setStrokes(JSON.parse(saved) as CapturedStroke[]);
        return;
      } catch {
        // ignore corrupt local draft
      }
    }
    setStrokes([]);
  }, [activeBooklet?.booklet_id]);

  const handleStrokesChange = React.useCallback(
    (next: CapturedStroke[]) => {
      setStrokes(next);
      if (activeBooklet) {
        window.localStorage.setItem(`lc_ipad_draft:${activeBooklet.booklet_id}`, JSON.stringify(next));
      }
    },
    [activeBooklet],
  );

  const completeMutation = useMutation({
    mutationFn: async () => {
      if (!activeBooklet) throw new Error("No exam booklet selected");
      const res = await fetch(`${apiBase}/api/ipad-exams/complete`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          blank_path: activeBooklet.staged_path,
          subject_slug: activeBooklet.subject_slug,
          exam_year: activeBooklet.exam_year,
          language_code: activeBooklet.language_code,
          strokes,
          trigger_extract: true,
        }),
      });
      const data = (await res.json()) as Record<string, unknown>;
      if (!res.ok) throw new Error(String(data.error ?? `HTTP ${res.status}`));
      return data;
    },
    onSuccess: (data) => {
      if (activeBooklet) {
        window.localStorage.removeItem(`lc_ipad_draft:${activeBooklet.booklet_id}`);
      }
      setBanner(
        `Saved completed exam PDF (${String(data.artefact_id ?? "")}) with ${String(data.annotations_written ?? 0)} strokes -> extracted into HITL Studio.`,
      );
      void queryClient.invalidateQueries({ queryKey: ["ipad-exams"] });
    },
    onError: (err: Error) => setBanner(`Save failed: ${err.message}`),
  });

  const syncWebdavMutation = useMutation({
    mutationFn: async () => {
      const res = await fetch(`${apiBase}/api/ipad-exams/sync-and-extract`, {
        method: "POST",
        credentials: "include",
      });
      const data = (await res.json()) as Record<string, unknown>;
      if (!res.ok) throw new Error(String(data.error ?? `HTTP ${res.status}`));
      return data;
    },
    onSuccess: (data) => {
      setBanner(
        `WebDAV Sync complete: ${String(data.webdav_in_place_synced ?? 0)} in-place iPad PDFs snapshotted, ${String(data.aligned_regions_cropped ?? 0)} handwriting regions cropped.`,
      );
      void queryClient.invalidateQueries({ queryKey: ["ipad-exams"] });
    },
    onError: (err: Error) => setBanner(`WebDAV sync failed: ${err.message}`),
  });

  const isPrivateZone = Boolean(zoneQ.data?.writeback_enabled);

  return (
    <div className="space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                isPrivateZone
                  ? "bg-emerald-100 text-emerald-900"
                  : "bg-amber-100 text-amber-900"
              }`}
            >
              {isPrivateZone
                ? "Pangolin Private Tunnel Connected (bunchloch Zero-Egress Writeback Active)"
                : "Read-Only Public Edge — Connect Pangolin iPad App to Enable Apple Pencil Writeback"}
            </span>
            {zoneQ.data?.webdav_healthy && (
              <span className="rounded-full bg-sky-100 px-2.5 py-0.5 text-[11px] font-semibold text-sky-900">
                WebDAV files.cianfhoghlaim.ie Healthy
              </span>
            )}
            {zoneQ.data?.unsloth_gemma4_8888_healthy && (
              <span className="rounded-full bg-violet-100 px-2.5 py-0.5 text-[11px] font-semibold text-violet-900">
                Local Gemma 4 :8888 Online
              </span>
            )}
          </div>
          <h2 className="mt-1.5 text-xl font-bold text-slate-900">
            Leaving Certificate iPad Apple Pencil Exam Studio (Mathematics &amp; Computer Science)
          </h2>
          <p className="text-xs text-slate-600">
            Fill out staged Irish (`ga`) &amp; English (`en`) SEC fill-in booklets directly here or via{" "}
            <a
              href={zoneQ.data?.webdav_url ?? "https://files.cianfhoghlaim.ie"}
              target="_blank"
              rel="noreferrer"
              className="font-semibold text-sky-700 underline"
            >
              files.cianfhoghlaim.ie (WebDAV / iPadOS Files.app)
            </a>
            , then verify extracted handwriting crops in{" "}
            <Link to="/hitl" className="font-semibold text-emerald-700 underline">
              HITL Studio
            </Link>
            .
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => syncWebdavMutation.mutate()}
            disabled={!isPrivateZone || syncWebdavMutation.isPending}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50 disabled:opacity-40"
          >
            {syncWebdavMutation.isPending ? "Syncing WebDAV..." : "Sync WebDAV & Extract"}
          </button>
          <button
            type="button"
            onClick={() => completeMutation.mutate()}
            disabled={!isPrivateZone || !activeBooklet || strokes.length === 0 || completeMutation.isPending}
            className="rounded-xl bg-emerald-700 px-3.5 py-2 text-xs font-bold text-white hover:bg-emerald-800 disabled:opacity-40"
          >
            {completeMutation.isPending
              ? "Saving PDF & Extracting..."
              : `Finish & Save Completed PDF (${strokes.length} strokes)`}
          </button>
        </div>
      </header>
      <p className="cf-muted text-xs">Build: public blank exam catalogue; handwritten work stays in the private zone.</p>
      <LineageStrip routeId="ipad-exams" />

      {banner && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-950">
          {banner}
        </div>
      )}

      {edgeFallback && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-950 flex flex-wrap items-center justify-between gap-2">
          <span>
            <strong>Read-Only Edge Mode:</strong> Showing public blank SEC booklets from{" "}
            <code>/api/edge/blank-exams</code>. {edgeNote}
          </span>
          {activeBooklet?.webdav_url && (
            <a
              href={activeBooklet.webdav_url}
              target="_blank"
              rel="noreferrer"
              className="rounded-lg bg-amber-700 px-2.5 py-1 font-semibold text-white hover:bg-amber-800"
            >
              Open Public PDF ↗
            </a>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Left Booklet Picker */}
        <aside className="space-y-3 rounded-2xl border border-slate-200 bg-white p-3 shadow-xs lg:col-span-3">
          <div className="flex gap-2">
            <select
              value={subjectFilter}
              onChange={(e) => setSubjectFilter(e.target.value)}
              className="w-1/2 rounded-lg border border-slate-200 px-2 py-1.5 text-xs"
            >
              <option value="">All Subjects</option>
              <option value="computer_science">Computer Science (L219)</option>
              <option value="mathematics">Mathematics (L003)</option>
            </select>
            <select
              value={langFilter}
              onChange={(e) => setLangFilter(e.target.value)}
              className="w-1/2 rounded-lg border border-slate-200 px-2 py-1.5 text-xs"
            >
              <option value="">GA + EN</option>
              <option value="ga">Gaeilge (ga)</option>
              <option value="en">English (en)</option>
            </select>
          </div>

          <div className="text-[11px] font-semibold text-slate-500">
            {catalogQ.data?.blank_count ?? 0} staged booklets · {catalogQ.data?.completed_count ?? 0} completed scripts
          </div>

          <div className="max-h-[66vh] space-y-1.5 overflow-y-auto pr-1">
            {booklets.map((b) => {
              const selected = activeBooklet?.booklet_id === b.booklet_id;
              return (
                <button
                  key={b.booklet_id}
                  type="button"
                  onClick={() => setSelectedBookletId(b.booklet_id)}
                  className={`w-full rounded-xl border p-2.5 text-left text-xs transition ${
                    selected
                      ? "border-slate-900 bg-slate-900 text-white"
                      : "border-slate-200 bg-slate-50 text-slate-800 hover:bg-slate-100"
                  }`}
                >
                  <div className="flex items-center justify-between gap-1 font-bold">
                    <span>
                      {b.subject_slug === "computer_science" ? "CS" : "Maths"} {b.exam_year} ({b.level.toUpperCase()})
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                        b.language_code === "ga"
                          ? "bg-emerald-500/20 text-emerald-700"
                          : "bg-sky-500/20 text-sky-700"
                      }`}
                    >
                      {b.language_code}
                    </span>
                  </div>
                  <div className="mt-0.5 truncate font-mono text-[10px] opacity-80">
                    {b.paper_part} · {b.page_count}p · {b.sec_code || b.booklet_id}
                  </div>
                  {b.partner_booklet && (
                    <div className="mt-1 text-[10px] font-semibold text-teal-600">
                      Paired GA↔EN partner available
                    </div>
                  )}
                </button>
              );
            })}
            {booklets.length === 0 && (
              <div className="rounded-xl border border-dashed border-slate-300 p-4 text-center text-xs text-slate-500">
                No staged LC Math/CS booklets found yet. Run <code>mise run data:exams:stage-ipad</code>.
              </div>
            )}
          </div>
        </aside>

        {/* Right Apple Pencil Exam Surface */}
        <section className="space-y-3 lg:col-span-9">
          {activeBooklet ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
                <div>
                  <span className="font-bold text-slate-900">{activeBooklet.clean_filename}</span>
                  <span className="ml-2 font-mono text-[11px] text-slate-500">
                    Pair: {activeBooklet.bilingual_pair_id}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  {activeBooklet.partner_booklet && (
                    <button
                      type="button"
                      onClick={() => setShowPartner((v) => !v)}
                      className="rounded-lg border border-teal-300 bg-teal-50 px-2.5 py-1 font-semibold text-teal-900 hover:bg-teal-100"
                    >
                      {showPartner ? "Hide Parallel Partner" : `Show ${activeBooklet.partner_booklet.language_code.toUpperCase()} Parallel Page`}
                    </button>
                  )}
                  <a
                    href={activeBooklet.webdav_url}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    Open in WebDAV / Files.app
                  </a>
                </div>
              </div>

              <div className={showPartner && activeBooklet.partner_booklet ? "grid grid-cols-1 gap-3 xl:grid-cols-2" : ""}>
                <ApplePencilExamCanvas
                  sourcePath={activeBooklet.staged_path}
                  pageNumber={pageNumber}
                  pageCount={activeBooklet.page_count}
                  onPageChange={setPageNumber}
                  strokes={strokes}
                  onStrokesChange={handleStrokesChange}
                  apiBase={`${apiBase}/api`}
                />
                {showPartner && activeBooklet.partner_booklet && (
                  <div className="rounded-2xl border border-teal-200 bg-white p-3 shadow-xs">
                    <div className="mb-2 text-xs font-bold text-teal-900">
                      Parallel Reference ({activeBooklet.partner_booklet.language_code.toUpperCase()}):{" "}
                      {activeBooklet.partner_booklet.clean_filename} (p.{pageNumber})
                    </div>
                    <img
                      src={`${apiBase}/api/render/page?path=${encodeURIComponent(activeBooklet.partner_booklet.staged_path)}&page=${pageNumber}&dpi=150`}
                      alt="Parallel bilingual exam page"
                      className="w-full rounded border border-slate-200"
                    />
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
              Select a Leaving Certificate Mathematics or Computer Science booklet on the left to start filling it out with Apple Pencil.
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
