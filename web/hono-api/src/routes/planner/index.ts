/**
 * Canonical Planner Hono Router (`/api/planner/*`).
 *
 * Exposes `POST /study-plan` (mounted at `/api/planner/study-plan`) and
 * `GET /health`, delegating to the canonical Python Pydantic v2 study-plan bridge
 * (`agents/adk/subjects/lc/planner.py::generate_study_plan`) with deterministic
 * in-process fallback when the Python subprocess or Pydantic v2 runtime is offline.
 */

import { Hono } from "hono";
import { z } from "zod";

import {
  buildStudyPlanHandler,
  studyPlanStubResponse,
} from "../copilotkit/lc/_study_plan_stub";

export const StudyPlanRequestSchema = z.object({
  subject: z.string().min(1).default("mathematics"),
  lo_codes: z.array(z.string()).optional(),
  target_date: z.string().optional(),
  duration_weeks: z.number().int().min(1).max(52).optional(),
  dialect: z.string().optional(),
  language: z.string().optional(),
  user_id: z.string().optional(),
  trace_id: z.string().optional(),
});

export const plannerRouter = new Hono()
  .get("/health", (c) =>
    c.json({
      status: "ok",
      service: "cianfhoghlaim-planner",
      endpoints: ["GET /api/planner/health", "POST /api/planner/study-plan"],
    }),
  )
  .post("/study-plan", async (c) => {
    const raw = await c.req.json().catch(() => ({}));
    const parsed = StudyPlanRequestSchema.safeParse(raw);
    if (!parsed.success) {
      return c.json(
        {
          error: "invalid_study_plan_request",
          issues: parsed.error.issues,
        },
        400,
      );
    }

    const { subject, ...rest } = parsed.data;
    const handler = buildStudyPlanHandler(
      subject,
      rest.duration_weeks ?? 12,
      rest.language,
    );
    return handler({
      req: { json: async () => rest },
      json: (body, status) =>
        status ? c.json(body as Record<string, unknown>, status as 200) : c.json(body as Record<string, unknown>),
    });
  })
  .get("/study-plan/:subject", (c) => {
    const subject = c.req.param("subject");
    const durationWeeks = Number(c.req.query("duration_weeks") ?? "12") || 12;
    return c.json(
      studyPlanStubResponse(subject, {
        duration_weeks: durationWeeks,
      }),
    );
  });

export default plannerRouter;
