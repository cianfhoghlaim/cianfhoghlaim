// Modular local Unsloth Studio / Metal GPU leaf clients (`baml_src/clients/local_unsloth.baml`).
//
// Concrete leaf clients for local Gemma 4 GGUFs (26B-A4B & 12B/E4B) and
// Tuatha Media-Intel vision endpoints. Composite 3-tier fallback strategies
// (`HadesBoonClient`, `ComicParticleClient`, `GbaMagicClient`, `XmenSceneClient`,
// `AnamMapClient`) are declared in `baml_src/clients.baml`.

client<llm> LlamaSwapClient {
  provider openai
  options {
    api_key env.LLAMASWAP_API_KEY
    base_url env.LLAMASWAP_BASE_URL
    model "gemma-4-26B-A4B"
    temperature 0.1
  }
  retry_policy Tier3
}

client<llm> LlamaSwapOCRClient {
  provider openai
  options {
    api_key env.LLAMASWAP_API_KEY
    base_url env.LLAMASWAP_BASE_URL
    model "gemma-4-26B-A4B"
    temperature 0.1
  }
  retry_policy Tier3
}

client<llm> LlamaSwapExtractionClient {
  provider openai
  options {
    api_key env.LLAMASWAP_API_KEY
    base_url env.LLAMASWAP_BASE_URL
    model "gemma-4-12B"
    temperature 0.1
  }
  retry_policy Tier3
}

client<llm> LlamaSwapReasoningClient {
  provider openai
  options {
    api_key env.LLAMASWAP_API_KEY
    base_url env.LLAMASWAP_BASE_URL
    model "gemma-4-26B-A4B"
    temperature 0.1
  }
  retry_policy Tier3
}

client<llm> HadesBoonLlamaSwap {
  provider "openai-generic"
  options {
    base_url env.LLAMASWAP_BASE_URL
    api_key env.LLAMASWAP_API_KEY
    model env.VISION_MODEL_HADES
    max_tokens 1024
    temperature 0.0
  }
  retry_policy Tier3
}

client<llm> ComicParticleLlamaSwap {
  provider "openai-generic"
  options {
    base_url env.LLAMASWAP_BASE_URL
    api_key env.LLAMASWAP_API_KEY
    model env.VISION_MODEL_COMIC
    max_tokens 1024
    temperature 0.0
  }
  retry_policy Tier3
}

client<llm> GbaMagicLlamaSwap {
  provider "openai-generic"
  options {
    base_url env.LLAMASWAP_BASE_URL
    api_key env.LLAMASWAP_API_KEY
    model env.VISION_MODEL_GBA
    max_tokens 512
    temperature 0.0
  }
  retry_policy Tier3
}

client<llm> XmenSceneLlamaSwap {
  provider "openai-generic"
  options {
    base_url env.LLAMASWAP_BASE_URL
    api_key env.LLAMASWAP_API_KEY
    model env.VISION_MODEL_XMEN
    max_tokens 1024
    temperature 0.0
  }
  retry_policy Tier3
}

client<llm> AnamMapLiteLLM {
  provider "openai-generic"
  options {
    base_url env.LITELLM_BASE_URL
    api_key env.LITELLM_API_KEY
    model env.TEXT_MODEL_DEFAULT
    max_tokens 2048
    temperature 0.2
  }
  retry_policy Tier1
}
