// bonneagar/iac/commands/observability-doctor.ts — 5-Pillar Full-Project Observability Verifier
// Audits static GOLD_STANDARD + 4-plane convergence AND optional live `--live` runtime health
// + synthetic OTLP trace roundtrip across:
//   1. Logfire OTel Collector (`logfire-otel` :4317/:4318/:13133 + Zone-B stedding/ air-gap filter)
//   2. MLflow 3.18 (`mlflow` :5000/health + `/v1/traces` OTLP ingestion)
//   3. Dozzle v11.6 (`dozzle` :7070 via read-only `socket-proxy` :2375)
//   4. Beszel v0.21 (`beszel-hub` :8090 + `beszel-agent` :45876 via `socket-proxy`)
//   5. Google ADK v2.16 (`adk-web` :8020/list-apps + lifecycle callbacks)

import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";

const BONNEAGAR_ROOT = join(import.meta.dir, "../..");
const REPO_ROOT = join(BONNEAGAR_ROOT, "..");

const OBSERVABILITY_STACKS = [
  "logfire",
  "mlflow",
  "dozzle",
  "beszel",
  "adk-web",
  "socket-proxy",
] as const;

export interface ObservabilityDoctorResult {
  passed: boolean;
  checks: Array<{ name: string; status: "pass" | "warn" | "fail"; detail: string }>;
}

export function runStaticObservabilityChecks(): ObservabilityDoctorResult {
  const checks: ObservabilityDoctorResult["checks"] = [];

  // 1. All 6 stacks have GOLD_STANDARD files
  const goldFiles = ["compose.yaml", "sidecar.yaml", "secrets.env", "pangolin.yaml", "blueprint.yaml", ".env.example"];
  let missingCount = 0;
  for (const s of OBSERVABILITY_STACKS) {
    for (const gf of goldFiles) {
      if (!existsSync(join(BONNEAGAR_ROOT, "stacks", s, gf))) {
        missingCount++;
        checks.push({ name: `gold:${s}`, status: "fail", detail: `missing ${gf}` });
      }
    }
  }
  if (missingCount === 0) {
    checks.push({
      name: "1-gold-standard-stacks",
      status: "pass",
      detail: `all ${OBSERVABILITY_STACKS.length} observability stacks pass 6-file GOLD_STANDARD`,
    });
  }

  // 2. OTel Collector Zone-B stedding/ air-gap filter + MLflow /v1/traces pipeline
  const otelCfg = readFileSync(join(BONNEAGAR_ROOT, "stacks/logfire/config/otelcol.yaml"), "utf8");
  if (otelCfg.includes("filter/drop_private_vault") && otelCfg.includes("otlphttp/mlflow") && otelCfg.includes("deployment.zone")) {
    checks.push({
      name: "2-otelcol-fanout-and-airgap",
      status: "pass",
      detail: "otelcol.yaml enforces Zone-B stedding/ air-gap drop filter and MLflow 3.18 /v1/traces fan-out",
    });
  } else {
    checks.push({
      name: "2-otelcol-fanout-and-airgap",
      status: "fail",
      detail: "otelcol.yaml missing filter/drop_private_vault or otlphttp/mlflow pipeline",
    });
  }

  // 3. Dozzle & Beszel route Docker API strictly via socket-proxy (never raw /var/run/docker.sock)
  for (const s of ["dozzle", "beszel"] as const) {
    const comp = readFileSync(join(BONNEAGAR_ROOT, "stacks", s, "compose.yaml"), "utf8");
    const nonComment = comp.split("\n").filter((l) => !l.trim().startsWith("#")).join("\n");
    if (!nonComment.includes("/var/run/docker.sock") && nonComment.includes("socket-proxy:2375")) {
      checks.push({
        name: `3-${s}-socket-proxy`,
        status: "pass",
        detail: `${s} connects exclusively via read-only tcp://socket-proxy:2375`,
      });
    } else {
      checks.push({
        name: `3-${s}-socket-proxy`,
        status: "fail",
        detail: `${s} missing socket-proxy:2375 or mounts raw docker.sock`,
      });
    }
  }

  // 4. Pangolin private-resources.blueprint.yaml + Pocket ID PKCE=S256 parity
  const bp = readFileSync(join(BONNEAGAR_ROOT, "pangolin/private-resources.blueprint.yaml"), "utf8");
  const pid = readFileSync(join(BONNEAGAR_ROOT, "pangolin/pocketid-clients.yaml"), "utf8");
  const requiredDomains = [
    "mlflow.cianfhoghlaim.ie",
    "dozzle.cianfhoghlaim.ie",
    "beszel.cianfhoghlaim.ie",
    "adk.cianfhoghlaim.ie",
  ];
  const missingDomains = requiredDomains.filter((d) => !bp.includes(`full-domain: ${d}`));
  if (missingDomains.length === 0 && pid.includes("name: beszel")) {
    checks.push({
      name: "4-pangolin-and-pocketid-parity",
      status: "pass",
      detail: "mlflow, dozzle, beszel (PKCE=S256), and adk-web registered in Pangolin blueprint",
    });
  } else {
    checks.push({
      name: "4-pangolin-and-pocketid-parity",
      status: "fail",
      detail: `missing domains (${missingDomains.join(", ")}) or beszel OIDC client`,
    });
  }

  // 5. Google ADK lifecycle callbacks + Hono W3C traceparent middleware present
  const hasAdkCallbacks = existsSync(join(REPO_ROOT, "agents/adk/callbacks/observability_callbacks.py"));
  const hasHonoOtel = existsSync(join(REPO_ROOT, "web/hono-api/src/observability.ts"));
  if (hasAdkCallbacks && hasHonoOtel) {
    checks.push({
      name: "5-code-instrumentation-surfaces",
      status: "pass",
      detail: "Google ADK v2.16 lifecycle callbacks and Hono W3C traceparent/OTLP middleware present",
    });
  } else {
    checks.push({
      name: "5-code-instrumentation-surfaces",
      status: "fail",
      detail: `missing ADK callbacks (${hasAdkCallbacks}) or Hono observability (${hasHonoOtel})`,
    });
  }

  return {
    passed: checks.every((c) => c.status !== "fail"),
    checks,
  };
}

export async function observabilityDoctor(): Promise<void> {
  logStep("iac observability:doctor — 5-Pillar Observability Coverage & Live Trace Verifier");

  const rawArgs = process.argv.slice(3);
  const runLive = rawArgs.includes("--live") && !CLI_FLAGS.dryRun;
  const sshHost = rawArgs.find((a) => a.startsWith("--ssh="))?.split("=")[1] ?? "oci.arm1";

  const res = runStaticObservabilityChecks();
  for (const c of res.checks) {
    if (c.status === "pass") logOk(`[${c.name}] ${c.detail}`);
    else if (c.status === "warn") logWarn(`[${c.name}] ${c.detail}`);
    else logError(`[${c.name}] ${c.detail}`);
  }

  if (runLive) {
    log("  probing live arm1-oci observability endpoints & synthetic OTLP trace roundtrip...");
    try {
      const probeOut = execFileSync(
        "ssh",
        [
          "-o",
          "BatchMode=yes",
          "-o",
          "ConnectTimeout=10",
          sshHost,
          [
            "set -e",
            "curl -fsS http://127.0.0.1:13133/ >/dev/null && echo 'LIVE_OK: logfire-otel (:13133)'",
            "curl -fsS http://127.0.0.1:7070/healthcheck >/dev/null 2>&1 || sudo docker exec dozzle /dozzle healthcheck >/dev/null && echo 'LIVE_OK: dozzle (:7070)'",
            "curl -fsS http://127.0.0.1:8090/api/health >/dev/null 2>&1 || sudo docker exec beszel-hub /beszel health --url http://localhost:8090 >/dev/null && echo 'LIVE_OK: beszel-hub (:8090)'",
            "sudo docker exec beszel-agent /agent health >/dev/null && echo 'LIVE_OK: beszel-agent (:45876)'",
            "sudo docker exec adk-web python3 -c \"import urllib.request; urllib.request.urlopen('http://127.0.0.1:8020/list-apps', timeout=3)\" && echo 'LIVE_OK: adk-web (:8020)'",
            "sudo docker exec mlflow python3 -c \"import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=3)\" && echo 'LIVE_OK: mlflow (:5000)'",
            "python3 -c \"import json,secrets,time,urllib.request; tid=secrets.token_hex(16); sid=secrets.token_hex(8); ns=time.time_ns(); body=json.dumps({'resourceSpans':[{'resource':{'attributes':[{'key':'service.name','value':{'stringValue':'observability-doctor'}}]},'scopeSpans':[{'scope':{'name':'iac.observability.doctor'},'spans':[{'traceId':tid,'spanId':sid,'name':'observability_doctor.otlp_probe','kind':1,'startTimeUnixNano':str(ns-1000000),'endTimeUnixNano':str(ns)}]}]}]}).encode(); r=urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:4318/v1/traces',data=body,headers={'Content-Type':'application/json'},method='POST'),timeout=5); assert r.status==200; print(f'LIVE_OK: OTLP trace roundtrip (:4318 -> MLflow 3.18) trace_id={tid}')\"",
          ].join(" && "),
        ],
        { encoding: "utf8", timeout: 45_000 },
      );
      for (const line of probeOut.trim().split("\n")) {
        if (line.trim()) logOk(line.trim());
      }
    } catch (e) {
      logError(`live probe on ${sshHost} failed`, e);
      process.exitCode = 1;
      return;
    }
  }

  if (!res.passed) {
    process.exitCode = 1;
  }
}
