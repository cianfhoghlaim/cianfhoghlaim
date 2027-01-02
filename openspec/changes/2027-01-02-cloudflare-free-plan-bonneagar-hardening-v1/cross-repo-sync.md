# Cross-Repo Sync Plan (`2027-01-02-cloudflare-free-plan-bonneagar-hardening-v1`)

1. **`carl_cashman_selfhosted`** (`main` -> `git.cianfhoghlaim.ie` + GitHub push-mirror):
   - Align `bonneagar/carl_cashman_selfhosted/*` stacks to Dec 2026 `GOLD_STANDARD` (`locket-shim:multi-0.4.0`, `0400` RAM `tmpfs`, bare `infisical://` URIs), retire `openclaw`/`hermes` stubs, and update `ci/setup-cloudflare.sh` + `stack-doctor.py`.
2. **`cianfhoghlaim`** (`main` -> `git.cianfhoghlaim.ie` + GitHub push-mirror):
   - Apply Pangolin/Traefik `gerbil.base_endpoint` decoupling + DNS-01 wildcard + Authenticated Origin Pulls, multi-zone Pulumi Cloudflare perimeter, `wrangler.toml` vertical demo custom domains, `sync-cloudflare-origin-ips.sh` + `harden-arm1-oci-vps.sh` `DOCKER-USER` `ipset` lockdown, and `pangolin-doctor.sh` Check 14.
