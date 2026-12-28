/**
 * Single interactive demo page (`/demo`).
 *
 * One page, eight sections, each captioned with the repository directories that
 * produce it. A sticky section nav drives URL-hash navigation (`/demo#infra`).
 */
import * as React from "react";

import {
  AtlasSection,
  CatalogSection,
  CianchosaintSection,
  EducationSection,
  InfraSection,
  NotebooksSection,
  PipelineSection,
  ResearchSection,
  useShowcaseSnapshot,
} from "../components/demo/sections";
import { SectionErrorBoundary } from "../components/demo/shared";
import { TanStackEcosystemSection } from "../components/demo/TanStackEcosystemSection";

export const DEMO_SECTIONS = [
  { id: "pipeline", label: "Pipeline" },
  { id: "infra", label: "Infrastructure" },
  { id: "education", label: "Education" },
  { id: "research", label: "Research" },
  { id: "catalog", label: "Catalog" },
  { id: "notebooks", label: "Notebooks" },
  { id: "atlas", label: "Atlas" },
  { id: "cianchosaint", label: "Political research" },
  { id: "tanstack", label: "TanStack & Pedagogy" },
] as const;

function currentHashId(): string {
  if (typeof window === "undefined") return DEMO_SECTIONS[0].id;
  const id = window.location.hash.replace(/^#/, "");
  return DEMO_SECTIONS.some((s) => s.id === id) ? id : DEMO_SECTIONS[0].id;
}

export function InteractiveDemoPage(): React.ReactElement {
  const state = useShowcaseSnapshot();
  const [active, setActive] = React.useState<string>(currentHashId);

  // Scroll to the hash section on load / hash change.
  React.useEffect(() => {
    const onHash = () => {
      const id = currentHashId();
      setActive(id);
      document.getElementById(id)?.scrollIntoView({ block: "start" });
    };
    if (window.location.hash) onHash();
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  // Highlight the section currently in view.
  React.useEffect(() => {
    if (typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        const first = visible[0];
        if (first) setActive(first.target.id);
      },
      { rootMargin: "-20% 0px -70% 0px" },
    );
    for (const s of DEMO_SECTIONS) {
      const el = document.getElementById(s.id);
      if (el) observer.observe(el);
    }
    return () => observer.disconnect();
  }, []);

  return (
    <div className="min-w-0 max-w-full space-y-10">
      <header className="space-y-3 border-b border-[var(--cf-border)] pb-5">
        <div className="flex flex-wrap items-center gap-2">
          <span className="cf-eyebrow">Live Snapshot · Read-Only</span>
          <span className="cf-chip font-mono text-[10px] tabular-nums">
            {DEMO_SECTIONS.length} sections
          </span>
        </div>
        <h1 className="cf-display text-3xl font-bold tracking-tight text-[var(--cf-text)]">
          Interactive demo
        </h1>
        <p className="max-w-3xl text-sm leading-relaxed text-[var(--cf-text-muted)]">
          Key parts of the platform and its data on a single page. This is a read-only snapshot built from the
          repository at deploy time{state.data?.generated_at ? ` (${state.data.generated_at.slice(0, 10)})` : ""}. Each
          section names the directories that produce it and links to them in the{" "}
          <a href="/repo" className="cf-link font-semibold hover:underline">repository explorer</a>.
        </p>
        <p className="max-w-3xl rounded-lg border border-[var(--cf-gold-border)] bg-[var(--cf-gold-bg)] px-3 py-2 text-xs text-[var(--cf-warn-text)]">
          <span className="font-semibold">Honest edge preview:</span>{" "}
          static snapshots and Pyodide WASM notebooks load directly from Cloudflare edge assets;
          live Hono control-plane mutations and Zone-B vaults remain strictly behind Pangolin VPN.
        </p>
      </header>

      <nav
        aria-label="Demo sections"
        className="sticky top-[88px] z-20 -mx-3 min-w-0 max-w-[100vw] overflow-x-auto border-b border-[var(--cf-border)] bg-[var(--cf-surface)]/95 px-3 py-2 backdrop-blur sm:top-[56px] sm:mx-0 sm:px-0"
      >
        <ul className="flex w-max flex-nowrap gap-1.5 px-1">
          {DEMO_SECTIONS.map((s) => (
            <li key={s.id}>
              <a
                href={`#${s.id}`}
                aria-current={active === s.id ? "true" : undefined}
                className={`block rounded-full px-3 py-1 text-xs font-semibold transition ${
                  active === s.id
                    ? "bg-[var(--cf-accent)] text-white"
                    : "text-[var(--cf-text-muted)] hover:bg-[var(--cf-surface-2)] hover:text-[var(--cf-text)]"
                }`}
              >
                {s.label}
              </a>
            </li>
          ))}
        </ul>
      </nav>

      <SectionErrorBoundary title="Pipeline section">
        <PipelineSection state={state} />
      </SectionErrorBoundary>
      <SectionErrorBoundary title="Infrastructure section">
        <InfraSection state={state} />
      </SectionErrorBoundary>
      <SectionErrorBoundary title="Education section">
        <EducationSection state={state} />
      </SectionErrorBoundary>
      <SectionErrorBoundary title="Research section">
        <ResearchSection state={state} />
      </SectionErrorBoundary>
      <SectionErrorBoundary title="Catalog section">
        <CatalogSection />
      </SectionErrorBoundary>
      <SectionErrorBoundary title="Notebooks section">
        <NotebooksSection />
      </SectionErrorBoundary>
      <SectionErrorBoundary title="Atlas section">
        <AtlasSection />
      </SectionErrorBoundary>
      <SectionErrorBoundary title="Elections & political research section">
        <CianchosaintSection />
      </SectionErrorBoundary>
      <SectionErrorBoundary title="TanStack ecosystem & recursive pedagogy section">
        <TanStackEcosystemSection />
      </SectionErrorBoundary>
    </div>
  );
}

export default InteractiveDemoPage;
