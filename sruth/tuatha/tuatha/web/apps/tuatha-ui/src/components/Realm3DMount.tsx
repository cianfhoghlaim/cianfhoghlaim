/**
 * <Realm3DMount> — Babylon.js 3D chamber + Sol-inspired ANAM companion swarm
 * + 3D syllabus apparatus/infographic pedestal mount.
 *
 * Wraps `@tuatha/realm-3d` (`TuathaBabylonScene`) and degrades gracefully
 * in headless/non-WebGL DOM test runners (`happy-dom`) while still exposing
 * live `AnamFormationState` telemetry attributes for inspection and testing.
 */

import { useEffect, useMemo, useRef, useState } from "react";
import {
  TuathaBabylonScene,
  resolveAnamFormationState,
  type AnamFormation,
} from "@tuatha/realm-3d";
import type { SubjectSlug } from "@tuatha/realm-canvas";

export interface Realm3DMountProps {
  readonly subject: SubjectSlug;
  readonly anamSpiritBalance: number;
  readonly nativeVernacularStreak: number;
  readonly celticBonusActive: boolean;
  readonly diagramUrl: string;
  readonly diagramCaption: string;
  readonly formationOverride?: AnamFormation;
  readonly height?: number;
}

export function Realm3DMount({
  subject,
  anamSpiritBalance,
  nativeVernacularStreak,
  celticBonusActive,
  diagramUrl,
  diagramCaption,
  formationOverride,
  height = 420,
}: Realm3DMountProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const sceneRef = useRef<TuathaBabylonScene | null>(null);
  const [webglStatus, setWebglStatus] = useState<"booting" | "ready" | "fallback">("booting");

  const formationState = useMemo(
    () =>
      resolveAnamFormationState(
        anamSpiritBalance,
        nativeVernacularStreak,
        celticBonusActive,
        formationOverride,
      ),
    [anamSpiritBalance, nativeVernacularStreak, celticBonusActive, formationOverride],
  );

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    try {
      const scene = new TuathaBabylonScene({
        canvas,
        realmId: `${subject}_3d_chamber`,
        antialias: true,
      });
      scene.mountSyllabusDiagramPedestal(diagramUrl, diagramCaption);
      scene.spawnSolCompanionSwarm({
        anamSpiritBalance,
        nativeVernacularStreak,
        celticBonusActive,
        formationOverride,
      });
      scene.start();
      sceneRef.current = scene;
      setWebglStatus("ready");
    } catch {
      // Headless DOM (e.g. happy-dom / Chromebook software fallback without WebGL)
      setWebglStatus("fallback");
    }

    return () => {
      sceneRef.current?.dispose();
      sceneRef.current = null;
    };
  }, [subject]);

  useEffect(() => {
    const scene = sceneRef.current;
    if (!scene) return;
    try {
      scene.spawnSolCompanionSwarm({
        anamSpiritBalance,
        nativeVernacularStreak,
        celticBonusActive,
        formationOverride,
      });
      scene.mountSyllabusDiagramPedestal(diagramUrl, diagramCaption);
    } catch {
      // Safe no-op if engine context was lost
    }
  }, [
    anamSpiritBalance,
    nativeVernacularStreak,
    celticBonusActive,
    formationOverride,
    diagramUrl,
    diagramCaption,
  ]);

  return (
    <div
      className="tuatha-realm-3d relative overflow-hidden rounded-xl border border-teal-500/40 bg-slate-950"
      data-subject={subject}
      data-testid="realm-3d-mount"
      data-formation={formationState.formation}
      data-emit-rate={formationState.emitRate}
      data-companion-level={formationState.companionLevel}
    >
      <canvas
        ref={canvasRef}
        style={{ width: "100%", height }}
        data-testid="realm-3d-canvas"
      />
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 bg-slate-900/90 px-4 py-2 text-xs text-slate-200">
        <span>
          <strong>3D Babylon.js Chamber</strong> · Pedestal: {diagramCaption}
        </span>
        <span data-testid="sol-swarm-telemetry" className="font-mono text-teal-300">
          ANAM Sol Swarm: {formationState.formation} (Lv.{formationState.companionLevel} ·{" "}
          {formationState.emitRate} pts/s · {formationState.colorHex})
          {webglStatus === "fallback" ? " · [Headless Telemetry Preview]" : ""}
        </span>
      </div>
    </div>
  );
}
