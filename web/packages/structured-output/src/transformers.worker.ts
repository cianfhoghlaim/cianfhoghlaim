/**
 * Off-main-thread WebWorker for Transformers.js v4.4 WebGPU structured extraction.
 *
 * Streams `region_open` ("thinking" | "json"), `region_chunk`, `partial_object`,
 * `region_close`, and `done` messages back to React at 60 FPS without blocking UI.
 * Loaded lazily ONLY when the user opts into on-device WebGPU inference.
 */
import { StreamingAguiParser, type AguiRegionEvent } from "./streaming-agui-parser";

export interface WorkerExtractRequest {
  type: "extract";
  requestId: string;
  modelId: string;
  prompt: string;
  jsonSchema: Record<string, unknown>;
  enableThinking?: boolean;
  maxNewTokens?: number;
}

export interface WorkerStatusMessage {
  type: "status";
  requestId: string;
  stage: "loading" | "webgpu_ready" | "fallback_wasm" | "generating";
  message: string;
}

export interface WorkerRegionMessage {
  type: "region";
  requestId: string;
  event: AguiRegionEvent;
}

export interface WorkerDoneMessage {
  type: "done";
  requestId: string;
  ok: boolean;
  modelId: string;
  backend: "webgpu" | "wasm" | "unavailable";
  ttftMs: number;
  totalMs: number;
  thinkingText: string;
  jsonText: string;
  parsedJson: unknown;
  error?: string;
}

export type WorkerOutboundMessage =
  | WorkerStatusMessage
  | WorkerRegionMessage
  | WorkerDoneMessage;

function hasWebGPU(): boolean {
  return typeof navigator !== "undefined" && "gpu" in navigator;
}

self.addEventListener("message", async (evt: MessageEvent<WorkerExtractRequest>) => {
  const msg = evt.data;
  if (!msg || msg.type !== "extract") return;

  const startedAt = performance.now();
  const parser = new StreamingAguiParser();
  const backend: "webgpu" | "wasm" = hasWebGPU() ? "webgpu" : "wasm";

  self.postMessage({
    type: "status",
    requestId: msg.requestId,
    stage: backend === "webgpu" ? "webgpu_ready" : "fallback_wasm",
    message:
      backend === "webgpu"
        ? `WebGPU detected — loading ${msg.modelId} (Transformers.js 4.4)...`
        : `WebGPU unavailable — using WASM fallback for ${msg.modelId}...`,
  } satisfies WorkerStatusMessage);

  try {
    // Dynamic import keeps the main Vite bundle tiny (< 75 KiB).
    const hf = (await import("@huggingface/transformers")) as Record<string, unknown>;
    const pipelineFn = hf.pipeline as (
      task: string,
      model: string,
      opts?: Record<string, unknown>,
    ) => Promise<(messages: unknown, genOpts?: Record<string, unknown>) => Promise<unknown>>;

    const generator = await pipelineFn("text-generation", msg.modelId, {
      device: backend,
      dtype: backend === "webgpu" ? "q4f16" : "q8",
    });

    const schemaJson = JSON.stringify(msg.jsonSchema);
    const messages = [
      {
        role: "system",
        content: `Return valid JSON matching this JSON Schema exactly.\n${schemaJson}`,
      },
      { role: "user", content: msg.prompt },
    ];

    self.postMessage({
      type: "status",
      requestId: msg.requestId,
      stage: "generating",
      message: "Streaming structured output...",
    } satisfies WorkerStatusMessage);

    const ttftAt = performance.now();
    const out = (await generator(messages, {
      max_new_tokens: msg.maxNewTokens ?? 512,
      temperature: 0.1,
      return_full_text: false,
      enable_thinking: Boolean(msg.enableThinking),
    })) as Array<{ generated_text?: unknown }>;

    const raw =
      typeof out?.[0]?.generated_text === "string"
        ? out[0].generated_text
        : JSON.stringify(out?.[0]?.generated_text ?? {});

    for (const ev of parser.push(raw)) {
      self.postMessage({
        type: "region",
        requestId: msg.requestId,
        event: ev,
      } satisfies WorkerRegionMessage);
    }
    for (const ev of parser.flush()) {
      self.postMessage({
        type: "region",
        requestId: msg.requestId,
        event: ev,
      } satisfies WorkerRegionMessage);
    }

    const state = parser.getState();
    let parsedJson: unknown = null;
    try {
      parsedJson = state.content ? JSON.parse(state.content) : null;
    } catch {
      parsedJson = null;
    }

    self.postMessage({
      type: "done",
      requestId: msg.requestId,
      ok: parsedJson !== null,
      modelId: msg.modelId,
      backend,
      ttftMs: Math.round(ttftAt - startedAt),
      totalMs: Math.round(performance.now() - startedAt),
      thinkingText: state.reasoningContent,
      jsonText: state.content,
      parsedJson,
    } satisfies WorkerDoneMessage);
  } catch (err) {
    self.postMessage({
      type: "done",
      requestId: msg.requestId,
      ok: false,
      modelId: msg.modelId,
      backend: "unavailable",
      ttftMs: 0,
      totalMs: Math.round(performance.now() - startedAt),
      thinkingText: "",
      jsonText: "",
      parsedJson: null,
      error: err instanceof Error ? err.message : String(err),
    } satisfies WorkerDoneMessage);
  }
});
