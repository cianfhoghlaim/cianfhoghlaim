/**
 * LineageStrip — collapsible "How this page is built" panel.
 *
 * Renders the Repo -> Data -> Infra -> Web (-> Model) -> Demo chain for a route
 * from `ROUTE_LINEAGE` (src/lib/route-lineage.ts). Every node that has a `path`
 * links to GitHub, so the demo teaches how it was built (demo -> repo ->
 * pipeline -> demo).
 */
import * as React from "react";

import {
  getRouteLineage,
  type LineageLayer,
  type LineageNode,
} from "../../lib/route-lineage";

const DEFAULT_GITHUB_BASE = "https://github.com/cianfhoghlaim/cianfhoghlaim/blob/main/";

const LAYER_ORDER: ReadonlyArray<LineageLayer> = ["repo", "data", "infra", "web", "model"];

const LAYER_LABEL: Record<LineageLayer, string> = {
  repo: "Repo",
  data: "Data",
  infra: "Infra",
  web: "Web",
  model: "Model",
};

export interface LineageStripProps {
  routeId: string;
  /** Start expanded (default: collapsed so page content leads). */
  defaultOpen?: boolean;
}

function nodeHref(base: string, path: string): string {
  if (/^https?:\/\//.test(path)) return path;
  const cleaned = path.replace(/^\/+/, "");
  return `${base.endsWith("/") ? base : `${base}/`}${cleaned}`;
}

function NodeItem({ node, base }: { node: LineageNode; base: string }): React.ReactElement {
  return (
    <li className="rounded-lg border p-2.5 text-xs" style={{ borderColor: "var(--cf-border)", background: "var(--cf-surface)" }}>
      <div className="font-semibold" style={{ color: "var(--cf-text)" }}>
        {node.label}
      </div>
      <p className="cf-muted mt-0.5 leading-snug">{node.note}</p>
      {node.path ? (
        <a
          href={nodeHref(base, node.path)}
          target="_blank"
          rel="noreferrer"
          className="cf-link mt-1 inline-block break-all font-mono text-[11px]"
        >
          {node.path} ↗
        </a>
      ) : null}
    </li>
  );
}

export function LineageStrip({ routeId, defaultOpen = false }: LineageStripProps): React.ReactElement | null {
  const lineage = getRouteLineage(routeId);
  const panelId = React.useId();
  const [open, setOpen] = React.useState(defaultOpen);

  if (!lineage) return null;

  const base = lineage.githubBase ?? DEFAULT_GITHUB_BASE;
  const grouped = LAYER_ORDER.map((layer) => ({
    layer,
    nodes: lineage.nodes.filter((n) => n.layer === layer),
  })).filter((g) => g.nodes.length > 0);

  return (
    <section
      aria-label={`How ${lineage.title} is built`}
      className="cf-card my-4 !p-0"
      data-lineage-route={routeId}
    >
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((v) => !v)}
        className="flex w-full flex-wrap items-center justify-between gap-2 rounded-[inherit] px-4 py-2.5 text-left"
      >
        <span className="flex flex-wrap items-center gap-2">
          <span className="cf-eyebrow">How this page is built</span>
          <span className="flex flex-wrap items-center gap-1" aria-hidden="true">
            {grouped.map((g, i) => (
              <React.Fragment key={g.layer}>
                {i > 0 ? <span className="cf-muted text-xs">→</span> : null}
                <span className={`cf-layer-${g.layer}`}>{LAYER_LABEL[g.layer]}</span>
              </React.Fragment>
            ))}
            <span className="cf-muted text-xs">→</span>
            <span className="cf-chip">Demo</span>
          </span>
        </span>
        <span className="cf-muted text-xs font-semibold">{open ? "Hide ▲" : "Show ▼"}</span>
      </button>

      {open ? (
        <div id={panelId} className="space-y-3 border-t px-4 py-3" style={{ borderColor: "var(--cf-border)" }}>
          <p className="text-sm leading-snug" style={{ color: "var(--cf-text)" }}>
            {lineage.summary}
          </p>
          <ol className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
            {grouped.map((g) => (
              <li key={g.layer} className="space-y-1.5">
                <span className={`cf-layer-${g.layer}`}>{LAYER_LABEL[g.layer]}</span>
                <ul className="space-y-1.5">
                  {g.nodes.map((n) => (
                    <NodeItem key={`${n.layer}:${n.label}`} node={n} base={base} />
                  ))}
                </ul>
              </li>
            ))}
            <li className="space-y-1.5">
              <span className="cf-chip">Demo</span>
              <p className="cf-muted text-xs leading-snug">
                What you are looking at: <strong style={{ color: "var(--cf-text)" }}>{lineage.title}</strong>, rendered
                from the repo paths on the left.
              </p>
            </li>
          </ol>
          <a
            href={nodeHref(base, lineage.learnMore)}
            target="_blank"
            rel="noreferrer"
            className="cf-link text-xs font-semibold"
          >
            Learn more ↗
          </a>
        </div>
      ) : null}
    </section>
  );
}

export default LineageStrip;
