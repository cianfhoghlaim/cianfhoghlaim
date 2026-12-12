/**
 * Canonical Convex types for Ireland Leaving Certificate `french` backed by `baml_client_ts`.
 */
import type { IdField, SystemFields } from "convex/server";
import type {
  FrenchMarkingScheme,
  FrenchSubjectDiscriminator,
  ExtractedCurriculumDocument,
} from "../../../../../baml_client_ts/baml_client/types";

export type FrenchPayload = FrenchMarkingScheme | FrenchSubjectDiscriminator | ExtractedCurriculumDocument;

export interface FrenchDoc extends IdField<"french">, SystemFields {
  app: "cianfhoghlaim";
  subnation: "ie";
  stage: "lc";
  subject: "french";
  language: "en" | "ga";
  syllabus_topic_code: string;
  syllabus_topic_title: string;
  learning_outcome_code: string;
  learning_outcome_text: string;
  blooms_level: "remember" | "understand" | "apply" | "analyse" | "evaluate" | "create";
  payload: FrenchPayload;
  ncca_code: string;
  created_at: number;
  updated_at: number;
}

export type frenchType = FrenchPayload;
