/**
 * realm_3d_chamber_and_hono.test.tsx — Integration & unit tests for:
 * - @tuatha/realm-3d Sol companion swarm formations & emission scaling
 * - <RealmPage> 2.5D PixiJS <-> 3D Babylon.js switcher, Formative Chamber,
 *   1.5x Celtic vernacular ANAM Spirit bonus, and 5-rung Vis History & Safeguarding drawer
 * - <DevWorkbenchPage> 4-pane single-screen developer workbench
 * - hono-api/routes.ts rubric scoring, G7 provenance_sha256 gate, and 1.5x ANAM reward
 */

import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";

// Stub convex/react useQuery so RealmPage -> QuestList renders cleanly offline in happy-dom
vi.mock("convex/react", () => ({
  useQuery: () => [
    {
      _id: "chem-titration-01",
      titleEn: "Mandatory Titration Chamber",
      titleGa: "Seomra Toirtmheasctha Éigeantach",
    },
  ],
}));

import { resolveAnamFormationState, hexToRgbaTuple } from "@tuatha/realm-3d";
import { RealmPage } from "../src/components/RealmPage";
import { DevWorkbenchPage } from "../src/components/DevWorkbenchPage";
import {
  evaluateRubricResponse,
  isNativeCelticVernacular,
  routes,
} from "../../../hono-api/routes";

describe("@tuatha/realm-3d · Sol ANAM companion formation solver", () => {
  it("progresses across all 5 Sol formations as ANAM Spirit & streak grow", () => {
    expect(resolveAnamFormationState(50, 0, false).formation).toBe("AmbientCloak");
    expect(resolveAnamFormationState(160, 1, true).formation).toBe("ScoutWisp");
    expect(resolveAnamFormationState(400, 2, true).formation).toBe("ProtectiveBarrier");
    expect(resolveAnamFormationState(800, 3, true).formation).toBe("KineticSwarm");
    expect(resolveAnamFormationState(1300, 5, true).formation).toBe("OghamGlyphProjection");
  });

  it("applies 1.5x Celtic vernacular emission boost and parses hex colors", () => {
    const standard = resolveAnamFormationState(200, 0, false);
    const boosted = resolveAnamFormationState(200, 0, true);
    expect(boosted.emitRate).toBe(Math.round(standard.emitRate * 1.5));

    const rgba = hexToRgbaTuple("#2DD4BF", 0.95);
    expect(rgba[0]).toBeCloseTo(45 / 255, 2);
    expect(rgba[1]).toBeCloseTo(212 / 255, 2);
    expect(rgba[2]).toBeCloseTo(191 / 255, 2);
    expect(rgba[3]).toBe(0.95);
  });
});

describe("tuatha-ui · RealmPage 2.5D/3D switcher, Formative Chamber & 5-rung Safeguarding Drawer", () => {
  it("switches between 2.5D PixiJS default and 3D Babylon.js + ANAM Sol Swarm", () => {
    render(<RealmPage subject="chemistry" />);
    expect(screen.getByTestId("realm-canvas-mount")).toBeDefined();

    fireEvent.click(screen.getByTestId("mode-3d-btn"));
    const mount3d = screen.getByTestId("realm-3d-mount");
    expect(mount3d.getAttribute("data-subject")).toBe("chemistry");
    expect(mount3d.getAttribute("data-formation")).toBe("AmbientCloak");
  });

  it("renders formative chamber SVG, awards 1.5x Celtic ANAM bonus, and opens 5-rung Safeguarding Drawer", async () => {
    render(
      <RealmPage
        subject="chemistry"
        initialActiveQuestId="chem-titration-01"
      />,
    );

    expect(screen.getByTestId("formative-chamber-panel")).toBeDefined();
    expect(screen.getByTestId("anam-bonus-badge").textContent).toContain("1.5× ANAM Spirit Bonus");
    expect(screen.getByTestId("chamber-svg-diagram").innerHTML).toContain("<svg");

    const input = screen.getByTestId("chamber-response-input");
    fireEvent.change(input, {
      target: {
        value:
          "Step 1: Rinse pipette and transfer Na2CO3 to conical flask;\nStep 2: Read burette meniscus at eye level;\nStep 3: Titrate with methyl orange indicator until end-point.",
      },
    });

    fireEvent.click(screen.getByTestId("submit-chamber-response-btn"));

    const feedback = await screen.findByTestId("chamber-score-feedback");
    expect(feedback.textContent).toContain("ANAM Spirit");
    // Initial 80 + 150 (100 * 1.0 grade * 1.5x Gaeilge bonus) = 230 -> ScoutWisp!
    expect(screen.getByTestId("anam-spirit-balance").textContent).toContain("230");
    expect(screen.getByTestId("anam-companion-formation").textContent).toContain("ScoutWisp");

    // Open Vis History & School Safeguarding Drawer and verify all 5 rungs
    fireEvent.click(screen.getByTestId("vis-history-safeguarding-btn"));
    expect(screen.getByTestId("provenance-safeguarding-drawer")).toBeDefined();
    expect(screen.getByTestId("evidence-rung-1").textContent).toContain("Official PDF URL");
    expect(screen.getByTestId("evidence-rung-2").textContent).toContain("SHA-256");
    expect(screen.getByTestId("evidence-rung-3").textContent).toContain("Page 34");
    expect(screen.getByTestId("evidence-rung-4").textContent).toContain("unsloth/gemma-4-E4B-it-GGUF");
    expect(screen.getByTestId("evidence-rung-5").textContent).toContain("Children First Act 2015");
  });
});

describe("tuatha-ui · DevWorkbenchPage 4-pane developer view", () => {
  it("renders all 4 workbench panes and simulates award_anam_spirit(100)", () => {
    render(<DevWorkbenchPage />);
    expect(screen.getByTestId("workbench-pane-viewport")).toBeDefined();
    expect(screen.getByTestId("workbench-pane-spacetimedb")).toBeDefined();
    expect(screen.getByTestId("workbench-pane-syllabus")).toBeDefined();
    expect(screen.getByTestId("workbench-pane-provenance")).toBeDefined();

    // 420 + 150 (1.5x IE Gaeilge) = 570
    fireEvent.click(screen.getByTestId("workbench-award-anam-btn"));
    expect(screen.getByTestId("workbench-pane-spacetimedb").textContent).toContain("570");
  });
});

describe("hono-api · rubric evaluation & 1.5x Celtic vernacular ANAM Spirit calculation", () => {
  it("recognizes all 8 native Celtic / insular vernacular codes", () => {
    for (const code of ["ga", "gd", "cy", "gv", "kw", "br", "sco", "nrf"]) {
      expect(isNativeCelticVernacular(code)).toBe(true);
    }
    expect(isNativeCelticVernacular("en")).toBe(false);
  });

  it("scores rubric keywords & steps dynamically and applies 1.5x Celtic reward", () => {
    const strongCymraeg = evaluateRubricResponse({
      item_id: "chem-1",
      student_response:
        "1) Rinse pipette and fill conical flask;\n2) Check burette meniscus at eye level;\n3) Add methyl orange indicator during titration.",
      response_format: "text",
      time_taken_seconds: 60,
      hints_used: 0,
      subject: "chemistry",
      language: "cy",
      provenance_sha256: "9b74c9897bac770ffc029102a200c5de9b74c9897bac770ffc029102a200c5de",
    });

    const strongEnglish = evaluateRubricResponse({
      item_id: "chem-1",
      student_response:
        "1) Rinse pipette and fill conical flask;\n2) Check burette meniscus at eye level;\n3) Add methyl orange indicator during titration.",
      response_format: "text",
      time_taken_seconds: 60,
      hints_used: 0,
      subject: "chemistry",
      language: "en",
      provenance_sha256: "9b74c9897bac770ffc029102a200c5de9b74c9897bac770ffc029102a200c5de",
    });

    expect(strongCymraeg.grade).toBe(1);
    expect(strongCymraeg.celticBonusApplied).toBe(true);
    expect(strongCymraeg.vernacularMultiplier).toBe(1.5);
    expect(strongCymraeg.anamSpiritAwarded).toBe(150);
    expect(strongEnglish.anamSpiritAwarded).toBe(100);

    const weakResponse = evaluateRubricResponse({
      item_id: "chem-1",
      student_response: "I poured some liquid",
      response_format: "text",
      time_taken_seconds: 15,
      hints_used: 2,
      subject: "chemistry",
      language: "en",
      provenance_sha256: "9b74c9897bac770ffc029102a200c5de9b74c9897bac770ffc029102a200c5de",
    });
    expect(weakResponse.grade).toBeLessThan(0.35);
    expect(weakResponse.grade).not.toBe(0.85);
  });

  it("enforces Evidence Ladder G7 on POST /api/score and returns syllabus-grounded POST /api/agent/chat", async () => {
    const missingShaResp = await routes.request("/api/score", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        item_id: "chem-1",
        student_response: "pipette and burette titration",
        response_format: "text",
        time_taken_seconds: 30,
        hints_used: 0,
        subject: "chemistry",
        language: "ga",
        provenance_sha256: "   ",
      }),
    });
    expect(missingShaResp.status).toBe(422);

    const validResp = await routes.request("/api/score", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        item_id: "chem-1",
        student_response:
          "1) Rinse pipette and conical flask; 2) Read burette meniscus; 3) Methyl orange titration.",
        response_format: "text",
        time_taken_seconds: 40,
        hints_used: 0,
        subject: "chemistry",
        language: "ga",
        provenance_sha256: "9b74c9897bac770ffc029102a200c5de9b74c9897bac770ffc029102a200c5de",
      }),
    });
    expect(validResp.status).toBe(200);
    const validJson = (await validResp.json()) as {
      ok: boolean;
      data: { anam_spirit_awarded: number; celtic_bonus_applied: boolean };
    };
    expect(validJson.ok).toBe(true);
    expect(validJson.data.celtic_bonus_applied).toBe(true);
    expect(validJson.data.anam_spirit_awarded).toBe(150);

    const chatResp = await routes.request("/api/agent/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        student_id: "stud-01",
        subject: "chemistry",
        prompt: "How do I read the burette meniscus during titration?",
        jurisdiction: "IE",
        language: "ga",
      }),
    });
    expect(chatResp.status).toBe(200);
    const chatJson = (await chatResp.json()) as {
      ok: boolean;
      data: { reply_en: string; celtic_bonus_applied: boolean; provenance: { rung1_sha256: string } };
    };
    expect(chatJson.ok).toBe(true);
    expect(chatJson.data.reply_en).not.toBe("[subject agent answer]");
    expect(chatJson.data.reply_en).toContain("LC-CHEM-LO-3.2");
    expect(chatJson.data.celtic_bonus_applied).toBe(true);
    expect(chatJson.data.provenance.rung1_sha256.length).toBe(64);
  });
});
