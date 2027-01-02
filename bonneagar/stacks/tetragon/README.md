# Cilium Tetragon — eBPF Runtime Security & Kernel `SIGKILL` (`v1.8.0`)

Linux ARM64 CO-RE eBPF enforcement stack for `arm1-oci` (`quay.io/cilium/tetragon:v1.8.0`), shipping two curated `TracingPolicy` specs under `policies/` to kill Living-off-the-Land network reverse-shell binaries (`nc`, `ncat`, `socat`, `nmap`) in-kernel and audit every open of `/run/secrets/locket/*`.
