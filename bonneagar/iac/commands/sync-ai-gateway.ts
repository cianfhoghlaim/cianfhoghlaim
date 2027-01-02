// bonneagar/iac/commands/sync-ai-gateway.ts — Idempotent Pangolin AI Gateway Provisioner
// Provisions Custom providers (Unsloth Gemma 4 :8888 & LiteLLM :4000) and overlapping
// Public (vk_* budgeted) + Private (client-identity Bearer none) resources on ai.cianfhoghlaim.ie.

import { CLI_FLAGS, log, logOk, logSkip, logStep, logWarn } from "../cli.ts";
import { PangolinClient } from "../clients/pangolin-client.ts";
import { CONFIG } from "../config.ts";

const CUSTOM_PROVIDERS = [
  {
    slug: "unsloth-gemma4-bunchloch",
    name: "Unsloth Studio Gemma 4 (bunchloch M4 Metal :8888)",
    url: "http://host.docker.internal:8888/v1",
    capabilities: ["openai"],
  },
  {
    slug: "litellm-bunchloch",
    name: "LiteLLM 3-Tier Gateway (bunchloch :4000)",
    url: "http://litellm:4000/v1",
    capabilities: ["openai"],
  },
] as const;

const GATEWAY_RESOURCES = [
  {
    name: "ai-private",
    fullDomain: "ai.cianfhoghlaim.ie",
    auth: "client_identity" as const,
    roles: ["Member"],
    providers: ["unsloth-gemma4-bunchloch", "litellm-bunchloch"],
    keyPlaceholder: "none",
  },
  {
    name: "ai-public",
    fullDomain: "ai.cianfhoghlaim.ie",
    auth: "virtual_api_key" as const,
    roles: ["CI-Agent"],
    providers: ["litellm-bunchloch"],
    keyPlaceholder: "vk_replace_me",
    budgets: [
      { scope: "role", role: "CI-Agent", limit_usd_per_day: 5.0 },
      { scope: "global", limit_usd_per_day: 50.0 },
    ],
  },
];

export async function syncAiGateway() {
  const dryRun = CLI_FLAGS.dryRun || process.argv.includes("--dry-run");
  logStep(`sync:ai-gateway (dryRun=${dryRun}, fqdn=ai.cianfhoghlaim.ie)`);

  if (!CONFIG.pangolinApiKey) {
    logWarn("PANGOLIN_API_KEY not set — printing declarative AI Gateway plan (dry-run only)");
    for (const p of CUSTOM_PROVIDERS) log(`  + provider ${p.slug} -> ${p.url}`);
    for (const r of GATEWAY_RESOURCES) log(`  + resource ${r.name} (${r.auth}) -> ${r.fullDomain}`);
    return;
  }

  const pangolin = new PangolinClient();
  let existingProviders: string[] = [];
  let existingResources: string[] = [];
  try {
    const provs = (await pangolin.listAiProviders()) as unknown as {
      data?: Array<{ slug?: string; name?: string }> | { providers?: Array<{ slug?: string; name?: string }> };
    };
    const provList = Array.isArray(provs.data) ? provs.data : (provs.data?.providers ?? []);
    existingProviders = provList.map((p) => (p.slug ?? p.name ?? "").toLowerCase());
    const res = await pangolin.listResources();
    existingResources = (res.data?.siteResources ?? []).map((r) => r.name.toLowerCase());
  } catch (e) {
    logWarn(`Pangolin AI Gateway probe unavailable (${(e as Error).message})`);
    if (dryRun) return;
    throw e;
  }

  for (const p of CUSTOM_PROVIDERS) {
    if (existingProviders.includes(p.slug) || existingProviders.includes(p.name.toLowerCase())) {
      logSkip(p.slug, "already registered");
      continue;
    }
    if (dryRun) {
      logOk(`[dry-run] would register Custom AI provider ${p.slug} -> ${p.url}`);
    } else {
      await pangolin.createCustomAiProvider({ name: p.name, url: p.url, capabilities: [...p.capabilities] });
      logOk(`registered Custom AI provider ${p.slug}`);
    }
  }

  for (const r of GATEWAY_RESOURCES) {
    if (existingResources.includes(r.name.toLowerCase())) {
      logSkip(r.name, "already exists");
      continue;
    }
    if (dryRun) {
      logOk(`[dry-run] would create AI Gateway resource ${r.name} (${r.auth}) on ${r.fullDomain}`);
    } else {
      await pangolin.createAiGatewayResource({
        name: r.name,
        fullDomain: r.fullDomain,
        auth: r.auth,
        roles: [...r.roles],
        providers: [...r.providers],
        keyPlaceholder: r.keyPlaceholder,
        budgets: "budgets" in r && Array.isArray(r.budgets) ? [...r.budgets] : undefined,
      });
      logOk(`created AI Gateway resource ${r.name} on ${r.fullDomain}`);
    }
  }
}
