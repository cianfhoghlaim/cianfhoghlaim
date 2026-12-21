// BAML Client Configuration for Cianfhoghlaim (Google AI Ultra -> Vertex AI -> Unsloth Gemma 4)
//
// ============================================================================
// Canonical 3-Tier Google AI Ultra -> Vertex AI -> Unsloth Studio Gemma 4 Chain
// ============================================================================
//   Tier 1: GoogleAIUltraCarbon / GoogleAIUltraNeon / AIStudioGemini35FlashLite
//           (GEMINI_API_KEY via Google AI Ultra / AI Studio)
//   Tier 2: VertexGemini35Flash
//           (GOOGLE_CLOUD_PROJECT + ADC via Vertex AI)
//   Tier 3: UnslothGemma4 / UnslothGemma4Light / UnslothGemma4Vision
//           (Local Unsloth Studio GGUF on Metal GPU :8888/v1)
//
// Modular concrete endpoint clients live under `baml_src/clients/`:
//   - `baml_src/clients/local_unsloth.baml`
//   - `baml_src/clients/ocr_ensemble.baml`
//   - `baml_src/clients/image_gen.baml`
// ============================================================================

retry_policy Simple {
  max_retries 2
  strategy {
    type exponential_backoff
    delay_ms 500
    multiplier 2
  }
}

retry_policy Exponential {
  max_retries 3
  strategy {
    type exponential_backoff
    delay_ms 200
    multiplier 1.5
  }
}

retry_policy Tier1 {
  max_retries 2
  strategy {
    type exponential_backoff
    delay_ms 500
    multiplier 2
    max_delay_ms 10000
  }
}

retry_policy Tier2 {
  max_retries 2
  strategy {
    type constant_delay
    delay_ms 1000
  }
}

retry_policy Tier3 {
  max_retries 2
  strategy {
    type constant_delay
    delay_ms 1500
  }
}

// ----------------------------------------------------------------------------
// Concrete Tier 1: Google AI Ultra & AI Studio Gemini 4 (Carbon / Neon / Hydrogen)
// ----------------------------------------------------------------------------

client<llm> GoogleAIUltraCarbonEnv {
  provider "openai-generic"
  options {
    base_url "https://generativelanguage.googleapis.com/v1beta/openai"
    api_key  env.GEMINI_API_KEY
    model    env.GEMINI_STRONG_MODEL
    temperature 0.2
    top_p    0.95
  }
  retry_policy Tier1
}

client<llm> GoogleAIUltraCarbonDefault {
  provider "openai-generic"
  options {
    base_url "https://generativelanguage.googleapis.com/v1beta/openai"
    api_key  env.GEMINI_API_KEY
    model    "gemini-4-carbon-aistudio"
    temperature 0.2
    top_p    0.95
  }
  retry_policy Tier1
}

client<llm> GoogleAIUltraCarbon {
  provider fallback
  options {
    strategy [
      GoogleAIUltraCarbonEnv
      GoogleAIUltraCarbonDefault
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> GoogleAIUltraNeonEnv {
  provider "openai-generic"
  options {
    base_url "https://generativelanguage.googleapis.com/v1beta/openai"
    api_key  env.GEMINI_API_KEY
    model    env.GEMINI_PRIMARY_MODEL
    temperature 0.2
    top_p    0.95
  }
  retry_policy Tier1
}

// Compat alias — routes to Gemini 4 Neon (`gemini-4-neon-aistudio`).
client<llm> AIStudioGemini35Flash {
  provider "openai-generic"
  options {
    base_url "https://generativelanguage.googleapis.com/v1beta/openai"
    api_key  env.GEMINI_API_KEY
    model    "gemini-4-neon-aistudio"
    temperature 0.2
    top_p    0.95
  }
  retry_policy Tier1
}

client<llm> GoogleAIUltraNeon {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

// Compat alias — routes to Gemini 4 Hydrogen (`gemini-4-hydrogen-aistudio`).
client<llm> AIStudioGemini35FlashLite {
  provider "openai-generic"
  options {
    base_url "https://generativelanguage.googleapis.com/v1beta/openai"
    api_key  env.GEMINI_API_KEY
    model    "gemini-4-hydrogen-aistudio"
    temperature 0.2
    top_p    0.95
  }
  retry_policy Tier1
}

client<llm> GoogleAIUltraHydrogen {
  provider fallback
  options {
    strategy [
      AIStudioGemini35FlashLite
      GoogleAIUltraNeon
      VertexGemini35Flash
      UnslothGemma4Light
    ]
  }
}

// ----------------------------------------------------------------------------
// Concrete Tier 2: Vertex AI Gemini
// ----------------------------------------------------------------------------

client<llm> VertexGemini35Flash {
  provider "vertex-ai"
  options {
    model       env.GEMINI_MODEL
    credentials env.GOOGLE_APPLICATION_CREDENTIALS
    project     env.GOOGLE_CLOUD_PROJECT
    location    env.GOOGLE_CLOUD_LOCATION
    temperature 0.2
    top_p       0.95
  }
  retry_policy Tier2
}

// ----------------------------------------------------------------------------
// Concrete Tier 3: Local Unsloth Studio Gemma 4 (:8888/v1)
// ----------------------------------------------------------------------------

client<llm> UnslothGemma4 {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    env.UNSLOTH_MODEL
    temperature 0.1
    top_p    0.95
  }
  retry_policy Tier3
}

client<llm> UnslothGemma4Light {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-E4B-it-GGUF"
    temperature 0.1
    top_p    0.95
  }
  retry_policy Tier3
}

client<llm> UnslothGemma4Vision {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-26B-A4B-it-GGUF"
    temperature 0.1
  }
  retry_policy Tier3
}

client<llm> OfflineLocalTextDirect {
  provider "openai-generic"
  options {
    base_url "http://localhost:8888/v1"
    api_key  "local-unsloth"
    model    "unsloth/gemma-4-26B-A4B-it-GGUF"
    temperature 0.1
  }
  retry_policy Tier3
}

client<llm> OfflineLocalVisionDirect {
  provider "openai-generic"
  options {
    base_url "http://localhost:8888/v1"
    api_key  "local-unsloth"
    model    "unsloth/gemma-4-E4B-it-GGUF"
    temperature 0.1
  }
  retry_policy Tier3
}

client<llm> OfflineLocalText {
  provider fallback
  options {
    strategy [
      UnslothGemma4
      UnslothGemma4Light
      OfflineLocalTextDirect
      OfflineLocalVisionDirect
    ]
  }
}

client<llm> OfflineLocalVision {
  provider fallback
  options {
    strategy [
      UnslothGemma4Vision
      UnslothGemma4Light
      OfflineLocalVisionDirect
      OfflineLocalTextDirect
    ]
  }
}

// ----------------------------------------------------------------------------
// OCR / VLM — Local Gemma 4 26B-A4B Vision (LiteLLM + Unsloth Studio fallback)
// ----------------------------------------------------------------------------

client<llm> LlamaSwapGemma4VisionLiteLLM {
  provider "openai"
  options {
    base_url env.LITELLM_BASE_URL
    api_key  env.LITELLM_API_KEY
    model    "local/ocr/gemma-4-26B-A4B-vision"
  }
  retry_policy Tier2
}

client<llm> LlamaSwapGemma4Vision {
  provider fallback
  options {
    strategy [
      LlamaSwapGemma4VisionLiteLLM
      UnslothGemma4Vision
      OfflineLocalVisionDirect
    ]
  }
}

client<llm> LocalVision {
  provider fallback
  options {
    strategy [
      LlamaSwapGemma4VisionLiteLLM
      UnslothGemma4Vision
      OfflineLocalVisionDirect
    ]
  }
}

client<llm> LocalVisionGemma4Leaf {
  provider "openai"
  options {
    base_url env.LITELLM_BASE_URL
    api_key  env.LITELLM_API_KEY
    model    "local/vision/gemma-4-26B-A4B"
  }
  retry_policy Simple
}

client<llm> LocalVisionGemma4 {
  provider fallback
  options {
    strategy [
      LocalVisionGemma4Leaf
      LlamaSwapGemma4VisionLiteLLM
      UnslothGemma4Vision
      OfflineLocalVisionDirect
    ]
  }
}

// ----------------------------------------------------------------------------
// TEST mock (deterministic, no network — for `baml-cli test`)
// ----------------------------------------------------------------------------

client<llm> TestMock {
  provider "openai-generic"
  options {
    base_url "http://localhost:0"
    api_key  "test"
    model    "gemma-4-e4b"
  }
  retry_policy Simple
}

// ----------------------------------------------------------------------------
// PRIMARY — Canonical 3-Tier Fallback Chain
// Google AI Ultra / AI Studio Gemini -> Vertex AI Gemini -> Unsloth Gemma 4
// ----------------------------------------------------------------------------

client<llm> Primary {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

client<llm> Default {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

client<llm> LitellmClient {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

// ----------------------------------------------------------------------------
// BIEP v3 & Domain Aliases -> All routed through the canonical 3-tier chain
// ----------------------------------------------------------------------------

client<llm> BIEPV3Extract {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

client<llm> BIEPV3ExtractStrong {
  provider fallback
  options {
    strategy [
      GoogleAIUltraCarbonEnv
      GoogleAIUltraCarbonDefault
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> BIEPV3Vision {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4Vision
      UnslothGemma4Light
      OfflineLocalVisionDirect
    ]
  }
}

client<llm> MediaIntelPrimary {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4Vision
      UnslothGemma4Light
      OfflineLocalVisionDirect
    ]
  }
}

client<llm> ExtractEn {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

client<llm> ExtractEnStrong {
  provider fallback
  options {
    strategy [
      GoogleAIUltraCarbonEnv
      GoogleAIUltraCarbonDefault
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> ArtworkAnalyzer {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      LlamaSwapGemma4Vision
      UnslothGemma4
    ]
  }
}

client<llm> CelticContentFallback {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> ClaudeHaiku {
  provider fallback
  options {
    strategy [
      AIStudioGemini35FlashLite
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4Light
    ]
  }
}

client<llm> Extractor {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> ExtractorFast {
  provider fallback
  options {
    strategy [
      AIStudioGemini35FlashLite
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4Light
    ]
  }
}

client<llm> FastAnalyzer {
  provider fallback
  options {
    strategy [
      AIStudioGemini35FlashLite
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4Light
    ]
  }
}

client<llm> FastExtraction {
  provider fallback
  options {
    strategy [
      AIStudioGemini35FlashLite
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4Light
    ]
  }
}

client<llm> Gemini2FlashAlias {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> LiteLLM {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> OideachaisDefault {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> VisionExtractor {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeonEnv
      AIStudioGemini35Flash
      VertexGemini35Flash
      LlamaSwapGemma4Vision
    ]
  }
}

// ----------------------------------------------------------------------------
// Tuatha Media-Intel & OCR Ensemble Composite Fallback Chains
// (leaf clients live in `baml_src/clients/local_unsloth.baml` and `ocr_ensemble.baml`)
// ----------------------------------------------------------------------------

client<llm> HadesBoonClient {
  provider fallback
  options {
    strategy [
      OfflineLocalVision
      HadesBoonLlamaSwap
      MediaIntelPrimary
    ]
  }
}

client<llm> ComicParticleClient {
  provider fallback
  options {
    strategy [
      OfflineLocalVision
      ComicParticleLlamaSwap
      MediaIntelPrimary
    ]
  }
}

client<llm> GbaMagicClient {
  provider fallback
  options {
    strategy [
      OfflineLocalVision
      GbaMagicLlamaSwap
      MediaIntelPrimary
    ]
  }
}

client<llm> XmenSceneClient {
  provider fallback
  options {
    strategy [
      OfflineLocalVision
      XmenSceneLlamaSwap
      MediaIntelPrimary
    ]
  }
}

client<llm> AnamMapClient {
  provider fallback
  options {
    strategy [
      OfflineLocalText
      AnamMapLiteLLM
      Primary
    ]
  }
}

client<llm> DoclingEnsembleClient {
  provider fallback
  options {
    strategy [
      Docling
      BIEPV3Vision
    ]
  }
}

client<llm> UnstractEnsembleClient {
  provider fallback
  options {
    strategy [
      Unstract
      BIEPV3Extract
    ]
  }
}

client<llm> Vertex {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> Unsloth {
  provider fallback
  options {
    strategy [
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}
