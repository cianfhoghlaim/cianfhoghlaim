# Beelzebub — Zero-False-Positive AI Deception & Canary Tripwires (`v3.9.1`)

Isolated (`internal: true` zero-egress bridge, `runtime: ${OCI_SANDBOX_RUNTIME:-runc}`, 64 MB RAM cap, `beelzebubCloud.enabled: false`) canary listener exposing decoy SSH (`127.0.0.1:2222`) and decoy MCP/Admin HTTP (`127.0.0.1:8899`) traps. Any packet hitting these listeners is logged as structured JSON in `beelzebub_logs` for instant CrowdSec ban escalation.
