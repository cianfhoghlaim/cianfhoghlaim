/**
 * Stitch `DESIGN.md` (`--cf-*`) Duck Triad Analyser & Interactive Marimo Notebook Hub.
 * Features:
 *   - Guarded Read-Only DuckDB / DuckLake Cross-Zone SQL Studio (`SELECT`/`WITH` only)
 *   - 12 one-click legal & statistical presets (incl. private cases × Zone-A BLIG Parquet)
 *   - Interactive Quantum / Corroboration Sensitivity Simulator (currency-locked GBP / EUR)
 *   - 6-Notebook Marimo Hub with copyable launch commands & optional local `:2718` iframe embed
 */
import { useMutation } from "@tanstack/react-query";
import { useStore } from "@tanstack/react-store";
import { BookOpen, Copy, Database, ExternalLink, Play, Shield } from "lucide-react";
import * as React from "react";

import { getApiBaseUrl } from "../../../../copilot/agui-bridge";
import { ciandlitheWorkbenchStore } from "./workbenchStore";

interface SqlPreset {
  id: string;
  label: string;
  description: string;
  sql: string;
}

interface QueryResult {
  ok: boolean;
  error?: string;
  columns: string[];
  rows: Array<Array<string | number | boolean | null>>;
  row_count: number;
  truncated: boolean;
  elapsed_ms: number;
  zone_a_joined_available: boolean;
}

interface NotebookItem {
  id: string;
  title: string;
  rel_path: string;
  role: string;
  port: string;
}

export function DuckTriadAnalyserPanel({
  presets,
  notebooks,
}: {
  presets: SqlPreset[];
  notebooks: NotebookItem[];
}): React.ReactElement {
  const apiBase = getApiBaseUrl();
  const marimoBaseUrl = useStore(ciandlitheWorkbenchStore, (s) => s.marimoBaseUrl);
  const [sql, setSql] = React.useState<string>(
    presets[0]?.sql ??
      "SELECT case_id, jurisdiction, artifact_count FROM ciandlithe_private.case_studies_catalog ORDER BY artifact_count DESC",
  );
  const [activePresetLabel, setActivePresetLabel] = React.useState<string>(
    presets[0]?.label ?? "Custom Read-Only Query",
  );
  const [simCurrency, setSimCurrency] = React.useState<"GBP" | "EUR">("GBP");
  const [simCorrob, setSimCorrob] = React.useState<number>(0.65);
  const [simSpecial, setSimSpecial] = React.useState<number>(4500);
  const [embedNotebook, setEmbedNotebook] = React.useState<NotebookItem | null>(null);
  const [copiedId, setCopiedId] = React.useState<string | null>(null);

  const queryMut = useMutation({
    mutationFn: async (statement: string) => {
      const res = await fetch(`${apiBase}/api/sruth/ciandlithe/duck-triad-query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sql: statement, max_rows: 250 }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json() as Promise<QueryResult>;
    },
  });

  const qData = queryMut.data;
  const baseLow = simCurrency === "GBP" ? 3500 : 5000;
  const baseHigh = simCurrency === "GBP" ? 28000 : 35000;
  const estP10 = Math.round(baseLow + simSpecial * 0.6);
  const estP50 = Math.round(baseLow + (baseHigh - baseLow) * (0.35 + 0.4 * simCorrob) + simSpecial);
  const estP90 = Math.round(baseHigh + simSpecial * 1.15);

  return (
    <main className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-5">
      {/* Guarded Read-Only SQL Studio */}
      <section className="cf-card space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="cf-eyebrow">DuckDB + DuckLake + Inbound Zone-A BLIG Parquet</div>
            <h2 className="cf-display text-lg font-bold text-[var(--cf-text)]">
              Guarded Read-Only Cross-Zone SQL Analyser
            </h2>
          </div>
          <span className="cf-chip cf-layer-data inline-flex items-center gap-1">
            <Shield className="h-3 w-3" /> SELECT/WITH Only · zero egress
          </span>
        </div>

        {/* 12 Curated Presets */}
        <div className="flex flex-wrap gap-1.5">
          {presets.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => {
                setSql(p.sql);
                setActivePresetLabel(p.label);
                queryMut.mutate(p.sql);
              }}
              className="cf-chip hover:border-[var(--cf-accent)] text-left"
              title={p.description}
            >
              {p.label}
            </button>
          ))}
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between text-[11px] text-[var(--cf-text-muted)]">
            <span>{activePresetLabel}</span>
            <button
              type="button"
              onClick={() => queryMut.mutate(sql)}
              disabled={queryMut.isPending}
              className="cf-btn inline-flex items-center gap-1.5"
            >
              <Play className="h-3.5 w-3.5" />
              {queryMut.isPending ? "Querying…" : "Run Read-Only Query"}
            </button>
          </div>
          <textarea
            value={sql}
            onChange={(e) => setSql(e.target.value)}
            rows={4}
            spellCheck={false}
            className="w-full rounded-lg border border-[var(--cf-code-border)] bg-[var(--cf-code-bg)] p-3 font-mono text-xs text-[var(--cf-code-text)]"
          />
        </div>

        {qData ? (
          qData.ok ? (
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-3 font-mono text-[11px] text-[var(--cf-text-muted)] tabular-nums">
                <span>
                  <Database className="mr-1 inline h-3 w-3" />
                  {qData.row_count} row(s){qData.truncated ? " (truncated at 250)" : ""}
                </span>
                <span>{qData.elapsed_ms.toFixed(1)} ms</span>
                <span>Zone-A BLIG Parquet: {qData.zone_a_joined_available ? "MOUNTED" : "absent"}</span>
              </div>
              <div className="max-h-72 overflow-auto rounded-lg border border-[var(--cf-border)]">
                <table className="w-full text-left text-xs">
                  <thead className="sticky top-0 border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text)]">
                    <tr>
                      {qData.columns.map((col) => (
                        <th key={col} className="whitespace-nowrap px-3 py-2 font-mono text-[11px]">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--cf-border)] font-mono text-[11px] tabular-nums">
                    {qData.rows.map((r, ri) => (
                      <tr key={ri}>
                        {r.map((cell, ci) => (
                          <td key={ci} className="max-w-xs truncate px-3 py-1.5 text-[var(--cf-text)]">
                            {cell === null ? "NULL" : String(cell)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div
              className="rounded-lg border p-3 text-xs font-mono"
              style={{
                backgroundColor: "var(--cf-danger-bg)",
                borderColor: "var(--cf-danger-border)",
                color: "var(--cf-danger-text)",
              }}
            >
              {qData.error}
            </div>
          )
        ) : null}
      </section>

      {/* Interactive Quantum & Corroboration Sensitivity Simulator */}
      <section className="cf-card space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="cf-eyebrow">Reference-Only Sensitivity Model</div>
            <h3 className="text-sm font-bold text-[var(--cf-text)]">
              Indicative Quantum Range Simulator ({simCurrency} Locked)
            </h3>
          </div>
          <div className="inline-flex gap-1">
            {(["GBP", "EUR"] as const).map((cur) => (
              <button
                key={cur}
                type="button"
                onClick={() => setSimCurrency(cur)}
                className={simCurrency === cur ? "cf-chip cf-chip-accent" : "cf-chip"}
              >
                {cur}
              </button>
            ))}
          </div>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 text-xs">
          <label className="space-y-1">
            <span className="font-mono text-[var(--cf-text-muted)] tabular-nums">
              Corroboration completeness index: {simCorrob.toFixed(2)}
            </span>
            <input
              type="range"
              min={0.1}
              max={1.0}
              step={0.05}
              value={simCorrob}
              onChange={(e) => setSimCorrob(Number(e.target.value))}
              className="w-full"
            />
          </label>
          <label className="space-y-1">
            <span className="font-mono text-[var(--cf-text-muted)] tabular-nums">
              Estimated special damages ({simCurrency}): {simSpecial.toLocaleString()}
            </span>
            <input
              type="range"
              min={0}
              max={25000}
              step={500}
              value={simSpecial}
              onChange={(e) => setSimSpecial(Number(e.target.value))}
              className="w-full"
            />
          </label>
        </div>
        <div className="grid grid-cols-3 gap-3">
          <RangeCard label="P10 (Low)" value={`${simCurrency} ${estP10.toLocaleString()}`} />
          <RangeCard label="P50 (Midpoint)" value={`${simCurrency} ${estP50.toLocaleString()}`} highlight />
          <RangeCard label="P90 (Upper)" value={`${simCurrency} ${estP90.toLocaleString()}`} />
        </div>
        <p className="text-[11px] text-[var(--cf-text-muted)]">
          <code>reference_only = true</code> · <code>analyst_review_required = true</code> ·{" "}
          <code>automated_submission_allowed = false</code>. Solicitor review required.
        </p>
      </section>

      {/* Interactive Marimo Notebook Suite Hub */}
      <section className="cf-card space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-[var(--cf-accent)]" />
            <h3 className="text-sm font-bold text-[var(--cf-text)]">
              Interactive CIANDLITHE Marimo Notebook Suite ({notebooks.length} notebooks)
            </h3>
          </div>
          {embedNotebook ? (
            <button
              type="button"
              onClick={() => setEmbedNotebook(null)}
              className="cf-chip cf-chip-accent"
            >
              Close Embed
            </button>
          ) : null}
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {notebooks.map((nb) => {
            const cmd = `uv run marimo edit ${nb.rel_path} --port ${nb.port}`;
            return (
              <div
                key={nb.id}
                className="flex flex-col justify-between rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3 space-y-2 text-xs"
              >
                <div>
                  <div className="font-semibold text-[var(--cf-text)]">{nb.title}</div>
                  <p className="mt-0.5 text-[11px] text-[var(--cf-text-muted)]">{nb.role}</p>
                  <code className="mt-1 block truncate text-[10px] text-[var(--cf-accent)]">
                    {nb.rel_path}
                  </code>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <button
                    type="button"
                    onClick={() => {
                      navigator.clipboard?.writeText(cmd).catch(() => {});
                      setCopiedId(nb.id);
                      setTimeout(() => setCopiedId(null), 1500);
                    }}
                    className="cf-btn-quiet inline-flex items-center gap-1 text-[11px]"
                  >
                    <Copy className="h-3 w-3" /> {copiedId === nb.id ? "Copied" : "Copy Launch Cmd"}
                  </button>
                  <button
                    type="button"
                    onClick={() => setEmbedNotebook(nb)}
                    className="cf-btn inline-flex items-center gap-1 text-[11px]"
                  >
                    <ExternalLink className="h-3 w-3" /> Embed :{nb.port}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
        {embedNotebook ? (
          <div className="overflow-hidden rounded-lg border border-[var(--cf-border)]">
            <div className="bg-[var(--cf-surface-2)] px-3 py-1.5 text-[11px] text-[var(--cf-text-muted)] font-mono">
              Local embed target: {marimoBaseUrl}/{embedNotebook.rel_path} (start with{" "}
              <code>uv run marimo edit {embedNotebook.rel_path} --port {embedNotebook.port}</code>)
            </div>
            <iframe
              title={embedNotebook.title}
              src={`http://127.0.0.1:${embedNotebook.port}/`}
              sandbox="allow-scripts allow-same-origin allow-downloads allow-popups allow-forms"
              className="h-[540px] w-full bg-[var(--cf-surface)]"
            />
          </div>
        ) : null}
      </section>
    </main>
  );
}

function RangeCard({
  label,
  value,
  highlight,
}: {
  label: string;
  value: string;
  highlight?: boolean;
}) {
  return (
    <div
      className="rounded-lg border p-3"
      style={
        highlight
          ? {
              backgroundColor: "var(--cf-accent-soft)",
              borderColor: "var(--cf-accent)",
            }
          : {
              backgroundColor: "var(--cf-surface-2)",
              borderColor: "var(--cf-border)",
            }
      }
    >
      <div className="cf-eyebrow">{label}</div>
      <div className="mt-0.5 font-mono text-base font-bold tabular-nums text-[var(--cf-text)]">
        {value}
      </div>
    </div>
  );
}
