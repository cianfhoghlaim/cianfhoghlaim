import * as React from "react";

interface LeabharlannRootSummary {
  id: "gemini_deep_research" | "ollscoil_na_gaillimhe";
  label: string;
  githubUrl: string;
  fileCount: number;
  subdirCount: number;
  totalBytes: number;
  totalSizeHuman: string;
  summary: string;
}

interface LeabharlannSubdirectory {
  path: string;
  name: string;
  label: string;
  depth: number;
  root: "gemini_deep_research" | "ollscoil_na_gaillimhe";
  category: string;
  directFileCount: number;
  totalFileCount: number;
  totalBytes: number;
  totalSizeHuman: string;
  topFormats: string[];
  summary: string;
  githubUrl: string;
  branch: string;
}

interface LeabharlannFileItem {
  path: string;
  name: string;
  dir: string;
  root: "gemini_deep_research" | "ollscoil_na_gaillimhe";
  category: string;
  ext: string;
  sizeBytes: number;
  sizeHuman: string;
  title: string;
  summary: string;
  githubUrl: string;
  branch: string;
  badge?: string;
}

interface LeabharlannCatalogPayload {
  schemaVersion: string;
  generatedAt: string;
  repository: string;
  roots: LeabharlannRootSummary[];
  totals: {
    files: number;
    subdirectories: number;
    totalBytes: number;
    totalSizeHuman: string;
  };
  subdirectories: LeabharlannSubdirectory[];
  files: LeabharlannFileItem[];
}

const DEFAULT_FILES_PER_GROUP = 25;
const DEFAULT_VISIBLE_GROUPS = 30;

export function LeabharlannCatalogExplorer(): React.ReactElement {
  const [catalog, setCatalog] = React.useState<LeabharlannCatalogPayload | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [loading, setLoading] = React.useState<boolean>(true);

  const [rootFilter, setRootFilter] = React.useState<
    "all" | "gemini_deep_research" | "ollscoil_na_gaillimhe"
  >("all");
  const [categoryFilter, setCategoryFilter] = React.useState<string>("all");
  const [subdirFilter, setSubdirFilter] = React.useState<string>("all");
  const [formatFilter, setFormatFilter] = React.useState<string>("all");
  const [query, setQuery] = React.useState<string>("");
  const deferredQuery = React.useDeferredValue(query.trim().toLowerCase());

  const [expandAllGroups, setExpandAllGroups] = React.useState<boolean>(false);
  const [openGroups, setOpenGroups] = React.useState<Record<string, boolean>>({});
  const [showAllFilesInGroup, setShowAllFilesInGroup] = React.useState<Record<string, boolean>>({});
  const [showAllGroups, setShowAllGroups] = React.useState<boolean>(false);
  const [includeContainerDirs, setIncludeContainerDirs] = React.useState<boolean>(true);

  React.useEffect(() => {
    let cancelled = false;
    fetch("/edge-snapshots/leabharlann-catalog.v1.json")
      .then((res) => {
        if (!res.ok) {
          throw new Error(`HTTP ${res.status} loading leabharlann-catalog.v1.json`);
        }
        return res.json() as Promise<LeabharlannCatalogPayload>;
      })
      .then((data) => {
        if (cancelled) return;
        setCatalog(data);
        // Open top representative subdirectories initially
        const initialOpen: Record<string, boolean> = {};
        const seeded = data.subdirectories
            .filter((d) => d.directFileCount > 0)
            .slice(0, 4);
        for (const d of seeded) {
          initialOpen[d.path] = true;
        }
        setOpenGroups(initialOpen);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : String(err));
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Reset dependent filters cleanly when root changes
  const handleRootChange = (next: "all" | "gemini_deep_research" | "ollscoil_na_gaillimhe") => {
    setRootFilter(next);
    setCategoryFilter("all");
    setSubdirFilter("all");
    setShowAllGroups(false);
  };

  const categories = React.useMemo(() => {
    if (!catalog) return [];
    const counts = new Map<string, number>();
    for (const f of catalog.files) {
      if (rootFilter !== "all" && f.root !== rootFilter) continue;
      const key = `${f.root}/${f.category}`;
      counts.set(key, (counts.get(key) ?? 0) + 1);
    }
    return Array.from(counts.entries())
      .sort((a, b) => b[1] - a[1])
      .map(([key, count]) => ({ key, label: key.split("/")[1] ?? key, count }));
  }, [catalog, rootFilter]);

  const availableSubdirs = React.useMemo(() => {
    if (!catalog) return [];
    return catalog.subdirectories.filter((d) => {
      if (rootFilter !== "all" && d.root !== rootFilter) return false;
      if (categoryFilter !== "all" && `${d.root}/${d.category}` !== categoryFilter) return false;
      return true;
    });
  }, [catalog, rootFilter, categoryFilter]);

  const filteredFiles = React.useMemo(() => {
    if (!catalog) return [];
    return catalog.files.filter((f) => {
      if (rootFilter !== "all" && f.root !== rootFilter) return false;
      if (categoryFilter !== "all" && `${f.root}/${f.category}` !== categoryFilter) return false;
      if (
        subdirFilter !== "all" &&
        f.dir !== subdirFilter &&
        !f.dir.startsWith(`${subdirFilter}/`)
      ) {
        return false;
      }
      if (formatFilter !== "all") {
        if (formatFilter === "office" && ![".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".pages"].includes(f.ext)) {
          return false;
        } else if (
          formatFilter === "code" &&
          ![".ipynb", ".py", ".java", ".rmd", ".r", ".sql", ".m", ".mws", ".mw", ".ggb", ".html", ".js", ".ts", ".c", ".cpp", ".json"].includes(f.ext)
        ) {
          return false;
        } else if (
          formatFilter === "media" &&
          ![".png", ".jpg", ".jpeg", ".gif", ".svg", ".mp3", ".mp4", ".m4a", ".wav"].includes(f.ext)
        ) {
          return false;
        } else if (formatFilter.startsWith(".") && f.ext !== formatFilter) {
          return false;
        }
      }
      if (deferredQuery) {
        const hay = `${f.path} ${f.title} ${f.summary} ${f.ext}`.toLowerCase();
        if (!hay.includes(deferredQuery)) return false;
      }
      return true;
    });
  }, [catalog, rootFilter, categoryFilter, subdirFilter, formatFilter, deferredQuery]);

  const filesByDir = React.useMemo(() => {
    const map = new Map<string, LeabharlannFileItem[]>();
    for (const f of filteredFiles) {
      const list = map.get(f.dir);
      if (list) {
        list.push(f);
      } else {
        map.set(f.dir, [f]);
      }
    }
    return map;
  }, [filteredFiles]);

  const visibleSubdirectories = React.useMemo(() => {
    if (!catalog) return [];
    const hasActiveFileFilter = formatFilter !== "all" || deferredQuery.length > 0;
    return catalog.subdirectories.filter((d) => {
      if (rootFilter !== "all" && d.root !== rootFilter) return false;
      if (categoryFilter !== "all" && `${d.root}/${d.category}` !== categoryFilter) return false;
      if (
        subdirFilter !== "all" &&
        d.path !== subdirFilter &&
        !d.path.startsWith(`${subdirFilter}/`)
      ) {
        return false;
      }
      const directMatches = filesByDir.get(d.path)?.length ?? 0;
      if (hasActiveFileFilter) {
        const dirTextMatch =
          deferredQuery.length > 0 &&
          `${d.path} ${d.label} ${d.summary}`.toLowerCase().includes(deferredQuery) &&
          formatFilter === "all";
        return directMatches > 0 || dirTextMatch;
      }
      if (!includeContainerDirs && d.directFileCount === 0) return false;
      return true;
    });
  }, [
    catalog,
    rootFilter,
    categoryFilter,
    subdirFilter,
    formatFilter,
    deferredQuery,
    filesByDir,
    includeContainerDirs,
  ]);

  const displayedGroups =
    showAllGroups || expandAllGroups || deferredQuery.length > 0 || subdirFilter !== "all"
      ? visibleSubdirectories
      : visibleSubdirectories.slice(0, DEFAULT_VISIBLE_GROUPS);

  const toggleGroup = (dirPath: string) => {
    setOpenGroups((prev) => ({
      ...prev,
      [dirPath]: !(expandAllGroups || prev[dirPath]),
    }));
    if (expandAllGroups) {
      setExpandAllGroups(false);
    }
  };

  return (
    <div
      id="leabharlann-catalog"
      className="rounded-xl border border-indigo-200 bg-gradient-to-b from-indigo-50/40 via-white to-white p-4 shadow-xs space-y-4"
    >
      {/* Header + Direct GitHub Tree Links */}
      <div className="flex flex-col gap-3 border-b border-slate-200 pb-3 lg:flex-row lg:items-start lg:justify-between">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-block rounded-full bg-indigo-100 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wide text-indigo-900">
              Complete File &amp; Subdirectory Summary Catalog
            </span>
            {catalog ? (
              <span className="font-mono text-[11px] font-semibold text-slate-600">
                {catalog.totals.files.toLocaleString()} files ·{" "}
                {catalog.totals.subdirectories.toLocaleString()} subdirectories ·{" "}
                {catalog.totals.totalSizeHuman}
              </span>
            ) : null}
          </div>
          <h3 className="text-base font-bold text-slate-900">
            Leabharlann Explorer —{" "}
            <code className="text-indigo-800">gemini_deep_research/</code> &amp;{" "}
            <code className="text-emerald-800">ollscoil_na_gaillimhe/</code>
          </h3>
          <p className="text-xs leading-relaxed text-slate-600">
            Deterministic content summaries for every tracked file and subdirectory in{" "}
            <code>cianfhoghlaim/leabharlann</code>—extracted offline via PyMuPDF, Office/GeoGebra
            XML, and notebook/code AST parsers with direct links to GitHub.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <a
            href="https://github.com/cianfhoghlaim/leabharlann/tree/main/gemini_deep_research"
            target="_blank"
            rel="noreferrer"
            className="rounded-lg bg-indigo-700 px-3 py-1.5 font-mono text-[11px] font-semibold text-white shadow-2xs transition hover:bg-indigo-800"
          >
            gemini_deep_research/ ↗
          </a>
          <a
            href="https://github.com/cianfhoghlaim/leabharlann/tree/main/ollscoil_na_gaillimhe"
            target="_blank"
            rel="noreferrer"
            className="rounded-lg bg-slate-900 px-3 py-1.5 font-mono text-[11px] font-semibold text-white shadow-2xs transition hover:bg-emerald-800"
          >
            ollscoil_na_gaillimhe/ ↗
          </a>
        </div>
      </div>

      {loading ? (
        <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-6 text-center text-xs text-slate-600">
          Loading Leabharlann catalog (<code>/edge-snapshots/leabharlann-catalog.v1.json</code>)…
        </div>
      ) : error || !catalog ? (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          Unable to load Leabharlann catalog snapshot: {error ?? "Unknown error"}
        </div>
      ) : (
        <>
          {/* Root Corpus Summary Cards / Tabs */}
          <div className="grid grid-cols-1 gap-2.5 md:grid-cols-3">
            <button
              type="button"
              onClick={() => handleRootChange("all")}
              className={
                "rounded-xl border p-3 text-left transition " +
                (rootFilter === "all"
                  ? "border-slate-900 bg-slate-900 text-white shadow-xs"
                  : "border-slate-200 bg-white text-slate-900 hover:border-indigo-300")
              }
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold">All Indexed Files &amp; Folders</span>
                <span
                  className={
                    "rounded-full px-2 py-0.5 font-mono text-[10px] font-semibold " +
                    (rootFilter === "all"
                      ? "bg-white/15 text-white"
                      : "bg-slate-100 text-slate-700")
                  }
                >
                  {catalog.totals.files.toLocaleString()} files
                </span>
              </div>
              <p
                className={
                  "mt-1 text-[11px] leading-snug " +
                  (rootFilter === "all" ? "text-slate-300" : "text-slate-600")
                }
              >
                Browse all {catalog.totals.subdirectories.toLocaleString()} subdirectories (
                {catalog.totals.totalSizeHuman}) across both corpora.
              </p>
            </button>

            {catalog.roots.map((r) => {
              const active = rootFilter === r.id;
              return (
                <div
                  key={r.id}
                  className={
                    "rounded-xl border p-3 text-left transition " +
                    (active
                      ? "border-indigo-700 bg-indigo-950 text-white shadow-xs"
                      : "border-slate-200 bg-white text-slate-900 hover:border-indigo-300")
                  }
                >
                  <div className="flex items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => handleRootChange(r.id)}
                      className="text-left font-mono text-xs font-bold hover:underline"
                    >
                      {r.label}
                    </button>
                    <a
                      href={r.githubUrl}
                      target="_blank"
                      rel="noreferrer"
                      className={
                        "rounded-md px-2 py-0.5 font-mono text-[10px] font-semibold underline-offset-2 hover:underline " +
                        (active
                          ? "bg-white/15 text-indigo-100"
                          : "bg-indigo-50 text-indigo-800")
                      }
                    >
                      {r.fileCount.toLocaleString()} files · GitHub ↗
                    </a>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleRootChange(r.id)}
                    className={
                      "mt-1 block w-full text-left text-[11px] leading-snug " +
                      (active ? "text-slate-200" : "text-slate-600")
                    }
                  >
                    {r.subdirCount} subdirs ({r.totalSizeHuman}) — {r.summary}
                  </button>
                </div>
              );
            })}
          </div>

          {/* Search, Subdirectory Selector, Format Filter & Expand Controls */}
          <div className="flex flex-col gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3">
            <div className="grid grid-cols-1 gap-2 md:grid-cols-12">
              <div className="md:col-span-5">
                <label htmlFor="leabharlann-search" className="sr-only">
                  Search files, titles, paths, and summaries
                </label>
                <input
                  id="leabharlann-search"
                  type="search"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search 2,127 file titles, summaries, module codes (e.g. cs402, ga114, copyright, hmgcc)…"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div className="md:col-span-4">
                <label htmlFor="leabharlann-subdir" className="sr-only">
                  Filter by subdirectory
                </label>
                <select
                  id="leabharlann-subdir"
                  value={subdirFilter}
                  onChange={(e) => setSubdirFilter(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-[11px] text-slate-800 focus:border-indigo-500 focus:outline-none"
                >
                  <option value="all">
                    All subdirectories ({availableSubdirs.length})
                  </option>
                  {availableSubdirs.map((d) => (
                    <option key={d.path} value={d.path}>
                      {d.path} ({d.totalFileCount} files)
                    </option>
                  ))}
                </select>
              </div>

              <div className="md:col-span-3">
                <label htmlFor="leabharlann-format" className="sr-only">
                  Filter by file format
                </label>
                <select
                  id="leabharlann-format"
                  value={formatFilter}
                  onChange={(e) => setFormatFilter(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none"
                >
                  <option value="all">All file formats</option>
                  <option value=".pdf">PDF documents (.pdf)</option>
                  <option value="office">Office &amp; Slides (.docx, .pptx, .ppt, .doc)</option>
                  <option value="code">Notebooks, Code &amp; Math (.ipynb, .java, .rmd, .ggb)</option>
                  <option value="media">Figures, Audio &amp; Video (.png, .jpg, .mp4)</option>
                </select>
              </div>
            </div>

            {/* Category Pills + Expand All Toggle */}
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => {
                    setCategoryFilter("all");
                    setSubdirFilter("all");
                  }}
                  className={
                    "rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition " +
                    (categoryFilter === "all"
                      ? "bg-slate-900 text-white"
                      : "border border-slate-200 bg-white text-slate-700 hover:border-indigo-300")
                  }
                >
                  All domains
                </button>
                {categories.map((cat) => (
                  <button
                    key={cat.key}
                    type="button"
                    onClick={() => {
                      setCategoryFilter(categoryFilter === cat.key ? "all" : cat.key);
                      setSubdirFilter("all");
                    }}
                    className={
                      "rounded-full px-2.5 py-0.5 font-mono text-[10px] font-semibold transition " +
                      (categoryFilter === cat.key
                        ? "bg-indigo-700 text-white"
                        : "border border-slate-200 bg-white text-slate-700 hover:border-indigo-300")
                    }
                  >
                    {cat.label}/ ({cat.count})
                  </button>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-2 text-[11px]">
                <label className="inline-flex cursor-pointer items-center gap-1.5 text-slate-600">
                  <input
                    type="checkbox"
                    checked={includeContainerDirs}
                    onChange={(e) => setIncludeContainerDirs(e.target.checked)}
                    className="rounded border-slate-300"
                  />
                  <span>Show parent summary folders</span>
                </label>
                <button
                  type="button"
                  onClick={() => {
                    const next = !expandAllGroups;
                    setExpandAllGroups(next);
                    if (!next) {
                      setOpenGroups({});
                    }
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 font-semibold text-slate-800 hover:border-indigo-400 hover:text-indigo-700"
                >
                  {expandAllGroups ? "Collapse All Subdirectories" : "Expand All Subdirectories"}
                </button>
                {(query || rootFilter !== "all" || categoryFilter !== "all" || subdirFilter !== "all" || formatFilter !== "all") && (
                  <button
                    type="button"
                    onClick={() => {
                      setQuery("");
                      setRootFilter("all");
                      setCategoryFilter("all");
                      setSubdirFilter("all");
                      setFormatFilter("all");
                    }}
                    className="rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1 font-semibold text-amber-900 hover:bg-amber-100"
                  >
                    Reset filters
                  </button>
                )}
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-600">
              <span>
                Showing <strong>{filteredFiles.length.toLocaleString()}</strong> matching files across{" "}
                <strong>{visibleSubdirectories.length.toLocaleString()}</strong> subdirectories
              </span>
              {visibleSubdirectories.length > displayedGroups.length ? (
                <button
                  type="button"
                  onClick={() => setShowAllGroups(true)}
                  className="font-semibold text-indigo-700 hover:underline"
                >
                  Show all {visibleSubdirectories.length.toLocaleString()} subdirectories (currently{" "}
                  {displayedGroups.length}) →
                </button>
              ) : null}
            </div>
          </div>

          {/* Subdirectory & File Summary Cards */}
          <div className="space-y-2.5">
            {displayedGroups.map((dir) => {
              const directFiles = filesByDir.get(dir.path) ?? [];
              const isSearching = deferredQuery.length > 0 || formatFilter !== "all";
              const isOpen =
                expandAllGroups ||
                isSearching ||
                subdirFilter === dir.path ||
                Boolean(openGroups[dir.path]);
              const showAllInThisDir = isSearching || Boolean(showAllFilesInGroup[dir.path]);
              const renderedFiles = showAllInThisDir
                ? directFiles
                : directFiles.slice(0, DEFAULT_FILES_PER_GROUP);

              return (
                <div
                  key={dir.path}
                  className="rounded-xl border border-slate-200 bg-white shadow-2xs overflow-hidden"
                >
                  {/* Subdirectory Summary Header */}
                  <div className="flex flex-col gap-2 bg-slate-50/80 px-3.5 py-2.5 sm:flex-row sm:items-start sm:justify-between">
                    <div className="space-y-1 min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {directFiles.length > 0 ? (
                          <button
                            type="button"
                            onClick={() => toggleGroup(dir.path)}
                            className="inline-flex items-center gap-1.5 text-left font-mono text-xs font-bold text-slate-900 hover:text-indigo-700 break-all"
                          >
                            <span className="inline-block w-3.5 text-indigo-700">
                              {isOpen ? "▾" : "▸"}
                            </span>
                            <span>{dir.path}/</span>
                          </button>
                        ) : (
                          <span className="inline-flex items-center gap-1.5 font-mono text-xs font-bold text-slate-800 break-all">
                            <span className="inline-block w-3.5 text-slate-400">▪</span>
                            <span>{dir.path}/</span>
                          </span>
                        )}
                        <span className="rounded-full bg-slate-200/80 px-2 py-0.5 font-mono text-[10px] font-semibold text-slate-700">
                          {dir.directFileCount > 0
                            ? `${directFiles.length} direct${dir.totalFileCount > dir.directFileCount ? ` · ${dir.totalFileCount} total` : ""}`
                            : `${dir.totalFileCount} in subfolders`}{" "}
                          · {dir.totalSizeHuman}
                        </span>
                        {dir.topFormats.slice(0, 3).map((fmt) => (
                          <span
                            key={fmt}
                            className="rounded-md border border-slate-200 bg-white px-1.5 py-0.5 font-mono text-[10px] text-slate-600"
                          >
                            {fmt}
                          </span>
                        ))}
                      </div>
                      <p className="text-[11px] leading-relaxed text-slate-600">{dir.summary}</p>
                    </div>

                    <div className="flex items-center gap-1.5 shrink-0">
                      {directFiles.length > 0 ? (
                        <button
                          type="button"
                          onClick={() => toggleGroup(dir.path)}
                          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:border-indigo-300 hover:text-indigo-700"
                        >
                          {isOpen ? "Hide files" : `View ${directFiles.length} files`}
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setSubdirFilter(dir.path)}
                          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:border-indigo-300 hover:text-indigo-700"
                        >
                          Drill into folder →
                        </button>
                      )}
                      <a
                        href={dir.githubUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="rounded-lg bg-slate-900 px-2.5 py-1 font-mono text-[10px] font-semibold text-white hover:bg-indigo-700"
                      >
                        GitHub Folder ↗
                      </a>
                    </div>
                  </div>

                  {/* Expanded File Summaries List */}
                  {isOpen && directFiles.length > 0 ? (
                    <div className="divide-y divide-slate-100 border-t border-slate-200">
                      {renderedFiles.map((file) => (
                        <div
                          key={file.path}
                          className="flex flex-col gap-1.5 px-4 py-2.5 hover:bg-indigo-50/20 sm:flex-row sm:items-start sm:justify-between"
                        >
                          <div className="space-y-0.5 min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <a
                                href={file.githubUrl}
                                target="_blank"
                                rel="noreferrer"
                                className="text-xs font-bold text-slate-900 hover:text-indigo-700 hover:underline break-words"
                              >
                                {file.title}
                              </a>
                              <span className="rounded bg-indigo-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-indigo-800">
                                {file.ext}
                              </span>
                              <span className="font-mono text-[10px] text-slate-500">
                                {file.sizeHuman}
                                {file.badge ? ` · ${file.badge}` : ""}
                              </span>
                            </div>
                            <div className="font-mono text-[10px] text-slate-500 break-all">
                              {file.name}
                            </div>
                            <p className="text-[11px] leading-relaxed text-slate-700">
                              {file.summary}
                            </p>
                          </div>

                          <div className="shrink-0 pt-0.5">
                            <a
                              href={file.githubUrl}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 font-mono text-[10px] font-semibold text-indigo-700 transition hover:border-indigo-300 hover:bg-indigo-50"
                            >
                              View on GitHub ↗
                            </a>
                          </div>
                        </div>
                      ))}

                      {directFiles.length > renderedFiles.length ? (
                        <div className="bg-slate-50/60 px-4 py-2 text-center">
                          <button
                            type="button"
                            onClick={() =>
                              setShowAllFilesInGroup((prev) => ({ ...prev, [dir.path]: true }))
                            }
                            className="text-xs font-semibold text-indigo-700 hover:underline"
                          >
                            Show all {directFiles.length} files in <code>{dir.path}/</code> (
                            {directFiles.length - renderedFiles.length} more) →
                          </button>
                        </div>
                      ) : null}
                    </div>
                  ) : null}
                </div>
              );
            })}
          </div>

          {visibleSubdirectories.length > displayedGroups.length ? (
            <div className="pt-1 text-center">
              <button
                type="button"
                onClick={() => setShowAllGroups(true)}
                className="rounded-lg border border-indigo-300 bg-indigo-50 px-4 py-2 text-xs font-bold text-indigo-900 transition hover:bg-indigo-100"
              >
                Show all {visibleSubdirectories.length.toLocaleString()} subdirectories (
                {(visibleSubdirectories.length - displayedGroups.length).toLocaleString()} more) →
              </button>
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}
