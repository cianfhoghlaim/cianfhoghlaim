#!/usr/bin/env python3
"""Generate crisp, GitHub-compatible Atlantic-to-Gold SVG architecture & stack-synergy diagrams.

Outputs 6 zero-external-dependency SVG visual assets under `docs/assets/architecture/`:
  1. `monorepo-5-domain-4-axis-matrix.svg`
  2. `bonneagar-4layer-auth-and-locket-v04.svg`
  3. `meaisinfhoghlaim-4path-vlm-ocr-ensemble.svg`
  4. `cianfhoghlaim-biep-8nation-pipeline.svg`
  5. `cianchosaint-ciandlithe-airgap-split.svg`
  6. `ncce-y8-python-pedagogy-grid.svg`
"""

from __future__ import annotations

from html import escape
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "docs" / "assets" / "architecture"

FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"


def _svg_header(width: int, height: int, title: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title)}">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#071921"/>
      <stop offset="55%" stop-color="#0b2530"/>
      <stop offset="100%" stop-color="#112f3b"/>
    </linearGradient>
    <linearGradient id="goldBar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#0f766e"/>
      <stop offset="50%" stop-color="#14b8a6"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
    <marker id="arrowGold" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#f59e0b"/>
    </marker>
    <marker id="arrowTeal" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2dd4bf"/>
    </marker>
  </defs>
  <rect width="{width}" height="{height}" rx="16" fill="url(#bgGrad)" stroke="#1e4e5f" stroke-width="2"/>
  <rect x="24" y="18" width="{width - 48}" height="4" rx="2" fill="url(#goldBar)"/>
"""


def _card(
    x: int,
    y: int,
    w: int,
    h: int,
    heading: str,
    lines: list[str],
    *,
    accent: str = "#14b8a6",
    bg: str = "#0d2b36",
) -> str:
    parts = [
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{bg}" stroke="{accent}" stroke-width="1.6"/>',
        f'  <rect x="{x}" y="{y}" width="{w}" height="28" rx="10" fill="{accent}" fill-opacity="0.18"/>',
        f'  <text x="{x + 12}" y="{y + 19}" fill="#f8fafc" font-family="{FONT}" font-size="13" font-weight="700">{escape(heading)}</text>',
    ]
    cy = y + 45
    for ln in lines:
        parts.append(
            f'  <text x="{x + 12}" y="{cy}" fill="#cbd5e1" font-family="{FONT}" font-size="11.5">{escape(ln)}</text>'
        )
        cy += 17
    return "\n".join(parts)


def build_5_domain_matrix() -> str:
    w, h = 1160, 620
    out = [
        _svg_header(w, h, "Cianfhoghlaim 5-Domain x 4-Axis Software Stack & Pipeline Matrix"),
        f'  <text x="32" y="50" fill="#f8fafc" font-family="{FONT}" font-size="20" font-weight="800">Cianfhoghlaim Monorepo — 5 Flagship Domains × 4 Composable Stack Axes</text>',
        f'  <text x="32" y="71" fill="#94a3b8" font-family="{FONT}" font-size="12.5">Shared zero-trust substrate (packages/* · schemas_src/ · web/packages/* · bonneagar/) with strict zero cross-sruth imports</text>',
    ]
    cols = [
        (210, "1. Data Engineering", "#14b8a6"),
        (445, "2. Web & Reactive UI", "#38bdf8"),
        (680, "3. Zero-Trust Infra", "#f59e0b"),
        (915, "4. Agentic Dev Stack", "#a78bfa"),
    ]
    for cx, label, color in cols:
        out.append(
            f'  <rect x="{cx}" y="88" width="222" height="30" rx="7" fill="{color}" fill-opacity="0.22" stroke="{color}" stroke-width="1.3"/>'
        )
        out.append(
            f'  <text x="{cx + 111}" y="108" text-anchor="middle" fill="#f8fafc" font-family="{FONT}" font-size="12.5" font-weight="700">{escape(label)}</text>'
        )

    rows = [
        (
            "cianfhoghlaim\n(8-Nation BIEP)",
            "#2dd4bf",
            [
                ["dlt 1.33+ · Dagster dg 1.13+", "DuckLake 1.5.5 · LanceDB RRF", "CocoIndex 1.4 · MotherDuck"],
                ["TanStack Start 1.0 (14 libs)", "Self-Hosted Convex · Hono/oRPC", "CopilotKit v2 · AG-UI · A2UI"],
                ["arm1-oci Lakehouse + Garage S3", "Cloudflare Workers $0 Edge", "Jupyter (:8889) + TinyAuth"],
                ["mise · uv · bun · OpenSpec 2.3", "84 Jupyter + 9 Colab + Marimo", "Google ADK 2.16 · Bombadil LTL"],
            ],
        ),
        (
            "cianchosaint\n(Cyber & Policing)",
            "#f59e0b",
            [
                ["Allowlist dlt OSINT + H3 Hex", "PR-STV/FPTP DuckDB Simulators", "5x5x5 NIM SQLite WAL + Stroom"],
                ["/elections V8 Isolate Studio", "/cianchosaint Clearance Views", "12-Party 4-Channel Comparator"],
                ["INTRANET_AIRGAP_MODE=1 Diode", "Shamir GF(2^521-1) + ML-KEM", "Apple SEP 27.3.1 CVE Gates"],
                ["Gemma 4 (:8888) Zero-Egress", "CaMeL + CodeMender + Bailo v2", "intranet_airgap_bootstrap.py"],
            ],
        ),
        (
            "ciandlithe\n(BLIG v1 Legal)",
            "#38bdf8",
            [
                ["7-Cohort x 8-Nation BLIP dlt", "Statutes, BAILII, WRC, PIAB", "Cognee + Graphiti Case Graphs"],
                ["7 Claimant/Counsel Routes", "No-Auto-Submit Dossier UI", "DocuSeal + Stirling-PDF Forms"],
                ["stedding/dlithe_vault Air-Gap", "Apple FileVault + SEP Enclave", "rclone XSalsa20 archive-crypt"],
                ["FACTS Grounding + RAGAS Legal", "Pydantic v2 osint_ceiling=True", "Local Gemma 4 26B-A4B Review"],
            ],
        ),
        (
            "bonneagar\n(Zero-Trust IaC)",
            "#f97316",
            [
                ["infra_catalog.py -> DuckLake", "Códeolas Drift -> DuckDB", "3-2-1 Postgres/Garage Streams"],
                ["Pangolin EE 1.29.1 + Otterscan", "Pocket ID v3 Passkey Portal", "ADK Web (:8020) & Paseo (:6767)"],
                ["4-Layer Auth + Step-CA mTLS", "Locket v0.4 (5 Vault Providers)", "Komodo v2.4 + OpenBao 2.4.1"],
                ["TypeScript IaC + 4-Tier Pulumi", "stack-doctor.sh (113+ Stacks)", "Forgejo v11 + CrowdSec + Trivy"],
            ],
        ),
        (
            "meaisinfhoghlaim\n(OCR/VLM & ML)",
            "#a78bfa",
            [
                ["LazyPDFFactory (16 DocTypes)", "4-Path VLM/OCR Consensus", "900 Pydantic v2 + 556 Extractors"],
                ["Transformers.js 4.4 WebGPU", "7-Stage QR/PDF Certificates", "iPad Pencil WebDAV/Stroke Root"],
                ["M4 Max Metal :8888 + Modal GPU", "PlanetScale PS-5 Shard Leases", "20 TB Google Drive archive-raw"],
                ["99-Model MODEL_REGISTRY", "Unsloth 4-bit Vision QLoRA", "Flower FedAvg + MLflow 3.18"],
            ],
        ),
    ]

    ry = 128
    for rtitle, raccent, cells in rows:
        tlines = rtitle.split("\n")
        out.append(
            f'  <rect x="28" y="{ry}" width="172" height="86" rx="9" fill="#0f2936" stroke="{raccent}" stroke-width="1.6"/>'
        )
        out.append(
            f'  <text x="40" y="{ry + 36}" fill="#f8fafc" font-family="{MONO}" font-size="13" font-weight="700">{escape(tlines[0])}</text>'
        )
        out.append(
            f'  <text x="40" y="{ry + 56}" fill="{raccent}" font-family="{FONT}" font-size="11.5" font-weight="600">{escape(tlines[1])}</text>'
        )
        for idx, clines in enumerate(cells):
            cx = cols[idx][0]
            caccent = cols[idx][2]
            out.append(
                f'  <rect x="{cx}" y="{ry}" width="222" height="86" rx="9" fill="#0b222d" stroke="{caccent}" stroke-opacity="0.55" stroke-width="1.2"/>'
            )
            ly = ry + 25
            for cl in clines:
                out.append(
                    f'  <text x="{cx + 10}" y="{ly}" fill="#e2e8f0" font-family="{FONT}" font-size="11.2">{escape(cl)}</text>'
                )
                ly += 21
        ry += 96

    out.append("</svg>\n")
    return "\n".join(out)


def build_bonneagar_security_svg() -> str:
    w, h = 1120, 470
    out = [
        _svg_header(w, h, "Bonneagar 4-Layer Auth & Multi-Provider Locket v0.4.0 Architecture"),
        f'  <text x="32" y="50" fill="#f8fafc" font-family="{FONT}" font-size="19" font-weight="800">Bonneagar Zero-Trust Edge, 4-Layer Identity &amp; Multi-Provider Locket v0.4.0</text>',
        f'  <text x="32" y="70" fill="#94a3b8" font-family="{FONT}" font-size="12.5">Two-Host Convergence (arm1-oci 24/7 ARM64 + bunchloch M4 Max) · Zero Open Workload Ports · 0400 RAM tmpfs Secrets</text>',
        _card(
            32,
            92,
            245,
            165,
            "Layer 1 & 2: Passkey & Web3 Auth",
            [
                "• BetterAuth ^1.7.30 (Customer/Web3)",
                "  Passkeys, TOTP, SIWE (viem), HIBP,",
                "  per-route rateLimit, oneTimeToken",
                "• Pocket ID v3.0.0 (Operator OIDC)",
                "  100% WebAuthn SEP/FIDO2 passkeys,",
                "  PKCE S256, allowed_groups, 365d log",
            ],
            accent="#38bdf8",
        ),
        _card(
            305,
            92,
            255,
            165,
            "Layer 3: Pangolin EE + TinyAuth",
            [
                "• Pangolin EE 1.29.1 (SQLite) + Badger",
                "  Block/Pass/Bypass rules, AI Gateway",
                "• Gerbil 1.6.1 + Newt 1.23.0 WireGuard",
                "• TinyAuth v5.2.0 ForwardAuth Bouncer",
                "  CIDR trustedproxies, oauth.groups,",
                "  path regexes & Remote-* headers",
            ],
            accent="#14b8a6",
        ),
        _card(
            588,
            92,
            250,
            165,
            "Layer 4: Locket v0.4.0 (5 Vaults)",
            [
                "1. infisical:// (v0.167.32 Primary)",
                "2. openbao:// & vault:// (OpenBao 2.4)",
                "3. bws:// (Bitwarden Secrets Mgr)",
                "4. op:// (1Password Connect REST)",
                "5. op:// (1Password Service Accts)",
                "→ SHA-256 diffed 0400 RAM tmpfs",
            ],
            accent="#f59e0b",
        ),
        _card(
            866,
            92,
            222,
            165,
            "GitOps, PKI & 3-2-1 Backups",
            [
                "• Forgejo v11 Central Git + Mirrors",
                "• Komodo v2.4.0 Ed25519 Pull Sync",
                "• Step-CA 24h X.509 mTLS & SSH CA",
                "• CrowdSec L7 + Trivy SBOM Server",
                "• 4-Tier Self-Hosted Pulumi State",
                "• 03:15 UTC XSalsa20 GDrive 3-2-1",
            ],
            accent="#a78bfa",
        ),
        _card(
            32,
            285,
            528,
            152,
            "arm1-oci (24/7 Control Plane & ClickHouse-Free Unified Lakehouse)",
            [
                "• Firewall: ufw + DOCKER-USER exposes ONLY 22/80/443 TCP & 21820/51820 UDP",
                "• All internal services bind 127.0.0.1 and route over newt_default DNS",
                "• Unified Lakehouse: Postgres 16 pgvector (:5432), Garage S3 (:3900),",
                "  Lakekeeper Iceberg (:8181), LanceDB (:8182), FalkorDB, Memgraph, Cognee",
                "• Agent Ops: Paseo (:6767 agy acp), JupyterLab (:8889), Self-Hosted Convex",
            ],
            accent="#2dd4bf",
        ),
        _card(
            588,
            285,
            500,
            152,
            "bunchloch (MacBook M4 Max — Metal GPU & Air-Gapped Zone-B Vaults)",
            [
                "• Outbound-only Newt 1.23.0 WireGuard tunnel (zero inbound open ports)",
                "• Tier-3 Local Unsloth Gemma 4 (:8888: 26B-A4B MoE & E4B Vision)",
                "• LiteLLM (:4000), Docling-Serve (:5001), Crawl4AI 0.9.6 (:11235)",
                "• Zone-B stedding/ vaults (dlithe_vault, chosaint_vault, identity) locked",
                "  to local Apple Silicon SEP + FileVault (zero cloud egress enforced)",
            ],
            accent="#f97316",
        ),
        '  <line x1="277" y1="175" x2="301" y2="175" stroke="#2dd4bf" stroke-width="2" marker-end="url(#arrowTeal)"/>',
        '  <line x1="560" y1="175" x2="584" y2="175" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrowGold)"/>',
        '  <line x1="838" y1="175" x2="862" y2="175" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrowGold)"/>',
        '  <line x1="560" y1="360" x2="584" y2="360" stroke="#2dd4bf" stroke-width="2.2" marker-start="url(#arrowTeal)" marker-end="url(#arrowTeal)"/>',
        "</svg>\n",
    ]
    return "\n".join(out)


def build_meaisinfhoghlaim_svg() -> str:
    w, h = 1120, 430
    out = [
        _svg_header(w, h, "Meaisinfhoghlaim 4-Path VLM/OCR Ensemble, Pydantic v2 Extraction & Federated QLoRA"),
        f'  <text x="32" y="50" fill="#f8fafc" font-family="{FONT}" font-size="19" font-weight="800">Meaisinfhoghlaim — 4-Path VLM/OCR Ensemble, Typed Schemas &amp; Unsloth QLoRA</text>',
        f'  <text x="32" y="70" fill="#94a3b8" font-family="{FONT}" font-size="12.5">99-Entry MODEL_REGISTRY · 16 Domain DocumentSource Types · 900 Pydantic v2 Models · 556 @structured_extractor Callables</text>',
        _card(
            32,
            95,
            200,
            295,
            "1. DocumentSource Intake",
            [
                "LazyPDFFactory routes:",
                "• NCCA / SEC / CCEA",
                "• STATUTE / JUDGMENT",
                "• POLICE_OSINT / CYBER",
                "• Seanchló Manuscripts",
                "• iPad Apple Pencil PDF",
                "• PyMuPDF BBox + SHA256",
            ],
            accent="#38bdf8",
        ),
        _card(
            258,
            95,
            250,
            295,
            "2. 4-Path OCR/VLM Ensemble",
            [
                "Path A: Docling-Serve (:5001)",
                "  Table/grid layout markdown",
                "Path B: PaddleOCR / Dots-OCR",
                "  + Unstract (:8000) bbox lines",
                "Path C: Tier-1 Gemini 4 Neon",
                "  (Zone-A public documents)",
                "Path D: Tier-3 Gemma 4 :8888",
                "  (26B-A4B & E4B zero-egress)",
                "  + olmOCR-2 / Gaelic fada CER",
            ],
            accent="#14b8a6",
        ),
        _card(
            534,
            95,
            265,
            295,
            "3. Pydantic v2 + Consensus",
            [
                "• schemas_src/ (900 models)",
                "• google-genai json_schema",
                "• HF transformers llguidance",
                "• Transformers.js 4.4 WebGPU",
                "• IrishEnglishAligner (4 modes:",
                "  VecAlign, HunAlign, Gaois,",
                "  ColPali visual patches)",
                "• RAGAS biep_consensus gate",
                "→ Zod v4 + Convex codegen",
            ],
            accent="#f59e0b",
        ),
        _card(
            825,
            95,
            263,
            295,
            "4. Indexing & Training Loop",
            [
                "• CocoIndex 1.4 EmbeddingGemma-2",
                "  (768-d bfloat16 -> LanceDB)",
                "• DuckLake 1.5.5 ACID Parquet",
                "• Unsloth 4-bit Vision QLoRA",
                "  (Colab L4/A100 + Modal H100",
                "  for Zone-A; M4 Max for Zone-B)",
                "• Flower FedAvg LoRA deltas",
                "• MLflow 3.18 + Langfuse v4",
            ],
            accent="#a78bfa",
        ),
        '  <line x1="232" y1="240" x2="254" y2="240" stroke="#2dd4bf" stroke-width="2" marker-end="url(#arrowTeal)"/>',
        '  <line x1="508" y1="240" x2="530" y2="240" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrowGold)"/>',
        '  <line x1="799" y1="240" x2="821" y2="240" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrowGold)"/>',
        "</svg>\n",
    ]
    return "\n".join(out)


def build_biep_pipeline_svg() -> str:
    w, h = 1120, 400
    out = [
        _svg_header(w, h, "Cianfhoghlaim 8-Jurisdiction British Isles Education Pipeline (BIEP v3)"),
        f'  <text x="32" y="50" fill="#f8fafc" font-family="{FONT}" font-size="19" font-weight="800">Cianfhoghlaim BIEP v3 — 8 British Isles Jurisdictions &amp; 8 Insular Vernaculars</text>',
        f'  <text x="32" y="70" fill="#94a3b8" font-family="{FONT}" font-size="12.5">IE (NCCA/SEC) · EN (Ofqual/NCCE) · WL (WJEC) · NI (CCEA) · SC (SQA) · IM · JE · GG | 1.5x Celtic Vernacular Bonus</text>',
        _card(
            32,
            95,
            245,
            265,
            "Stage 1–2: Cache-First Ingest",
            [
                "• Crawl4AI 0.9.6 + OssBrowser",
                "• USE_LOCAL_SCRAPES=true cache",
                "• 66 dlt 1.33+ merge sources",
                "• 5,003 ROI LC/JC PDFs + UK/CD",
                "• Dagster dg 1.13+ (1,159 specs,",
                "  18 change-detection sensors)",
            ],
            accent="#14b8a6",
        ),
        _card(
            302,
            95,
            245,
            265,
            "Stage 3: Lakehouse & Memory",
            [
                "• DuckLake 1.5.5 + DuckDB SQL",
                "• Garage S3 + Lakekeeper Iceberg",
                "• CocoIndex 1.4 (89/89 R1-R6)",
                "• LanceDB Dense + BM25 RRF",
                "• Cognee + Graphiti + FalkorDB",
                "• 53 MotherDuck Dives / 27 Flights",
            ],
            accent="#38bdf8",
        ),
        _card(
            572,
            95,
            245,
            265,
            "Stage 4: Agents & Notebooks",
            [
                "• 25 Google ADK 2.16 Agents (+",
                "  Antigravity ACP & Pipecat TTS)",
                "• 84 Jupyter .ipynb (:8889) +",
                "  9 Colab AI Ultra GPU labs",
                "• 107 Dual-Mode Marimo .py",
                "• 7-Stage QR/PDF Certificates",
            ],
            accent="#f59e0b",
        ),
        _card(
            842,
            95,
            246,
            265,
            "Stage 5: Reactive Web & MMO",
            [
                "• TanStack Start 1.0 (14 libs)",
                "• Self-Hosted Convex real-time",
                "• Hono 4.13 + oRPC + BetterAuth",
                "• CopilotKit v2 + AG-UI + A2UI",
                "• Tuatha 2.5D/3D SpacetimeDB MMO",
                "• Soulbound Equivalency Proofs",
            ],
            accent="#a78bfa",
        ),
        '  <line x1="277" y1="225" x2="298" y2="225" stroke="#2dd4bf" stroke-width="2" marker-end="url(#arrowTeal)"/>',
        '  <line x1="547" y1="225" x2="568" y2="225" stroke="#2dd4bf" stroke-width="2" marker-end="url(#arrowTeal)"/>',
        '  <line x1="817" y1="225" x2="838" y2="225" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrowGold)"/>',
        "</svg>\n",
    ]
    return "\n".join(out)


def build_airgap_split_svg() -> str:
    w, h = 1120, 410
    out = [
        _svg_header(w, h, "Cianchosaint & Ciandlithe Dual-Zone OSINT Ceiling & Air-Gap Architecture"),
        f'  <text x="32" y="50" fill="#f8fafc" font-family="{FONT}" font-size="19" font-weight="800">Cianchosaint &amp; Ciandlithe — Fail-Closed OSINT Ceiling &amp; Zone-B Air-Gap Split</text>',
        f'  <text x="32" y="70" fill="#94a3b8" font-family="{FONT}" font-size="12.5">Zero Cross-Sruth Imports · Allowlist-Bounded Public OSINT · Zero-Egress Local Gemma 4 (:8888) for Agency &amp; Claimant Vaults</text>',
        _card(
            32,
            95,
            515,
            280,
            "Zone-A: Allowlisted Public OSINT (Tier-1 Gemini 4 -> DuckLake)",
            [
                "• Enforced by osint_allowlist.yaml (CI gate: mise run lint:license)",
                "• Cianchosaint Public Surfaces:",
                "  - Official ONS/OSNI/LGBCE OGL v3.0 May 2027 Electoral Boundaries",
                "  - 12-Party 4-Channel Verbatim Evidence + Shannon Entropy Balance",
                "  - NAO, C&AG, ISC, Policing Board, TII & TrafficWatch NI statistics",
                "• Ciandlithe Public Surfaces (BLIG v1 — 7 Cohorts x 8 Jurisdictions):",
                "  - Irish Statute Book, legislation.gov.uk, Courts.ie, NICTS, BAILII,",
                "    WRC, Employment Tribunals, PIAB & Legal Aid eligibility matrices",
                "• Output Flags: osint_ceiling_enforced=True, auto_submitted=False",
            ],
            accent="#14b8a6",
        ),
        _card(
            573,
            95,
            515,
            280,
            "Zone-B: Air-Gapped Intranet & Case Vaults (100% Local Gemma 4 :8888)",
            [
                "• Hard ZeroEgressViolationError blocks ALL external cloud/OTEL calls",
                "• Cianchosaint Agency Intranet (INTRANET_AIRGAP_MODE=1):",
                "  - Garda/PSNI H3 Epicentre Cascade & 5-Question Mast/ADP-TCN Wizard",
                "  - Zero-code 5-column CSV CNI NIS2 Atlas & 5G SMS-Blaster Forensics",
                "  - Holiday Shamir GF(2^521-1) + X25519+ML-KEM-768 Bastion & Bailo v2",
                "• Ciandlithe Litigant Vault (stedding/dlithe_vault/ on Apple SEP):",
                "  - Private medical/employment bundles, DocuSeal/Stirling-PDF forms,",
                "    chronology extraction & FACTS citation verification for human review",
                "• Encrypted Offload Only: rclone XSalsa20+Poly1305 -> archive-crypt:",
            ],
            accent="#f59e0b",
        ),
        "</svg>\n",
    ]
    return "\n".join(out)


def build_ncce_grid_svg() -> str:
    w, h = 980, 340
    out = [
        _svg_header(w, h, "UK NCCE Year 8 Python Learning Graph with 12-Principle Pedagogy Overlay"),
        f'  <text x="32" y="50" fill="#f8fafc" font-family="{FONT}" font-size="18" font-weight="800">UK NCCE Year 8 Python Learning Graph — Dynamic Pedagogy &amp; 8-Nation Equivalency Overlay</text>',
        f'  <text x="32" y="70" fill="#94a3b8" font-family="{FONT}" font-size="12">Docling Grid Segmenter -&gt; Pydantic v2 LearningGraphExtractor -&gt; Cognee Cache -&gt; Sankey Cross-Jurisdiction Crosswalk</text>',
    ]
    nodes = [
        (36, 100, "Col 1: Sequence & I/O", "input() / print() trace", "PRIMM · Live Coding", "#14b8a6"),
        (268, 100, "Col 2: Variables & Types", "int / str state mutation", "Semantic Waves", "#38bdf8"),
        (500, 100, "Col 3: Selection (if/elif)", "Boolean guard expressions", "Parsons Problems", "#f59e0b"),
        (732, 100, "Col 4: Iteration (while/for)", "Counter vs condition loops", "Pair Programming", "#a78bfa"),
        (152, 218, "Equivalency: IE JC Coding", "LO 2.4 / 2.7 (94% match)", "Gaeilge / EN Bilingual", "#2dd4bf"),
        (420, 218, "Equivalency: SC SQA Nat 5", "SDD Design & Impl (91%)", "Sub-program decomposition", "#38bdf8"),
        (688, 218, "Equivalency: NI CCEA / WJEC", "KS3 Digital Tech (93%)", "Trace table verification", "#f59e0b"),
    ]
    for nx, ny, title, l1, l2, col in nodes:
        out.append(_card(nx, ny, 214, 94, title, [l1, f"Pedagogy: {l2}"], accent=col))
    out.extend(
        [
            '  <line x1="250" y1="147" x2="265" y2="147" stroke="#2dd4bf" stroke-width="2" marker-end="url(#arrowTeal)"/>',
            '  <line x1="482" y1="147" x2="497" y2="147" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrowGold)"/>',
            '  <line x1="714" y1="147" x2="729" y2="147" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrowGold)"/>',
            "</svg>\n",
        ]
    )
    return "\n".join(out)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    targets = {
        "monorepo-5-domain-4-axis-matrix.svg": build_5_domain_matrix(),
        "bonneagar-4layer-auth-and-locket-v04.svg": build_bonneagar_security_svg(),
        "meaisinfhoghlaim-4path-vlm-ocr-ensemble.svg": build_meaisinfhoghlaim_svg(),
        "cianfhoghlaim-biep-8nation-pipeline.svg": build_biep_pipeline_svg(),
        "cianchosaint-ciandlithe-airgap-split.svg": build_airgap_split_svg(),
        "ncce-y8-python-pedagogy-grid.svg": build_ncce_grid_svg(),
    }
    for fname, svg in targets.items():
        path = OUT_DIR / fname
        path.write_text(svg, encoding="utf-8")
        print(f"Wrote {path.relative_to(REPO_ROOT)} ({len(svg):,} bytes)")


if __name__ == "__main__":
    main()
