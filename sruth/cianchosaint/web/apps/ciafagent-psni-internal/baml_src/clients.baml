// ciafagent-psni-internal/baml_src/clients.baml
// INTERNAL CLEARANCE — Zero cloud egress. Local-only Unsloth Studio Gemma 4 primary.

retry_policy PSNIInternalRetry {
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
  retry_policy PSNIInternalRetry
}

client<llm> UnslothGemma4Light {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-E4B-it-GGUF"
    temperature 0.0
  }
  retry_policy PSNIInternalRetry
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

client<llm> PSNIPolicingBoard {
  provider "openai-generic"
  options {
    base_url "https://policing-board.cianchosaint.ie/v1"
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-E4B-it-GGUF"
    temperature 0.0
  }
  retry_policy PSNIInternalRetry
}
