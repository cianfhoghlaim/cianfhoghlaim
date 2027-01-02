# Anubis — TecharoHQ WebCrypto AI-Bot & Scraper Firewall

Hardened 6-file `GOLD_STANDARD` deployment of `ghcr.io/techarohq/anubis:v1.29.1` running in **Traefik `ForwardAuth` subrequest mode** (`TARGET=" "`) for `git.cianfhoghlaim.ie` (Forgejo) and pre-login SSO entrypoints, paired with `anubis-public` in `bonneagar/stacks/public-oci/`.

- **Zero-Plaintext Signing Key**: Locket `v0.4.0` (`stack-anubis` folder-scoped identity) hydrates `ANUBIS_ED25519_PRIVATE_KEY_HEX` from Infisical `/anubis` into an ephemeral `0400` tmpfs file and unsets the env var before `exec /ko-app/anubis`.
- **Protocol-Safe Bypass (`botPolicies.yaml`)**: WireGuard CIDRs, ACME HTTP-01, Pocket ID OIDC discovery/JWKS/token backchannel, health probes, Git CLI over HTTPS, and HMAC webhooks bypass browser PoW automatically.
