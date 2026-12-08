/**
 * useStudyPlan — fetches live study plans from the Hono `/api/planner/study-plan`
 * endpoint via `fetchStudyPlan` with graceful offline fallback data.
 */

import type { StudyPlanCardData } from "@cianfhoghlaim/a2ui";
import * as React from "react";

import {
  fetchStudyPlan,
  type StudyPlanClientRequest,
} from "../lib/study_plan_stub";

export type StudyPlanRequestParams = StudyPlanClientRequest;

export interface UseStudyPlanResult {
  data: StudyPlanCardData | null;
  loading: boolean;
  error: string | null;
  request: (params?: StudyPlanRequestParams) => Promise<void>;
}

export function useStudyPlan(
  subject: string,
  honoApiBase?: string,
): UseStudyPlanResult {
  const [data, setData] = React.useState<StudyPlanCardData | null>(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const request = React.useCallback(
    async (params: StudyPlanRequestParams = {}) => {
      setLoading(true);
      setError(null);
      try {
        const result = await fetchStudyPlan(subject, params, honoApiBase);
        setData(result);
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
      } finally {
        setLoading(false);
      }
    },
    [honoApiBase, subject],
  );

  return { data, loading, error, request };
}

export default useStudyPlan;
