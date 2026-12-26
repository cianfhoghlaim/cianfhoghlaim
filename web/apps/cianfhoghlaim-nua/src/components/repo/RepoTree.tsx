import { Link } from "@tanstack/react-router";
import * as React from "react";

import { dirChildren, formatCount, normalizePath, type RepoNode } from "./model";

export interface RepoTreeProps {
  root: RepoNode;
  activePath: string;
}

function ancestorSet(path: string): Set<string> {
  const out = new Set<string>([""]);
  const segs = normalizePath(path).split("/").filter(Boolean);
  for (let i = 0; i < segs.length; i += 1) {
    out.add(segs.slice(0, i + 1).join("/"));
  }
  return out;
}

function TreeBranch({
  node,
  activePath,
  expanded,
  onToggle,
  depth,
}: {
  node: RepoNode;
  activePath: string;
  expanded: ReadonlySet<string>;
  onToggle: (path: string) => void;
  depth: number;
}): React.ReactElement {
  const path = normalizePath(node.path);
  const children = dirChildren(node);
  const isActive = path === activePath;
  const isOpen = expanded.has(path);

  return (
    <li className="select-none">
      <div
        className={`flex items-center gap-1 rounded-md px-1.5 py-1 text-xs transition ${
          isActive
            ? "bg-[var(--cf-data-bg)] font-semibold text-[var(--cf-accent-strong)]"
            : "text-[var(--cf-text)] hover:bg-[var(--cf-surface-2)]"
        }`}
        style={{ paddingLeft: `${Math.min(depth, 5) * 12 + 6}px` }}
      >
        {children.length > 0 ? (
          <button
            type="button"
            onClick={() => onToggle(path)}
            aria-expanded={isOpen}
            aria-label={`${isOpen ? "Collapse" : "Expand"} ${node.name}`}
            className="flex h-4 w-4 shrink-0 items-center justify-center rounded text-[var(--cf-text-muted)] hover:bg-[var(--cf-border)]"
          >
            {isOpen ? "▾" : "▸"}
          </button>
        ) : (
          <span className="inline-block h-4 w-4 shrink-0 text-center text-[var(--cf-text-muted)]">
            ·
          </span>
        )}
        <Link
          to={"/repo" as never}
          search={(path === "" ? {} : { path }) as never}
          className="flex min-w-0 flex-1 items-center justify-between gap-2 truncate"
        >
          <span className="truncate font-mono">
            {node.readme ? "📘 " : ""}
            {path === "" ? `${node.name}/` : node.name}
          </span>
          <span className="shrink-0 text-[10px] text-[var(--cf-text-muted)]">
            {formatCount(node.fileCount)}
          </span>
        </Link>
      </div>
      {children.length > 0 && isOpen ? (
        <ul className="space-y-0.5">
          {children.map((child) => (
            <TreeBranch
              key={child.path}
              node={child}
              activePath={activePath}
              expanded={expanded}
              onToggle={onToggle}
              depth={depth + 1}
            />
          ))}
        </ul>
      ) : null}
    </li>
  );
}

export function RepoTree({ root, activePath }: RepoTreeProps): React.ReactElement {
  const normActive = normalizePath(activePath);
  const [expanded, setExpanded] = React.useState<Set<string>>(() => ancestorSet(normActive));

  React.useEffect(() => {
    setExpanded((prev) => {
      const next = new Set(prev);
      for (const a of ancestorSet(normActive)) next.add(a);
      return next;
    });
  }, [normActive]);

  const toggle = React.useCallback((path: string) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(path)) next.delete(path);
      else next.add(path);
      return next;
    });
  }, []);

  return (
    <nav aria-label="Repository directory tree" className="overflow-y-auto pr-1">
      <ul className="space-y-0.5">
        <TreeBranch
          node={root}
          activePath={normActive}
          expanded={expanded}
          onToggle={toggle}
          depth={0}
        />
      </ul>
    </nav>
  );
}
