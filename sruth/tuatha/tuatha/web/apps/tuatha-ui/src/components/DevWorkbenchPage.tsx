/**
 * <DevWorkbenchPage> — Single-screen 4-pane Developer Workbench (`/dev/workbench`).
 *
 * Mirrors the 4-pane Tuatha engine inspection surface:
 * 1. Dual 2.5D PixiJS / 3D Babylon.js + Sol ANAM Swarm Viewport
 * 2. SpacetimeDB `tuath-game` Reducer & ANAM Companion State Simulator
 * 3. Syllabus Formative Chamber & Apparatus SVG Inspector
 * 4. 5-Rung Evidence Ladder, Unsloth (:8888 / :8890) Pipeline & Safeguarding Audit
 */

import { useMemo, useRef, useState } from "react";
import { ALL_SUBJECT_SLUGS, type SubjectSlug } from "@tuatha/realm-canvas";
import { resolveAnamFormationState, type AnamFormation } from "@tuatha/realm-3d";
import { TuathaSpacetimeService, type ConnectionStatus } from "@tuatha/stdb-client";
import {
  FORMATIVE_CHAMBERS,
  JURISDICTION_LANGUAGE_OPTIONS,
  svgMarkupToDataUrl,
  type JurisdictionPresetId,
} from "../lib/formative_chambers";
import { Realm3DMount } from "./Realm3DMount";
import { RealmCanvasMount } from "./RealmCanvasMount";

const ALL_FORMATIONS: readonly AnamFormation[] = [
  "AmbientCloak",
  "ScoutWisp",
  "ProtectiveBarrier",
  "KineticSwarm",
  "OghamGlyphProjection",
] as const;

export function DevWorkbenchPage() {
  const [subject, setSubject] = useState<SubjectSlug>("chemistry");
  const [rendererMode, setRendererMode] = useState<"2.5d" | "3d">("3d");
  const [presetId, setPresetId] = useState<JurisdictionPresetId>("ie-ga");
  const [anamBalance, setAnamBalance] = useState<number>(420);
  const [streak, setStreak] = useState<number>(3);
  const [formationOverride, setFormationOverride] = useState<AnamFormation | undefined>(
    undefined,
  );
  const stdbRef = useRef<TuathaSpacetimeService | null>(null);
  const [stdbStatus, setStdbStatus] = useState<ConnectionStatus>("offline_fallback");

  const challenge = FORMATIVE_CHAMBERS[subject];
  const jurisdictionOpt =
    JURISDICTION_LANGUAGE_OPTIONS.find((o) => o.id === presetId) ??
    JURISDICTION_LANGUAGE_OPTIONS[0];

  const companionState = useMemo(
    () =>
      resolveAnamFormationState(
        anamBalance,
        streak,
        jurisdictionOpt.celticBonus,
        formationOverride,
      ),
    [anamBalance, streak, jurisdictionOpt.celticBonus, formationOverride],
  );

  const diagramUrl = useMemo(
    () => svgMarkupToDataUrl(challenge.svgMarkup),
    [challenge.svgMarkup],
  );

  const connectLiveSpacetime = () => {
    const svc = stdbRef.current ?? new TuathaSpacetimeService();
    stdbRef.current = svc;
    svc.onStatusChange((s) => setStdbStatus(s));
    svc.connect({
      uri: "ws://127.0.0.1:3000",
      globalDbName: "tuath-global",
      realmDbName: `tuath-realm-${subject}`,
    });
  };

  const simulateAwardReducer = () => {
    const base = 100;
    const award = jurisdictionOpt.celticBonus ? Math.floor((base * 3) / 2) : base;
    if (stdbRef.current && stdbStatus === "connected") {
      stdbRef.current.awardAnamSpirit(
        "student-workbench",
        BigInt(base),
        jurisdictionOpt.languageCode,
        challenge.evidence.sha256,
        subject,
        challenge.loCode,
      );
    }
    setAnamBalance((b) => b + award);
    setStreak((s) => (jurisdictionOpt.celticBonus ? s + 1 : 0));
  };

  return (
    <main
      data-testid="dev-workbench-page"
      className="mx-auto max-w-7xl space-y-4 p-4 text-slate-100"
    >
      <header className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900 p-4">
        <div>
          <h1 className="text-xl font-bold text-teal-300">
            Túatha Engine Workbench — 4-Pane Developer Surface
          </h1>
          <p className="text-xs text-slate-400">
            2.5D PixiJS · 3D Babylon.js + Sol ANAM Swarm · SpacetimeDB tuath-game · 5-Rung Evidence Ladder
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select
            aria-label="Workbench Subject"
            data-testid="workbench-subject-select"
            value={subject}
            onChange={(e) => setSubject(e.target.value as SubjectSlug)}
            className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5"
          >
            {ALL_SUBJECT_SLUGS.map((slug) => (
              <option key={slug} value={slug}>
                {slug}
              </option>
            ))}
          </select>

          <button
            type="button"
            data-testid="workbench-connect-stdb"
            onClick={connectLiveSpacetime}
            className="rounded border border-indigo-500/50 bg-indigo-500/20 px-3 py-1.5 font-mono text-indigo-200"
          >
            SpacetimeDB 2.x: {stdbStatus}
          </button>

          <button
            type="button"
            data-testid="workbench-toggle-renderer"
            onClick={() => setRendererMode((m) => (m === "3d" ? "2.5d" : "3d"))}
            className="rounded border border-teal-500/50 bg-teal-500/20 px-3 py-1.5 font-mono text-teal-200"
          >
            Renderer: {rendererMode.toUpperCase()}
          </button>
        </div>
      </header>

      <div className="grid gap-4 lg:grid-cols-2" data-testid="workbench-four-panes">
        {/* Pane 1: Dual Renderer Viewport */}
        <section
          data-testid="workbench-pane-viewport"
          className="rounded-xl border border-slate-800 bg-slate-900/80 p-4"
        >
          <h2 className="mb-2 font-mono text-xs uppercase text-teal-400">
            Pane 1 · Dual 2.5D / 3D Chamber Viewport
          </h2>
          {rendererMode === "3d" ? (
            <Realm3DMount
              subject={subject}
              anamSpiritBalance={anamBalance}
              nativeVernacularStreak={streak}
              celticBonusActive={jurisdictionOpt.celticBonus}
              diagramUrl={diagramUrl}
              diagramCaption={challenge.diagramCaption}
              formationOverride={formationOverride}
              height={280}
            />
          ) : (
            <RealmCanvasMount subject={subject} height={280} />
          )}
        </section>

        {/* Pane 2: SpacetimeDB & Sol ANAM Companion Reducer Inspector */}
        <section
          data-testid="workbench-pane-spacetimedb"
          className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/80 p-4 text-xs"
        >
          <h2 className="font-mono text-xs uppercase text-amber-400">
            Pane 2 · SpacetimeDB `tuath-game` &amp; Sol ANAM Companion State
          </h2>
          <div className="grid grid-cols-2 gap-2 font-mono">
            <div className="rounded border border-slate-800 bg-slate-950 p-2.5">
              <div className="text-slate-400">anam_spirit_balance</div>
              <div className="text-base font-bold text-teal-300">{anamBalance}</div>
            </div>
            <div className="rounded border border-slate-800 bg-slate-950 p-2.5">
              <div className="text-slate-400">formation (Lv.{companionState.companionLevel})</div>
              <div className="text-sm font-bold text-amber-300">{companionState.formation}</div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Workbench Jurisdiction"
              value={presetId}
              onChange={(e) => setPresetId(e.target.value as JurisdictionPresetId)}
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5"
            >
              {JURISDICTION_LANGUAGE_OPTIONS.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label} ({opt.multiplierLabel})
                </option>
              ))}
            </select>

            <select
              aria-label="Formation Override"
              value={formationOverride ?? ""}
              onChange={(e) =>
                setFormationOverride(
                  e.target.value ? (e.target.value as AnamFormation) : undefined,
                )
              }
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5"
            >
              <option value="">Auto Tier Formation</option>
              {ALL_FORMATIONS.map((f) => (
                <option key={f} value={f}>
                  {f}
                </option>
              ))}
            </select>

            <button
              type="button"
              data-testid="workbench-award-anam-btn"
              onClick={simulateAwardReducer}
              className="rounded bg-teal-500 px-3 py-1.5 font-semibold text-slate-950 hover:bg-teal-400"
            >
              Call award_anam_spirit(100)
            </button>
          </div>
        </section>

        {/* Pane 3: Syllabus Apparatus / Infographic SVG & Rubric Inspector */}
        <section
          data-testid="workbench-pane-syllabus"
          className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/80 p-4 text-xs"
        >
          <h2 className="font-mono text-xs uppercase text-sky-400">
            Pane 3 · Syllabus Chamber ({challenge.loCode}) &amp; Apparatus SVG
          </h2>
          <p className="font-semibold text-slate-200">{challenge.titleEn}</p>
          <div
            className="overflow-hidden rounded border border-slate-800 bg-slate-950 p-2"
            dangerouslySetInnerHTML={{ __html: challenge.svgMarkup }}
          />
          <p className="font-mono text-slate-400">
            Rubric keywords: {challenge.rubricKeywords.join(" · ")}
          </p>
        </section>

        {/* Pane 4: 5-Rung Evidence Ladder, Local Endpoints & School Safeguarding */}
        <section
          data-testid="workbench-pane-provenance"
          className="space-y-2 rounded-xl border border-slate-800 bg-slate-900/80 p-4 text-xs"
        >
          <h2 className="font-mono text-xs uppercase text-emerald-400">
            Pane 4 · 5-Rung Evidence Ladder, Gemma-4/FIBO Endpoints &amp; Safeguarding
          </h2>
          <ul className="space-y-1.5 font-mono text-[11px] text-slate-300">
            <li>1. PDF: {challenge.evidence.officialPdfUrl}</li>
            <li className="break-all">2. G7 SHA-256: {challenge.evidence.sha256}</li>
            <li>
              3. Page {challenge.evidence.page} · BBox [
              {challenge.evidence.bbox.join(", ")}]
            </li>
            <li>
              4. VLM: {challenge.evidence.vlmModel} (http://localhost:8888/v1) · Image:
              http://localhost:8890/v1 · RAGAS {(challenge.evidence.ragasFaithfulness * 100).toFixed(0)}%
            </li>
            <li>5. Safeguarding: {jurisdictionOpt.statutorySafeguardingFramework}</li>
          </ul>
        </section>
      </div>
    </main>
  );
}
