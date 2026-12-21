// Modular Image-Generation clients (`baml_src/clients/image_gen.baml`).
//
// Maps the 5 `MODEL_REGISTRY` `image_gen` roles to the local image server (`:8890`):
//   - role="default"   -> flux2-dev       (subject illustrations)
//   - role="fast"      -> z-image-turbo   (fast iteration)
//   - role="bilingual" -> svg-diagram-bilingual (bilingual EN/GA diagrams)
//   - role="legacy"    -> sdxl            (legacy SDXL)
//   - role="diagrams"  -> fibo            (FIBO 2D diagrams & PBR textures)
//
// Companion extraction schemas (`ImageAssetMetadata`, `StyleMatchVariants`) live in
// `baml_src/processing/creative_assets/image_asset_metadata.baml`.

client<llm> InvokeAILocalImageGen {
  provider "openai-generic"
  options {
    base_url "http://localhost:8890/v1"
    api_key "local-image-server"
    model "local/image/flux2-dev"
  }
  retry_policy Tier3
}

client<llm> ImageGenDefault {
  provider "openai-generic"
  options {
    base_url "http://localhost:8890/v1"
    api_key "local-image-server"
    model "local/image/flux2-dev"
  }
  retry_policy Tier3
}

client<llm> ImageGenFast {
  provider "openai-generic"
  options {
    base_url "http://localhost:8890/v1"
    api_key "local-image-server"
    model "local/image/z-image-turbo"
  }
  retry_policy Tier3
}

client<llm> ImageGenBilingual {
  provider "openai-generic"
  options {
    base_url "http://localhost:8890/v1"
    api_key "local-image-server"
    model "local/image/svg-diagram-bilingual"
  }
  retry_policy Tier3
}

client<llm> ImageGenLegacy {
  provider "openai-generic"
  options {
    base_url "http://localhost:8890/v1"
    api_key "local-image-server"
    model "local/image/sdxl"
  }
  retry_policy Tier3
}

client<llm> ImageGenDiagrams {
  provider "openai-generic"
  options {
    base_url "http://localhost:8890/v1"
    api_key "local-image-server"
    model "local/image/fibo"
  }
  retry_policy Tier3
}
