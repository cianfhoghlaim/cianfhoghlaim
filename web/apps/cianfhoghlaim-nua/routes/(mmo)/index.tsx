// routes/(mmo)/index.tsx — Live Túatha Workbench & Formative Assessment Realms:
// Connects to `/api/sruth/tuatha/overview` (Rust API, SpacetimeDB, Media Studio)
// and includes an interactive FIBO syllabus-to-diagram test trigger.

import { Chart, MilestoneBadge, StatusCard } from "@cianfhoghlaim/a2ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { useWorkbenchState } from "../../src/copilot/CopilotKitProvider";
import { getApiBaseUrl } from "../../src/copilot/agui-bridge";

export const Route = createFileRoute("/mmo/" as never)({
  component: MmoLandingPage,
});

interface RealmDescriptor {
  slug: string;
  realmName: string;
  realmNameGa: string;
  subject: string;
  activeQuests: number;
  masteryScore: number;
}

interface TuathaOverview {
  tuatha_api_url: string;
  tuatha_api_up: boolean;
  spacetimedb_url: string;
  spacetimedb_up: boolean;
  media_studio_url: string;
  media_studio_up: boolean;
  zones?: unknown;
  languages?: unknown;
  clans?: unknown;
}

const TUATHA_REALMS: readonly RealmDescriptor[] = [
  {
    slug: "mathematics",
    realmName: "Tír na hUimhreacha",
    realmNameGa: "Matamaitic",
    subject: "Mathematics",
    activeQuests: 14,
    masteryScore: 86,
  },
  {
    slug: "applied_mathematics",
    realmName: "Dún na Meicnice",
    realmNameGa: "Matamaitic Fheidhmeach",
    subject: "Applied Mathematics",
    activeQuests: 10,
    masteryScore: 78,
  },
  {
    slug: "chemistry",
    realmName: "Ceardlann na nDúl",
    realmNameGa: "Ceimic",
    subject: "Chemistry",
    activeQuests: 12,
    masteryScore: 82,
  },
  {
    slug: "computer_science",
    realmName: "Líonra na nAlgartam",
    realmNameGa: "Ríomheolaíocht",
    subject: "Computer Science",
    activeQuests: 15,
    masteryScore: 91,
  },
  {
    slug: "gaeilge",
    realmName: "Oileán na Filíochta",
    realmNameGa: "Gaeilge",
    subject: "Gaeilge",
    activeQuests: 11,
    masteryScore: 88,
  },
  {
    slug: "english",
    realmName: "Halla na Litríochta",
    realmNameGa: "Béarla",
    subject: "English",
    activeQuests: 9,
    masteryScore: 80,
  },
  {
    slug: "geography",
    realmName: "Cladach na Tíreolaíochta",
    realmNameGa: "Tíreolaíocht",
    subject: "Geography",
    activeQuests: 11,
    masteryScore: 75,
  },
  {
    slug: "history",
    realmName: "Cartlann na nAnnála",
    realmNameGa: "Stair",
    subject: "History",
    activeQuests: 10,
    masteryScore: 84,
  },
];

async function fetchTuathaOverview(): Promise<TuathaOverview> {
  const res = await fetch(`${getApiBaseUrl()}/api/sruth/tuatha/overview`, {
    credentials: "include",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as TuathaOverview;
}

function MmoLandingPage(): React.ReactElement {
  const { updateState, setDockOpen } = useWorkbenchState();
  const [diagramSubject, setDiagramSubject] = React.useState("chemistry");
  const [diagramPrompt, setDiagramPrompt] = React.useState(
    "Titration apparatus with bilingual EN/GA labels",
  );

  const overviewQuery = useQuery({
    queryKey: ["sruth", "tuatha", "overview"],
    queryFn: fetchTuathaOverview,
  });

  const diagramMutation = useMutation({
    mutationFn: async () => {
      const res = await fetch(
        `${getApiBaseUrl()}/api/media/documents/render-diagram`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            subject: diagramSubject,
            prompt: diagramPrompt,
            bilingual: true,
          }),
        },
      );
      return res.json();
    },
  });

  const tuathaBaseUrl =
    import.meta.env?.VITE_TUATHA_UI_URL ?? "http://localhost:3080";
  const ov = overviewQuery.data;

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold tracking-wider text-indigo-700 uppercase">
            sruth/tuatha · Formative Assessment MMO &amp; FIBO Syllabus Studio
          </div>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">
            Túatha — Realms, SpacetimeDB &amp; Bilingual Diagram Pipeline
          </h2>
          <p className="mt-1.5 max-w-3xl text-sm text-slate-600">
            Live service telemetry for the Túatha Rust API, SpacetimeDB{" "}
            <code>tuath-game</code> engine, and Meaisínfhoghlaim Media Studio{" "}
            <code>:8890</code> syllabus-to-diagram renderer.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => {
              updateState({ activeAgent: "tuatha_guide" });
              setDockOpen(true);
            }}
            className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
          >
            Ask Túatha Guide
          </button>
          <a
            href={tuathaBaseUrl}
            target="_blank"
            rel="noreferrer"
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Open Túatha Client ↗
          </a>
        </div>
      </header>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatusCard
          componentId="tuatha-rust-api"
          title={ov?.tuatha_api_up ? "Túatha Rust API Online" : "Túatha Rust API Offline"}
          message={ov?.tuatha_api_url ?? "http://127.0.0.1:8088"}
          status={ov?.tuatha_api_up ? "success" : "info"}
        />
        <StatusCard
          componentId="tuatha-spacetimedb"
          title={
            ov?.spacetimedb_up ? "SpacetimeDB Connected" : "SpacetimeDB Standby"
          }
          message={`${ov?.spacetimedb_url ?? "http://127.0.0.1:3000"} · DB: tuath-game`}
          status={ov?.spacetimedb_up ? "success" : "info"}
        />
        <StatusCard
          componentId="tuatha-media-studio"
          title={
            ov?.media_studio_up
              ? "Media Studio (:8890) Online"
              : "Media Studio (:8890) Offline"
          }
          message="Bilingual EN/GA syllabus apparatus & FIBO infographic renderer"
          status={ov?.media_studio_up ? "success" : "info"}
        />
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-sm font-bold text-slate-900">
          FIBO Syllabus-to-Diagram Renderer (via Media Studio :8890)
        </h3>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            diagramMutation.mutate();
          }}
          className="mt-3 flex flex-wrap gap-2"
        >
          <select
            value={diagramSubject}
            onChange={(e) => setDiagramSubject(e.target.value)}
            className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
          >
            {TUATHA_REALMS.map((r) => (
              <option key={r.slug} value={r.slug}>
                {r.subject} ({r.realmNameGa})
              </option>
            ))}
          </select>
          <input
            type="text"
            value={diagramPrompt}
            onChange={(e) => setDiagramPrompt(e.target.value)}
            className="min-w-[260px] flex-1 rounded-md border border-slate-300 px-3 py-1.5 text-xs"
          />
          <button
            type="submit"
            disabled={diagramMutation.isPending}
            className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
          >
            {diagramMutation.isPending ? "Rendering…" : "Render Diagram"}
          </button>
        </form>
        {diagramMutation.data ? (
          <pre className="mt-3 max-h-48 overflow-auto rounded-lg bg-slate-900 p-3 font-mono text-[11px] text-slate-100">
            {JSON.stringify(diagramMutation.data, null, 2)}
          </pre>
        ) : null}
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {TUATHA_REALMS.map((realm) => (
              <article
                key={realm.slug}
                className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-base font-semibold text-slate-900">
                        {realm.subject}
                      </h3>
                      <p className="text-xs italic text-slate-500">
                        {realm.realmName} · {realm.realmNameGa}
                      </p>
                    </div>
                    <MilestoneBadge
                      label={`${realm.masteryScore}% mastery`}
                      achieved={realm.masteryScore >= 80}
                    />
                  </div>
                  <p className="mt-2 text-xs text-slate-600">
                    {realm.activeQuests} active BAML formative quests
                  </p>
                </div>
                <a
                  href={`${tuathaBaseUrl}/realm/${realm.slug}`}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-3 inline-block text-xs font-medium text-indigo-600 hover:underline"
                >
                  Enter {realm.realmName} →
                </a>
              </article>
            ))}
          </div>
        </div>

        <div className="space-y-4">
          <Chart
            componentId="tuatha-mastery-radar"
            title="Cross-Subject Mastery Profile"
            type="bar"
            data={TUATHA_REALMS.map((r) => ({
              label: r.subject,
              value: r.masteryScore,
              color: "bg-indigo-500",
            }))}
            xLabel="Mastery Score (0–100)"
            yLabel="Subject Realm"
          />
        </div>
      </div>
    </section>
  );
}

export default MmoLandingPage;
