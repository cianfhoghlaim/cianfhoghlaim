/**
 * AG-UI 1.0 SSE bridge for the consolidated cianfhoghlaim-nua app.
 * Connects the client-side CopilotKit / TanStack AI runtime to the canonical
 * Hono AG-UI 1.0 SSE endpoint at `/api/agui/sse`.
 */

export const HONO_API_BASE_URL: string =
  import.meta.env?.VITE_HONO_API_URL ?? "http://localhost:4010";

export const AGUI_SSE_URL = `${HONO_API_BASE_URL.replace(/\/$/, "")}/api/agui/sse`;

export interface AGUIEvent {
  type:
    | "RUN_STARTED"
    | "TEXT_MESSAGE_START"
    | "TEXT_MESSAGE_CONTENT"
    | "TEXT_MESSAGE_END"
    | "TOOL_CALL_START"
    | "TOOL_CALL_ARGS"
    | "TOOL_CALL_END"
    | "TOOL_CALL_RESULT"
    | "STATE_DELTA"
    | "MESSAGES_SNAPSHOT"
    | "RUN_FINISHED"
    | "RUN_ERROR";
  data: Record<string, unknown>;
}

export function createAGUIEventSource(
  agent: string,
  threadId: string,
): EventSource {
  const url = new URL(AGUI_SSE_URL);
  url.searchParams.set("agent", agent);
  url.searchParams.set("thread_id", threadId);
  return new EventSource(url.toString());
}
