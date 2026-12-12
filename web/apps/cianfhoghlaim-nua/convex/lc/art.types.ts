/**
 * Canonical Convex types for Ireland Leaving Certificate `art` backed by `baml_client_ts`.
 */
import type { IdField, SystemFields } from "convex/server";
import type {
  ArtMarkingScheme,
  ArtSubjectDiscriminator,
  ExtractedCurriculumDocument,
} from "../../../../../baml_client_ts/baml_client/types";

export type ArtPayload = ArtMarkingScheme | ArtSubjectDiscriminator | ExtractedCurriculumDocument;

export interface ArtDoc extends IdField<"art">, SystemFields {
  app: "cianfhoghlaim";
  subnation: "ie";
  stage: "lc";
  subject: "art";
  language: "en" | "ga";
  syllabus_topic_code: string;
  syllabus_topic_title: string;
  learning_outcome_code: string;
  learning_outcome_text: string;
  blooms_level: "remember" | "understand" | "apply" | "analyse" | "evaluate" | "create";
  payload: ArtPayload;
  ncca_code: string;
  created_at: number;
  updated_at: number;
}

export type artType = ArtPayload;
