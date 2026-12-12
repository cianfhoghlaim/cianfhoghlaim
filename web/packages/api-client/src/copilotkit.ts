/**
 * CopilotKit + AG-UI 1.0 — the agent chat + generative UI runtime client.
 */

import { HttpAgent, type AgentSubscriber } from "@ag-ui/client";
import { PROTOCOL_VERSION } from "@ag-ui/core";

/**
 * The canonical Cianfhoghlaim Hono API base URL.
 */
export const CIANFHOGHLAIM_API_BASE_URL: string =
  (typeof process !== "undefined" && process.env?.VITE_HONO_API_URL) ||
  (typeof process !== "undefined" && process.env?.CIANFHOGHLAIM_RUNTIME_URL) ||
  "http://localhost:4010";

/**
 * The canonical Cianfhoghlaim CopilotKit runtime URL.
 */
export const CIANFHOGHLAIM_RUNTIME_URL = `${CIANFHOGHLAIM_API_BASE_URL.replace(/\/$/, "")}/api/copilotkit`;

/**
 * Build the canonical AG-UI 1.0 HttpAgent pointing at Hono `POST /api/agui/run`.
 */
export function createCianfhoghlaimAgent(threadId?: string): HttpAgent {
  return new HttpAgent({
    url: `${CIANFHOGHLAIM_API_BASE_URL.replace(/\/$/, "")}/api/agui/run`,
    threadId: threadId ?? `thread-${Date.now()}`,
  });
}

export const AGUI_PROTOCOL_VERSION: string = PROTOCOL_VERSION;

export type CianfhoghlaimSubscriber = AgentSubscriber;

export type { AgentSubscriber, HttpAgent };
