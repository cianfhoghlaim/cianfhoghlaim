/**
 * scripts/schema-codegen/index.ts
 *
 * The canonical orchestrator for the schema-driven codegen pipeline
 * (per the 2026-08-13-web-monorepo-consolidation-and-agent-integration-v1
 * change, Phase O).
 *
 * Calls the 5 sub-generators in dependency order:
 *
 *   1. pydantic-to-zod.ts       — exports Pydantic v2 JSON Schemas -> Zod v4
 *   2. convex-from-zod.ts      — Zod → Convex validator generator
 *   3. copilotkit-actions.ts   — Zod → CopilotKit action registry generator
 *   4. ag-ui-types.ts          — Zod → AG-UI event type generator
 *   5. per-subject-routes.ts   — Per-subject route generator
 *
 * The pipeline is idempotent — running it twice on the same input
 * produces byte-identical output.
 *
 * Usage:
 *   bun run scripts/schema-codegen/index.ts               # default: all 5 steps
 *   bun run scripts/schema-codegen/index.ts --step <1-5>  # run a single step
 *   bun run scripts/schema-codegen/index.ts --subject mathematics  # limit to one subject
 *   bun run scripts/schema-codegen/index.ts --domain ciandlithe    # emit Zod + AG-UI types for ciandlithe vault schemas
 *   bun run scripts/schema-codegen/index.ts --dry-run     # preview only
 *   bun run scripts/schema-codegen/index.ts --help
 *
 * Reference:
 *   openspec/changes/2026-08-13-web-monorepo-consolidation-and-agent-integration-v1/
 *   specs/schema-driven-codegen/spec.md
 */

import * as path from "node:path";
import * as fs from "node:fs/promises";

import { runPydanticToZod } from "./pydantic-to-zod";
import { runConvexFromZod } from "./convex-from-zod";
import { runCopilotKitActions } from "./copilotkit-actions";
import { runAgUiTypes } from "./ag-ui-types";
import { runPerSubjectRoutes } from "./per-subject-routes";

// =============================================================================
// CLI arg parsing
// =============================================================================

interface CliArgs {
  repoRoot: string;
  domain: "education" | "ciandlithe";
  step: number | "all";
  subject: string | null;
  stage: string | null;
  dryRun: boolean;
  help: boolean;
}

function parseArgs(argv: readonly string[]): CliArgs {
  const args: CliArgs = {
    repoRoot: process.cwd(),
    domain: "education",
    step: "all",
    subject: null,
    stage: null,
    dryRun: false,
    help: false,
  };

  for (let i = 2; i < argv.length; i++) {
    const arg = argv[i];
    switch (arg) {
      case "--help":
      case "-h":
        args.help = true;
        break;
      case "--dry-run":
        args.dryRun = true;
        break;
      case "--domain": {
        const d = argv[++i];
        if (d !== "education" && d !== "ciandlithe") {
          throw new Error(`--domain must be "education" or "ciandlithe", got ${d}`);
        }
        args.domain = d;
        break;
      }
      case "--step": {
        const n = Number(argv[++i]);
        if (!Number.isFinite(n) || n < 1 || n > 5) {
          throw new Error(`--step must be 1-5, got ${argv[i]}`);
        }
        args.step = n;
        break;
      }
      case "--subject":
        args.subject = argv[++i] ?? null;
        break;
      case "--stage":
        args.stage = argv[++i] ?? null;
        break;
      case "--root":
        args.repoRoot = path.resolve(argv[++i] ?? ".");
        break;
      default:
        throw new Error(`Unknown arg: ${arg}`);
    }
  }
  return args;
}

function printHelp(): void {
  console.log("schema-codegen — the Pydantic v2 -> JSON Schema -> Zod v4 -> Convex -> CopilotKit -> AG-UI pipeline");

  console.log("");

  console.log("Usage:");
  console.log("  bun run scripts/schema-codegen/index.ts                       # default: all 5 steps");
  console.log("  bun run scripts/schema-codegen/index.ts --step <1-5>          # run a single step");
  console.log("  bun run scripts/schema-codegen/index.ts --subject mathematics  # limit to one subject");
  console.log("  bun run scripts/schema-codegen/index.ts --stage lc             # limit to one stage");
  console.log("  bun run scripts/schema-codegen/index.ts --domain ciandlithe    # emit Zod + AG-UI types for ciandlithe vault schemas");
  console.log("  bun run scripts/schema-codegen/index.ts --dry-run             # preview only");
  console.log("  bun run scripts/schema-codegen/index.ts --help");

  console.log("");

  console.log("Steps (run in dependency order):");
  console.log("  1. pydantic-to-zod       — exports Pydantic v2 JSON Schemas -> Zod v4");
  console.log("  2. convex-from-zod      — Zod → Convex table validator generator");
  console.log("  3. copilotkit-actions   — Zod → CopilotKit useCopilotAction registry generator");
  console.log("  4. ag-ui-types          — Zod → AG-UI 17-event-type generator");
  console.log("  5. per-subject-routes   — Per-subject TanStack Start route generator");

  console.log("");

  console.log("Reference:");
  console.log("  openspec/changes/2026-08-13-web-monorepo-consolidation-and-agent-integration-v1/");
  console.log("  specs/schema-driven-codegen/spec.md");
}

// =============================================================================
// The 60 subject × 4-stage matrix (the canonical coverage table)
// =============================================================================

export type Stage = "lc" | "jc" | "gcse" | "a-level";

export interface SubjectRow {
  stage: Stage;
  subject: string;
  display_name: string;
  ncca_code: string;
  languages: ReadonlyArray<"en" | "ga">;
}

const SUBJECT_MATRIX: ReadonlyArray<SubjectRow> = [
  // 14 LC subjects
  { stage: "lc", subject: "mathematics",      display_name: "Mathematics",      ncca_code: "LC-MATH-LO", languages: ["en", "ga"] },
  { stage: "lc", subject: "chemistry",        display_name: "Chemistry",        ncca_code: "LC-CHEM-LO", languages: ["en", "ga"] },
  { stage: "lc", subject: "physics",         display_name: "Physics",         ncca_code: "LC-PHYS-LO", languages: ["en", "ga"] },
  { stage: "lc", subject: "biology",         display_name: "Biology",         ncca_code: "LC-BIO-LO",  languages: ["en", "ga"] },
  { stage: "lc", subject: "english",         display_name: "English",         ncca_code: "LC-ENGL-LO", languages: ["en", "ga"] },
  { stage: "lc", subject: "gaeilge",         display_name: "Gaeilge",         ncca_code: "LC-GAEL-LO", languages: ["ga"] },
  { stage: "lc", subject: "french",          display_name: "French",          ncca_code: "LC-FREN-LO", languages: ["en", "ga"] },
  { stage: "lc", subject: "history",         display_name: "History",         ncca_code: "LC-HIST-LO", languages: ["en", "ga"] },
  { stage: "lc", subject: "geography",       display_name: "Geography",       ncca_code: "LC-GEOG-LO", languages: ["en", "ga"] },
  { stage: "lc", subject: "business",        display_name: "Business",        ncca_code: "LC-BUS-LO",  languages: ["en", "ga"] },
  { stage: "lc", subject: "accounting",      display_name: "Accounting",      ncca_code: "LC-ACCT-LO", languages: ["en", "ga"] },
  { stage: "lc", subject: "art",             display_name: "Art",             ncca_code: "LC-ART-LO",  languages: ["en", "ga"] },
  { stage: "lc", subject: "music",           display_name: "Music",           ncca_code: "LC-MUS-LO",  languages: ["en", "ga"] },
  { stage: "lc", subject: "computer_science",display_name:"Computer Science",ncca_code: "LC-COMP-LO", languages: ["en", "ga"] },
  // 8 JC subjects
  { stage: "jc", subject: "mathematics",      display_name: "Mathematics",     ncca_code: "JC-MATH-LO", languages: ["en", "ga"] },
  { stage: "jc", subject: "english",         display_name: "English",         ncca_code: "JC-ENGL-LO", languages: ["en", "ga"] },
  { stage: "jc", subject: "gaeilge",         display_name: "Gaeilge",         ncca_code: "JC-GAEL-LO", languages: ["ga"] },
  { stage: "jc", subject: "science",         display_name: "Science",         ncca_code: "JC-SCI-LO",  languages: ["en", "ga"] },
  { stage: "jc", subject: "history",         display_name: "History",         ncca_code: "JC-HIST-LO", languages: ["en", "ga"] },
  { stage: "jc", subject: "geography",       display_name: "Geography",       ncca_code: "JC-GEOG-LO", languages: ["en", "ga"] },
  { stage: "jc", subject: "french",          display_name: "French",          ncca_code: "JC-FREN-LO", languages: ["en", "ga"] },
  { stage: "jc", subject: "business",        display_name: "Business",        ncca_code: "JC-BUS-LO",  languages: ["en", "ga"] },
  // 9 GCSE subjects
  { stage: "gcse", subject: "mathematics",      display_name: "Mathematics",     ncca_code: "GCSE-MATH", languages: ["en"] },
  { stage: "gcse", subject: "english_literature",display_name: "English Literature", ncca_code: "GCSE-ENGLIT", languages: ["en"] },
  { stage: "gcse", subject: "english_language", display_name: "English Language", ncca_code: "GCSE-ENGLANG", languages: ["en"] },
  { stage: "gcse", subject: "biology",          display_name: "Biology",         ncca_code: "GCSE-BIO",  languages: ["en"] },
  { stage: "gcse", subject: "chemistry",        display_name: "Chemistry",       ncca_code: "GCSE-CHEM", languages: ["en"] },
  { stage: "gcse", subject: "physics",          display_name: "Physics",         ncca_code: "GCSE-PHYS", languages: ["en"] },
  { stage: "gcse", subject: "history",          display_name: "History",         ncca_code: "GCSE-HIST", languages: ["en"] },
  { stage: "gcse", subject: "geography",        display_name: "Geography",       ncca_code: "GCSE-GEOG", languages: ["en"] },
  { stage: "gcse", subject: "modern_foreign_languages", display_name: "Modern Foreign Languages", ncca_code: "GCSE-MFL", languages: ["en"] },
  // 15+ A-Level subjects (the canonical English A-Level set)
  { stage: "a-level", subject: "mathematics",            display_name: "Mathematics",          ncca_code: "AL-MATH",      languages: ["en"] },
  { stage: "a-level", subject: "further_mathematics",     display_name: "Further Mathematics",  ncca_code: "AL-FMATH",      languages: ["en"] },
  { stage: "a-level", subject: "chemistry",              display_name: "Chemistry",            ncca_code: "AL-CHEM",      languages: ["en"] },
  { stage: "a-level", subject: "biology",                display_name: "Biology",              ncca_code: "AL-BIO",       languages: ["en"] },
  { stage: "a-level", subject: "physics",                display_name: "Physics",              ncca_code: "AL-PHYS",      languages: ["en"] },
  { stage: "a-level", subject: "english_literature",     display_name: "English Literature",   ncca_code: "AL-ENGLIT",    languages: ["en"] },
  { stage: "a-level", subject: "english_language",       display_name: "English Language",     ncca_code: "AL-ENGLANG",   languages: ["en"] },
  { stage: "a-level", subject: "history",                display_name: "History",              ncca_code: "AL-HIST",      languages: ["en"] },
  { stage: "a-level", subject: "geography",              display_name: "Geography",            ncca_code: "AL-GEOG",      languages: ["en"] },
  { stage: "a-level", subject: "psychology",             display_name: "Psychology",           ncca_code: "AL-PSYCH",     languages: ["en"] },
  { stage: "a-level", subject: "economics",              display_name: "Economics",            ncca_code: "AL-ECON",      languages: ["en"] },
  { stage: "a-level", subject: "business",               display_name: "Business",             ncca_code: "AL-BUS",       languages: ["en"] },
  { stage: "a-level", subject: "politics",               display_name: "Politics",             ncca_code: "AL-POL",       languages: ["en"] },
  { stage: "a-level", subject: "sociology",              display_name: "Sociology",            ncca_code: "AL-SOC",       languages: ["en"] },
  { stage: "a-level", subject: "modern_foreign_languages",display_name:"Modern Foreign Languages",ncca_code: "AL-MFL",     languages: ["en"] },
];

export function getSubjectMatrix(): ReadonlyArray<SubjectRow> {
  return SUBJECT_MATRIX;
}

// =============================================================================
// The main orchestrator
// =============================================================================

interface StepResult {
  step: number;
  name: string;
  duration_ms: number;
  files_emitted: number;
  subjects_emitted: number;
}

export async function runAll(
  repoRoot: string,
  subjectFilter: string | null,
  stageFilter: string | null,
  dryRun: boolean,
  stepFilter: number | "all" = "all",
): Promise<StepResult[]> {
  const subjects = SUBJECT_MATRIX.filter(
    (row) =>
      (!subjectFilter || row.subject === subjectFilter) &&
      (!stageFilter || row.stage === stageFilter),
  );

  console.log(
    `schema-codegen: ${subjects.length} subject(s)` +
      (stageFilter ? ` [stage=${stageFilter}]` : "") +
      (subjectFilter ? ` [subject=${subjectFilter}]` : "") +
      (dryRun ? " [dry-run]" : ""),
  );

  const results: StepResult[] = [];

  // Step 1: Pydantic v2 -> JSON Schema -> Zod v4 (always first — feeds steps 2-5)
  if (stepFilter === "all" || stepFilter === 1) {
    const start = Date.now();
    const out = await runPydanticToZod(repoRoot, subjects, dryRun);
    results.push({
      step: 1,
      name: "pydantic-to-zod",
      duration_ms: Date.now() - start,
      files_emitted: out.length,
      subjects_emitted: subjects.length,
    });
  }

  // Step 2: Zod → Convex (depends on step 1's types)
  if (stepFilter === "all" || stepFilter === 2) {
    const start = Date.now();
    const out = await runConvexFromZod(repoRoot, subjects, dryRun);
    results.push({
      step: 2,
      name: "convex-from-zod",
      duration_ms: Date.now() - start,
      files_emitted: out.length,
      subjects_emitted: subjects.length,
    });
  }

  // Step 3: Zod → CopilotKit actions
  if (stepFilter === "all" || stepFilter === 3) {
    const start = Date.now();
    const out = await runCopilotKitActions(repoRoot, subjects, dryRun);
    results.push({
      step: 3,
      name: "copilotkit-actions",
      duration_ms: Date.now() - start,
      files_emitted: out.length,
      subjects_emitted: subjects.length,
    });
  }

  // Step 4: Zod → AG-UI types
  if (stepFilter === "all" || stepFilter === 4) {
    const start = Date.now();
    const out = await runAgUiTypes(repoRoot, subjects, dryRun);
    results.push({
      step: 4,
      name: "ag-ui-types",
      duration_ms: Date.now() - start,
      files_emitted: out.length,
      subjects_emitted: subjects.length,
    });
  }

  // Step 5: Per-subject routes
  if (stepFilter === "all" || stepFilter === 5) {
    const start = Date.now();
    const out = await runPerSubjectRoutes(repoRoot, subjects, dryRun);
    results.push({
      step: 5,
      name: "per-subject-routes",
      duration_ms: Date.now() - start,
      files_emitted: out.length,
      subjects_emitted: subjects.length,
    });
  }

  return results;
}

export function printResults(results: StepResult[]): void {
  console.log("\n=== schema-codegen results ===");
  for (const r of results) {
    console.log(
      `  step ${r.step} (${r.name.padEnd(22)}): ` +
        `${String(r.files_emitted).padStart(4)} files, ` +
        `${String(r.subjects_emitted).padStart(2)} subjects, ` +
        `${String(r.duration_ms).padStart(5)}ms`,
    );
  }
  console.log(`  total: ${results.length} steps`);
}

// =============================================================================
// Optional `--domain ciandlithe` codegen (strictly additive; never alters default)
// =============================================================================

export const CIANDLITHE_SCHEMA_SOURCE =
  "schemas_src/extractors/sruth_ciandlithe_ni_roi_civil_litigation_vault.py";

function renderCiandlitheZodTypes(): string {
  return `/**
 * Zod schemas & TypeScript types for ${CIANDLITHE_SCHEMA_SOURCE}.
 *
 * AUTO-GENERATED by scripts/schema-codegen/index.ts --domain ciandlithe.
 * DO NOT EDIT — re-run \`bun run scripts/schema-codegen/index.ts --domain ciandlithe\`.
 *
 * ZERO-EGRESS BOUNDARY:
 *   Zone-B LabelVaultExhibitZeroEgress runs exclusively on local UnslothVaultOnly (:8888).
 *   Private vault exhibits and PII MUST NEVER be sent to Convex Cloud or external APIs.
 */

import { z } from "zod";

export const JurisdictionScopeSchema = z.enum([
  "NI_PRIMARY",
  "ROI_SECONDARY",
  "CROSS_BORDER_NI_ROI",
  "UK_ENG_ANCILLARY",
]);
export type JurisdictionScope = z.infer<typeof JurisdictionScopeSchema>;

export const TrackIsolationSchema = z.enum([
  "CIVIL_PRIMARY",
  "CRIMINAL_HOLD",
  "SHARED_FACT",
]);
export type TrackIsolation = z.infer<typeof TrackIsolationSchema>;

export const PrivilegeClassSchema = z.enum([
  "NONE",
  "LEGAL_ADVICE_PRIVILEGE",
  "LITIGATION_PRIVILEGE",
  "WITHOUT_PREJUDICE",
  "PUBLIC_INTEREST_SAFETY",
]);
export type PrivilegeClass = z.infer<typeof PrivilegeClassSchema>;

export const PoIRedactionTierSchema = z.enum([
  "TIER_0_SEALED_MASTER",
  "TIER_1_CIVIL_DISCLOSURE",
  "TIER_2_COUNSEL_BRIEF",
  "TIER_3_CLOUD_SAFE_ABSTRACT",
]);
export type PoIRedactionTier = z.infer<typeof PoIRedactionTierSchema>;

export const ActorRoleSchema = z.enum([
  "CLAIMANT",
  "FORMER_CEO_DEFENDANT",
  "CORPORATE_EMPLOYER_ENTITY",
  "DANGEROUS_CRIMINAL_ASSOCIATE",
  "TREATING_CLINICIAN_EXPERT",
  "INSTITUTIONAL_OFFICER",
  "WITNESS_THIRD_PARTY",
  "LEGAL_REPRESENTATIVE",
  "LAW_ENFORCEMENT_REGULATOR",
]);
export type ActorRole = z.infer<typeof ActorRoleSchema>;

export const DisabilityHarmCausalLinkSchema = z.object({
  condition_domain: z.string(),
  pre_conduct_baseline_summary: z.string(),
  alleged_ceo_conduct_or_omission: z.string(),
  post_conduct_exacerbation_delta: z.string(),
  thin_skull_foreseeability_note: z.string(),
  supporting_span_anchors: z.array(z.string()),
  clinical_corroboration_level: z.enum([
    "CLINICAL_RECORD",
    "CONTEMPORANEOUS_REPORT",
    "SELF_REPORT_ONLY",
  ]),
});
export type DisabilityHarmCausalLink = z.infer<typeof DisabilityHarmCausalLinkSchema>;

export const ContradictionFlagSchema = z.object({
  contradiction_type: z.enum([
    "DATE_MISMATCH",
    "PRIOR_INCONSISTENT_STATEMENT",
    "METADATA_VS_ASSERTED_DATE",
    "POLICY_VS_CONDUCT",
  ]),
  statement_a_anchor: z.string(),
  statement_b_anchor: z.string(),
  analytic_explanation: z.string(),
  impeachment_value: z.enum(["HIGH", "MEDIUM", "LOW"]),
});
export type ContradictionFlag = z.infer<typeof ContradictionFlagSchema>;

export const ClaimElementMappingSchema = z.object({
  jurisdiction: JurisdictionScopeSchema,
  cause_of_action: z.enum([
    "NI_DDA_1995",
    "NI_HARASSMENT_ORDER_1997",
    "NEGLIGENCE_PERSONAL_INJURY",
    "WILKINSON_V_DOWNTON_TORT",
    "BREACH_OF_CONTRACT_IMPLIED_TRUST",
    "ROI_EQUAL_STATUS_EMPLOYMENT_EQUALITY",
    "ROI_CIVIL_LIABILITY_PI",
  ]),
  legal_element: z.enum([
    "DUTY_OR_STATUTORY_SCOPE",
    "BREACH_OR_COURSE_OF_CONDUCT",
    "CAUSATION_THIN_SKULL",
    "REMOTENESS_KNOWLEDGE",
    "QUANTIFIABLE_LOSS_DAMAGE",
  ]),
  strength_score: z.number(),
  rationale: z.string(),
  span_anchors: z.array(z.string()),
});
export type ClaimElementMapping = z.infer<typeof ClaimElementMappingSchema>;

export const VaultExhibitLabelResultSchema = z.object({
  artifact_id: z.string(),
  jurisdiction_scope: JurisdictionScopeSchema,
  track_isolation: TrackIsolationSchema,
  privilege_class: PrivilegeClassSchema,
  poi_redaction_tier: PoIRedactionTierSchema,
  safety_hold: z.boolean(),
  asserted_event_date_iso: z.string().nullable().optional(),
  actors: z.array(ActorRoleSchema),
  claim_elements: z.array(ClaimElementMappingSchema),
  disability_causal_links: z.array(DisabilityHarmCausalLinkSchema),
  contradictions: z.array(ContradictionFlagSchema),
  green_book_or_jc_bracket_hint: z.string().nullable().optional(),
  osint_ceiling_enforced: z.boolean(),
  analyst_review_required: z.boolean(),
});
export type VaultExhibitLabelResult = z.infer<typeof VaultExhibitLabelResultSchema>;
`;
}

function renderCiandlitheAgUiTypes(): string {
  return `/**
 * AG-UI protocol event types for the ciandlithe NI/ROI civil litigation domain.
 *
 * AUTO-GENERATED by scripts/schema-codegen/index.ts --domain ciandlithe.
 * DO NOT EDIT — re-run \`bun run scripts/schema-codegen/index.ts --domain ciandlithe\`.
 *
 * Source: ${CIANDLITHE_SCHEMA_SOURCE}
 */

import type { BaseEvent, RunAgentInput } from "@ag-ui/core";
import type {
  JurisdictionScope,
  TrackIsolation,
  VaultExhibitLabelResult,
} from "../zod/ciandlithe";

export type CiandlitheEventType =
  | "RUN_STARTED"
  | "RUN_FINISHED"
  | "RUN_ERROR"
  | "STEP_STARTED"
  | "STEP_FINISHED"
  | "TEXT_MESSAGE_START"
  | "TEXT_MESSAGE_CONTENT"
  | "TEXT_MESSAGE_END"
  | "TOOL_CALL_START"
  | "TOOL_CALL_ARGS"
  | "TOOL_CALL_END"
  | "TOOL_CALL_RESULT"
  | "STATE_SNAPSHOT"
  | "STATE_DELTA"
  | "MESSAGES_SNAPSHOT"
  | "RAW"
  | "CUSTOM";

export interface CiandlitheRunStarted extends BaseEvent {
  type: "RUN_STARTED";
  threadId: string;
  runId: string;
  domain: "ciandlithe";
  jurisdictionScope: JurisdictionScope;
}

export interface CiandlitheRunFinished extends BaseEvent {
  type: "RUN_FINISHED";
  threadId: string;
  runId: string;
  domain: "ciandlithe";
}

export interface CiandlitheRunError extends BaseEvent {
  type: "RUN_ERROR";
  threadId: string;
  runId: string;
  domain: "ciandlithe";
  error: string;
}

export interface CiandlitheTextMessageContent extends BaseEvent {
  type: "TEXT_MESSAGE_CONTENT";
  messageId: string;
  delta: string;
  domain: "ciandlithe";
}

export interface CiandlitheToolCallResult extends BaseEvent {
  type: "TOOL_CALL_RESULT";
  toolCallId: string;
  content: string;
  error?: string;
  domain: "ciandlithe";
}

export interface CiandlitheStateDelta extends BaseEvent {
  type: "STATE_DELTA";
  delta: {
    track_isolation?: TrackIsolation;
    label_result?: VaultExhibitLabelResult;
    [key: string]: unknown;
  };
  domain: "ciandlithe";
}

export interface CiandlitheRunAgentInput extends RunAgentInput {
  domain: "ciandlithe";
  jurisdictionScope: JurisdictionScope;
  zeroEgressRequired: true;
}

export type CiandlitheAgUiEvent =
  | CiandlitheRunStarted
  | CiandlitheRunFinished
  | CiandlitheRunError
  | CiandlitheTextMessageContent
  | CiandlitheToolCallResult
  | CiandlitheStateDelta;
`;
}

export async function runCiandlitheCodegen(
  repoRoot: string,
  dryRun: boolean,
): Promise<StepResult[]> {
  console.log(
    `schema-codegen [domain=ciandlithe]: ${CIANDLITHE_SCHEMA_SOURCE}` +
      (dryRun ? " [dry-run]" : ""),
  );

  const results: StepResult[] = [];

  // Step 1: Pydantic v2 → Zod/TypeScript types
  {
    const start = Date.now();
    const relPath = "web/apps/cianfhoghlaim-nua/src/lib/zod/ciandlithe.ts";
    const outPath = path.join(repoRoot, relPath);
    if (!dryRun) {
      await fs.mkdir(path.dirname(outPath), { recursive: true });
      await fs.writeFile(outPath, renderCiandlitheZodTypes());
    }
    console.log(`  [1/2] zod-types: ${relPath}`);
    results.push({
      step: 1,
      name: "ciandlithe-zod-types",
      duration_ms: Date.now() - start,
      files_emitted: 1,
      subjects_emitted: 1,
    });
  }

  // Step 2: AG-UI event types
  {
    const start = Date.now();
    const relPath = "web/apps/cianfhoghlaim-nua/src/lib/ag-ui/ciandlithe.ts";
    const outPath = path.join(repoRoot, relPath);
    if (!dryRun) {
      await fs.mkdir(path.dirname(outPath), { recursive: true });
      await fs.writeFile(outPath, renderCiandlitheAgUiTypes());
    }
    console.log(`  [2/2] ag-ui-types: ${relPath}`);
    results.push({
      step: 2,
      name: "ciandlithe-ag-ui-types",
      duration_ms: Date.now() - start,
      files_emitted: 1,
      subjects_emitted: 1,
    });
  }

  return results;
}

// =============================================================================
// CLI entrypoint
// =============================================================================

export async function main(argv: readonly string[] = process.argv): Promise<void> {
  let args: CliArgs;
  try {
    args = parseArgs(argv);
  } catch (e) {
    console.error(String(e));
    printHelp();
    process.exit(2);
  }

  if (args.help) {
    printHelp();
    return;
  }

  const start = Date.now();
  const results =
    args.domain === "ciandlithe"
      ? await runCiandlitheCodegen(args.repoRoot, args.dryRun)
      : await runAll(
          args.repoRoot,
          args.subject,
          args.stage,
          args.dryRun,
          args.step,
        );
  printResults(results);
  console.log(`\nelapsed: ${Date.now() - start}ms`);
}

// Run when invoked directly (not when imported).
if (import.meta.main) {
  void main();
}
