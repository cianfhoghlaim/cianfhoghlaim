// ciafagent-api/baml_src/clients.baml
// Canonical 3-tier Google AI Ultra -> Vertex AI -> Unsloth Studio Gemma 4 chain.

retry_policy APIRetry {
  max_retries 3
  strategy {
    type exponential_backoff
    delay_ms 500
    multiplier 2
    max_delay_ms 15000
  }
}

client<llm> AIStudioGemini35Flash {
  provider "openai-generic"
  options {
    base_url "https://generativelanguage.googleapis.com/v1beta/openai"
    api_key  env.GEMINI_API_KEY
    model    "gemini-3.5-flash"
    temperature 0.1
  }
  retry_policy APIRetry
}

client<llm> VertexGemini35Flash {
  provider "vertex-ai"
  options {
    model       env.GEMINI_MODEL
    credentials env.GOOGLE_APPLICATION_CREDENTIALS
    project     env.GOOGLE_CLOUD_PROJECT
    location    env.GOOGLE_CLOUD_LOCATION
    temperature 0.1
  }
  retry_policy APIRetry
}

client<llm> UnslothGemma4 {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-26B-A4B-it-GGUF"
    temperature 0.1
  }
  retry_policy APIRetry
}

client<llm> UnslothGemma4Light {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-E4B-it-GGUF"
    temperature 0.1
  }
  retry_policy APIRetry
}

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

client<llm> APIPrimary {
  provider fallback
  options {
    strategy [
      AIStudioGemini35Flash
      VertexGemini35Flash
      UnslothGemma4
    ]
  }
}

client<llm> APIFallback {
  provider fallback
  options {
    strategy [
      VertexGemini35Flash
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

client<llm> APILocalFallback {
  provider fallback
  options {
    strategy [
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}
