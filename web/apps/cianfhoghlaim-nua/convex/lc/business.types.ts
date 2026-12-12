/**
 * Canonical Convex types for Ireland Leaving Certificate `business` backed by `baml_client_ts`.
 */
import type { IdField, SystemFields } from "convex/server";
import type {
  BusinessMarkingScheme,
  BusinessSubjectDiscriminator,
  ExtractedCurriculumDocument,
} from "../../../../../baml_client_ts/baml_client/types";

export type BusinessPayload = BusinessMarkingScheme | BusinessSubjectDiscriminator | ExtractedCurriculumDocument;

export interface BusinessDoc extends IdField<"business">, SystemFields {
  app: "cianfhoghlaim";
  subnation: "ie";
  stage: "lc";
  subject: "business";
  language: "en" | "ga";
  syllabus_topic_code: string;
  syllabus_topic_title: string;
  learning_outcome_code: string;
  learning_outcome_text: string;
  blooms_level: "remember" | "understand" | "apply" | "analyse" | "evaluate" | "create";
  payload: BusinessPayload;
  ncca_code: string;
  created_at: number;
  updated_at: number;
}

export type businessType = BusinessPayload;
