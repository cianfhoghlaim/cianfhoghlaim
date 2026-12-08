// ciafagent-self-host/baml_src/clients.baml
// SELF-HOST AIR-GAPPED CLEARANCE — Local-only Unsloth Studio Gemma 4. Zero external API calls.

retry_policy SHRetry {
  max_retries 2
  strategy {
    type constant_delay
    delay_ms 1000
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
  retry_policy SHRetry
}

client<llm> UnslothGemma4Light {
  provider "openai-generic"
  options {
    base_url env.UNSLOTH_BASE_URL
    api_key  env.UNSLOTH_API_KEY
    model    "unsloth/gemma-4-E4B-it-GGUF"
    temperature 0.0
  }
  retry_policy SHRetry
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

client<llm> SHLocalUnsloth {
  provider fallback
  options {
    strategy [
      UnslothGemma4
      UnslothGemma4Light
    ]
  }
}
