// bonneagar/iac/clients/pangolin-client.ts — Pangolin Integrations API client
// Enterprise Edition (verified by PANGOLIN_LICENCE=PER-...) — uses the
// /v1/org/{orgId}/... per-resource CRUD surface + the /api/v1/integration/...
// bulk-import surface.
// Extends the v0 PangolinRpc with 8 NEW methods (5 per-resource + 3 blueprint).

import { CONFIG, normalizePangolinApiBase } from "../config.ts";
import type {
  PangolinOrg,
  PangolinSite,
  PangolinResource,
  PangolinBlueprint,
  PangolinOlmClient,
  PangolinClientCert,
  PangolinHealthCheck,
  PangolinAlertRule,
} from "../models/pangolin.ts";

export class PangolinClient {
  constructor(
    private base: string = CONFIG.pangolinApiBase,
    private apiKey: string = CONFIG.pangolinApiKey,
    private orgId: string = CONFIG.pangolinOrgId,
  ) {
    this.base = normalizePangolinApiBase(this.base);
  }

  // -----------------------------------------------------------------------
  // Core
  // -----------------------------------------------------------------------
  private async call<T>(path: string, body: unknown = {}): Promise<T> {
    const r = await fetch(`${this.base}${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${this.apiKey}`,
      },
      body: JSON.stringify(body),
    });
    if (!r.ok) {
      const text = await r.text();
      throw new Error(`pangolin ${path} failed: ${r.status} ${text}`);
    }
    return r.json() as Promise<T>;
  }

  private async callPut<T>(path: string, body: unknown = {}): Promise<T> {
    const r = await fetch(`${this.base}${path}`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${this.apiKey}`,
      },
      body: JSON.stringify(body),
    });
    if (!r.ok) {
      const text = await r.text();
      throw new Error(`pangolin PUT ${path} failed: ${r.status} ${text}`);
    }
    return r.json() as Promise<T>;
  }

  private async callGet<T>(path: string): Promise<T> {
    const r = await fetch(`${this.base}${path}`, {
      headers: { Authorization: `Bearer ${this.apiKey}` },
    });
    if (!r.ok) throw new Error(`pangolin GET ${path} failed: ${r.status} ${await r.text()}`);
    return r.json() as Promise<T>;
  }

  // -----------------------------------------------------------------------
  // Per-resource CRUD (the 9 methods)
  // -----------------------------------------------------------------------
  listOrganizations() {
    return this.callGet<{ data: { orgs: PangolinOrg[] } }>(`/orgs`);
  }
  createOrganization(opts: { name: string; description?: string }) {
    return this.call<{ data: PangolinOrg }>(`/orgs`, opts);
  }
  listSites() {
    return this.callGet<{ data: { sites: PangolinSite[] } }>(`/org/${this.orgId}/sites`);
  }
  getSite(niceId: string) {
    return this.callGet<{ data: PangolinSite }>(`/org/${this.orgId}/site/${niceId}`).then((r) => r.data);
  }
  pickSiteDefaults() {
    return this.callGet<{ data: { newtId: string; newtSecret: string; clientAddress?: string; subnet?: string; niceId?: string } }>(
      `/org/${this.orgId}/pick-site-defaults`,
    );
  }
  createSite(opts: {
    name: string;
    niceId?: string;
    address?: string;
    subnet?: string;
    pubKey?: string;
    newtId?: string;
    secret?: string;
    type?: "newt" | "wireguard" | "local";
    exitNodeId?: number;
  }) {
    return this.callPut<{ data: PangolinSite & { siteId?: number; newtId?: string; newtSecret?: string } }>(
      `/org/${this.orgId}/site`,
      opts,
    );
  }
  listSiteProvisioningKeys() {
    return this.callGet<{ data: { keys: Array<{ siteProvisioningKeyId: number; name: string; validUntil?: string }> } }>(
      `/org/${this.orgId}/site-provisioning-keys`,
    );
  }
  createSiteProvisioningKey(opts: { name: string; maxBatchSize?: number; validUntil?: string; approveNewSites?: boolean }) {
    return this.callPut<{ data: { siteProvisioningKeyId: number; key: string; name: string } }>(
      `/org/${this.orgId}/site-provisioning-key`,
      opts,
    );
  }
  async listResources() {
    // Pangolin 1.28.3 uses /org/{orgId}/resources; fall back to /site-resources for older servers.
    try {
      const resp = await this.callGet<{
        data: {
          resources?: Array<{
            resourceId?: number;
            siteResourceId?: number;
            fullDomain: string;
            niceId: string;
            name: string;
            destination?: string;
            destinationPort?: number;
            enabled?: boolean;
          }>;
          siteResources?: Array<{ siteResourceId: number; fullDomain: string; niceId: string; name: string }>;
        };
      }>(`/org/${this.orgId}/resources`);
      const list = resp.data?.siteResources ?? resp.data?.resources ?? [];
      return {
        data: {
          siteResources: list.map((r) => ({
            siteResourceId: r.siteResourceId ?? (r as { resourceId?: number }).resourceId ?? 0,
            fullDomain: r.fullDomain,
            niceId: r.niceId,
            name: r.name,
            destination: (r as { destination?: string }).destination,
            destinationPort: (r as { destinationPort?: number }).destinationPort,
            enabled: (r as { enabled?: boolean }).enabled,
          })),
        },
      };
    } catch {
      return this.callGet<{
        data: { siteResources: Array<{ siteResourceId: number; fullDomain: string; niceId: string; name: string }> };
      }>(`/org/${this.orgId}/site-resources`);
    }
  }
  getResourceByNiceId(niceId: string) {
    return this.callGet<{ data: Record<string, unknown> }>(`/org/${this.orgId}/resource/${niceId}`);
  }
  listPublicResources() {
    return this.callGet<{ data: { resources: Array<Record<string, unknown>> } }>(
      `/org/${this.orgId}/public-resources`,
    );
  }
  listUsers() {
    return this.callGet<{ data: { users: Array<{ id?: string; email?: string; name?: string }> } }>(
      `/org/${this.orgId}/users`,
    );
  }
  restartSite(siteId: number) {
    return this.call<{ data: unknown }>(`/site/${siteId}/restart`, {});
  }
  listResourcePolicies() {
    return this.callGet<{ data: { policies: Array<Record<string, unknown>> } }>(
      `/org/${this.orgId}/resource-policies`,
    );
  }
  createSiteResource(body: PangolinResource) {
    return this.call<{ data: { siteResourceId: number } }>(`/org/${this.orgId}/site-resource`, body);
  }
  async deleteSiteResource(id: number) {
    const r = await fetch(`${this.base}/site-resource/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${this.apiKey}` },
    });
    if (!r.ok) throw new Error(`pangolin delete ${id} failed: ${r.status} ${await r.text()}`);
  }

  // OLM clients
  listOlmClients() {
    return this.callGet<{ data: { olmClients: PangolinOlmClient[] } }>(
      `/api/v1/integration/olm-client?orgId=${this.orgId}`,
    );
  }
  createOlmClient(opts: PangolinOlmClient) {
    return this.call<{ data: PangolinOlmClient }>(
      `/api/v1/integration/olm-client`,
      { orgId: this.orgId, ...opts },
    );
  }

  // -------------------------------------------------------------------------
  // Identity Providers (OIDC / SAML) — Pangolin 1.28.3 OpenAPI contract
  // -------------------------------------------------------------------------
  listIdps() {
    return this.callGet<{ data: { idps: Array<{ idpId: number; name: string; type: string; autoProvision?: boolean }> } }>(
      `/idp`,
    );
  }
  listOrgIdps() {
    return this.callGet<{ data: { idps: Array<{ idpId: number; name: string; type: string }> } }>(
      `/org/${this.orgId}/idp`,
    );
  }
  createOidcIdp(opts: {
    name: string;
    clientId: string;
    clientSecret: string;
    authUrl: string;
    tokenUrl: string;
    identifierPath?: string;
    emailPath?: string;
    namePath?: string;
    scopes?: string;
    autoProvision?: boolean;
  }) {
    return this.callPut<{ data: { idpId: number } }>(`/idp/oidc`, opts);
  }
  updateOidcIdp(
    idpId: number,
    opts: {
      name: string;
      clientId: string;
      clientSecret?: string;
      authUrl: string;
      tokenUrl: string;
      identifierPath?: string;
      emailPath?: string;
      namePath?: string;
      scopes?: string;
      autoProvision?: boolean;
    },
  ) {
    return this.call<{ data: { idpId: number } }>(`/idp/${idpId}/oidc`, opts);
  }
  linkIdpToOrg(idpId: number, orgId: string = this.orgId) {
    return this.callPut<{ data: unknown }>(`/idp/${idpId}/org/${orgId}`, {});
  }
  async deleteIdp(idpId: number | string) {
    const r = await fetch(`${this.base}/idp/${idpId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${this.apiKey}` },
    });
    if (!r.ok) throw new Error(`pangolin delete idp ${idpId} failed: ${r.status} ${await r.text()}`);
  }
  // Pangolin 1.18+ Cross-Organization Identity Provider Import
  importIdpAcrossOrg(opts: { sourceOrgId: string; idpId: string; autoProvision?: boolean }) {
    return this.call<{ data: { idp_id: string } }>(`/org/${this.orgId}/idp/${opts.idpId}/import`, opts);
  }

  // -------------------------------------------------------------------------
  // Pangolin 1.18+ Standalone Health Checks & Alert Rules
  // -------------------------------------------------------------------------
  listHealthChecks() {
    return this.callGet<{ data: { healthChecks: PangolinHealthCheck[] } }>(
      `/org/${this.orgId}/health-checks`,
    );
  }
  createHealthCheck(opts: PangolinHealthCheck) {
    return this.call<{ data: PangolinHealthCheck }>(
      `/org/${this.orgId}/health-check`,
      opts,
    );
  }
  async deleteHealthCheck(id: number) {
    const r = await fetch(`${this.base}/org/${this.orgId}/health-check/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${this.apiKey}` },
    });
    if (!r.ok) throw new Error(`pangolin delete health-check ${id} failed: ${r.status} ${await r.text()}`);
  }

  listAlertRules() {
    return this.callGet<{ data: { alertRules: PangolinAlertRule[] } }>(
      `/org/${this.orgId}/alert-rules`,
    );
  }
  createAlertRule(opts: PangolinAlertRule) {
    return this.call<{ data: PangolinAlertRule }>(
      `/org/${this.orgId}/alert-rule`,
      opts,
    );
  }
  async deleteAlertRule(id: number) {
    const r = await fetch(`${this.base}/org/${this.orgId}/alert-rule/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${this.apiKey}` },
    });
    if (!r.ok) throw new Error(`pangolin delete alert-rule ${id} failed: ${r.status} ${await r.text()}`);
  }

  // -----------------------------------------------------------------------
  // Blueprint import (Pangolin 1.28.3 PUT /org/{orgId}/blueprint)
  // -----------------------------------------------------------------------
  applyBlueprint(doc: Record<string, unknown>) {
    const encoded = Buffer.from(JSON.stringify(doc), "utf8").toString("base64");
    return this.callPut<{ success: boolean; message?: string; data?: unknown }>(
      `/org/${this.orgId}/blueprint`,
      { blueprint: encoded },
    );
  }
  uploadBlueprint(opts: { name: string; yaml: string }) {
    return this.call<{ data: PangolinBlueprint }>(
      `/api/v1/integration/blueprint`,
      { orgId: this.orgId, ...opts },
    );
  }
  listBlueprints() {
    return this.callGet<{ data: { blueprints: PangolinBlueprint[] } }>(
      `/api/v1/integration/blueprint?orgId=${this.orgId}`,
    );
  }
  async deleteBlueprint(id: number) {
    const r = await fetch(`${this.base}/api/v1/integration/blueprint/${id}?orgId=${this.orgId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${this.apiKey}` },
    });
    if (!r.ok) throw new Error(`pangolin delete blueprint ${id} failed: ${r.status} ${await r.text()}`);
  }

  // -----------------------------------------------------------------------
  // Client Management (Integrations API)
  // -----------------------------------------------------------------------
  // ADDED 2026-08-15 (per the 2026-08-15-bonneagar-infra-remediation-v2
  // openspec change). The Pangolin client-mgmt surface is at
  // `/v1/org/{orgId}/clients` (NOT `/v1/api/v1/integration/clients` —
  // the latter is a 404 on this server; the docs at
  // https://docs.pangolin.net/manage/clients/install-client are
  // aspirational). The endpoint returns ALL clients (OLM + user +
  // machine) — filter by `type` client-side if needed.
  //
  // Per https://docs.pangolin.net/manage/clients/install-client:
  //   - User clients are minted for operator-laptop use (the macOS .app
  //     picks them up via `pangolin login --id <id> --secret <secret>
  //     --endpoint https://pangolin.cianfhoghlaim.ie`).
  //   - Machine clients are minted for server-side use (the newt
  //     container + the pangolin CLI in headless mode).
  //   - The `secret` field is write-only (returned ONCE on create).
  // -----------------------------------------------------------------------
  listClients() {
    return this.callGet<{ data: { clients: PangolinClientCert[] } }>(
      `/org/${this.orgId}/clients`,
    );
  }
  getClient(id: number) {
    return this.callGet<{ data: PangolinClientCert }>(
      `/org/${this.orgId}/clients/${id}`,
    );
  }
  createClient(opts: {
    name: string;
    type: "user" | "machine";
    siteIds?: number[];
    expiresIn?: number;
  }) {
    return this.call<{ data: { id: number; clientId: string; secret: string } }>(
      `/org/${this.orgId}/clients`,
      { name: opts.name, type: opts.type, siteIds: opts.siteIds, expiresIn: opts.expiresIn ?? 0 },
    );
  }
  async deleteClient(id: number) {
    const r = await fetch(
      `${this.base}/org/${this.orgId}/clients/${id}`,
      {
        method: "DELETE",
        headers: { Authorization: `Bearer ${this.apiKey}` },
      },
    );
    if (!r.ok) {
      throw new Error(`pangolin delete client ${id} failed: ${r.status} ${await r.text()}`);
    }
  }

  // -----------------------------------------------------------------------
  // Pangolin AI Gateway (Custom Providers + Overlapping Public/Private FQDNs)
  // -----------------------------------------------------------------------
  listAiProviders() {
    return this.callGet<{ data: Array<{ id?: number; slug?: string; name: string; kind: string; url?: string }> }>(
      `/org/${this.orgId}/ai-providers`,
    );
  }
  createCustomAiProvider(opts: {
    name: string;
    url: string;
    capabilities?: string[];
  }) {
    return this.call<{ data: Record<string, unknown> }>(`/org/${this.orgId}/ai-providers`, {
      name: opts.name,
      kind: "custom",
      url: opts.url,
      capabilities: opts.capabilities ?? ["openai"],
    });
  }
  createAiGatewayResource(opts: {
    name: string;
    fullDomain: string;
    auth: "client_identity" | "virtual_api_key";
    roles: string[];
    providers: string[];
    keyPlaceholder?: string;
    budgets?: Array<{ scope: string; role?: string; limit_usd_per_day: number }>;
  }) {
    return this.call<{ data: Record<string, unknown> }>(`/org/${this.orgId}/resources`, {
      type: "ai-gateway",
      ...opts,
    });
  }

  // -----------------------------------------------------------------------
  // Health
  // -----------------------------------------------------------------------
  async health(): Promise<{ healthy: boolean; detail: string }> {
    try {
      const r = await fetch(`${this.base.replace("/v1", "")}/api/health`);
      return { healthy: r.ok, detail: `pangolin health: ${r.status}` };
    } catch (e) {
      return { healthy: false, detail: (e as Error).message };
    }
  }
}
