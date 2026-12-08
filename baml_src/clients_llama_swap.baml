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
}

client<llm> LlamaSwapOCRClient {
  provider openai
  options {
    api_key env.LLAMASWAP_API_KEY
    base_url env.LLAMASWAP_BASE_URL
    model "gemma-4-26B-A4B"
    temperature 0.1
  }
}

client<llm> LlamaSwapExtractionClient {
  provider openai
  options {
    api_key env.LLAMASWAP_API_KEY
    base_url env.LLAMASWAP_BASE_URL
    model "gemma-4-12B"
    temperature 0.1
  }
}

client<llm> LlamaSwapReasoningClient {
  provider openai
  options {
    api_key env.LLAMASWAP_API_KEY
    base_url env.LLAMASWAP_BASE_URL
    model "gemma-4-26B-A4B"
    temperature 0.1
  }
}
