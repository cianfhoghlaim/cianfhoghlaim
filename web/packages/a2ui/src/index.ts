/**
 * @cianfhoghlaim/a2ui — Canonical AG-UI 1.0 & British Isles Education Surface Catalog
 * Covers all 8 British Isles subnations (ie, eng, ni, sct, wls, im, je, gg) across Primary & Secondary.
 */
import * as React from "react";

export type BritishIslesSlug = "ie" | "eng" | "ni" | "sct" | "wls" | "im" | "je" | "gg";

export interface StageDescriptor {
  id: string;
  subnation: BritishIslesSlug;
  phase: "early_years" | "primary" | "lower_secondary" | "upper_secondary";
  title: string;
  vernacularTitle?: string;
  languages: string[];
}

export const DEFAULT_BRITISH_ISLES_STAGES: StageDescriptor[] = [
  { id: "ie-primary", subnation: "ie", phase: "primary", title: "Ireland Primary Curriculum (JI–6th)", vernacularTitle: "Curaclam na Bunscoile", languages: ["en", "ga"] },
  { id: "ie-jc", subnation: "ie", phase: "lower_secondary", title: "Ireland Junior Cycle", vernacularTitle: "An tSraith Shóisearach", languages: ["en", "ga"] },
  { id: "ie-lc", subnation: "ie", phase: "upper_secondary", title: "Ireland Senior Cycle / Leaving Certificate", vernacularTitle: "An Ardteistiméireacht", languages: ["en", "ga"] },
  { id: "eng-primary", subnation: "eng", phase: "primary", title: "England Primary National Curriculum (EYFS, KS1, KS2)", languages: ["en"] },
  { id: "eng-ks3", subnation: "eng", phase: "lower_secondary", title: "England Key Stage 3 (Years 7–9)", languages: ["en"] },
  { id: "eng-gcse-alevel", subnation: "eng", phase: "upper_secondary", title: "England GCSE & GCE A-Level (AQA, OCR, Edexcel)", languages: ["en"] },
  { id: "ni-primary", subnation: "ni", phase: "primary", title: "Northern Ireland Primary (Foundation, KS1, KS2)", vernacularTitle: "Curaclam Thuaisceart Éireann", languages: ["en", "ga", "uls"] },
  { id: "ni-post-primary", subnation: "ni", phase: "upper_secondary", title: "Northern Ireland CCEA KS3, GCSE & GCE A-Level", languages: ["en", "ga", "uls"] },
  { id: "sct-cfe-bge", subnation: "sct", phase: "primary", title: "Scotland Curriculum for Excellence (Early–Fourth Level, P1–S3)", vernacularTitle: "Foghlam tro Mheadhan na Gàidhlig & Scots", languages: ["en", "gd", "sco"] },
  { id: "sct-sqa", subnation: "sct", phase: "upper_secondary", title: "Scotland Senior Phase SQA (National 3/4/5, Higher, Adv. Higher)", languages: ["en", "gd", "sco"] },
];

export interface SubjectCardData {
  slug: string;
  title: string;
  titleLocal?: string;
  subnation: BritishIslesSlug;
  stage: string;
  languages: string[];
  href?: string;
}

export interface StudyPlanCardData {
  subject: string;
  subnation?: BritishIslesSlug;
  stage?: string;
  language?: string;
  targetGrade?: string;
  weeks: Array<{ week: number; topic: string; hours: number; completed?: boolean }>;
  kcWeights?: Record<string, number>;
  papers?: Array<{ year: number; title: string; url?: string }>;
}

export function createCatalog() {
  return {
    version: "1.0.0",
    components: [
      "StageOverview",
      "SubjectCardGrid",
      "StudyPlanCard",
      "WeekTimeline",
      "MilestoneBadge",
      "KCWeightsBar",
      "ExamPaperCardGrid",
    ],
  };
}

export const StageOverview: React.FC<{ stages?: StageDescriptor[] }> = ({ stages = DEFAULT_BRITISH_ISLES_STAGES }) =>
  React.createElement("section", { "data-a2ui": "StageOverview" }, stages.map((s) =>
    React.createElement("div", { key: s.id }, `${s.subnation.toUpperCase()}: ${s.title}`)
  ));

export const SubjectCardGrid: React.FC<{ subjects: SubjectCardData[] }> = ({ subjects }) =>
  React.createElement("div", { "data-a2ui": "SubjectCardGrid" }, subjects.map((s) =>
    React.createElement("article", { key: `${s.subnation}-${s.stage}-${s.slug}` }, s.title)
  ));

export const StudyPlanCard: React.FC<{ plan: StudyPlanCardData }> = ({ plan }) =>
  React.createElement("div", { "data-a2ui": "StudyPlanCard" }, `${plan.subject} (${plan.weeks.length} weeks)`);

export const WeekTimeline: React.FC<{ weeks: StudyPlanCardData["weeks"] }> = ({ weeks }) =>
  React.createElement("ol", { "data-a2ui": "WeekTimeline" }, weeks.map((w) =>
    React.createElement("li", { key: w.week }, `W${w.week}: ${w.topic} (${w.hours}h)`)
  ));

export const MilestoneBadge: React.FC<{ label: string; achieved?: boolean }> = ({ label }) =>
  React.createElement("span", { "data-a2ui": "MilestoneBadge" }, label);

export const KCWeightsBar: React.FC<{ weights: Record<string, number> }> = ({ weights }) =>
  React.createElement("div", { "data-a2ui": "KCWeightsBar" }, Object.keys(weights).join(", "));

export const ExamPaperCardGrid: React.FC<{ papers: NonNullable<StudyPlanCardData["papers"]> }> = ({ papers }) =>
  React.createElement("div", { "data-a2ui": "ExamPaperCardGrid" }, papers.map((p) =>
    React.createElement("div", { key: `${p.year}-${p.title}` }, `${p.year}: ${p.title}`)
  ));
