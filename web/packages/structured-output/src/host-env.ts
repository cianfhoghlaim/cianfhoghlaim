/**
 * Per-pipeline scoped `env` loading configurations matching Transformers.js 4.4 (PR #1717).
 *
 * Isolates public Hugging Face Hub models (never leaking tokens) from private
 * self-hosted Pangolin/Garage hosts and zero-egress `stedding/` air-gapped vaults.
 */

export type ModelHostScope = "public_hf_hub" | "private_pangolin" | "airgapped_stedding";

export interface ScopedPipelineEnv {
  cacheDir?: string;
  remoteHost?: string;
  remotePathTemplate?: string;
  localModelPath?: string;
  allowRemoteModels?: boolean;
  allowLocalModels?: boolean;
  hfToken?: string | null;
}

export const PUBLIC_HF_HUB_ENV: ScopedPipelineEnv = {
  cacheDir: "./stedding/models/hf-public",
  hfToken: null,
  allowRemoteModels: true,
  allowLocalModels: true,
};

export const PRIVATE_PANGOLIN_HOST_ENV: ScopedPipelineEnv = {
  remoteHost:
    typeof process !== "undefined" && process.env.CIANFHOGHLAIM_MODEL_HOST
      ? process.env.CIANFHOGHLAIM_MODEL_HOST
      : "https://models.cianfhoghlaim.ie",
  cacheDir: "./stedding/models/cianfhoghlaim-private",
  allowRemoteModels: true,
  allowLocalModels: true,
};

export const AIRGAPPED_STEDDING_ENV: ScopedPipelineEnv = {
  localModelPath: "./stedding/models/local-onnx",
  cacheDir: "./stedding/models/local-onnx",
  allowRemoteModels: false,
  allowLocalModels: true,
  hfToken: null,
};

export function resolveScopedPipelineEnv(
  scope: ModelHostScope,
  overrides: ScopedPipelineEnv = {},
): ScopedPipelineEnv {
  const base =
    scope === "airgapped_stedding"
      ? AIRGAPPED_STEDDING_ENV
      : scope === "private_pangolin"
        ? PRIVATE_PANGOLIN_HOST_ENV
        : PUBLIC_HF_HUB_ENV;

  if (scope === "airgapped_stedding") {
    return {
      ...base,
      ...overrides,
      allowRemoteModels: false,
      hfToken: null,
    };
  }
  return { ...base, ...overrides };
}
