/**
 * Thinking-aware structured output runner built on `@huggingface/transformers@4.4.0`
 * and `@huggingface/transformers-structured-output@4.4.0`.
 */
import { pipeline, type TextGenerationPipeline } from "@huggingface/transformers";
import { StructuredOutputProcessor } from "@huggingface/transformers-structured-output";
import { z } from "zod";
import { type ModelHostScope, resolveScopedPipelineEnv, type ScopedPipelineEnv } from "./host-env";

export interface ChatMessage {
  role: "system" | "user" | "assistant";
  content: string;
}

export interface CreateStructuredPipelineOptions {
  modelId: string;
  scope?: ModelHostScope;
  envOverrides?: ScopedPipelineEnv;
  device?: "webgpu" | "wasm" | "cpu";
  dtype?: "q4f16" | "q4" | "fp16" | "fp32";
}

export async function createStructuredPipeline(
  opts: CreateStructuredPipelineOptions,
): Promise<TextGenerationPipeline> {
  const scopedEnv = resolveScopedPipelineEnv(opts.scope ?? "public_hf_hub", opts.envOverrides);
  return (await pipeline("text-generation", opts.modelId, {
    device: opts.device,
    dtype: opts.dtype,
    env: scopedEnv,
  } as Record<string, unknown>)) as unknown as TextGenerationPipeline;
}

export interface GenerateStructuredOptions<TSchema extends z.ZodTypeAny> {
  schema: TSchema;
  messages: ChatMessage[];
  enableThinking?: boolean;
  maxNewTokens?: number;
}

export interface StructuredGenerationResult<TData> {
  data: TData;
  reasoningContent: string | null;
  rawContent: string;
  toolCalls: unknown[];
}

export async function generateStructured<TSchema extends z.ZodTypeAny>(
  generator: TextGenerationPipeline,
  opts: GenerateStructuredOptions<TSchema>,
): Promise<StructuredGenerationResult<z.infer<TSchema>>> {
  const enableThinking = opts.enableThinking ?? true;
  const jsonSchema = z.toJSONSchema(opts.schema);

  // Per Transformers.js 4.4 contract: construct a fresh processor per call.
  const processor = new StructuredOutputProcessor(
    generator.tokenizer,
    {
      type: "json_schema",
      json_schema: jsonSchema,
    },
    { enable_thinking: enableThinking },
  );

  const [output] = (await generator(opts.messages, {
    max_new_tokens: opts.maxNewTokens ?? 1024,
    tokenizer_encode_kwargs: { enable_thinking: enableThinking },
    logits_processor: processor,
  } as Record<string, unknown>)) as Array<{
    generated_text: Array<{
      role: string;
      content: string;
      reasoning_content?: string;
      tool_calls?: unknown[];
    }>;
  }>;

  const reply = output.generated_text.at(-1);
  if (!reply) {
    throw new Error("Structured generation returned empty assistant message list.");
  }

  return {
    data: opts.schema.parse(JSON.parse(reply.content)),
    reasoningContent: reply.reasoning_content ?? null,
    rawContent: reply.content,
    toolCalls: reply.tool_calls ?? [],
  };
}
