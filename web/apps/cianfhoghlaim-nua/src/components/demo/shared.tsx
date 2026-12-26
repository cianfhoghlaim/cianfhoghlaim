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
      <header className="space-y-1.5 border-b border-slate-200 pb-3">
        <h2 id={`${id}-title`} className="text-xl font-bold text-slate-900">
          {title}
        </h2>
        <p className="max-w-3xl text-sm leading-relaxed text-slate-600">{lead}</p>
        <p className="flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
          <span className="font-semibold uppercase tracking-wide">Produced by</span>
          {repoPaths.map((p) => (
            <a
              key={p}
              href={repoHref(p)}
              className="rounded-md border border-slate-200 bg-white px-2 py-0.5 font-mono text-[11px] text-indigo-700 hover:border-indigo-300"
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
    <div className={`rounded-xl border border-slate-200 bg-white p-4 shadow-xs ${className}`}>
      {title ? <h3 className="mb-2 text-sm font-bold text-slate-900">{title}</h3> : null}
      {children}
    </div>
  );
}

export function Stat({ label, value, sub }: { label: string; value: React.ReactNode; sub?: string }): React.ReactElement {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
      <div className="text-lg font-bold text-slate-900">{value}</div>
      <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{label}</div>
      {sub ? <div className="text-[11px] text-slate-500">{sub}</div> : null}
    </div>
  );
}

export function Unavailable({ what }: { what: string }): React.ReactElement {
  return (
    <p className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-3 py-4 text-xs text-slate-600">
      {what} is not available in this build. It is generated at deploy time from the repository
      (see the directories listed above).
    </p>
  );
}

export function fmt(n: unknown): string {
  return typeof n === "number" && Number.isFinite(n) ? n.toLocaleString("en-IE") : "—";
}
