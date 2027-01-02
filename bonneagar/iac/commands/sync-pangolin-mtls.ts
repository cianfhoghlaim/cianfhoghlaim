// bonneagar/iac/commands/sync-pangolin-mtls.ts — Step-CA Root CA -> Pangolin Machine mTLS Reconciler
// Fetches the internal `step-ca` Root CA certificate (`https://127.0.0.1:9000/roots.pem`)
// and registers/binds it for machine/S3/security endpoints (`lakehouse-s3`, `step-ca`,
// `crowdsec`, `anubis`) in Pangolin EE (`resourceMtlsCertificates`).

import { fetch } from "undici";
import { ensurePangolinAuth } from "../auth.ts";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";
import { CONFIG } from "../config.ts";

export const MTLS_ELIGIBLE_RESOURCES = [
  "lakehouse-s3",
  "step-ca",
  "crowdsec",
  "anubis",
] as const;

export async function syncPangolinMtls(): Promise<void> {
  logStep("iac sync:pangolin-mtls — Step-CA Root CA -> Pangolin Machine mTLS Reconciler");

  const stepCaUrl = (process.env.STEP_CA_URL ?? "https://127.0.0.1:9000").replace(/\/$/, "");

  if (CLI_FLAGS.dryRun) {
    log(`  [dry-run] would fetch Root CA PEM from ${stepCaUrl}/roots.pem`);
    for (const r of MTLS_ELIGIBLE_RESOURCES) {
      log(`  [dry-run] would register step-ca Root CA on Pangolin resource '${r}'`);
    }
    logOk(`mTLS wiring plan verified for ${MTLS_ELIGIBLE_RESOURCES.length} machine/security resource(s)`);
    return;
  }

  let rootPem = "";
  try {
    const res = await fetch(`${stepCaUrl}/roots.pem`, { signal: AbortSignal.timeout(5000) });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    rootPem = (await res.text()).trim();
  } catch (e) {
    logWarn(`step-ca unreachable at ${stepCaUrl}/roots.pem (${(e as Error).message}); start step-ca stack first`);
    process.exitCode = 1;
    return;
  }

  if (!rootPem.includes("BEGIN CERTIFICATE")) {
    logError(`invalid Root CA PEM returned by ${stepCaUrl}/roots.pem`);
    process.exitCode = 1;
    return;
  }

  const pangolin = await ensurePangolinAuth();
  const { data } = await pangolin.listResources();
  const resources = (data as { resources?: Array<{ resourceId?: number; niceId?: string; name?: string }> }).resources ?? [];

  for (const targetNiceId of MTLS_ELIGIBLE_RESOURCES) {
    const match = resources.find((r) => r.niceId === targetNiceId);
    if (!match?.resourceId) {
      logWarn(`resource '${targetNiceId}' is a private siteResource or not in public proxy table; skipping proxy mTLS attach`);
      continue;
    }
    const r = await fetch(
      `${CONFIG.pangolinApiBase}/org/${encodeURIComponent(CONFIG.pangolinOrgId)}/resource/${match.resourceId}/mtls-certificate`,
      {
        method: "PUT",
        headers: {
          Authorization: `Bearer ${CONFIG.pangolinApiKey}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name: "step-ca-internal-root",
          certificatePem: rootPem,
        }),
      },
    );
    if (r.ok) {
      logOk(`attached step-ca Root CA mTLS trust to resource '${targetNiceId}' (id=${match.resourceId})`);
    } else {
      logWarn(`Pangolin mTLS attach on '${targetNiceId}' returned HTTP ${r.status}`);
    }
  }
}
