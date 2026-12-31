"""TanStack Start 1.0 + Convex + Google ADK Native Jupyter Workbench Component.

Renders pre-rendered `.ipynb` JSON cell snapshots instantly without Pyodide WASM,
links directly to self-hosted JupyterLab (`https://jupyter.cianfhoghlaim.ie`) and
Google Colab (Zone-A only), and surfaces live run status when wired to self-hosted Convex.
"""

import React, { useMemo, useState } from "react";

export interface JupyterCellSnapshot {
  id: string;
  cell_type: "markdown" | "code" | "raw";
  source: string;
  tags?: string[];
}

export interface JupyterWorkbenchProps {
  slug: string;
  title?: string;
  zone?: "A" | "B";
  cells?: JupyterCellSnapshot[];
  jupyterBaseUrl?: string;
  convexRunStatus?: "idle" | "queued" | "running" | "completed" | "failed";
  onRunWithAdk?: (slug: string) => void;
}

export function JupyterWorkbench({
  slug,
  title,
  zone = "A",
  cells = [],
  jupyterBaseUrl = "https://jupyter.cianfhoghlaim.ie",
  convexRunStatus = "idle",
  onRunWithAdk,
}: JupyterWorkbenchProps) {
  const [filter, setFilter] = useState<"all" | "markdown" | "code">("all");

  const visibleCells = useMemo(() => {
    if (filter === "all") return cells;
    return cells.filter((c) => c.cell_type === filter);
  }, [cells, filter]);

  const labUrl = `${jupyterBaseUrl.replace(/\/+$/, "")}/lab/tree/jupyter/${slug}.ipynb`;
  const colabUrl = `https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/notebooks/jupyter/${slug}.ipynb`;

  return (
    <section
      className="rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-neutral-950 overflow-hidden"
      data-testid="jupyter-workbench"
    >
      <header className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 border-b border-neutral-200 dark:border-neutral-800 bg-neutral-50 dark:bg-neutral-900">
        <div className="min-w-0">
          <h3 className="text-sm font-semibold truncate">{title ?? slug}</h3>
          <p className="text-xs text-neutral-500">
            <code>notebooks/jupyter/{slug}.ipynb</code> · Zone {zone} · Status:{" "}
            <span className="font-medium">{convexRunStatus}</span>
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <button
            type="button"
            onClick={() => setFilter("all")}
            className={`px-2 py-1 rounded border ${filter === "all" ? "bg-neutral-900 text-white dark:bg-white dark:text-neutral-900" : "border-neutral-300 dark:border-neutral-700"}`}
          >
            All ({cells.length})
          </button>
          <button
            type="button"
            onClick={() => setFilter("code")}
            className={`px-2 py-1 rounded border ${filter === "code" ? "bg-neutral-900 text-white dark:bg-white dark:text-neutral-900" : "border-neutral-300 dark:border-neutral-700"}`}
          >
            Code
          </button>
          <button
            type="button"
            onClick={() => setFilter("markdown")}
            className={`px-2 py-1 rounded border ${filter === "markdown" ? "bg-neutral-900 text-white dark:bg-white dark:text-neutral-900" : "border-neutral-300 dark:border-neutral-700"}`}
          >
            Notes
          </button>
          {onRunWithAdk && (
            <button
              type="button"
              onClick={() => onRunWithAdk(slug)}
              className="px-2.5 py-1 rounded bg-emerald-600 hover:bg-emerald-700 text-white font-medium"
            >
              Run via ADK
            </button>
          )}
          <a
            href={labUrl}
            target="_blank"
            rel="noreferrer"
            className="px-2.5 py-1 rounded border border-neutral-300 dark:border-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800"
          >
            Open JupyterLab
          </a>
          {zone === "A" && (
            <a
              href={colabUrl}
              target="_blank"
              rel="noreferrer"
              className="px-2.5 py-1 rounded border border-amber-400/60 text-amber-700 dark:text-amber-300 hover:bg-amber-50 dark:hover:bg-amber-950/30"
            >
              Open in Colab
            </a>
          )}
        </div>
      </header>

      <div className="divide-y divide-neutral-200 dark:divide-neutral-800 max-h-[640px] overflow-y-auto">
        {visibleCells.length === 0 ? (
          <div className="p-6 text-sm text-neutral-500">
            No pre-rendered cell snapshots loaded. Open in JupyterLab or run{" "}
            <code>uv run python scripts/notebooks/marimo_to_jupyter.py --export-snapshots</code>.
          </div>
        ) : (
          visibleCells.map((cell, i) => (
            <div key={cell.id || i} className="p-4">
              <div className="text-[11px] uppercase tracking-wide text-neutral-400 mb-1.5">
                {cell.cell_type} · cell {i + 1}
              </div>
              {cell.cell_type === "code" ? (
                <pre className="p-3 rounded-lg bg-neutral-950 text-neutral-100 text-xs overflow-x-auto leading-relaxed">
                  <code>{cell.source}</code>
                </pre>
              ) : (
                <div className="prose prose-sm dark:prose-invert max-w-none whitespace-pre-wrap text-sm">
                  {cell.source}
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </section>
  );
}
