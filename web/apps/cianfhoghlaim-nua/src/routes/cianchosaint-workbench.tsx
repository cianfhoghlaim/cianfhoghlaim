/**
 * Full-Screen Standalone CIANCHOSAINT Photo/Plate/Civic-Defect HITL Workbench & All-Ulster Geospatial Map.
 *
 * Route: `/cianchosaint-workbench` (Zone B local zero-egress operator mode).
 * Features:
 *   1. 3-Pane Photo, License-Plate & Civic-Defect Triage Studio (all 9,057 photos in `/Users/cianmacandeisigh/Documents/iphone`,
 *      filmstrip overview pane, keyboard <-/-> cycling, high-DPI .HEIC bbox canvas, Local Unsloth Studio Gemma 4 (:8888)
 *      + Apple Vision OCR analysis, plate confirmation, arbitrary custom tags, and non-auto-submitting council/utility report drafter).
 *   2. All-Ulster (9-County NI + ROI) Cross-Border MapLibre GL JS Map & A21 Bangor Road (Conlig, 10 Dec 2026) Investigator Case Study.
 *   3. NI & ROI Policing, Road-Safety & Municipal Reporting PDF Corpus Inspector.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { RoadRiskHitlPanel, type RoadRiskCellSummary } from "../components/cianchosaint/RoadRiskHitlPanel";
import { UlsterGeospatialMap, type H3RiskCellOverlay, type UlsterGeoBundle } from "../components/cianchosaint/UlsterGeospatialMap";

/** Representative offline H3_HEXAGON risk cells matching `ducklake_schemas.py` (zero PII). */
const OFFLINE_H3_RISK_CELLS: Array<RoadRiskCellSummary & { lat: number; lon: number; label: string }> = [
  {
    cellId: "fb_r9_3020_-485",
    label: "N59 Recess Corridor, Co. Galway (IE · EPSG:2157)",
    jurisdiction: "IE",
    lat: 53.4712,
    lon: -9.7341,
    score: 0.502,
    riskBand: "HIGH",
    entityScope: "H3_HEXAGON",
    ingestMode: "batch_duckdb_fallback",
    signalPhasingMode: "ROI_DIRECT_RED_TO_GREEN",
    structuralMaskApplied: false,
    factors: {
      exposureNorm: 0.55,
      kinematicOverrunNorm: 0.72,
      disruptionNorm: 0.35,
      temporalCohortNorm: 0.65,
      hospitalIsolationNorm: 0.71,
    },
  },
  {
    cellId: "fb_r9_3085_-283",
    label: "A21 Bangor Rd / Conlig, Co. Down (NI · EPSG:29903)",
    jurisdiction: "NI",
    lat: 54.614,
    lon: -5.68,
    score: 0.665,
    riskBand: "CRITICAL",
    entityScope: "H3_HEXAGON",
    ingestMode: "batch_duckdb_fallback",
    signalPhasingMode: "UK_NI_RED_AMBER_2S",
    structuralMaskApplied: false,
    factors: {
      exposureNorm: 0.68,
      kinematicOverrunNorm: 0.84,
      disruptionNorm: 0.6,
      temporalCohortNorm: 0.8,
      hospitalIsolationNorm: 0.49,
    },
  },
  {
    cellId: "fb_r9_2921_-15",
    label: "M25 J22 Bridge Slip Road (ENG · EPSG:27700)",
    jurisdiction: "ENG",
    lat: 51.72,
    lon: -0.29,
    score: 0.629,
    riskBand: "HIGH",
    entityScope: "H3_HEXAGON",
    ingestMode: "batch_duckdb_fallback",
    signalPhasingMode: "UK_NI_RED_AMBER_2S",
    structuralMaskApplied: true,
    factors: {
      exposureNorm: 0.9,
      kinematicOverrunNorm: 0.78,
      disruptionNorm: 0.82,
      temporalCohortNorm: 0.55,
      hospitalIsolationNorm: 0.31,
    },
  },
];

function resolveInitialTab(): "triage" | "ulster_map" | "pdfs" {
  if (typeof window === "undefined") return "triage";
  const tab = new URLSearchParams(window.location.search).get("tab");
  if (tab === "ulster_map" || tab === "pdfs" || tab === "triage") return tab;
  return "triage";
}
import { DocumentWorkbenchCanvas, type WorkbenchRegion } from "../components/workbench/DocumentWorkbenchCanvas";
import { LineageStrip } from "../components/lineage";
import { getApiBaseUrl } from "../copilot/agui-bridge";

interface PhotoItem {
  media_id: string;
  primary_filename: string;
  primary_uri: string;
  file_path: string;
  primary_ext: string;
  triage_kind: string;
  is_optical_camera_capture: boolean;
  is_screenshot: boolean;
  has_gps: boolean;
  capture_timestamp_utc: string;
  latitude: number | null;
  longitude: number | null;
  city_partition: string;
  micro_corridor_slug: string;
  posted_speed_limit_kmh: number | null;
  locality_hint: string;
  jurisdiction_code: string;
  target_police_force: string;
  solar_lighting_phase: string;
  solar_elevation_deg: number | null;
  ev100_estimated: number | null;
  zoom_tier: string | null;
  camera_model: string | null;
  plate_text_raw: string | null;
  plate_text_confirmed: string | null;
  plate_format: string;
  plate_status: string;
  plate_bbox: { x_min: number; y_min: number; x_max: number; y_max: number } | null;
  custom_tags: string[];
  civic_defect_types: string[];
  drawn_bboxes: Array<{ label: string; kind: string; bbox: [number, number, number, number] }>;
  vlm_model_used: string | null;
  vlm_analysis: Record<string, unknown> | null;
  reviewer_note: string;
  reviewed_at_utc: string | null;
}

interface PhotoQueueResponse {
  total_catalog_photos: number;
  filtered_total: number;
  annotated_count: number;
  civic_draft_count: number;
  offset: number;
  limit: number;
  city_counts: Record<string, number>;
  tag_counts: Record<string, number>;
  preset_tags: Array<{ tag: string; category: string; label: string }>;
  unsloth_status: {
    online: boolean;
    base_url: string;
    active_vision_model: string;
    loaded_models: string[];
    fallback_note?: string;
  };
  items: PhotoItem[];
}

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

export function CianchosaintWorkbenchPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = React.useState<"triage" | "ulster_map" | "pdfs">(resolveInitialTab);
  const [selectedH3CellId, setSelectedH3CellId] = React.useState<string>("fb_r9_3085_-283");

  // Photo Triage Filters & Selection
  const [cityFilter, setCityFilter] = React.useState("all");
  const [opticalOnly, setOpticalOnly] = React.useState(false);
  const [hasPlateOnly, setHasPlateOnly] = React.useState(false);
  const [reviewStatus, setReviewStatus] = React.useState("all");
  const [tagFilter, setTagFilter] = React.useState("all");
  const [searchQuery, setSearchQuery] = React.useState("");
  const [offset, setOffset] = React.useState(0);
  const [selectedIdx, setSelectedIdx] = React.useState(0);
  const [autoAnalyzeOnStep, setAutoAnalyzeOnStep] = React.useState(false);

  // Active Photo Editor State
  const [plateInput, setPlateInput] = React.useState("");
  const [plateStatus, setPlateStatus] = React.useState("CONFIRMED");
  const [tags, setTags] = React.useState<string[]>([]);
  const [customTagDraft, setCustomTagDraft] = React.useState("");
  const [reviewerNote, setReviewerNote] = React.useState("");
  const [drawnBoxes, setDrawnBoxes] = React.useState<Array<{ label: string; kind: string; bbox: [number, number, number, number] }>>([]);
  const [selectedDefectType, setSelectedDefectType] = React.useState("TORN_OPEN_ELECTRICITY_BOX");
  const [banner, setBanner] = React.useState("");
  const [latestVlmResult, setLatestVlmResult] = React.useState<Record<string, unknown> | null>(null);
  const [latestCivicDraft, setLatestCivicDraft] = React.useState<Record<string, unknown> | null>(null);

  // Ulster Map Filters
  const [corridorId, setCorridorId] = React.useState("a21_bangor_road_conlig");
  const [bufferM, setBufferM] = React.useState(2000);
  const [duskOnly, setDuskOnly] = React.useState(false);

  // Policing PDF Inspector
  const [selectedPdfIdx, setSelectedPdfIdx] = React.useState(0);

  const queueQ = useQuery<PhotoQueueResponse>({
    queryKey: ["cianchosaint-wb", "photos", cityFilter, opticalOnly, hasPlateOnly, reviewStatus, tagFilter, searchQuery, offset],
    queryFn: () => {
      const p = new URLSearchParams();
      if (cityFilter !== "all") p.set("city", cityFilter);
      if (opticalOnly) p.set("optical_only", "true");
      if (hasPlateOnly) p.set("has_plate_only", "true");
      if (reviewStatus !== "all") p.set("review_status", reviewStatus);
      if (tagFilter !== "all") p.set("tag", tagFilter);
      if (searchQuery.trim()) p.set("search", searchQuery.trim());
      p.set("limit", "48");
      p.set("offset", String(offset));
      return apiJson<PhotoQueueResponse>(`/api/sruth/cianchosaint/photos?${p.toString()}`);
    },
  });

  const geoQ = useQuery<UlsterGeoBundle>({
    queryKey: ["cianchosaint-wb", "ulster-geo", corridorId, bufferM, duskOnly],
    queryFn: () =>
      apiJson<UlsterGeoBundle>(
        `/api/sruth/cianchosaint/ulster-geospatial?corridor_id=${encodeURIComponent(corridorId)}&buffer_m=${bufferM}&dusk_window_only=${duskOnly}`,
      ),
    enabled: activeTab === "ulster_map",
  });

  const pdfsQ = useQuery<{ items: Array<Record<string, unknown>> }>({
    queryKey: ["cianchosaint-wb", "policing-pdfs"],
    queryFn: () => apiJson<{ items: Array<Record<string, unknown>> }>("/api/sruth/cianchosaint/policing-pdfs"),
    enabled: activeTab === "pdfs",
  });

  const items = queueQ.data?.items ?? [];
  const activePhoto = items[selectedIdx] ?? items[0] ?? null;

  React.useEffect(() => {
    if (!activePhoto) return;
    setPlateInput(activePhoto.plate_text_confirmed ?? activePhoto.plate_text_raw ?? "");
    setPlateStatus(activePhoto.plate_status === "UNREVIEWED" ? "CONFIRMED" : activePhoto.plate_status);
    setTags(activePhoto.custom_tags ?? []);
    setReviewerNote(activePhoto.reviewer_note ?? "");
    setDrawnBoxes(activePhoto.drawn_bboxes ?? []);
    setLatestVlmResult(activePhoto.vlm_analysis);
    setLatestCivicDraft(null);
  }, [activePhoto?.media_id]);

  const analyzeMut = useMutation({
    mutationFn: (photo: PhotoItem) =>
      apiJson<Record<string, unknown>>("/api/sruth/cianchosaint/photos/analyze", {
        method: "POST",
        body: JSON.stringify({
          media_id: photo.media_id,
          file_path: photo.file_path,
          prefer_unsloth_vlm: true,
          run_apple_vision: true,
        }),
      }),
    onSuccess: (data) => {
      setLatestVlmResult(data);
      if (typeof data.suggested_plate_raw === "string" && data.suggested_plate_raw && !plateInput) {
        setPlateInput(data.suggested_plate_raw);
      }
      const newTags = Array.isArray(data.suggested_tags) ? (data.suggested_tags as string[]) : [];
      if (newTags.length > 0) {
        setTags((prev) => Array.from(new Set([...prev, ...newTags])));
      }
      setBanner(
        data.unsloth_vlm_used
          ? `Local Unsloth VLM (${String(data.vlm_model_used)}) + Apple Vision analyzed photo.`
          : `Apple Vision OCR complete (${String(data.apple_vision_box_count)} boxes); Unsloth :8888 offline.`,
      );
    },
    onError: (err: Error) => setBanner(`Analyze error: ${err.message}`),
  });

  const saveMut = useMutation({
    mutationFn: (advanceNext: boolean) => {
      if (!activePhoto) throw new Error("No active photo");
      return apiJson<Record<string, unknown>>("/api/sruth/cianchosaint/photos/annotate", {
        method: "POST",
        body: JSON.stringify({
          media_id: activePhoto.media_id,
          plate_text_confirmed: plateInput.trim() || null,
          plate_status: plateInput.trim() ? plateStatus : "NO_PLATE",
          custom_tags: tags,
          drawn_bboxes: drawnBoxes,
          reviewer_note: reviewerNote,
          vlm_model_used: latestVlmResult?.vlm_model_used ?? null,
          vlm_analysis: latestVlmResult ?? null,
        }),
      }).then((res) => ({ res, advanceNext }));
    },
    onSuccess: ({ res, advanceNext }) => {
      setBanner(`Saved to DuckDB + LanceDB (${String(res.primary_filename)} · tags=${JSON.stringify(res.custom_tags)}).`);
      void queryClient.invalidateQueries({ queryKey: ["cianchosaint-wb", "photos"] });
      if (advanceNext && selectedIdx + 1 < items.length) {
        setSelectedIdx((i) => i + 1);
      }
    },
    onError: (err: Error) => setBanner(`Save failed: ${err.message}`),
  });

  const civicDraftMut = useMutation({
    mutationFn: () => {
      if (!activePhoto) throw new Error("No active photo");
      return apiJson<Record<string, unknown>>("/api/sruth/cianchosaint/civic-report/draft", {
        method: "POST",
        body: JSON.stringify({
          media_id: activePhoto.media_id,
          defect_type: selectedDefectType,
          reviewer_note: reviewerNote,
        }),
      });
    },
    onSuccess: (data) => {
      setLatestCivicDraft(data);
      setBanner(`Drafted non-auto-submitting report for ${String(data.authority_name)} -> ${String(data.saved_markdown_path)}`);
    },
    onError: (err: Error) => setBanner(`Civic draft failed: ${err.message}`),
  });

  // Keyboard shortcuts (<- / -> to step across photos when not typing in an input)
  React.useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (activeTab !== "triage") return;
      const target = e.target as HTMLElement | null;
      if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
      if (e.key === "ArrowRight" || e.key === "j") {
        setSelectedIdx((i) => Math.min(Math.max(items.length - 1, 0), i + 1));
      } else if (e.key === "ArrowLeft" || e.key === "k") {
        setSelectedIdx((i) => Math.max(0, i - 1));
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [activeTab, items.length]);

  React.useEffect(() => {
    if (autoAnalyzeOnStep && activePhoto && !activePhoto.vlm_analysis) {
      analyzeMut.mutate(activePhoto);
    }
  }, [activePhoto?.media_id, autoAnalyzeOnStep]);

  function toggleTag(t: string) {
    setTags((prev) => (prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t]));
  }

  function addCustomTag() {
    const clean = customTagDraft.trim().toLowerCase().replace(/\s+/g, "_");
    if (!clean) return;
    setTags((prev) => (prev.includes(clean) ? prev : [...prev, clean]));
    setCustomTagDraft("");
  }

  const canvasRegions: WorkbenchRegion[] = React.useMemo(() => {
    const out: WorkbenchRegion[] = [];
    if (activePhoto?.plate_bbox) {
      const b = activePhoto.plate_bbox;
      out.push({
        region_id: "ocr_plate",
        label: `OCR Plate: ${activePhoto.plate_text_raw ?? ""}`,
        kind: "plate_crop",
        bbox: [b.x_min, b.y_min, b.x_max, b.y_max],
        highlighted: true,
      });
    }
    drawnBoxes.forEach((db, idx) => {
      out.push({
        region_id: `drawn_${idx}`,
        label: db.label,
        kind: db.kind,
        bbox: db.bbox,
        highlighted: true,
      });
    });
    return out;
  }, [activePhoto?.plate_bbox, activePhoto?.plate_text_raw, drawnBoxes]);

  const unsloth = queueQ.data?.unsloth_status;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Standalone Top Operator Bar */}
      <header className="sticky top-0 z-30 flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 bg-slate-950/95 px-4 py-2.5 backdrop-blur">
        <div className="flex items-center gap-3">
          <span className="rounded-md bg-rose-600/20 px-2.5 py-1 text-xs font-bold text-rose-300 ring-1 ring-rose-500/40">
            CIANCHOSAINT · ZONE B ZERO-EGRESS
          </span>
          <h1 className="text-sm font-bold text-white">
            Photo, License-Plate, Civic-Defect &amp; Ulster Geospatial Workbench
          </h1>
          <Link
            to="/cianchosaint"
            className="rounded border border-slate-700 px-2 py-0.5 text-[11px] text-slate-400 hover:text-white"
          >
            ← Back to Two-Zone Hub
          </Link>
        </div>

        {/* Workspace Tabs */}
        <div className="flex items-center gap-1.5">
          {[
            ["triage", `1. Photo & Civic Triage (${queueQ.data?.total_catalog_photos ?? 0})`],
            ["ulster_map", "2. All-Ulster Map & A21 Conlig Case Study"],
            ["pdfs", "3. NI/ROI Policing PDF Corpus"],
          ].map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setActiveTab(id as "triage" | "ulster_map" | "pdfs")}
              className={
                "rounded-lg px-3 py-1.5 text-xs font-semibold transition " +
                (activeTab === id
                  ? "bg-cyan-600 text-white"
                  : "bg-slate-900 text-slate-300 hover:bg-slate-800")
              }
            >
              {label}
            </button>
          ))}
        </div>

        {/* Local Unsloth Studio VLM Status Pill */}
        <div className="flex items-center gap-2 text-[11px]">
          <span
            className={
              "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 font-semibold " +
              (unsloth?.online
                ? "bg-emerald-950 text-emerald-300 ring-1 ring-emerald-500/40"
                : "bg-amber-950 text-amber-300 ring-1 ring-amber-500/40")
            }
          >
            <span className={`h-2 w-2 rounded-full ${unsloth?.online ? "bg-emerald-400" : "bg-amber-400"}`} />
            Unsloth VLM (:8888): {unsloth?.online ? unsloth.active_vision_model : "Offline (Vision OCR Active)"}
          </span>
        </div>
      </header>

      <div className="px-4 pt-3">
        <LineageStrip routeId="cianchosaint-workbench" />
      </div>

      {banner && (
        <div className="flex items-center justify-between border-b border-cyan-800/60 bg-cyan-950/60 px-4 py-1.5 text-xs text-cyan-200">
          <span>{banner}</span>
          <button type="button" onClick={() => setBanner("")} className="text-cyan-400 hover:text-white">✕</button>
        </div>
      )}

      {/* TAB 1: 3-PANE PHOTO, PLATE & CIVIC-DEFECT TRIAGE STUDIO */}
      {activeTab === "triage" && (
        <div className="flex flex-1 flex-col gap-3 p-3">
          {/* Filter Bar */}
          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-800 bg-slate-900 p-2.5 text-xs">
            <select
              value={cityFilter}
              onChange={(e) => { setCityFilter(e.target.value); setOffset(0); setSelectedIdx(0); }}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200"
            >
              <option value="all">All Cities ({queueQ.data?.total_catalog_photos ?? 0})</option>
              {Object.entries(queueQ.data?.city_counts ?? {}).map(([c, cnt]) => (
                <option key={c} value={c}>{c} ({cnt})</option>
              ))}
            </select>

            <select
              value={reviewStatus}
              onChange={(e) => { setReviewStatus(e.target.value); setOffset(0); setSelectedIdx(0); }}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200"
            >
              <option value="all">All Review States</option>
              <option value="unreviewed">Unreviewed</option>
              <option value="reviewed">Reviewed ({queueQ.data?.annotated_count ?? 0})</option>
              <option value="civic_defect">Tagged Civic Defects</option>
            </select>

            <select
              value={tagFilter}
              onChange={(e) => { setTagFilter(e.target.value); setOffset(0); setSelectedIdx(0); }}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200"
            >
              <option value="all">All Tags</option>
              {(queueQ.data?.preset_tags ?? []).map((t) => (
                <option key={t.tag} value={t.tag}>{t.label}</option>
              ))}
            </select>

            <input
              type="text"
              value={searchQuery}
              onChange={(e) => { setSearchQuery(e.target.value); setOffset(0); setSelectedIdx(0); }}
              placeholder="Search plate, filename, street, tag..."
              className="w-56 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200 placeholder:text-slate-500"
            />

            <label className="flex items-center gap-1.5 text-slate-300 cursor-pointer">
              <input type="checkbox" checked={opticalOnly} onChange={(e) => { setOpticalOnly(e.target.checked); setOffset(0); }} />
              Optical Camera Only
            </label>
            <label className="flex items-center gap-1.5 text-slate-300 cursor-pointer">
              <input type="checkbox" checked={hasPlateOnly} onChange={(e) => { setHasPlateOnly(e.target.checked); setOffset(0); }} />
              Has Plate Read
            </label>
            <label className="flex items-center gap-1.5 text-cyan-300 cursor-pointer">
              <input type="checkbox" checked={autoAnalyzeOnStep} onChange={(e) => setAutoAnalyzeOnStep(e.target.checked)} />
              Auto-Analyze (:8888)
            </label>

            <div className="ml-auto flex items-center gap-2 text-slate-400">
              <span>Showing {items.length} of {queueQ.data?.filtered_total ?? 0}</span>
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => { setOffset((o) => Math.max(0, o - 48)); setSelectedIdx(0); }}
                className="rounded border border-slate-700 px-2 py-1 disabled:opacity-40"
              >
                Prev Page
              </button>
              <button
                type="button"
                disabled={offset + 48 >= (queueQ.data?.filtered_total ?? 0)}
                onClick={() => { setOffset((o) => o + 48); setSelectedIdx(0); }}
                className="rounded border border-slate-700 px-2 py-1 disabled:opacity-40"
              >
                Next Page
              </button>
            </div>
          </div>

          {/* 3-Pane Split */}
          <div className="grid flex-1 grid-cols-1 gap-3 lg:grid-cols-12">
            {/* LEFT PANE: Overall Filmstrip Grid */}
            <aside className="lg:col-span-3 flex flex-col rounded-xl border border-slate-800 bg-slate-900 p-2.5 max-h-[78vh]">
              <div className="mb-2 flex items-center justify-between text-xs font-semibold text-slate-300">
                <span>Photo Filmstrip ({selectedIdx + 1}/{items.length || 0})</span>
                <span className="text-[10px] text-slate-500">Keys: ← / →</span>
              </div>
              <div className="grid grid-cols-2 gap-2 overflow-y-auto pr-1">
                {items.map((item, idx) => {
                  const isSel = idx === selectedIdx;
                  return (
                    <button
                      key={item.media_id}
                      type="button"
                      onClick={() => setSelectedIdx(idx)}
                      className={
                        "group flex flex-col overflow-hidden rounded-lg border text-left transition " +
                        (isSel
                          ? "border-cyan-400 bg-cyan-950/50 ring-1 ring-cyan-400"
                          : "border-slate-800 bg-slate-950 hover:border-slate-600")
                      }
                    >
                      <div className="relative h-24 w-full bg-slate-900 overflow-hidden">
                        <img
                          src={`${getApiBaseUrl()}/api/render/page?path=${encodeURIComponent(item.file_path)}&page=1&dpi=72`}
                          alt={item.primary_filename}
                          loading="lazy"
                          className="h-full w-full object-cover"
                        />
                        {item.plate_text_confirmed && (
                          <span className="absolute top-1 left-1 rounded bg-emerald-600/90 px-1.5 py-0.5 text-[9px] font-bold text-white">
                            {item.plate_text_confirmed}
                          </span>
                        )}
                        {item.custom_tags.length > 0 && (
                          <span className="absolute bottom-1 right-1 rounded bg-amber-500/90 px-1 py-0.5 text-[9px] font-bold text-slate-950">
                            {item.custom_tags.length} tag{item.custom_tags.length > 1 ? "s" : ""}
                          </span>
                        )}
                      </div>
                      <div className="p-1.5 text-[10px] leading-tight">
                        <div className="truncate font-semibold text-slate-200">{item.primary_filename}</div>
                        <div className="truncate text-slate-400">{item.city_partition} · {item.capture_timestamp_utc.slice(0, 10)}</div>
                      </div>
                    </button>
                  );
                })}
              </div>
            </aside>

            {/* CENTER PANE: High-DPI Photo & Bounding-Box Canvas */}
            <section className="lg:col-span-5 flex flex-col rounded-xl border border-slate-800 bg-slate-900 p-3 space-y-2.5">
              {activePhoto ? (
                <>
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div>
                      <span className="font-bold text-white">{activePhoto.primary_filename}</span>{" "}
                      <span className="text-slate-400">({activePhoto.triage_kind})</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        disabled={selectedIdx <= 0}
                        onClick={() => setSelectedIdx((i) => Math.max(0, i - 1))}
                        className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-1 font-semibold hover:bg-slate-700 disabled:opacity-40"
                      >
                        ← Prev
                      </button>
                      <button
                        type="button"
                        disabled={selectedIdx + 1 >= items.length}
                        onClick={() => setSelectedIdx((i) => Math.min(items.length - 1, i + 1))}
                        className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-1 font-semibold hover:bg-slate-700 disabled:opacity-40"
                      >
                        Next →
                      </button>
                    </div>
                  </div>

                  {/* GPS & Timestamp Telemetry Bar */}
                  <div className="grid grid-cols-2 gap-2 rounded-lg border border-slate-800 bg-slate-950 p-2.5 text-[11px]">
                    <div>
                      <span className="text-slate-400">Timestamp (UTC):</span>{" "}
                      <code className="text-cyan-300">{activePhoto.capture_timestamp_utc}</code>
                    </div>
                    <div>
                      <span className="text-slate-400">GPS:</span>{" "}
                      <code className="text-emerald-300">
                        {activePhoto.latitude != null && activePhoto.longitude != null
                          ? `${activePhoto.latitude.toFixed(5)}, ${activePhoto.longitude.toFixed(5)}`
                          : "No GPS EXIF"}
                      </code>
                    </div>
                    <div className="col-span-2 flex flex-wrap items-center justify-between gap-2">
                      <span>
                        <span className="text-slate-400">Locality / Corridor:</span>{" "}
                        <strong className="text-slate-100">{activePhoto.locality_hint}</strong>{" "}
                        <span className="text-slate-400">({activePhoto.micro_corridor_slug})</span>
                      </span>
                      <span className="text-slate-400">
                        Solar: <code>{activePhoto.solar_lighting_phase}</code> · Camera: <code>{activePhoto.camera_model || "N/A"}</code>
                      </span>
                    </div>
                  </div>

                  <div className="rounded-lg bg-white text-slate-900 p-1">
                    <DocumentWorkbenchCanvas
                      sourcePath={activePhoto.file_path}
                      apiBase={`${getApiBaseUrl()}/api`}
                      regions={canvasRegions}
                      onDrawBBox={(bbox) =>
                        setDrawnBoxes((prev) => [
                          ...prev,
                          { label: selectedDefectType, kind: "plate_crop", bbox },
                        ])
                      }
                    />
                  </div>
                </>
              ) : (
                <div className="p-8 text-center text-sm text-slate-400">
                  No photos match the current filters. Run <code>mise run cianchosaint:road:catalog-full</code> if the catalog is empty.
                </div>
              )}
            </section>

            {/* RIGHT PANE: Local Unsloth VLM, Plate Confirmation, Custom Tagging & Council Report Drafter */}
            <aside className="lg:col-span-4 flex flex-col gap-3 rounded-xl border border-slate-800 bg-slate-900 p-3 max-h-[78vh] overflow-y-auto text-xs">
              {activePhoto && (
                <>
                  {/* 1. Local Unsloth VLM + Vision OCR Trigger */}
                  <div className="rounded-lg border border-slate-800 bg-slate-950 p-3 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-cyan-300">1. Local Unsloth VLM (:8888) + Vision OCR</span>
                      <button
                        type="button"
                        disabled={analyzeMut.isPending}
                        onClick={() => analyzeMut.mutate(activePhoto)}
                        className="rounded-lg bg-cyan-600 px-3 py-1 font-semibold text-white hover:bg-cyan-500 disabled:opacity-50"
                      >
                        {analyzeMut.isPending ? "Analyzing..." : "Analyze Photo"}
                      </button>
                    </div>
                    {latestVlmResult && (
                      <pre className="max-h-28 overflow-auto rounded bg-slate-900 p-2 text-[10px] text-slate-300">
                        {JSON.stringify(latestVlmResult, null, 2)}
                      </pre>
                    )}
                  </div>

                  {/* 2. License Plate Confirmation */}
                  <div className="rounded-lg border border-slate-800 bg-slate-950 p-3 space-y-2">
                    <div className="font-bold text-emerald-300">2. Confirm / Edit License Plate</div>
                    <div className="grid grid-cols-2 gap-2">
                      <input
                        type="text"
                        value={plateInput}
                        onChange={(e) => setPlateInput(e.target.value.toUpperCase())}
                        placeholder="e.g. AAZ 1234 or 241-G-1234"
                        className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 font-mono text-sm font-bold text-white"
                      />
                      <select
                        value={plateStatus}
                        onChange={(e) => setPlateStatus(e.target.value)}
                        className="rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-slate-200"
                      >
                        <option value="CONFIRMED">CONFIRMED</option>
                        <option value="EDITED">EDITED (Gold Override)</option>
                        <option value="OBFUSCATED">OBFUSCATED / ILLEGAL</option>
                        <option value="NO_PLATE">NO PLATE IN PHOTO</option>
                      </select>
                    </div>
                  </div>

                  {/* 3. Civic & Policing Tags (Preset + Custom User Tags) */}
                  <div className="rounded-lg border border-slate-800 bg-slate-950 p-3 space-y-2">
                    <div className="font-bold text-amber-300">3. Apply Tags (Civic Hazards &amp; Road Safety)</div>
                    <div className="flex flex-wrap gap-1.5">
                      {(queueQ.data?.preset_tags ?? []).map((pt) => {
                        const active = tags.includes(pt.tag);
                        return (
                          <button
                            key={pt.tag}
                            type="button"
                            onClick={() => toggleTag(pt.tag)}
                            className={
                              "rounded-full px-2.5 py-1 text-[11px] font-semibold transition " +
                              (active
                                ? "bg-amber-400 text-slate-950"
                                : "border border-slate-700 bg-slate-900 text-slate-300 hover:border-amber-400")
                            }
                          >
                            {active ? "✓ " : "+ "}
                            {pt.label}
                          </button>
                        );
                      })}
                    </div>

                    {/* Free-Form Custom Tag Input */}
                    <div className="flex gap-1.5 pt-1">
                      <input
                        type="text"
                        value={customTagDraft}
                        onChange={(e) => setCustomTagDraft(e.target.value)}
                        onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addCustomTag(); } }}
                        placeholder="Add your own custom tag (Enter)..."
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-slate-200"
                      />
                      <button
                        type="button"
                        onClick={addCustomTag}
                        className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-1 font-semibold text-slate-200 hover:bg-slate-700"
                      >
                        Add Tag
                      </button>
                    </div>

                    {tags.length > 0 && (
                      <div className="flex flex-wrap gap-1 pt-1">
                        {tags.map((t) => (
                          <span key={t} className="inline-flex items-center gap-1 rounded bg-cyan-900/70 px-2 py-0.5 text-[10px] text-cyan-200">
                            #{t}
                            <button type="button" onClick={() => toggleTag(t)} className="text-cyan-400 hover:text-white">×</button>
                          </span>
                        ))}
                      </div>
                    )}

                    <textarea
                      value={reviewerNote}
                      onChange={(e) => setReviewerNote(e.target.value)}
                      rows={2}
                      placeholder="Reviewer notes (e.g. torn-open ESB box on Shantalla Rd / crash-damaged railing at junction)..."
                      className="w-full rounded-lg border border-slate-700 bg-slate-900 p-2 text-slate-200"
                    />

                    <div className="flex gap-2">
                      <button
                        type="button"
                        disabled={saveMut.isPending}
                        onClick={() => saveMut.mutate(false)}
                        className="flex-1 rounded-lg bg-emerald-600 px-3 py-1.5 font-bold text-white hover:bg-emerald-500"
                      >
                        Save to DuckDB
                      </button>
                      <button
                        type="button"
                        disabled={saveMut.isPending}
                        onClick={() => saveMut.mutate(true)}
                        className="flex-1 rounded-lg bg-cyan-600 px-3 py-1.5 font-bold text-white hover:bg-cyan-500"
                      >
                        Save &amp; Next →
                      </button>
                    </div>
                  </div>

                  {/* 4. Non-Auto-Submitting Council / Utility Report Drafter */}
                  <div className="rounded-lg border border-amber-800/60 bg-slate-950 p-3 space-y-2">
                    <div className="font-bold text-amber-300">4. Draft Council / Utility Hazard Report (Non-Auto-Submitting)</div>
                    <div className="flex gap-2">
                      <select
                        value={selectedDefectType}
                        onChange={(e) => setSelectedDefectType(e.target.value)}
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-slate-200"
                      >
                        <option value="TORN_OPEN_ELECTRICITY_BOX">Torn-Open Electricity Box (ESB / NIE Networks)</option>
                        <option value="CRASH_DAMAGED_RAILING_OR_BARRIER">Crash-Damaged Railing / Barrier (Galway CC / DfI Roads)</option>
                        <option value="DAMAGED_OR_OBSCURED_ROAD_SIGN">Damaged / Obscured Road Sign</option>
                        <option value="UNREPAIRED_CARRIAGEWAY_OR_FOOTPATH_HAZARD">Carriageway / Footpath Hazard</option>
                      </select>
                      <button
                        type="button"
                        disabled={civicDraftMut.isPending}
                        onClick={() => civicDraftMut.mutate()}
                        className="rounded-lg bg-amber-500 px-3 py-1.5 font-bold text-slate-950 hover:bg-amber-400"
                      >
                        Draft Report
                      </button>
                    </div>
                    {latestCivicDraft && (
                      <div className="space-y-1.5 rounded-lg border border-amber-700/50 bg-slate-900 p-2.5 text-[11px]">
                        <div className="font-bold text-amber-200">{String(latestCivicDraft.authority_name)}</div>
                        <div>
                          Portal:{" "}
                          <a href={String(latestCivicDraft.portal_url)} target="_blank" rel="noreferrer" className="text-cyan-400 underline">
                            {String(latestCivicDraft.portal_url)}
                          </a>{" "}
                          · Phone: <code>{String(latestCivicDraft.emergency_phone)}</code>
                        </div>
                        <pre className="max-h-36 overflow-auto rounded bg-slate-950 p-2 text-[10px] text-slate-300 whitespace-pre-wrap">
                          {String(latestCivicDraft.ready_to_send_email_body)}
                        </pre>
                      </div>
                    )}
                  </div>
                </>
              )}
            </aside>
          </div>
        </div>
      )}

      {/* TAB 2: ALL-ULSTER (9-COUNTY) GEOSPATIAL MAP & A21 BANGOR ROAD (CONLIG) CASE STUDY */}
      {activeTab === "ulster_map" && (
        <div className="space-y-4 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900 p-3 text-xs">
            <div className="space-y-0.5">
              <div className="font-bold text-white">
                All-Ulster (9 Counties: 6 NI / 11 NISRA LGDs + Donegal, Cavan, Monaghan) &amp; A21 Bangor Road (Conlig) Investigator Map
              </div>
              <div className="text-slate-400">
                NI Fatalities: <strong>56 (2025) → 67 (2026 YTD)</strong> · Primary Case Study:{" "}
                <span className="text-rose-300">PSNI Log 1183 10/12/26 (10 Dec 2026 A21 Conlig 4-Car Fatal Collision)</span>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <select
                value={corridorId}
                onChange={(e) => setCorridorId(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200"
              >
                <option value="a21_bangor_road_conlig">Case 1: A21 Bangor Rd (Conlig, Co. Down)</option>
                <option value="a2_belfast_holywood_bangor">Case 1b: A2 Belfast–Holywood–Bangor Spine</option>
                <option value="donegal_derry_n13_n14_cross_border">Case 2: Donegal ↔ Derry/Strabane (N13/N14 Border)</option>
                <option value="galway_cookes_corner_st_endas_shantalla">Case 3: Galway Cooke's Corner / Shantalla Hill</option>
              </select>
              <label className="flex items-center gap-2 text-slate-300">
                Buffer: <strong>{(bufferM / 1000).toFixed(1)} km</strong>
                <input
                  type="range"
                  min={500}
                  max={5000}
                  step={250}
                  value={bufferM}
                  onChange={(e) => setBufferM(Number(e.target.value))}
                />
              </label>
              <label className="flex items-center gap-1.5 text-amber-300 cursor-pointer">
                <input type="checkbox" checked={duskOnly} onChange={(e) => setDuskOnly(e.target.checked)} />
                16:00–19:00 Winter Dusk Only
              </label>
            </div>
          </div>

          {geoQ.data ? (
            <>
              <UlsterGeospatialMap
                bundle={geoQ.data}
                h3RiskCells={OFFLINE_H3_RISK_CELLS.map(
                  (c): H3RiskCellOverlay => ({
                    cellId: c.cellId,
                    lat: c.lat,
                    lon: c.lon,
                    score: c.score,
                    riskBand: c.riskBand,
                    jurisdiction: c.jurisdiction,
                  }),
                )}
                onSelectH3RiskCell={(cellId) => setSelectedH3CellId(cellId)}
                onSelectPhotoMediaId={(mediaId) => {
                  const foundIdx = items.findIndex((i) => i.media_id === mediaId);
                  if (foundIdx >= 0) {
                    setSelectedIdx(foundIdx);
                  } else {
                    setSearchQuery(mediaId);
                  }
                  setActiveTab("triage");
                }}
              />

              {/* Quick H3_HEXAGON Selector Pills */}
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="font-semibold text-slate-400">H3 Risk Corridors:</span>
                {OFFLINE_H3_RISK_CELLS.map((c) => (
                  <button
                    key={c.cellId}
                    type="button"
                    onClick={() => setSelectedH3CellId(c.cellId)}
                    className={
                      "rounded-lg border px-2.5 py-1 font-medium transition " +
                      (selectedH3CellId === c.cellId
                        ? "border-cyan-400 bg-cyan-950/70 text-cyan-200"
                        : "border-slate-700 bg-slate-900 text-slate-300 hover:border-slate-500")
                    }
                  >
                    {c.label} · {c.riskBand}
                  </button>
                ))}
              </div>

              {/* H3_HEXAGON-only HITL Briefing Gate (zero PII; no auto-submit) */}
              <RoadRiskHitlPanel
                cell={
                  OFFLINE_H3_RISK_CELLS.find((c) => c.cellId === selectedH3CellId) ??
                  OFFLINE_H3_RISK_CELLS[0]!
                }
                onApproveBrief={(cellId, note) =>
                  setBanner(
                    `HITL supervisor approval recorded for ${cellId} (H3_HEXAGON only; note=${note || "none"}; draft not auto-submitted).`,
                  )
                }
              />

              {/* 9-County Ulster Cross-Border Comparison Table (Donegal vs Belfast vs Down) */}
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <h2 className="mb-2 text-sm font-bold text-white">
                  All-Ulster 9-County Cross-Border Comparison (NISRA LGDs/SOAs vs CSO Counties/EDs)
                </h2>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 text-slate-400">
                      <tr>
                        <th className="py-2 pr-3">Ulster County / LGD</th>
                        <th className="py-2 pr-3">Force &amp; Stat Unit</th>
                        <th className="py-2 pr-3">Fatalities / 100k</th>
                        <th className="py-2 pr-3">Border Crossings</th>
                        <th className="py-2 pr-3">Catalog Photos</th>
                        <th className="py-2 pr-3">Confirmed Plates</th>
                        <th className="py-2 pr-3">Civic Defects</th>
                        <th className="py-2">Cross-Border Risk &amp; Road Archetype</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {geoQ.data.ulster_9_counties_comparison.map((row) => (
                        <tr key={String(row.unit_id)} className="hover:bg-slate-800/40">
                          <td className="py-2 pr-3 font-semibold text-white">{String(row.name)}</td>
                          <td className="py-2 pr-3 text-cyan-300">
                            {String(row.police_force)} · <span className="text-slate-400">{String(row.stat_framework)}</span>
                          </td>
                          <td className="py-2 pr-3 font-bold text-rose-300">{String(row.annual_fatalities_per_100k_est)}</td>
                          <td className="py-2 pr-3">{String(row.cross_border_crossings)}</td>
                          <td className="py-2 pr-3 font-mono">{String(row.catalog_photos_in_unit)}</td>
                          <td className="py-2 pr-3 font-mono text-emerald-300">{String(row.confirmed_plates_in_unit)}</td>
                          <td className="py-2 pr-3 font-mono text-amber-300">{String(row.civic_defects_in_unit)}</td>
                          <td className="py-2 text-slate-300">{String(row.disqualification_gap_risk)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          ) : geoQ.isError ? (
            <div className="rounded-xl border border-amber-500/40 bg-amber-950/30 p-6 text-center text-sm text-amber-200 space-y-2">
              <div className="font-bold">Live Spatial API Unavailable on Public Edge</div>
              <p className="text-xs text-slate-300">
                The 9-County Ulster DuckDB Spatial GeoJSON layer is served only inside the
                zero-egress local/Pangolin environment (<code>https://nua.cianfhoghlaim.ie</code>{" "}
                or local <code>mise run web:dev:full</code>). No Zone-B geospatial or plate data is
                exposed on <code>demo.cianfhoghlaim.ie</code>.
              </p>
            </div>
          ) : (
            <div className="p-8 text-center text-sm text-slate-400">Loading DuckDB Spatial 9-County Ulster GeoJSON layers...</div>
          )}
        </div>
      )}

      {/* TAB 3: NI & ROI POLICING & CIVIC PDF CORPUS INSPECTOR */}
      {activeTab === "pdfs" && (
        <div className="grid grid-cols-1 gap-4 p-4 lg:grid-cols-12">
          <div className="lg:col-span-5 space-y-2">
            <h2 className="text-sm font-bold text-white">Hydrated NI &amp; ROI Policing, Cross-Border &amp; Municipal Corpus</h2>
            {(pdfsQ.data?.items ?? []).map((doc, idx) => (
              <button
                key={String(doc.doc_id)}
                type="button"
                onClick={() => setSelectedPdfIdx(idx)}
                className={
                  "w-full rounded-xl border p-3 text-left text-xs transition " +
                  (idx === selectedPdfIdx
                    ? "border-cyan-500 bg-cyan-950/40"
                    : "border-slate-800 bg-slate-900 hover:border-slate-700")
                }
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-white">{String(doc.title)}</span>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-cyan-300">{String(doc.jurisdiction)}</span>
                </div>
                <div className="mt-1 text-slate-400">{String(doc.institution)} · Backend: <code>{String(doc.fetch_backend)}</code></div>
              </button>
            ))}
          </div>
          <div className="lg:col-span-7 rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs space-y-3">
            {pdfsQ.data?.items?.[selectedPdfIdx] ? (
              <>
                <h3 className="text-base font-bold text-white">{String(pdfsQ.data.items[selectedPdfIdx].title)}</h3>
                <div className="text-slate-400">
                  Official URL:{" "}
                  <a
                    href={String(pdfsQ.data.items[selectedPdfIdx].source_url)}
                    target="_blank"
                    rel="noreferrer"
                    className="text-cyan-400 underline"
                  >
                    {String(pdfsQ.data.items[selectedPdfIdx].source_url)}
                  </a>
                </div>
                <p className="text-slate-200 leading-relaxed">{String(pdfsQ.data.items[selectedPdfIdx].verified_summary)}</p>
                <div className="rounded-lg border border-emerald-800/50 bg-emerald-950/30 p-3 text-emerald-200">
                  <strong>Case Study Relevance:</strong> {String(pdfsQ.data.items[selectedPdfIdx].case_study_relevance)}
                </div>
                <pre className="max-h-72 overflow-auto rounded-lg bg-slate-950 p-3 text-[11px] text-slate-300 whitespace-pre-wrap">
                  {String(pdfsQ.data.items[selectedPdfIdx].excerpt)}
                </pre>
              </>
            ) : (
              <div className="text-slate-400">Select a hydrated document on the left to inspect provenance &amp; excerpts.</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
