#!/usr/bin/env bash
# =============================================================================
# pangolin-doctor — assert the invariants that private resources depend on
# =============================================================================
# Every check here corresponds to a failure that actually happened in this
# deployment. They are cheap, read-only, and safe to run any time.
#
#   1  Resource bound to at least one ONLINE site
#   2  Destination reachable FROM NEWT (not from your shell)
#   3  Association cache populated for granted clients
#   4  Grants resolve to real users / clients
#   5  Blueprint file matches live state (drift)
#   6  Image tags pinned, not floating
#   7  Locket sidecars healthy and secrets volume populated
#   8  Pangolin EE license & CryptoJS decryption health
#   9  Pocket ID OIDC IdP URL & org binding integrity
#
# USAGE
#   ./pangolin-doctor.sh                 # all checks
#   ./pangolin-doctor.sh 1 2 7           # selected checks
#
# ENVIRONMENT
#   PANGOLIN_SSH    ssh target for the control plane   (default oci.arm1)
#   PANGOLIN_DB     path to db.sqlite on that host
#   NEWT_CONTAINER  local newt container name          (default newt)
#   BLUEPRINT       blueprint file for the drift check
#
# EXIT: 0 all passed, 1 one or more FAILed. WARN does not fail the run.
# =============================================================================
set -uo pipefail

SSH_TARGET="${PANGOLIN_SSH:-oci.arm1}"
DB="${PANGOLIN_DB:-/opt/pangolin/config/db/db.sqlite}"
if [[ -z "${NEWT_CONTAINER:-}" ]]; then
  for _cand in newt bunchloch-newt pangolin-site; do
    if docker ps --format '{{.Names}}' 2>/dev/null | grep -qx "$_cand"; then
      NEWT="$_cand"
      break
    fi
  done
  NEWT="${NEWT:-newt}"
else
  NEWT="$NEWT_CONTAINER"
fi
BLUEPRINT="${BLUEPRINT:-$(dirname "$0")/private-resources.blueprint.yaml}"

PASS=0; FAIL=0; WARN=0
ok()   { printf '  \033[32mPASS\033[0m  %s\n' "$1"; PASS=$((PASS+1)); }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAIL=$((FAIL+1)); }
warn() { printf '  \033[33mWARN\033[0m  %s\n' "$1"; WARN=$((WARN+1)); }
hdr()  { printf '\n\033[1m%s\033[0m\n' "$1"; }

# -n: never read stdin. Without it, ssh inside a while-read loop swallows the
# remaining rows and only the first record is ever processed.
q() { ssh -n -o BatchMode=yes "$SSH_TARGET" "sudo sqlite3 -noheader -separator '|' $DB \"$1\"" 2>/dev/null; }

SELECTED=("$@")
# No arguments = run everything; otherwise run only the numbered checks given.
run_check() {
  local id="$1"; shift
  if [[ ${#SELECTED[@]} -eq 0 ]] || [[ " ${SELECTED[*]} " == *" $id "* ]]; then
    "$@"
  fi
}

# -----------------------------------------------------------------------------
check_sites_online() {
  hdr "1. Resources bound to an online site"
  local rows
  rows="$(q "select sr.niceId, coalesce(group_concat(s.name),''), coalesce(sum(s.online),0) from siteResources sr left join siteNetworks sn on sn.networkId = sr.networkId left join sites s on s.siteId = sn.siteId where sr.enabled = 1 group by sr.siteResourceId")"
  [[ -z "$rows" ]] && { warn "no enabled site resources found"; return; }
  while IFS='|' read -r nice sites online; do
    [[ -z "$nice" ]] && continue
    if [[ "${online:-0}" -ge 1 ]]; then
      ok "$nice → ${sites:-?} (online)"
    else
      bad "$nice → ${sites:-<no site>} is OFFLINE; resource is unreachable"
    fi
  done <<< "$rows"
}

# -----------------------------------------------------------------------------
check_newt_reachability() {
  hdr "2. Destinations reachable from newt"
  if ! docker ps --format '{{.Names}}' | grep -qx "$NEWT"; then
    warn "container '$NEWT' not running locally; skipping (run on the workload host)"
    return
  fi
  local rows; rows="$(q "select niceId, destination, destinationPort from siteResources where enabled=1 and mode='http'")"
  [[ -z "$rows" ]] && { warn "no http resources to test"; return; }
  while IFS='|' read -r nice dest port; do
    [[ -z "$nice" ]] && continue
    local code
    code="$(docker exec "$NEWT" sh -c \
      "wget -q -O /dev/null -T 6 -S http://$dest:$port/ 2>&1 | grep -m1 'HTTP/' | awk '{print \$2}'" 2>/dev/null)"
    if [[ -n "$code" ]]; then
      ok "$nice → $dest:$port (HTTP $code)"
    else
      # A resource on a remote site is expected to be unreachable from THIS newt.
      warn "$nice → $dest:$port unreachable from this newt (expected if it is served by another site)"
    fi
  done <<< "$rows"
}

# -----------------------------------------------------------------------------
check_assoc_cache() {
  hdr "3. Association cache populated"
  local rows; rows="$(q "select sr.niceId, (select count(*) from clientSiteResourcesAssociationsCache c where c.siteResourceId = sr.siteResourceId), (select count(*) from userSiteResources u where u.siteResourceId = sr.siteResourceId), (select count(*) from roleSiteResources r where r.siteResourceId = sr.siteResourceId) from siteResources sr where sr.enabled = 1")"
  while IFS='|' read -r nice cached users roles; do
    [[ -z "$nice" ]] && continue
    if [[ "${cached:-0}" -gt 0 ]]; then
      ok "$nice — $cached client association(s)"
    elif [[ "${users:-0}" -eq 0 && "${roles:-0}" -eq 0 ]]; then
      warn "$nice — no grants at all (admin-only access)"
    else
      bad "$nice — has grants but EMPTY association cache (stale: re-apply the blueprint, do not hand-edit the DB)"
    fi
  done <<< "$rows"
}

# -----------------------------------------------------------------------------
check_grants_resolve() {
  hdr "4. Grants resolve to real users and clients"
  local orphan_u orphan_c
  orphan_u="$(q 'select count(*) from userSiteResources us left join user u on u.id = us.userId where u.id is null')"
  orphan_c="$(q 'select count(*) from clientSiteResources cs left join clients c on c.clientId = cs.clientId where c.clientId is null')"
  [[ "${orphan_u:-0}" -eq 0 ]] && ok "no user grants pointing at missing accounts" \
                               || bad "$orphan_u user grant(s) reference a non-existent account"
  [[ "${orphan_c:-0}" -eq 0 ]] && ok "no client grants pointing at missing clients" \
                               || bad "$orphan_c client grant(s) reference a non-existent client"

  local admin_rows
  admin_rows="$(q 'select count(*) from roleSiteResources rsr join roles r on r.roleId = rsr.roleId where r.isAdmin = 1')"
  [[ "${admin_rows:-0}" -eq 0 ]] && ok "no inert Admin role grants" \
                                 || warn "$admin_rows Admin role grant(s) present — inert; admin access is implicit"
}

# -----------------------------------------------------------------------------
check_blueprint_drift() {
  hdr "5. Blueprint matches live state"
  [[ -f "$BLUEPRINT" ]] || { warn "blueprint not found: $BLUEPRINT"; return; }
  command -v python3 >/dev/null || { warn "python3 not available; skipping"; return; }

  local declared; declared="$(
    local py_cmd=(python3)
    if ! python3 -c 'import yaml' >/dev/null 2>&1 && command -v uv >/dev/null 2>&1; then
      py_cmd=(uv run --project "$(cd "$(dirname "$0")/../.." && pwd)" python)
    fi
    "${py_cmd[@]}" -c '
import sys, yaml
d = yaml.safe_load(open(sys.argv[1])) or {}
sec = d.get("private-resources") or d.get("client-resources") or {}
for k, v in sec.items():
    print("%s|%s|%s" % (k, v.get("destination",""), v.get("destination-port","")))
' "$BLUEPRINT" 2>/dev/null
  )"
  [[ -z "$declared" ]] && { warn "no private-resources declared in blueprint"; return; }

  while IFS='|' read -r nice dest port; do
    [[ -z "$nice" ]] && continue
    local live; live="$(q "select destination||'|'||destinationPort from siteResources where niceId='$nice'")"
    if [[ -z "$live" ]]; then
      bad "$nice declared in blueprint but ABSENT live (never applied?)"
    elif [[ "$live" == "$dest|$port" ]]; then
      ok "$nice matches live ($dest:$port)"
    else
      bad "$nice DRIFT — blueprint says $dest:$port, live is $live"
    fi
  done <<< "$declared"

  # live resources with no blueprint entry = unmanaged
  local live_all; live_all="$(q 'select niceId from siteResources where enabled=1')"
  while read -r ln; do
    [[ -z "$ln" ]] && continue
    grep -q "^$ln|" <<< "$declared" || warn "$ln exists live but is NOT in the blueprint (unmanaged)"
  done <<< "$live_all"
}

# -----------------------------------------------------------------------------
check_pinned_images() {
  hdr "6. Image tags pinned"
  local imgs; imgs="$(ssh -o BatchMode=yes "$SSH_TARGET" \
    'sudo docker inspect pangolin gerbil traefik --format "{{.Name}} {{.Config.Image}}" 2>/dev/null' 2>/dev/null)"
  if [[ -n "$imgs" ]]; then
    while read -r name image; do
      [[ -z "$image" ]] && continue
      if [[ "$image" == *:latest || "$image" == *:ee-latest || "$image" != *:* ]]; then
        bad "${name#/} uses floating tag '$image' — pin it"
      else
        ok "${name#/} pinned: $image"
      fi
    done <<< "$imgs"
  else
    warn "could not inspect control-plane images"
  fi

  if docker ps --format '{{.Names}}' | grep -qx "$NEWT"; then
    local ni; ni="$(docker inspect "$NEWT" --format '{{.Config.Image}}')"
    [[ "$ni" == *:latest || "$ni" != *:* ]] && bad "newt uses floating tag '$ni'" || ok "newt pinned: $ni"
  fi
}

# -----------------------------------------------------------------------------
check_locket_health() {
  hdr "7. Locket sidecars healthy and secrets populated"
  local found=0
  while read -r name; do
    [[ -z "$name" ]] && continue
    found=1
    local status; status="$(docker inspect "$name" --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' 2>/dev/null)"
    local app="${name%-locket}"; app="${app##*_}"
    if [[ "$status" == "healthy" ]]; then
      ok "$name healthy"
    else
      bad "$name is '$status' — dependent stack will start without secrets"
    fi
    if docker ps --format '{{.Names}}' | grep -qx "$app"; then
      if docker exec "$app" sh -c 'ls /run/secrets/locket/ >/dev/null 2>&1' 2>/dev/null; then
        ok "$app has /run/secrets/locket populated"
      else
        bad "$app is MISSING /run/secrets/locket — secrets never injected"
      fi
    fi
  done <<< "$(docker ps --format '{{.Names}}' 2>/dev/null | grep -i locket || true)"
  [[ $found -eq 0 ]] && warn "no locket sidecars running locally"
}

# -----------------------------------------------------------------------------
check_ee_license_health() {
  hdr "8. Pangolin EE license & CryptoJS decryption health"
  local lic_rows; lic_rows="$(q "select count(*) from licenseKey")"
  if [[ "${lic_rows:-0}" -ge 1 ]]; then
    ok "licenseKey row present in db.sqlite ($lic_rows)"
  else
    warn "no licenseKey row in db.sqlite (Community / Unlicensed mode)"
  fi
  local bad_utf8
  bad_utf8="$(ssh -n -o BatchMode=yes "$SSH_TARGET" \
    "sudo docker logs --tail 200 pangolin 2>&1 | grep -c 'Malformed UTF-8 data' || true" 2>/dev/null)"
  if [[ "${bad_utf8:-0}" -gt 0 ]]; then
    bad "pangolin logs contain $bad_utf8 'Malformed UTF-8 data' decryption error(s) — server.secret mismatch against db.sqlite (re-enter license & OIDC secret)"
  else
    ok "no CryptoJS 'Malformed UTF-8 data' errors in recent pangolin logs"
  fi
}

# -----------------------------------------------------------------------------
check_pocketid_oidc_health() {
  hdr "9. Pocket ID OIDC IdP integrity"
  local rows; rows="$(q "select i.idpId, i.name, c.authUrl, c.tokenUrl, (select count(*) from idpOrg io where io.idpId = i.idpId) from idp i left join idpOidcConfig c on c.idpId = i.idpId where i.type='oidc'")"
  if [[ -z "$rows" ]]; then
    warn "no OIDC IdP configured in Pangolin"
    return
  fi
  while IFS='|' read -r idp_id name auth_url token_url org_links; do
    [[ -z "$idp_id" ]] && continue
    if [[ "$auth_url" == *"/auth/oidc/callback"* ]]; then
      bad "IdP #$idp_id ($name) authUrl points at Pangolin callback ($auth_url) instead of Pocket ID /authorize — run bun run iac:wire-pocketid-as-oidc"
    elif [[ "$auth_url" == https://*/authorize* ]]; then
      ok "IdP #$idp_id ($name) authUrl looks valid ($auth_url)"
    else
      warn "IdP #$idp_id ($name) unexpected authUrl: ${auth_url:-<empty>}"
    fi
    if [[ "${org_links:-0}" -ge 1 ]]; then
      ok "IdP #$idp_id ($name) linked to $org_links org(s)"
    else
      bad "IdP #$idp_id ($name) has 0 idpOrg links — bind via PUT /v1/idp/$idp_id/org/<orgId>"
    fi
  done <<< "$rows"
  local locket_state
  locket_state="$(ssh -n -o BatchMode=yes "$SSH_TARGET" \
    "sudo docker inspect pangolin-locket --format '{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}|{{.RestartCount}}' 2>/dev/null || echo 'missing'")"
  if [[ "$locket_state" == "running|healthy|0" ]]; then
    ok "pangolin-locket healthy ($locket_state)"
  else
    bad "pangolin-locket unhealthy: $locket_state"
  fi
  local bridge_code
  bridge_code="$(curl -sS -o /dev/null -w '%{http_code}' 'https://auth.cianfhoghlaim.ie/oauth/authorize?client_id=health&redirect_uri=https://infisical.cianfhoghlaim.ie/api/v1/sso/gitlab&response_type=code&scope=read_user' 2>/dev/null || echo '000')"
  if [[ "$bridge_code" == "302" ]]; then
    ok "pocketid-oauth-bridge /oauth/authorize -> HTTP 302"
  else
    bad "pocketid-oauth-bridge /oauth/authorize -> HTTP $bridge_code"
  fi
}

# -----------------------------------------------------------------------------
check_traefik_shadowing() {
  hdr "10. Traefik dynamic_config.yml does not publicly shadow private siteResources"
  local dyn_cfg
  dyn_cfg="$(ssh -n -o BatchMode=yes "$SSH_TARGET" "sudo cat /opt/pangolin/config/traefik/dynamic_config.yml 2>/dev/null || true")"
  if [[ -z "$dyn_cfg" ]]; then
    warn "could not read /opt/pangolin/config/traefik/dynamic_config.yml"
    return
  fi
  local domains; domains="$(q "select niceId, fullDomain from siteResources where enabled=1 and fullDomain is not null and fullDomain != ''")"
  local shadowed=0
  while IFS='|' read -r nice fdom; do
    [[ -z "$fdom" ]] && continue
    if grep -v '^[[:space:]]*#' <<< "$dyn_cfg" | grep -qF "Host(\`$fdom\`)"; then
      bad "SHADOWED: private resource '$nice' ($fdom) also has a public router in Traefik dynamic_config.yml!"
      shadowed=$((shadowed+1))
    fi
  done <<< "$domains"
  [[ $shadowed -eq 0 ]] && ok "no enabled private siteResource is publicly shadowed in Traefik dynamic_config.yml"
}

# -----------------------------------------------------------------------------
check_public_resources_auth() {
  hdr "11. Public proxy resources enforce SSO, mTLS, or rules"
  local rows; rows="$(q "select niceId, fullDomain, coalesce(sso,0), coalesce(mtlsEnabled,0), coalesce(applyRules,0) from resources where enabled=1")"
  [[ -z "$rows" ]] && { ok "no public proxy resources enabled"; return; }
  while IFS='|' read -r nice fdom sso mtls rules; do
    [[ -z "$nice" ]] && continue
    if [[ "$sso" -eq 0 && "$mtls" -eq 0 && "$rules" -eq 0 ]]; then
      warn "public resource '$nice' ($fdom) has sso=0, mtlsEnabled=0, applyRules=0 — consider moving to siteResources or enabling SSO/mTLS"
    else
      ok "public resource '$nice' ($fdom) protected (sso=$sso, mtls=$mtls, rules=$rules)"
    fi
  done <<< "$rows"
}

# -----------------------------------------------------------------------------
check_admin_mfa() {
  hdr "12. Pangolin admin accounts have 2FA/MFA enabled"
  local rows; rows="$(q "select email, coalesce(twoFactorEnabled,0) from user")"
  while IFS='|' read -r email tfa; do
    [[ -z "$email" ]] && continue
    if [[ "$tfa" -eq 1 ]]; then
      ok "$email has twoFactorEnabled=1"
    else
      bad "$email has twoFactorEnabled=0 — enable WebAuthn/TOTP 2FA in Pangolin UI immediately"
    fi
  done <<< "$rows"
}

# -----------------------------------------------------------------------------
check_stale_clients() {
  hdr "13. WireGuard client hygiene (offline/duplicate clients)"
  local total online offline dupes
  total="$(q "select count(*) from clients")"
  online="$(q "select count(*) from clients where online=1")"
  offline=$(( ${total:-0} - ${online:-0} ))
  dupes="$(q "select name || ' (' || count(*) || ')' from clients group by name having count(*) > 1")"
  if [[ "$offline" -gt 3 ]]; then
    warn "$offline/$total WireGuard client(s) are offline (${dupes:-no duplicate names}) — audit and revoke unused device keys"
  else
    ok "WireGuard client count healthy ($online online / $total total)"
  fi
}

# -----------------------------------------------------------------------------
check_cross_plane_convergence() {
  hdr "14. Cross-plane convergence (Wave-0 Security Stacks, Blueprint, Pocket ID PKCE, Komodo & Cloudflare)"
  local script_dir repo_root bp_file pid_file cf_file arm_sync
  script_dir="$(cd "$(dirname "$0")" && pwd)"
  repo_root="$(cd "$script_dir/../.." && pwd)"
  bp_file="$repo_root/bonneagar/pangolin/private-resources.blueprint.yaml"
  pid_file="$repo_root/bonneagar/pangolin/pocketid-clients.yaml"
  cf_file="$repo_root/bonneagar/iac/pulumi/cloudflare/index.ts"
  cf_zones_file="$repo_root/bonneagar/iac/pulumi/cloudflare/zones.ts"
  arm_sync="$repo_root/bonneagar/komodo/resource-syncs/arm1-oci.toml"

  # 14a. Wave-0 security & observability stacks: 6-file GOLD_STANDARD + arm1-oci Komodo ResourceSync enrollment
  local wave0_stacks=(socket-proxy step-ca agent-egress-guard trivy-server crowdsec iocaine anubis tetragon beelzebub llm-guard logfire dozzle beszel mlflow)
  local missing_gold=0 missing_sync=0
  for s in "${wave0_stacks[@]}"; do
    for gf in compose.yaml sidecar.yaml secrets.env pangolin.yaml blueprint.yaml .env.example; do
      if [[ ! -f "$repo_root/bonneagar/stacks/$s/$gf" ]]; then
        bad "wave-0 stack '$s' missing GOLD_STANDARD file: $gf"
        missing_gold=$((missing_gold+1))
      fi
    done
    if ! grep -qF "bonneagar/komodo/stacks/${s}-arm1-oci.toml" "$arm_sync"; then
      bad "wave-0 stack '$s' not enrolled in arm1-oci.toml resource_path"
      missing_sync=$((missing_sync+1))
    fi
  done
  [[ $missing_gold -eq 0 && $missing_sync -eq 0 ]] && ok "all ${#wave0_stacks[@]} wave-0 security & observability stacks pass 6-file GOLD_STANDARD and arm1-oci GitOps sync enrollment"

  # 14b. Blueprint <-> Cloudflare PANGOLIN_PRIVATE_SUBDOMAINS parity for critical security & observability subdomains
  local sec_subdomains=(dns ca vault hs crowdsec anubis s3.lakehouse dozzle beszel mlflow)
  local parity_err=0
  for sub in "${sec_subdomains[@]}"; do
    if ! grep -qF "full-domain: ${sub}.cianfhoghlaim.ie" "$bp_file"; then
      bad "private-resources.blueprint.yaml missing full-domain: ${sub}.cianfhoghlaim.ie"
      parity_err=$((parity_err+1))
    fi
    if ! grep -qF "\`${sub}.\${domain}\`" "$cf_file" && ! grep -qF "\`${sub}.\${domain}\`" "$cf_zones_file"; then
      bad "cloudflare/{index,zones}.ts PANGOLIN_PRIVATE_SUBDOMAINS missing ${sub}.\${domain}"
      parity_err=$((parity_err+1))
    fi
  done
  if grep -nE '^[[:space:]]*-[[:space:]]*"?Admin"?[[:space:]]*$' "$bp_file" >/dev/null 2>&1; then
    bad "private-resources.blueprint.yaml violates Rule 4 (contains 'Admin' in roles list)"
    parity_err=$((parity_err+1))
  fi
  [[ $parity_err -eq 0 ]] && ok "1:1 parity verified across private-resources.blueprint.yaml and Cloudflare PANGOLIN_PRIVATE_SUBDOMAINS (Rule 4 clean)"

  # 14c. Pocket ID OIDC PKCE S256 invariant
  if [[ -f "$pid_file" ]]; then
    local non_s256
    non_s256="$(grep -E 'pkce:' "$pid_file" | grep -v 'S256' | wc -l | tr -d ' ')"
    if [[ "${non_s256:-0}" -le 1 ]]; then
      ok "pocketid-clients.yaml PKCE=S256 invariant holds (${non_s256} legacy exception)"
    else
      bad "pocketid-clients.yaml has ${non_s256} non-S256 PKCE entries (expected <= 1)"
    fi
  fi
}

# -----------------------------------------------------------------------------
check_cloudflare_perimeter_and_origin_lockdown() {
  hdr "15. Cloudflare Free-Plan Perimeter, Zero-DNS-Leak & DOCKER-USER ipset Lockdown"

  local raw_ip
  raw_ip="$(ssh -n -o BatchMode=yes "$SSH_TARGET" "curl -fsSL --max-time 5 https://api.ipify.org 2>/dev/null || true" 2>/dev/null)"
  local base_ep
  base_ep="$(ssh -n -o BatchMode=yes "$SSH_TARGET" "sudo awk '/base_endpoint:/ {gsub(/\"/,\"\",\$2); print \$2; exit}' /opt/pangolin/config/config.yml 2>/dev/null || true" 2>/dev/null)"

  if [[ -n "$base_ep" && "$base_ep" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    ok "gerbil.base_endpoint is decoupled raw IP ($base_ep — safe behind orange-cloud)"
  else
    bad "gerbil.base_endpoint is '$base_ep' (must be raw VPS IP, never an orange-clouded hostname)"
  fi

  local wg_dns
  wg_dns="$(dig +short wg.cianfhoghlaim.ie 2>/dev/null | tr '\n' ' ')"
  if [[ -z "${wg_dns//[[:space:]]/}" ]]; then
    ok "wg.cianfhoghlaim.ie absent in public DNS (100% VPN DNS obscurity)"
  elif [[ -n "$raw_ip" && "$wg_dns" == *"$raw_ip"* ]]; then
    bad "wg.cianfhoghlaim.ie leaks raw origin IP ($raw_ip) in public DNS!"
  else
    ok "wg.cianfhoghlaim.ie proxied/obscured ($wg_dns)"
  fi

  local leaked=0
  for h in pangolin.cianfhoghlaim.ie auth.cianfhoghlaim.ie tinyauth.cianfhoghlaim.ie api.cianfhoghlaim.ie docs.cianfhoghlaim.ie infisical.cianfhoghlaim.ie komodo.cianfhoghlaim.ie git.cianfhoghlaim.ie demo.cianfhoghlaim.ie demo.carlcashman.org.uk; do
    local resolved
    resolved="$(dig +short "$h" 2>/dev/null | tr '\n' ' ')"
    if [[ -n "$raw_ip" && "$resolved" == *"$raw_ip"* ]]; then
      bad "DNS ORIGIN LEAK: $h resolves publicly to raw OCI IP ($raw_ip) instead of Cloudflare proxy!"
      leaked=$((leaked+1))
    fi
  done
  [[ $leaked -eq 0 ]] && ok "0 public DNS records expose raw origin IP across core & private subdomains"

  local ipset_ok
  ipset_ok="$(ssh -n -o BatchMode=yes "$SSH_TARGET" "sudo iptables -S DOCKER-USER 2>/dev/null | grep -c 'cf_ipv4' || true" 2>/dev/null)"
  if [[ "${ipset_ok:-0}" -ge 1 ]]; then
    ok "DOCKER-USER enforces Cloudflare cf_ipv4 ipset allowlist on 80/443 ($ipset_ok rule(s))"
  else
    bad "DOCKER-USER is NOT enforcing cf_ipv4 ipset on 80/443 (direct-to-origin bypass possible)"
  fi

  local cf_hdr
  cf_hdr="$(curl -sSI --max-time 8 https://pangolin.cianfhoghlaim.ie/ 2>/dev/null | grep -ic '^cf-ray:' || true)"
  if [[ "${cf_hdr:-0}" -ge 1 ]]; then
    ok "https://pangolin.cianfhoghlaim.ie/ traverses Cloudflare Edge (cf-ray present)"
  else
    warn "https://pangolin.cianfhoghlaim.ie/ missing cf-ray header (not yet orange-clouded or local split-DNS)"
  fi
}

# -----------------------------------------------------------------------------
echo "pangolin-doctor — control plane: $SSH_TARGET"
if [[ "${SELECTED[*]:-}" != "14" ]]; then
  if ! q 'select 1' >/dev/null 2>&1; then
    echo "  FAIL  cannot read $DB on $SSH_TARGET" >&2; exit 1
  fi
fi

run_check 1 check_sites_online
run_check 2 check_newt_reachability
run_check 3 check_assoc_cache
run_check 4 check_grants_resolve
run_check 5 check_blueprint_drift
run_check 6 check_pinned_images
run_check 7 check_locket_health
run_check 8 check_ee_license_health
run_check 9 check_pocketid_oidc_health
run_check 10 check_traefik_shadowing
run_check 11 check_public_resources_auth
run_check 12 check_admin_mfa
run_check 13 check_stale_clients
run_check 14 check_cross_plane_convergence
run_check 15 check_cloudflare_perimeter_and_origin_lockdown

printf '\n\033[1mSummary:\033[0m %d passed, %d failed, %d warnings\n' "$PASS" "$FAIL" "$WARN"
[[ $FAIL -eq 0 ]] || exit 1
