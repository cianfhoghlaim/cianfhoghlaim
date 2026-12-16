# Deploying an Open Education & Research Lakehouse for $0/Month: Oracle Cloud Always-Free ARM64 + Garage S3 + Cloudflare

> **Replicable Public Guide** — Anyone can mimic this architecture to host a public, read-only research/education web app **plus 10–180 GB of full PDFs** for **$0/month**, while keeping private/air-gapped data, raw ingestion, and GPU AI inference strictly on a local workstation.

---

## 1. Architecture Overview (Zero-Egress Private Core → Zero-Port Public Edge)

```mermaid
flowchart LR
    subgraph Local["Local Workstation (Private / Air-Gapped)"]
        VAULT["Air-Gapped Vaults (NEVER Uploaded)<br/>Personal media, student scripts, private notes"]
        INGEST["Raw Ingestion & Local AI<br/>DLT · Dagster · Docling · Local Gemma 4 (:8888)<br/>HITL Review Studio (/hitl)"]
        SNAP["export_public_oci_snapshot.py<br/>Zero-Leak Audit (0 forbidden tokens)"]
        INGEST --> SNAP
    end

    subgraph OCI["Oracle Cloud Always-Free ARM64 VM (4 OCPU · 24 GB RAM · 200 GB Disk)"]
        JSON["/data/public_oci_export:ro<br/>public_provenance_bundle.json"]
        API["hono-api (oven/bun:1.4-slim)<br/>PUBLIC_READONLY_MODE=true (~100 MB RAM)"]
        GARAGE["Garage S3 v2.4 (dxflrs/garage)<br/>[s3_web] :3903 · public-pdfs (~80 MB RAM)"]
        CFD["cloudflared Tunnel Daemon (~40 MB RAM)<br/>ZERO open inbound TCP 80/443 ports!"]
        JSON --> API --> CFD
        GARAGE --> CFD
    end

    subgraph CF["Cloudflare Free Global Edge"]
        SPA["Cloudflare Workers Static Assets<br/>cianfhoghlaim.ie · app.cianfhoghlaim.ie<br/>+ Mozilla PDF.js Byte-Range Viewer"]
        WAF["WAF + Rate Limit + TLS Full (Strict)<br/>api.cianfhoghlaim.ie"]
        CDN["Cloudflare CDN Cache (*.pdf)<br/>docs.cianfhoghlaim.ie (Accept-Ranges: bytes)"]
        WAF --> CFD
        CDN --> CFD
        SPA -. "HTTPS GET /api/provenance/*" .-> WAF
        SPA -. "PDF.js ~100 KB Page Range Fetch" .-> CDN
    end

    SNAP -- "rsync (public snapshot only)" --> JSON
    INGEST -- "rclone / aws s3 sync (public PDFs only)" --> GARAGE
    USER["Public Visitors"] --> SPA
```

### Why This Exact $0/Month Combination Wins for Full PDF Hosting

If you want **all** public PDFs (e.g., 5,000+ official syllabi and past exam papers totaling 13.5–180 GB) directly browsable and downloadable for free — not just static preview thumbnails — here is how the S3 + Cloudflare free-tier options compare:

| Free-Tier S3 + Cloudflare Option | Free Storage | Free Egress | Fits 13.5 GB+ Full PDFs for $0? | When to Choose It |
| :--- | :--- | :--- | :--- | :--- |
| **Garage S3 (`[s3_web]`) on OCI Always-Free 200 GB Disk + `cloudflared` + Cloudflare CDN (Recommended)** | **~180 GB Free** | **10 TB/mo OCI + Unlimited CF Cache ($0)** | **YES (13× headroom)** | Default for Cianfhoghlaim and any open corpus > 10 GB |
| **Cloudflare R2 Free Tier** | 10 GB Free | Unlimited ($0) | Up to 10 GB (`~$0.015/GB-mo` above) | Zero-ops managed S3 if your corpus is `< 10 GB` |
| **Backblaze B2 + CF Bandwidth Alliance** | 10 GB Free | Unlimited via CF ($0) | Up to 10 GB (`~$0.006/GB-mo` above) | Managed S3 alternative if your corpus is `< 10 GB` |
| **OCI Object Storage Always-Free** | 10 GB Std + 10 GB Infreq | 10 TB/mo ($0) | Tight above 10 GB | Secondary off-VM backup |

### Resource Budget on Oracle Cloud Always-Free ARM64 (`VM.Standard.A1.Flex`)

| Service | Container Image | RAM Budget | Disk Budget | Exposure |
| :--- | :--- | :--- | :--- | :--- |
| `hono-api` (Read-Only Snapshot API) | `oven/bun:1.4-slim` (`arm64`) | ~100 MB | ~150 MB | `127.0.0.1:4010` → `cloudflared` |
| `garage-public` (Full-PDF S3 + `[s3_web]`) | `dxflrs/garage:v2.4.1` (`arm64`) | ~80 MB | 13.5–180 GB | `:3903` internal → `cloudflared` |
| `cloudflared` (Zero-Port Tunnel) | `cloudflare/cloudflared:latest` | ~40 MB | ~50 MB | Outbound HTTPS only (0 inbound ports) |
| **Total Public Footprint** | **3 containers** | **~220 MB / 24 GB (<1%)** | **~14 GB / 200 GB** | **0 open inbound HTTP/HTTPS ports** |

*(Everything private — air-gapped vaults, personal photo exports, student handwritten scripts, local GPU/Unsloth Gemma 4 `:8888`, Dagster heavy OCR, and the HITL mutation UI `/hitl` — stays strictly on your local machine.)*

---

## 2. Step-by-Step Deployment Guide

### Step 1: Provision the Oracle Cloud Always-Free ARM64 VM
1. In the **Oracle Cloud Console** (or via [bonneagar/iac/pulumi/oci/index.ts](../../bonneagar/iac/pulumi/oci/index.ts)):
   - Create a Compute Instance with shape **`VM.Standard.A1.Flex`**, **4 OCPUs**, **24 GB RAM**, **Ubuntu 22.04 or 24.04 Minimal (`aarch64`)**, and a **200 GB Boot Volume** (all 100% Always-Free).
2. **Lock down the VCN Security List**:
   - **Allow TCP `22`** ONLY from your home/VPN CIDR (or WireGuard `wg.cianfhoghlaim.ie` UDP `51820`).
   - **Do NOT open TCP `80` or `443`** — `cloudflared` connects outbound, making origin-IP WAF bypass impossible.
3. SSH into the VM and install Docker + UFW:
   ```bash
   sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2 ufw
   sudo usermod -aG docker "$USER"
   sudo ufw default deny incoming
   sudo ufw default allow outgoing
   sudo ufw allow 22/tcp   # Restrict to your IP or WireGuard interface
   sudo ufw enable
   ```

---

### Step 2: Export & Audit the Zero-Leak Public Snapshot (On Local Machine)
Never copy your full local database or private folders to the VPS. Generate a clean, audited read-only snapshot first:

```bash
uv run python scripts/export_public_oci_snapshot.py
```

Verify the output prints `"ok": true` and `"vault_leak_check": "PASS (0 forbidden tokens)"`, then sync **only** the public export folder to OCI:

```bash
rsync -avz --delete \
  ../stedding/public_oci_export/ \
  ubuntu@<YOUR_OCI_IP>:/opt/cianfhoghlaim/public_oci_export/
```

---

### Step 3: Start the Read-Only API + Garage S3 + `cloudflared` Stack on OCI
1. In the **Cloudflare Zero Trust Dashboard** → **Networks → Tunnels → Create a tunnel**:
   - Name it `cianfhoghlaim-oci-public` and copy the `CLOUDFLARE_TUNNEL_TOKEN`.
   - Add two **Public Hostnames** in the tunnel route table:
     - `api.<your-domain>` → `http://hono-api:4010`
     - `docs.<your-domain>` → `http://garage-public:3903` (set **Additional Application Settings → HTTP Settings → HTTP Host Header** to `public-pdfs.web.<your-domain>`)
2. Copy [bonneagar/stacks/public-oci/](../../bonneagar/stacks/public-oci/) to `/opt/cianfhoghlaim/` on the OCI VM, create `.env` from `.env.example` with your `CLOUDFLARE_TUNNEL_TOKEN` and `GARAGE_RPC_SECRET`, and launch:
   ```bash
   cd /opt/cianfhoghlaim
   docker compose -f compose.public-oci.yaml up -d
   ```
3. Initialize the single-node Garage S3 layout and public website bucket **once**:
   ```bash
   NODE_ID=$(docker exec oci-garage-public /garage status | awk '/NO ROLE/{print $1; exit}')
   docker exec oci-garage-public /garage layout assign -z oci-arm1 -c 160G "$NODE_ID"
   docker exec oci-garage-public /garage layout apply --version 1
   docker exec oci-garage-public /garage bucket create public-pdfs
   docker exec oci-garage-public /garage bucket website --allow public-pdfs
   docker exec oci-garage-public /garage key create public-pdfs-sync
   docker exec oci-garage-public /garage bucket allow --read --write --owner public-pdfs --key public-pdfs-sync
   ```

---

### Step 4: Sync All Public PDFs from Local Disk → OCI Garage S3
Open an SSH port-forward (or WireGuard tunnel) to OCI's loopback Garage S3 API (`127.0.0.1:3900`) and run a resumable, checksummed sync of **only** your public education PDFs (never private vaults!):

```bash
# Terminal 1: secure SSH tunnel to OCI Garage S3 API (bound strictly to 127.0.0.1 on OCI)
ssh -N -L 13900:127.0.0.1:3900 ubuntu@<YOUR_OCI_IP>

# Terminal 2: sync all 5,195+ public British Isles PDFs to s3://public-pdfs
AWS_ACCESS_KEY_ID="<key_id>" \
AWS_SECRET_ACCESS_KEY="<secret_key>" \
aws --endpoint-url http://127.0.0.1:13900 s3 sync \
  ../stedding/downloads/british_isles/ \
  s3://public-pdfs/british_isles/ \
  --exclude "*" --include "*.pdf" \
  --cache-control "public, max-age=31536000, immutable" \
  --content-type "application/pdf"
```

Every PDF is now live at `https://docs.<your-domain>/british_isles/<subnation>/<qualification>/<subject>/<file>.pdf` with full HTTP **`Accept-Ranges: bytes`** support so Mozilla PDF.js streams only ~100 KB per page!

---

### Step 5: Configure Cloudflare Edge Caching & CORS for `docs.<your-domain>`
In **Cloudflare Dashboard → Caching → Cache Rules**, create one rule:
- **Match**: `Hostname equals docs.<your-domain>` AND `URI Path ends with .pdf`
- **Action**: Eligible for cache · Edge TTL: **1 month** · Browser TTL: **1 day**

In **Rules → Transform Rules → Modify Response Header** (for `docs.<your-domain>`), add CORS headers so browser PDF.js can byte-range fetch cleanly from `app.<your-domain>`:
- `Access-Control-Allow-Origin`: `https://app.<your-domain>`
- `Access-Control-Allow-Methods`: `GET, HEAD, OPTIONS`
- `Access-Control-Expose-Headers`: `Accept-Ranges, Content-Range, Content-Length`

---

### Step 6: Deploy the Public Frontend to Cloudflare Workers Static Assets
Build the Vite SPA pointing at your public API and full-PDF CDN, then deploy with Wrangler (free tier) — or run the single automated script `./scripts/deploy_public_oci.sh`:

```bash
cd web/apps/cianfhoghlaim-nua
VITE_PUBLIC_DEMO_MODE="true" \
VITE_API_URL="https://api.<your-domain>" \
VITE_PUBLIC_DOCS_BASE_URL="https://docs.<your-domain>" \
bun run build

npx wrangler deploy
```

Attach your custom domains (`<your-domain>` and `app.<your-domain>`) under **Cloudflare Workers & Pages → Settings → Domains & Routes**.

#### Optional GPU-Free ARM64 Companion Profiles on `arm1-oci`
Because Tier A (`hono-api` + `garage-public` + `cloudflared`) uses only ~220 MB out of 24 GB RAM, `compose.public-oci.yaml` also includes opt-in GPU-free ARM64 profiles:
```bash
# Public read-only Marimo server for Notebooks 43 (Túatha) & 44 (2027 Elections) (~450 MB RAM)
docker compose -f compose.public-oci.yaml --profile notebooks up -d

# Lightweight Komodo Periphery GitOps agent (~80 MB RAM)
docker compose -f compose.public-oci.yaml --profile ops up -d

# CPU-only Rust SpacetimeDB for Túatha /mmo (~300 MB RAM)
docker compose -f compose.public-oci.yaml --profile mmo up -d
```

---

### Step 7: Security Hardening & Live Verification Checklist
1. **Cloudflare SSL/TLS**: Set encryption mode to **Full (Strict)** and enable **Always Use HTTPS**.
2. **Cloudflare WAF**: Apply [bonneagar/iac/pulumi/cloudflare/index.ts](../../bonneagar/iac/pulumi/cloudflare/index.ts) (geo-allowlist + `/api/*` rate-limiting at 60 req/min per IP).
3. **Run the Zero-Leak & Public Smoke Verification**:
   ```bash
   # 1. Public endpoints MUST return 200 (Education, Túatha Dual-World Atlas, Cianchosaint 2027 Elections + Live Simulator)
   curl -sf https://api.<your-domain>/api/health
   curl -sf https://api.<your-domain>/api/provenance/subjects | head -c 200
   curl -sf https://api.<your-domain>/api/sruth/cianchosaint/provenance/ie | head -c 200
   curl -sf "https://api.<your-domain>/api/sruth/tuatha/historical-atlas?era=era_2_early_medieval_tuatha" | head -c 200
   curl -sf "https://api.<your-domain>/api/sruth/cianchosaint/elections-atlas?contest=ni_2027" | head -c 200
   curl -sf -X POST -H "Content-Type: application/json" \
     -d '{"contest_id":"liverpool_2027","party_swings":{"Lab":-4,"LD":3}}' \
     https://api.<your-domain>/api/sruth/cianchosaint/elections-simulate | head -c 200

   # 2. Full PDF byte-range fetch MUST return 206 Partial Content
   curl -sI -H "Range: bytes=0-1023" \
     https://docs.<your-domain>/british_isles/republic_of_ireland/leaving_certificate/chemistry/en/SC-Chemistry-Specification-EN.pdf \
     | grep -iE "HTTP/|content-range|accept-ranges|cf-cache-status"

   # 3. Private / mutation / vault endpoints MUST return 403
   for ep in /api/hitl/queue/zotero /api/ops/architecture /api/render/page /api/sruth/cianchosaint/overview /api/sruth/cianchosaint/photos /api/sruth/cianchosaint/ulster-geospatial; do
     code=$(curl -s -o /dev/null -w "%{http_code}" "https://api.<your-domain>${ep}")
     echo "${ep} -> HTTP ${code} (expected 403)"
   done
   ```
