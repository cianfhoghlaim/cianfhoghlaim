/**
 * `/` — Repository Overview HomePage.
 * Prioritises visualising the repository design: editorial hero with astrolabe motif,
 * clickable top-level directory map (linking to `/repo?path=<dir>` and `/demo#<section>`),
 * and the embedded root `README.md`.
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
    <div className="min-w-0 max-w-full space-y-10">
      {/* Editorial Hero with subtle astrolabe / compass motif */}
      <section className="cf-hero-motif rounded-2xl border border-[#233344] p-6 text-[#edf1f2] shadow-md sm:p-10">
        <div className="cf-hero-rings" aria-hidden="true" />
        <div className="relative z-10">
          <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
            <span className="rounded-full bg-[#0c5d56]/55 px-2.5 py-0.5 text-[#99f6e4] ring-1 ring-[#5eead4]/35">
              Repository Explorer
            </span>
            <span className="rounded-full bg-[#9a6b16]/35 px-2.5 py-0.5 text-[#f2cf66] ring-1 ring-[#f2cf66]/35">
              Public Snapshot · Zero Vault Data
            </span>
            {snapQ.data?.snapshot.commit ? (
              <span className="rounded-full bg-white/10 px-2.5 py-0.5 font-mono text-slate-200 ring-1 ring-white/15">
                {snapQ.data.snapshot.commit.slice(0, 9)}
              </span>
            ) : null}
          </div>

          <h1 className="cf-display mt-4 text-4xl font-bold tracking-tight text-white sm:text-5xl">
            Cianfhoghlaim
          </h1>
          <div
            aria-hidden="true"
            className="mt-3 h-0.5 w-16 rounded-full"
            style={{ background: "linear-gradient(90deg, #f2cf66 0%, #2dd4bf 100%)" }}
          />
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-[#cfd8dc] sm:text-base">
            {root?.description ??
              "Polyglot monorepo uniting self-hosted zero-trust infrastructure, domain-transferable data and AI engineering pipelines, and bounded British Isles verticals."}
          </p>

          <div className="mt-6 flex flex-wrap gap-2.5">
            <Link
              to={"/repo" as never}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#2dd4bf] px-4 py-2 text-xs font-bold text-[#081214] transition hover:bg-[#5eead4]"
            >
              Browse Repo Explorer →
            </Link>
            <Link
              to={"/demo" as never}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#f2cf66]/45 bg-[#9a6b16]/25 px-4 py-2 text-xs font-semibold text-[#f8e3a1] transition hover:bg-[#9a6b16]/40"
            >
              Open Interactive Demo →
            </Link>
            <a
              href={GITHUB_REPO}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/20 bg-white/5 px-4 py-2 text-xs font-semibold text-slate-100 transition hover:bg-white/15"
            >
              View on GitHub ↗
            </a>
          </div>

          {root ? (
            <dl className="mt-8 grid grid-cols-2 gap-4 border-t border-white/10 pt-5 sm:grid-cols-4">
              <div>
                <dt className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#90a4ab]">
                  Files indexed
                </dt>
                <dd className="cf-display mt-1 text-2xl font-bold text-white">
                  {formatCount(root.fileCount)}
                </dd>
              </div>
              <div>
                <dt className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#90a4ab]">
                  Directories
                </dt>
                <dd className="cf-display mt-1 text-2xl font-bold text-white">
                  {formatCount(dirCount)}
                </dd>
              </div>
              <div>
                <dt className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#90a4ab]">
                  Snapshot size
                </dt>
                <dd className="cf-display mt-1 text-2xl font-bold text-white">
                  {formatSize(root.sizeKb)}
                </dd>
              </div>
              <div>
                <dt className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#90a4ab]">
                  Top languages
                </dt>
                <dd className="mt-1.5 truncate font-mono text-xs font-semibold text-[#f2cf66]">
                  {topLanguages(root, 3)
                    .map(([lang]) => lang)
                    .join(" · ") || "—"}
                </dd>
              </div>
            </dl>
          ) : null}
        </div>
      </section>

      {snapQ.data?.source === "fixture" ? (
        <div
          className="rounded-lg border px-4 py-2 text-xs"
          style={{
            borderColor: "var(--cf-gold-border)",
            background: "var(--cf-gold-bg)",
            color: "var(--cf-gold)",
          }}
        >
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
          className="rounded-xl border p-5 text-sm"
          style={{
            borderColor: "var(--cf-rowan)",
            background: "var(--cf-rowan-bg)",
            color: "var(--cf-text)",
          }}
          role="alert"
        >
          <strong>Repository snapshot unavailable.</strong>{" "}
          {snapQ.error?.message ?? "Missing tree.v1.json."}{" "}
          <a href={GITHUB_REPO} target="_blank" rel="noopener noreferrer" className="cf-link">
            Browse the repository on GitHub ↗
          </a>
        </div>
      ) : (
        <>
          {/* Clickable top-level treemap + directory cards */}
          <section className="space-y-5">
            <div className="flex flex-wrap items-end justify-between gap-2 border-b border-[var(--cf-border)] pb-3">
              <div>
                <div className="cf-eyebrow">Architecture Map</div>
                <h2 className="cf-display mt-0.5 text-2xl font-bold sm:text-3xl">
                  Top-level directories
                </h2>
              </div>
              <Link to={"/repo" as never} className="cf-link text-xs font-semibold">
                Open full tree explorer →
              </Link>
            </div>

            <div className="cf-card p-4">
              <RepoTreemap node={root} />
            </div>

            <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
              {topDirs.map((dir) => {
                const target = normalizePath(dir.path);
                const feeds = dir.feeds ?? [];
                return (
                  <article
                    key={dir.path}
                    className="cf-card cf-card-interactive flex min-w-0 flex-col justify-between gap-3 p-4"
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
                        <span className="shrink-0 font-mono text-[10px] cf-muted">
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
                        className={dir.readme ? "cf-chip cf-chip-accent" : "cf-chip"}
                      >
                        {dir.readme ? "Read README" : "Explore"}
                      </Link>
                      {feeds.map((sec) => (
                        <a key={sec} href={`/demo#${sec}`} className="cf-chip cf-chip-gold">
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
