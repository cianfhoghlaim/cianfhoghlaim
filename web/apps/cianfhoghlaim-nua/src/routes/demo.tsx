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

export const DEMO_SECTIONS = [
  { id: "pipeline", label: "Pipeline" },
  { id: "infra", label: "Infrastructure" },
  { id: "education", label: "Education" },
  { id: "research", label: "Research" },
  { id: "catalog", label: "Catalog" },
  { id: "notebooks", label: "Notebooks" },
  { id: "atlas", label: "Atlas" },
  { id: "cianchosaint", label: "Political research" },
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
    <div className="min-w-0 max-w-full space-y-8">
      <header className="space-y-2">
        <h1 className="text-2xl font-bold text-slate-900">Interactive demo</h1>
        <p className="max-w-3xl text-sm text-slate-600">
          Key parts of the platform and its data on a single page. This is a read-only snapshot built from the
          repository at deploy time{state.data?.generated_at ? ` (${state.data.generated_at.slice(0, 10)})` : ""}. Each
          section names the directories that produce it and links to them in the{" "}
          <a href="/repo" className="font-semibold text-indigo-700 hover:underline">repository explorer</a>.
        </p>
        <p className="max-w-3xl rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900">
          Rough preview: this interface is a working sketch shared to explain the project, not a final design.
        </p>
      </header>

      <nav
        aria-label="Demo sections"
        className="sticky top-0 z-20 max-w-full min-w-0 overflow-x-auto border-b border-slate-200 bg-white/90 py-2 backdrop-blur"
      >
        <ul className="flex w-max flex-nowrap gap-1.5 px-1">
          {DEMO_SECTIONS.map((s) => (
            <li key={s.id}>
              <a
                href={`#${s.id}`}
                aria-current={active === s.id ? "true" : undefined}
                className={`block rounded-full px-3 py-1 text-xs font-semibold ${
                  active === s.id ? "bg-slate-900 text-white" : "text-slate-700 hover:bg-slate-100"
                }`}
              >
                {s.label}
              </a>
            </li>
          ))}
        </ul>
      </nav>

      <PipelineSection state={state} />
      <InfraSection state={state} />
      <EducationSection state={state} />
      <ResearchSection state={state} />
      <CatalogSection />
      <NotebooksSection />
      <AtlasSection />
      <CianchosaintSection />
    </div>
  );
}

export default InteractiveDemoPage;
