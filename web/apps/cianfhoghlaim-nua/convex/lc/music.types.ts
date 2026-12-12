/**
 * Canonical Convex types for Ireland Leaving Certificate `music` backed by `baml_client_ts`.
 */
import type { IdField, SystemFields } from "convex/server";
import type {
  MusicMarkingScheme,
  MusicSubjectDiscriminator,
  ExtractedCurriculumDocument,
} from "../../../../../baml_client_ts/baml_client/types";

export type MusicPayload = MusicMarkingScheme | MusicSubjectDiscriminator | ExtractedCurriculumDocument;

export interface MusicDoc extends IdField<"music">, SystemFields {
  app: "cianfhoghlaim";
  subnation: "ie";
  stage: "lc";
  subject: "music";
  language: "en" | "ga";
  syllabus_topic_code: string;
  syllabus_topic_title: string;
  learning_outcome_code: string;
  learning_outcome_text: string;
  blooms_level: "remember" | "understand" | "apply" | "analyse" | "evaluate" | "create";
  payload: MusicPayload;
  ncca_code: string;
  created_at: number;
  updated_at: number;
}

export type musicType = MusicPayload;
