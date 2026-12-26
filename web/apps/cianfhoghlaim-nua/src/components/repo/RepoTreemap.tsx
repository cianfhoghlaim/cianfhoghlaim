/**
 * Pure-SVG proportional treemap for directory children (zero extra deps).
 * Uses a cohesive 8-stop Atlantic-to-Gold palette matching the editorial design system.
 */
import { useNavigate } from "@tanstack/react-router";
import * as React from "react";

import {
  dirChildren,
  formatCount,
  formatSize,
  normalizePath,
  type RepoNode,
} from "./model";

/** Cohesive 8-stop Atlantic slate-teal -> sea-blue -> muted sage -> burnished gold palette. */
const ATLANTIC_TO_GOLD: ReadonlyArray<{ fill: string; text: string; sub: string }> = [
  { fill: "#0c5d56", text: "#f4fbfa", sub: "#b8e2dc" }, // deep Atlantic teal
  { fill: "#145369", text: "#f2f8fb", sub: "#b8d6e2" }, // sea-fjord blue
  { fill: "#1d455e", text: "#f2f6fa", sub: "#b8cde0" }, // slate-ink blue
  { fill: "#285f5d", text: "#f3faf9", sub: "#bfe0dc" }, // sea-moss teal
  { fill: "#3c5a52", text: "#f4f8f6", sub: "#c7dad3" }, // peat-sage
  { fill: "#5a6345", text: "#f7f8f3", sub: "#d4dbc3" }, // coastal lichen
  { fill: "#7d6428", text: "#fcfaf2", sub: "#e7d8b0" }, // antique brass
  { fill: "#9a6b16", text: "#fffaf0", sub: "#f2dfaf" }, // burnished manuscript gold
];

function paletteFor(name: string): { fill: string; text: string; sub: string } {
  let hash = 0;
  for (let i = 0; i < name.length; i += 1) {
    hash = (hash * 31 + name.charCodeAt(i)) >>> 0;
  }
  return ATLANTIC_TO_GOLD[hash % ATLANTIC_TO_GOLD.length] ?? ATLANTIC_TO_GOLD[0]!;
}

interface TreemapRect {
  node: RepoNode;
  x: number;
  y: number;
  w: number;
  h: number;
}

function layoutTreemap(
  items: RepoNode[],
  x: number,
  y: number,
  w: number,
  h: number,
): TreemapRect[] {
  if (items.length === 0 || w <= 0 || h <= 0) return [];
  if (items.length === 1) {
    const only = items[0];
    return only ? [{ node: only, x, y, w, h }] : [];
  }
  const weight = (n: RepoNode): number => Math.max(1, n.fileCount);
  const total = items.reduce((acc, n) => acc + weight(n), 0);
  let acc = 0;
  let split = 1;
  for (let i = 0; i < items.length - 1; i += 1) {
    acc += weight(items[i] as RepoNode);
    split = i + 1;
    if (acc >= total / 2) break;
  }
  const first = items.slice(0, split);
  const second = items.slice(split);
  const ratio = acc / total;
  if (w >= h) {
    const w1 = w * ratio;
    return [
      ...layoutTreemap(first, x, y, w1, h),
      ...layoutTreemap(second, x + w1, y, w - w1, h),
    ];
  }
  const h1 = h * ratio;
  return [
    ...layoutTreemap(first, x, y, w, h1),
    ...layoutTreemap(second, x, y + h1, w, h - h1),
  ];
}

export function RepoTreemap({ node }: { node: RepoNode }): React.ReactElement {
  const navigate = useNavigate();
  const [hovered, setHovered] = React.useState<RepoNode | null>(null);
  const children = React.useMemo(
    () =>
      [...dirChildren(node)].sort((a, b) => Math.max(1, b.fileCount) - Math.max(1, a.fileCount)),
    [node],
  );

  const width = 800;
  const height = 280;
  const rects = React.useMemo(
    () => layoutTreemap(children, 0, 0, width, height),
    [children],
  );

  if (children.length === 0) {
    return (
      <div className="rounded-lg border border-dashed border-[var(--cf-border)] p-4 text-xs cf-muted">
        No child directories recorded below <code>/{normalizePath(node.path)}</code> at this snapshot depth.
      </div>
    );
  }

  return (
    <div className="space-y-2.5">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Proportional treemap of subdirectories inside ${node.name}`}
        className="w-full rounded-xl border border-[var(--cf-border)] bg-[#0b1117]"
      >
        {rects.map(({ node: item, x, y, w, h }) => {
          const pad = 2;
          const rw = Math.max(0, w - pad * 2);
          const rh = Math.max(0, h - pad * 2);
          const swatch = paletteFor(item.name);
          const isHover = hovered?.path === item.path;
          const showLabel = rw >= 68 && rh >= 28;
          const showMeta = rw >= 96 && rh >= 46;
          const targetPath = normalizePath(item.path);
          return (
            <g
              key={item.path}
              role="link"
              tabIndex={0}
              aria-label={`${item.name}: ${item.fileCount} files, ${formatSize(item.sizeKb)}`}
              className="cursor-pointer outline-none"
              onMouseEnter={() => setHovered(item)}
              onMouseLeave={() => setHovered(null)}
              onClick={() => {
                void navigate({
                  to: "/repo" as never,
                  search: (targetPath ? { path: targetPath } : {}) as never,
                });
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  void navigate({
                    to: "/repo" as never,
                    search: (targetPath ? { path: targetPath } : {}) as never,
                  });
                }
              }}
            >
              <rect
                x={x + pad}
                y={y + pad}
                width={rw}
                height={rh}
                rx={6}
                fill={swatch.fill}
                fillOpacity={isHover ? 1 : 0.9}
                stroke={isHover ? "#f2cf66" : "#0b1117"}
                strokeWidth={isHover ? 2 : 1.25}
              />
              {showLabel ? (
                <text
                  x={x + pad + 9}
                  y={y + pad + 19}
                  fill={swatch.text}
                  fontSize={12}
                  fontWeight={700}
                  fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                >
                  {item.name.slice(0, Math.max(4, Math.floor((rw - 16) / 7.5)))}
                </text>
              ) : null}
              {showMeta ? (
                <text
                  x={x + pad + 9}
                  y={y + pad + 35}
                  fill={swatch.sub}
                  fontSize={10}
                  fontFamily="ui-sans-serif, system-ui, sans-serif"
                >
                  {formatCount(item.fileCount)} files · {formatSize(item.sizeKb)}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs cf-muted">
        {hovered ? (
          <span>
            <strong className="font-mono text-[var(--cf-text)]">{hovered.name}/</strong> —{" "}
            {formatCount(hovered.fileCount)} files · {formatSize(hovered.sizeKb)}
            {hovered.description ? ` · ${hovered.description}` : ""}
          </span>
        ) : (
          <span>Sized by file count. Click any block to open its directory and README.</span>
        )}
      </div>
    </div>
  );
}
