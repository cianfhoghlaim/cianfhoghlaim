/**
 * AG-UI 1.0 Protocol Router (`@ag-ui/core` + `@ag-ui/encoder`).
 *
 * Implements the canonical Agent-User Interaction 1.0 SSE & run lifecycle:
 *   RUN_STARTED -> TEXT_MESSAGE_START -> TEXT_MESSAGE_CONTENT -> TEXT_MESSAGE_END -> RUN_FINISHED
 *
 * Endpoints (mounted at `/api/agui`):
 *   - `GET  /health`              — protocol version & store counters
 *   - `GET  /threads`             — list tracked threads (in-memory + optional Convex bridge)
 *   - `GET  /threads/:thread_id`  — inspect one thread's runs, messages, and AG-UI events
 *   - `POST /run`                 — execute an agent run (SSE stream or JSON envelope),
 *                                   routing through LiteLLM / Gemini / local Gemma 4 when
 *                                   configured, with deterministic fallback events in tests
 *   - `GET  /sse`                 — stream AG-UI 1.0 SSE events for `thread_id`
 */

import {
  EventType,
  PROTOCOL_VERSION,
  type BaseEvent,
  type CustomEvent,
  type RunErrorEvent,
  type RunFinishedEvent,
  type RunStartedEvent,
  type StateSnapshotEvent,
  type TextMessageContentEvent,
  type TextMessageEndEvent,
  type TextMessageStartEvent,
  type ToolCallArgsEvent,
  type ToolCallEndEvent,
  type ToolCallResultEvent,
  type ToolCallStartEvent,
} from "@ag-ui/core";
import { EventEncoder } from "@ag-ui/encoder";
import { Hono } from "hono";

export type PrivacyTier = "public" | "vault_zero_egress";

const LOCAL_GEMMA4_URL: string =
  (typeof process !== "undefined" && process.env?.LOCAL_GEMMA4_URL) ||
  "http://127.0.0.1:8888/v1";

const CONVEX_URL: string =
  (typeof process !== "undefined" && process.env?.CONVEX_URL) || "";

const PYTHON_AGENTS_API_URL: string =
  (typeof process !== "undefined" && process.env?.PYTHON_AGENTS_API_URL) ||
  "http://localhost:8010";

export interface AguiStoredMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: number;
}

export interface AguiRunRecord {
  run_id: string;
  thread_id: string;
  agent_id: string;
  status: "running" | "completed" | "failed";
  provider: string;
  started_at: number;
  completed_at?: number;
  events: BaseEvent[];
}

export interface AguiThreadRecord {
  thread_id: string;
  agent_id: string;
  user_id?: string;
  title: string;
  status: "active" | "completed" | "error";
  created_at: number;
  updated_at: number;
  run_ids: string[];
  messages: AguiStoredMessage[];
  events: BaseEvent[];
}

const threadStore = new Map<string, AguiThreadRecord>();
const runStore = new Map<string, AguiRunRecord>();
const threadSubscribers = new Map<string, Set<(event: BaseEvent) => void>>();

function ensureThread(
  threadId: string,
  agentId = "cianfhoghlaim",
  userId?: string,
  titleHint?: string,
): AguiThreadRecord {
  const existing = threadStore.get(threadId);
  if (existing) {
    existing.updated_at = Date.now();
    if (userId && !existing.user_id) existing.user_id = userId;
    return existing;
  }
  const now = Date.now();
  const created: AguiThreadRecord = {
    thread_id: threadId,
    agent_id: agentId,
    user_id: userId,
    title: titleHint?.slice(0, 80) || `${agentId} session (${threadId})`,
    status: "active",
    created_at: now,
    updated_at: now,
    run_ids: [],
    messages: [],
    events: [],
  };
  threadStore.set(threadId, created);
  return created;
}

function broadcastThreadEvent(threadId: string, event: BaseEvent): void {
  const subs = threadSubscribers.get(threadId);
  if (!subs) return;
  for (const listener of subs) {
    try {
      listener(event);
    } catch {
      // Ignore closed subscriber callbacks
    }
  }
}

async function syncEventToConvexIfConfigured(
  threadId: string,
  runId: string,
  event: BaseEvent,
): Promise<void> {
  if (
    !process.env.CONVEX_URL ||
    process.env.NODE_ENV === "test" ||
    process.env.BUN_ENV === "test"
  ) {
    return;
  }
  try {
    await fetch(`${CONVEX_URL.replace(/\/$/, "")}/api/agui/ingest`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ thread_id: threadId, run_id: runId, event }),
      signal: AbortSignal.timeout(1500),
    });
  } catch {
    // Non-fatal when Convex HTTP action is offline in local dev
  }
}

function chunkTextIntoDeltas(text: string): string[] {
  const trimmed = text.trim();
  if (!trimmed) return ["Cianfhoghlaim AG-UI 1.0 assistant ready."];
  const tokens = trimmed.match(/\S+\s*/g) ?? [trimmed];
  const chunks: string[] = [];
  for (let i = 0; i < tokens.length; i += 4) {
    chunks.push(tokens.slice(i, i + 4).join(""));
  }
  return chunks;
}

async function generateModelResponse(
  prompt: string,
  agentId: string,
  options?: {
    privacyTier?: PrivacyTier;
    context?: Record<string, unknown>;
  },
): Promise<{
  text: string;
  provider: string;
  suggestedToolCall?: {
    name: string;
    args: Record<string, unknown>;
    result: Record<string, unknown>;
  };
}> {
  const isTestEnv =
    process.env.NODE_ENV === "test" || process.env.BUN_ENV === "test";
  const privacyTier: PrivacyTier = options?.privacyTier ?? "public";
  const contextSummary = options?.context
    ? `\nWorkspace context: ${JSON.stringify(options.context).slice(0, 1200)}`
    : "";

  // Detect meta-workbench intents for structured AG-UI tool calls
  const lower = prompt.toLowerCase();
  let suggestedToolCall:
    | { name: string; args: Record<string, unknown>; result: Record<string, unknown> }
    | undefined;

  if (lower.includes("reconcile") || lower.includes("drift")) {
    suggestedToolCall = {
      name: "run_bonneagar_drift_check",
      args: { dry_run: true },
      result: {
        action: "run_bonneagar_drift_check",
        endpoint: "/api/bonneagar/reconcile",
        dry_run: true,
      },
    };
  } else if (lower.includes("tag") && (lower.includes("image") || lower.includes("photo"))) {
    suggestedToolCall = {
      name: "propose_media_tags",
      args: {
        source: options?.context?.mediaSource ?? "all",
        privacy_tier: privacyTier,
      },
      result: {
        action: "propose_media_tags",
        endpoint: "/api/media/auto-tag",
        requires_hitl_approval: true,
      },
    };
  } else if (lower.includes("komodo") || lower.includes("glance") || lower.includes("dashboard")) {
    suggestedToolCall = {
      name: "navigate_workbench",
      args: { route: "/admin" },
      result: {
        action: "navigate_workbench",
        route: "/admin",
        dashboards: ["komodo", "glance", "dagster", "paseo", "adk-web", "marimo"],
      },
    };
  }

  // HARD ZERO-EGRESS BOUNDARY:
  // Any vault_zero_egress request (stedding/chosaint_vault, dlithe_vault, identity)
  // MUST NEVER hit cloud LLM APIs (LiteLLM cloud, Gemini API, external agents).
  if (privacyTier === "vault_zero_egress") {
    if (!isTestEnv) {
      try {
        const gemmaModel =
          process.env.GEMMA_MODEL ?? "unsloth/gemma-4-26B-A4B-it-GGUF";
        const res = await fetch(
          `${LOCAL_GEMMA4_URL.replace(/\/$/, "")}/chat/completions`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              model: gemmaModel,
              messages: [
                {
                  role: "system",
                  content: `You are ${agentId} running in ZERO-EGRESS AIR-GAPPED mode on local Gemma 4. Never suggest sending vault data to cloud APIs.${contextSummary}`,
                },
                { role: "user", content: prompt },
              ],
              temperature: 0.2,
            }),
            signal: AbortSignal.timeout(8000),
          },
        );
        if (res.ok) {
          const data = (await res.json()) as {
            choices?: Array<{ message?: { content?: string } }>;
          };
          const content = data.choices?.[0]?.message?.content;
          if (content) {
            return {
              text: content,
              provider: `zero-egress-local-gemma:${gemmaModel}`,
              suggestedToolCall,
            };
          }
        }
      } catch {
        // Fall through to deterministic zero-egress fallback (NEVER cloud)
      }
    }
    return {
      text: `[${agentId} · ZERO-EGRESS LOCAL] Processed locally without cloud egress for "${prompt}". Start Unsloth Studio Gemma 4 on ${LOCAL_GEMMA4_URL} for full local inference.`,
      provider: "zero-egress-local-fallback",
      suggestedToolCall,
    };
  }

  if (!isTestEnv) {
    // Primary: bridge to Domain 6 Python FastAPI AG-UI (`AGENT_REGISTRY` + LanceDB/DuckLake)
    try {
      const pyRes = await fetch(
        `${PYTHON_AGENTS_API_URL.replace(/\/$/, "")}/api/agui/run`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            agentId,
            messages: [{ role: "user", content: `${prompt}${contextSummary}` }],
          }),
          signal: AbortSignal.timeout(4000),
        },
      );
      if (pyRes.ok) {
        const sseText = await pyRes.text();
        const deltas: string[] = [];
        for (const line of sseText.split("\n")) {
          if (!line.startsWith("data: ")) continue;
          try {
            const evt = JSON.parse(line.slice(6)) as {
              type?: string;
              delta?: string;
            };
            if (evt.type === "TEXT_MESSAGE_CONTENT" && evt.delta) {
              deltas.push(evt.delta);
            }
          } catch {
            // Ignore malformed SSE lines
          }
        }
        if (deltas.length > 0) {
          return {
            text: deltas.join(""),
            provider: `python-agui:${agentId}`,
            suggestedToolCall,
          };
        }
      }
    } catch {
      // Fall through to LiteLLM / Gemini / Gemma 4 fallback
    }

    const litellmBase =
      process.env.LITELLM_BASE_URL ?? process.env.LITELLM_URL;
    if (litellmBase) {
      try {
        const model = process.env.AGUI_MODEL ?? "gemini-4-carbon";
        const res = await fetch(
          `${litellmBase.replace(/\/$/, "")}/v1/chat/completions`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              ...(process.env.LITELLM_API_KEY
                ? { Authorization: `Bearer ${process.env.LITELLM_API_KEY}` }
                : {}),
            },
            body: JSON.stringify({
              model,
              messages: [
                {
                  role: "system",
                  content: `You are ${agentId}, a Cianfhoghlaim meta-workbench assistant spanning Bonneagar ops, Meaisínfhoghlaim file/image tagging, DuckLake pipelines, Cianchosaint, Túatha, and British Isles education.${contextSummary}`,
                },
                { role: "user", content: prompt },
              ],
              temperature: 0.3,
            }),
            signal: AbortSignal.timeout(8000),
          },
        );
        if (res.ok) {
          const data = (await res.json()) as {
            choices?: Array<{ message?: { content?: string } }>;
          };
          const content = data.choices?.[0]?.message?.content;
          if (content) {
            return { text: content, provider: `litellm:${model}`, suggestedToolCall };
          }
        }
      } catch {
        // Fall through to Gemini or Gemma 4 fallback
      }
    }

    if (process.env.GEMINI_API_KEY) {
      try {
        const geminiModel =
          process.env.GEMINI_MODEL ?? "gemini-4-neon";
        const url = `https://generativelanguage.googleapis.com/v1beta/models/${geminiModel}:generateContent?key=${process.env.GEMINI_API_KEY}`;
        const res = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contents: [{ role: "user", parts: [{ text: `${prompt}${contextSummary}` }] }],
          }),
          signal: AbortSignal.timeout(8000),
        });
        if (res.ok) {
          const data = (await res.json()) as {
            candidates?: Array<{
              content?: { parts?: Array<{ text?: string }> };
            }>;
          };
          const text = data.candidates?.[0]?.content?.parts
            ?.map((p) => p.text ?? "")
            .join("");
          if (text) {
            return { text, provider: `gemini:${geminiModel}`, suggestedToolCall };
          }
        }
      } catch {
        // Fall through to local Gemma 4 or deterministic fallback
      }
    }

    if (process.env.OLLAMA_BASE_URL) {
      try {
        const gemmaModel = process.env.GEMMA_MODEL ?? "unsloth/gemma-4-26B-A4B-it-GGUF";
        const res = await fetch(
          `${process.env.OLLAMA_BASE_URL.replace(/\/$/, "")}/api/chat`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              model: gemmaModel,
              stream: false,
              messages: [{ role: "user", content: prompt }],
            }),
            signal: AbortSignal.timeout(6000),
          },
        );
        if (res.ok) {
          const data = (await res.json()) as {
            message?: { content?: string };
          };
          if (data.message?.content) {
            return {
              text: data.message.content,
              provider: `local-gemma:${gemmaModel}`,
              suggestedToolCall,
            };
          }
        }
      } catch {
        // Fall through to deterministic response
      }
    }
  }

  return {
    text: `[${agentId}] Workbench response for "${prompt}": ready across Bonneagar ops, Meaisínfhoghlaim media tagging, DuckLake pipelines, Cianchosaint, and Túatha.`,
    provider: "deterministic-fallback",
    suggestedToolCall,
  };
}

export async function executeAguiRun(params: {
  threadId: string;
  runId: string;
  agentId: string;
  prompt: string;
  userId?: string;
  privacyTier?: PrivacyTier;
  context?: Record<string, unknown>;
  onEvent?: (event: BaseEvent) => Promise<void> | void;
}): Promise<{
  thread: AguiThreadRecord;
  run: AguiRunRecord;
  messageId: string;
  output: string;
}> {
  const {
    threadId,
    runId,
    agentId,
    prompt,
    userId,
    privacyTier = "public",
    context,
    onEvent,
  } = params;
  const thread = ensureThread(threadId, agentId, userId, prompt);
  const now = Date.now();

  thread.messages.push({
    id: `msg-user-${now}`,
    role: "user",
    content: prompt,
    timestamp: now,
  });

  const runRecord: AguiRunRecord = {
    run_id: runId,
    thread_id: threadId,
    agent_id: agentId,
    status: "running",
    provider: "pending",
    started_at: now,
    events: [],
  };
  runStore.set(runId, runRecord);
  thread.run_ids.push(runId);

  const emit = async (event: BaseEvent) => {
    runRecord.events.push(event);
    thread.events.push(event);
    thread.updated_at = Date.now();
    broadcastThreadEvent(threadId, event);
    void syncEventToConvexIfConfigured(threadId, runId, event);
    if (onEvent) {
      await onEvent(event);
    }
  };

  const startedEvent: RunStartedEvent = {
    type: EventType.RUN_STARTED,
    threadId,
    runId,
    timestamp: Date.now(),
  };
  await emit(startedEvent);

  const messageId = `msg-${runId}`;
  try {
    const stateSnapshot: StateSnapshotEvent = {
      type: EventType.STATE_SNAPSHOT,
      snapshot: {
        agentId,
        privacyTier,
        route: context?.route ?? "/",
        selectedCount: Array.isArray(context?.selectedAssetIds)
          ? context.selectedAssetIds.length
          : 0,
      },
      timestamp: Date.now(),
    };
    await emit(stateSnapshot);

    const { text, provider, suggestedToolCall } = await generateModelResponse(
      prompt,
      agentId,
      { privacyTier, context },
    );
    runRecord.provider = provider;

    if (suggestedToolCall) {
      const toolCallId = `tc-${runId}`;
      const tcStart: ToolCallStartEvent = {
        type: EventType.TOOL_CALL_START,
        toolCallId,
        toolCallName: suggestedToolCall.name,
        parentMessageId: messageId,
        timestamp: Date.now(),
      };
      await emit(tcStart);

      const tcArgs: ToolCallArgsEvent = {
        type: EventType.TOOL_CALL_ARGS,
        toolCallId,
        delta: JSON.stringify(suggestedToolCall.args),
        timestamp: Date.now(),
      };
      await emit(tcArgs);

      const tcEnd: ToolCallEndEvent = {
        type: EventType.TOOL_CALL_END,
        toolCallId,
        timestamp: Date.now(),
      };
      await emit(tcEnd);

      const tcResult: ToolCallResultEvent = {
        type: EventType.TOOL_CALL_RESULT,
        messageId: `tc-res-${runId}`,
        toolCallId,
        content: JSON.stringify(suggestedToolCall.result),
        role: "tool",
        timestamp: Date.now(),
      };
      await emit(tcResult);

      const a2uiCustom: CustomEvent = {
        type: EventType.CUSTOM,
        name: "a2ui.surface_patch",
        value: {
          tool: suggestedToolCall.name,
          privacyTier,
          payload: suggestedToolCall.result,
        },
        timestamp: Date.now(),
      };
      await emit(a2uiCustom);
    }

    const msgStart: TextMessageStartEvent = {
      type: EventType.TEXT_MESSAGE_START,
      messageId,
      role: "assistant",
      timestamp: Date.now(),
    };
    await emit(msgStart);

    for (const delta of chunkTextIntoDeltas(text)) {
      const msgDelta: TextMessageContentEvent = {
        type: EventType.TEXT_MESSAGE_CONTENT,
        messageId,
        delta,
        timestamp: Date.now(),
      };
      await emit(msgDelta);
    }

    const msgEnd: TextMessageEndEvent = {
      type: EventType.TEXT_MESSAGE_END,
      messageId,
      timestamp: Date.now(),
    };
    await emit(msgEnd);

    thread.messages.push({
      id: messageId,
      role: "assistant",
      content: text,
      timestamp: Date.now(),
    });

    runRecord.status = "completed";
    runRecord.completed_at = Date.now();
    thread.status = "active";

    const finishedEvent: RunFinishedEvent = {
      type: EventType.RUN_FINISHED,
      threadId,
      runId,
      result: { messageId, provider },
      timestamp: Date.now(),
    };
    await emit(finishedEvent);

    return { thread, run: runRecord, messageId, output: text };
  } catch (err) {
    runRecord.status = "failed";
    runRecord.completed_at = Date.now();
    thread.status = "error";

    const errEvent: RunErrorEvent = {
      type: EventType.RUN_ERROR,
      message: err instanceof Error ? err.message : String(err),
      code: "AGUI_RUN_FAILED",
      timestamp: Date.now(),
    };
    await emit(errEvent);
    throw err;
  }
}

function createSseResponse(
  acceptHeader: string | undefined,
  producer: (
    writeEvent: (event: BaseEvent) => Promise<void>,
    signal: AbortSignal,
  ) => Promise<void>,
  abortSignal: AbortSignal,
): Response {
  const encoder = new EventEncoder({ accept: acceptHeader });
  const textEncoder = new TextEncoder();

  const readable = new ReadableStream<Uint8Array>({
    async start(controller) {
      const writeEvent = async (event: BaseEvent) => {
        const frame = encoder.encodeSSE(event);
        controller.enqueue(textEncoder.encode(frame));
      };
      try {
        await producer(writeEvent, abortSignal);
      } finally {
        try {
          controller.close();
        } catch {
          // Stream already closed
        }
      }
    },
  });

  return new Response(readable, {
    status: 200,
    headers: {
      "Content-Type": encoder.getContentType(),
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive",
      "X-AGUI-Protocol-Version": PROTOCOL_VERSION,
    },
  });
}

export const aguiRouter = new Hono()
  .get("/health", (c) =>
    c.json({
      status: "ok",
      protocol: "ag-ui",
      protocol_version: PROTOCOL_VERSION,
      source: "agui/sse",
      threads_count: threadStore.size,
      runs_count: runStore.size,
      convex_url: CONVEX_URL,
    }),
  )

  .get("/threads", (c) => {
    const userId = c.req.query("user_id");
    const agentId = c.req.query("agent_id");
    let threads = Array.from(threadStore.values());
    if (userId) {
      threads = threads.filter((t) => t.user_id === userId);
    }
    if (agentId) {
      threads = threads.filter((t) => t.agent_id === agentId);
    }
    threads.sort((a, b) => b.updated_at - a.updated_at);

    return c.json({
      threads: threads.map((t) => ({
        thread_id: t.thread_id,
        agent_id: t.agent_id,
        user_id: t.user_id ?? null,
        title: t.title,
        status: t.status,
        run_count: t.run_ids.length,
        message_count: t.messages.length,
        created_at: t.created_at,
        updated_at: t.updated_at,
      })),
      count: threads.length,
      protocol_version: PROTOCOL_VERSION,
      convex_url: CONVEX_URL,
    });
  })

  .get("/threads/:thread_id", (c) => {
    const threadId = c.req.param("thread_id");
    const thread = threadStore.get(threadId);
    if (!thread) {
      return c.json({ error: "thread_not_found", thread_id: threadId }, 404);
    }
    return c.json({
      ...thread,
      runs: thread.run_ids
        .map((id) => runStore.get(id))
        .filter((r): r is AguiRunRecord => Boolean(r)),
      protocol_version: PROTOCOL_VERSION,
    });
  })

  .post("/run", async (c) => {
    const raw = (await c.req.json().catch(() => ({}))) as Record<
      string,
      unknown
    >;

    const threadId =
      (typeof raw.threadId === "string" && raw.threadId) ||
      (typeof raw.thread_id === "string" && raw.thread_id) ||
      "";
    const agentId =
      (typeof raw.agent_id === "string" && raw.agent_id) ||
      (typeof raw.agentId === "string" && raw.agentId) ||
      "cianfhoghlaim";
    const runId =
      (typeof raw.runId === "string" && raw.runId) ||
      (typeof raw.run_id === "string" && raw.run_id) ||
      `run-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    const userId =
      typeof raw.user_id === "string" ? raw.user_id : undefined;
    const privacyTier: PrivacyTier =
      raw.privacy_tier === "vault_zero_egress" ||
      raw.privacyTier === "vault_zero_egress"
        ? "vault_zero_egress"
        : "public";
    const context =
      raw.context && typeof raw.context === "object"
        ? (raw.context as Record<string, unknown>)
        : undefined;

    let prompt = typeof raw.prompt === "string" ? raw.prompt : "";
    if (!prompt && Array.isArray(raw.messages)) {
      const lastUser = [...raw.messages]
        .reverse()
        .find(
          (m): m is { role?: string; content?: unknown } =>
            Boolean(m && typeof m === "object"),
        );
      if (typeof lastUser?.content === "string") {
        prompt = lastUser.content;
      }
    }

    if (!threadId || !prompt) {
      return c.json(
        { error: "thread_id (or threadId) and prompt (or messages) required" },
        400,
      );
    }

    const wantsSse =
      (c.req.header("accept") ?? "").includes("text/event-stream") ||
      c.req.query("stream") === "true";

    if (wantsSse) {
      return createSseResponse(
        c.req.header("accept"),
        async (writeEvent) => {
          await executeAguiRun({
            threadId,
            runId,
            agentId,
            prompt,
            userId,
            privacyTier,
            context,
            onEvent: writeEvent,
          });
        },
        c.req.raw.signal,
      );
    }

    const { run, messageId, output } = await executeAguiRun({
      threadId,
      runId,
      agentId,
      prompt,
      userId,
      privacyTier,
      context,
    });

    return c.json({
      status: "completed",
      protocol_version: PROTOCOL_VERSION,
      run_id: run.run_id,
      thread_id: threadId,
      agent_id: agentId,
      provider: run.provider,
      message_id: messageId,
      output,
      events: run.events,
      convex_url: CONVEX_URL,
    });
  })

  .get("/sse", (c) => {
    const threadId =
      c.req.query("thread_id") ?? c.req.query("threadId") ?? "";
    if (!threadId) {
      return c.json({ error: "thread_id query parameter required" }, 400);
    }
    const agentId = c.req.query("agent") ?? "cianfhoghlaim";
    const prompt =
      c.req.query("prompt") ??
      `Initialize AG-UI 1.0 curriculum stream for ${agentId}`;
    const follow = c.req.query("follow") === "true";

    return createSseResponse(
      c.req.header("accept"),
      async (writeEvent, signal) => {
        const existing = threadStore.get(threadId);
        if (existing && existing.events.length > 0) {
          for (const ev of existing.events) {
            await writeEvent(ev);
          }
        } else {
          await executeAguiRun({
            threadId,
            runId: `run-sse-${Date.now()}`,
            agentId,
            prompt,
            onEvent: writeEvent,
          });
        }

        if (follow && !signal.aborted) {
          await new Promise<void>((resolve) => {
            const listener = (ev: BaseEvent) => {
              void writeEvent(ev);
            };
            let set = threadSubscribers.get(threadId);
            if (!set) {
              set = new Set();
              threadSubscribers.set(threadId, set);
            }
            set.add(listener);
            signal.addEventListener(
              "abort",
              () => {
                set?.delete(listener);
                resolve();
              },
              { once: true },
            );
          });
        }
      },
      c.req.raw.signal,
    );
  });

export type AguiRouter = typeof aguiRouter;
export default aguiRouter;
