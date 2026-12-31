import { describe, expect, test } from "bun:test";
import { resolveScopedPipelineEnv } from "../src/host-env";
import { mapRegionEventToAgUi, parseAssistantTextFallback } from "../src/streaming-agui-parser";

describe("@cianfhoghlaim/structured-output", () => {
  test("isolates public HF Hub token and locks down airgapped stedding scope", () => {
    const pub = resolveScopedPipelineEnv("public_hf_hub");
    expect(pub.hfToken).toBeNull();
    expect(pub.allowRemoteModels).toBe(true);

    const airgap = resolveScopedPipelineEnv("airgapped_stedding", {
      allowRemoteModels: true,
      hfToken: "should-be-stripped",
    });
    expect(airgap.allowRemoteModels).toBe(false);
    expect(airgap.hfToken).toBeNull();
  });

  test("parses Gemma/Qwen thinking blocks and tool calls separately from content", () => {
    const gemmaRaw = `<|channel|>thought\nCompute 17 * 23 = 391<channel|>\n<tool_call>{"city":"Bern"}</tool_call>\n{"answer":391}`;
    const parsedGemma = parseAssistantTextFallback(gemmaRaw);
    expect(parsedGemma.reasoning_content).toBe("Compute 17 * 23 = 391");
    expect(parsedGemma.content).toBe('{"answer":391}');
    expect(parsedGemma.tool_calls).toEqual([{ city: "Bern" }]);

    const qwenRaw = `<think>step 1</think>{"ok":true}`;
    const parsedQwen = parseAssistantTextFallback(qwenRaw);
    expect(parsedQwen.reasoning_content).toBe("step 1");
    expect(parsedQwen.content).toBe('{"ok":true}');
  });

  test("maps Transformers.js 4.4 region events to AG-UI 1.0 streaming events", () => {
    expect(mapRegionEventToAgUi({ region: "thinking", phase: "open" })).toEqual({
      event_type: "THINKING_START",
    });
    expect(mapRegionEventToAgUi({ region: "thinking", phase: "chunk", delta: "hmm" })).toEqual({
      event_type: "THINKING_TEXT_MESSAGE_CONTENT",
      delta: "hmm",
    });
    expect(mapRegionEventToAgUi({ region: "content", phase: "chunk", delta: "{}" })).toEqual({
      event_type: "TEXT_MESSAGE_CONTENT",
      delta: "{}",
    });
    expect(
      mapRegionEventToAgUi({ region: "tool_call", phase: "open", toolName: "weather" }),
    ).toEqual({
      event_type: "TOOL_CALL_START",
      toolName: "weather",
    });
  });
});
