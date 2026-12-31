/**
 * Streaming response-template parser mapping Transformers.js 4.4
 * (`region_open` / `region_chunk` / `region_close`) to AG-UI 1.0 events.
 */

export type ResponseRegionKind = "thinking" | "content" | "tool_call";
export type ResponseRegionPhase = "open" | "chunk" | "close";

export interface ResponseRegionEvent {
  region: ResponseRegionKind;
  phase: ResponseRegionPhase;
  delta?: string;
  toolName?: string;
}

export interface AgUiStreamEvent {
  event_type:
    | "THINKING_START"
    | "THINKING_TEXT_MESSAGE_CONTENT"
    | "THINKING_END"
    | "TEXT_MESSAGE_START"
    | "TEXT_MESSAGE_CONTENT"
    | "TEXT_MESSAGE_END"
    | "TOOL_CALL_START"
    | "TOOL_CALL_ARGS"
    | "TOOL_CALL_END";
  delta?: string;
  toolName?: string;
}

export function mapRegionEventToAgUi(ev: ResponseRegionEvent): AgUiStreamEvent {
  if (ev.region === "thinking") {
    if (ev.phase === "open") return { event_type: "THINKING_START" };
    if (ev.phase === "close") return { event_type: "THINKING_END" };
    return { event_type: "THINKING_TEXT_MESSAGE_CONTENT", delta: ev.delta ?? "" };
  }
  if (ev.region === "tool_call") {
    if (ev.phase === "open") return { event_type: "TOOL_CALL_START", toolName: ev.toolName };
    if (ev.phase === "close") return { event_type: "TOOL_CALL_END", toolName: ev.toolName };
    return { event_type: "TOOL_CALL_ARGS", delta: ev.delta ?? "", toolName: ev.toolName };
  }
  if (ev.phase === "open") return { event_type: "TEXT_MESSAGE_START" };
  if (ev.phase === "close") return { event_type: "TEXT_MESSAGE_END" };
  return { event_type: "TEXT_MESSAGE_CONTENT", delta: ev.delta ?? "" };
}

export interface ParsedAssistantReply {
  role: "assistant";
  content: string;
  reasoning_content: string | null;
  tool_calls: unknown[];
}

export function parseAssistantTextFallback(raw: string): ParsedAssistantReply {
  let working = raw;
  const reasoningParts: string[] = [];

  for (const regex of [
    /<\|channel\|>thought\s*([\s\S]*?)<channel\|>/gi,
    /<think>([\s\S]*?)<\/think>/gi,
  ]) {
    working = working.replace(regex, (_, group: string) => {
      const cleaned = group.trim();
      if (cleaned) reasoningParts.push(cleaned);
      return "";
    });
  }

  const toolCalls: unknown[] = [];
  working = working.replace(/<tool_call>([\s\S]*?)<\/tool_call>/gi, (_, group: string) => {
    const trimmed = group.trim();
    if (trimmed) {
      try {
        toolCalls.push(JSON.parse(trimmed));
      } catch {
        toolCalls.push({ raw: trimmed });
      }
    }
    return "";
  });

  return {
    role: "assistant",
    content: working.trim(),
    reasoning_content: reasoningParts.length > 0 ? reasoningParts.join("\n\n") : null,
    tool_calls: toolCalls,
  };
}
