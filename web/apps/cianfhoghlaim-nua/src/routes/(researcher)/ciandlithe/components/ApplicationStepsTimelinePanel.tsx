/**
 * Workspace 4: Draft Application Processing Steps & Estimatory Gantt Timeline.
 *
 * Strictly reference-only drafts (`analyst_review_required: true`,
 * `automated_submission_allowed: false`). Renders native SVG phase Gantt bars
 * with min / typical / max month bands and limitation countdown alerts.
 */
import { AlertTriangle, CheckSquare, Clock, Copy, ShieldCheck } from "lucide-react";
import * as React from "react";

export interface TrackSummary {
  track_id: string;
  label: string;
  jurisdiction: string;
  track_kind: "civil" | "criminal";
  forum: string;
  currency: string;
  total_min_months: number;
  total_typical_months: number;
  total_max_months: number;
}

export interface TimelineStep {
  step_no: number;
  phase: string;
  action: string;
  forms_or_docs: string[];
  statute_ref: string;
  min_months: number;
  typical_months: number;
  max_months: number;
  start_typical_month: number;
  end_typical_month: number;
  cumulative_min_months: number;
  cumulative_max_months: number;
  gate_note: string;
}

export interface ApplicationPlan {
  track_id: string;
  label: string;
  jurisdiction: string;
  track_kind: "civil" | "criminal";
  forum: string;
  currency: string;
  monetary_jurisdiction: string;
  limitation_summary: string;
  limitation_check: {
    alert_level: string;
    days_remaining: number;
    limitation_expiry_iso: string;
    statute_authority: string;
    stop_clock_note?: string | null;
  } | null;
  statutory_guard: { valid: boolean; message: string };
  key_statutes: string[];
  total_min_months: number;
  total_typical_months: number;
  total_max_months: number;
  steps: TimelineStep[];
  reference_only: boolean;
  analyst_review_required: boolean;
  automated_submission_allowed: boolean;
}

interface Props {
  caseId: string;
  availableTracks: TrackSummary[];
  selectedTrackId: string;
  onTrackChange: (trackId: string) => void;
  eventDateIso: string;
  onEventDateChange: (val: string) => void;
  dokDateIso: string;
  onDokDateChange: (val: string) => void;
  plan: ApplicationPlan | null;
  loading: boolean;
}

export function ApplicationStepsTimelinePanel({
  caseId,
  availableTracks,
  selectedTrackId,
  onTrackChange,
  eventDateIso,
  onEventDateChange,
  dokDateIso,
  onDokDateChange,
  plan,
  loading,
}: Props): React.ReactElement {
  const [checkedSteps, setCheckedSteps] = React.useState<Record<number, boolean>>({});
  const [copied, setCopied] = React.useState(false);

  React.useEffect(() => {
    setCheckedSteps({});
  }, [selectedTrackId]);

  const maxMonths = React.useMemo(() => {
    if (!plan || plan.steps.length === 0) return 12;
    return Math.max(
      ...plan.steps.map((s) => s.end_typical_month + (s.max_months - s.typical_months)),
      plan.total_typical_months,
      6,
    );
  }, [plan]);

  const handleCopyMarkdown = React.useCallback(() => {
    if (!plan) return;
    const lines = [
      `# Draft Application Processing Steps — ${plan.label}`,
      `Case: \`${caseId}\` | Jurisdiction: ${plan.jurisdiction} | Track: ${plan.track_kind.toUpperCase()}`,
      `Estimatory Duration: ${plan.total_min_months}–${plan.total_max_months} months (typical: ${plan.total_typical_months} mo)`,
      `> REFERENCE ONLY — analyst_review_required: true | automated_submission_allowed: false`,
      "",
      ...plan.steps.map(
        (s) =>
          `- [${checkedSteps[s.step_no] ? "x" : " "}] **Step ${s.step_no}: ${s.phase}** (${s.min_months}–${s.max_months} mo; typical ${s.typical_months} mo)\n  - ${s.action}\n  - Forms: ${s.forms_or_docs.join(", ")}\n  - Authority: ${s.statute_ref}`,
      ),
    ];
    void navigator.clipboard?.writeText(lines.join("\n"));
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }, [caseId, checkedSteps, plan]);

  return (
    <main className="flex-1 overflow-y-auto p-5 space-y-5">
      {/* Warning banner */}
      <div className="rounded-lg border border-amber-500/40 bg-amber-950/30 p-3 text-xs text-amber-200 flex flex-wrap items-center justify-between gap-2">
        <span>
          <strong>Estimatory Draft Roadmap Only:</strong> Processing times and
          steps are indicative planning guides (<code>reference_only</code>,{" "}
          <code>analyst_review_required</code>, zero automated filing). Verify
          every limitation deadline with a qualified NI/ROI solicitor.
        </span>
        <button
          type="button"
          onClick={handleCopyMarkdown}
          disabled={!plan}
          className="inline-flex items-center gap-1 rounded border border-amber-400/50 bg-amber-900/40 px-2.5 py-1 text-[11px] font-semibold text-amber-100 hover:bg-amber-800/40 disabled:opacity-40"
        >
          <Copy className="h-3 w-3" />
          {copied ? "Copied Checklist!" : "Copy Markdown Checklist"}
        </button>
      </div>

      {/* Track & Limitation Controls */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-800 bg-slate-900/80 p-4 md:grid-cols-4">
        <label className="md:col-span-2 text-xs text-slate-300 space-y-1">
          <span className="font-semibold text-slate-200">
            Forum / Procedural Track (NI Primary · ROI · UK-ENG · Criminal Referral)
          </span>
          <select
            value={selectedTrackId}
            onChange={(e) => onTrackChange(e.target.value)}
            className="w-full rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100"
          >
            {availableTracks.map((t) => (
              <option key={t.track_id} value={t.track_id}>
                [{t.jurisdiction} · {t.track_kind.toUpperCase()}] {t.label} (~
                {t.total_typical_months} mo)
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs text-slate-300 space-y-1">
          <span className="font-semibold text-slate-200">Event Date (ISO)</span>
          <input
            type="date"
            value={eventDateIso}
            onChange={(e) => onEventDateChange(e.target.value)}
            className="w-full rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100"
          />
        </label>
        <label className="text-xs text-slate-300 space-y-1">
          <span className="font-semibold text-slate-200">
            Date of Knowledge (optional)
          </span>
          <input
            type="date"
            value={dokDateIso}
            onChange={(e) => onDokDateChange(e.target.value)}
            className="w-full rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100"
          />
        </label>
      </div>

      {loading && !plan ? (
        <div className="p-8 text-center text-xs text-slate-400">
          Generating draft procedural steps &amp; timeline…
        </div>
      ) : null}

      {plan ? (
        <>
          {/* Summary header & Limitation Alert */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                    plan.track_kind === "criminal"
                      ? "bg-rose-500/20 text-rose-200"
                      : "bg-indigo-500/20 text-indigo-200"
                  }`}
                >
                  {plan.jurisdiction} · {plan.track_kind}
                </span>
                <span className="text-xs text-slate-400">{plan.forum}</span>
              </div>
              <h2 className="text-base font-bold text-white">{plan.label}</h2>
              <div className="flex flex-wrap gap-4 text-xs text-slate-300">
                <span className="inline-flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5 text-emerald-400" />
                  Min: <strong>{plan.total_min_months} mo</strong> · Typical:{" "}
                  <strong className="text-emerald-300">
                    {plan.total_typical_months} mo
                  </strong>{" "}
                  · Max: <strong>{plan.total_max_months} mo</strong>
                </span>
                <span>Jurisdiction limit: {plan.monetary_jurisdiction}</span>
              </div>
              <div className="flex items-center gap-1.5 text-[11px] text-emerald-300">
                <ShieldCheck className="h-3.5 w-3.5" />
                {plan.statutory_guard.message}
              </div>
            </div>

            <div
              className={`rounded-xl border p-4 space-y-1.5 text-xs ${
                plan.limitation_check?.alert_level === "EXPIRED"
                  ? "border-rose-500/60 bg-rose-950/40 text-rose-100"
                  : plan.limitation_check?.alert_level === "CRITICAL_90D"
                    ? "border-amber-500/60 bg-amber-950/40 text-amber-100"
                    : "border-slate-800 bg-slate-900 text-slate-200"
              }`}
            >
              <div className="font-bold uppercase text-[10px] tracking-wider flex items-center gap-1.5">
                <AlertTriangle className="h-3.5 w-3.5" />
                Limitation Clock Check
              </div>
              {plan.limitation_check ? (
                <>
                  <div className="text-lg font-bold">
                    {plan.limitation_check.alert_level} (
                    {plan.limitation_check.days_remaining}d)
                  </div>
                  <div>
                    Indicative expiry:{" "}
                    <code>{plan.limitation_check.limitation_expiry_iso}</code>
                  </div>
                  <div className="text-[11px] opacity-80">
                    {plan.limitation_check.statute_authority}
                  </div>
                  {plan.limitation_check.stop_clock_note ? (
                    <div className="text-[10px] opacity-80">
                      {plan.limitation_check.stop_clock_note}
                    </div>
                  ) : null}
                </>
              ) : (
                <div className="text-[11px] text-slate-400">
                  Enter an Event Date (ISO) above to calculate an indicative
                  limitation countdown. Summary: {plan.limitation_summary}
                </div>
              )}
            </div>
          </div>

          {/* Native SVG Gantt Timeline */}
          <section className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">
              Estimatory Phase Gantt Timeline (0 → {Math.ceil(maxMonths)} months)
            </h3>
            <div className="space-y-2.5">
              {plan.steps.map((s) => {
                const startPct = (s.start_typical_month / maxMonths) * 100;
                const typWidthPct = Math.max(
                  (s.typical_months / maxMonths) * 100,
                  2,
                );
                const maxEndPct = Math.min(
                  ((s.start_typical_month + s.max_months) / maxMonths) * 100,
                  100,
                );
                return (
                  <div
                    key={s.step_no}
                    className="grid grid-cols-12 items-center gap-3 text-xs"
                  >
                    <div className="col-span-4 truncate text-slate-200 font-medium">
                      {s.step_no}. {s.phase}
                    </div>
                    <div className="col-span-6 relative h-5 rounded bg-slate-950 overflow-hidden">
                      {/* Max band */}
                      <div
                        style={{
                          left: `${startPct}%`,
                          width: `${Math.max(maxEndPct - startPct, 2)}%`,
                        }}
                        className={`absolute top-1.5 h-2 rounded ${
                          plan.track_kind === "criminal"
                            ? "bg-rose-500/25"
                            : "bg-indigo-500/25"
                        }`}
                      />
                      {/* Typical bar */}
                      <div
                        style={{
                          left: `${startPct}%`,
                          width: `${typWidthPct}%`,
                        }}
                        className={`absolute top-0.5 h-4 rounded ${
                          plan.track_kind === "criminal"
                            ? "bg-rose-500"
                            : "bg-emerald-500"
                        }`}
                      />
                    </div>
                    <div className="col-span-2 text-right font-mono text-[11px] text-slate-300">
                      {s.min_months}–{s.max_months}m (typ {s.typical_months}m)
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Draft Processing Steps Checklist */}
          <section className="space-y-2.5">
            {plan.steps.map((s) => {
              const done = Boolean(checkedSteps[s.step_no]);
              return (
                <div
                  key={s.step_no}
                  className={`rounded-lg border p-3.5 transition ${
                    done
                      ? "border-emerald-500/40 bg-emerald-950/20"
                      : "border-slate-800 bg-slate-900/70"
                  }`}
                >
                  <div className="flex items-start gap-3">
                    <button
                      type="button"
                      onClick={() =>
                        setCheckedSteps((prev) => ({
                          ...prev,
                          [s.step_no]: !prev[s.step_no],
                        }))
                      }
                      className="mt-0.5 text-slate-400 hover:text-emerald-300"
                      aria-label={`Toggle step ${s.step_no}`}
                    >
                      <CheckSquare
                        className={`h-4 w-4 ${done ? "text-emerald-400" : ""}`}
                      />
                    </button>
                    <div className="flex-1 space-y-1.5 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span
                          className={`font-bold ${
                            done ? "text-emerald-200 line-through" : "text-white"
                          }`}
                        >
                          Step {s.step_no}: {s.phase}
                        </span>
                        <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[10px] text-slate-300">
                          {s.statute_ref}
                        </span>
                      </div>
                      <p className="text-slate-300 leading-relaxed">{s.action}</p>
                      <div className="flex flex-wrap items-center gap-1.5">
                        {s.forms_or_docs.map((doc) => (
                          <span
                            key={doc}
                            className="rounded border border-slate-700 bg-slate-950 px-1.5 py-0.5 text-[10px] text-indigo-200"
                          >
                            {doc}
                          </span>
                        ))}
                      </div>
                      <div className="text-[11px] text-amber-300/90">
                        Gate: {s.gate_note}
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </section>
        </>
      ) : null}
    </main>
  );
}
