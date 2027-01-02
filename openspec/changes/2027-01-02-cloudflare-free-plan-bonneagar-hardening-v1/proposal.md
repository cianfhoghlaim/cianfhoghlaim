# Proposal: Cloudflare Free Plan Multi-Zone Hardening, Pangolin UDP Decoupling & Origin IP Isolation

## Summary

Implement all 10 security, performance, and availability controls from Cloudflare's Free Plan Hardening guide across all active Cloudflare zones (`cianfhoghlaim.ie`, `cianlyons.co.uk`, `ciandeacy.co.uk`, `crypteolas.ie`, `cianchosaint.ie`, `carlcashman.org.uk`), decouple Pangolin Gerbil WireGuard UDP (`gerbil.base_endpoint` set to raw VPS IP with `0` `wg.*` DNS records for 100% DNS obscurity), switch Pangolin/Traefik to `letsencrypt-wildcard` DNS-01 TLS + Authenticated Origin Pulls, lock `arm1-oci` `80/443/tcp` strictly to Cloudflare IPv4/IPv6 CIDRs via atomic `ipset` in both `ufw` and `DOCKER-USER`, deploy vertical demo Worker domains and Cloudflare-Access-gated `demo.carlcashman.org.uk`, and align `carl_cashman_selfhosted` Bonneagar stacks to the Dec 2026 `GOLD_STANDARD`.

## Motivation

Live DNS, TLS, and host firewall audits on `2027-01-02` identified five critical gaps:
1. **Unproxied Subdomains Leaking `arm1-oci` IP**: 16+ `*.cianfhoghlaim.ie` records and `demo.carlcashman.org.uk` resolved grey-clouded directly to the raw `arm1-oci` IP, bypassing Cloudflare WAF, Rate Limiting, Bot Fight Mode, and Cache Rules.
2. **Pangolin UDP Coupling**: Live `/opt/pangolin/config/config.yml` set `gerbil.base_endpoint: "pangolin.cianfhoghlaim.ie"` alongside a predictable `wg.cianfhoghlaim.ie` record, which would sever WireGuard tunnels if `pangolin.cianfhoghlaim.ie` were proxied without first decoupling UDP.
3. **Origin Direct-IP Bypass**: `ufw` and `DOCKER-USER` on `arm1-oci` accepted `80/tcp` and `443/tcp` from `0.0.0.0/0` (`::/0`), allowing scanners to hit Traefik directly around Cloudflare, while Pulumi `tls_client_auth` configured visitor mTLS instead of `AuthenticatedOriginPullsSettings`.
4. **Demo & Companion Zone Gaps**: `{cianchosaint,ciandlithe,ciancheiltis,bonneagar}.cianfhoghlaim.ie` were coded in `edge-worker.ts` but absent from `wrangler.toml`, while `ciandeacy.co.uk` and `demo.carlcashman.org.uk` failed TLS handshakes.
5. **Legacy `carl_cashman_selfhosted` Stack Drift**: `carl_cashman_selfhosted` retained mock `echo` loops in `ci/setup-cloudflare.sh`, pre-`0.4.0` Locket sidecar stubs, and retired `openclaw` / `hermes` directories.

## Dependencies

`Blocked by: none`
`Blocked by (soft): 2026-08-21-pangolin-infisical-komodo-core-24-7-redeploy-v1`
`Affected repos: cianfhoghlaim, carl_cashman_selfhosted`
