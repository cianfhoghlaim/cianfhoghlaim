/**
 * Shared primitives for the single interactive demo page (`/demo`).
 *
 * Every section is captioned with the repository directories that produce it,
 * linking into the Repo Explorer (`/repo?path=<dir>`).
 */
import * as React from "react";

export const GITHUB_REPO = "https://github.com/cianfhoghlaim/cianfhoghlaim";

export interface SnapshotState<T> {
  data: T | null;
  status: "loading" | "ready" | "unavailable";
}

/** Fetch a static JSON asset once; never throws (graceful `unavailable`). */
export function useStaticJson<T>(url: string): SnapshotState<T> {
  const [state, setState] = React.useState<SnapshotState<T>>({ data: null, status: "loading" });
  React.useEffect(() => {
    const controller = new AbortController();
    fetch(url, { signal: controller.signal })
      .then((res) => (res.ok ? (res.json() as Promise<T>) : Promise.reject(new Error(String(res.status)))))
      .then((data) => setState({ data, status: "ready" }))
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setState({ data: null, status: "unavailable" });
      });
    return () => controller.abort();
  }, [url]);
  return state;
}

export function repoHref(path: string): string {
  return `/repo?path=${encodeURIComponent(path.replace(/\/+$/, ""))}`;
}

export function DemoSection({
  id,
  title,
  lead,
  repoPaths,
  children,
}: {
  id: string;
  title: string;
  lead: string;
  repoPaths: ReadonlyArray<string>;
  children: React.ReactNode;
}): React.ReactElement {
  return (
    <section id={id} aria-labelledby={`${id}-title`} className="scroll-mt-28 space-y-4">
      <header className="space-y-1.5 border-b border-[var(--cf-border)] pb-3">
        <h2 id={`${id}-title`} className="cf-display text-2xl font-bold tracking-tight text-[var(--cf-text)]">
          {title}
        </h2>
        <p className="max-w-3xl text-sm leading-relaxed text-[var(--cf-text-muted)]">{lead}</p>
        <p className="flex flex-wrap items-center gap-1.5 text-xs text-[var(--cf-text-muted)]">
          <span className="cf-eyebrow">Produced by</span>
          {repoPaths.map((p) => (
            <a
              key={p}
              href={repoHref(p)}
              className="cf-chip font-mono text-[11px] text-[var(--cf-accent)] transition hover:border-[var(--cf-accent)]"
            >
              {p}
            </a>
          ))}
        </p>
      </header>
      {children}
    </section>
  );
}

export function Card({
  title,
  children,
  className = "",
}: {
  title?: string;
  children: React.ReactNode;
  className?: string;
}): React.ReactElement {
  return (
    <div className={`cf-card p-4 ${className}`}>
      {title ? <h3 className="mb-2 text-sm font-bold text-[var(--cf-text)]">{title}</h3> : null}
      {children}
    </div>
  );
}

export function Stat({ label, value, sub }: { label: string; value: React.ReactNode; sub?: string }): React.ReactElement {
  return (
    <div className="flex h-full flex-col justify-between rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] px-3 py-2.5">
      <div className="cf-display text-xl font-bold text-[var(--cf-text)]">{value}</div>
      <div className="cf-eyebrow mt-0.5 text-[10px]">{label}</div>
      {sub ? <div className="text-[11px] text-[var(--cf-text-muted)]">{sub}</div> : null}
    </div>
  );
}

export function Unavailable({ what }: { what: string }): React.ReactElement {
  return (
    <p className="rounded-lg border border-dashed border-[var(--cf-border)] bg-[var(--cf-surface-2)] px-3 py-4 text-xs text-[var(--cf-text-muted)]">
      {what} is not available in this build. It is generated at deploy time from the repository
      (see the directories listed above).
    </p>
  );
}

export function fmt(n: unknown): string {
  return typeof n === "number" && Number.isFinite(n) ? n.toLocaleString("en-IE") : "—";
}
