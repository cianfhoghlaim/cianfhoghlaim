## ADDED Requirements

### Requirement: Multi-Zone Proxied DNS and Zero-DNS-Leak WireGuard Obscurity
The system SHALL manage all public HTTP/HTTPS DNS records across active Cloudflare zones as orange-clouded (`proxied: true`) records with DNSSEC, structured comments, and resource tags, and MUST NOT publish any predictable `wg.*` or `vpn.*` grey-cloud DNS record exposing the `arm1-oci` origin IP.

#### Scenario: Public DNS resolution hides origin IP while WireGuard stays connected
- **WHEN** an external client queries public DNS for any `cianfhoghlaim.ie`, companion redirect, or campaign demo hostname
- **THEN** DNS resolution SHALL return exclusively Cloudflare Anycast IPv4/IPv6 addresses (and `NXDOMAIN` for `wg.cianfhoghlaim.ie`)
- **AND** Pangolin `gerbil.base_endpoint` SHALL advertise the raw `arm1-oci` IP exclusively over authenticated control-plane sessions using a DNS-01 wildcard `*.cianfhoghlaim.ie` certificate

### Requirement: Cloudflare-Only Origin Ingress and Authenticated Origin Pulls
The system SHALL restrict inbound `80/tcp` and `443/tcp` traffic on `arm1-oci` exclusively to official Cloudflare IPv4 and IPv6 CIDR blocks across `ufw`, `iptables`/`ip6tables` `DOCKER-USER` `ipset` chains, and OCI VCN `SecurityList` definitions, and SHALL enforce Cloudflare Authenticated Origin Pulls (`AuthenticatedOriginPullsSettings` + Traefik client-CA verification).

#### Scenario: Direct non-Cloudflare connection to origin port 443 is dropped
- **WHEN** an external non-Cloudflare host connects directly to `arm1-oci` on `80/tcp` or `443/tcp` bypassing Cloudflare DNS
- **THEN** the `DOCKER-USER` `cf_ipv4`/`cf_ipv6` `ipset` filter SHALL drop the packet before reaching Docker-published `gerbil`/Traefik containers
- **AND** legitimate Cloudflare Edge requests presenting Cloudflare's Origin Pull client certificate SHALL pass with `CF-Connecting-IP` trusted by Traefik

### Requirement: Free-Tier Five-Slot WAF, Rate Limiting, Bot Fight Mode, and Cache Rules
Each managed Cloudflare Free-Tier zone SHALL enforce the Cloudflare Free Managed Ruleset, Bot Fight Mode (`BotManagement`), up to 5 Custom WAF rules (`http_request_firewall_custom`), 1 Rate Limiting rule (`http_ratelimit`), Cache Rules (`http_request_cache_settings`), and Response Header Transform Rules (`http_response_headers_transform`) without exceeding `$0/month` Free-Tier quotas.

#### Scenario: Out-of-region browser traffic, private Pangolin probes, and API bursts are mitigated
- **WHEN** public requests hit any managed Cloudflare zone
- **THEN** out-of-region browser navigation SHALL receive a Managed Challenge (while `demo.*` `GET`/`HEAD`/`OPTIONS` remain globally reachable and machine OIDC/API/Newt paths are never browser-challenged)
- **AND** public HTTP requests targeting any of the 42+ Pangolin private `siteResources` subdomains or private mutation API prefixes without a valid Cloudflare Access Service Token SHALL be blocked with HTTP `403` at the Cloudflare edge
- **AND** excessive `/api/*` or authentication `POST` bursts SHALL be throttled by the Free-Tier Rate Limiting ruleset

### Requirement: Break-Glass Under Attack Mode and Automated Perimeter Audit
The system SHALL provide a single CLI command (`devops:cloudflare:under-attack`) to toggle Cloudflare `security_level` (`under_attack` vs `medium`) across one or all zones, and `sync:cloudflare` + `pangolin-doctor.sh` SHALL verify zero origin-IP DNS leaks, Free-Tier quota compliance, and `Newt` tunnel health.

#### Scenario: Operator activates Under Attack Mode and runs perimeter doctor
- **WHEN** the operator invokes `bun run iac/cli.ts cloudflare:under-attack --zone cianfhoghlaim.ie --status` and `pangolin-doctor.sh`
- **THEN** the CLI SHALL query or update the Cloudflare zone `security_level` without exposing credentials
- **AND** Check 14 of `pangolin-doctor.sh` SHALL assert zero origin-IP DNS exposure, active `cf_ipv4`/`cf_ipv6` `ipset` firewall rules, and online `Newt` WireGuard tunnels
