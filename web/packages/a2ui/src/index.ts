/**
 * @cianfhoghlaim/a2ui — Canonical AG-UI 1.0 & British Isles Education Surface Catalog
 * Covers all 8 British Isles subnations (ie, eng, ni, sct, wls, im, je, gg) across Primary & Secondary,
 * with first-class Northern Ireland (CCEA KS3, GCSE, GCE A-Level) & Republic of Ireland (JC, TY, LC) stages.
 */
import * as React from "react";

export type BritishIslesSlug = "ie" | "eng" | "ni" | "sct" | "wls" | "im" | "je" | "gg";

export interface StageDescriptor {
  id: string;
  subnation: BritishIslesSlug;
  phase: "early_years" | "primary" | "lower_secondary" | "transition_year" | "upper_secondary";
  title: string;
  vernacularTitle?: string;
  languages: string[];
}

export const DEFAULT_BRITISH_ISLES_STAGES: StageDescriptor[] = [
  { id: "ie-jc", subnation: "ie", phase: "lower_secondary", title: "ROI Junior Cycle (NCCA / SEC)", vernacularTitle: "An tSraith Shóisearach", languages: ["en", "ga"] },
  { id: "ie-ty", subnation: "ie", phase: "transition_year", title: "ROI Transition Year (Senior Cycle Y4)", vernacularTitle: "An Idirbhliain", languages: ["en", "ga"] },
  { id: "ie-lc", subnation: "ie", phase: "upper_secondary", title: "ROI Leaving Certificate (NCCA / SEC)", vernacularTitle: "An Ardteistiméireacht", languages: ["en", "ga"] },
  { id: "ni-ks3", subnation: "ni", phase: "lower_secondary", title: "NI Key Stage 3 (CCEA Years 8–10)", vernacularTitle: "Eochairchéim 3 TÉ", languages: ["en", "ga", "uls"] },
  { id: "ni-gcse", subnation: "ni", phase: "upper_secondary", title: "NI CCEA GCSE (Key Stage 4)", languages: ["en", "ga", "uls"] },
  { id: "ni-alevel", subnation: "ni", phase: "upper_secondary", title: "NI CCEA GCE AS & A-Level (Post-16)", languages: ["en", "ga"] },
  { id: "eng-ks3", subnation: "eng", phase: "lower_secondary", title: "England Key Stage 3 (Years 7–9)", languages: ["en"] },
  { id: "eng-gcse-alevel", subnation: "eng", phase: "upper_secondary", title: "England GCSE & GCE A-Level (AQA/OCR/Edexcel)", languages: ["en"] },
  { id: "sct-sqa", subnation: "sct", phase: "upper_secondary", title: "Scotland CfE & SQA (Nat 5 / Higher / Adv. Higher)", vernacularTitle: "Foghlam Alba", languages: ["en", "gd", "sco"] },
  { id: "wls-cfw", subnation: "wls", phase: "lower_secondary", title: "Curriculum for Wales & WJEC TGAU / Safon Uwch", vernacularTitle: "Cwricwlwm i Gymru", languages: ["en", "cy"] },
  { id: "im-desc", subnation: "im", phase: "upper_secondary", title: "Isle of Man DESC Curriculum & Bunscoill Ghaelgagh", vernacularTitle: "Ynsee Ellan Vannin", languages: ["en", "gv"] },
  { id: "je-curriculum", subnation: "je", phase: "upper_secondary", title: "Jersey Curriculum, GCSE & Highlands Post-16", vernacularTitle: "Êducâtion en Jèrri", languages: ["en", "fr-JE", "fr"] },
  { id: "gg-curriculum", subnation: "gg", phase: "upper_secondary", title: "Bailiwick of Guernsey Curriculum & Sixth Form Centre", vernacularTitle: "Éducation en Guernési", languages: ["en", "fr-GG", "fr"] },
  { id: "ie-primary", subnation: "ie", phase: "primary", title: "ROI Primary Curriculum (JI–6th)", vernacularTitle: "Curaclam na Bunscoile", languages: ["en", "ga"] },
];

export interface SubjectCardData {
  slug: string;
  title?: string;
  titleLocal?: string;
  display_name?: string;
  display_name_ga?: string;
  subnation?: BritishIslesSlug;
  jurisdiction?: string;
  stage?: string;
  board?: string;
  languages?: string[];
  ncca_code?: string;
  lo_codes_count?: number;
  past_papers_count?: number;
  marking_schemes_count?: number;
  colour?: string;
  href?: string;
}

export interface ExamPaperCardData {
  year: number;
  title: string;
  url?: string;
}

export interface StudyPlanCardWeek {
  week?: number;
  week_number?: number;
  topic?: string;
  theme?: { text_en: string; text_ga?: string | null };
  marking_scheme_focus?: string[];
  hours?: number;
  estimated_hours?: number;
  lo_codes?: string[];
  completed?: boolean;
  recommended_past_papers?: Array<Record<string, unknown>>;
}

export interface StudyPlanCardKCWeight {
  competency: string;
  weight: number;
}

export interface StudyPlanCardData {
  subject: string;
  dialect?: string | null;
  subnation?: BritishIslesSlug;
  stage?: string;
  language?: string;
  targetGrade?: string;
  duration_weeks?: number;
  total_study_hours?: number;
  weeks?: Array<{ week: number; topic: string; hours: number; completed?: boolean }>;
  weeks_plan?: StudyPlanCardWeek[];
  kcWeights?: Record<string, number>;
  kc_weights?: StudyPlanCardKCWeight[];
  papers?: ExamPaperCardData[];
  recommended_past_papers?: ExamPaperCardData[];
  langfuse_trace_id?: string;
  phase?: string;
}

export interface A2UICatalog {
  version: string;
  components: string[];
}

export function createCatalog(): A2UICatalog {
  return {
    version: "1.0.0",
    components: [
      "StageOverview",
      "SubjectCardGrid",
      "CurriculumCompare",
      "StudyPlanCard",
      "WeekTimeline",
      "MilestoneBadge",
      "KCWeightsBar",
      "ExamPaperCardGrid",
    ],
  };
}

export const StageOverview: React.FC<{
  stages?: StageDescriptor[];
  selectedStage?: string;
  onSelectStage?: (stageId: string) => void;
}> = ({ stages = DEFAULT_BRITISH_ISLES_STAGES, selectedStage, onSelectStage }) =>
  React.createElement(
    "section",
    {
      "data-a2ui": "StageOverview",
      className: "rounded-xl border border-slate-200 bg-white p-3 shadow-xs",
    },
    React.createElement(
      "div",
      { className: "mb-2 flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-slate-500" },
      React.createElement("span", null, "British Isles Education Stages (NI CCEA & ROI NCCA/SEC Priority)"),
      selectedStage ? React.createElement("span", { className: "text-indigo-600" }, `Active: ${selectedStage}`) : null,
    ),
    React.createElement(
      "div",
      { className: "flex flex-wrap gap-1.5" },
      stages.map((s) => {
        const active = selectedStage === s.id;
        const badgeColor =
          s.subnation === "ie"
            ? active
              ? "border-emerald-600 bg-emerald-50 text-emerald-800 font-semibold"
              : "border-emerald-200 bg-emerald-50/40 text-slate-700 hover:bg-emerald-50"
            : s.subnation === "ni"
              ? active
                ? "border-indigo-600 bg-indigo-50 text-indigo-800 font-semibold"
                : "border-indigo-200 bg-indigo-50/40 text-slate-700 hover:bg-indigo-50"
              : active
                ? "border-slate-700 bg-slate-100 text-slate-900 font-semibold"
                : "border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100";
        return React.createElement(
          "button",
          {
            key: s.id,
            type: "button",
            onClick: onSelectStage ? () => onSelectStage(s.id) : undefined,
            className: `rounded-lg border px-2.5 py-1 text-xs transition ${badgeColor}`,
          },
          `${s.subnation.toUpperCase()} · ${s.title}`,
        );
      }),
    ),
  );

export const SubjectCardGrid: React.FC<{
  subjects: SubjectCardData[];
  onSelect?: (subject: SubjectCardData) => void;
}> = ({ subjects, onSelect }) =>
  React.createElement(
    "div",
    {
      "data-a2ui": "SubjectCardGrid",
      className: "grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3",
    },
    subjects.map((s) => {
      const label = s.display_name ?? s.title ?? s.slug;
      const localLabel = s.display_name_ga ?? s.titleLocal;
      const jur = (s.jurisdiction ?? s.subnation ?? "ie").toUpperCase();
      const accent = s.colour ?? (jur.includes("NI") || jur.includes("NORTHERN") ? "#4f46e5" : "#059669");
      return React.createElement(
        "article",
        {
          key: `${jur}-${s.stage}-${s.slug}-${s.ncca_code ?? ""}`,
          onClick: onSelect ? () => onSelect(s) : undefined,
          style: { borderTopColor: accent, borderTopWidth: "4px" },
          className:
            "flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-xs transition " +
            (onSelect ? "cursor-pointer hover:-translate-y-0.5 hover:shadow-md" : ""),
        },
        React.createElement(
          "div",
          null,
          React.createElement(
            "div",
            { className: "flex items-center justify-between gap-2 text-xs text-slate-500" },
            React.createElement(
              "span",
              { className: "rounded bg-slate-100 px-2 py-0.5 font-medium text-slate-700" },
              `${jur.replace("REPUBLIC_OF_IRELAND", "ROI").replace("NORTHERN_IRELAND", "NI")} · ${(s.stage ?? "general").replace(/_/g, " ").toUpperCase()}`,
            ),
            s.ncca_code
              ? React.createElement("code", { className: "text-[11px] text-slate-500" }, s.ncca_code)
              : s.board && s.board !== "none"
                ? React.createElement("span", { className: "font-semibold uppercase text-indigo-600" }, s.board)
                : null,
          ),
          React.createElement("h3", { className: "mt-2 text-base font-bold text-slate-900" }, label),
          localLabel
            ? React.createElement("p", { className: "text-xs italic text-slate-500" }, localLabel)
            : null,
        ),
        React.createElement(
          "div",
          { className: "mt-3 flex flex-wrap gap-2 border-t border-slate-100 pt-2 text-xs text-slate-600" },
          s.lo_codes_count !== undefined
            ? React.createElement("span", null, `${s.lo_codes_count} LOs`)
            : null,
          s.past_papers_count !== undefined
            ? React.createElement("span", null, `· ${s.past_papers_count} Papers`)
            : null,
          s.marking_schemes_count !== undefined
            ? React.createElement("span", null, `· ${s.marking_schemes_count} Schemes`)
            : null,
          s.lo_codes_count === undefined
            ? React.createElement("span", { className: "text-indigo-600 font-medium" }, "Explore specification & papers →")
            : null,
        ),
      );
    }),
  );

export interface CurriculumCompareItem {
  title: string;
  nation: string;
  level: string;
  subject: string;
  learningOutcomes: string[];
}

export const CurriculumCompare: React.FC<{
  componentId?: string;
  title: string;
  items: CurriculumCompareItem[];
  similarities?: string[];
  differences?: string[];
}> = ({ componentId, title, items, similarities = [], differences = [] }) =>
  React.createElement(
    "div",
    {
      "data-a2ui": "CurriculumCompare",
      id: componentId,
      className: "rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4",
    },
    React.createElement("h3", { className: "text-lg font-bold text-slate-900" }, title),
    React.createElement(
      "div",
      { className: "grid grid-cols-1 gap-4 md:grid-cols-2" },
      items.map((item, idx) =>
        React.createElement(
          "div",
          { key: `${item.nation}-${idx}`, className: "rounded-lg border border-slate-200 bg-slate-50 p-4" },
          React.createElement(
            "div",
            { className: "text-xs font-semibold uppercase tracking-wide text-indigo-600" },
            `${item.nation} · ${item.level}`,
          ),
          React.createElement("h4", { className: "mt-1 text-sm font-bold text-slate-900" }, item.title),
          React.createElement(
            "ul",
            { className: "mt-2 space-y-1 text-xs text-slate-700 list-disc pl-4" },
            item.learningOutcomes.map((lo, j) => React.createElement("li", { key: j }, lo)),
          ),
        ),
      ),
    ),
    (similarities.length > 0 || differences.length > 0)
      ? React.createElement(
          "div",
          { className: "grid grid-cols-1 gap-4 border-t border-slate-100 pt-3 md:grid-cols-2 text-xs" },
          React.createElement(
            "div",
            null,
            React.createElement("div", { className: "font-semibold text-emerald-700" }, "Cross-Border Convergences"),
            React.createElement(
              "ul",
              { className: "mt-1 space-y-1 text-slate-600 list-disc pl-4" },
              similarities.map((sim, i) => React.createElement("li", { key: i }, sim)),
            ),
          ),
          React.createElement(
            "div",
            null,
            React.createElement("div", { className: "font-semibold text-amber-700" }, "Assessment & Structural Distinctions"),
            React.createElement(
              "ul",
              { className: "mt-1 space-y-1 text-slate-600 list-disc pl-4" },
              differences.map((diff, i) => React.createElement("li", { key: i }, diff)),
            ),
          ),
        )
      : null,
  );

export const StudyPlanCard: React.FC<{
  plan?: StudyPlanCardData | null;
  data?: StudyPlanCardData | null;
  loading?: boolean;
  error?: string | null;
  onRequestPlan?: () => void;
}> = ({ plan, data, loading, error, onRequestPlan }) => {
  const resolved = data ?? plan ?? null;
  if (loading) {
    return React.createElement(
      "div",
      { className: "rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-600" },
      "Generating personalized NI / ROI study plan…",
    );
  }
  if (error) {
    return React.createElement(
      "div",
      { className: "rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700" },
      `Study plan error: ${error}`,
    );
  }
  if (!resolved) {
    return React.createElement(
      "div",
      { className: "rounded-xl border border-slate-200 bg-white p-5 space-y-3" },
      React.createElement("p", { className: "text-sm font-semibold text-slate-900" }, "Ready to generate your 12-week syllabus & past-paper plan"),
      onRequestPlan
        ? React.createElement(
            "button",
            {
              type: "button",
              onClick: onRequestPlan,
              className: "rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700",
            },
            "Generate 12-Week Study Plan",
          )
        : null,
    );
  }
  const weeksList = resolved.weeks_plan ?? resolved.weeks ?? [];
  return React.createElement(
    "div",
    { "data-a2ui": "StudyPlanCard", className: "rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-3" },
    React.createElement(
      "div",
      { className: "flex items-center justify-between" },
      React.createElement("h3", { className: "text-lg font-bold text-slate-900 capitalize" }, `${resolved.subject.replace(/_/g, " ")} Study Plan`),
      React.createElement(
        "span",
        { className: "rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700" },
        `${resolved.duration_weeks ?? weeksList.length} weeks · ${resolved.total_study_hours ?? weeksList.length * 4.5}h`,
      ),
    ),
    React.createElement(WeekTimeline, { weeks: weeksList }),
  );
};

export const WeekTimeline: React.FC<{
  weeks: StudyPlanCardWeek[];
  onSelectWeek?: (weekNumber: number) => void;
}> = ({ weeks, onSelectWeek }) =>
  React.createElement(
    "ol",
    { "data-a2ui": "WeekTimeline", className: "grid grid-cols-1 gap-2 sm:grid-cols-2 text-sm text-slate-700" },
    weeks.map((w, idx) => {
      const num = w.week_number ?? w.week ?? idx + 1;
      const label = w.theme?.text_en ?? w.topic ?? `Week ${num}`;
      const hrs = w.estimated_hours ?? w.hours ?? 4.5;
      return React.createElement(
        "li",
        {
          key: num,
          onClick: onSelectWeek ? () => onSelectWeek(num) : undefined,
          className: "flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2",
        },
        React.createElement("span", { className: "font-medium text-slate-800" }, label),
        React.createElement("span", { className: "text-xs font-medium text-slate-500" }, `${hrs}h`),
      );
    }),
  );

export const MilestoneBadge: React.FC<{ label: string; achieved?: boolean }> = ({ label, achieved }) =>
  React.createElement(
    "span",
    {
      "data-a2ui": "MilestoneBadge",
      className: `inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${achieved ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-700"}`,
    },
    label,
  );

export const KCWeightsBar: React.FC<{
  weights?: Record<string, number>;
  items?: StudyPlanCardKCWeight[];
  title?: string;
}> = ({ weights, items, title }) => {
  const entries: Array<[string, number]> = items
    ? items.map((it) => [it.competency, it.weight])
    : Object.entries(weights ?? {});
  return React.createElement(
    "div",
    { "data-a2ui": "KCWeightsBar", className: "space-y-2" },
    title ? React.createElement("div", { className: "text-sm font-semibold text-slate-800" }, title) : null,
    React.createElement(
      "div",
      { className: "flex flex-wrap gap-2 text-xs" },
      entries.map(([k, v]) =>
        React.createElement("span", { key: k, className: "rounded bg-indigo-50 px-2.5 py-1 font-medium text-indigo-700" }, `${k.replace(/_/g, " ")}: ${Math.round(v * 100)}%`),
      ),
    ),
  );
};

export type ExamPaperCardProps = { paper: ExamPaperCardData };
export type ExamPaperCardGridProps = { papers: ExamPaperCardData[] };
export type KCCompetencySlug = string;
export type KCWeightsBarItem = StudyPlanCardKCWeight;
export type KCWeightsBarProps = { weights?: Record<string, number>; items?: StudyPlanCardKCWeight[]; title?: string };
export interface MarksBreakdownTableRow {
  section: string;
  marks: number;
  notes?: string;
}
export type MarksBreakdownTableProps = { rows: MarksBreakdownTableRow[]; title?: string };
export type MilestoneAssessmentType = string;
export type MilestoneBadgeItem = { label: string; achieved?: boolean };
export type MilestoneBadgeProps = { label: string; achieved?: boolean };
export type StageOverviewStage = StageDescriptor;
export type StageSlug = string;
export type StageOverviewProps = {
  stages?: StageDescriptor[];
  selectedStage?: string;
  onSelectStage?: (stageId: string) => void;
};
export type StudyPlanCardProps = {
  plan?: StudyPlanCardData | null;
  data?: StudyPlanCardData | null;
  loading?: boolean;
  error?: string | null;
  onRequestPlan?: () => void;
};
export type SubjectStage = string;
export type SubjectCardProps = { subject: SubjectCardData; onSelect?: (subject: SubjectCardData) => void };
export type SubjectCardGridProps = { subjects: SubjectCardData[]; onSelect?: (subject: SubjectCardData) => void };
export type WeekTimelineWeek = StudyPlanCardWeek;
export type WeekTimelineProps = { weeks: StudyPlanCardWeek[]; onSelectWeek?: (weekNumber: number) => void };

export const ExamPaperCard: React.FC<ExamPaperCardProps> = ({ paper }) =>
  React.createElement(ExamPaperCardGrid, { papers: [paper] });

export const SubjectCard: React.FC<SubjectCardProps> = ({ subject, onSelect }) =>
  React.createElement(SubjectCardGrid, { subjects: [subject], onSelect });

export const MarksBreakdownTable: React.FC<MarksBreakdownTableProps> = ({ rows, title }) =>
  React.createElement(
    "div",
    { "data-a2ui": "MarksBreakdownTable", className: "rounded-xl border border-slate-200 bg-white p-4 text-xs" },
    title ? React.createElement("div", { className: "mb-2 font-bold text-slate-900" }, title) : null,
    rows.map((r, i) =>
      React.createElement(
        "div",
        { key: i, className: "flex justify-between border-b border-slate-100 py-1" },
        React.createElement("span", null, r.section),
        React.createElement("span", { className: "font-semibold" }, `${r.marks} marks`),
      ),
    ),
  );

export const ExamPaperCardGrid: React.FC<ExamPaperCardGridProps> = ({ papers }) =>
  React.createElement(
    "div",
    { "data-a2ui": "ExamPaperCardGrid", className: "grid grid-cols-1 gap-2 sm:grid-cols-2" },
    papers.map((p) =>
      React.createElement(
        "a",
        {
          key: `${p.year}-${p.title}`,
          href: p.url ?? "#",
          target: "_blank",
          rel: "noreferrer",
          className: "rounded-lg border border-slate-200 bg-white p-3 text-sm font-medium text-slate-800 hover:border-indigo-400",
        },
        `${p.year}: ${p.title}`,
      ),
    ),
  );

export {
  OralStudyPlayer,
  type OralStudyPlayerData,
  type OralStudyPlayerProps,
  type OralStudySegmentData,
} from "./components/OralStudyPlayer";

export {
  AgentComponent,
  AgentSlots,
  AgentSlotsProvider,
  Chart,
  CiPdfLibraryPanel,
  CurriculumCard,
  DEFAULT_MATHEMATICS_ASSETS,
  DataTable,
  InlineAgentSlot,
  LearningOutcome,
  MarimoEmbed,
  ProgressIndicator,
  SearchResults,
  StatusCard,
  TranslationResult,
  TranslationToggle,
  getRegisteredComponents,
  isComponentRegistered,
  registerComponent,
  useAgentSlots,
  type AgentComponentProps,
  type CiPdfLibraryPanelProps,
  type GenerativeUIEvent,
  type MarimoEmbedProps,
  type PdfAssetRef,
  type PdfSignedUrl,
  type RenderedComponent,
  type TranslationToggleProps,
} from "./rescued";
