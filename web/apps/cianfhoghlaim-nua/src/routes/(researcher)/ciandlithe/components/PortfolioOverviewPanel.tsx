/**
 * Workspace 0: All-Cases Civil & Criminal Portfolio Overview (`PRIVATE_VAULT` only).
 *
 * Surfaces ALL `ciandlithe_private.case_studies_catalog` cases (NI, ROI, IE/UK-NIR, UK-ENG)
 * plus a strictly isolated read-only badge strip from `/api/sruth/cianchosaint/overview`
 * (zero cross-sruth Python imports; strictly separate DuckDB vaults).
 */
import { AlertTriangle, CheckCircle2, Database, FileText, Lock, ShieldAlert } from "lucide-react";
import * as React from "react";

export interface PortfolioCaseCard {
  case_id: string;
  title: string;
  jurisdiction: string;
  institution: string;
  summary: string;
  statutes: string[];
  artifact_count: number;
  email_turn_count: number;
  deep_research_link_count: number;
  disability_link_count: number;
  legacy_labels_imported: number;
  clearance_zone: string;
  updated_at_utc: string;
  span_count: number;
  pymupdf_spans: number;
  offline_deferred_spans: number;
  unreadable_spans: number;
  email_iso_ok: number;
  email_iso_fill_pct: number;
  hitl_annotation_count: number;
  llm_analysis_count: number;
}

export interface PortfolioResponse {
  ok: boolean;
  privacy_tier: string;
  cases: PortfolioCaseCard[];
  jurisdiction_counts: Record<string, number>;
  track_isolation_counts: Record<string, number>;
  totals: {
    case_count: number;
    artifacts_live: number;
    custody_ledger_rows: number;
    duplicate_sightings: number;
    total_spans: number;
    offline_deferred_spans: number;
    total_emails: number;
    email_iso_ok: number;
    email_iso_fill_pct: number;
    total_hitl_annotations: number;
    total_llm_analyses: number;
  };
}

export interface CianchosaintOverview {
  privacy_tier?: string;
  db_exists?: boolean;
  table_counts?: Record<string, number>;
  recent_incidents?: Array<Record<string, unknown>>;
  recent_plates?: Array<Record<string, unknown>>;
}

interface Props {
  portfolio: PortfolioResponse | null;
  portfolioLoading: boolean;
  portfolioError: string | null;
  policingOverview: CianchosaintOverview | null;
  activeCaseId: string;
  onSelectCase: (caseId: string, targetTab?: string) => void;
}

const JUR_BADGE_CLASSES: Record<string, string> = {
  "UK-NIR": "bg-indigo-500/20 text-indigo-200 border-indigo-500/40",
  "IE / UK-NIR": "bg-purple-500/20 text-purple-200 border-purple-500/40",
  IE: "bg-emerald-500/20 text-emerald-200 border-emerald-500/40",
  "UK-ENG": "bg-sky-500/20 text-sky-200 border-sky-500/40",
};

export function PortfolioOverviewPanel({
  portfolio,
  portfolioLoading,
  portfolioError,
  policingOverview,
  activeCaseId,
  onSelectCase,
}: Props): React.ReactElement {
  const [jurFilter, setJurFilter] = React.useState<string>("ALL");
  const [query, setQuery] = React.useState<string>("");

  const cases = portfolio?.cases ?? [];
  const filteredCases = React.useMemo(() => {
    const q = query.trim().toLowerCase();
    return cases.filter((c) => {
      if (jurFilter !== "ALL" && c.jurisdiction !== jurFilter) return false;
      if (!q) return true;
      return (
        c.case_id.toLowerCase().includes(q) ||
        c.title.toLowerCase().includes(q) ||
        c.institution.toLowerCase().includes(q) ||
        c.summary.toLowerCase().includes(q)
      );
    });
  }, [cases, jurFilter, query]);

  const totals = portfolio?.totals;
  const policingTotalRows = React.useMemo(() => {
    const tc = policingOverview?.table_counts ?? {};
    return Object.values(tc).reduce((acc, n) => acc + (Number.isFinite(n) ? n : 0), 0);
  }, [policingOverview]);

  return (
    <main className="flex-1 overflow-y-auto p-5 space-y-5">
      {/* KPI Bar */}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
        <KpiCard
          label="Civil Cases"
          value={totals ? String(totals.case_count) : "—"}
          sub={
            portfolio
              ? Object.entries(portfolio.jurisdiction_counts)
                  .map(([k, v]) => `${k}: ${v}`)
                  .join(" · ")
              : "Loading catalog…"
          }
          accent="indigo"
        />
        <KpiCard
          label="Live Artifacts"
          value={totals ? totals.artifacts_live.toLocaleString() : "—"}
          sub={totals ? `${totals.duplicate_sightings} dupes flagged` : ""}
          accent="emerald"
        />
        <KpiCard
          label="Custody Chain"
          value={totals ? totals.custody_ledger_rows.toLocaleString() : "—"}
          sub="SHA-256 GENESIS → head"
          accent="emerald"
        />
        <KpiCard
          label="Extracted Spans"
          value={totals ? totals.total_spans.toLocaleString() : "—"}
          sub={
            totals
              ? `${totals.offline_deferred_spans.toLocaleString()} OCR queued`
              : ""
          }
          accent={totals && totals.offline_deferred_spans > 0 ? "amber" : "emerald"}
        />
        <KpiCard
          label="Email ISO Dates"
          value={totals ? `${totals.email_iso_fill_pct.toFixed(1)}%` : "—"}
          sub={
            totals
              ? `${totals.email_iso_ok}/${totals.total_emails} (SLA ≥95%)`
              : ""
          }
          accent={totals && totals.email_iso_fill_pct >= 95 ? "emerald" : "amber"}
        />
        <KpiCard
          label="HITL / LLM Labels"
          value={
            totals
              ? `${totals.total_hitl_annotations} / ${totals.total_llm_analyses}`
              : "—"
          }
          sub="Human review required"
          accent={totals && totals.total_hitl_annotations > 0 ? "emerald" : "rose"}
        />
      </div>

      {/* Isolated Cianchosaint Policing / Criminal Vault Strip */}
      <section className="rounded-xl border border-rose-500/40 bg-rose-950/20 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded bg-rose-500/20 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-rose-200">
                VAULT ISOLATION FIREWALL · CIANCHOSAINT (READ-ONLY)
              </span>
              <span className="text-[11px] text-slate-400">
                Separate DuckDB (`chosaint_vault`) · zero cross-sruth imports · zero civil Order 24 bleed
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-300">
              {policingOverview?.db_exists ? (
                <>
                  Policing/criminal evidence vault mounted read-only:{" "}
                  <strong className="text-white">
                    {policingTotalRows.toLocaleString()}
                  </strong>{" "}
                  records across{" "}
                  <strong className="text-white">
                    {Object.keys(policingOverview.table_counts ?? {}).length}
                  </strong>{" "}
                  tables (incidents:{" "}
                  <strong>{policingOverview.recent_incidents?.length ?? 0}</strong>,
                  repeat plates:{" "}
                  <strong>{policingOverview.recent_plates?.length ?? 0}</strong>).
                </>
              ) : (
                "Cianchosaint policing vault DB not mounted locally — criminal-track referral counts tracked solely via `CRIMINAL_HOLD` isolation flags."
              )}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => onSelectCase(activeCaseId, "convictions_rewards")}
          className="rounded-md border border-rose-500/50 bg-rose-950/60 px-3 py-1.5 text-xs font-semibold text-rose-100 hover:bg-rose-900/60"
        >
          View Max Convictions Matrix →
        </button>
      </section>

      {/* Filter Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-1.5">
          {["ALL", ...Object.keys(portfolio?.jurisdiction_counts ?? {})].map((jur) => (
            <button
              key={jur}
              type="button"
              onClick={() => setJurFilter(jur)}
              className={`rounded-md border px-2.5 py-1 text-[11px] font-semibold transition ${
                jurFilter === jur
                  ? "border-emerald-500 bg-emerald-600/20 text-emerald-200"
                  : "border-slate-700 bg-slate-900 text-slate-300 hover:border-slate-500"
              }`}
            >
              {jur}
              {jur !== "ALL" && portfolio?.jurisdiction_counts[jur] != null
                ? ` (${portfolio.jurisdiction_counts[jur]})`
                : ""}
            </button>
          ))}
        </div>
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search all civil & criminal-track cases…"
          className="w-72 rounded-md border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-100 placeholder:text-slate-500"
        />
      </div>

      {/* Loading / Error */}
      {portfolioLoading ? (
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-8 text-center text-xs text-slate-400">
          Loading sanitized portfolio catalog from local DuckDB…
        </div>
      ) : null}
      {portfolioError ? (
        <div className="rounded-lg border border-amber-500/40 bg-amber-950/30 p-4 text-xs text-amber-200 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{portfolioError}</span>
        </div>
      ) : null}

      {/* Cases Grid */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {filteredCases.map((c) => {
          const isSelected = c.case_id === activeCaseId;
          const badgeClass =
            JUR_BADGE_CLASSES[c.jurisdiction] ??
            "bg-slate-700/40 text-slate-200 border-slate-600";
          const ocrPct =
            c.span_count > 0
              ? Math.round((c.pymupdf_spans / c.span_count) * 100)
              : 0;
          return (
            <article
              key={c.case_id}
              className={`rounded-xl border p-4 transition space-y-3 ${
                isSelected
                  ? "border-emerald-500/70 bg-slate-900/95 ring-1 ring-emerald-500/30"
                  : "border-slate-800 bg-slate-900/70 hover:border-slate-600"
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span
                      className={`rounded border px-2 py-0.5 text-[10px] font-bold ${badgeClass}`}
                    >
                      {c.jurisdiction}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                      <Lock className="h-2.5 w-2.5 text-emerald-400" />
                      {c.clearance_zone}
                    </span>
                    {isSelected ? (
                      <span className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-200">
                        <CheckCircle2 className="h-2.5 w-2.5" />
                        Active
                      </span>
                    ) : null}
                  </div>
                  <h3 className="text-sm font-bold text-white leading-snug">
                    {c.title}
                  </h3>
                  <div className="text-[11px] text-slate-400">
                    {c.institution}
                  </div>
                </div>
                <code className="text-[10px] text-slate-500">{c.case_id}</code>
              </div>

              <p className="text-xs text-slate-300 line-clamp-2 leading-relaxed">
                {c.summary}
              </p>

              {/* Coverage bars */}
              <div className="grid grid-cols-3 gap-2 rounded-lg bg-slate-950/70 p-2.5 text-[11px]">
                <div>
                  <div className="text-slate-500">Artifacts</div>
                  <div className="font-bold text-white">
                    {c.artifact_count.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-slate-500">Spans (OCR %)</div>
                  <div className="font-bold text-emerald-300">
                    {c.span_count.toLocaleString()}{" "}
                    <span className="text-[10px] text-slate-400">
                      ({ocrPct}%)
                    </span>
                  </div>
                </div>
                <div>
                  <div className="text-slate-500">Emails (ISO %)</div>
                  <div className="font-bold text-indigo-300">
                    {c.email_turn_count}{" "}
                    <span className="text-[10px] text-slate-400">
                      ({c.email_iso_fill_pct.toFixed(0)}%)
                    </span>
                  </div>
                </div>
              </div>

              {c.statutes.length > 0 ? (
                <div className="flex flex-wrap gap-1">
                  {c.statutes.slice(0, 3).map((s) => (
                    <span
                      key={s}
                      className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300"
                    >
                      {s}
                    </span>
                  ))}
                  {c.statutes.length > 3 ? (
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-500">
                      +{c.statutes.length - 3} more
                    </span>
                  ) : null}
                </div>
              ) : null}

              <div className="flex flex-wrap items-center gap-2 pt-1">
                <button
                  type="button"
                  onClick={() => onSelectCase(c.case_id, "exhibit_tagger")}
                  className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-500"
                >
                  <FileText className="h-3 w-3" />
                  Open Exhibits
                </button>
                <button
                  type="button"
                  onClick={() => onSelectCase(c.case_id, "application_steps")}
                  className="rounded border border-indigo-500/40 bg-indigo-950/50 px-2.5 py-1 text-[11px] font-semibold text-indigo-200 hover:bg-indigo-900/50"
                >
                  Draft Steps &amp; Time
                </button>
                <button
                  type="button"
                  onClick={() => onSelectCase(c.case_id, "convictions_rewards")}
                  className="rounded border border-amber-500/40 bg-amber-950/50 px-2.5 py-1 text-[11px] font-semibold text-amber-200 hover:bg-amber-900/50"
                >
                  Ceilings &amp; Penalties
                </button>
                <button
                  type="button"
                  onClick={() => onSelectCase(c.case_id, "schema_map")}
                  className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-[11px] text-slate-300 hover:border-slate-500"
                >
                  <Database className="h-3 w-3" />
                  Schema
                </button>
              </div>
            </article>
          );
        })}
      </div>
    </main>
  );
}

function KpiCard({
  label,
  value,
  sub,
  accent,
}: {
  label: string;
  value: string;
  sub: string;
  accent: "emerald" | "indigo" | "amber" | "rose";
}): React.ReactElement {
  const accentText = {
    emerald: "text-emerald-300",
    indigo: "text-indigo-300",
    amber: "text-amber-300",
    rose: "text-rose-300",
  }[accent];
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900/80 p-3">
      <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
        {label}
      </div>
      <div className={`mt-1 text-xl font-bold ${accentText}`}>{value}</div>
      <div className="mt-0.5 text-[10px] text-slate-500 truncate">{sub}</div>
    </div>
  );
}
