/**
 * ThinkingTraceAccordion — Collapsible reasoning trace viewer for
 * Transformers.js 4.4 (`enable_thinking: true`) and AG-UI 1.0 `THINKING_*` events.
 */
import * as React from "react";

export interface ThinkingTraceAccordionProps {
  reasoning: string;
  label?: string;
  modelBadge?: string;
  defaultOpen?: boolean;
}

export function ThinkingTraceAccordion({
  reasoning,
  label = "Reasoning trace (enable_thinking)",
  modelBadge,
  defaultOpen = false,
}: ThinkingTraceAccordionProps): React.ReactElement | null {
  const [open, setOpen] = React.useState(defaultOpen);
  if (!reasoning.trim()) return null;

  return (
    <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-xs">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full cursor-pointer items-center justify-between gap-2 px-3 py-2 text-left font-semibold text-[var(--cf-text)] hover:bg-[var(--cf-surface)]/50"
      >
        <span className="inline-flex items-center gap-1.5">
          <span aria-hidden="true" className="font-mono text-[10px] text-[var(--cf-gold)]">
            {open ? "▾" : "▸"}
          </span>
          <span>{label}</span>
        </span>
        {modelBadge ? (
          <span className="cf-chip font-mono text-[10px]">{modelBadge}</span>
        ) : null}
      </button>
      {open ? (
        <pre className="max-h-56 overflow-auto border-t border-[var(--cf-border)] px-3 py-2.5 font-mono text-[11px] leading-relaxed whitespace-pre-wrap text-[var(--cf-text-muted)]">
          {reasoning}
        </pre>
      ) : null}
    </div>
  );
}
