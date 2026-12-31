# `@cianfhoghlaim/structured-output`

TypeScript / WebGPU / Bun structured-output package built on **Transformers.js v4.4.0** (`9P0eQm-Jxcc`):
- `host-env.ts` — Per-pipeline scoped `env` isolation (`PUBLIC_HF_HUB_ENV`, `PRIVATE_PANGOLIN_HOST_ENV`, `AIRGAPPED_STEDDING_ENV`).
- `structured-runner.ts` — Thinking-aware `StructuredOutputProcessor` (`enable_thinking: true`) + Zod v4 `z.toJSONSchema()` validation.
- `streaming-agui-parser.ts` — Maps `tokenizer.get_response_parser()` (`region_open` / `region_chunk` / `region_close`) to AG-UI 1.0 streaming events.
- `multimodal-pipelines.ts` — Helpers for Cohere Transcribe 2.0 Nano ASR, Gradium Phonon TTS, and `versorMT-EU10` translation.
