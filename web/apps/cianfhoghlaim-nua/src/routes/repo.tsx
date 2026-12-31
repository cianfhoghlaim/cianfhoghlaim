/**
 * `/repo` and `/repo?path=<dir>` — Interactive Repository Explorer.
 * Tree + proportional SVG treemap, per-directory stats & languages, breadcrumbs,
 * sibling/child links, embedded README, GitHub link, and demo-section links.
 */
import { Link, useRouterState } from "@tanstack/react-router";
import * as React from "react";

import {
  buildBreadcrumbs,
  CodePreviewPanel,
  collectDirPaths,
  DEMO_SECTION_LABELS,
  dirChildren,
  findNode,
  formatCount,
  formatSize,
  GITHUB_REPO,
  githubTreeUrl,
  normalizePath,
  parentPath,
  ReadmeViewer,
  RepoTree,
  RepoTreemap,
  siblingsOf,
  topLanguages,
  useRepoSnapshot,
} from "../components/repo";
import { RepoPedagogyPanel } from "../components/repo/RepoPedagogyPanel";

export function RepoExplorerPage(): React.ReactElement {
  const searchStr = useRouterState({ select: (s) => s.location.searchStr });
  const requestedPath = React.useMemo(() => {
    const params = new URLSearchParams(searchStr);
    return normalizePath(params.get("path"));
  }, [searchStr]);

  const [viewMode, setViewMode] = React.useState<"treemap" | "grid">("treemap");
  const snapQ = useRepoSnapshot();
  const root = snapQ.data?.snapshot.root ?? null;
  const knownDirs = React.useMemo(
    () => (root ? collectDirPaths(root) : new Set<string>([""])),
    [root],
  );
  const current = React.useMemo(
    () => (root ? findNode(root, requestedPath) : null),
    [root, requestedPath],
  );
  const activeNode = current ?? root;
  const activePath = activeNode ? normalizePath(activeNode.path) : "";
  const crumbs = React.useMemo(() => buildBreadcrumbs(activePath), [activePath]);
  const children = React.useMemo(() => (activeNode ? dirChildren(activeNode) : []), [activeNode]);
  const siblings = React.useMemo(
    () => (root && activeNode ? siblingsOf(root, activePath) : []),
    [root, activeNode, activePath],
  );
  const parent = parentPath(activePath);
  const langs = React.useMemo(
    () => (activeNode ? topLanguages(activeNode, 6) : []),
    [activeNode],
  );
  const langTotal = React.useMemo(
    () => langs.reduce((sum, [, count]) => sum + count, 0),
    [langs],
  );

  return (
    <div className="min-w-0 max-w-full space-y-6">
      {/* Header & breadcrumbs */}
      <header className="cf-card min-w-0 space-y-3 overflow-hidden p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="cf-eyebrow">Repository Explorer</div>
            <h1 className="break-words font-mono text-2xl font-bold tracking-tight [overflow-wrap:anywhere]">
              /{activePath}
            </h1>
            {activeNode?.description ? (
              <p className="max-w-3xl text-sm cf-muted">{activeNode.description}</p>
            ) : null}
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            {parent !== null ? (
              <Link
                to={"/repo" as never}
                search={(parent === "" ? {} : { path: parent }) as never}
                className="cf-btn cf-btn-quiet"
              >
                ↑ Parent
              </Link>
            ) : null}
            <a
              href={githubTreeUrl(activePath)}
              target="_blank"
              rel="noopener noreferrer"
              className="cf-btn cf-btn-quiet"
            >
              View on GitHub ↗
            </a>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px]">
          <span className="font-semibold text-[var(--cf-text-muted)]">Quick jump:</span>
          {[
            { label: "schemas_src (901 Models)", path: "schemas_src" },
            { label: "packages/structured-output", path: "packages/structured-output" },
            { label: "web/packages/structured-output", path: "web/packages/structured-output" },
            { label: "dlt_sources", path: "dlt_sources" },
            { label: "orchestration", path: "orchestration" },
            { label: "bonneagar/stacks", path: "bonneagar/stacks" },
          ].map((q) => (
            <Link
              key={q.path}
              to={"/repo" as never}
              search={{ path: q.path } as never}
              className={`cf-chip font-mono text-[10px] ${
                activePath === q.path ? "cf-chip-accent font-semibold" : "hover:border-[var(--cf-accent)]"
              }`}
            >
              {q.label}
            </Link>
          ))}
        </div>

        <nav aria-label="Directory breadcrumb" className="flex flex-wrap items-center gap-1 text-xs">
          {crumbs.map((c, idx) => (
            <React.Fragment key={c.path || "root"}>
              {idx > 0 ? <span className="cf-muted">/</span> : null}
              {idx === crumbs.length - 1 ? (
                <span className="font-mono font-semibold text-[var(--cf-text)]">{c.label}</span>
              ) : (
                <Link
                  to={"/repo" as never}
                  search={(c.path === "" ? {} : { path: c.path }) as never}
                  className="cf-link font-mono"
                >
                  {c.label}
                </Link>
              )}
            </React.Fragment>
          ))}
        </nav>

        {current === null && requestedPath !== "" && root ? (
          <div
            className="rounded-lg border px-3 py-2 text-xs"
            style={{
              borderColor: "var(--cf-warn-border)",
              background: "var(--cf-warn-bg)",
              color: "var(--cf-warn-text)",
            }}
            role="alert"
          >
            Directory <code className="font-mono">{requestedPath}</code> is not in the public
            snapshot (it may be excluded for privacy or deeper than the snapshot cap). Showing the
            repository root instead.
          </div>
        ) : null}
      </header>

      {snapQ.isPending ? (
        <div className="cf-card p-6 text-sm cf-muted" role="status">
          Loading repository tree…
        </div>
      ) : snapQ.isError || !root || !activeNode ? (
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
            Open repository on GitHub ↗
          </a>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-[260px_minmax(0,1fr)]">
          {/* Sidebar tree */}
          <aside className="cf-card flex max-h-[75vh] min-w-0 flex-col overflow-hidden p-3 lg:sticky lg:top-20">
            <div className="mb-2 flex items-center justify-between border-b border-[var(--cf-border)] pb-2">
              <span className="cf-eyebrow">Directories</span>
              <span className="text-[10px] cf-muted">{formatCount(root.fileCount)} files</span>
            </div>
            <RepoTree root={root} activePath={activePath} />
          </aside>

          {/* Main content */}
          <div className="min-w-0 space-y-6">
            {/* Directory stats — uniform 4-card KPI strip */}
            <section className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="cf-card flex h-full flex-col justify-between p-4">
                <div className="cf-eyebrow">Files</div>
                <div className="cf-display mt-1 text-2xl font-bold text-[var(--cf-text)]">
                  {formatCount(activeNode.fileCount)}
                </div>
              </div>
              <div className="cf-card flex h-full flex-col justify-between p-4">
                <div className="cf-eyebrow">Size</div>
                <div className="cf-display mt-1 text-2xl font-bold text-[var(--cf-text)]">
                  {formatSize(activeNode.sizeKb)}
                </div>
              </div>
              <div className="cf-card flex h-full flex-col justify-between p-4">
                <div className="cf-eyebrow">Child dirs</div>
                <div className="cf-display mt-1 text-2xl font-bold text-[var(--cf-text)]">
                  {formatCount(children.length)}
                </div>
              </div>
              <div className="cf-card flex h-full flex-col justify-between p-4">
                <div className="cf-eyebrow">Demo feeds</div>
                <div className="mt-1.5 flex flex-wrap gap-1">
                  {(activeNode.feeds ?? []).length > 0 ? (
                    (activeNode.feeds ?? []).map((sec) => (
                      <a key={sec} href={`/demo#${sec}`} className="cf-chip cf-chip-gold">
                        {DEMO_SECTION_LABELS[sec] ?? sec}
                      </a>
                    ))
                  ) : (
                    <span className="text-xs cf-muted">None mapped</span>
                  )}
                </div>
              </div>
            </section>

            {/* Languages breakdown */}
            {langs.length > 0 ? (
              <section className="cf-card space-y-2 p-4">
                <div className="cf-eyebrow">Languages</div>
                <div className="flex flex-wrap gap-2">
                  {langs.map(([lang, count]) => (
                    <span key={lang} className="cf-chip">
                      {lang} · {formatCount(count)}
                      {langTotal > 0 ? ` (${Math.round((count / langTotal) * 100)}%)` : ""}
                    </span>
                  ))}
                </div>
              </section>
            ) : null}

            {/* Treemap / child directory cards */}
            {children.length > 0 ? (
              <section className="cf-card space-y-3 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="cf-eyebrow">Subdirectories ({children.length})</div>
                  <div className="flex gap-1 text-xs">
                    <button
                      type="button"
                      onClick={() => setViewMode("treemap")}
                      className={`cf-chip cursor-pointer ${
                        viewMode === "treemap" ? "border-[var(--cf-accent)] font-semibold" : ""
                      }`}
                    >
                      Treemap
                    </button>
                    <button
                      type="button"
                      onClick={() => setViewMode("grid")}
                      className={`cf-chip cursor-pointer ${
                        viewMode === "grid" ? "border-[var(--cf-accent)] font-semibold" : ""
                      }`}
                    >
                      Grid
                    </button>
                  </div>
                </div>
                {viewMode === "treemap" ? (
                  <RepoTreemap node={activeNode} />
                ) : (
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    {children.map((child) => {
                      const tp = normalizePath(child.path);
                      return (
                        <Link
                          key={child.path}
                          to={"/repo" as never}
                          search={(tp ? { path: tp } : {}) as never}
                          className="cf-card cf-card-interactive flex h-full flex-col p-4 text-xs"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="truncate font-mono text-sm font-bold text-[var(--cf-text)]">
                              {child.name}/
                            </span>
                            <span className="shrink-0 font-mono text-[10px] cf-muted">
                              {formatCount(child.fileCount)}
                            </span>
                          </div>
                          <p className="mt-1.5 line-clamp-2 leading-relaxed cf-muted">
                            {child.description ?? `${formatSize(child.sizeKb)} indexed`}
                          </p>
                          <div className="mt-auto flex items-center justify-between gap-2 border-t border-[var(--cf-border)] pt-2.5 text-[11px]">
                            <span className={child.readme ? "font-semibold text-[var(--cf-accent)]" : "cf-muted"}>
                              {child.readme ? "Has README" : "Explore dir"}
                            </span>
                            <span className="cf-muted">→</span>
                          </div>
                        </Link>
                      );
                    })}
                  </div>
                )}
              </section>
            ) : null}

            {/* Pipeline explanation & inline code preview */}
            <CodePreviewPanel previewUrl={activeNode.previewUrl} dirPath={activePath} />

            {/* Recursive formative pedagogy lessons for this directory */}
            <RepoPedagogyPanel dirPath={activePath} />

            {/* Embedded README */}
            <ReadmeViewer
              readmeUrl={activeNode.readme}
              dirPath={activePath}
              knownDirs={knownDirs}
            />

            {/* Siblings */}
            {siblings.length > 0 ? (
              <section className="cf-card space-y-2 p-4">
                <div className="cf-eyebrow">Sibling directories</div>
                <div className="flex flex-wrap gap-1.5">
                  {siblings.slice(0, 24).map((sib) => {
                    const sp = normalizePath(sib.path);
                    return (
                      <Link
                        key={sib.path}
                        to={"/repo" as never}
                        search={(sp ? { path: sp } : {}) as never}
                        className="cf-chip font-mono"
                      >
                        {sib.name}/
                      </Link>
                    );
                  })}
                </div>
              </section>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}

export default RepoExplorerPage;
