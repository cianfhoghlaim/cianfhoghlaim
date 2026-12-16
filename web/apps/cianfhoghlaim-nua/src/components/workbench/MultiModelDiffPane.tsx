import { useMemo } from "react";

export interface ModelCandidate {
  model_id: string;
  text: string;
  latency_ms?: number;
}

export interface MultiModelDiffPaneProps {
  baselineLabel?: string;
  editedLabel?: string;
  baselineText: string;
  editedText: string;
  candidates?: ModelCandidate[];
  onVoteComparison?: (winner: "model_a" | "model_b" | "tie") => void;
  votedWinner?: string | null;
}

function levenshtein(a: string[], b: string[]): number {
  const n = a.length;
  const m = b.length;
  if (n === 0) return m;
  if (m === 0) return n;
  let prev = Array.from({ length: m + 1 }, (_, i) => i);
  for (let i = 1; i <= n; i++) {
    const curr = new Array<number>(m + 1).fill(0);
    curr[0] = i;
    for (let j = 1; j <= m; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      curr[j] = Math.min(prev[j]! + 1, curr[j - 1]! + 1, prev[j - 1]! + cost);
    }
    prev = curr;
  }
  return prev[m]!;
}

interface DiffToken {
  kind: "equal" | "del" | "ins";
  text: string;
}

function computeWordDiff(base: string, edit: string): {
  tokens: DiffToken[];
  cer: number;
  wer: number;
} {
  const bw = base.trim() ? base.trim().split(/\s+/) : [];
  const ew = edit.trim() ? edit.trim().split(/\s+/) : [];

  // LCS matrix for clean inline diff
  const n = bw.length;
  const m = ew.length;
  const dp: number[][] = Array.from({ length: n + 1 }, () => new Array<number>(m + 1).fill(0));
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      if (bw[i] === ew[j]) {
        dp[i]![j] = dp[i + 1]![j + 1]! + 1;
      } else {
        dp[i]![j] = Math.max(dp[i + 1]![j]!, dp[i]![j + 1]!);
      }
    }
  }

  const tokens: DiffToken[] = [];
  let i = 0;
  let j = 0;
  while (i < n && j < m) {
    if (bw[i] === ew[j]) {
      tokens.push({ kind: "equal", text: bw[i]! });
      i++;
      j++;
    } else if (dp[i + 1]![j]! >= dp[i]![j + 1]!) {
      tokens.push({ kind: "del", text: bw[i]! });
      i++;
    } else {
      tokens.push({ kind: "ins", text: ew[j]! });
      j++;
    }
  }
  while (i < n) tokens.push({ kind: "del", text: bw[i++]! });
  while (j < m) tokens.push({ kind: "ins", text: ew[j++]! });

  const charDist = levenshtein(Array.from(base), Array.from(edit));
  const wordDist = levenshtein(bw, ew);
  const cer = Number((charDist / Math.max(base.length, edit.length, 1)).toFixed(4));
  const wer = Number((wordDist / Math.max(bw.length, ew.length, 1)).toFixed(4));

  return { tokens, cer, wer };
}

export function MultiModelDiffPane({
  baselineLabel = "Raw OCR / HTR",
  editedLabel = "Human Gold / Edited",
  baselineText,
  editedText,
  candidates = [],
  onVoteComparison,
  votedWinner,
}: MultiModelDiffPaneProps) {
  const { tokens, cer, wer } = useMemo(
    () => computeWordDiff(baselineText || "", editedText || ""),
    [baselineText, editedText],
  );

  return (
    <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="font-semibold text-slate-800">
          Inline Diff: <span className="text-rose-700">{baselineLabel}</span> →{" "}
          <span className="text-emerald-700">{editedLabel}</span>
        </div>
        <div className="flex items-center gap-2 font-mono text-[11px]">
          <span className="rounded bg-white px-2 py-0.5 text-slate-700 shadow-sm ring-1 ring-slate-200">
            CER {(cer * 100).toFixed(1)}%
          </span>
          <span className="rounded bg-white px-2 py-0.5 text-slate-700 shadow-sm ring-1 ring-slate-200">
            WER {(wer * 100).toFixed(1)}%
          </span>
        </div>
      </div>

      {/* Inline Word Diff */}
      <div className="rounded-lg border border-slate-200 bg-white p-2.5 leading-relaxed text-slate-800">
        {tokens.length === 0 ? (
          <span className="italic text-slate-400">No text to compare.</span>
        ) : (
          tokens.map((t, idx) => {
            if (t.kind === "del") {
              return (
                <span
                  key={idx}
                  className="mr-1 rounded bg-rose-100 px-1 text-rose-800 line-through"
                >
                  {t.text}
                </span>
              );
            }
            if (t.kind === "ins") {
              return (
                <span
                  key={idx}
                  className="mr-1 rounded bg-emerald-100 px-1 font-medium text-emerald-900"
                >
                  {t.text}
                </span>
              );
            }
            return (
              <span key={idx} className="mr-1">
                {t.text}
              </span>
            );
          })
        )}
      </div>

      {/* Multi-Model A/B Comparison */}
      {candidates.length >= 2 && (
        <div className="space-y-2 border-t border-slate-200 pt-2">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-slate-700">Side-by-Side Model Comparison</span>
            {onVoteComparison && (
              <div className="flex items-center gap-1.5">
                {(
                  [
                    ["model_a", `Vote A (1)`],
                    ["tie", "Tie"],
                    ["model_b", `Vote B (2)`],
                  ] as const
                ).map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => onVoteComparison(key)}
                    className={`rounded border px-2 py-0.5 font-medium transition ${
                      votedWinner === key
                        ? "border-emerald-600 bg-emerald-600 text-white"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            )}
          </div>
          <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
            {candidates.slice(0, 2).map((cand, idx) => (
              <div
                key={cand.model_id}
                className="rounded-lg border border-slate-200 bg-white p-2"
              >
                <div className="mb-1 flex items-center justify-between text-[11px] font-semibold text-slate-600">
                  <span>
                    {idx === 0 ? "Model A" : "Model B"}: {cand.model_id}
                  </span>
                  {cand.latency_ms !== undefined && (
                    <span className="font-mono text-slate-400">{cand.latency_ms}ms</span>
                  )}
                </div>
                <p className="whitespace-pre-wrap text-xs text-slate-800">{cand.text}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Keyboard Shortcuts Bar */}
      <div className="flex flex-wrap gap-2 text-[10px] text-slate-500">
        <span>Keys:</span>
        <kbd className="rounded border border-slate-300 bg-white px-1 font-mono">A</kbd> Approve
        <kbd className="rounded border border-slate-300 bg-white px-1 font-mono">D</kbd> Draw BBox
        <kbd className="rounded border border-slate-300 bg-white px-1 font-mono">J/K</kbd> Next/Prev
        <kbd className="rounded border border-slate-300 bg-white px-1 font-mono">1/2</kbd> A/B Winner
      </div>
    </div>
  );
}
