/**
 * CodePreviewPanel — pipeline/module explanation & interactive inline code preview
 * for directory nodes inside `/repo?path=<dir>`.
 *
 * Reads sanitized static bundles emitted by `scripts/generate-repo-explorer-snapshot.mjs`
 * under `/repo-explorer/previews/<dir-slug>.json`. Uses semantic `var(--cf-*)` tokens
 * exclusively (zero light-only Tailwind classes).
 */
import * as React from "react";

import {
  type CodePreviewBundle,
  type CodePreviewFile,
  formatCount,
  formatSize,
  githubTreeUrl,
  normalizePath,
} from "./model";

export interface CodePreviewPanelProps {
  previewUrl?: string;
  dirPath: string;
}

type FetchState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "ready"; bundle: CodePreviewBundle }
  | { status: "unavailable" };

const SYMBOL_GROUPS: ReadonlyArray<{
  key: keyof NonNullable<CodePreviewBundle["symbols"]>;
  label: string;
  chipClass: string;
}> = [
  { key: "dlt_sources", label: "@dlt.source", chipClass: "cf-chip cf-chip-accent font-mono" },
  { key: "dlt_resources", label: "@dlt.resource", chipClass: "cf-chip font-mono" },
  { key: "assets", label: "@asset", chipClass: "cf-chip cf-chip-gold font-mono" },
  { key: "structured_models", label: "StructuredModel", chipClass: "cf-chip cf-layer-data font-mono" },
  { key: "structured_extractors", label: "@structured_extractor", chipClass: "cf-chip cf-layer-model font-mono" },
  { key: "schema_defs", label: "Schema", chipClass: "cf-chip cf-layer-data font-mono" },
  { key: "coco_flows", label: "CocoIndex", chipClass: "cf-chip cf-layer-model font-mono" },
];

export function CodePreviewPanel({
  previewUrl,
  dirPath,
}: CodePreviewPanelProps): React.ReactElement | null {
  const [state, setState] = React.useState<FetchState>({ status: "idle" });
  const [selectedRelPath, setSelectedRelPath] = React.useState<string>("");
  const [copied, setCopied] = React.useState(false);

  React.useEffect(() => {
    if (!previewUrl) {
      setState({ status: "idle" });
      setSelectedRelPath("");
      return;
    }
    const controller = new AbortController();
    setState({ status: "loading" });
    fetch(previewUrl, { signal: controller.signal })
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const ct = res.headers.get("content-type") ?? "";
        if (ct.includes("text/html")) throw new Error("SPA fallback");
        const text = await res.text();
        if (text.trimStart().startsWith("<")) throw new Error("HTML response");
        const parsed = JSON.parse(text) as unknown;
        if (
          typeof parsed !== "object" ||
          parsed === null ||
          !Array.isArray((parsed as CodePreviewBundle).files)
        ) {
          throw new Error("Invalid preview bundle");
        }
        return parsed as CodePreviewBundle;
      })
      .then((bundle) => {
        setState({ status: "ready", bundle });
        const preferred =
          bundle.files.find((f) => f.preview.trim().length > 0 && f.name !== "__init__.py") ??
          bundle.files.find((f) => f.preview.trim().length > 0) ??
          bundle.files[0];
        setSelectedRelPath(preferred?.relPath ?? "");
        setCopied(false);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setState({ status: "unavailable" });
      });
    return () => controller.abort();
  }, [previewUrl]);

  const handleCopy = React.useCallback(async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  }, []);

  if (!previewUrl || state.status === "idle") return null;

  if (state.status === "loading") {
    return (
      <section className="cf-card min-w-0 max-w-full p-5 text-xs cf-muted" role="status">
        Loading module explanation &amp; code previews for{" "}
        <code className="font-mono">/{normalizePath(dirPath)}</code>…
      </section>
    );
  }

  if (state.status === "unavailable") {
    return (
      <section className="cf-card min-w-0 max-w-full space-y-2 p-5 text-xs cf-muted">
        <div className="cf-eyebrow">Code Preview</div>
        <p>
          Preview bundle is not available in this build for{" "}
          <code className="font-mono">/{normalizePath(dirPath)}</code>.{" "}
          <a
            href={githubTreeUrl(dirPath)}
            target="_blank"
            rel="noopener noreferrer"
            className="cf-link"
          >
            Browse files on GitHub ↗
          </a>
        </p>
      </section>
    );
  }

  const { bundle } = state;
  const activeFile: CodePreviewFile | undefined =
    bundle.files.find((f) => f.relPath === selectedRelPath) ?? bundle.files[0];

  const symbolChips = SYMBOL_GROUPS.flatMap(({ key, label, chipClass }) =>
    (bundle.symbols?.[key] ?? []).map((sym) => ({
      id: `${key}:${sym}`,
      label,
      sym,
      chipClass,
    })),
  );

  const previewLines = activeFile ? activeFile.preview.replace(/\r\n?/g, "\n").split("\n") : [];

  return (
    <section
      aria-label={`Pipeline explanation and code preview for ${bundle.path}`}
      className="min-w-0 max-w-full space-y-4"
    >
      {/* Pipeline / Module Explanation Card */}
      <div className="cf-card min-w-0 max-w-full space-y-3 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="cf-eyebrow">Pipeline &amp; Module Explanation</div>
          <span className="font-mono text-[11px] cf-muted">
            {formatCount(bundle.fileCount)} code {bundle.fileCount === 1 ? "file" : "files"} ·
            showing {bundle.files.length}
          </span>
        </div>
        <p className="max-w-[82ch] text-sm leading-relaxed text-[var(--cf-text)]">
          {bundle.explanation}
        </p>
        {symbolChips.length > 0 ? (
          <div className="flex flex-wrap items-center gap-1.5 pt-1">
            {symbolChips.slice(0, 24).map((chip) => (
              <span key={chip.id} className={chip.chipClass} title={chip.label}>
                <span className="opacity-70">{chip.label}</span>{" "}
                <span className="font-semibold">{chip.sym}</span>
              </span>
            ))}
            {symbolChips.length > 24 ? (
              <span className="cf-chip cf-muted">+{symbolChips.length - 24} more</span>
            ) : null}
          </div>
        ) : null}
      </div>

      {/* Interactive 2-Pane Code Files Explorer + Inline Preview */}
      {bundle.files.length > 0 && activeFile ? (
        <div className="cf-card min-w-0 max-w-full overflow-hidden p-0">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--cf-border)] px-4 py-3">
            <div>
              <div className="cf-eyebrow">Inline Code Preview</div>
              <div className="text-xs cf-muted">
                First 75 lines per file · sanitized &amp; read-only
              </div>
            </div>
            <a
              href={githubTreeUrl(dirPath)}
              target="_blank"
              rel="noopener noreferrer"
              className="cf-btn cf-btn-quiet text-xs"
            >
              Browse directory on GitHub ↗
            </a>
          </div>

          <div className="grid min-w-0 grid-cols-1 lg:grid-cols-12">
            {/* Left: File List */}
            <div className="min-w-0 border-b border-[var(--cf-border)] lg:col-span-5 lg:border-b-0 lg:border-r">
              <ul
                role="listbox"
                aria-label="Files in directory"
                className="max-h-[34rem] divide-y divide-[var(--cf-border)] overflow-y-auto"
              >
                {bundle.files.map((file) => {
                  const isActive = file.relPath === activeFile.relPath;
                  return (
                    <li key={file.relPath} className="min-w-0">
                      <button
                        type="button"
                        role="option"
                        aria-selected={isActive}
                        onClick={() => {
                          setSelectedRelPath(file.relPath);
                          setCopied(false);
                        }}
                        className="flex w-full min-w-0 flex-col gap-1 px-4 py-3 text-left transition"
                        style={{
                          background: isActive ? "var(--cf-accent-soft)" : "transparent",
                          borderLeft: isActive
                            ? "3px solid var(--cf-accent)"
                            : "3px solid transparent",
                        }}
                      >
                        <div className="flex min-w-0 items-center justify-between gap-2">
                          <span className="truncate font-mono text-xs font-bold text-[var(--cf-text)]">
                            {file.name}
                          </span>
                          <span className="shrink-0 rounded border border-[var(--cf-border)] bg-[var(--cf-surface-2)] px-1.5 py-0.5 font-mono text-[10px] uppercase text-[var(--cf-text-muted)]">
                            {file.ext.replace(/^\./, "") || "txt"}
                          </span>
                        </div>
                        {file.summary ? (
                          <p className="line-clamp-1 text-[11px] cf-muted">{file.summary}</p>
                        ) : null}
                        <div className="font-mono text-[10px] cf-muted">
                          {formatCount(file.lines)} lines · {formatSize(file.sizeKb)}
                        </div>
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>

            {/* Right: Sea-Ink Code Preview */}
            <div
              className="flex min-w-0 flex-col lg:col-span-7"
              style={{
                background: "var(--cf-code-bg)",
                color: "var(--cf-code-text)",
              }}
            >
              <div
                className="flex flex-wrap items-start justify-between gap-2 border-b px-4 py-3"
                style={{ borderColor: "var(--cf-code-border)" }}
              >
                <div className="min-w-0 space-y-1">
                  <div className="break-all font-mono text-xs font-bold text-white">
                    {activeFile.relPath}
                  </div>
                  {activeFile.summary ? (
                    <p className="max-w-[65ch] text-[11px] leading-snug text-[#90a4ab]">
                      {activeFile.summary}
                    </p>
                  ) : null}
                </div>
                <div className="flex shrink-0 flex-wrap items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => void handleCopy(activeFile.preview)}
                    className="rounded-md border border-white/20 bg-white/5 px-2.5 py-1 text-[11px] font-semibold text-slate-200 transition hover:bg-white/15 hover:text-white"
                  >
                    {copied ? "Copied ✓" : "Copy snippet"}
                  </button>
                  <a
                    href={activeFile.githubUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="rounded-md border border-[#2dd4bf]/45 bg-[#0c5d56]/40 px-2.5 py-1 text-[11px] font-semibold text-[#99f6e4] transition hover:bg-[#0c5d56]/70"
                  >
                    Open full file on GitHub ↗
                  </a>
                </div>
              </div>

              <div className="max-h-[29rem] min-w-0 max-w-full overflow-auto">
                <pre className="m-0 min-w-0 p-4 font-mono text-[12px] leading-6">
                  <code>
                    {previewLines.map((line, i) => (
                      <div key={`${activeFile.relPath}:${i + 1}`} className="flex min-w-0">
                        <span
                          aria-hidden="true"
                          className="mr-4 inline-block w-7 shrink-0 select-none text-right text-[#64748b]"
                        >
                          {i + 1}
                        </span>
                        <span className="whitespace-pre text-[#e6edf0]">{line || " "}</span>
                      </div>
                    ))}
                  </code>
                </pre>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  );
}

export default CodePreviewPanel;
