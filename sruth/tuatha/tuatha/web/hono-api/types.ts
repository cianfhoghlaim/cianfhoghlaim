// tuatha.web.hono-api.types — shared TypeScript types (Phase 4 + Epic 06 G7 & ANAM contracts).
import type { ContentfulStatusCode } from "hono/utils/http-status";

export type CelticVernacularCode =
  | "en"
  | "ga"
  | "gd"
  | "cy"
  | "gv"
  | "kw"
  | "br"
  | "sco"
  | "nrf";

export type AnamCompanionFormation =
  | "AmbientCloak"
  | "ScoutWisp"
  | "ProtectiveBarrier"
  | "KineticSwarm"
  | "OghamGlyphProjection";

export interface Phase4RungRow {
  subject: string;
  category: "syllabus" | "past_paper" | "marking_scheme" | "formative_item" | "response_score";
  language: "en" | "ga";
  rung: 1 | 2 | 3 | 4 | 5;
  source_url: string;
  source_page: number;
  rung5_root?: string;
  output_json?: string;
  confidence?: number;
}

export interface Phase4Provenance {
  rung1_sha256: string;
  rung5_root: string;
  leaf_count: number;
  official_pdf_url?: string;
  source_page?: number;
  bbox?: [number, number, number, number];
  ragas_faithfulness?: number;
  safeguarding_framework?: string;
}

export interface Phase4BadgeRecord {
  student_id: string;
  subject: string;
  level: string;
  rung5_root: string;
  rung1_sha256: string;
  minted_at: string;
}

export interface Phase4ApiResponse<T = unknown> {
  ok: boolean;
  data?: T;
  error?: string;
  status: ContentfulStatusCode;
}

export interface Phase4ScoreRequest {
  item_id: string;
  student_response: string;
  response_format: string;
  time_taken_seconds: number;
  hints_used: number;
  subject: string;
  language: CelticVernacularCode;
  jurisdiction?: string;
  provenance_sha256?: string;
  rubric_keywords?: string[];
  expected_steps?: number;
  base_anam_spirit?: number;
}

export interface Phase4ScoreResponse
  extends Phase4ApiResponse<{
    grade: number;
    feedback_en: string;
    feedback_ga: string;
    badge_emitted: boolean;
    matched_keywords: string[];
    step_count: number;
    anam_spirit_awarded: number;
    celtic_bonus_applied: boolean;
    vernacular_multiplier: number;
    companion_formation: AnamCompanionFormation;
    provenance_sha256: string;
  }> {}

export interface Phase4ChatRequest {
  student_id: string;
  subject: string;
  prompt: string;
  jurisdiction?: string;
  language?: CelticVernacularCode;
  provenance_sha256?: string;
}

export interface Phase4ChatResponse
  extends Phase4ApiResponse<{
    reply_en: string;
    reply_ga: string;
    anam_spirit_bonus: number;
    celtic_bonus_applied: boolean;
    provenance: Phase4Provenance;
  }> {}
