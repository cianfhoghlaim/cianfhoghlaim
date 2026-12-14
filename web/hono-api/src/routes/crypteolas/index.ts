/**
 * Crypteolas API Router (`/api/crypteolas/*`).
 *
 * Exposes:
 *   - `GET  /overview`            — Protocol catalog, Soulbound contracts & x402 config
 *   - `POST /credentials/hash`    — Deterministic canonical evidence_hash (sha256)
 *   - `POST /credentials/verify`  — Off-chain Soulbound credential verifier
 *   - `POST /siwe/verify`         — ERC-4361 SIWE message parser & validator
 *   - `GET  /x402/demo`           — Live HTTP 402 (`x402Paywall`) interactive endpoint
 */

import { createHash } from "node:crypto";
import { Hono } from "hono";
import {
  buildX402Challenge,
  verifySiweMessage,
  x402Paywall,
} from "../../../../packages/x402/src/index.ts";

const X402_PAY_TO =
  process.env.CRYPTEOLAS_X402_PAY_TO ??
  "0x000000000000000000000000000000000000dEaD";
const X402_NETWORK = process.env.CRYPTEOLAS_X402_NETWORK ?? "base-sepolia";
const X402_AMOUNT = process.env.CRYPTEOLAS_X402_AMOUNT ?? "0.01";

const TRACKED_PROTOCOLS = [
  {
    id: "github.foundry-rs.foundry",
    name: "Foundry",
    locator: "foundry-rs/foundry",
    role: "Solidity test & verification toolchain",
  },
  {
    id: "github.coinbase.x402",
    name: "Coinbase x402",
    locator: "coinbase/x402",
    role: "HTTP 402 Payment Required micropayment protocol",
  },
  {
    id: "github.wevm.viem",
    name: "viem",
    locator: "wevm/viem",
    role: "TypeScript EVM client & ABI encoder",
  },
  {
    id: "github.wevm.wagmi",
    name: "wagmi",
    locator: "wevm/wagmi",
    role: "React hooks for wallet & SIWE sessions",
  },
  {
    id: "github.openzeppelin.openzeppelin-contracts",
    name: "OpenZeppelin Contracts",
    locator: "OpenZeppelin/openzeppelin-contracts",
    role: "Merkle proof & Solidity security primitives",
  },
];

const SOULBOUND_CONTRACTS = [
  {
    contract: "AchievementToken",
    symbol: "ACHV",
    transferable: false,
    purpose: "Soulbound educational achievement record (10 ACHV / badge)",
  },
  {
    contract: "CredAnchor",
    symbol: "ANCHOR",
    transferable: false,
    purpose: "Daily Base L2 Merkle root anchor for SkillTreeBadge batches",
  },
  {
    contract: "RevocationList",
    symbol: "REVOKE",
    transferable: false,
    purpose: "Append-only on-chain revocation list for academic integrity",
  },
];

function canonicalJson(value: unknown): string {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => canonicalJson(item)).join(",")}]`;
  }
  const entries = Object.entries(value as Record<string, unknown>).sort(
    ([a], [b]) => a.localeCompare(b),
  );
  return `{${entries
    .map(([k, v]) => `${JSON.stringify(k)}:${canonicalJson(v)}`)
    .join(",")}}`;
}

function sha256EvidenceHash(payload: unknown): string {
  const canonical =
    typeof payload === "string" ? payload : canonicalJson(payload);
  return `0x${createHash("sha256").update(canonical, "utf8").digest("hex")}`;
}

export const crypteolasRouter = new Hono()
  .get("/overview", (c) => {
    return c.json({
      vertical: "sruth/crypteolas",
      tier: 3,
      licence: "BUSL-1.1",
      contracts: SOULBOUND_CONTRACTS,
      protocols: TRACKED_PROTOCOLS,
      x402: {
        network: X402_NETWORK,
        asset: "USDC",
        amount: X402_AMOUNT,
        payTo: X402_PAY_TO,
        devBypassEnabled: true,
        sampleChallenge: buildX402Challenge("/api/crypteolas/x402/demo", {
          payTo: X402_PAY_TO,
          amount: X402_AMOUNT,
          network: X402_NETWORK,
        }),
      },
      timestamp: new Date().toISOString(),
    });
  })

  .post("/credentials/hash", async (c) => {
    const body = (await c.req.json().catch(() => ({}))) as {
      evidence?: unknown;
    };
    if (body.evidence === undefined) {
      return c.json({ error: "evidence payload is required" }, 400);
    }
    return c.json({
      algorithm: "sha256",
      evidence_hash: sha256EvidenceHash(body.evidence),
    });
  })

  .post("/credentials/verify", async (c) => {
    const body = (await c.req.json().catch(() => ({}))) as {
      student_address?: string;
      badge_id?: string;
      subject?: string;
      evidence?: unknown;
      evidence_hash?: string;
      revoked_hashes?: string[];
      transferable?: boolean;
    };

    if (body.evidence === undefined) {
      return c.json({ error: "evidence payload is required" }, 400);
    }

    const computed = sha256EvidenceHash(body.evidence);
    const expected = body.evidence_hash?.trim() || computed;
    const hashMatches = computed.toLowerCase() === expected.toLowerCase();
    const revokedSet = new Set(
      (body.revoked_hashes ?? []).map((h) => h.toLowerCase()),
    );
    const isRevoked = revokedSet.has(expected.toLowerCase());
    const soulboundEnforced = body.transferable !== true;

    const reasons: string[] = [];
    if (!hashMatches) {
      reasons.push(`evidence_hash mismatch: expected ${expected}, got ${computed}`);
    }
    if (isRevoked) {
      reasons.push("evidence_hash is present in RevocationList");
    }
    if (!soulboundEnforced) {
      reasons.push("credential violates soulbound non-transferability invariant");
    }

    return c.json({
      valid: hashMatches && !isRevoked && soulboundEnforced,
      student_address: body.student_address ?? null,
      badge_id: body.badge_id ?? null,
      subject: body.subject ?? null,
      algorithm: "sha256",
      computed_evidence_hash: computed,
      evidence_hash_matches: hashMatches,
      is_revoked: isRevoked,
      soulbound_enforced: soulboundEnforced,
      reasons,
    });
  })

  .post("/siwe/verify", async (c) => {
    const body = (await c.req.json().catch(() => ({}))) as {
      message?: string;
      expectedDomain?: string;
      expectedNonce?: string;
      expectedChainId?: number;
    };

    if (!body.message || !body.message.trim()) {
      return c.json({ error: "SIWE message string is required" }, 400);
    }

    const result = await verifySiweMessage(body.message, {
      expectedDomain: body.expectedDomain,
      expectedNonce: body.expectedNonce,
      expectedChainId: body.expectedChainId,
    });
    return c.json(result, result.valid ? 200 : 422);
  })

  .get(
    "/x402/demo",
    x402Paywall({
      payTo: X402_PAY_TO,
      amount: X402_AMOUNT,
      network: X402_NETWORK,
      description: "Crypteolas DeFi protocol intelligence premium snapshot",
      devBypass: true,
    }),
    (c) => {
      return c.json({
        ok: true,
        resource: "/api/crypteolas/x402/demo",
        mode: c.req.header("x-x402-dev-bypass") ? "dev-bypass" : "paid",
        snapshot: {
          network: X402_NETWORK,
          soulboundContracts: SOULBOUND_CONTRACTS.length,
          trackedProtocols: TRACKED_PROTOCOLS.length,
        },
        timestamp: new Date().toISOString(),
      });
    },
  );

export default crypteolasRouter;
