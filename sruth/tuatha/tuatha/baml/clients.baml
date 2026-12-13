// tuatha/baml/clients.baml — canonical BAML client registry for sruth/tuatha.
//
// Aligned with root `baml_src/clients.baml` and `cianfhoghlaim.model_registry`:
//   Tier 1: Google AI Ultra / AI Studio Gemini (`AIStudioGemini35Flash`, `GoogleAIUltraCarbon`, `GoogleAIUltraNeon`)
//   Tier 2: Vertex AI Gemini (`VertexGemini35Flash`)
//   Tier 3: Local Unsloth Studio Gemma 4 (`UnslothGemma4`, `UnslothGemma4Light`, `UnslothGemma4E2B`)

retry_policy TuathaTier1 {
  max_retries 2
  strategy {
    type exponential_backoff
    delay_ms 500
    multiplier 2
    max_delay_ms 10000
  }
}

retry_policy TuathaTier2 {
  max_retries 2
  strategy {
    type constant_delay
    delay_ms 1000
  }
}

retry_policy TuathaTier3 {
  max_retries 2
  strategy {
    type constant_delay
    delay_ms 1500
  }
}

client<llm> AIStudioGemini35Flash {
  provider "openai-generic"
  options {
    base_url "https://generativelanguage.googleapis.com/v1beta/openai"
    api_key  env.GEMINI_API_KEY
    model    "gemini-3.5-flash"
    temperature 0.2
    top_p    0.95
  }
  retry_policy TuathaTier1
}

client<llm> GoogleAIUltraCarbon {
  provider "openai-generic"
  options {
    base_url "https://generativelanguage.googleapis.com/v1beta/openai"
    api_key  env.GEMINI_API_KEY
    model    "gemini-2.5-pro"
    temperature 0.2
    top_p    0.95
  }
  retry_policy TuathaTier1
}

client<llm> GoogleAIUltraNeon {
  provider "openai-generic"
  options {
    base_url "https://generativelanguage.googleapis.com/v1beta/openai"
    api_key  env.GEMINI_API_KEY
    model    "gemini-3.5-flash"
    temperature 0.2
    top_p    0.95
  }
  retry_policy TuathaTier1
}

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
  retry_policy TuathaTier2
}

client<llm> UnslothGemma4 {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-26B-A4B-it-GGUF"
    temperature 0.1
    top_p    0.95
  }
  retry_policy TuathaTier3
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
  retry_policy TuathaTier3
}

client<llm> UnslothGemma4E2B {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-E2B-it-GGUF"
    temperature 0.0
  }
  retry_policy TuathaTier3
}

client<llm> LiteLLMGemma4Vision {
  provider "openai-generic"
  options {
    base_url env.LITELLM_BASE_URL
    api_key  env.LITELLM_API_KEY
    model    "local/ocr/gemma-4-26B-A4B-vision"
    temperature 0.0
  }
  retry_policy TuathaTier2
}

client<llm> olmocr_2_7b {
  provider "openai-generic"
  options {
    base_url env.LITELLM_BASE_URL
    api_key  env.LITELLM_API_KEY
    model    "local/vision/olmocr-2-7b-1025"
  }
  retry_policy TuathaTier2
}

client<llm> molmo2_8b {
  provider "openai-generic"
  options {
    base_url env.LITELLM_BASE_URL
    api_key  env.LITELLM_API_KEY
    model    "local/vision/molmo2-8b"
  }
  retry_policy TuathaTier2
}

// Canonical 3-tier primary chain
client<llm> Primary {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

client<llm> primary {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

client<llm> ExtractEn {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

// Role-based agent clients
client<llm> hackathon_agent {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

client<llm> subject_agent {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

client<llm> educational_agent {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> media_descriptor {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeon
      VertexGemini35Flash
      LiteLLMGemma4Vision
      UnslothGemma4
    ]
  }
}

// ANAM capture clients (env-overridable vision & mapping roles:
// env.VISION_MODEL_HADES / env.VISION_MODEL_COMIC / env.VISION_MODEL_GBA)
client<llm> HadesBoonEnvOverride {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    env.VISION_MODEL_HADES
    temperature 0.0
  }
  retry_policy TuathaTier3
}

client<llm> ComicParticleEnvOverride {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    env.VISION_MODEL_COMIC
    temperature 0.0
  }
  retry_policy TuathaTier3
}

client<llm> GbaMagicEnvOverride {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    env.VISION_MODEL_GBA
    temperature 0.0
  }
  retry_policy TuathaTier3
}

client<llm> HadesBoonClient {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeon
      LiteLLMGemma4Vision
      UnslothGemma4
    ]
  }
}

client<llm> ComicParticleClient {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeon
      LiteLLMGemma4Vision
      UnslothGemma4
    ]
  }
}

client<llm> GbaMagicClient {
  provider fallback
  options {
    strategy [
      UnslothGemma4E2B
      UnslothGemma4Light
      AIStudioGemini35Flash
    ]
  }
}

client<llm> AnamMapClient {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> XmenSceneClient {
  provider fallback
  options {
    strategy [
      GoogleAIUltraNeon
      LiteLLMGemma4Vision
      UnslothGemma4
    ]
  }
}

client<llm> hades_boon {
  provider fallback
  options {
    strategy [
      HadesBoonClient
    ]
  }
}

client<llm> xmen_scene {
  provider fallback
  options {
    strategy [
      XmenSceneClient
    ]
  }
}
