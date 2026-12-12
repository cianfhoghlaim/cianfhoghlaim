/**
 * Canonical Convex types for Ireland Leaving Certificate `applied_mathematics` backed by `baml_client_ts`.
 */
import type { IdField, SystemFields } from "convex/server";
import type {
  MathematicsMarkingScheme,
  MathSubjectDiscriminator,
  ExtractedCurriculumDocument,
} from "../../../../../baml_client_ts/baml_client/types";

export type AppliedMathematicsPayload = MathematicsMarkingScheme | MathSubjectDiscriminator | ExtractedCurriculumDocument;

export interface AppliedMathematicsDoc extends IdField<"applied_mathematics">, SystemFields {
  app: "cianfhoghlaim";
  subnation: "ie";
  stage: "lc";
  subject: "applied_mathematics";
  language: "en" | "ga";
  syllabus_topic_code: string;
  syllabus_topic_title: string;
  learning_outcome_code: string;
  learning_outcome_text: string;
  blooms_level: "remember" | "understand" | "apply" | "analyse" | "evaluate" | "create";
  payload: AppliedMathematicsPayload;
  ncca_code: string;
  created_at: number;
  updated_at: number;
}

export type appliedMathematicsType = AppliedMathematicsPayload;
