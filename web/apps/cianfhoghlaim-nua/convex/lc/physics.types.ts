/**
 * Canonical Convex types for Ireland Leaving Certificate `physics` backed by `baml_client_ts`.
 */
import type { IdField, SystemFields } from "convex/server";
import type {
  PhysicsMarkingScheme,
  PhysicsSubjectDiscriminator,
  ExtractedCurriculumDocument,
} from "../../../../../baml_client_ts/baml_client/types";

export type PhysicsPayload = PhysicsMarkingScheme | PhysicsSubjectDiscriminator | ExtractedCurriculumDocument;

export interface PhysicsDoc extends IdField<"physics">, SystemFields {
  app: "cianfhoghlaim";
  subnation: "ie";
  stage: "lc";
  subject: "physics";
  language: "en" | "ga";
  syllabus_topic_code: string;
  syllabus_topic_title: string;
  learning_outcome_code: string;
  learning_outcome_text: string;
  blooms_level: "remember" | "understand" | "apply" | "analyse" | "evaluate" | "create";
  payload: PhysicsPayload;
  ncca_code: string;
  created_at: number;
  updated_at: number;
}

export type physicsType = PhysicsPayload;
