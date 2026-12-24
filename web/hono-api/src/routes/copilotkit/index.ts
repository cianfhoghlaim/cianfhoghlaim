/**
 * Unified CopilotKit Hono router (`/api/copilotkit/*`).
 *
 * Bridges CopilotKit v2 frontend runtimes to the Cianfhoghlaim meta-workbench
 * AG-UI engine (Bonneagar Ops, Meaisínfhoghlaim Media Tagging, Lakehouse,
 * Cianchosaint zero-egress, Túatha, and British Isles curriculum agents).
 */
import { Hono } from "hono";

import { executeAguiRun, type PrivacyTier } from "../agui";
import imageGenerationRouter from "./image-generation";
import registryRouter from "./registry";

const COPILOTKIT_INFO = {
  version: "2.0.0",
  runtime: "cianfhoghlaim-meta-workbench",
  agents: {
    meta_workbench: {
      name: "meta_workbench",
      description:
        "Central Cianfhoghlaim meta-agent spanning Bonneagar ops, Komodo/Glance, DuckLake, Meaisínfhoghlaim media tagging, Cianchosaint & Túatha",
    },
    infra_orchestrator: {
      name: "infra_orchestrator",
      description:
        "Bonneagar 4-plane Pangolin/Komodo/GitHub reconciler, infra_catalog.duckdb & iPad/DocuSeal workflow agent",
    },
    infra_research: {
      name: "infra_research",
      description:
        "Read-only repo & infra research agent across stack_source_plans (114 stacks), Códeolas, browser_sessions, game_captures, semantic code search & MLflow Prompt Registry",
    },
    media_tagger: {
      name: "media_tagger",
      description:
        "Meaisínfhoghlaim photo & document tagging assistant (Local Gemma 4 Vision for private vaults, Gemini 4 Neon for public media)",
    },
    cianchosaint_analyst: {
      name: "cianchosaint_analyst",
      description:
        "Zero-egress local Gemma 4 analyst for stedding/chosaint_vault road safety, citizen photo triage & statutory chains",
      privacy_tier: "vault_zero_egress",
    },
    tuatha_guide: {
      name: "tuatha_guide",
      description:
        "Túatha MMO realm & FIBO syllabus diagram assistant",
    },
    cianfhoghlaim: {
      name: "cianfhoghlaim",
      description:
        "Cianfhoghlaim Northern Ireland & Republic of Ireland Secondary Tutor Agent",
    },
    default: {
      name: "default",
      description: "Default Cianfhoghlaim Meta-Workbench Agent",
    },
  },
  actions: {
    navigate_workbench: "Navigate across Ops, Media, Lakehouse, Cianchosaint, Tuatha, and Education routes",
    run_bonneagar_drift_check: "Run dry-run 4-plane Pangolin/Komodo reconciliation",
    propose_media_tags: "Propose image/photo tags with Human-in-the-Loop confirmation",
    stage_ipad_or_form: "Stage an exam PDF to iPad WebDAV or open a DocuSeal form",
    toggle_deployment_choice: "Toggle a model, pipeline, or stack in deployment-choice.yaml",
  },
};

const app = new Hono();

app.get("/health", (c) =>
  c.json({
    status: "ok",
    router: "copilotkit",
    runtime: COPILOTKIT_INFO.runtime,
    agents_count: Object.keys(COPILOTKIT_INFO.agents).length,
    timestamp: new Date().toISOString(),
  }),
);

app.get("/info", (c) => c.json(COPILOTKIT_INFO));
app.post("/info", (c) => c.json(COPILOTKIT_INFO));

app.post("/", async (c) => {
  const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
  const messages = Array.isArray(body.messages) ? body.messages : [];
  const prompt =
    typeof body.prompt === "string"
      ? body.prompt
      : (() => {
          const last = [...messages]
            .reverse()
            .find(
              (m): m is { content?: unknown } =>
                Boolean(m && typeof m === "object"),
            );
          return typeof last?.content === "string" ? last.content : "";
        })();

  if (!prompt) {
    return c.json({ ...COPILOTKIT_INFO, status: "ok", received: Boolean(body) });
  }

  const agentId =
    typeof body.agent === "string"
      ? body.agent
      : typeof body.agentId === "string"
        ? body.agentId
        : "meta_workbench";
  const threadId =
    typeof body.threadId === "string"
      ? body.threadId
      : `ck-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
  const privacyTier: PrivacyTier =
    agentId === "cianchosaint_analyst" ||
    body.privacyTier === "vault_zero_egress" ||
    body.privacy_tier === "vault_zero_egress"
      ? "vault_zero_egress"
      : "public";
  const context =
    body.context && typeof body.context === "object"
      ? (body.context as Record<string, unknown>)
      : undefined;

  const { run, messageId, output } = await executeAguiRun({
    threadId,
    runId: `ck-run-${Date.now()}`,
    agentId,
    prompt,
    privacyTier,
    context,
  });

  return c.json({
    status: "ok",
    runtime: COPILOTKIT_INFO.runtime,
    threadId,
    runId: run.run_id,
    agentId,
    privacyTier,
    provider: run.provider,
    messageId,
    output,
    events: run.events,
  });
});

app.route("/", registryRouter);
app.route("/", imageGenerationRouter);

export default app;
