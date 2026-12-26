import * as React from "react";

import { MarkdownView } from "./markdown";
import { githubBlobUrl, normalizePath } from "./model";
import { useReadme } from "./useRepoData";

export interface ReadmeViewerProps {
  readmeUrl?: string;
  dirPath: string;
  knownDirs: ReadonlySet<string>;
  title?: string;
}

export function ReadmeViewer({
  readmeUrl,
  dirPath,
  knownDirs,
  title,
}: ReadmeViewerProps): React.ReactElement {
  const normDir = normalizePath(dirPath);
  const readmeQ = useReadme(readmeUrl);
  const sourcePath = normDir ? `${normDir}/README.md` : "README.md";

  if (!readmeUrl) {
    return (
      <section className="cf-card min-w-0 max-w-full space-y-2 p-5">
        <div className="cf-eyebrow">README</div>
        <p className="text-sm cf-muted">
          No README is included in the public snapshot for{" "}
          <code className="font-mono">{normDir || "/"}/</code>. Explore child directories or view
          the full tree on GitHub.
        </p>
      </section>
    );
  }

  return (
    <section className="cf-card min-w-0 max-w-full overflow-hidden p-5 sm:p-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-[var(--cf-border)] pb-3">
        <div>
          <div className="cf-eyebrow">{title ?? "Embedded README"}</div>
          <div className="font-mono text-xs cf-muted">{sourcePath}</div>
        </div>
        <a
          href={githubBlobUrl(sourcePath)}
          target="_blank"
          rel="noopener noreferrer"
          className="cf-btn cf-btn-quiet text-xs"
        >
          View on GitHub ↗
        </a>
      </div>

      {readmeQ.isPending ? (
        <div className="space-y-2 py-4 text-sm cf-muted" role="status">
          Loading <code>{sourcePath}</code>…
        </div>
      ) : readmeQ.isError ? (
        <div
          className="rounded-lg border p-4 text-xs"
          style={{
            borderColor: "var(--cf-warn-border)",
            background: "var(--cf-warn-bg)",
            color: "var(--cf-warn-text)",
          }}
          role="alert"
        >
          Could not load <code>{sourcePath}</code> ({readmeQ.error.message}).{" "}
          <a
            href={githubBlobUrl(sourcePath)}
            target="_blank"
            rel="noopener noreferrer"
            className="cf-link"
          >
            Read it on GitHub ↗
          </a>
        </div>
      ) : (
        <div className="max-w-[82ch]">
          <MarkdownView source={readmeQ.data} baseDir={normDir} knownDirs={knownDirs} />
        </div>
      )}
    </section>
  );
}
