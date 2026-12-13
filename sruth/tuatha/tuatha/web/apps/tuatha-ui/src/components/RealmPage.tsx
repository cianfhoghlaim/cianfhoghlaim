/**
 * <RealmPage> — Dual 2.5D PixiJS / 3D Babylon.js per-subject realm page
 * with Interactive Formative Chamber, Native Celtic Vernacular 1.5x ANAM Spirit
 * Multiplier, Sol-style ANAM Companion Swarm, and 5-Rung Vis History & School
 * Safeguarding Drawer.
 */

import { useCallback, useMemo, useState } from "react";
import { loadRealmDescriptor, type SubjectSlug } from "@tuatha/realm-canvas";
import { resolveAnamFormationState } from "@tuatha/realm-3d";
import type { Language } from "@tuatha/mastery-chart";
import {
  FORMATIVE_CHAMBERS,
  JURISDICTION_LANGUAGE_OPTIONS,
  evaluateChamberSubmissionLocally,
  svgMarkupToDataUrl,
  type JurisdictionPresetId,
} from "../lib/formative_chambers";
import { LanguageToggle } from "./LanguageToggle";
import { ProvenanceSafeguardingDrawer } from "./ProvenanceSafeguardingDrawer";
import { QuestList } from "./QuestList";
import { Realm3DMount } from "./Realm3DMount";
import { RealmCanvasMount } from "./RealmCanvasMount";

export type RendererMode = "2.5d" | "3d";

export interface RealmPageProps {
  readonly subject: SubjectSlug;
  readonly initialRendererMode?: RendererMode;
  readonly initialActiveQuestId?: string | null;
}

export function RealmPage({
  subject,
  initialRendererMode = "2.5d",
  initialActiveQuestId = null,
}: RealmPageProps) {
  const descriptor = loadRealmDescriptor(subject);
  const challenge = FORMATIVE_CHAMBERS[subject];

  const [language, setLanguage] = useState<Language>("en");
  const [rendererMode, setRendererMode] = useState<RendererMode>(initialRendererMode);
  const [activeQuestId, setActiveQuestId] = useState<string | null>(initialActiveQuestId);
  const [jurisdictionPresetId, setJurisdictionPresetId] =
    useState<JurisdictionPresetId>("ie-ga");
  const [studentResponse, setStudentResponse] = useState<string>("");
  const [anamSpiritBalance, setAnamSpiritBalance] = useState<number>(80);
  const [vernacularStreak, setVernacularStreak] = useState<number>(1);
  const [scoreFeedback, setScoreFeedback] = useState<string | null>(null);
  const [lastAwardedSpirit, setLastAwardedSpirit] = useState<number | null>(null);
  const [drawerOpen, setDrawerOpen] = useState<boolean>(false);

  const selectedOption = useMemo(
    () =>
      JURISDICTION_LANGUAGE_OPTIONS.find((opt) => opt.id === jurisdictionPresetId) ??
      JURISDICTION_LANGUAGE_OPTIONS[0],
    [jurisdictionPresetId],
  );

  const companionState = useMemo(
    () =>
      resolveAnamFormationState(
        anamSpiritBalance,
        vernacularStreak,
        selectedOption.celticBonus,
      ),
    [anamSpiritBalance, vernacularStreak, selectedOption.celticBonus],
  );

  const diagramDataUrl = useMemo(
    () => svgMarkupToDataUrl(challenge.svgMarkup),
    [challenge.svgMarkup],
  );

  const handleStart = useCallback((questId: string) => {
    setActiveQuestId(questId);
    setScoreFeedback(null);
  }, []);

  const handleSubmitChamber = useCallback(async () => {
    const local = evaluateChamberSubmissionLocally({
      challenge,
      responseText: studentResponse,
      option: selectedOption,
      currentBalance: anamSpiritBalance,
      currentStreak: vernacularStreak,
    });

    let awarded = local.anamSpiritAwarded;
    let feedback = local.feedback;
    let celticApplied = local.celticBonusApplied;

    try {
      const resp = await fetch("/api/score", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          item_id: `${challenge.loCode}:${activeQuestId ?? "chamber"}`,
          student_response: studentResponse,
          response_format: "text",
          time_taken_seconds: 45,
          hints_used: 0,
          subject,
          language: selectedOption.languageCode,
          jurisdiction: selectedOption.jurisdiction,
          provenance_sha256: challenge.evidence.sha256,
          rubric_keywords: [...challenge.rubricKeywords],
          expected_steps: challenge.expectedSteps,
          base_anam_spirit: 100,
        }),
      });
      if (resp.ok) {
        const payload = (await resp.json()) as {
          ok?: boolean;
          data?: {
            anam_spirit_awarded: number;
            celtic_bonus_applied: boolean;
            feedback_en: string;
            feedback_ga: string;
          };
        };
        if (payload.ok && payload.data) {
          awarded = payload.data.anam_spirit_awarded;
          celticApplied = payload.data.celtic_bonus_applied;
          feedback =
            language === "ga" ? payload.data.feedback_ga : payload.data.feedback_en;
        }
      }
    } catch {
      // Offline / unit-test mode: deterministic local rubric calculation already computed
    }

    setAnamSpiritBalance((prev) => prev + awarded);
    setVernacularStreak((prev) => (celticApplied && awarded > 0 ? prev + 1 : 0));
    setLastAwardedSpirit(awarded);
    setScoreFeedback(feedback);
  }, [
    activeQuestId,
    anamSpiritBalance,
    challenge,
    language,
    selectedOption,
    studentResponse,
    subject,
    vernacularStreak,
  ]);

  const title = language === "ga" ? descriptor.title.ga : descriptor.title.en;
  const tagline = language === "ga" ? descriptor.tagline.ga : descriptor.tagline.en;

  return (
    <main
      className="tuatha-realm-page mx-auto max-w-6xl space-y-6 p-6"
      data-subject={subject}
      data-language={language}
      data-renderer-mode={rendererMode}
    >
      <header className="tuatha-realm-header flex flex-wrap items-start justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/80 p-5">
        <div>
          <h1 data-testid="realm-title" className="text-2xl font-bold text-slate-50">
            {title}
          </h1>
          <p className="tuatha-realm-tagline mt-1 text-sm text-slate-300">{tagline}</p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <LanguageToggle value={language} onChange={setLanguage} />

          {/* Renderer Mode Switcher: 2.5D PixiJS (Mobile/Chromebook Default) <-> 3D Babylon.js + ANAM Sol Swarm */}
          <div
            role="group"
            aria-label="Renderer Mode Switcher"
            data-testid="renderer-mode-switcher"
            className="inline-flex rounded-lg border border-slate-700 bg-slate-950 p-1 text-xs"
          >
            <button
              type="button"
              data-testid="mode-25d-btn"
              aria-pressed={rendererMode === "2.5d"}
              onClick={() => setRendererMode("2.5d")}
              className={`rounded-md px-3 py-1.5 font-medium transition ${
                rendererMode === "2.5d"
                  ? "bg-teal-500/20 text-teal-300"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              2.5D PixiJS (Mobile / Chromebook Default)
            </button>
            <button
              type="button"
              data-testid="mode-3d-btn"
              aria-pressed={rendererMode === "3d"}
              onClick={() => setRendererMode("3d")}
              className={`rounded-md px-3 py-1.5 font-medium transition ${
                rendererMode === "3d"
                  ? "bg-amber-500/20 text-amber-300"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              3D Babylon.js + ANAM Sol Swarm
            </button>
          </div>
        </div>
      </header>

      {/* Live ANAM Spirit & Sol Companion Telemetry Strip */}
      <section
        aria-label="ANAM Spirit & Companion Status"
        data-testid="anam-companion-bar"
        className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-teal-500/30 bg-slate-900/70 px-4 py-3 text-xs"
      >
        <div className="flex flex-wrap items-center gap-4">
          <span data-testid="anam-spirit-balance" className="font-mono text-sm text-teal-300">
            ANAM Spirit: <strong>{anamSpiritBalance}</strong>
          </span>
          <span
            data-testid="anam-companion-formation"
            className="rounded-full border border-teal-500/40 bg-teal-950/60 px-3 py-0.5 font-mono text-teal-200"
          >
            Sol Companion: {companionState.formation} (Lv.{companionState.companionLevel})
          </span>
          <span data-testid="vernacular-streak" className="text-amber-300">
            Celtic Vernacular Streak: {vernacularStreak}
          </span>
        </div>

        <button
          type="button"
          data-testid="launch-chamber-experiment-btn"
          onClick={() => handleStart(`${subject}-mandatory-chamber`)}
          className="rounded-lg border border-teal-400/60 bg-teal-500/20 px-3 py-1.5 font-semibold text-teal-200 hover:bg-teal-500/30"
        >
          {activeQuestId
            ? "Active Formative Chamber"
            : "Launch Syllabus Chamber Experiment"}
        </button>
      </section>

      {rendererMode === "2.5d" ? (
        <RealmCanvasMount subject={subject} />
      ) : (
        <Realm3DMount
          subject={subject}
          anamSpiritBalance={anamSpiritBalance}
          nativeVernacularStreak={vernacularStreak}
          celticBonusActive={selectedOption.celticBonus}
          diagramUrl={diagramDataUrl}
          diagramCaption={challenge.diagramCaption}
        />
      )}

      <section
        className="tuatha-realm-quests rounded-xl border border-slate-800 bg-slate-900/60 p-5"
        aria-label={language === "ga" ? "Taiscéalacha" : "Quests"}
      >
        <h2 className="text-lg font-semibold text-slate-100">
          {language === "ga" ? "Taiscéalacha" : "Quests"}
        </h2>
        <QuestList subject={subject} language={language} onStart={handleStart} />
        {activeQuestId === null ? null : (
          <p
            className="tuatha-realm-active-quest mt-3 font-mono text-xs text-teal-300"
            data-active-quest-id={activeQuestId}
          >
            {language === "ga" ? "Tasc gníomhach" : "Active quest"}: {activeQuestId}
          </p>
        )}
      </section>

      {/* Interactive Formative Chamber Panel when a quest or mandatory experiment is active */}
      {activeQuestId === null ? null : (
        <section
          aria-label="Interactive Formative Chamber"
          data-testid="formative-chamber-panel"
          className="rounded-xl border border-teal-500/40 bg-slate-900/90 p-6 shadow-xl"
        >
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <span className="rounded bg-teal-500/20 px-2 py-0.5 font-mono text-xs text-teal-300">
                {challenge.loCode}
              </span>
              <h3 className="mt-2 text-xl font-bold text-slate-50">
                {language === "ga" ? challenge.titleGa : challenge.titleEn}
              </h3>
            </div>

            <button
              type="button"
              data-testid="vis-history-safeguarding-btn"
              onClick={() => setDrawerOpen((prev) => !prev)}
              className="rounded-lg border border-amber-400/60 bg-amber-500/15 px-3.5 py-2 text-xs font-semibold text-amber-200 hover:bg-amber-500/25"
            >
              Vis History &amp; School Safeguarding
            </button>
          </div>

          {/* Jurisdiction & Native Celtic Language Selector */}
          <div className="mt-4 flex flex-wrap items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/80 p-3">
            <label
              htmlFor="jurisdiction-vernacular-select"
              className="text-xs font-medium text-slate-300"
            >
              Jurisdiction &amp; Native Celtic Language:
            </label>
            <select
              id="jurisdiction-vernacular-select"
              data-testid="jurisdiction-language-selector"
              value={jurisdictionPresetId}
              onChange={(e) =>
                setJurisdictionPresetId(e.target.value as JurisdictionPresetId)
              }
              className="rounded-md border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-100"
            >
              {JURISDICTION_LANGUAGE_OPTIONS.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label} ({opt.multiplierLabel})
                </option>
              ))}
            </select>

            <span
              data-testid="anam-bonus-badge"
              className={`rounded-full px-3 py-1 font-mono text-xs font-semibold ${
                selectedOption.celticBonus
                  ? "border border-amber-400/50 bg-amber-500/20 text-amber-300"
                  : "border border-slate-700 bg-slate-800 text-slate-300"
              }`}
            >
              {selectedOption.multiplierLabel}
            </span>
          </div>

          {/* Question + Inline SVG Apparatus / Infographic Diagram */}
          <div className="mt-5 grid gap-5 md:grid-cols-2">
            <div className="space-y-3">
              <p
                data-testid="chamber-question-prompt"
                className="text-sm leading-relaxed text-slate-200"
              >
                {language === "ga" ? challenge.promptGa : challenge.promptEn}
              </p>
              <textarea
                aria-label="Formative Chamber Student Response"
                data-testid="chamber-response-input"
                rows={5}
                value={studentResponse}
                onChange={(e) => setStudentResponse(e.target.value)}
                placeholder={challenge.sampleVernacularHint}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 p-3 text-sm text-slate-100 placeholder:text-slate-500"
              />
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  data-testid="submit-chamber-response-btn"
                  onClick={() => void handleSubmitChamber()}
                  className="rounded-lg bg-teal-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-teal-400"
                >
                  Evaluate Rubric &amp; Claim ANAM Spirit
                </button>
                {lastAwardedSpirit !== null ? (
                  <span
                    data-testid="last-awarded-anam"
                    className="font-mono text-xs text-amber-300"
                  >
                    +{lastAwardedSpirit} ANAM Spirit
                  </span>
                ) : null}
              </div>
              {scoreFeedback ? (
                <p
                  role="status"
                  data-testid="chamber-score-feedback"
                  className="rounded-lg border border-teal-500/30 bg-slate-950/90 p-3 text-xs text-teal-200"
                >
                  {scoreFeedback}
                </p>
              ) : null}
            </div>

            <figure
              data-testid="chamber-svg-diagram"
              className="flex flex-col justify-between rounded-lg border border-slate-800 bg-slate-950 p-3"
            >
              <div
                className="w-full overflow-hidden rounded"
                dangerouslySetInnerHTML={{ __html: challenge.svgMarkup }}
              />
              <figcaption className="mt-2 text-center font-mono text-xs text-slate-400">
                {challenge.diagramCaption}
              </figcaption>
            </figure>
          </div>

          <ProvenanceSafeguardingDrawer
            open={drawerOpen}
            onClose={() => setDrawerOpen(false)}
            challenge={challenge}
            jurisdictionOption={selectedOption}
          />
        </section>
      )}
    </main>
  );
}
