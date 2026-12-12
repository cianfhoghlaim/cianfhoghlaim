/**
 * Canonical Convex types for Ireland Leaving Certificate `accounting` backed by `baml_client_ts`.
 */
import type { IdField, SystemFields } from "convex/server";
import type {
  AccountingMarkingScheme,
  AccountingSubjectDiscriminator,
  ExtractedCurriculumDocument,
} from "../../../../../baml_client_ts/baml_client/types";

export type AccountingPayload = AccountingMarkingScheme | AccountingSubjectDiscriminator | ExtractedCurriculumDocument;

export interface AccountingDoc extends IdField<"accounting">, SystemFields {
  app: "cianfhoghlaim";
  subnation: "ie";
  stage: "lc";
  subject: "accounting";
  language: "en" | "ga";
  syllabus_topic_code: string;
  syllabus_topic_title: string;
  learning_outcome_code: string;
  learning_outcome_text: string;
  blooms_level: "remember" | "understand" | "apply" | "analyse" | "evaluate" | "create";
  payload: AccountingPayload;
  ncca_code: string;
  created_at: number;
  updated_at: number;
}

export type accountingType = AccountingPayload;
