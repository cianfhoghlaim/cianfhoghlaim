// Modular OCR Ensemble leaf clients (`baml_src/clients/ocr_ensemble.baml`).
//
// Concrete HTTP REST adapters for the BIEP v3 4-path OCR/VLM ensemble:
//   - `Docling`: IBM Docling REST API (`:5001`, DocTags XML layout specialist)
//   - `Unstract`: Unstract Prompt Studio workflow REST API (`:8000`)
// Composite fallback wrappers (`DoclingEnsembleClient`, `UnstractEnsembleClient`)
// are declared in `baml_src/clients.baml`.

client<llm> Docling {
  provider "openai"
  options {
    base_url env.DOCLING_URL
    api_key env.DOCLING_API_KEY
    model "docling"
  }
  retry_policy Tier3
}

client<llm> Unstract {
  provider "openai"
  options {
    base_url env.UNSTRACT_API_URL
    api_key env.UNSTRACT_API_KEY
    model env.UNSTRACT_DEPLOYMENT_ID
  }
  retry_policy Tier3
}
