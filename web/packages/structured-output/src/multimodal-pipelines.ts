/**
 * Helpers for the new multimodal models highlighted in Transformers.js 4.4 (video 07:49):
 * - Cohere Transcribe 2.0 Nano (ASR with verbatim/clean transcripts & word timing)
 * - Gradium Phonon 31M (TTS with speaker embeddings)
 * - versorMT-EU10 (direct translation across 10 European languages)
 */
import { pipeline } from "@huggingface/transformers";
import { type ModelHostScope, resolveScopedPipelineEnv, type ScopedPipelineEnv } from "./host-env";

export const TRANSFORMERS_44_MULTIMODAL_MODELS = {
  asrNano: "onnx-community/cohere-transcribe-2.0-nano-ONNX",
  asrFull: "onnx-community/cohere-transcribe-2.0-ONNX",
  ttsPhonon: "onnx-community/phonon-31m-en-ONNX",
  translationEu10: "onnx-community/versorMT-EU10-ONNX",
} as const;

export interface ScopedMultimodalOptions {
  scope?: ModelHostScope;
  envOverrides?: ScopedPipelineEnv;
  modelId?: string;
}

export async function createCohereTranscribePipeline(opts: ScopedMultimodalOptions = {}) {
  const env = resolveScopedPipelineEnv(opts.scope ?? "public_hf_hub", opts.envOverrides);
  return pipeline(
    "automatic-speech-recognition",
    opts.modelId ?? TRANSFORMERS_44_MULTIMODAL_MODELS.asrNano,
    { env } as Record<string, unknown>,
  );
}

export async function createPhononTtsPipeline(opts: ScopedMultimodalOptions = {}) {
  const env = resolveScopedPipelineEnv(opts.scope ?? "public_hf_hub", opts.envOverrides);
  return pipeline(
    "text-to-speech",
    opts.modelId ?? TRANSFORMERS_44_MULTIMODAL_MODELS.ttsPhonon,
    { env } as Record<string, unknown>,
  );
}

export async function createVersorTranslationPipeline(opts: ScopedMultimodalOptions = {}) {
  const env = resolveScopedPipelineEnv(opts.scope ?? "public_hf_hub", opts.envOverrides);
  return pipeline(
    "translation",
    opts.modelId ?? TRANSFORMERS_44_MULTIMODAL_MODELS.translationEu10,
    { env } as Record<string, unknown>,
  );
}
