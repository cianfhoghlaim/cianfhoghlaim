// bonneagar/iac/models/pangolin.ts — Pangolin typed models (Pangolin EE 1.18–1.25+)
// Covers Organizations, Sites, Private HTTPS & Multi-Site HA Resources, Wildcard
// Public Resources, Targets, Blueprints, OLM/Device Clients, Standalone Health
// Checks, and Uptime Alert Rules.

export interface PangolinOrg {
  id?: string;
  name: string;
  description?: string;
}

export interface PangolinSite {
  id?: number;
  siteId?: number;
  niceId?: string;
  name: string;
  online?: boolean;
  description?: string;
  config?: {
    address?: string;
    region?: string;
    public_key?: string;
  };
}

export type PangolinResourceMode = "http" | "ssh" | "host" | "cidr" | "tcp";
export type PangolinResourceScheme = "http" | "https";
export type PangolinResourceProtocol = "http" | "https" | "tcp" | "udp";

export interface PangolinResource {
  name: string;
  niceId: string;
  subdomain: string; // Supports "*" for Pangolin 1.18+ wildcard public resources (requires DNS-01 TLS)
  destination: string;
  destinationPort: number;
  siteId?: number;
  siteIds?: number[]; // Pangolin 1.18+ Multi-Site Routing (HA failover across site connectors)
  sites?: string[];   // Declarative niceId array form
  description?: string;
  mode?: PangolinResourceMode;
  scheme?: PangolinResourceScheme;
  protocol?: PangolinResourceProtocol;
  ssl?: boolean;      // Pangolin 1.18+ Private HTTPS termination via Newt
  enabled?: boolean;
  userIds?: number[];
  roleIds?: number[];
  clientIds?: number[];
  domainId?: string;
}

export interface PangolinTarget {
  siteId: number;
  hostname: string;
  method: "http" | "https" | "tcp";
  port: number;
}

export interface PangolinBlueprint {
  id?: number;
  name: string;
  yaml: string; // Full blueprint YAML (private-resources + public-resources)
}

export interface PangolinOlmClient {
  id?: number;
  name: string;
  siteId: number;
  olmId?: string;
  config?: Record<string, unknown>;
}

export interface PangolinClientCert {
  id: number;
  clientId?: string;
  niceId?: string;
  name: string;
  type?: "olm" | "user" | "machine";
  online?: boolean;
}

// Pangolin 1.18+ Standalone Health Checks (probed directly from a Site network)
export interface PangolinHealthCheck {
  id?: number;
  healthCheckId?: number;
  name: string;
  siteNiceId?: string;
  siteId?: number;
  type: "http" | "tcp";
  target: string;          // e.g. "http://host.docker.internal:9810/health" or "host.docker.internal:5433"
  expectedStatus?: number; // HTTP checks (default 200)
  intervalSecs?: number;   // default 30
  timeoutSecs?: number;    // default 10
  failureThreshold?: number;
  enabled?: boolean;
}

// Pangolin 1.18+ Uptime & Alert Rules
export type PangolinAlertSourceType = "site" | "resource" | "health-check";
export type PangolinAlertTrigger = "down" | "up" | "degraded" | "state_change";

export interface PangolinAlertAction {
  type: "webhook" | "email" | "pagerduty" | "opsgenie" | "incident_io";
  url?: string;
  emails?: string[];
  roles?: string[];
  integrationKey?: string;
}

export interface PangolinAlertRule {
  id?: number;
  alertRuleId?: number;
  name: string;
  sourceType: PangolinAlertSourceType;
  sourceNiceId?: string;
  sourceId?: number | string;
  trigger: PangolinAlertTrigger;
  actions: PangolinAlertAction[];
  enabled?: boolean;
}
