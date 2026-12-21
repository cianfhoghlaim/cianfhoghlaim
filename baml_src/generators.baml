// Canonical BAML codegen targets (single source of truth for Python + TypeScript).
// Emits:
//   - <repo_root>/baml_client/              (flat `from baml_client import b, types`)
//   - <repo_root>/baml_client/baml_client/  (nested wheel compat `from baml_client.baml_client import b`)
//   - <repo_root>/baml_client_ts/baml_client/ (TypeScript + Zod)

generator target_py {
  output_type "python/pydantic"
  output_dir ".."
  version "0.226.3"
  default_client_mode "async"
}

generator target_py_nested {
  output_type "python/pydantic"
  output_dir "../baml_client"
  version "0.226.3"
  default_client_mode "async"
}

generator target_ts {
  output_type "typescript"
  output_dir "../baml_client_ts"
  version "0.226.3"
  default_client_mode "async"
}
