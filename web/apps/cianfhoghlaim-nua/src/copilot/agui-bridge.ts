/**
 * AG-UI 1.0 SSE bridge for the consolidated cianfhoghlaim-nua workbench.
 * Connects the client-side CopilotKit / Meta-Workbench Dock to `/api/agui/*`
 * (proxied by Vite to Hono API :4010 in dev, or served directly in prod).
 */

export type PrivacyTier = "public" | "vault_zero_egress";

export function getApiBaseUrl(): string {
  const configured = import.meta.env?.VITE_HONO_API_URL;
  if (typeof configured === "string" && configured.trim().length > 0) {
    // When running in the browser on Vite dev server (:3087), prefer relative
    // `/api` proxy so cookies and CORS stay same-origin unless explicitly overridden.
    if (
      typeof window !== "undefined" &&
      (configured.includes("127.0.0.1:4010") ||
        configured.includes("localhost:4010"))
    ) {
      return "";
    }
    return configured.replace(/\/$/, "");
  }
  return "";
}

export const HONO_API_BASE_URL: string = getApiBaseUrl();

export const AGUI_SSE_URL = `${HONO_API_BASE_URL}/api/agui/sse`;
export const AGUI_RUN_URL = `${HONO_API_BASE_URL}/api/agui/run`;

export interface System1EventMetadata {
  jev_confidence?: number;
  jev_backend?: string;
  jev_model_version?: string;
  escalated_to_system2?: boolean;
  zone?: "zone_a" | "zone_b";
  [key: string]: unknown;
}

export interface AGUIEvent {
  type:
    | "RUN_STARTED"
    | "STATE_SNAPSHOT"
    | "STATE_DELTA"
    | "TEXT_MESSAGE_START"
    | "TEXT_MESSAGE_CONTENT"
    | "TEXT_MESSAGE_END"
    | "TOOL_CALL_START"
    | "TOOL_CALL_ARGS"
    | "TOOL_CALL_END"
    | "TOOL_CALL_RESULT"
    | "CUSTOM"
    | "MESSAGES_SNAPSHOT"
    | "RUN_FINISHED"
    | "RUN_ERROR";
  metadata?: System1EventMetadata;
  [key: string]: unknown;
}

export function createAGUIEventSource(
  agent: string,
  threadId: string,
): EventSource {
  const origin =
    typeof window !== "undefined" ? window.location.origin : "http://127.0.0.1:4010";
  const url = new URL(AGUI_SSE_URL || "/api/agui/sse", origin);
  url.searchParams.set("agent", agent);
  url.searchParams.set("thread_id", threadId);
  return new EventSource(url.toString());
}

export async function runAgUiStream(params: {
  threadId: string;
  agentId: string;
  prompt: string;
  privacyTier: PrivacyTier;
  context?: Record<string, unknown>;
  onEvent: (event: AGUIEvent) => void;
  signal?: AbortSignal;
}): Promise<void> {
  const res = await fetch(`${getApiBaseUrl()}/api/agui/run?stream=true`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    credentials: "include",
    signal: params.signal,
    body: JSON.stringify({
      threadId: params.threadId,
      agentId: params.agentId,
      prompt: params.prompt,
      privacyTier: params.privacyTier,
      context: params.context,
    }),
  });

  if (!res.ok) {
    throw new Error(`AG-UI run failed (HTTP ${res.status})`);
  }

  if (!res.body) {
    const json = (await res.json()) as { events?: AGUIEvent[] };
    for (const evt of json.events ?? []) {
      params.onEvent(evt);
    }
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line.startsWith("data:")) continue;
      const jsonStr = line.slice(5).trim();
      if (!jsonStr) continue;
      try {
        const parsed = JSON.parse(jsonStr) as AGUIEvent;
        params.onEvent(parsed);
      } catch {
        // Ignore keepalive or partial frames
      }
    }
  }
}
