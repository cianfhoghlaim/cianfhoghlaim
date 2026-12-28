/**
 * Per-directory Formative Learning Outcomes & 5-Rung Evidence Ladder panel for `/repo`.
 * Reads `/edge-snapshots/repo-pedagogy.v1.json` (zero-egress sanitized snapshot).
 */
import { useQuery } from "@tanstack/react-query";
import * as React from "react";

import type { RepoPedagogySnapshot } from "../../lib/tanstack-ecosystem/catalog";

export function RepoPedagogyPanel({ dirPath }: { dirPath: string }): React.ReactElement | null {
  const pedagogyQ = useQuery<RepoPedagogySnapshot>({
    queryKey: ["repo-pedagogy-snapshot"],
    queryFn: async () => {
      const res = await fetch("/edge-snapshots/repo-pedagogy.v1.json");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json() as Promise<RepoPedagogySnapshot>;
    },
    staleTime: 60_000,
  });

  const matched = React.useMemo(() => {
    const all = pedagogyQ.data?.outcomes ?? [];
    if (!dirPath) return all.slice(0, 5);
    return all.filter(
      (o) => dirPath.startsWith(o.directory_scope) || o.directory_scope.startsWith(dirPath),
    );
  }, [pedagogyQ.data, dirPath]);

  if (matched.length === 0) return null;

  return (
    <section className="cf-card space-y-3 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="cf-eyebrow">Formative Engineering Lessons ({matched.length})</div>
        <a href="/demo#tanstack" className="cf-link text-xs font-semibold hover:underline">
          Full Ledger &amp; TanStack Ecosystem →
        </a>
      </div>
      <ul className="space-y-2 text-xs">
        {matched.map((item) => (
          <li
            key={item.outcome_id}
            className="space-y-1 rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/50 p-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-1.5">
              <code className="font-mono font-semibold text-[var(--cf-text)]">
                {item.directory_scope}
              </code>
              <div className="flex gap-1">
                <span className="cf-chip">{item.primm_stage}</span>
                <span className="cf-chip cf-chip-gold">{item.evidence_rung}</span>
              </div>
            </div>
            <p className="cf-muted">
              <strong>Pitfall:</strong> {item.pitfall_observed}
            </p>
            <p className="text-[var(--cf-text)]">
              <strong>Pattern:</strong> {item.corrective_pattern}
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}
