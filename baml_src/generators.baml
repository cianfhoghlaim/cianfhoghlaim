// Canonical BAML codegen targets (single source of truth for Python + TypeScript).
// Emits <repo_root>/baml_client/ (Python Pydantic v2) and <repo_root>/baml_client_ts/ (TypeScript).

generator target_py {
  output_type "python/pydantic"
  output_dir ".."
  version "0.226.3"
  default_client_mode "async"
}

generator target_ts {
  output_type "typescript"
  output_dir "../baml_client_ts"
  version "0.226.3"
  default_client_mode "async"
}
