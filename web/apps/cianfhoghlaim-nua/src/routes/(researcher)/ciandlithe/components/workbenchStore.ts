/**
 * Shared reactive workbench state via `@tanstack/store` (Zone-B PRIVATE_VAULT).
 * Synchronises active case, umbrella filter, track quarantine filter, date window,
 * relevance threshold, and local Marimo `:2718` embed settings across all panels.
 */
import { Store } from "@tanstack/store";

export type WorkbenchTrackFilter = "ALL" | "CIVIL_PRIMARY" | "SHARED_FACT" | "CRIMINAL_HOLD";
export type WorkbenchUmbrellaFilter =
  | "ALL"
  | "belfast_ni_umbrella"
  | "bangor_ni_umbrella"
  | "medical_malpractice"
  | "educational_malpractice"
  | "nihe_housing"
  | "cross_border_eric_threat_and_contract";
export type WorkbenchThemePref = "system" | "light" | "dark";

export interface CiandlitheWorkbenchState {
  caseId: string;
  umbrellaFilter: WorkbenchUmbrellaFilter;
  trackFilter: WorkbenchTrackFilter;
  dateRangeMonths: [number, number]; // offset months from 2022-01 (0..60 -> 2022-01..2027-01)
  minRelevanceScore: number;
  marimoBaseUrl: string;
  themePref: WorkbenchThemePref;
}

export const WORKBENCH_EPOCH_YEAR = 2022;

export function monthOffsetToIsoPrefix(offset: number): string {
  const clamped = Math.max(0, Math.min(72, Math.round(offset)));
  const year = WORKBENCH_EPOCH_YEAR + Math.floor(clamped / 12);
  const month = (clamped % 12) + 1;
  return `${year}-${String(month).padStart(2, "0")}`;
}

export const ciandlitheWorkbenchStore = new Store<CiandlitheWorkbenchState>({
  caseId: "belfast_earlscourt_deposit_lockout_psni",
  umbrellaFilter: "ALL",
  trackFilter: "ALL",
  dateRangeMonths: [0, 60],
  minRelevanceScore: 0.45,
  marimoBaseUrl: "http://127.0.0.1:2718",
  themePref: "system",
});

export function updateWorkbenchState(patch: Partial<CiandlitheWorkbenchState>): void {
  ciandlitheWorkbenchStore.setState((prev) => ({ ...prev, ...patch }));
}
