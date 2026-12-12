/**
 * Canonical Convex types for Ireland Leaving Certificate `history` backed by `baml_client_ts`.
 */
import type { IdField, SystemFields } from "convex/server";
import type {
  HistoryMarkingScheme,
  HistorySubjectDiscriminator,
  ExtractedCurriculumDocument,
} from "../../../../../baml_client_ts/baml_client/types";

export type HistoryPayload = HistoryMarkingScheme | HistorySubjectDiscriminator | ExtractedCurriculumDocument;

export interface HistoryDoc extends IdField<"history">, SystemFields {
  app: "cianfhoghlaim";
  subnation: "ie";
  stage: "lc";
  subject: "history";
  language: "en" | "ga";
  syllabus_topic_code: string;
  syllabus_topic_title: string;
  learning_outcome_code: string;
  learning_outcome_text: string;
  blooms_level: "remember" | "understand" | "apply" | "analyse" | "evaluate" | "create";
  payload: HistoryPayload;
  ncca_code: string;
  created_at: number;
  updated_at: number;
}

export type historyType = HistoryPayload;
