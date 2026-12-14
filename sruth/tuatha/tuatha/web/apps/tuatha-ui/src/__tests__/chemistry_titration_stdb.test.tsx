import { describe, expect, it } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import {
  computeTitrationChemistryLocal,
  diffChunkWindow,
  encodeChunkIndex,
} from "@tuatha/stdb-client";
import { Realm3DMount } from "../components/Realm3DMount";

describe("BitCraft-aligned SpacetimeDB 2.x client & Chemistry 3D vertical slice", () => {
  it("diffs sliding-window chunk subscriptions retaining overlapping chunks", () => {
    const initial = new Set<bigint>();
    const first = diffChunkWindow(initial, 0, 0, 1);
    expect(first.toSubscribe).toHaveLength(9);
    expect(first.retained).toHaveLength(0);

    const active = new Set<bigint>(first.toSubscribe);
    const shifted = diffChunkWindow(active, 1, 0, 1);
    expect(shifted.retained).toHaveLength(6);
    expect(shifted.toSubscribe).toHaveLength(3);
    expect(shifted.toUnsubscribe).toHaveLength(3);
    expect(encodeChunkIndex(0, 0)).not.toEqual(encodeChunkIndex(1, 0));
  });

  it("matches tuath-realm Rust methyl-orange titration curve", () => {
    const start = computeTitrationChemistryLocal(0);
    expect(start.indicatorState).toBe("alkaline_yellow");
    expect(start.indicatorHex).toBe("#FACC15");

    const endpoint = computeTitrationChemistryLocal(22.5);
    expect(endpoint.indicatorState).toBe("endpoint_peach");
    expect(endpoint.indicatorHex).toBe("#FDBA74");

    const overshoot = computeTitrationChemistryLocal(26.0);
    expect(overshoot.indicatorState).toBe("overshoot_red");
    expect(overshoot.indicatorHex).toBe("#EF4444");
  });

  it("renders interactive 3D Chemistry titration controls and updates pH to endpoint", () => {
    render(
      <Realm3DMount
        subject="chemistry"
        anamSpiritBalance={420}
        nativeVernacularStreak={3}
        celticBonusActive={true}
        diagramUrl="data:image/svg+xml;utf8,<svg/>"
        diagramCaption="LC Chemistry Titration"
      />,
    );

    expect(screen.getByTestId("chemistry-3d-titration-controls")).toBeTruthy();
    const btn25 = screen.getByTestId("btn-dispense-2-5");
    for (let i = 0; i < 9; i++) {
      fireEvent.click(btn25);
    }
    expect(screen.getByTestId("titration-telemetry").textContent).toContain("22.5 cm³");
    expect(screen.getByTestId("titration-telemetry").textContent).toContain("endpoint_peach");

    fireEvent.click(screen.getByTestId("btn-reset-bench"));
    expect(screen.getByTestId("titration-telemetry").textContent).toContain("0.0 cm³");
  });
});
