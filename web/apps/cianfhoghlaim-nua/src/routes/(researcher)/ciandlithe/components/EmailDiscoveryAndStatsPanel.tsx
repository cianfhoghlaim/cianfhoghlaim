/**
 * Zone B (`PRIVATE_VAULT`) Email Discovery Loop & Statistical Case Planner Panel.
 * Displays compiled Gmail / Outlook KQL / DuckDB FTS search queries, pass-expanded
 * email discovery hits (with unseen medical-incapacity flags), and currency-locked
 * P10/P50/P90 timelines & quantum estimates.
 */
import { useQuery } from "@tanstack/react-query";
import { getApiBaseUrl } from "../../../../copilot/agui-bridge";

interface SearchQueryRow {
  query_id: string;
  case_id: string;
  dialect: string;
  query_text: string;
  entity_count: number;
  includes_criminal_hold_terms: boolean;
}

interface DiscoveryHitRow {
  hit_id: string;
  pass_number: number;
  case_id: string;
  account_slug: string;
  sent_at_iso: string | null;
  from_addr: string;
  raw_subject: string;
  relevance_score: number;
  incapacity_window_unseen_flag: boolean;
  review_status: string;
  track_isolation: string;
  safety_hold: boolean;
}

interface StatisticalEstimateRow {
  case_id: string;
  jurisdiction: string;
  currency: string;
  track_id: string;
  corroboration_index: number;
  discovered_email_hits: number;
  unseen_incapacity_hits: number;
  contradiction_count: number;
  timeline_p10_months: number;
  timeline_p50_months: number;
  timeline_p90_months: number;
  quantum_p10: number;
  quantum_p50: number;
  quantum_p90: number;
  nipso_non_stay_warning: boolean;
}

interface EmailDiscoveryStatsResponse {
  ok: boolean;
  reference_only: boolean;
  analyst_review_required: boolean;
  automated_submission_allowed: boolean;
  queries: SearchQueryRow[];
  hits: DiscoveryHitRow[];
  estimates: StatisticalEstimateRow[];
}

export function EmailDiscoveryAndStatsPanel({ caseId }: { caseId: string }) {
  const apiBase = getApiBaseUrl();
  const q = useQuery<EmailDiscoveryStatsResponse>({
    queryKey: ["ciandlithe-email-discovery-stats", caseId],
    queryFn: async () => {
      const res = await fetch(
        `${apiBase}/api/sruth/ciandlithe/email-discovery-stats?case_id=${encodeURIComponent(caseId)}`,
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json() as Promise<EmailDiscoveryStatsResponse>;
    },
  });

  if (q.isLoading) {
    return (
      <main className="flex-1 p-5 text-sm text-slate-300">
        Loading local email discovery &amp; statistical case estimates…
      </main>
    );
  }
  if (q.error || !q.data) {
    return (
      <main className="flex-1 p-5 text-sm text-rose-300">
        Unable to load local email discovery stats:{" "}
        {q.error ? (q.error as Error).message : "no data"}
      </main>
    );
  }

  const { queries, hits, estimates } = q.data;

  return (
    <main className="flex-1 overflow-y-auto p-5 space-y-5">
      <div className="rounded-lg border border-amber-500/40 bg-amber-950/30 p-3 text-xs text-amber-100">
        <strong>Zero-Egress Reference Analytics (`reference_only = true`):</strong> All email
        discovery queries, unseen-notice flags, and P10/P50/P90 timelines/quantum estimates are
        computed strictly inside local `stedding/dlithe_vault/` DuckDB. Manual solicitor review is
        required (`automated_submission_allowed = false`).
      </div>

      {/* Statistical Estimates */}
      <section className="rounded-xl border border-slate-700 bg-slate-900 p-4 space-y-3">
        <h2 className="text-sm font-semibold text-slate-100">
          Statistical Corroboration, Timeline &amp; Quantum Estimates
        </h2>
        {estimates.length === 0 ? (
          <p className="text-xs text-slate-400">
            No estimates yet. Run <code>vault_cli --stage case-stats</code> locally.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-200">
              <thead className="border-b border-slate-700 text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Case</th>
                  <th className="py-2 pr-3">Track</th>
                  <th className="py-2 pr-3">Corrob.</th>
                  <th className="py-2 pr-3">Email Hits (Unseen)</th>
                  <th className="py-2 pr-3">Timeline P10/P50/P90 (mo)</th>
                  <th className="py-2 pr-3">Quantum P10/P50/P90</th>
                  <th className="py-2">Alerts</th>
                </tr>
              </thead>
              <tbody>
                {estimates.map((e) => (
                  <tr key={e.case_id} className="border-b border-slate-800">
                    <td className="py-2 pr-3 font-mono">{e.case_id}</td>
                    <td className="py-2 pr-3">{e.track_id}</td>
                    <td className="py-2 pr-3">{e.corroboration_index.toFixed(2)}</td>
                    <td className="py-2 pr-3">
                      {e.discovered_email_hits} ({e.unseen_incapacity_hits})
                    </td>
                    <td className="py-2 pr-3">
                      {e.timeline_p10_months} / {e.timeline_p50_months} / {e.timeline_p90_months}
                    </td>
                    <td className="py-2 pr-3">
                      {e.currency} {e.quantum_p10.toLocaleString()} /{" "}
                      {e.quantum_p50.toLocaleString()} / {e.quantum_p90.toLocaleString()}
                    </td>
                    <td className="py-2">
                      {e.nipso_non_stay_warning ? (
                        <span className="rounded bg-rose-500/20 px-1.5 py-0.5 text-rose-200">
                          NIPSO Non-Stay
                        </span>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Compiled Queries */}
      <section className="rounded-xl border border-slate-700 bg-slate-900 p-4 space-y-3">
        <h2 className="text-sm font-semibold text-slate-100">
          Compiled Multi-Provider Search Queries (Gmail / Outlook KQL / DuckDB FTS / LanceDB RRF)
        </h2>
        {queries.length === 0 ? (
          <p className="text-xs text-slate-400">
            No search queries compiled yet. Run <code>vault_cli --stage extract-lexicon</code>.
          </p>
        ) : (
          <div className="space-y-2">
            {queries.map((row) => (
              <div
                key={row.query_id}
                className="rounded border border-slate-700/80 bg-slate-950 p-2.5 text-xs"
              >
                <div className="flex items-center justify-between text-slate-400 mb-1">
                  <span className="font-mono uppercase">{row.dialect}</span>
                  <span>
                    {row.entity_count} entities{" "}
                    {row.includes_criminal_hold_terms ? "· CRIMINAL_HOLD terms included" : ""}
                  </span>
                </div>
                <code className="block break-words text-emerald-300">{row.query_text}</code>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Discovered Email Hits */}
      <section className="rounded-xl border border-slate-700 bg-slate-900 p-4 space-y-3">
        <h2 className="text-sm font-semibold text-slate-100">
          Discovered Email Hits ({hits.length})
        </h2>
        {hits.length === 0 ? (
          <p className="text-xs text-slate-400">
            No email hits discovered yet. Export mailboxes into{" "}
            <code>stedding/dlithe_vault/email_exports/</code> and run{" "}
            <code>vault_cli --stage email-sync</code> then <code>discover-emails</code>.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-200">
              <thead className="border-b border-slate-700 text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Pass</th>
                  <th className="py-2 pr-3">Score</th>
                  <th className="py-2 pr-3">Date</th>
                  <th className="py-2 pr-3">Account</th>
                  <th className="py-2 pr-3">From</th>
                  <th className="py-2 pr-3">Subject</th>
                  <th className="py-2">Status / Track</th>
                </tr>
              </thead>
              <tbody>
                {hits.map((h) => (
                  <tr key={h.hit_id} className="border-b border-slate-800">
                    <td className="py-2 pr-3">{h.pass_number}</td>
                    <td className="py-2 pr-3 font-mono">{h.relevance_score.toFixed(2)}</td>
                    <td className="py-2 pr-3">{(h.sent_at_iso || "").slice(0, 10) || "—"}</td>
                    <td className="py-2 pr-3 font-mono">{h.account_slug}</td>
                    <td className="py-2 pr-3">{h.from_addr}</td>
                    <td className="py-2 pr-3">{h.raw_subject}</td>
                    <td className="py-2 space-x-1">
                      <span className="rounded bg-indigo-500/20 px-1.5 py-0.5 text-indigo-200">
                        {h.review_status}
                      </span>
                      {h.incapacity_window_unseen_flag ? (
                        <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-amber-200">
                          Unseen Incapacity
                        </span>
                      ) : null}
                      {h.safety_hold ? (
                        <span className="rounded bg-rose-500/20 px-1.5 py-0.5 text-rose-200">
                          {h.track_isolation}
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
    </main>
  );
}
