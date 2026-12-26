/**
 * `/` — Repository Overview HomePage.
 *
 * Ordered for progressive learning (Google Antigravity / developer-docs rhythm):
 *   Hero -> Start Here (4 equal-height paths) -> Uniform KPI Strip (5 cards)
 *   -> Core Architecture Pillars (12 ordered equal-height cards + Other Directories)
 *   -> Visual Repository Map (RepoTreemap) -> Root README (#root-readme).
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
  type RepoNode,
  RepoTreemap,
  useRepoSnapshot,
} from "../components/repo";

const START_HERE_CARDS: ReadonlyArray<{
  step: string;
  title: string;
  description: string;
  cta: string;
  to: "/repo" | "/demo";
  search?: { path: string };
}> = [
  {
    step: "01 · Read",
    title: "Architecture & Docs",
    description:
      "Start with the consolidated handbooks, deployment guides, and architecture map in docs/.",
    cta: "Open docs/ →",
    to: "/repo",
    search: { path: "docs" },
  },
  {
    step: "02 · Build",
    title: "Data & Lakehouse",
    description:
      "Explore cache-first dlt sources, BAML schemas, CocoIndex flows, and DuckLake pipelines.",
    cta: "Open dlt_sources/ →",
    to: "/repo",
    search: { path: "dlt_sources" },
  },
  {
    step: "03 · Research",
    title: "Agents & Academic Library",
    description:
      "Browse the 7-pillar academic library alongside ADK tools and neutral discourse analytics.",
    cta: "Open docs/academic/ →",
    to: "/repo",
    search: { path: "docs/academic" },
  },
  {
    step: "04 · Explore",
    title: "Interactive Demo",
    description:
      "Inspect sanitized snapshots across pipeline stages, infra, education, notebooks, and research.",
    cta: "Open /demo →",
    to: "/demo",
  },
];

const CORE_PILLAR_ORDER: ReadonlyArray<{
  name: string;
  label: string;
  fallbackDesc: string;
}> = [
  {
    name: "docs",
    label: "Documentation Hub",
    fallbackDesc: "Authored handbooks, consolidated digests, and the 7-pillar academic library.",
  },
  {
    name: "bonneagar",
    label: "Zero-Trust Infra",
    fallbackDesc: "116 active Docker Compose stacks, Komodo GitOps, Pangolin, and Infisical.",
  },
  {
    name: "dlt_sources",
    label: "Ingestion Layer",
    fallbackDesc: "Cache-first dlt pipelines, party evidence, and read-only corpus mirrors.",
  },
  {
    name: "baml_src",
    label: "Typed Extraction",
    fallbackDesc: "240 BAML schemas generating Python Pydantic and TypeScript Zod clients.",
  },
  {
    name: "cocoindex_flows",
    label: "Incremental Indexing",
    fallbackDesc: "CocoIndex 1.4 embedding flows feeding hybrid LanceDB and graph indices.",
  },
  {
    name: "orchestration",
    label: "Dagster Control",
    fallbackDesc: "Software-defined assets, YAML components, checks, and Layer 1–3 schedules.",
  },
  {
    name: "meaisinfhoghlaim",
    label: "Document & ML Core",
    fallbackDesc: "LazyPDFFactory, OCR/VLM ensemble, model registry, and alignment pipelines.",
  },
  {
    name: "agents",
    label: "Agent Fleet & Tools",
    fallbackDesc: "Google ADK workflows, Antigravity SDK bridge, and neutral analytics tools.",
  },
  {
    name: "sruth",
    label: "Domain Verticals",
    fallbackDesc: "Six isolated verticals covering education, law, OSINT, languages, and MMO.",
  },
  {
    name: "web",
    label: "Web & Edge Apps",
    fallbackDesc: "TanStack Start UI, Hono/oRPC API gateway, and Cloudflare Workers demo.",
  },
  {
    name: "notebooks",
    label: "Marimo Dashboards",
    fallbackDesc: "Reactive Python notebooks exported to standalone Pyodide WASM bundles.",
  },
  {
    name: "packages",
    label: "Shared Packages",
    fallbackDesc: "Reusable uv workspace libraries including Codeolas upstream change tracking.",
  },
];

function countReadmes(node: RepoNode): number {
  let total = node.readme ? 1 : 0;
  for (const child of node.children ?? []) {
    if (child.kind === "dir") total += countReadmes(child);
  }
  return total;
}

export function HomePage(): React.ReactElement {
  const snapQ = useRepoSnapshot();
  const root = snapQ.data?.snapshot.root ?? null;

  const knownDirs = React.useMemo(
    () => (root ? collectDirPaths(root) : new Set<string>([""])),
    [root],
  );
  const topDirs = React.useMemo(() => (root ? dirChildren(root) : []), [root]);
  const dirCount = React.useMemo(() => (root ? countDirs(root) : 0), [root]);
  const readmeCount = React.useMemo(() => (root ? countReadmes(root) : 0), [root]);

  const { orderedPillars, otherDirs } = React.useMemo(() => {
    const byName = new Map(topDirs.map((d) => [d.name, d]));
    const coreSet = new Set(CORE_PILLAR_ORDER.map((p) => p.name));
    const ordered = CORE_PILLAR_ORDER.map((meta, idx) => ({
      index: String(idx + 1).padStart(2, "0"),
      meta,
      node: byName.get(meta.name) ?? null,
    }));
    const rest = topDirs.filter((d) => !coreSet.has(d.name));
    return { orderedPillars: ordered, otherDirs: rest };
  }, [topDirs]);

  const commitShort = snapQ.data?.snapshot.commit
    ? snapQ.data.snapshot.commit.slice(0, 9)
    : "—";

  return (
    <div className="min-w-0 max-w-full space-y-10">
      {/* Hero — compact so Start Here sits cleanly above/at the fold */}
      <section className="cf-hero-motif rounded-2xl border border-[#233344] px-6 py-7 text-[#edf1f2] shadow-md sm:px-8 sm:py-8">
        <div className="cf-hero-rings" aria-hidden="true" />
        <div className="relative z-10 max-w-3xl space-y-3">
          <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
            <span className="rounded-full bg-[#0c5d56]/55 px-2.5 py-0.5 text-[#99f6e4] ring-1 ring-[#5eead4]/35">
              Repo-First Public Demo
            </span>
            <span className="rounded-full bg-[#9a6b16]/35 px-2.5 py-0.5 text-[#f2cf66] ring-1 ring-[#f2cf66]/35">
              Sanitized Snapshot · Zero Vault Data
            </span>
          </div>

          <h1 className="cf-display text-3xl font-bold tracking-tight text-white sm:text-4xl">
            Cianfhoghlaim
          </h1>
          <div
            aria-hidden="true"
            className="h-0.5 w-14 rounded-full"
            style={{ background: "linear-gradient(90deg, #f2cf66 0%, #2dd4bf 100%)" }}
          />
          <p className="text-sm leading-relaxed text-[#cfd8dc] sm:text-base">
            Polyglot monorepo uniting self-hosted zero-trust infrastructure, domain-transferable
            data and AI pipelines, and bounded British Isles verticals—built to be read, audited,
            and reused piece by piece.
          </p>

          <div className="flex flex-wrap items-center gap-2.5 pt-1">
            <Link
              to={"/repo" as never}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#2dd4bf] px-4 py-2 text-xs font-bold text-[#081214] transition hover:bg-[#5eead4]"
            >
              Explore Repository →
            </Link>
            <Link
              to={"/demo" as never}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#f2cf66]/45 bg-[#9a6b16]/25 px-4 py-2 text-xs font-semibold text-[#f8e3a1] transition hover:bg-[#9a6b16]/40"
            >
              Open Interactive Demo →
            </Link>
            <a
              href="#root-readme"
              className="inline-flex items-center gap-1 rounded-lg px-2.5 py-2 text-xs font-medium text-[#cbd5e1] underline underline-offset-4 transition hover:text-white"
            >
              Jump to README ↓
            </a>
          </div>
        </div>
      </section>

      {/* Section 1 — Start Here (4 equal-height cards) */}
      <section aria-labelledby="start-here-heading" className="space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <div className="cf-eyebrow">Learning Path</div>
            <h2 id="start-here-heading" className="cf-display mt-0.5 text-2xl font-bold">
              Start Here
            </h2>
          </div>
          <a
            href={GITHUB_REPO}
            target="_blank"
            rel="noopener noreferrer"
            className="cf-link text-xs font-semibold"
          >
            View source on GitHub ↗
          </a>
        </div>

        <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
          {START_HERE_CARDS.map((card) => (
            <Link
              key={card.title}
              to={card.to as never}
              search={(card.search ?? {}) as never}
              className="cf-card cf-card-interactive flex h-full flex-col gap-2 p-4"
            >
              <div className="cf-eyebrow">{card.step}</div>
              <h3 className="text-sm font-bold text-[var(--cf-text)]">{card.title}</h3>
              <p className="line-clamp-2 text-xs leading-relaxed cf-muted">{card.description}</p>
              <span className="mt-auto pt-2 text-xs font-semibold text-[var(--cf-accent)]">
                {card.cta}
              </span>
            </Link>
          ))}
        </div>
      </section>

      {/* Section 2 — Uniform KPI Strip (5 equal-width cards) */}
      {root ? (
        <section aria-label="Repository metrics" className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
          {[
            { label: "Tracked Files", value: formatCount(root.fileCount), sub: formatSize(root.sizeKb) },
            { label: "Embedded READMEs", value: formatCount(readmeCount), sub: `${formatCount(dirCount)} dirs` },
            { label: "Core Pillars", value: "12", sub: "ordered by flow" },
            { label: "Root Commit", value: commitShort, sub: "public snapshot", mono: true },
            { label: "Demo Sections", value: "8", sub: "interactive /demo" },
          ].map((kpi) => (
            <div key={kpi.label} className="cf-card flex h-full flex-col justify-between p-4">
              <div className="cf-eyebrow">{kpi.label}</div>
              <div
                className={`mt-1.5 font-bold text-[var(--cf-text)] ${
                  kpi.mono ? "font-mono text-lg" : "cf-display text-2xl"
                }`}
              >
                {kpi.value}
              </div>
              <div className="mt-0.5 text-[11px] cf-muted">{kpi.sub}</div>
            </div>
          ))}
        </section>
      ) : null}

      {snapQ.data?.source === "fixture" ? (
        <div
          className="rounded-lg border px-4 py-2 text-xs"
          style={{
            borderColor: "var(--cf-warn-border)",
            background: "var(--cf-warn-bg)",
            color: "var(--cf-warn-text)",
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
            borderColor: "var(--cf-warn-border)",
            background: "var(--cf-warn-bg)",
            color: "var(--cf-warn-text)",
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
          {/* Section 3 — Core Architecture Pillars (uniform equal-height grid) */}
          <section aria-labelledby="pillars-heading" className="space-y-4">
            <div className="flex flex-wrap items-end justify-between gap-2 border-b border-[var(--cf-border)] pb-3">
              <div>
                <div className="cf-eyebrow">Architecture Flow</div>
                <h2 id="pillars-heading" className="cf-display mt-0.5 text-2xl font-bold">
                  Core Architecture Pillars
                </h2>
              </div>
              <Link to={"/repo" as never} className="cf-link text-xs font-semibold">
                Open full tree explorer →
              </Link>
            </div>

            <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
              {orderedPillars.map(({ index, meta, node }) => {
                const target = node ? normalizePath(node.path) : meta.name;
                const primaryFeed = node?.feeds?.[0];
                const desc = node?.description ?? meta.fallbackDesc;
                return (
                  <article
                    key={meta.name}
                    className="cf-card cf-card-interactive flex h-full min-w-0 flex-col p-4"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="cf-eyebrow">
                        {index} · {meta.name}
                      </span>
                      {node ? (
                        <span className="shrink-0 font-mono text-[10px] cf-muted">
                          {formatCount(node.fileCount)} · {formatSize(node.sizeKb)}
                        </span>
                      ) : null}
                    </div>
                    <h3 className="mt-1.5 text-sm font-bold text-[var(--cf-text)]">
                      {meta.label}
                    </h3>
                    <p className="mt-1 line-clamp-2 text-xs leading-relaxed cf-muted">{desc}</p>
                    <div className="mt-auto flex flex-wrap items-center gap-1.5 border-t border-[var(--cf-border)] pt-3">
                      <Link
                        to={"/repo" as never}
                        search={{ path: target } as never}
                        className="cf-chip cf-chip-accent"
                      >
                        Browse dir →
                      </Link>
                      {primaryFeed ? (
                        <a href={`/demo#${primaryFeed}`} className="cf-chip cf-chip-gold">
                          Demo: {DEMO_SECTION_LABELS[primaryFeed] ?? primaryFeed} →
                        </a>
                      ) : null}
                    </div>
                  </article>
                );
              })}
            </div>

            {otherDirs.length > 0 ? (
              <div className="cf-card space-y-2.5 p-4">
                <div className="cf-eyebrow">Other Directories ({otherDirs.length})</div>
                <div className="flex flex-wrap gap-1.5">
                  {otherDirs.map((dir) => {
                    const tp = normalizePath(dir.path);
                    return (
                      <Link
                        key={dir.path}
                        to={"/repo" as never}
                        search={(tp ? { path: tp } : {}) as never}
                        className="cf-chip font-mono"
                      >
                        {dir.name}/
                        <span className="cf-muted font-sans text-[10px]">
                          {formatCount(dir.fileCount)}
                        </span>
                      </Link>
                    );
                  })}
                </div>
              </div>
            ) : null}
          </section>

          {/* Section 4 — Visual Repository Map */}
          <section aria-labelledby="treemap-heading" className="space-y-3">
            <div>
              <div className="cf-eyebrow">Proportional Overview</div>
              <h2 id="treemap-heading" className="cf-display mt-0.5 text-2xl font-bold">
                Visual Repository Map
              </h2>
              <p className="mt-1 text-xs cf-muted">
                Each rectangle is sized proportionally by indexed file count and colored across the
                Atlantic-to-Gold palette. Select any block to open its directory and README.
              </p>
            </div>
            <div className="cf-card p-4">
              <RepoTreemap node={root} />
            </div>
          </section>

          {/* Section 5 — Root README */}
          <div id="root-readme" className="scroll-mt-24">
            <ReadmeViewer
              readmeUrl={root.readme}
              dirPath=""
              knownDirs={knownDirs}
              title="Root README"
            />
          </div>
        </>
      )}
    </div>
  );
}

export default HomePage;
