// BAML client definitions for the local Unsloth Studio / llama-swap Gemma 4 backend.
//
// Routes VL and text extraction calls to Gemma 4 GGUFs (26B-A4B & 12B) with
// Metal GPU offload and `--mmproj` vision projectors.
//
// MODEL_REGISTRY mapping:
//   `gemma-4-26B-A4B` -> MODEL_REGISTRY -> ocr_vision/default & text_llm/fallback
//   `gemma-4-12B`     -> MODEL_REGISTRY -> text_llm/fallback_medium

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

// Consolidated Tuatha Media-Intel clients (falling back cleanly to Unsloth Studio :8888 Gemma 4 Vision)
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
