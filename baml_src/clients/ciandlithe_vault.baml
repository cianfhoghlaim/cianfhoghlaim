// Zero-Egress Local Vault Client for `sruth/ciandlithe` Zone-B Processing.
//
// Declared ONCE in the flat global BAML namespace (`baml_src/**/*.baml`).
// Strictly loopback-only (`http://127.0.0.1:8888/v1`) with ZERO cloud fallback
// and NO external API retry targets. `retry_policy Tier3` retries the same
// local Unsloth Studio Gemma 4 endpoint only.

client<llm> UnslothVaultOnly {
  provider "openai-generic"
  options {
    base_url "http://127.0.0.1:8888/v1"
    api_key  "none"
    model    "unsloth/gemma-4-26B-A4B-it-GGUF"
    temperature 0.1
  }
  retry_policy Tier3
}
