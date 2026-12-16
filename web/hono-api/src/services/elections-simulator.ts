/**
 * Native Bun/TypeScript PR-STV (Droop Quota + Transfer Matrix) & FPTP Swing Simulator
 * for `PUBLIC_READONLY_MODE=true` on Oracle Cloud Always-Free ARM64 (`arm1-oci`).
 *
 * Exact deterministic parity with:
 *   `sruth/cianchosaint/dlt_sources/cianchosaint/elections_2027/simulator.py`
 *
 * Executes in < 2 ms with ZERO Python subprocesses and ZERO GPU requirements.
 */

export const PARTY_COLORS: Record<string, string> = {
  SF: "#16a34a",
  DUP: "#dc2626",
  Alliance: "#eab308",
  UUP: "#2563eb",
  SDLP: "#10b981",
  TUV: "#1d4ed8",
  PBP: "#991b1b",
  Lab: "#e11d48",
  LD: "#f59e0b",
  Grn: "#22c55e",
  Con: "#0284c7",
  Ref: "#06b6d4",
  Lib: "#f97316",
  LC_Ind: "#8b5cf6",
  FF: "#059669",
  FG: "#0284c7",
  SD: "#7c3aed",
  Aontu: "#ea580c",
  II: "#6366f1",
  Ind: "#64748b",
};

const NI_STV_TRANSFER_MATRIX: Record<string, Record<string, number>> = {
  SF: { SDLP: 0.42, PBP: 0.22, Alliance: 0.14 },
  SDLP: { SF: 0.36, Alliance: 0.34, UUP: 0.08 },
  DUP: { UUP: 0.44, TUV: 0.36, Alliance: 0.06 },
  TUV: { DUP: 0.56, UUP: 0.26 },
  UUP: { DUP: 0.38, Alliance: 0.28, TUV: 0.14 },
  Alliance: { SDLP: 0.32, UUP: 0.24, SF: 0.14, DUP: 0.08 },
  PBP: { SF: 0.44, SDLP: 0.18, Alliance: 0.14 },
  Ind: { DUP: 0.3, UUP: 0.25, Alliance: 0.15 },
};

const ROI_STV_TRANSFER_MATRIX: Record<string, Record<string, number>> = {
  FF: { FG: 0.44, Ind: 0.18, SF: 0.1, Lab: 0.08 },
  FG: { FF: 0.46, Lab: 0.14, SD: 0.12, Grn: 0.1 },
  SF: { SD: 0.24, PBP: 0.22, Ind: 0.16, Lab: 0.12, Aontu: 0.1 },
  SD: { Lab: 0.34, SF: 0.24, Grn: 0.18, PBP: 0.1 },
  Lab: { SD: 0.36, FG: 0.18, SF: 0.14, Grn: 0.14 },
  PBP: { SF: 0.42, SD: 0.24, Lab: 0.12 },
  Grn: { SD: 0.32, Lab: 0.24, FG: 0.18, FF: 0.12 },
  II: { Ind: 0.38, Aontu: 0.22, FF: 0.16 },
  Aontu: { SF: 0.28, II: 0.26, Ind: 0.22 },
  Ind: { FF: 0.2, SF: 0.18, II: 0.16, FG: 0.14 },
};

export interface SnapshotElectoralFeature {
  properties: {
    unit_id: string;
    name: string;
    seats: number;
    lead_party: string;
    baseline_seats: Record<string, number>;
    vote_shares: Record<string, number>;
    deprivation_score: number;
    turnout_pct?: number;
  };
}

export interface SnapshotContestBundle {
  contest: {
    contest_id: string;
    electoral_system: string;
    seats_total: number;
    majority_threshold: number;
    [key: string]: unknown;
  };
  geojson: {
    units?: {
      type: "FeatureCollection";
      features: SnapshotElectoralFeature[];
    };
    type?: "FeatureCollection";
    features?: SnapshotElectoralFeature[];
  };
  [key: string]: unknown;
}

function round2(n: number): number {
  return Math.round(n * 100) / 100;
}

function applySwings(
  baseShares: Record<string, number>,
  partySwings: Record<string, number>,
  deprivationScore: number,
  weightByDeprivation: boolean,
): Record<string, number> {
  const depFactor = weightByDeprivation
    ? 1.0 + ((deprivationScore - 50.0) / 100.0) * 0.35
    : 1.0;
  const adjusted: Record<string, number> = {};
  const allParties = new Set([...Object.keys(baseShares), ...Object.keys(partySwings)]);
  let total = 0;
  for (const p of allParties) {
    const raw = (Number(baseShares[p]) || 0) + (Number(partySwings[p]) || 0) * depFactor;
    const clamped = Math.max(0, raw);
    adjusted[p] = clamped;
    total += clamped;
  }
  if (total <= 0) {
    return { ...baseShares };
  }
  const normalized: Record<string, number> = {};
  for (const [p, v] of Object.entries(adjusted)) {
    normalized[p] = round2((v / total) * 100.0);
  }
  return normalized;
}

function allocatePrStvDroop(
  shares: Record<string, number>,
  seats: number,
  transferMatrix: Record<string, Record<string, number>>,
  transferStrength: number,
): Record<string, number> {
  const droopQuota = 100.0 / (seats + 1.0);
  const effVotes: Record<string, number> = { ...shares };
  const clampedStrength = Math.max(0.0, Math.min(1.5, transferStrength));
  const eliminated = Object.entries(effVotes)
    .filter(([, v]) => v < droopQuota * 0.45)
    .map(([p]) => p);

  for (const loser of eliminated) {
    const lostV = effVotes[loser] ?? 0;
    delete effVotes[loser];
    const weights = transferMatrix[loser] ?? {};
    for (const [recipient, w] of Object.entries(weights)) {
      if (recipient in effVotes) {
        effVotes[recipient] += lostV * w * clampedStrength;
      }
    }
  }

  const won: Record<string, number> = {};
  const remainders: Record<string, number> = {};
  let assigned = 0;

  for (const [p, v] of Object.entries(effVotes)) {
    const fullQ = Math.floor(v / droopQuota);
    if (fullQ > 0) {
      won[p] = fullQ;
      assigned += fullQ;
    }
    remainders[p] = v - fullQ * droopQuota;
  }

  while (assigned < seats && Object.keys(remainders).length > 0) {
    let bestP = "";
    let bestVal = -Infinity;
    for (const [p, val] of Object.entries(remainders)) {
      if (val > bestVal) {
        bestVal = val;
        bestP = p;
      }
    }
    if (!bestP) break;
    won[bestP] = (won[bestP] ?? 0) + 1;
    remainders[bestP] = Math.max(0.0, remainders[bestP] - droopQuota);
    assigned += 1;
  }

  const out: Record<string, number> = {};
  for (const [p, c] of Object.entries(won)) {
    if (c > 0) out[p] = c;
  }
  return out;
}

function allocateFptpCluster(
  shares: Record<string, number>,
  seats: number,
): Record<string, number> {
  const weights: Record<string, number> = {};
  let totalW = 0;
  for (const [p, v] of Object.entries(shares)) {
    if (v >= 4.0) {
      const w = v ** 2.2;
      weights[p] = w;
      totalW += w;
    }
  }
  if (totalW <= 0) {
    let topP = "Ind";
    let topV = -Infinity;
    for (const [p, v] of Object.entries(shares)) {
      if (v > topV) {
        topV = v;
        topP = p;
      }
    }
    return { [topP]: seats };
  }

  const won: Record<string, number> = {};
  const rem: Record<string, number> = {};
  let assigned = 0;
  for (const [p, w] of Object.entries(weights)) {
    const exact = (w / totalW) * seats;
    const fl = Math.floor(exact);
    won[p] = fl;
    rem[p] = exact - fl;
    assigned += fl;
  }

  while (assigned < seats && Object.keys(rem).length > 0) {
    let bestP = "";
    let bestR = -Infinity;
    for (const [p, r] of Object.entries(rem)) {
      if (r > bestR) {
        bestR = r;
        bestP = p;
      }
    }
    if (!bestP) break;
    won[bestP] = (won[bestP] ?? 0) + 1;
    rem[bestP] = -1.0;
    assigned += 1;
  }

  const out: Record<string, number> = {};
  for (const [p, c] of Object.entries(won)) {
    if (c > 0) out[p] = c;
  }
  return out;
}

export function simulateElectoralScenarioFromSnapshot(
  bundle: SnapshotContestBundle,
  params: {
    party_swings?: Record<string, number>;
    transfer_strength?: number;
    weight_by_deprivation?: boolean;
  },
): Record<string, unknown> {
  const contestMeta = bundle.contest;
  const effContest = contestMeta.contest_id;
  const swings = params.party_swings ?? {};
  const transferStrength =
    typeof params.transfer_strength === "number" ? params.transfer_strength : 1.0;
  const weightByDeprivation = Boolean(params.weight_by_deprivation);
  const hasNonZeroSwing = Object.values(swings).some((v) => Math.abs(Number(v) || 0) > 1e-9);

  const isStv = contestMeta.electoral_system === "PR_STV";
  const tMatrix = effContest === "ni_2027" ? NI_STV_TRANSFER_MATRIX : ROI_STV_TRANSFER_MATRIX;

  const baselineTotals: Record<string, number> = {};
  const projectedTotals: Record<string, number> = {};
  const unitResults: Array<Record<string, unknown>> = [];
  const flippedUnits: Array<Record<string, unknown>> = [];

  const features = bundle.geojson.units?.features ?? bundle.geojson.features ?? [];
  for (const feat of features) {
    const u = feat.properties;
    for (const [p, s] of Object.entries(u.baseline_seats)) {
      baselineTotals[p] = (baselineTotals[p] ?? 0) + Number(s);
    }

    const adjShares = applySwings(
      u.vote_shares,
      swings,
      Number(u.deprivation_score ?? 50),
      weightByDeprivation,
    );

    let projSeats: Record<string, number>;
    if (!hasNonZeroSwing && transferStrength === 1.0) {
      projSeats = { ...u.baseline_seats };
    } else if (isStv) {
      projSeats = allocatePrStvDroop(adjShares, Number(u.seats), tMatrix, transferStrength);
    } else {
      projSeats = allocateFptpCluster(adjShares, Number(u.seats));
    }

    for (const [p, s] of Object.entries(projSeats)) {
      projectedTotals[p] = (projectedTotals[p] ?? 0) + s;
    }

    let projLead = u.lead_party;
    let bestSeats = -1;
    for (const [p, s] of Object.entries(projSeats)) {
      if (s > bestSeats) {
        bestSeats = s;
        projLead = p;
      }
    }

    const seatChanges: Record<string, number> = {};
    const allP = new Set([...Object.keys(projSeats), ...Object.keys(u.baseline_seats)]);
    for (const p of allP) {
      const diff = (projSeats[p] ?? 0) - (u.baseline_seats[p] ?? 0);
      if (diff !== 0) seatChanges[p] = diff;
    }

    const rec: Record<string, unknown> = {
      unit_id: u.unit_id,
      name: u.name,
      seats: u.seats,
      baseline_lead: u.lead_party,
      projected_lead: projLead,
      projected_color: PARTY_COLORS[projLead] ?? "#64748b",
      projected_seats: projSeats,
      adjusted_vote_shares: adjShares,
      seat_changes: seatChanges,
      droop_quota_pct: isStv ? round2(100.0 / (Number(u.seats) + 1.0)) : null,
    };
    unitResults.push(rec);
    if (Object.keys(seatChanges).length > 0) {
      flippedUnits.push(rec);
    }
  }

  let topParty = "N/A";
  let topSeats = -1;
  for (const [p, s] of Object.entries(projectedTotals)) {
    if (s > topSeats) {
      topSeats = s;
      topParty = p;
    }
  }
  const majorityThreshold = Number(contestMeta.majority_threshold);
  const seatDeltas: Record<string, number> = {};
  for (const p of new Set([...Object.keys(baselineTotals), ...Object.keys(projectedTotals)])) {
    seatDeltas[p] = (projectedTotals[p] ?? 0) - (baselineTotals[p] ?? 0);
  }

  return {
    ok: true,
    source_mode: "public_oci_snapshot",
    osint_ceiling_enforced: true,
    contest_id: effContest,
    electoral_system: contestMeta.electoral_system,
    seats_total: contestMeta.seats_total,
    majority_threshold: majorityThreshold,
    party_swings_applied: swings,
    transfer_strength: transferStrength,
    weight_by_deprivation: weightByDeprivation,
    baseline_seat_totals: baselineTotals,
    projected_seat_totals: projectedTotals,
    seat_deltas: seatDeltas,
    largest_party: topParty,
    overall_majority_achieved: topSeats >= majorityThreshold,
    flipped_unit_count: flippedUnits.length,
    flipped_units: flippedUnits,
    unit_results: unitResults,
  };
}
