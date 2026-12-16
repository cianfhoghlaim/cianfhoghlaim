import { useEffect, useRef, useState } from "react";

export interface WorkbenchRegion {
  region_id: string;
  label: string;
  kind: string;
  /** Normalized [x0, y0, x1, y1] in 0..1 space OR percent {x, y, w, h} */
  bbox: [number, number, number, number] | { x: number; y: number; w: number; h: number };
  highlighted?: boolean;
  filtered?: boolean;
}

export interface DocumentWorkbenchCanvasProps {
  /** Absolute or workspace-relative file path passed to `/api/render/page` */
  sourcePath?: string;
  /** Optional public CDN full-PDF URL (e.g. `https://docs.cianfhoghlaim.ie/british_isles/.../file.pdf`) */
  publicPdfUrl?: string;
  /** Optional direct image src (e.g. `data:image/png;base64,...` for iPad dual-layer PNGs) */
  imageDataUrl?: string;
  /** Optional second image overlay (e.g. `isolated_ink_png_b64` or ColPali heatmap) */
  overlayDataUrl?: string;
  overlayLabel?: string;
  pageNumber?: number;
  pageCount?: number;
  onPageChange?: (nextPage: number) => void;
  regions: WorkbenchRegion[];
  selectedRegionId?: string | null;
  onSelectRegion?: (regionId: string) => void;
  onDrawBBox?: (bboxNorm: [number, number, number, number]) => void;
  apiBase?: string;
  emptyFallbackLabel?: string;
}

function toNormBox(
  raw: [number, number, number, number] | { x: number; y: number; w: number; h: number },
): [number, number, number, number] {
  if (Array.isArray(raw)) {
    return [
      Math.max(0, Math.min(1, raw[0])),
      Math.max(0, Math.min(1, raw[1])),
      Math.max(0, Math.min(1, raw[2])),
      Math.max(0, Math.min(1, raw[3])),
    ];
  }
  const scale = raw.x + raw.w > 1.05 || raw.y + raw.h > 1.05 ? 100 : 1;
  return [
    Math.max(0, Math.min(1, raw.x / scale)),
    Math.max(0, Math.min(1, raw.y / scale)),
    Math.max(0, Math.min(1, (raw.x + raw.w) / scale)),
    Math.max(0, Math.min(1, (raw.y + raw.h) / scale)),
  ];
}

function regionColor(kind: string): { stroke: string; fill: string } {
  switch (kind) {
    case "relevant_diagram":
      return { stroke: "#2563eb", fill: "rgba(37,99,235,0.14)" };
    case "irrelevant_filtered":
      return { stroke: "#64748b", fill: "rgba(100,116,139,0.12)" };
    case "htr_line":
      return { stroke: "#d97706", fill: "rgba(217,119,6,0.16)" };
    case "zotero_highlight":
    case "zotero_ink_margin":
      return { stroke: "#9333ea", fill: "rgba(147,51,234,0.16)" };
    case "plate_crop":
      return { stroke: "#0891b2", fill: "rgba(8,145,178,0.18)" };
    case "document_quad":
    case "citation_link":
      return { stroke: "#0d9488", fill: "rgba(13,148,136,0.16)" };
    default:
      return { stroke: "#059669", fill: "rgba(5,150,105,0.15)" };
  }
}

export function DocumentWorkbenchCanvas({
  sourcePath,
  publicPdfUrl,
  imageDataUrl,
  overlayDataUrl,
  overlayLabel = "Ink / Heatmap Overlay",
  pageNumber = 1,
  pageCount = 1,
  onPageChange,
  regions,
  selectedRegionId,
  onSelectRegion,
  onDrawBBox,
  apiBase = "/api",
  emptyFallbackLabel = "PDF / Image preview unavailable on local disk — showing normalized region blueprint",
}: DocumentWorkbenchCanvasProps) {
  const [zoom, setZoom] = useState(100);
  const [overlayOpacity, setOverlayOpacity] = useState(75);
  const [drawMode, setDrawMode] = useState(false);
  const [imgFailed, setImgFailed] = useState(false);
  const [dragStart, setDragStart] = useState<[number, number] | null>(null);
  const [dragCurrent, setDragCurrent] = useState<[number, number] | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setImgFailed(false);
  }, [sourcePath, imageDataUrl, pageNumber]);

  const imgSrc =
    imageDataUrl ||
    (sourcePath
      ? `${apiBase}/render/page?path=${encodeURIComponent(sourcePath)}&page=${pageNumber}&dpi=150`
      : "");

  function pointerToNorm(e: React.PointerEvent<SVGSVGElement>): [number, number] {
    const rect = e.currentTarget.getBoundingClientRect();
    const nx = Math.max(0, Math.min(1, (e.clientX - rect.left) / Math.max(rect.width, 1)));
    const ny = Math.max(0, Math.min(1, (e.clientY - rect.top) / Math.max(rect.height, 1)));
    return [nx, ny];
  }

  function handlePointerDown(e: React.PointerEvent<SVGSVGElement>) {
    if (!drawMode || !onDrawBBox) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    const pt = pointerToNorm(e);
    setDragStart(pt);
    setDragCurrent(pt);
  }

  function handlePointerMove(e: React.PointerEvent<SVGSVGElement>) {
    if (!drawMode || !dragStart) return;
    setDragCurrent(pointerToNorm(e));
  }

  function handlePointerUp() {
    if (!drawMode || !dragStart || !dragCurrent || !onDrawBBox) {
      setDragStart(null);
      setDragCurrent(null);
      return;
    }
    const x0 = Math.min(dragStart[0], dragCurrent[0]);
    const y0 = Math.min(dragStart[1], dragCurrent[1]);
    const x1 = Math.max(dragStart[0], dragCurrent[0]);
    const y1 = Math.max(dragStart[1], dragCurrent[1]);
    if (x1 - x0 > 0.015 && y1 - y0 > 0.015) {
      onDrawBBox([
        Number(x0.toFixed(4)),
        Number(y0.toFixed(4)),
        Number(x1.toFixed(4)),
        Number(y1.toFixed(4)),
      ]);
    }
    setDragStart(null);
    setDragCurrent(null);
    setDrawMode(false);
  }

  return (
    <div className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-white p-3 shadow-sm">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2 text-xs">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(50, z - 25))}
            className="rounded border border-slate-200 px-2 py-0.5 font-mono hover:bg-slate-50"
          >
            −
          </button>
          <span className="w-11 text-center font-mono text-slate-600">{zoom}%</span>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(250, z + 25))}
            className="rounded border border-slate-200 px-2 py-0.5 font-mono hover:bg-slate-50"
          >
            +
          </button>
          {pageCount > 1 && onPageChange && (
            <div className="ml-2 flex items-center gap-1">
              <button
                type="button"
                disabled={pageNumber <= 1}
                onClick={() => onPageChange(Math.max(1, pageNumber - 1))}
                className="rounded border border-slate-200 px-2 py-0.5 disabled:opacity-40"
              >
                ◀
              </button>
              <span className="font-mono text-slate-600">
                p.{pageNumber}/{pageCount}
              </span>
              <button
                type="button"
                disabled={pageNumber >= pageCount}
                onClick={() => onPageChange(Math.min(pageCount, pageNumber + 1))}
                className="rounded border border-slate-200 px-2 py-0.5 disabled:opacity-40"
              >
                ▶
              </button>
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          {publicPdfUrl && (
            <a
              href={`${publicPdfUrl}#page=${pageNumber}`}
              target="_blank"
              rel="noreferrer"
              className="rounded-md border border-indigo-200 bg-indigo-50 px-2.5 py-1 font-medium text-indigo-700 hover:bg-indigo-100"
            >
              Open Full PDF ↗
            </a>
          )}
          {overlayDataUrl && (
            <label className="flex items-center gap-1.5 text-slate-600">
              <span>{overlayLabel}</span>
              <input
                type="range"
                min={0}
                max={100}
                value={overlayOpacity}
                onChange={(e) => setOverlayOpacity(Number(e.target.value))}
                className="w-20 accent-emerald-600"
              />
            </label>
          )}
          {onDrawBBox && (
            <button
              type="button"
              onClick={() => setDrawMode((v) => !v)}
              className={`rounded-md border px-2.5 py-1 font-medium transition ${
                drawMode
                  ? "border-emerald-600 bg-emerald-600 text-white"
                  : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
              }`}
            >
              {drawMode ? "Dragging Box…" : "Draw BBox (D)"}
            </button>
          )}
        </div>
      </div>

      {/* Scrollable Page Viewport */}
      <div
        ref={containerRef}
        className="relative max-h-[540px] overflow-auto rounded-lg border border-slate-200 bg-slate-100 p-2"
      >
        <div
          className="relative mx-auto bg-white shadow"
          style={{ width: `${zoom}%`, minHeight: "360px" }}
        >
          {imgSrc && !imgFailed ? (
            <img
              src={imgSrc}
              alt={sourcePath || "Rendered document page"}
              onError={() => setImgFailed(true)}
              className="block h-auto w-full select-none"
              draggable={false}
            />
          ) : (
            <div className="flex min-h-[420px] flex-col items-center justify-center bg-slate-50 p-6 text-center text-xs text-slate-500">
              <div className="font-semibold text-slate-700">Page {pageNumber} Spatial Canvas</div>
              <div className="mt-1 max-w-md">{emptyFallbackLabel}</div>
            </div>
          )}

          {overlayDataUrl && overlayOpacity > 0 && (
            <img
              src={overlayDataUrl}
              alt={overlayLabel}
              className="pointer-events-none absolute inset-0 h-full w-full object-contain"
              style={{ opacity: overlayOpacity / 100 }}
            />
          )}

          {/* Interactive SVG Overlay */}
          <svg
            viewBox="0 0 1000 1000"
            preserveAspectRatio="none"
            onPointerDown={handlePointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            className={`absolute inset-0 h-full w-full ${
              drawMode ? "cursor-crosshair" : "cursor-pointer"
            }`}
          >
            {regions.map((r) => {
              const [x0, y0, x1, y1] = toNormBox(r.bbox);
              const { stroke, fill } = regionColor(r.kind);
              const isSelected = r.region_id === selectedRegionId || r.highlighted;
              return (
                <g
                  key={r.region_id}
                  onClick={(e) => {
                    if (drawMode) return;
                    e.stopPropagation();
                    onSelectRegion?.(r.region_id);
                  }}
                >
                  <rect
                    x={x0 * 1000}
                    y={y0 * 1000}
                    width={Math.max(8, (x1 - x0) * 1000)}
                    height={Math.max(8, (y1 - y0) * 1000)}
                    fill={isSelected ? fill.replace("0.1", "0.28") : fill}
                    stroke={stroke}
                    strokeWidth={isSelected ? 5 : 2.5}
                    strokeDasharray={r.filtered || r.kind === "irrelevant_filtered" ? "10 6" : undefined}
                  />
                  <title>{`${r.label} (${r.kind})`}</title>
                </g>
              );
            })}

            {dragStart && dragCurrent && (
              <rect
                x={Math.min(dragStart[0], dragCurrent[0]) * 1000}
                y={Math.min(dragStart[1], dragCurrent[1]) * 1000}
                width={Math.abs(dragCurrent[0] - dragStart[0]) * 1000}
                height={Math.abs(dragCurrent[1] - dragStart[1]) * 1000}
                fill="rgba(16,185,129,0.2)"
                stroke="#059669"
                strokeWidth={4}
                strokeDasharray="8 4"
              />
            )}
          </svg>
        </div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-500">
        <span className="inline-flex items-center gap-1">
          <span className="h-2.5 w-2.5 rounded-sm bg-emerald-600" /> Text / Relevant
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2.5 w-2.5 rounded-sm bg-blue-600" /> Diagram
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2.5 w-2.5 rounded-sm bg-amber-600" /> HTR Line
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2.5 w-2.5 rounded-sm bg-purple-600" /> Zotero Highlight / Ink
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2.5 w-2.5 rounded-sm bg-cyan-600" /> Photo / Plate Crop
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2.5 w-2.5 rounded-sm border border-dashed border-slate-500 bg-slate-200" /> Filtered Chrome
        </span>
      </div>
    </div>
  );
}
