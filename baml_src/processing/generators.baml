// Unified BAML Generator Configuration for the Cianfhoghlaim Monorepo (+ sruth/* flows)
// Generates Python (Pydantic v2) and TypeScript clients from root baml_src/

generator target_py {
  output_type python/pydantic
  output_dir "../baml_client"
  version "0.226.3"
  default_client_mode async
}

generator target_ts {
  output_type typescript
  output_dir "../baml_client_ts"
  version "0.226.3"
  default_client_mode async
}
