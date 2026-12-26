/**
 * Shared Zone-A / Zone-B shell for the 7 Ciandlithe statutory persona routes.
 * Strictly analyst_review_required with zero automated court or tribunal submission.
 */
import { Link } from "@tanstack/react-router";
import * as React from "react";

const IS_PUBLIC_DEMO =
  (import.meta as unknown as { env?: Record<string, string | undefined> }).env
    ?.VITE_PUBLIC_DEMO_MODE === "true";

export interface PersonaShellProps {
  slug: string;
  title: string;
  subtitle: string;
  jurisdictions: string;
  zoneASummary: string;
  statutoryHooks: string[];
  checklist: string[];
  zoneBDescription: string;
}

const ALL_PERSONAS = [
  { slug: "self-rep", label: "Self-Rep" },
  { slug: "wrc", label: "WRC / OITFET" },
  { slug: "health-complain", label: "Health Complaints" },
  { slug: "piab", label: "PIAB / IRB" },
  { slug: "coroner", label: "Coroner" },
  { slug: "inquest", label: "Inquest" },
  { slug: "legal-aid", label: "Legal Aid" },
];

export function CiandlithePersonaShell({
  slug,
  title,
  subtitle,
  jurisdictions,
  zoneASummary,
  statutoryHooks,
  checklist,
  zoneBDescription,
}: PersonaShellProps): React.ReactElement {
  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
            sruth/ciandlithe · Persona Guide · {jurisdictions}
          </div>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">{title}</h2>
          <p className="mt-1 max-w-3xl text-sm text-slate-600">{subtitle}</p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <Link
            to={"/ciandlithe" as never}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 font-medium text-slate-700 hover:bg-slate-50"
          >
            ← BLIG v1 Hub
          </Link>
          {IS_PUBLIC_DEMO ? (
            <span className="rounded-md border border-slate-300 bg-slate-100 px-3 py-1.5 font-medium text-slate-500">
              Workbench (Local Vault Only)
            </span>
          ) : (
            <Link
              to={"/ciandlithe/workbench" as never}
              className="rounded-md bg-indigo-700 px-3 py-1.5 font-semibold text-white hover:bg-indigo-800"
            >
              Open /ciandlithe/workbench →
            </Link>
          )}
        </div>
      </header>

      <div className="flex flex-wrap gap-1.5 text-xs">
        {ALL_PERSONAS.map((p) => (
          <Link
            key={p.slug}
            to={`/ciandlithe/${p.slug}` as never}
            className={
              "rounded-md border px-2.5 py-1 font-medium transition " +
              (p.slug === slug
                ? "border-indigo-600 bg-indigo-600 text-white"
                : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50")
            }
          >
            {p.label}
          </Link>
        ))}
      </div>

      <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
        <strong>Governance Notice:</strong> Information preparation aid only (
        <code>analyst_review_required</code>). Not legal advice and performs zero automated court,
        tribunal, or agency submissions.
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-emerald-200 bg-white p-5 shadow-2xs space-y-3">
          <span className="rounded bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-800">
            ZONE A · PUBLIC STATUTORY CONTEXT
          </span>
          <p className="text-sm text-slate-700">{zoneASummary}</p>
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Key Statutory Anchors
            </h3>
            <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs text-slate-700">
              {statutoryHooks.map((hook) => (
                <li key={hook}>{hook}</li>
              ))}
            </ul>
          </div>
        </div>

        <div className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-5 space-y-3">
          <span className="rounded bg-indigo-900 px-2 py-0.5 text-[11px] font-semibold text-indigo-100">
            ZONE B · LOCAL AIR-GAPPED VAULT WORKSPACE
          </span>
          <p className="text-sm text-slate-700">{zoneBDescription}</p>
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Preparation Checklist
            </h3>
            <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs text-slate-700">
              {checklist.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
          {!IS_PUBLIC_DEMO ? (
            <Link
              to={"/ciandlithe/workbench" as never}
              className="inline-block rounded-md bg-indigo-700 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-800"
            >
              Launch 5-Workspace Studio →
            </Link>
          ) : null}
        </div>
      </div>
    </section>
  );
}
