/**
 * Reusable Tri-Vertical Self-Healing Flight Explainer & Frozen DuckLake Parquet Workbench.
 * Shared across `cianfhoghlaim` (/education), `cianchosaint` (/elections, /cianchosaint),
 * and `ciandlithe` (/ciandlithe). Zero external egress — reads promoted Zone-A snapshots only.
 */
import * as React from "react";

interface FlightStep {
  id: string;
  label: string;
  kind: "step" | "diamond";
  state: "done" | "failed" | "skipped";
}

interface FlightCheck {
  id: string;
  vertical: string;
  label: string;
  passed: boolean;
}

interface HealedIncident {
  check_id: string;
  party_id: string;
  action: string;
}

interface ParquetTable {
  table_slug: string;
  vertical: string;
  url: string;
  rows: number;
  bytes: number;
  sha256_16: string;
  description: string;
}

interface FlightPayload {
  flight_name: string;
  status: string;
  checks_passed: number;
  checks_total: number;
  healed_incident_count: number;
  steps: FlightStep[];
  checks: FlightCheck[];
  healed_incidents: HealedIncident[];
  frozen_ducklake_tables: ParquetTable[];
}

const PRESET_SQL: Record<string, string> = {
  cianchosaint:
    "SELECT party_name, finance_scope, private_donations_2024_2026_gbp, public_funds_2024_2026_gbp, reps_count, actions_count\nFROM read_parquet('/edge-parquet/cianchosaint_party_coverage.parquet')\nORDER BY private_donations_2024_2026_gbp DESC;",
  cianfhoghlaim:
    "SELECT code, name, hydrated_pdfs, extracted_markdown_docs, structured_specs_count, indexed_chunks_count, authorities\nFROM read_parquet('/edge-parquet/cianfhoghlaim_education_subnations.parquet')\nORDER BY hydrated_pdfs DESC;",
  ciandlithe:
    "SELECT cohort_name, roi_body, ni_body, eng_body, scot_body, wales_body, osint_ceiling_enforced, no_auto_submit\nFROM read_parquet('/edge-parquet/ciandlithe_blig_statutory_matrix.parquet');",
};

export function FrozenDuckLakeWasmExplorer({
  vertical = "cianchosaint",
}: {
  vertical?: "cianfhoghlaim" | "cianchosaint" | "ciandlithe";
}): React.ReactElement {
  const [data, setData] = React.useState<FlightPayload | null>(null);
  const [tab, setTab] = React.useState<"flight" | "parquet">("flight");
  const [copied, setCopied] = React.useState(false);

  React.useEffect(() => {
    fetch("/edge-snapshots/flight-explainer.v1.json")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) setData(d as FlightPayload);
      })
      .catch(() => {});
  }, []);

  if (!data) return <></>;

  const sqlText = PRESET_SQL[vertical] ?? PRESET_SQL.cianchosaint ?? "";

  return (
    <section className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-4 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-300">
            Duck Triad · Self-Healing Flight Explainer
          </span>
          <h4 className="mt-1 text-sm font-bold text-[var(--cf-text)]">
            {data.checks_passed}/{data.checks_total} Cross-Vertical Checks · {data.healed_incident_count} Incidents Auto-Healed · {data.frozen_ducklake_tables.length} Frozen DuckLake Parquet Tables
          </h4>
        </div>
        <div className="inline-flex rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-0.5 text-[11px]">
          <button
            type="button"
            onClick={() => setTab("flight")}
            className={`rounded-md px-2.5 py-1 font-semibold ${tab === "flight" ? "bg-[var(--cf-accent)] text-white" : "text-[var(--cf-text-muted)]"}`}
          >
            Flight Explainer &amp; Incidents
          </button>
          <button
            type="button"
            onClick={() => setTab("parquet")}
            className={`rounded-md px-2.5 py-1 font-semibold ${tab === "parquet" ? "bg-[var(--cf-accent)] text-white" : "text-[var(--cf-text-muted)]"}`}
          >
            Frozen DuckLake Parquet (HTTP-206)
          </button>
        </div>
      </div>

      {/* Pipeline DAG strip */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3">
        {data.steps.map((s, idx) => (
          <React.Fragment key={s.id}>
            <div
              className={`rounded-lg border px-2.5 py-1.5 font-mono text-[10px] font-semibold ${
                s.state === "done"
                  ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
                  : s.state === "failed"
                    ? "border-red-500/40 bg-red-500/10 text-red-700 dark:text-red-300"
                    : "border-[var(--cf-border)] bg-[var(--cf-surface)] text-[var(--cf-text-muted)]"
              }`}
            >
              {s.kind === "diamond" ? "◆ " : "● "}
              {s.label}
            </div>
            {idx < data.steps.length - 1 ? <span className="text-[var(--cf-text-muted)]">→</span> : null}
          </React.Fragment>
        ))}
      </div>

      {tab === "flight" ? (
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
          <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3 space-y-1.5">
            <div className="text-[10px] font-bold uppercase text-[var(--cf-text-muted)]">
              15 Deterministic Gate Checks (cianfhoghlaim · cianchosaint · ciandlithe)
            </div>
            <div className="max-h-56 overflow-y-auto space-y-1 pr-1">
              {data.checks.map((c) => (
                <div key={c.id} className="flex items-center justify-between gap-2 rounded border border-[var(--cf-border)] bg-[var(--cf-surface)] px-2 py-1 text-[10px]">
                  <span className="truncate text-[var(--cf-text)]">
                    <span className="mr-1.5 font-mono uppercase text-[9px] text-[var(--cf-gold)]">[{c.vertical}]</span>
                    {c.label}
                  </span>
                  <span className={c.passed ? "shrink-0 font-bold text-emerald-600 dark:text-emerald-400" : "shrink-0 font-bold text-red-600"}>
                    {c.passed ? "PASS" : "FAIL"}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3 space-y-1.5">
            <div className="text-[10px] font-bold uppercase text-[var(--cf-text-muted)]">
              Auto-Healed Staging Incidents (Sample of {data.healed_incident_count})
            </div>
            <div className="max-h-56 overflow-y-auto space-y-1 pr-1">
              {data.healed_incidents.slice(0, 14).map((inc, i) => (
                <div key={`${inc.check_id}-${inc.party_id}-${i}`} className="rounded border border-[var(--cf-border)] bg-[var(--cf-surface)] p-2 text-[10px]">
                  <div className="font-mono font-semibold text-[var(--cf-accent)]">{inc.party_id} · {inc.check_id}</div>
                  <div className="text-[var(--cf-text-muted)]">{inc.action}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {data.frozen_ducklake_tables.map((t) => (
              <a
                key={t.table_slug}
                href={t.url}
                target="_blank"
                rel="noreferrer"
                className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3 hover:border-[var(--cf-accent)] space-y-1"
              >
                <div className="flex items-center justify-between text-[10px]">
                  <span className="font-mono font-bold uppercase text-[var(--cf-gold)]">{t.vertical}</span>
                  <span className="font-mono text-[var(--cf-text-muted)]">{t.rows} rows · {(t.bytes / 1024).toFixed(1)} KB</span>
                </div>
                <div className="font-mono text-[11px] font-semibold text-[var(--cf-text)] truncate">{t.table_slug}.parquet</div>
                <div className="text-[10px] text-[var(--cf-text-muted)] line-clamp-2">{t.description}</div>
                <div className="font-mono text-[9px] text-[var(--cf-accent)]">SHA-256: {t.sha256_16} · HTTP-206 Ready ↗</div>
              </a>
            ))}
          </div>

          <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-bold uppercase text-[var(--cf-text-muted)]">
                DuckDB 2.0 / MotherDuck / DuckDB-WASM Query ({vertical})
              </span>
              <button
                type="button"
                onClick={() => {
                  navigator.clipboard?.writeText(sqlText).catch(() => {});
                  setCopied(true);
                  setTimeout(() => setCopied(false), 1500);
                }}
                className="rounded border border-[var(--cf-border)] bg-[var(--cf-surface)] px-2 py-0.5 text-[10px] font-semibold text-[var(--cf-text)] hover:border-[var(--cf-accent)]"
              >
                {copied ? "Copied!" : "Copy SQL"}
              </button>
            </div>
            <pre className="overflow-x-auto rounded border border-[var(--cf-border)] bg-[var(--cf-surface)] p-2 font-mono text-[10px] text-[var(--cf-text)]">
              {sqlText}
            </pre>
          </div>
        </div>
      )}
    </section>
  );
}
