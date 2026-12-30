/**
 * Stitch `DESIGN.md` (`--cf-*`) Visualiser Panel for Zone-B CIANDLITHE Workbench.
 * Features:
 *   - Interactive SVG Chronology & Sep 2024–Jun 2025 RVH TBI Incapacity Swimlane
 *   - `@tanstack/store` Umbrella & Track Isolation Filter (`belfast_ni_umbrella`)
 *   - Bipartite SVG Case <-> Entity/Domain/Reference Network Graph
 *   - Multimodal Evidence Corroboration & Silence-Gap Heatmap (`tabular-nums`)
 */
import { useQuery } from "@tanstack/react-query";
import { useStore } from "@tanstack/react-store";
import { AlertTriangle, Network, RefreshCw } from "lucide-react";
import * as React from "react";

import { getApiBaseUrl } from "../../../../copilot/agui-bridge";
import {
  ciandlitheWorkbenchStore,
  monthOffsetToIsoPrefix,
  updateWorkbenchState,
} from "./workbenchStore";

interface TimelineEvent {
  event_id: string;
  case_id: string;
  lane: string;
  date_iso: string;
  label: string;
  actor: string;
  in_incapacity_window: boolean;
  track_isolation: string;
}

interface GraphNode {
  id: string;
  kind: string;
  label: string;
  title: string;
  jurisdiction: string;
  weight: number;
  safety_hold: boolean;
}

interface GraphEdge {
  source: string;
  target: string;
  weight: number;
  track_isolation: string;
}

interface CoverageRow {
  case_id: string;
  jurisdiction: string;
  modalities: Record<string, number>;
  total_artifacts: number;
  corroboration_index: number;
  p90_gap_days: number | null;
  contradiction_count: number;
  nipso_non_stay_warning: boolean;
}

interface VisualiserResponse {
  ok: boolean;
  timeline_events: TimelineEvent[];
  incapacity_windows: Array<{ window_id: string; label: string; start_iso: string; end_iso: string; note: string }>;
  graph_nodes: GraphNode[];
  graph_edges: GraphEdge[];
  modalities: string[];
  coverage_matrix: CoverageRow[];
}

export function CaseVisualiserPanel({ activeCaseId }: { activeCaseId: string }): React.ReactElement {
  const apiBase = getApiBaseUrl();
  const umbrella = useStore(ciandlitheWorkbenchStore, (s) => s.umbrellaFilter);
  const trackFilter = useStore(ciandlitheWorkbenchStore, (s) => s.trackFilter);
  const dateRange = useStore(ciandlitheWorkbenchStore, (s) => s.dateRangeMonths);
  const [selectedNodeId, setSelectedNodeId] = React.useState<string | null>(null);

  const visQuery = useQuery<VisualiserResponse>({
    queryKey: ["ciandlithe-visualiser", umbrella],
    queryFn: async () => {
      const qs = new URLSearchParams();
      if (umbrella !== "ALL") {
        qs.set("umbrella_group", umbrella);
      }
      const res = await fetch(`${apiBase}/api/sruth/ciandlithe/visualiser?${qs.toString()}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json() as Promise<VisualiserResponse>;
    },
  });

  if (visQuery.isLoading && !visQuery.data) {
    return (
      <main className="flex-1 p-4 sm:p-5">
        <div className="cf-card min-h-[320px] animate-pulse bg-[var(--cf-surface-2)]" />
      </main>
    );
  }
  if (visQuery.error || !visQuery.data) {
    return (
      <main className="flex-1 p-4 sm:p-5">
        <div
          className="cf-card space-y-2"
          style={{
            backgroundColor: "var(--cf-danger-bg)",
            borderColor: "var(--cf-danger-border)",
            color: "var(--cf-danger-text)",
          }}
        >
          <div className="font-semibold">Visualiser load error</div>
          <p className="text-xs">{visQuery.error ? (visQuery.error as Error).message : "Empty payload."}</p>
          <button
            type="button"
            onClick={() => void visQuery.refetch()}
            className="cf-btn-quiet inline-flex items-center gap-1 text-xs"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Retry
          </button>
        </div>
      </main>
    );
  }

  const data = visQuery.data;
  const startPrefix = monthOffsetToIsoPrefix(dateRange[0]);
  const endPrefix = monthOffsetToIsoPrefix(dateRange[1]);

  const filteredEvents = data.timeline_events.filter((ev) => {
    if (trackFilter !== "ALL" && ev.track_isolation !== trackFilter) return false;
    const ym = ev.date_iso.slice(0, 7);
    return ym >= startPrefix && ym <= endPrefix;
  });

  const caseNodes = data.graph_nodes.filter((n) => n.kind === "case").slice(0, 14);
  const entNodes = data.graph_nodes.filter((n) => n.kind !== "case").slice(0, 18);
  const leftPos = new Map(caseNodes.map((n, i) => [n.id, { x: 200, y: 36 + i * 32 }]));
  const rightPos = new Map(entNodes.map((n, i) => [n.id, { x: 580, y: 32 + i * 25 }]));
  const svgHeight = Math.max(caseNodes.length * 32 + 60, entNodes.length * 25 + 60, 260);

  return (
    <main className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-5">
      {/* Reactive Umbrella / Track / Window Controls */}
      <section className="cf-card flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="cf-eyebrow">Scope</span>
          <button
            type="button"
            onClick={() => updateWorkbenchState({ umbrellaFilter: "ALL" })}
            className={umbrella === "ALL" ? "cf-chip cf-chip-accent" : "cf-chip"}
          >
            All Cases
          </button>
          <button
            type="button"
            onClick={() => updateWorkbenchState({ umbrellaFilter: "belfast_ni_umbrella" })}
            className={umbrella === "belfast_ni_umbrella" ? "cf-chip cf-chip-gold" : "cf-chip"}
          >
            Belfast NI Umbrella
          </button>
          <button
            type="button"
            onClick={() => updateWorkbenchState({ umbrellaFilter: "bangor_ni_umbrella" })}
            className={umbrella === "bangor_ni_umbrella" ? "cf-chip cf-chip-gold" : "cf-chip"}
          >
            Bangor NI Umbrella (4 Cases)
          </button>
          <button
            type="button"
            onClick={() => updateWorkbenchState({ umbrellaFilter: "medical_malpractice" })}
            className={umbrella === "medical_malpractice" ? "cf-chip cf-chip-gold" : "cf-chip"}
          >
            Medical (HSE + NI HSC)
          </button>
          <button
            type="button"
            onClick={() => updateWorkbenchState({ umbrellaFilter: "educational_malpractice" })}
            className={umbrella === "educational_malpractice" ? "cf-chip cf-chip-gold" : "cf-chip"}
          >
            Education (QUB + NUIG)
          </button>
          <button
            type="button"
            onClick={() => updateWorkbenchState({ umbrellaFilter: "nihe_housing" })}
            className={umbrella === "nihe_housing" ? "cf-chip cf-chip-gold" : "cf-chip"}
          >
            NIHE Housing
          </button>
          <button
            type="button"
            onClick={() => updateWorkbenchState({ umbrellaFilter: "cross_border_eric_threat_and_contract" })}
            className={umbrella === "cross_border_eric_threat_and_contract" ? "cf-chip cf-chip-gold" : "cf-chip"}
          >
            eric_case (Dual-Track)
          </button>
          <span className="mx-1 text-[var(--cf-border)]">|</span>
          {(["ALL", "CIVIL_PRIMARY", "SHARED_FACT", "CRIMINAL_HOLD"] as const).map((trk) => (
            <button
              key={trk}
              type="button"
              onClick={() => updateWorkbenchState({ trackFilter: trk })}
              className={trackFilter === trk ? "cf-chip cf-chip-accent" : "cf-chip"}
            >
              {trk}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 text-xs text-[var(--cf-text-muted)] font-mono tabular-nums">
          <label className="inline-flex items-center gap-1.5">
            <span>From {startPrefix}</span>
            <input
              type="range"
              min={0}
              max={Math.max(0, dateRange[1] - 1)}
              value={dateRange[0]}
              onChange={(e) =>
                updateWorkbenchState({ dateRangeMonths: [Number(e.target.value), dateRange[1]] })
              }
            />
          </label>
          <label className="inline-flex items-center gap-1.5">
            <span>To {endPrefix}</span>
            <input
              type="range"
              min={Math.min(60, dateRange[0] + 1)}
              max={60}
              value={dateRange[1]}
              onChange={(e) =>
                updateWorkbenchState({ dateRangeMonths: [dateRange[0], Number(e.target.value)] })
              }
            />
          </label>
        </div>
      </section>

      {/* Chronology Swimlane */}
      <section className="cf-card space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="cf-eyebrow">Chronology &amp; Medical Incapacity Window</div>
            <h2 className="cf-display text-lg font-bold text-[var(--cf-text)]">
              Unified Timeline Swimlane ({filteredEvents.length} events shown)
            </h2>
          </div>
          <span
            className="rounded-full border px-2.5 py-0.5 text-[11px] font-semibold"
            style={{
              backgroundColor: "var(--cf-warn-bg)",
              borderColor: "var(--cf-warn-border)",
              color: "var(--cf-warn-text)",
            }}
          >
            Shaded Band: 2024-09 to 2025-06 RVH TBI Recovery Window
          </span>
        </div>
        {filteredEvents.length === 0 ? (
          <p className="text-xs text-[var(--cf-text-muted)]">
            No events match the active date range or track filter. Expand the range sliders above.
          </p>
        ) : (
          <div className="max-h-72 overflow-auto rounded-lg border border-[var(--cf-border)]">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text)]">
                <tr>
                  <th className="px-3 py-2">Date</th>
                  <th className="px-3 py-2">Case</th>
                  <th className="px-3 py-2">Lane</th>
                  <th className="px-3 py-2">Summary</th>
                  <th className="px-3 py-2">Flags</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--cf-border)]">
                {filteredEvents.slice(0, 120).map((ev) => (
                  <tr
                    key={`${ev.lane}-${ev.event_id}`}
                    style={ev.in_incapacity_window ? { backgroundColor: "var(--cf-warn-bg)" } : undefined}
                  >
                    <td className="px-3 py-1.5 font-mono tabular-nums whitespace-nowrap text-[var(--cf-text)]">
                      {ev.date_iso}
                    </td>
                    <td className="px-3 py-1.5 font-mono text-[11px] text-[var(--cf-text-muted)]">
                      {ev.case_id}
                    </td>
                    <td className="px-3 py-1.5">
                      <span className="cf-chip">{ev.lane}</span>
                    </td>
                    <td className="px-3 py-1.5 text-[var(--cf-text)]">{ev.label}</td>
                    <td className="px-3 py-1.5 whitespace-nowrap">
                      {ev.in_incapacity_window ? (
                        <span
                          className="rounded px-1.5 py-0.5 text-[10px] font-semibold"
                          style={{
                            backgroundColor: "var(--cf-gold-bg)",
                            color: "var(--cf-warn-text)",
                          }}
                        >
                          TBI Window
                        </span>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Bipartite SVG Case <-> Entity Network */}
      <section className="cf-card space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Network className="h-4 w-4 text-[var(--cf-accent)]" />
            <h3 className="text-sm font-bold text-[var(--cf-text)]">
              Bipartite Case ↔ Entity / Domain / Reference Graph
            </h3>
          </div>
          {selectedNodeId ? (
            <button
              type="button"
              onClick={() => setSelectedNodeId(null)}
              className="cf-chip cf-chip-accent"
            >
              Clear focus
            </button>
          ) : null}
        </div>
        <div className="overflow-x-auto rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-2">
          <svg
            viewBox={`0 0 820 ${svgHeight}`}
            className="w-full min-w-[680px]"
            role="img"
            aria-label="Bipartite graph linking cases to shared domains, postcodes, and reference numbers"
          >
            {data.graph_edges.map((e, i) => {
              const p1 = leftPos.get(e.source);
              const p2 = rightPos.get(e.target);
              if (!p1 || !p2) return null;
              const active =
                !selectedNodeId || selectedNodeId === e.source || selectedNodeId === e.target;
              const isCrim = e.track_isolation === "CRIMINAL_HOLD";
              return (
                <line
                  key={`${e.source}-${e.target}-${i}`}
                  x1={p1.x}
                  y1={p1.y}
                  x2={p2.x}
                  y2={p2.y}
                  stroke={isCrim ? "var(--cf-rowan)" : "var(--cf-accent)"}
                  strokeOpacity={active ? 0.55 : 0.08}
                  strokeWidth={active ? 1.8 : 1}
                />
              );
            })}
            {caseNodes.map((n) => {
              const p = leftPos.get(n.id)!;
              const focused = selectedNodeId === n.id || n.id === `case::${activeCaseId}`;
              return (
                <g
                  key={n.id}
                  onClick={() => setSelectedNodeId(selectedNodeId === n.id ? null : n.id)}
                  style={{ cursor: "pointer" }}
                >
                  <circle
                    cx={p.x}
                    cy={p.y}
                    r={focused ? 7 : 5}
                    fill={focused ? "var(--cf-gold)" : "var(--cf-accent)"}
                  />
                  <text
                    x={p.x - 10}
                    y={p.y + 4}
                    textAnchor="end"
                    fontSize="10"
                    fontFamily="var(--font-mono)"
                    fill="var(--cf-text)"
                  >
                    {n.label}
                  </text>
                </g>
              );
            })}
            {entNodes.map((n) => {
              const p = rightPos.get(n.id)!;
              const focused = selectedNodeId === n.id;
              return (
                <g
                  key={n.id}
                  onClick={() => setSelectedNodeId(selectedNodeId === n.id ? null : n.id)}
                  style={{ cursor: "pointer" }}
                >
                  <rect
                    x={p.x - 4}
                    y={p.y - 4}
                    width={8}
                    height={8}
                    rx={2}
                    fill={n.safety_hold ? "var(--cf-rowan)" : focused ? "var(--cf-gold)" : "var(--cf-repo)"}
                  />
                  <text
                    x={p.x + 10}
                    y={p.y + 4}
                    textAnchor="start"
                    fontSize="10"
                    fontFamily="var(--font-mono)"
                    fill="var(--cf-text)"
                  >
                    {n.label}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      </section>

      {/* Multimodal Coverage Heatmap */}
      <section className="cf-card space-y-3">
        <h3 className="text-sm font-bold text-[var(--cf-text)]">
          Case × Modality Corroboration &amp; Silence-Gap Heatmap
        </h3>
        <div className="overflow-x-auto rounded-lg border border-[var(--cf-border)]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text)]">
              <tr>
                <th className="px-3 py-2">Case</th>
                <th className="px-2 py-2">Jur.</th>
                {data.modalities.map((m) => (
                  <th key={m} className="px-2 py-2 text-right font-mono text-[10px]">
                    {m}
                  </th>
                ))}
                <th className="px-2 py-2 text-right">Corrob.</th>
                <th className="px-2 py-2 text-right">P90 Gap (d)</th>
                <th className="px-2 py-2">Alert</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--cf-border)] font-mono tabular-nums">
              {data.coverage_matrix.map((row) => (
                <tr key={row.case_id}>
                  <td className="px-3 py-1.5 text-[11px] font-semibold text-[var(--cf-text)]">
                    {row.case_id}
                  </td>
                  <td className="px-2 py-1.5 text-[10px] text-[var(--cf-text-muted)]">
                    {row.jurisdiction}
                  </td>
                  {data.modalities.map((m) => {
                    const cnt = row.modalities[m] ?? 0;
                    const opacity = cnt === 0 ? 0 : Math.min(0.85, 0.18 + Math.log10(cnt + 1) * 0.28);
                    return (
                      <td
                        key={m}
                        className="px-2 py-1.5 text-right text-[11px]"
                        style={
                          cnt > 0
                            ? {
                                backgroundColor: `color-mix(in srgb, var(--cf-accent) ${Math.round(opacity * 100)}%, transparent)`,
                                color: "var(--cf-text)",
                              }
                            : { color: "var(--cf-text-muted)" }
                        }
                      >
                        {cnt > 0 ? cnt : "·"}
                      </td>
                    );
                  })}
                  <td className="px-2 py-1.5 text-right text-[var(--cf-text)]">
                    {row.corroboration_index.toFixed(2)}
                  </td>
                  <td className="px-2 py-1.5 text-right text-[var(--cf-text-muted)]">
                    {row.p90_gap_days != null ? row.p90_gap_days.toFixed(0) : "—"}
                  </td>
                  <td className="px-2 py-1.5">
                    {row.nipso_non_stay_warning ? (
                      <span
                        className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 font-sans text-[10px] font-semibold"
                        style={{
                          backgroundColor: "var(--cf-danger-bg)",
                          color: "var(--cf-danger-text)",
                        }}
                      >
                        <AlertTriangle className="h-3 w-3" /> NIPSO Non-Stay
                      </span>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
