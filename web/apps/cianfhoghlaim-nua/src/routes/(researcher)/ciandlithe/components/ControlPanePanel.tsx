/**
 * Stitch `DESIGN.md` (`--cf-*`) Control Pane for Zone-B CIANDLITHE Workbench.
 * Features:
 *   - 3-Plane & Local Tier-3 Service Health Matrix (`.cf-card`, `.cf-layer-*`, `tabular-nums`)
 *   - 12-Gate Private Self-Healing Flight Explainer + one-click Run (`self-heal`)
 *   - Interactive `vault_cli` Stage Runner (`@tanstack/react-form`, dry-run default)
 *   - 8-Account Multi-Provider Email Registry & Export Drop Readiness Table
 *   - Embedded Zone-A `FrozenDuckLakeWasmExplorer` (`vertical="ciandlithe"`)
 */
import { useForm } from "@tanstack/react-form";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  HardDrive,
  Mail,
  Play,
  RefreshCw,
  Server,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import * as React from "react";

import { FrozenDuckLakeWasmExplorer } from "../../../../components/lakehouse/FrozenDuckLakeWasmExplorer";
import { getApiBaseUrl } from "../../../../copilot/agui-bridge";

interface FlightCheck {
  id: string;
  label: string;
  passed: boolean;
  detail: string;
}

interface FlightReport {
  ok: boolean;
  checks_passed: number;
  checks_total: number;
  checks: FlightCheck[];
  healed_actions: Array<{ check_id: string; action: string }>;
  generated_at_utc?: string;
}

interface EmailAccountRow {
  account_slug: string;
  provider: string;
  acquisition_mode: string;
  imap_host: string;
  export_subdir: string;
  drop_dir_exists: boolean;
  drop_file_count: number;
  infisical_user_ref: string;
  infisical_secret_ref: string;
  enabled: boolean;
}

interface ServiceProbe {
  plane: string;
  name: string;
  port: number;
  up: boolean;
}

interface PrivateSnapshot {
  name: string;
  bytes: number;
  updated_at_utc: string;
}

export interface ControlPaneSnapshot {
  ok: boolean;
  db_exists: boolean;
  db_path: string;
  exports_dir: string;
  exports_dir_exists: boolean;
  snapshots_dir: string;
  totals: {
    cases: number;
    artifacts: number;
    spans: number;
    email_turns: number;
    entities: number;
    queries: number;
    discovery_hits: number;
    estimates: number;
  };
  custody_summary: { status: string; entries_checked: number; broken_links: number };
  flight: FlightReport | null;
  email_accounts: EmailAccountRow[];
  private_snapshots: PrivateSnapshot[];
  services: ServiceProbe[];
  zone_a_blig_available: boolean;
}

const ALLOWLISTED_STAGES = [
  "self-heal",
  "intake",
  "email-sync",
  "extract-lexicon",
  "discover-emails",
  "case-stats",
] as const;

export function ControlPanePanel({ activeCaseId }: { activeCaseId: string }): React.ReactElement {
  const apiBase = getApiBaseUrl();
  const queryClient = useQueryClient();
  const [stageOutput, setStageOutput] = React.useState<string>("");

  const cpQuery = useQuery<ControlPaneSnapshot>({
    queryKey: ["ciandlithe-control-pane"],
    queryFn: async () => {
      const res = await fetch(`${apiBase}/api/sruth/ciandlithe/control-pane`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json() as Promise<ControlPaneSnapshot>;
    },
  });

  const runStageMut = useMutation({
    mutationFn: async (payload: { stage: string; dry_run: boolean; case_id?: string }) => {
      const res = await fetch(`${apiBase}/api/sruth/ciandlithe/run-stage`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json() as Promise<Record<string, unknown>>;
    },
    onSuccess: (data) => {
      setStageOutput(JSON.stringify(data, null, 2));
      void queryClient.invalidateQueries({ queryKey: ["ciandlithe-control-pane"] });
      void queryClient.invalidateQueries({ queryKey: ["ciandlithe-portfolio"] });
      void queryClient.invalidateQueries({ queryKey: ["ciandlithe-email-discovery-stats"] });
    },
    onError: (err) => {
      setStageOutput(`Error: ${err instanceof Error ? err.message : String(err)}`);
    },
  });

  const stageForm = useForm({
    defaultValues: {
      stage: "self-heal" as string,
      dry_run: true,
      scope_to_case: false,
    },
    onSubmit: async ({ value }) => {
      runStageMut.mutate({
        stage: value.stage,
        dry_run: value.dry_run,
        case_id: value.scope_to_case ? activeCaseId : undefined,
      });
    },
  });

  if (cpQuery.isLoading && !cpQuery.data) {
    return (
      <main className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4">
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="cf-card min-h-[96px] animate-pulse bg-[var(--cf-surface-2)]" />
          ))}
        </div>
        <div className="cf-card min-h-[200px] animate-pulse bg-[var(--cf-surface-2)]" />
      </main>
    );
  }

  if (cpQuery.error || !cpQuery.data) {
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
          <div className="font-semibold">Unable to load Zone-B Control Pane</div>
          <p className="text-xs">
            {cpQuery.error ? (cpQuery.error as Error).message : "No data returned from Hono API."}
          </p>
          <button
            type="button"
            onClick={() => void cpQuery.refetch()}
            className="cf-btn-quiet inline-flex items-center gap-1.5 text-xs"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Retry
          </button>
        </div>
      </main>
    );
  }

  const d = cpQuery.data;

  return (
    <main className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-5">
      {/* KPI Header Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-8">
        <MetricTile label="Cases" value={d.totals.cases} />
        <MetricTile label="Artifacts" value={d.totals.artifacts} />
        <MetricTile label="Spans" value={d.totals.spans} />
        <MetricTile label="Email Turns" value={d.totals.email_turns} />
        <MetricTile label="NLP Entities" value={d.totals.entities} />
        <MetricTile label="Queries" value={d.totals.queries} />
        <MetricTile label="Email Hits" value={d.totals.discovery_hits} />
        <MetricTile
          label="Custody"
          value={d.custody_summary.status}
          sub={`${d.custody_summary.entries_checked} rows`}
        />
      </div>

      {/* Local Services + 12-Gate Self-Healing Flight */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        <section className="cf-card xl:col-span-7 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="cf-eyebrow">Zone-B Duck Triad Flight</div>
              <h2 className="cf-display text-lg font-bold text-[var(--cf-text)]">
                12-Check Private Self-Healing Gate Matrix
              </h2>
            </div>
            <button
              type="button"
              onClick={() => runStageMut.mutate({ stage: "self-heal", dry_run: false })}
              disabled={runStageMut.isPending}
              className="cf-btn inline-flex items-center gap-1.5"
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              {runStageMut.isPending ? "Running…" : "Run Self-Heal & Snapshot"}
            </button>
          </div>
          {d.flight ? (
            <div className="space-y-2">
              <div className="text-xs text-[var(--cf-text-muted)] font-mono tabular-nums">
                {d.flight.checks_passed}/{d.flight.checks_total} passing · Last run:{" "}
                {(d.flight.generated_at_utc || "").slice(0, 19).replace("T", " ")} UTC
              </div>
              <div className="grid grid-cols-1 gap-1.5 md:grid-cols-2">
                {d.flight.checks.map((c) => (
                  <div
                    key={c.id}
                    className="flex items-start gap-2 rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-2 text-xs"
                  >
                    {c.passed ? (
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--cf-accent)]" />
                    ) : (
                      <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--cf-rowan)]" />
                    )}
                    <div className="min-w-0">
                      <div className="font-semibold text-[var(--cf-text)]">{c.label}</div>
                      <div className="font-mono text-[11px] text-[var(--cf-text-muted)] truncate">
                        {c.detail}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-4 text-xs text-[var(--cf-text-muted)]">
              No private flight report generated yet. Click{" "}
              <strong>Run Self-Heal &amp; Snapshot</strong> to populate all 12 checks and export
              local ZSTD Parquet snapshots into <code>stedding/dlithe_vault/ducklake_snapshots/</code>.
            </div>
          )}
        </section>

        {/* Interactive Stage Runner (`@tanstack/react-form`) */}
        <section className="cf-card xl:col-span-5 space-y-3">
          <div>
            <div className="cf-eyebrow">Allowlisted Local Execution</div>
            <h2 className="cf-display text-lg font-bold text-[var(--cf-text)]">
              vault_cli Stage Runner
            </h2>
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void stageForm.handleSubmit();
            }}
            className="space-y-3 text-xs"
          >
            <stageForm.Field name="stage">
              {(field) => (
                <label className="block space-y-1">
                  <span className="font-semibold text-[var(--cf-text-muted)]">Pipeline Stage</span>
                  <select
                    value={field.state.value}
                    onChange={(e) => field.handleChange(e.target.value)}
                    className="w-full rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] px-3 py-2 font-mono text-[var(--cf-text)]"
                  >
                    {ALLOWLISTED_STAGES.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </label>
              )}
            </stageForm.Field>
            <div className="flex flex-wrap gap-4">
              <stageForm.Field name="dry_run">
                {(field) => (
                  <label className="inline-flex items-center gap-2 text-[var(--cf-text)]">
                    <input
                      type="checkbox"
                      checked={field.state.value}
                      onChange={(e) => field.handleChange(e.target.checked)}
                    />
                    Dry-Run (no DB writes)
                  </label>
                )}
              </stageForm.Field>
              <stageForm.Field name="scope_to_case">
                {(field) => (
                  <label className="inline-flex items-center gap-2 text-[var(--cf-text)]">
                    <input
                      type="checkbox"
                      checked={field.state.value}
                      onChange={(e) => field.handleChange(e.target.checked)}
                    />
                    Scope to <code>{activeCaseId.slice(0, 22)}</code>
                  </label>
                )}
              </stageForm.Field>
            </div>
            <button
              type="submit"
              disabled={runStageMut.isPending}
              className="cf-btn inline-flex items-center gap-1.5"
            >
              <Play className="h-3.5 w-3.5" />
              {runStageMut.isPending ? "Executing…" : "Execute Stage"}
            </button>
          </form>
          {stageOutput ? (
            <pre className="max-h-52 overflow-auto rounded-lg border border-[var(--cf-code-border)] bg-[var(--cf-code-bg)] p-2.5 font-mono text-[11px] text-[var(--cf-code-text)]">
              {stageOutput}
            </pre>
          ) : null}
        </section>
      </div>

      {/* 3-Plane Service Probes & Private Snapshots */}
      <section className="cf-card space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Server className="h-4 w-4 text-[var(--cf-accent)]" />
            <h3 className="text-sm font-bold text-[var(--cf-text)]">
              Local Tier-3, Lakehouse &amp; Marimo Probes
            </h3>
          </div>
          <span className="cf-chip cf-layer-data font-mono tabular-nums">
            <HardDrive className="h-3 w-3 mr-1" />
            {d.private_snapshots.length} Private DuckLake Parquet Snapshot(s)
          </span>
        </div>
        <div className="flex flex-wrap gap-2">
          {d.services.map((s) => (
            <span
              key={s.name}
              className="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-mono text-[11px] tabular-nums"
              style={
                s.up
                  ? {
                      backgroundColor: "var(--cf-ok-bg)",
                      borderColor: "var(--cf-ok-border)",
                      color: "var(--cf-ok-text)",
                    }
                  : {
                      backgroundColor: "var(--cf-surface-2)",
                      borderColor: "var(--cf-border)",
                      color: "var(--cf-text-muted)",
                    }
              }
            >
              {s.name} :{s.port} · {s.up ? "UP" : "OFFLINE"}
            </span>
          ))}
        </div>
      </section>

      {/* 8-Account Multi-Provider Email Registry */}
      <section className="cf-card space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Mail className="h-4 w-4 text-[var(--cf-accent)]" />
            <h3 className="text-sm font-bold text-[var(--cf-text)]">
              8-Account Multi-Provider Email Registry (Infisical URIs Only)
            </h3>
          </div>
          <span className="font-mono text-[11px] text-[var(--cf-text-muted)]">
            Drop dir: <code>{d.exports_dir}</code>
          </span>
        </div>
        <div className="overflow-x-auto rounded-lg border border-[var(--cf-border)]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text)]">
              <tr>
                <th className="px-3 py-2">Account</th>
                <th className="px-3 py-2">Provider</th>
                <th className="px-3 py-2">Mode</th>
                <th className="px-3 py-2">Export Drop</th>
                <th className="px-3 py-2">Infisical Secret Ref</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--cf-border)] text-[var(--cf-text)]">
              {d.email_accounts.map((acc) => (
                <tr key={acc.account_slug}>
                  <td className="px-3 py-2 font-mono font-semibold">{acc.account_slug}</td>
                  <td className="px-3 py-2">{acc.provider}</td>
                  <td className="px-3 py-2 font-mono text-[11px] text-[var(--cf-text-muted)]">
                    {acc.acquisition_mode}
                  </td>
                  <td className="px-3 py-2 font-mono tabular-nums">
                    {acc.drop_dir_exists ? (
                      <span style={{ color: "var(--cf-ok-text)" }}>
                        {acc.drop_file_count} file(s)
                      </span>
                    ) : (
                      <span style={{ color: "var(--cf-warn-text)" }}>Not created yet</span>
                    )}
                  </td>
                  <td className="px-3 py-2 font-mono text-[11px] text-[var(--cf-text-muted)]">
                    {acc.infisical_secret_ref}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Embedded Zone-A Frozen DuckLake Flight Explainer (read-only public matrix) */}
      <FrozenDuckLakeWasmExplorer vertical="ciandlithe" />
    </main>
  );
}

function MetricTile({
  label,
  value,
  sub,
}: {
  label: string;
  value: number | string;
  sub?: string;
}) {
  return (
    <div className="cf-card p-3 space-y-0.5">
      <div className="cf-eyebrow truncate">{label}</div>
      <div className="font-mono text-lg font-bold tabular-nums text-[var(--cf-text)]">
        {typeof value === "number" ? value.toLocaleString() : value}
      </div>
      {sub ? <div className="text-[10px] text-[var(--cf-text-muted)] truncate">{sub}</div> : null}
    </div>
  );
}
