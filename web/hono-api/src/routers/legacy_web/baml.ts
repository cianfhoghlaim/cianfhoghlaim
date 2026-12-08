import {
  BIEP_SUBJECTS,
  BRITISH_ISLES_JURISDICTIONS,
} from "@cianfhoghlaim/contracts";
import { z } from "zod/v4";
import { tracedProcedure } from "../../legacy_web/index";
import { studyPlanStubResponse } from "../../routes/copilotkit/lc/_study_plan_stub";

const BamlSubjectEnum = z.enum(BIEP_SUBJECTS as [string, ...string[]]);
const BamlJurisdictionEnum = z.enum([
  "ireland",
  ...BRITISH_ISLES_JURISDICTIONS,
] as [string, ...string[]]);

export const bamlRouter = {
  generateStudyPlan: tracedProcedure
    .route({
      method: "POST",
      path: "/baml/study-plan",
      summary: "Generate a structured syllabus study plan via BAML",
      tags: ["BAML", "Planner"],
    })
    .input(
      z.object({
        subject: BamlSubjectEnum.default("mathematics"),
        jurisdiction: BamlJurisdictionEnum.default("ireland"),
        durationWeeks: z.number().int().min(1).max(52).default(12),
        language: z.enum(["en", "ga", "en_and_ga"]).default("en"),
        dialect: z
          .enum(["connacht", "munster", "ulster", "standard"])
          .optional(),
        loCodes: z.array(z.string()).optional(),
      }),
    )
    .output(
      z.object({
        subject: z.string(),
        language: z.string(),
        duration_weeks: z.number(),
        total_study_hours: z.number(),
        langfuse_trace_id: z.string(),
      }),
    )
    .handler(async ({ input }) => {
      const plan = studyPlanStubResponse(input.subject, {
        duration_weeks: input.durationWeeks,
        language: input.language,
        dialect: input.dialect,
        lo_codes: input.loCodes,
      });
      return {
        subject: plan.subject,
        language: plan.language,
        duration_weeks: plan.duration_weeks,
        total_study_hours: plan.total_study_hours,
        langfuse_trace_id: plan.langfuse_trace_id,
      };
    }),

  listBritishIslesJurisdictions: tracedProcedure
    .route({
      method: "GET",
      path: "/baml/jurisdictions",
      summary: "List all 8 supported British Isles education jurisdictions",
      tags: ["BAML", "BIEP"],
    })
    .output(
      z.object({
        jurisdictions: z.array(
          z.object({
            slug: z.string(),
            code: z.string(),
            languages: z.array(z.string()),
          }),
        ),
      }),
    )
    .handler(() => ({
      jurisdictions: [
        { slug: "ireland", code: "ie", languages: ["en", "ga"] },
        { slug: "england", code: "eng", languages: ["en", "kw"] },
        {
          slug: "northern_ireland",
          code: "ni",
          languages: ["en", "ga", "uls"],
        },
        { slug: "scotland", code: "sct", languages: ["en", "gd", "sco"] },
        { slug: "wales", code: "wls", languages: ["en", "cy"] },
        { slug: "isle_of_man", code: "im", languages: ["en", "gv"] },
        { slug: "jersey", code: "je", languages: ["en", "fr-JE", "fr"] },
        { slug: "guernsey", code: "gg", languages: ["en", "fr-GG", "fr"] },
      ],
    })),
};
