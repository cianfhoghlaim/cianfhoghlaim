/**
 * `/` — Repository Overview HomePage.
 * Prioritises visualising the repository design: hero stats, clickable top-level
 * directory map (linking to `/repo?path=<dir>` and `/demo#<section>`), and the
 * embedded root `README.md`.
 */
import { Link } from "@tanstack/react-router";
import * as React from "react";

import {
  collectDirPaths,
  countDirs,
  DEMO_SECTION_LABELS,
  dirChildren,
  formatCount,
  formatSize,
  GITHUB_REPO,
  normalizePath,
  ReadmeViewer,
  RepoTreemap,
  topLanguages,
  useRepoSnapshot,
} from "../components/repo";

export function HomePage(): React.ReactElement {
  const snapQ = useRepoSnapshot();
  const root = snapQ.data?.snapshot.root ?? null;
  const knownDirs = React.useMemo(
    () => (root ? collectDirPaths(root) : new Set<string>([""])),
    [root],
  );
  const topDirs = React.useMemo(() => (root ? dirChildren(root) : []), [root]);
  const dirCount = React.useMemo(() => (root ? countDirs(root) : 0), [root]);

  return (
    <div className="min-w-0 max-w-full space-y-8">
      {/* Hero */}
      <section className="rounded-2xl border border-[var(--cf-border)] bg-gradient-to-br from-[#0b1520] via-[#12212f] to-[#0f3a3c] p-6 text-white shadow-sm sm:p-8">
        <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
          <span className="rounded-full bg-teal-400/20 px-2.5 py-0.5 text-teal-200 ring-1 ring-teal-300/30">
            Repository Explorer
          </span>
          <span className="rounded-full bg-amber-300/20 px-2.5 py-0.5 text-amber-100 ring-1 ring-amber-200/30">
            Public Snapshot · Zero Vault Data
          </span>
          {snapQ.data?.snapshot.commit ? (
            <span className="rounded-full bg-white/10 px-2.5 py-0.5 font-mono text-slate-200">
              {snapQ.data.snapshot.commit.slice(0, 9)}
            </span>
          ) : null}
        </div>
        <h1 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">
          Cianfhoghlaim
        </h1>
        <p className="mt-2 max-w-3xl text-sm leading-relaxed text-slate-200">
          {root?.description ??
            "Polyglot monorepo uniting self-hosted zero-trust infrastructure, domain-transferable data and AI engineering pipelines, and bounded British Isles verticals."}
        </p>
        <div className="mt-5 flex flex-wrap gap-2.5">
          <Link to={"/repo" as never} className="cf-btn bg-teal-600 text-white hover:bg-teal-500">
            Browse Repo Explorer →
          </Link>
          <Link
            to={"/demo" as never}
            className="cf-btn border border-white/25 bg-white/10 text-white hover:bg-white/20"
          >
            Open Interactive Demo →
          </Link>
          <a
            href={GITHUB_REPO}
            target="_blank"
            rel="noopener noreferrer"
            className="cf-btn border border-white/25 bg-transparent text-slate-100 hover:bg-white/10"
          >
            View on GitHub ↗
          </a>
        </div>

        {root ? (
          <dl className="mt-6 grid grid-cols-2 gap-3 border-t border-white/10 pt-5 sm:grid-cols-4">
            <div>
              <dt className="text-[11px] uppercase tracking-wider text-slate-300">Files indexed</dt>
              <dd className="mt-0.5 text-xl font-bold">{formatCount(root.fileCount)}</dd>
            </div>
            <div>
              <dt className="text-[11px] uppercase tracking-wider text-slate-300">Directories</dt>
              <dd className="mt-0.5 text-xl font-bold">{formatCount(dirCount)}</dd>
            </div>
            <div>
              <dt className="text-[11px] uppercase tracking-wider text-slate-300">Snapshot size</dt>
              <dd className="mt-0.5 text-xl font-bold">{formatSize(root.sizeKb)}</dd>
            </div>
            <div>
              <dt className="text-[11px] uppercase tracking-wider text-slate-300">Top languages</dt>
              <dd className="mt-0.5 truncate text-sm font-semibold text-teal-200">
                {topLanguages(root, 3)
                  .map(([lang]) => lang)
                  .join(" · ") || "—"}
              </dd>
            </div>
          </dl>
        ) : null}
      </section>

      {snapQ.data?.source === "fixture" ? (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-2 text-xs text-amber-900">
          Showing development fixture because <code>/repo-explorer/tree.v1.json</code> was not
          found. Run <code>bun run repo:snapshot</code> to generate the live snapshot.
        </div>
      ) : null}

      {snapQ.isPending ? (
        <div className="cf-card p-6 text-sm cf-muted" role="status">
          Loading repository snapshot…
        </div>
      ) : snapQ.isError || !root ? (
        <div
          className="rounded-xl border border-amber-300 bg-amber-50 p-5 text-sm text-amber-950"
          role="alert"
        >
          <strong>Repository snapshot unavailable.</strong>{" "}
          {snapQ.error?.message ?? "Missing tree.v1.json."}{" "}
          <a href={GITHUB_REPO} target="_blank" rel="noopener noreferrer" className="underline">
            Browse the repository on GitHub ↗
          </a>
        </div>
      ) : (
        <>
          {/* Clickable top-level treemap + directory cards */}
          <section className="space-y-4">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <div>
                <div className="cf-eyebrow">Architecture Map</div>
                <h2 className="text-xl font-bold">Top-level directories</h2>
              </div>
              <Link to={"/repo" as never} className="cf-link text-xs font-medium">
                Open full tree explorer →
              </Link>
            </div>

            <div className="cf-card p-4">
              <RepoTreemap node={root} />
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {topDirs.map((dir) => {
                const target = normalizePath(dir.path);
                const feeds = dir.feeds ?? [];
                return (
                  <article
                    key={dir.path}
                    className="cf-card flex min-w-0 flex-col justify-between gap-3 p-4 transition hover:border-[var(--cf-accent)]"
                  >
                    <div className="space-y-1.5">
                      <div className="flex items-start justify-between gap-2">
                        <Link
                          to={"/repo" as never}
                          search={(target ? { path: target } : {}) as never}
                          className="font-mono text-sm font-bold text-[var(--cf-text)] hover:text-[var(--cf-accent)]"
                        >
                          {dir.name}/
                        </Link>
                        <span className="shrink-0 text-[11px] cf-muted">
                          {formatCount(dir.fileCount)} · {formatSize(dir.sizeKb)}
                        </span>
                      </div>
                      {dir.description ? (
                        <p className="text-xs leading-relaxed cf-muted">{dir.description}</p>
                      ) : null}
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5 border-t border-[var(--cf-border)] pt-2.5">
                      <Link
                        to={"/repo" as never}
                        search={(target ? { path: target } : {}) as never}
                        className="cf-chip"
                      >
                        {dir.readme ? "Read README" : "Explore"}
                      </Link>
                      {feeds.map((sec) => (
                        <a key={sec} href={`/demo#${sec}`} className="cf-chip">
                          Demo: {DEMO_SECTION_LABELS[sec] ?? sec}
                        </a>
                      ))}
                    </div>
                  </article>
                );
              })}
            </div>
          </section>

          {/* Embedded Root README */}
          <ReadmeViewer
            readmeUrl={root.readme}
            dirPath=""
            knownDirs={knownDirs}
            title="Root README"
          />
        </>
      )}
    </div>
  );
}

export default HomePage;
