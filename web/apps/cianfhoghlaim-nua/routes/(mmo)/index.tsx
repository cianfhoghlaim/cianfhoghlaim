// routes/(mmo)/index.tsx — MMO audience landing page:
// Tuatha Realm portal & cross-subject mastery radar bridge.

import { Chart, MilestoneBadge, StatusCard } from "@cianfhoghlaim/a2ui";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

export const Route = createFileRoute("/mmo/")({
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

function MmoLandingPage(): React.ReactElement {
  const tuathaBaseUrl =
    import.meta.env?.VITE_TUATHA_UI_URL ?? "http://localhost:3080";

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            MMO — Túatha Formative Assessment Realms & Mastery Bridge
          </h2>
          <p className="mt-2 max-w-3xl text-slate-600">
            Portal to the 8 Túatha 2.5D PixiJS subject realms, cross-subject
            mastery radar, and Base L2 Merkle-anchored SkillTreeBadge
            credentials.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <a
            href={`${tuathaBaseUrl}/student/demo-scholar/mastery`}
            className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
          >
            Open Full Mastery Dashboard (:3080)
          </a>
          <a
            href={`${tuathaBaseUrl}/anchor/2026-09-01`}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Verify Daily Merkle Anchor
          </a>
        </div>
      </header>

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
          <StatusCard
            componentId="merkle-anchor-status"
            title="Base L2 CredAnchor Verified"
            message="Daily SHA-256 pseudonymized badge Merkle root anchored with zero student PII exposure."
            status="success"
          />
        </div>
      </div>
    </section>
  );
}

export default MmoLandingPage;
