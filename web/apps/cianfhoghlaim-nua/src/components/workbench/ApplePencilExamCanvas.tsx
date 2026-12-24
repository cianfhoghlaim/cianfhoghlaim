import * as React from "react";

export interface CapturedStroke {
  page_number: number;
  points: Array<[number, number, number, number]>; // [x_norm, y_norm, pressure, t_ms]
  color_hex: string;
  width_pt: number;
  tool: "pen" | "highlighter";
}

export interface ApplePencilExamCanvasProps {
  sourcePath: string;
  pageNumber: number;
  pageCount: number;
  onPageChange: (nextPage: number) => void;
  strokes: CapturedStroke[];
  onStrokesChange: (next: CapturedStroke[]) => void;
  apiBase?: string;
}

const PEN_SWATCHES = [
  { label: "Blue Biro", hex: "#0d3b99" },
  { label: "Black Ink", hex: "#111827" },
  { label: "Red Check", hex: "#dc2626" },
  { label: "Highlighter", hex: "#facc15", tool: "highlighter" as const },
];

export function ApplePencilExamCanvas({
  sourcePath,
  pageNumber,
  pageCount,
  onPageChange,
  strokes,
  onStrokesChange,
  apiBase = "/api",
}: ApplePencilExamCanvasProps): React.ReactElement {
  const canvasRef = React.useRef<HTMLCanvasElement | null>(null);
  const activeStrokeRef = React.useRef<CapturedStroke | null>(null);
  const [colorHex, setColorHex] = React.useState("#0d3b99");
  const [tool, setTool] = React.useState<"pen" | "highlighter" | "eraser">("pen");
  const [pencilOnly, setPencilOnly] = React.useState(false);
  const [zoom, setZoom] = React.useState(100);
  const [redoStack, setRedoStack] = React.useState<CapturedStroke[]>([]);

  const pageStrokes = React.useMemo(
    () => strokes.filter((s) => s.page_number === pageNumber),
    [strokes, pageNumber],
  );

  const annotatedPages = React.useMemo(
    () => new Set(strokes.map((s) => s.page_number)),
    [strokes],
  );

  const redraw = React.useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const allToDraw = activeStrokeRef.current
      ? [...pageStrokes, activeStrokeRef.current]
      : pageStrokes;

    for (const s of allToDraw) {
      if (s.points.length < 2) continue;
      ctx.save();
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.strokeStyle = s.color_hex;
      ctx.globalAlpha = s.tool === "highlighter" ? 0.32 : 1.0;
      const baseW = s.tool === "highlighter" ? 16 : Math.max(2, s.width_pt * 1.4);
      ctx.beginPath();
      const firstPt = s.points[0];
      if (!firstPt) continue;
      const [x0, y0] = firstPt;
      ctx.moveTo(x0 * canvas.width, y0 * canvas.height);
      for (let i = 1; i < s.points.length; i++) {
        const pt = s.points[i];
        if (!pt) continue;
        const [x, y, pr] = pt;
        ctx.lineWidth = s.tool === "highlighter" ? baseW : baseW * (0.65 + 0.7 * Math.min(1, Math.max(0.2, pr)));
        ctx.lineTo(x * canvas.width, y * canvas.height);
      }
      ctx.stroke();
      ctx.restore();
    }
  }, [pageStrokes]);

  React.useEffect(() => {
    redraw();
  }, [redraw]);

  function pointerToNorm(e: React.PointerEvent<HTMLCanvasElement>): [number, number, number, number] {
    const rect = e.currentTarget.getBoundingClientRect();
    const nx = Math.max(0, Math.min(1, (e.clientX - rect.left) / Math.max(rect.width, 1)));
    const ny = Math.max(0, Math.min(1, (e.clientY - rect.top) / Math.max(rect.height, 1)));
    const pr = e.pressure > 0 ? e.pressure : 0.5;
    return [Number(nx.toFixed(5)), Number(ny.toFixed(5)), Number(pr.toFixed(3)), Math.round(e.timeStamp)];
  }

  function handlePointerDown(e: React.PointerEvent<HTMLCanvasElement>) {
    if (pencilOnly && e.pointerType !== "pen") return;
    e.preventDefault();
    e.currentTarget.setPointerCapture(e.pointerId);
    const pt = pointerToNorm(e);

    if (tool === "eraser") {
      const remaining = strokes.filter((s) => {
        if (s.page_number !== pageNumber) return true;
        return !s.points.some(([px, py]) => Math.hypot(px - pt[0], py - pt[1]) < 0.025);
      });
      if (remaining.length !== strokes.length) {
        onStrokesChange(remaining);
      }
      return;
    }

    activeStrokeRef.current = {
      page_number: pageNumber,
      points: [pt],
      color_hex: colorHex,
      width_pt: tool === "highlighter" ? 10.0 : 2.2,
      tool,
    };
    redraw();
  }

  function handlePointerMove(e: React.PointerEvent<HTMLCanvasElement>) {
    if (!activeStrokeRef.current) return;
    if (pencilOnly && e.pointerType !== "pen") return;
    e.preventDefault();
    activeStrokeRef.current.points.push(pointerToNorm(e));
    redraw();
  }

  function handlePointerUp() {
    if (!activeStrokeRef.current) return;
    const finished = activeStrokeRef.current;
    activeStrokeRef.current = null;
    if (finished.points.length >= 2) {
      setRedoStack([]);
      onStrokesChange([...strokes, finished]);
    } else {
      redraw();
    }
  }

  function handleUndo() {
    const idx = [...strokes].reverse().findIndex((s) => s.page_number === pageNumber);
    if (idx === -1) return;
    const realIdx = strokes.length - 1 - idx;
    const removed = strokes[realIdx];
    if (!removed) return;
    setRedoStack((r) => [removed, ...r]);
    onStrokesChange(strokes.filter((_, i) => i !== realIdx));
  }

  function handleRedo() {
    if (redoStack.length === 0) return;
    const [head, ...rest] = redoStack;
    if (!head) return;
    setRedoStack(rest);
    onStrokesChange([...strokes, head]);
  }

  const pageUrl = `${apiBase}/render/page?path=${encodeURIComponent(sourcePath)}&page=${pageNumber}&dpi=180`;

  return (
    <div className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-3 shadow-xs">
      {/* Apple Pencil Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2 text-xs">
        <div className="flex flex-wrap items-center gap-1.5">
          {PEN_SWATCHES.map((sw) => {
            const isSelected = (sw.tool ?? "pen") === tool && colorHex === sw.hex;
            return (
              <button
                key={sw.label}
                type="button"
                onClick={() => {
                  setColorHex(sw.hex);
                  setTool(sw.tool ?? "pen");
                }}
                className={`flex items-center gap-1.5 rounded-lg border px-2.5 py-1 font-medium ${
                  isSelected
                    ? "border-slate-900 bg-slate-900 text-white"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <span className="inline-block h-2.5 w-2.5 rounded-full" style={{ backgroundColor: sw.hex }} />
                {sw.label}
              </button>
            );
          })}
          <button
            type="button"
            onClick={() => setTool("eraser")}
            className={`rounded-lg border px-2.5 py-1 font-medium ${
              tool === "eraser"
                ? "border-rose-600 bg-rose-600 text-white"
                : "border-slate-200 text-slate-700 hover:bg-slate-50"
            }`}
          >
            Eraser
          </button>
          <button
            type="button"
            onClick={handleUndo}
            className="rounded-lg border border-slate-200 px-2 py-1 text-slate-700 hover:bg-slate-50"
          >
            Undo
          </button>
          <button
            type="button"
            onClick={handleRedo}
            disabled={redoStack.length === 0}
            className="rounded-lg border border-slate-200 px-2 py-1 text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            Redo
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1 font-medium text-slate-700">
            <input
              type="checkbox"
              checked={pencilOnly}
              onChange={(e) => setPencilOnly(e.target.checked)}
            />
            Apple Pencil Palm-Reject
          </label>
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(60, z - 15))}
              className="rounded border border-slate-200 px-2 py-0.5 font-mono"
            >
              -
            </button>
            <span className="w-10 text-center font-mono">{zoom}%</span>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(180, z + 15))}
              className="rounded border border-slate-200 px-2 py-0.5 font-mono"
            >
              +
            </button>
          </div>
          <div className="flex items-center gap-1">
            <button
              type="button"
              disabled={pageNumber <= 1}
              onClick={() => onPageChange(Math.max(1, pageNumber - 1))}
              className="rounded border border-slate-200 px-2 py-0.5 disabled:opacity-40"
            >
              Prev
            </button>
            <span className="px-1 font-mono">
              p.{pageNumber}/{pageCount}
            </span>
            <button
              type="button"
              disabled={pageNumber >= pageCount}
              onClick={() => onPageChange(Math.min(pageCount, pageNumber + 1))}
              className="rounded border border-slate-200 px-2 py-0.5 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {/* Page Strip with Ink Badges */}
      <div className="flex flex-wrap gap-1">
        {Array.from({ length: Math.min(pageCount, 32) }, (_, idx) => idx + 1).map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => onPageChange(p)}
            className={`rounded px-2 py-0.5 font-mono text-[11px] ${
              p === pageNumber
                ? "bg-slate-900 font-bold text-white"
                : annotatedPages.has(p)
                  ? "bg-emerald-100 font-semibold text-emerald-900"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200"
            }`}
          >
            {p}
          </button>
        ))}
      </div>

      {/* Interactive PDF + Apple Pencil Surface */}
      <div className="max-h-[76vh] overflow-auto rounded-xl border border-slate-200 bg-slate-100 p-2">
        <div
          className="relative mx-auto shadow-md"
          style={{ width: `${zoom}%`, maxWidth: "1100px" }}
        >
          <img
            src={pageUrl}
            alt={`Exam booklet page ${pageNumber}`}
            className="block w-full select-none rounded bg-white"
            draggable={false}
          />
          <canvas
            ref={canvasRef}
            width={1240}
            height={1754}
            onPointerDown={handlePointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            onPointerCancel={handlePointerUp}
            className="absolute inset-0 h-full w-full cursor-crosshair"
            style={{ touchAction: pencilOnly ? "pan-x pan-y pinch-zoom" : "none" }}
          />
        </div>
      </div>
    </div>
  );
}
