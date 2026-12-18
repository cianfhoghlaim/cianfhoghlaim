/**
 * CianfhoghlaimCopilotDock — Meta-Workbench CopilotKit v2 + AG-UI 1.0 Dock.
 *
 * Mounts persistently inside `CianfhoghlaimOS` so any surface (Bonneagar Ops,
 * Meaisínfhoghlaim Media Studio, Lakehouse, Cianchosaint, Túatha, Education)
 * shares one context-aware agentic control plane:
 *   - Publishes live workspace state via `useCopilotReadable`
 *   - Registers cross-surface UI actions via `useCopilotAction`
 *   - Streams real AG-UI 1.0 SSE events (`STATE_SNAPSHOT`, `TOOL_CALL_*`,
 *     `TEXT_MESSAGE_CONTENT`, `CUSTOM` A2UI patches)
 *   - Enforces Zero-Egress Local Gemma 4 (`:8888`) when viewing vault routes
 */

import { StatusCard } from "@cianfhoghlaim/a2ui";
import { useCopilotAction, useCopilotReadable } from "@copilotkit/react-core";
import { useNavigate } from "@tanstack/react-router";
import * as React from "react";

import { useWorkbenchState } from "./CopilotKitProvider";
import {
  getApiBaseUrl,
  runAgUiStream,
  type AGUIEvent,
  type PrivacyTier,
} from "./agui-bridge";

interface DockMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  provider?: string;
  privacyTier: PrivacyTier;
  toolCalls?: Array<{
    id: string;
    name: string;
    args: string;
    result?: string;
  }>;
}

const AGENT_OPTIONS = [
  { id: "meta_workbench", label: "Meta Workbench" },
  { id: "infra_orchestrator", label: "Bonneagar Infra Orchestrator" },
  { id: "media_tagger", label: "Meaisínfhoghlaim Media Tagger" },
  { id: "cianchosaint_analyst", label: "Cianchosaint (Zero-Egress)" },
  { id: "tuatha_guide", label: "Túatha Guide" },
] as const;

const QUICK_PROMPTS = [
  {
    label: "Two-Node Bottlenecks",
    prompt: "Summarize arm1-oci <-> bunchloch transfers, Komodo v2.4 PKI status & active bottlenecks.",
  },
  {
    label: "MotherDuck Jev Loop",
    prompt: "Explain how Códeolas + MotherDuck Jev System-1 informs Gemini Deep Research and DuckLake.",
  },
  {
    label: "Check Bonneagar Drift",
    prompt: "Run a dry-run Bonneagar 4-plane reconciliation drift check.",
  },
] as const;

export function CianfhoghlaimCopilotDock(): React.ReactElement {
  const { state, updateState, setDockOpen, toggleDock } = useWorkbenchState();
  const navigate = useNavigate();

  const [input, setInput] = React.useState("");
  const [isStreaming, setIsStreaming] = React.useState(false);
  const [threadId] = React.useState(
    () => `wb-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
  );
  const [messages, setMessages] = React.useState<DockMessage[]>([]);
  const [actionResult, setActionResult] = React.useState<{
    title: string;
    message: string;
    status: "success" | "info" | "warning" | "error";
  } | null>(null);

  // Cmd+K / Ctrl+K keyboard shortcut to toggle the Meta-Workbench Dock
  React.useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        toggleDock();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [toggleDock]);

  // Publish live workbench state into CopilotKit context
  useCopilotReadable({
    description:
      "Current Cianfhoghlaim self-hosted workbench state (active route, domain, privacy tier, selected Bonneagar stack, selected media asset IDs)",
    value: {
      route: state.route,
      activeDomain: state.activeDomain,
      privacyTier: state.privacyTier,
      selectedStack: state.selectedStack,
      mediaSource: state.mediaSource,
      selectedAssetIds: state.selectedAssetIds,
      ...state.extraContext,
    },
  });

  // Meta Action 1: Navigate anywhere in the workbench
  useCopilotAction({
    name: "navigate_workbench",
    description:
      "Navigate the Cianfhoghlaim workbench to Ops (/admin), Media Studio (/media), Lakehouse (/researcher), Cianchosaint (/cianchosaint), Tuatha (/mmo), or Student (/).",
    parameters: [
      {
        name: "route",
        type: "string",
        description: "Target route path, e.g. /admin, /media, /researcher, /cianchosaint, /mmo",
        required: true,
      },
    ],
    handler: async ({ route }: { route: string }) => {
      await navigate({ to: route as never });
      setActionResult({
        title: `Navigated to ${route}`,
        message: "Meta-workbench route switched via CopilotKit action.",
        status: "info",
      });
      return { navigated: route };
    },
  });

  // Meta Action 2: Trigger Bonneagar dry-run reconciler
  useCopilotAction({
    name: "run_bonneagar_drift_check",
    description:
      "Run the 4-plane Pangolin/Komodo/GitHub Actions reconciler in safe dry-run mode.",
    parameters: [
      {
        name: "only_stacks",
        type: "string",
        description: "Optional comma-separated stack names to scope reconciliation",
        required: false,
      },
    ],
    handler: async ({ only_stacks }: { only_stacks?: string }) => {
      const res = await fetch(`${getApiBaseUrl()}/api/bonneagar/reconcile`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dry_run: true, only_stacks }),
      });
      const data = (await res.json()) as {
        ok?: boolean;
        stdout?: string;
        error?: string;
      };
      setActionResult({
        title: data.ok
          ? "Bonneagar Dry-Run Reconcile Complete"
          : "Bonneagar Reconcile Reported Drift / Error",
        message: (data.stdout || data.error || "Completed").slice(0, 220),
        status: data.ok ? "success" : "warning",
      });
      return data;
    },
  });

  // Meta Action 3: Trigger AI tag proposal for selected media assets (HITL)
  useCopilotAction({
    name: "propose_media_tags",
    description:
      "Propose tags for selected media assets using Local Gemma 4 (vault_zero_egress) or Gemini 4 Neon (public).",
    parameters: [
      {
        name: "asset_ids",
        type: "string[]",
        description: "Asset IDs to auto-tag",
        required: false,
      },
    ],
    handler: async ({ asset_ids }: { asset_ids?: string[] }) => {
      const ids =
        asset_ids && asset_ids.length > 0 ? asset_ids : state.selectedAssetIds;
      const res = await fetch(`${getApiBaseUrl()}/api/media/auto-tag`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          asset_ids: ids,
          privacy_tier: state.privacyTier,
        }),
      });
      const data = (await res.json()) as {
        proposals?: Array<{ asset_id: string; suggested_tags: string[] }>;
        provider?: string;
      };
      setActionResult({
        title: `Proposed Tags for ${data.proposals?.length ?? 0} Asset(s)`,
        message: `Provider: ${data.provider ?? "local"} · Review and approve in Media Studio (/media).`,
        status: "info",
      });
      return data;
    },
  });

  // Meta Action 4: Open HITL Studio
  useCopilotAction({
    name: "open_hitl_studio",
    description:
      "Open the 4-domain Human-in-the-Loop (HITL) Review Studio (/hitl) for Zotero highlights, iPad bilingual LC exams, Dúchas/HiddenHeritages Seanchló HTR, or Zero-Pixel Media-Intel.",
    parameters: [
      {
        name: "domain",
        type: "string",
        description: "Optional domain: zotero, ipad_exams, heritage_htr, or media_intel",
        required: false,
      },
    ],
    handler: async ({ domain }: { domain?: string }) => {
      await navigate({ to: "/hitl" as never });
      setActionResult({
        title: "Opened HITL Review Studio (/hitl)",
        message: domain ? `Focused domain: ${domain}` : "Ready to review & approve into DuckDB.",
        status: "info",
      });
      return { route: "/hitl", domain: domain ?? "ipad_exams" };
    },
  });

  // Meta Action 5: Explain a Platform Architecture Plane
  useCopilotAction({
    name: "explain_platform_plane",
    description:
      "Fetch live UP/DOWN telemetry and architecture explanation for the 6 Cianfhoghlaim planes (bonneagar_edge, unified_lakehouse, data_engineering, ai_vlm_models, observability_eval, tuatha_mmo).",
    parameters: [
      {
        name: "plane_id",
        type: "string",
        description: "Optional plane ID to highlight",
        required: false,
      },
    ],
    handler: async ({ plane_id }: { plane_id?: string }) => {
      const res = await fetch(`${getApiBaseUrl()}/api/ops/architecture`);
      const data = (await res.json()) as {
        planes?: Array<{ id: string; title: string; summary: string }>;
      };
      const match = (data.planes ?? []).find((p) => p.id === plane_id) ?? data.planes?.[0];
      await navigate({ to: "/ops" as never });
      setActionResult({
        title: match?.title ?? "Platform Architecture Map",
        message: match?.summary ?? "Loaded 6-plane live architecture topology.",
        status: "info",
      });
      return match ?? data;
    },
  });

  // Meta Action 6: Preview a safe non-destructive stack or pipeline action
  useCopilotAction({
    name: "preview_pipeline_or_stack_action",
    description:
      "Preview (dry-run only) a safe non-destructive Bonneagar stack start/stop (--keep-volumes) or data engineering pipeline run.",
    parameters: [
      {
        name: "action_kind",
        type: "string",
        description: "One of: stack_up, stack_stop, stack_health, pipeline_run",
        required: true,
      },
      {
        name: "target_id",
        type: "string",
        description: "Stack name (e.g. lakehouse, langfuse) or pipeline ID (e.g. ingest-duchas)",
        required: true,
      },
    ],
    handler: async ({ action_kind, target_id }: { action_kind: string; target_id: string }) => {
      const res = await fetch(`${getApiBaseUrl()}/api/ops/action`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ actionKind: action_kind, targetId: target_id, dryRun: true }),
      });
      const data = (await res.json()) as { command_str?: string; non_destructive_verified?: boolean };
      setActionResult({
        title: `Dry-Run Preview: ${action_kind} (${target_id})`,
        message: `${data.command_str ?? ""} (non_destructive=${String(data.non_destructive_verified ?? true)})`,
        status: "info",
      });
      return data;
    },
  });

  async function executeToolAction(toolName: string, argsJson: string): Promise<void> {
    let parsed: Record<string, unknown> = {};
    try {
      parsed = JSON.parse(argsJson) as Record<string, unknown>;
    } catch {
      // ignore
    }
    if (toolName === "navigate_workbench" && typeof parsed.route === "string") {
      await navigate({ to: parsed.route as never });
      setActionResult({
        title: `Navigated to ${parsed.route}`,
        message: "Switched workbench view via AG-UI tool action.",
        status: "info",
      });
      return;
    }
    if (toolName === "run_bonneagar_drift_check") {
      const res = await fetch(`${getApiBaseUrl()}/api/bonneagar/reconcile`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dry_run: true }),
      });
      const data = (await res.json()) as { ok?: boolean; stdout?: string; error?: string };
      setActionResult({
        title: data.ok ? "Dry-Run Reconcile Clean" : "Reconcile Check Finished",
        message: (data.stdout || data.error || "See Ops Hub for full output").slice(0, 220),
        status: data.ok ? "success" : "warning",
      });
      return;
    }
    if (toolName === "propose_media_tags") {
      await navigate({ to: "/media" as never });
      setActionResult({
        title: "Opened Media Tagging Studio",
        message: "Select images and click 'AI Tag Selected' for Human-in-the-Loop approval.",
        status: "info",
      });
    }
  }

  async function sendPrompt(promptText: string): Promise<void> {
    const trimmed = promptText.trim();
    if (!trimmed || isStreaming) return;

    const effectivePrivacy: PrivacyTier =
      state.activeAgent === "cianchosaint_analyst" ||
      state.privacyTier === "vault_zero_egress"
        ? "vault_zero_egress"
        : "public";

    const userMsg: DockMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: trimmed,
      privacyTier: effectivePrivacy,
    };
    const assistantId = `a-${Date.now()}`;
    const assistantMsg: DockMessage = {
      id: assistantId,
      role: "assistant",
      content: "",
      privacyTier: effectivePrivacy,
      toolCalls: [],
    };

    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setInput("");
    setIsStreaming(true);

    try {
      await runAgUiStream({
        threadId,
        agentId: state.activeAgent,
        prompt: trimmed,
        privacyTier: effectivePrivacy,
        context: {
          route: state.route,
          activeDomain: state.activeDomain,
          selectedStack: state.selectedStack,
          mediaSource: state.mediaSource,
          selectedAssetIds: state.selectedAssetIds,
          ...state.extraContext,
        },
        onEvent: (evt: AGUIEvent) => {
          setMessages((prev) =>
            prev.map((m) => {
              if (m.id !== assistantId) return m;
              if (
                evt.type === "TEXT_MESSAGE_CONTENT" &&
                typeof evt.delta === "string"
              ) {
                return { ...m, content: m.content + evt.delta };
              }
              if (evt.type === "TOOL_CALL_START") {
                const tc = {
                  id: String(evt.toolCallId ?? Date.now()),
                  name: String(evt.toolCallName ?? "tool"),
                  args: "",
                };
                return { ...m, toolCalls: [...(m.toolCalls ?? []), tc] };
              }
              if (evt.type === "TOOL_CALL_ARGS") {
                const tcId = String(evt.toolCallId ?? "");
                const delta = String(evt.delta ?? "");
                return {
                  ...m,
                  toolCalls: (m.toolCalls ?? []).map((tc) =>
                    tc.id === tcId ? { ...tc, args: tc.args + delta } : tc,
                  ),
                };
              }
              if (evt.type === "TOOL_CALL_RESULT") {
                const tcId = String(evt.toolCallId ?? "");
                return {
                  ...m,
                  toolCalls: (m.toolCalls ?? []).map((tc) =>
                    tc.id === tcId
                      ? { ...tc, result: String(evt.content ?? "") }
                      : tc,
                  ),
                };
              }
              if (evt.type === "RUN_FINISHED") {
                const result = evt.result as { provider?: string } | undefined;
                return {
                  ...m,
                  provider: result?.provider ?? m.provider,
                };
              }
              if (evt.type === "RUN_ERROR") {
                return {
                  ...m,
                  content:
                    m.content ||
                    `AG-UI error: ${String(evt.message ?? "unknown")}`,
                };
              }
              return m;
            }),
          );
        },
      });
    } catch (err) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId
            ? {
                ...m,
                content: `Unable to reach /api/agui/run: ${
                  err instanceof Error ? err.message : String(err)
                }`,
              }
            : m,
        ),
      );
    } finally {
      setIsStreaming(false);
    }
  }

  const isZeroEgress =
    state.privacyTier === "vault_zero_egress" ||
    state.activeAgent === "cianchosaint_analyst";

  if (!state.dockOpen) {
    return (
      <button
        type="button"
        onClick={() => setDockOpen(true)}
        className="fixed right-5 bottom-5 z-50 flex items-center gap-2 rounded-full border border-indigo-500/30 bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white shadow-lg transition hover:bg-slate-800"
        title="Open Meta-Workbench Copilot Dock (Cmd+K)"
      >
        <span
          className={
            "h-2 w-2 rounded-full " +
            (isZeroEgress ? "bg-emerald-400" : "bg-indigo-400")
          }
        />
        <span>Copilot · AG-UI</span>
        <kbd className="rounded bg-slate-700 px-1.5 py-0.5 text-[10px] text-slate-200">
          ⌘K
        </kbd>
      </button>
    );
  }

  return (
    <aside
      aria-label="Meta-Workbench Copilot Dock"
      className="fixed top-0 right-0 bottom-0 z-50 flex w-full max-w-md flex-col border-l border-slate-200 bg-white shadow-2xl"
    >
      <header className="flex items-center justify-between border-b border-slate-200 bg-slate-900 px-4 py-3 text-white">
        <div>
          <div className="text-sm font-semibold">
            Cianfhoghlaim Meta-Copilot
          </div>
          <div className="text-[11px] text-slate-300">
            AG-UI 1.0 · Route: <code>{state.route}</code> · Selected:{" "}
            {state.selectedAssetIds.length}
          </div>
        </div>
        <button
          type="button"
          onClick={() => setDockOpen(false)}
          className="rounded px-2 py-1 text-xs text-slate-300 hover:bg-slate-800 hover:text-white"
        >
          Close (Esc)
        </button>
      </header>

      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-2 text-xs">
        <select
          aria-label="Select workbench agent"
          value={state.activeAgent}
          onChange={(e) => {
            const nextAgent = e.target.value;
            updateState({
              activeAgent: nextAgent,
              privacyTier:
                nextAgent === "cianchosaint_analyst"
                  ? "vault_zero_egress"
                  : state.privacyTier,
            });
          }}
          className="rounded border border-slate-300 bg-white px-2 py-1 text-xs font-medium text-slate-800"
        >
          {AGENT_OPTIONS.map((a) => (
            <option key={a.id} value={a.id}>
              {a.label}
            </option>
          ))}
        </select>

        <button
          type="button"
          onClick={() =>
            updateState({
              privacyTier: isZeroEgress ? "public" : "vault_zero_egress",
            })
          }
          className={
            "rounded-full px-2.5 py-1 text-[11px] font-semibold transition " +
            (isZeroEgress
              ? "bg-emerald-100 text-emerald-800 ring-1 ring-emerald-400"
              : "bg-indigo-100 text-indigo-800 ring-1 ring-indigo-300")
          }
        >
          {isZeroEgress
            ? "🔒 Zero-Egress · Local Gemma 4 (:8888)"
            : "☁️ Public · Gemini 4 / LiteLLM"}
        </button>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {actionResult ? (
          <StatusCard
            componentId="dock-action-result"
            title={actionResult.title}
            message={actionResult.message}
            status={actionResult.status}
          />
        ) : null}

        {messages.length === 0 ? (
          <div className="space-y-3 rounded-lg border border-dashed border-slate-300 bg-slate-50 p-4 text-xs text-slate-600">
            <p className="font-medium text-slate-800">
              Meta-Workbench Copilot ready.
            </p>
            <p>
              Ask across Bonneagar stacks, Komodo/Glance dashboards, 4-plane
              reconciliation drift, Meaisínfhoghlaim image tagging, DuckLake
              tables, Cianchosaint (Zero-Egress), or Túatha.
            </p>
            <div className="flex flex-wrap gap-1.5 pt-1">
              {QUICK_PROMPTS.map((qp) => (
                <button
                  key={qp.label}
                  type="button"
                  onClick={() => void sendPrompt(qp.prompt)}
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:border-indigo-400 hover:text-indigo-700"
                >
                  {qp.label}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={
                "rounded-lg p-3 text-xs " +
                (msg.role === "user"
                  ? "ml-6 bg-indigo-600 text-white"
                  : "mr-4 border border-slate-200 bg-slate-50 text-slate-800")
              }
            >
              <div className="whitespace-pre-wrap leading-relaxed">
                {msg.content || (isStreaming ? "Streaming AG-UI events…" : "")}
              </div>

              {msg.toolCalls && msg.toolCalls.length > 0 ? (
                <div className="mt-2 space-y-1.5 border-t border-slate-200 pt-2">
                  {msg.toolCalls.map((tc) => (
                    <div
                      key={tc.id}
                      className="flex items-center justify-between gap-2 rounded bg-white px-2 py-1.5 ring-1 ring-slate-200"
                    >
                      <div className="min-w-0">
                        <div className="font-mono text-[11px] font-semibold text-indigo-700">
                          {tc.name}
                        </div>
                        <div className="truncate font-mono text-[10px] text-slate-500">
                          {tc.args}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => void executeToolAction(tc.name, tc.args)}
                        className="shrink-0 rounded bg-indigo-600 px-2 py-1 text-[10px] font-semibold text-white hover:bg-indigo-700"
                      >
                        Run Action
                      </button>
                    </div>
                  ))}
                </div>
              ) : null}

              {msg.provider ? (
                <div className="mt-1.5 text-[10px] text-slate-400">
                  via {msg.provider}
                </div>
              ) : null}
            </div>
          ))
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendPrompt(input);
        }}
        className="border-t border-slate-200 bg-white p-3"
      >
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              isZeroEgress
                ? "Ask Local Gemma 4 (Zero-Egress)…"
                : "Command Bonneagar, Media Studio, Lakehouse…"
            }
            className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={isStreaming || !input.trim()}
            className="rounded-md bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {isStreaming ? "…" : "Send"}
          </button>
        </div>
      </form>
    </aside>
  );
}

export default CianfhoghlaimCopilotDock;
