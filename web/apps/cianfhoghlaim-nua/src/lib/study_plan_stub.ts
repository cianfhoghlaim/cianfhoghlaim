/**
 * Study Plan API client helper for cianfhoghlaim-nua.
 *
 * Fetches live syllabus study plans from `POST /api/planner/study-plan` on the
 * Hono API gateway and degrades gracefully to deterministic offline fallback
 * syllabus schedules when the Hono gateway is unreachable in offline/test mode.
 */

import type {
  ExamPaperCardData,
  StudyPlanCardData,
  StudyPlanCardKCWeight,
  StudyPlanCardWeek,
} from "@cianfhoghlaim/a2ui";

export interface StudyPlanClientRequest {
  user_id?: string;
  trace_id?: string;
  lo_codes?: string[];
  target_date?: string;
  duration_weeks?: number;
  dialect?: string;
  language?: string;
}

export interface StudyPlanClientResponse extends StudyPlanCardData {
  subject: string;
  dialect: string | null;
  language: string;
  duration_weeks: number;
  total_study_hours: number;
  weeks_plan: StudyPlanCardWeek[];
  milestones: Array<Record<string, unknown>>;
  kc_weights: StudyPlanCardKCWeight[];
  recommended_past_papers: ExamPaperCardData[];
  user_id: string | undefined;
  langfuse_trace_id: string;
  phase: "live_hono_planner" | "offline_fallback";
}

const SUBJECT_THEMES: Record<string, readonly string[]> = {
  english: [
    "Paper 1: Language of Persuasion, Argument, Narration & Aesthetic Composition",
    "Paper 2 Single Text: Shakespearean Tragedy & Character Staging",
    "Comparative Study: Cultural Context, Literary Genre & General Vision/Viewpoint",
    "Prescribed Higher Poetry & Unseen Critical Appreciation",
  ],
  english_literature: [
    "CCEA Study of Shakespeare & Pre-1900 Drama",
    "CCEA Study of Poetry (Anthology & Unseen Poetic Form)",
    "CCEA Study of Prose & 20th/21st-Century Irish/British Fiction",
    "Comparative Thematic Essay & Critical Contexts",
  ],
  english_language: [
    "CCEA Writing for Purpose and Audience & Non-Fiction Reading",
    "Spoken Language, Multimodal Media & Linguistic Analysis",
    "Personal/Creative Writing & Literary Non-Fiction",
    "Timed Examination Technique & Mark-Scheme Precision",
  ],
  chemistry: [
    "Atomic Structure & Periodic Trends",
    "Chemical Bonding & Intermolecular Forces",
    "Stoichiometry & Volumetric Titration",
    "Thermochemistry & Chemical Equilibrium",
  ],
  mathematics: [
    "Number Systems, Indices & Complex Numbers",
    "Algebraic Functions & Polynomials",
    "Differential & Integral Calculus",
    "Probability, Statistics & Trigonometry",
  ],
  gaeilge: [
    "Léamhthuiscint & Ceapadóireacht",
    "Filíocht & Prós Ainmnithe",
    "Gramadach & Nathanna Cainte",
    "Scrúdú Béil & Sraith Pictiúr",
  ],
  computer_science: [
    "Computational Thinking & Algorithms",
    "Python Data Structures & Abstraction",
    "Embedded Systems & Computer Architecture",
    "Modelling, Databases & Ethics in Computing",
  ],
};

const DEFAULT_WEEKS = 12;

export function buildOfflineStudyPlanFallback(
  subject: string,
  params: StudyPlanClientRequest = {},
): StudyPlanClientResponse {
  const subjectSlug = subject.toLowerCase();
  const duration = Math.max(
    1,
    Math.min(52, params.duration_weeks ?? DEFAULT_WEEKS),
  );
  const isGaeilge = subjectSlug === "gaeilge";
  const themes = SUBJECT_THEMES[subjectSlug] ?? SUBJECT_THEMES.chemistry ?? [
    "Core Syllabus Foundations",
  ];

  const weeks_plan: StudyPlanCardWeek[] = Array.from(
    { length: duration },
    (_, i) => {
      const week = i + 1;
      const cycleTheme = themes[i % themes.length] ?? "Core Syllabus Foundations";
      return {
        week_number: week,
        theme: {
          text_en: `Week ${week}: ${cycleTheme}`,
          text_ga: isGaeilge ? `Seachtain ${week}: ${cycleTheme}` : null,
        },
        marking_scheme_focus: [
          "PCLM-1: Concept Mastery",
          "PCLM-2: Past Paper Application",
        ],
        estimated_hours: 4.5,
        lo_codes: (params.lo_codes ?? [`${subjectSlug.toUpperCase()}-LO-${week}`]).slice(
          0,
          Math.min(3, week),
        ),
        recommended_past_papers: [],
      };
    },
  );

  return {
    subject: subjectSlug,
    dialect: isGaeilge ? (params.dialect ?? "standard") : null,
    language: params.language ?? (isGaeilge ? "en_and_ga" : "en"),
    duration_weeks: duration,
    total_study_hours: duration * 4.5,
    weeks_plan,
    milestones: [
      { week: Math.ceil(duration / 2), label: "Mid-block timed paper checkpoint" },
      { week: duration, label: "Full SEC marking-scheme mock review" },
    ],
    kc_weights: [
      { competency: "communicating", weight: 0.2 },
      { competency: "information_processing", weight: 0.25 },
      { competency: "critical_creative", weight: 0.25 },
      { competency: "personal_effectiveness", weight: 0.15 },
      { competency: "working_with_others", weight: 0.15 },
    ],
    recommended_past_papers: [
      {
        year: 2025,
        title: `${subjectSlug.replace(/_/g, " ").toUpperCase()} Higher Level Paper 1`,
      },
      {
        year: 2024,
        title: `${subjectSlug.replace(/_/g, " ").toUpperCase()} Higher Level Marking Scheme`,
      },
    ],
    user_id: params.user_id,
    langfuse_trace_id:
      params.trace_id ?? `offline-fallback-${subjectSlug}-${Date.now()}`,
    phase: "offline_fallback",
  };
}

export async function fetchStudyPlan(
  subject: string,
  params: StudyPlanClientRequest = {},
  honoApiBase?: string,
): Promise<StudyPlanClientResponse> {
  const resolvedBase = (
    honoApiBase ??
    import.meta.env?.VITE_HONO_API_URL ??
    ""
  ).replace(/\/$/, "");

  try {
    const response = await fetch(`${resolvedBase}/api/planner/study-plan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        subject,
        ...params,
      }),
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status} ${response.statusText}`);
    }

    const payload = (await response.json()) as Partial<StudyPlanClientResponse>;
    if (!payload || typeof payload !== "object" || !payload.subject) {
      return buildOfflineStudyPlanFallback(subject, params);
    }

    const fallback = buildOfflineStudyPlanFallback(subject, params);
    return {
      ...fallback,
      ...payload,
      subject: payload.subject ?? fallback.subject,
      weeks_plan: Array.isArray(payload.weeks_plan)
        ? payload.weeks_plan
        : fallback.weeks_plan,
      kc_weights: Array.isArray(payload.kc_weights)
        ? payload.kc_weights
        : fallback.kc_weights,
      recommended_past_papers: Array.isArray(payload.recommended_past_papers)
        ? payload.recommended_past_papers
        : fallback.recommended_past_papers,
      phase: "live_hono_planner",
    };
  } catch {
    return buildOfflineStudyPlanFallback(subject, params);
  }
}

/** Backwards-compatible alias for offline fallback builders. */
export const studyPlanStubResponse = buildOfflineStudyPlanFallback;

export default fetchStudyPlan;
