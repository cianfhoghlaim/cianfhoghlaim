/**
 * Read-only / HITL-gated H3_HEXAGON Road-Risk Briefing Panel.
 *
 * Guarantees:
 * - Strictly scores physical `H3_HEXAGON` cells (zero PII / citizen / ANPR fields).
 * - Surfaces licence quarantine status blocking NC datasets (`FABDEM`, `OSNI 2010`, `OPW floodinfo.ie`, `Tailte MapGenie`).
 * - Requires explicit human supervisor approval callback (never auto-submits).
 */
import * as React from "react";

export interface RoadRiskFactorBreakdown {
  exposureNorm: number;
  kinematicOverrunNorm: number;
  disruptionNorm: number;
  temporalCohortNorm: number;
  hospitalIsolationNorm: number;
}

export interface RoadRiskCellSummary {
  cellId: string;
  jurisdiction: "IE" | "NI" | "ENG" | "BI_SHARED";
  score: number;
  riskBand: "LOW" | "MODERATE" | "HIGH" | "CRITICAL";
  entityScope: "H3_HEXAGON";
  ingestMode: "streaming_risingwave" | "batch_duckdb_fallback";
  factors: RoadRiskFactorBreakdown;
  signalPhasingMode?: "ROI_DIRECT_RED_TO_GREEN" | "UK_NI_RED_AMBER_2S";
  structuralMaskApplied?: boolean;
}

export interface RoadRiskHitlPanelProps {
  cell: RoadRiskCellSummary;
  onApproveBrief?: (cellId: string, supervisorNote: string) => void;
}

const QUARANTINED_DATASETS = [
  { key: "fabdem_v1_2", label: "FABDEM v1.2", reason: "CC BY-NC-SA 4.0" },
  { key: "osni_2010_lidar", label: "OSNI 2010 LiDAR", reason: "Unsupported LPS licence" },
  { key: "opw_floodinfo_ie", label: "OPW floodinfo.ie", reason: "CC BY-NC-ND 4.0" },
  { key: "tailte_mapgenie", label: "Tailte MapGenie", reason: "CYAL50441960 non-commercial" },
] as const;

const FACTOR_LABELS: Array<{ key: keyof RoadRiskFactorBreakdown; label: string }> = [
  { key: "exposureNorm", label: "1. Exposure & 44t HGV Load" },
  { key: "kinematicOverrunNorm", label: "2. Kinematic Overrun (Stop/Skid/Dilemma)" },
  { key: "disruptionNorm", label: "3. Active Disruption / Diversion" },
  { key: "temporalCohortNorm", label: "4. Temporal Cohort Window" },
  { key: "hospitalIsolationNorm", label: "5. Hospital Isolation (OSRM)" },
];

function bandBadgeClass(band: RoadRiskCellSummary["riskBand"]): string {
  switch (band) {
    case "CRITICAL":
      return "bg-red-950 text-red-300 ring-1 ring-red-500/50";
    case "HIGH":
      return "bg-orange-950 text-orange-300 ring-1 ring-orange-500/50";
    case "MODERATE":
      return "bg-amber-950 text-amber-300 ring-1 ring-amber-500/50";
    default:
      return "bg-emerald-950 text-emerald-300 ring-1 ring-emerald-500/50";
  }
}

export interface HitlApprovalLogEntry {
  cellId: string;
  timestamp: string;
  jurisdiction: RoadRiskCellSummary["jurisdiction"];
  riskBand: RoadRiskCellSummary["riskBand"];
  supervisorNote: string;
  entityScope: "H3_HEXAGON";
}

const HITL_LOG_STORAGE_KEY = "cianchosaint.hitl_approval_log.v1";

function loadApprovalLog(): HitlApprovalLogEntry[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(HITL_LOG_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as HitlApprovalLogEntry[]) : [];
  } catch {
    return [];
  }
}

export function RoadRiskHitlPanel({
  cell,
  onApproveBrief,
}: RoadRiskHitlPanelProps): React.ReactElement {
  const [supervisorNote, setSupervisorNote] = React.useState("");
  const [approvalLog, setApprovalLog] = React.useState<HitlApprovalLogEntry[]>(() => loadApprovalLog());

  const latestForCell = approvalLog.find((entry) => entry.cellId === cell.cellId) ?? null;
  const isApproved = latestForCell !== null;

  React.useEffect(() => {
    setSupervisorNote("");
  }, [cell.cellId]);

  function handleApprove(): void {
    if (!onApproveBrief) return;
    const note = supervisorNote.trim();
    const entry: HitlApprovalLogEntry = {
      cellId: cell.cellId,
      timestamp: new Date().toISOString(),
      jurisdiction: cell.jurisdiction,
      riskBand: cell.riskBand,
      supervisorNote: note,
      entityScope: "H3_HEXAGON",
    };
    const next = [entry, ...approvalLog.filter((e) => e.cellId !== cell.cellId)].slice(0, 25);
    setApprovalLog(next);
    if (typeof window !== "undefined") {
      try {
        window.localStorage.setItem(HITL_LOG_STORAGE_KEY, JSON.stringify(next));
      } catch {
        // Ignore storage quota errors in restricted browsing contexts
      }
    }
    onApproveBrief(cell.cellId, note);
  }

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs text-slate-200 space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
        <div className="space-y-0.5">
          <div className="flex items-center gap-2">
            <span className="rounded bg-cyan-950 px-2 py-0.5 font-mono text-[10px] font-bold text-cyan-300 ring-1 ring-cyan-500/40">
              SCOPE: {cell.entityScope} ONLY · ZERO PII
            </span>
            <span className={`rounded px-2 py-0.5 text-[10px] font-bold ${bandBadgeClass(cell.riskBand)}`}>
              {cell.riskBand} ({cell.score.toFixed(2)})
            </span>
          </div>
          <h3 className="text-sm font-bold text-white">
            Hex Cell <code className="text-cyan-300">{cell.cellId}</code> · {cell.jurisdiction}
          </h3>
        </div>
        <div className="flex flex-col items-end gap-1 text-[10px] text-slate-400">
          <span>
            Feed:{" "}
            <code className="text-slate-200">
              {cell.ingestMode === "streaming_risingwave" ? "RisingWave 15m Live" : "DuckDB Batch Fallback"}
            </code>
          </span>
          {cell.signalPhasingMode && (
            <span>
              Signal phasing: <code className="text-slate-200">{cell.signalPhasingMode}</code>
            </span>
          )}
          {cell.structuralMaskApplied && (
            <span className="text-emerald-400">Bridge/canopy structural mask active</span>
          )}
        </div>
      </header>

      {/* 5-Factor Score Breakdown */}
      <div className="space-y-2">
        <div className="font-semibold text-slate-300">5-Factor Expected Road-Harm Breakdown</div>
        {FACTOR_LABELS.map(({ key, label }) => {
          const val = Math.max(0, Math.min(1, cell.factors[key]));
          const pct = Math.round(val * 100);
          return (
            <div key={key} className="space-y-1">
              <div className="flex items-center justify-between text-[11px]">
                <span className="text-slate-300">{label}</span>
                <span className="font-mono text-slate-100">{val.toFixed(2)}</span>
              </div>
              <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className={
                    val >= 0.75
                      ? "h-full bg-red-500"
                      : val >= 0.55
                        ? "h-full bg-orange-400"
                        : "h-full bg-cyan-400"
                  }
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* Licence Quarantine Status */}
      <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1.5">
        <div className="font-semibold text-slate-300">Licence Quarantine Gate (Hard-Blocked)</div>
        <div className="grid grid-cols-1 gap-1 sm:grid-cols-2">
          {QUARANTINED_DATASETS.map((ds) => (
            <div key={ds.key} className="flex items-center justify-between rounded bg-slate-900 px-2 py-1 text-[10px]">
              <span className="font-mono text-rose-300">BLOCKED · {ds.label}</span>
              <span className="text-slate-400">{ds.reason}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Explicit HITL Supervisor Approval Gate (No Auto-Submit) */}
      <div className="space-y-2 border-t border-slate-800 pt-3">
        <label className="block text-[11px] font-semibold text-slate-300" htmlFor={`hitl-note-${cell.cellId}`}>
          Supervisor Review Note (mandatory human sign-off; no auto-submit)
        </label>
        <textarea
          id={`hitl-note-${cell.cellId}`}
          value={supervisorNote}
          onChange={(e) => setSupervisorNote(e.target.value)}
          rows={2}
          placeholder="Document proportionality check & operational context before releasing brief..."
          className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100 placeholder:text-slate-500"
        />
        <div className="flex items-center justify-between gap-2">
          <span className="text-[10px] text-slate-400">
            {isApproved
              ? "Approved by supervisor (draft ready for export)."
              : "Awaiting explicit supervisor approval."}
          </span>
          <button
            type="button"
            disabled={!onApproveBrief || isApproved}
            onClick={handleApprove}
            className={
              "rounded-lg px-3 py-1.5 text-xs font-semibold transition " +
              (isApproved
                ? "bg-emerald-900 text-emerald-200 cursor-default"
                : onApproveBrief
                  ? "bg-cyan-600 text-white hover:bg-cyan-500"
                  : "bg-slate-800 text-slate-500 cursor-not-allowed")
            }
          >
            {isApproved ? "Supervisor Approved" : "Approve Briefing Draft (HITL)"}
          </button>
        </div>

        {approvalLog.length > 0 && (
          <div className="mt-2 rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 space-y-1.5">
            <div className="flex items-center justify-between text-[10px] font-semibold text-slate-300">
              <span>Session HITL Audit Log ({approvalLog.length} · localStorage, zero PII)</span>
              <span className="font-mono text-emerald-400">entityScope=H3_HEXAGON</span>
            </div>
            <div className="max-h-28 space-y-1 overflow-y-auto">
              {approvalLog.map((entry) => (
                <div
                  key={`${entry.cellId}-${entry.timestamp}`}
                  className="flex flex-wrap items-center justify-between gap-2 rounded bg-slate-900 px-2 py-1 text-[10px]"
                >
                  <span className="font-mono text-cyan-300">
                    {entry.cellId} · {entry.jurisdiction} · {entry.riskBand}
                  </span>
                  <span className="text-slate-400">{entry.supervisorNote || "(no note)"}</span>
                  <span className="font-mono text-slate-500">{entry.timestamp.slice(0, 19)}Z</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
