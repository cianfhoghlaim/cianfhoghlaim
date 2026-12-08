// ciafagent-ga-internal/baml_src/clients.baml
// INTERNAL CLEARANCE — Zero cloud egress. Local-only Unsloth Studio Gemma 4 primary.

retry_policy GAInternalRetry {
  max_retries 3
  strategy {
    type exponential_backoff
    delay_ms 500
    multiplier 2
    max_delay_ms 5000
  }
}

client<llm> UnslothGemma4 {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-26B-A4B-it-GGUF"
    temperature 0.1
  }
  retry_policy GAInternalRetry
}

client<llm> UnslothGemma4Light {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-E4B-it-GGUF"
    temperature 0.0
  }
  retry_policy GAInternalRetry
}

client<llm> Primary {
  provider fallback
  options {
    strategy [
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}

// Internal-only PULSE schema lookup client (air-gapped endpoint)
client<llm> GAPulseLookup {
  provider "openai-generic"
  options {
    base_url "https://pulse-internal.cianchosaint.ie/v1"
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-E4B-it-GGUF"
    temperature 0.0
  }
  retry_policy GAInternalRetry
}

// Internal circulars lookup (offline Unsloth Studio Gemma 4)
client<llm> GACircularsLookup {
  provider fallback
  options {
    strategy [
      UnslothGemma4Light
      UnslothGemma4
    ]
  }
}
