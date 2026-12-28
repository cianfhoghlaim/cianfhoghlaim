/**
 * Workspace 5: Maximum Criminal Convictions & Maximum Civil Rewards Estimator.
 *
 * Strictly reference-only statutory ceilings & guideline brackets:
 *   - Criminal maxima: PPS NI / DPP / CPS charging discretion banner
 *   - Civil rewards: Currency-locked (`GBP` for NI & UK-ENG, `EUR` for ROI)
 */
import { Scale, ShieldAlert } from "lucide-react";
import * as React from "react";

export interface CriminalConvictionRow {
  id: string;
  jurisdiction: string;
  offence: string;
  statute: string;
  summary_max_months: number;
  indictable_max_years: number;
  max_fine: string;
  ancillary_orders: string[];
}

export interface CivilRewardHeadRow {
  head_key: string;
  currency: string;
  low: number;
  midpoint: number;
  high: number;
  severity_band: string;
  source: string;
}

export interface CivilRewardsSummary {
  jurisdiction: string;
  currency: string;
  forum_ceiling: {
    currency: string;
    county_court_cap?: number | null;
    district_court_cap?: number | null;
    circuit_court_cap?: number | null;
    circuit_court_pi_cap?: number | null;
    high_court_cap?: number | null;
    tribunal_cap_note: string;
    aggravated_exemplary_note: string;
  };
  selected_heads: CivilRewardHeadRow[];
  available_head_keys: string[];
  general_damages_low: number;
  general_damages_midpoint: number;
  general_damages_high: number;
  aggravated_uplift_pct: number;
  aggravated_uplift_high: number;
  special_damages_total: number;
  combined_low: number;
  combined_midpoint: number;
  combined_maximum_indicative: number;
  disclaimer: string;
}

interface Props {
  jurisdiction: string;
  onJurisdictionChange: (jur: string) => void;
  selectedHeads: string[];
  onToggleHead: (headKey: string) => void;
  specialDamages: number;
  onSpecialDamagesChange: (val: number) => void;
  aggravatedUpliftPct: number;
  onAggravatedUpliftChange: (val: number) => void;
  civilRewards: CivilRewardsSummary | null;
  criminalMatrix: CriminalConvictionRow[];
  convictionFilter: string;
  onConvictionFilterChange: (jur: string) => void;
  offenceSearch: string;
  onOffenceSearchChange: (q: string) => void;
}

function fmtMoney(amount: number, currency: string): string {
  const sym = currency === "EUR" ? "€" : "£";
  return `${sym}${Math.round(amount).toLocaleString()}`;
}

export function ConvictionsAndRewardsPanel({
  jurisdiction,
  onJurisdictionChange,
  selectedHeads,
  onToggleHead,
  specialDamages,
  onSpecialDamagesChange,
  aggravatedUpliftPct,
  onAggravatedUpliftChange,
  civilRewards,
  criminalMatrix,
  convictionFilter,
  onConvictionFilterChange,
  offenceSearch,
  onOffenceSearchChange,
}: Props): React.ReactElement {
  const currency = civilRewards?.currency ?? (jurisdiction === "ROI" ? "EUR" : "GBP");
  const maxBarAmount = Math.max(civilRewards?.combined_maximum_indicative ?? 1, 1);

  return (
    <main className="flex-1 overflow-y-auto p-5 space-y-6">
      {/* Civil Rewards Ceiling Modeling */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Scale className="h-4 w-4 text-emerald-400" />
              Maximum Civil Rewards &amp; Damages Ceiling Estimator ({currency})
            </h2>
            <p className="text-xs text-slate-400">
              Currency-locked indicative brackets (`NI Green Book 6th Ed. GBP` / `ROI JC PI Guidelines EUR` / `UK-ENG JC GBP`). Reference only.
            </p>
          </div>
          <div className="flex items-center gap-1.5">
            {["NI", "ROI", "UK-ENG"].map((jur) => (
              <button
                key={jur}
                type="button"
                onClick={() => onJurisdictionChange(jur)}
                className={`rounded-md border px-3 py-1 text-xs font-semibold ${
                  jurisdiction === jur
                    ? "border-emerald-500 bg-emerald-600/20 text-emerald-200"
                    : "border-slate-700 bg-slate-900 text-slate-300"
                }`}
              >
                {jur} ({jur === "ROI" ? "EUR" : "GBP"})
              </button>
            ))}
          </div>
        </div>

        {/* Inputs + Combined Gauge */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3 text-xs">
            <label className="block space-y-1">
              <span className="font-semibold text-slate-200">
                Quantified Special Damages ({currency})
              </span>
              <input
                type="number"
                min={0}
                step={500}
                value={specialDamages}
                onChange={(e) => onSpecialDamagesChange(Math.max(0, Number(e.target.value) || 0))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-semibold text-slate-200">
                Indicative Aggravated Uplift ({aggravatedUpliftPct}%)
              </span>
              <input
                type="range"
                min={0}
                max={50}
                step={5}
                value={aggravatedUpliftPct}
                onChange={(e) => onAggravatedUpliftChange(Number(e.target.value))}
                className="w-full accent-emerald-500"
              />
              <span className="text-[10px] text-slate-500">
                Reference-only cap model (0–50%). Exceptional conduct required.
              </span>
            </label>
            {civilRewards ? (
              <div className="rounded bg-slate-950 p-2.5 text-[11px] text-slate-300 space-y-1">
                <div className="font-semibold text-indigo-300">
                  Forum Ceilings ({civilRewards.jurisdiction})
                </div>
                <div>{civilRewards.forum_ceiling.tribunal_cap_note}</div>
                <div className="text-[10px] text-slate-500">
                  {civilRewards.forum_ceiling.aggravated_exemplary_note}
                </div>
              </div>
            ) : null}
          </div>

          <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-4">
            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="rounded-lg bg-slate-950 p-3">
                <div className="text-[10px] uppercase text-slate-400">Combined Low</div>
                <div className="mt-1 text-lg font-bold text-slate-200">
                  {civilRewards ? fmtMoney(civilRewards.combined_low, currency) : "—"}
                </div>
              </div>
              <div className="rounded-lg bg-slate-950 p-3">
                <div className="text-[10px] uppercase text-emerald-400">Midpoint</div>
                <div className="mt-1 text-lg font-bold text-emerald-300">
                  {civilRewards ? fmtMoney(civilRewards.combined_midpoint, currency) : "—"}
                </div>
              </div>
              <div className="rounded-lg border border-amber-500/40 bg-amber-950/30 p-3">
                <div className="text-[10px] uppercase text-amber-300">
                  Indicative Max Ceiling
                </div>
                <div className="mt-1 text-lg font-bold text-amber-200">
                  {civilRewards
                    ? fmtMoney(civilRewards.combined_maximum_indicative, currency)
                    : "—"}
                </div>
              </div>
            </div>

            {/* Range bar */}
            {civilRewards ? (
              <div className="space-y-1.5">
                <div className="relative h-6 rounded-md bg-slate-950 overflow-hidden">
                  <div
                    style={{
                      width: `${Math.min((civilRewards.general_damages_high / maxBarAmount) * 100, 100)}%`,
                    }}
                    className="h-full bg-indigo-500/40 absolute left-0 top-0"
                    title="General damages high"
                  />
                  <div
                    style={{
                      left: `${(civilRewards.general_damages_high / maxBarAmount) * 100}%`,
                      width: `${(civilRewards.aggravated_uplift_high / maxBarAmount) * 100}%`,
                    }}
                    className="h-full bg-amber-500/60 absolute top-0"
                    title="Aggravated uplift"
                  />
                  <div
                    style={{
                      left: `${((civilRewards.general_damages_high + civilRewards.aggravated_uplift_high) / maxBarAmount) * 100}%`,
                      width: `${(civilRewards.special_damages_total / maxBarAmount) * 100}%`,
                    }}
                    className="h-full bg-emerald-500/70 absolute top-0"
                    title="Special damages"
                  />
                </div>
                <div className="flex flex-wrap gap-4 text-[10px] text-slate-400">
                  <span>■ Indigo: General Damages High ({fmtMoney(civilRewards.general_damages_high, currency)})</span>
                  <span>■ Amber: Aggravated Uplift ({fmtMoney(civilRewards.aggravated_uplift_high, currency)})</span>
                  <span>■ Emerald: Special Damages ({fmtMoney(civilRewards.special_damages_total, currency)})</span>
                </div>
                <p className="text-[11px] text-amber-200/80">{civilRewards.disclaimer}</p>
              </div>
            ) : null}
          </div>
        </div>

        {/* Selectable head-of-loss cards */}
        <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2 lg:grid-cols-3">
          {(civilRewards?.available_head_keys ?? []).map((key) => {
            const active = selectedHeads.length === 0 || selectedHeads.includes(key);
            const row = civilRewards?.selected_heads.find((r) => r.head_key === key);
            return (
              <button
                key={key}
                type="button"
                onClick={() => onToggleHead(key)}
                className={`rounded-lg border p-3 text-left text-xs transition ${
                  active
                    ? "border-emerald-500/50 bg-emerald-950/20"
                    : "border-slate-800 bg-slate-900/50 opacity-65 hover:opacity-100"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] font-semibold text-white truncate">
                    {key}
                  </span>
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                    {row?.severity_band ?? "toggle"}
                  </span>
                </div>
                {row ? (
                  <div className="mt-1.5 text-emerald-300 font-semibold">
                    {fmtMoney(row.low, row.currency)} – {fmtMoney(row.high, row.currency)}
                  </div>
                ) : null}
                {row ? (
                  <div className="mt-0.5 text-[10px] text-slate-500 truncate">
                    {row.source}
                  </div>
                ) : null}
              </button>
            );
          })}
        </div>
      </section>

      <hr className="border-slate-800" />

      {/* Maximum Criminal Convictions Matrix */}
      <section className="space-y-3">
        <div className="rounded-lg border border-rose-500/40 bg-rose-950/25 p-3 text-xs text-rose-200 flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 shrink-0 text-rose-400" />
          <span>
            <strong>Maximum Criminal Convictions (Reference Only):</strong>{" "}
            Indicative statutory maximum penalties upon conviction. Charging and
            prosecution decisions rest solely with <strong>PPS NI</strong>,{" "}
            <strong>DPP (ROI)</strong>, or <strong>CPS (UK-ENG)</strong>.
          </span>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            {["ALL", "NI", "ROI", "UK-ENG"].map((jur) => (
              <button
                key={jur}
                type="button"
                onClick={() => onConvictionFilterChange(jur)}
                className={`rounded border px-2.5 py-1 text-[11px] font-semibold ${
                  convictionFilter === jur
                    ? "border-rose-500 bg-rose-600/20 text-rose-200"
                    : "border-slate-700 bg-slate-900 text-slate-300"
                }`}
              >
                {jur}
              </button>
            ))}
          </div>
          <input
            type="text"
            value={offenceSearch}
            onChange={(e) => onOffenceSearchChange(e.target.value)}
            placeholder="Filter offence or statute…"
            className="w-64 rounded border border-slate-700 bg-slate-900 px-3 py-1 text-xs text-slate-100"
          />
        </div>

        <div className="overflow-x-auto rounded-xl border border-slate-800">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-[10px] uppercase tracking-wider text-slate-400">
              <tr>
                <th className="p-3">Jur</th>
                <th className="p-3">Offence Category</th>
                <th className="p-3">Statutory Authority</th>
                <th className="p-3">Summary Max</th>
                <th className="p-3 w-52">Indictable Max (Custodial)</th>
                <th className="p-3">Fine &amp; Ancillary Orders</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 bg-slate-950">
              {criminalMatrix.map((row) => {
                const isLife = row.indictable_max_years >= 99;
                const barPct = isLife
                  ? 100
                  : Math.min((row.indictable_max_years / 15) * 100, 100);
                return (
                  <tr key={row.id} className="hover:bg-slate-900/50">
                    <td className="p-3 font-bold text-rose-300">{row.jurisdiction}</td>
                    <td className="p-3 font-semibold text-white">{row.offence}</td>
                    <td className="p-3 text-slate-300 font-mono text-[11px]">{row.statute}</td>
                    <td className="p-3 text-slate-300">
                      {row.summary_max_months > 0 ? `${row.summary_max_months} mo` : "Indictable-only"}
                    </td>
                    <td className="p-3">
                      <div className="flex items-center gap-2">
                        <div className="h-2.5 flex-1 rounded bg-slate-800 overflow-hidden">
                          <div
                            style={{ width: `${barPct}%` }}
                            className={`h-full ${isLife ? "bg-rose-500" : "bg-amber-500"}`}
                          />
                        </div>
                        <span className="w-16 text-right font-mono font-semibold text-white">
                          {isLife ? "Life" : `${row.indictable_max_years} yr`}
                        </span>
                      </div>
                    </td>
                    <td className="p-3 space-y-1">
                      <div className="text-[11px] text-slate-300">{row.max_fine}</div>
                      <div className="flex flex-wrap gap-1">
                        {row.ancillary_orders.map((ord) => (
                          <span
                            key={ord}
                            className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-indigo-200"
                          >
                            {ord}
                          </span>
                        ))}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
