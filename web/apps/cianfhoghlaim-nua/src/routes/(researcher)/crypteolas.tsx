// routes/(researcher)/crypteolas.tsx — Crypteolas Workbench:
// DeFi Protocol Intelligence, Soulbound Credential Verifier (`AchievementToken` /
// `CredAnchor` / `RevocationList`), ERC-4361 SIWE Parser, and x402 HTTP 402 Playground.

import { DataTable, StatusCard } from "@cianfhoghlaim/a2ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import * as React from "react";

import { LineageStrip } from "../../components/lineage";
import { useWorkbenchState } from "../../copilot/CopilotKitProvider";
import { getApiBaseUrl } from "../../copilot/agui-bridge";

export const Route = createFileRoute("/crypteolas" as never)({
  component: CrypteolasHubPage,
});

interface CrypteolasOverview {
  vertical: string;
  tier: number;
  licence: string;
  contracts: Array<{
    contract: string;
    symbol: string;
    transferable: boolean;
    purpose: string;
  }>;
  protocols: Array<{
    id: string;
    name: string;
    locator: string;
    role: string;
  }>;
  x402: {
    network: string;
    asset: string;
    amount: string;
    payTo: string;
    devBypassEnabled: boolean;
  };
}

interface CredentialVerifyResponse {
  valid: boolean;
  algorithm: string;
  computed_evidence_hash: string;
  evidence_hash_matches: boolean;
  is_revoked: boolean;
  soulbound_enforced: boolean;
  reasons: string[];
}

interface X402PlaygroundResponse {
  status: number;
  wwwAuthenticate: string | null;
  body: unknown;
}

const DEFAULT_EVIDENCE = JSON.stringify(
  { quest: "lc-maths-hl-2026-q01", grade: "H1", subject: "mathematics" },
  null,
  2,
);

const DEFAULT_SIWE = [
  "crypteolas.cianfhoghlaim.ie wants you to sign in with your Ethereum account:",
  "0xAbAbAbAbAbAbAbAbAbAbAbAbAbAbAbAbAbAbAbAb",
  "",
  "Sign in to verify your Soulbound educational credentials.",
  "",
  "URI: https://crypteolas.cianfhoghlaim.ie/crypteolas",
  "Version: 1",
  "Chain ID: 84532",
  "Nonce: cianfhoghlaim2026",
  "Issued At: 2026-12-14T14:00:00Z",
].join("\n");

async function fetchOverview(): Promise<CrypteolasOverview> {
  const res = await fetch(`${getApiBaseUrl()}/api/crypteolas/overview`, {
    credentials: "include",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as CrypteolasOverview;
}

export function CrypteolasHubPage(): React.ReactElement {
  const { updateState, setDockOpen } = useWorkbenchState();
  const [studentAddress, setStudentAddress] = React.useState(
    "0xAbAbAbAbAbAbAbAbAbAbAbAbAbAbAbAbAbAbAbAb",
  );
  const [evidenceText, setEvidenceText] = React.useState(DEFAULT_EVIDENCE);
  const [expectedHash, setExpectedHash] = React.useState("");
  const [siweText, setSiweText] = React.useState(DEFAULT_SIWE);
  const [x402Mode, setX402Mode] = React.useState<
    "challenge" | "dev-bypass" | "mock-payment"
  >("challenge");

  const overviewQuery = useQuery({
    queryKey: ["sruth", "crypteolas", "overview"],
    queryFn: fetchOverview,
  });

  const verifyMutation = useMutation({
    mutationFn: async (): Promise<CredentialVerifyResponse> => {
      let parsedEvidence: unknown = evidenceText;
      try {
        parsedEvidence = JSON.parse(evidenceText);
      } catch {
        parsedEvidence = evidenceText;
      }
      const res = await fetch(
        `${getApiBaseUrl()}/api/crypteolas/credentials/verify`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            student_address: studentAddress,
            badge_id: "badge-lc-maths-001",
            subject: "mathematics",
            evidence: parsedEvidence,
            evidence_hash: expectedHash.trim() || undefined,
          }),
        },
      );
      return (await res.json()) as CredentialVerifyResponse;
    },
  });

  const siweMutation = useMutation({
    mutationFn: async () => {
      const res = await fetch(`${getApiBaseUrl()}/api/crypteolas/siwe/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: siweText }),
      });
      return {
        status: res.status,
        body: await res.json(),
      };
    },
  });

  const x402Mutation = useMutation({
    mutationFn: async (): Promise<X402PlaygroundResponse> => {
      const headers: Record<string, string> = {};
      if (x402Mode === "dev-bypass") {
        headers["X-X402-DEV-BYPASS"] = "1";
      } else if (x402Mode === "mock-payment") {
        headers["X-PAYMENT"] = JSON.stringify({
          x402Version: 1,
          scheme: "exact",
          network: overviewQuery.data?.x402.network ?? "base-sepolia",
          payer: studentAddress,
          amount: overviewQuery.data?.x402.amount ?? "0.01",
          signature: "0xdemo_x402_signature",
        });
      }
      const res = await fetch(`${getApiBaseUrl()}/api/crypteolas/x402/demo`, {
        headers,
      });
      return {
        status: res.status,
        wwwAuthenticate: res.headers.get("WWW-Authenticate"),
        body: await res.json(),
      };
    },
  });

  const protocols = overviewQuery.data?.protocols ?? [];
  const contracts = overviewQuery.data?.contracts ?? [];

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full bg-indigo-100 px-3 py-0.5 text-[11px] font-semibold text-indigo-800 ring-1 ring-indigo-300">
            <span>⛓️ SRUTH/CRYPTEOLAS</span>
            <span>·</span>
            <span>Soulbound Credentials · x402 · ERC-4361 SIWE</span>
          </div>
          <h2 className="mt-2 text-2xl font-bold text-slate-900">
            Crypteolas — DeFi Protocol Intel, Soulbound Verifier &amp; x402
            Playground
          </h2>
          <p className="mt-1.5 max-w-3xl text-sm text-slate-600">
            Bounded Tier-3 vertical backed by{" "}
            <code>packages/web3-credentials</code> and{" "}
            <code>@cianfhoghlaim/x402</code>. Verify non-transferable{" "}
            <code>AchievementToken</code> credentials, parse ERC-4361 SIWE
            messages, and test live HTTP 402 payment challenges.
          </p>
        </div>

        <div className="flex flex-wrap gap-2 text-xs">
          <button
            type="button"
            onClick={() => {
              updateState({
                activeAgent: "crypteolas_analyst",
              });
              setDockOpen(true);
            }}
            className="rounded-md bg-indigo-700 px-3 py-1.5 font-semibold text-white hover:bg-indigo-800"
          >
            Ask Crypteolas Agent
          </button>
          <Link
            to="/cianchosaint"
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 font-medium text-slate-700 hover:bg-slate-50"
          >
            Cianchosaint Vault →
          </Link>
        </div>
      </header>

      <LineageStrip routeId="crypteolas" />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatusCard
          componentId="crypteolas-soulbound-contracts"
          title={`${contracts.length || 3} Soulbound Contracts`}
          message="AchievementToken (ACHV), CredAnchor (daily Merkle root), and RevocationList — strictly non-transferable."
          status="success"
        />
        <StatusCard
          componentId="crypteolas-x402-gateway"
          title={`x402 Paywall (${overviewQuery.data?.x402.network ?? "base-sepolia"})`}
          message={`HTTP 402 challenge active (${overviewQuery.data?.x402.amount ?? "0.01"} ${overviewQuery.data?.x402.asset ?? "USDC"}) with local devBypass support.`}
          status="info"
        />
        <StatusCard
          componentId="crypteolas-protocol-intel"
          title={`${protocols.length || 5} Tracked Web3 Repos`}
          message="Codeolas catalog + CocoIndex 1.4 LanceDB vector & FTS protocol intelligence index."
          status="success"
        />
      </div>

      {/* Soulbound Credential Verifier */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-sm font-bold text-slate-900">
          Soulbound Credential Verifier (Off-Chain)
        </h3>
        <p className="mt-1 text-xs text-slate-600">
          Compute deterministic <code>evidence_hash</code> and validate
          soulbound non-transferability and revocation status.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            verifyMutation.mutate();
          }}
          className="mt-3 space-y-3"
        >
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <input
              type="text"
              value={studentAddress}
              onChange={(e) => setStudentAddress(e.target.value)}
              placeholder="Student EVM address (0x...)"
              className="rounded-md border border-slate-300 px-2.5 py-1.5 font-mono text-xs"
            />
            <input
              type="text"
              value={expectedHash}
              onChange={(e) => setExpectedHash(e.target.value)}
              placeholder="Optional expected evidence_hash (0x...)"
              className="rounded-md border border-slate-300 px-2.5 py-1.5 font-mono text-xs"
            />
          </div>
          <textarea
            rows={4}
            value={evidenceText}
            onChange={(e) => setEvidenceText(e.target.value)}
            className="w-full rounded-md border border-slate-300 p-2.5 font-mono text-xs"
          />
          <button
            type="submit"
            disabled={verifyMutation.isPending}
            className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700 disabled:opacity-50"
          >
            {verifyMutation.isPending
              ? "Verifying…"
              : "Hash & Verify Soulbound Credential"}
          </button>
        </form>
        {verifyMutation.data ? (
          <pre className="mt-3 max-h-60 overflow-auto rounded-lg bg-slate-900 p-3 font-mono text-[11px] text-slate-100">
            {JSON.stringify(verifyMutation.data, null, 2)}
          </pre>
        ) : null}
      </div>

      {/* x402 HTTP 402 Playground */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-sm font-bold text-slate-900">
          x402 HTTP 402 Payment-Challenge Playground
        </h3>
        <p className="mt-1 text-xs text-slate-600">
          Probe <code>GET /api/crypteolas/x402/demo</code> without payment
          headers (expects <code>402 Payment Required</code>), with{" "}
          <code>X-X402-DEV-BYPASS: 1</code>, or with a mock{" "}
          <code>X-PAYMENT</code> receipt.
        </p>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          {(["challenge", "dev-bypass", "mock-payment"] as const).map(
            (mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => setX402Mode(mode)}
                className={
                  "rounded-md px-3 py-1 text-xs font-semibold " +
                  (x402Mode === mode
                    ? "bg-indigo-700 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200")
                }
              >
                {mode}
              </button>
            ),
          )}
          <button
            type="button"
            onClick={() => x402Mutation.mutate()}
            disabled={x402Mutation.isPending}
            className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700 disabled:opacity-50"
          >
            {x402Mutation.isPending ? "Sending…" : "Send x402 Request"}
          </button>
        </div>
        {x402Mutation.data ? (
          <pre className="mt-3 max-h-60 overflow-auto rounded-lg bg-slate-900 p-3 font-mono text-[11px] text-slate-100">
            {JSON.stringify(x402Mutation.data, null, 2)}
          </pre>
        ) : null}
      </div>

      {/* ERC-4361 SIWE Parser */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-sm font-bold text-slate-900">
          ERC-4361 Sign-In With Ethereum (SIWE) Validator
        </h3>
        <textarea
          rows={7}
          value={siweText}
          onChange={(e) => setSiweText(e.target.value)}
          className="mt-2 w-full rounded-md border border-slate-300 p-2.5 font-mono text-xs"
        />
        <button
          type="button"
          onClick={() => siweMutation.mutate()}
          disabled={siweMutation.isPending}
          className="mt-2 rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700 disabled:opacity-50"
        >
          {siweMutation.isPending ? "Parsing…" : "Parse & Validate SIWE"}
        </button>
        {siweMutation.data ? (
          <pre className="mt-3 max-h-60 overflow-auto rounded-lg bg-slate-900 p-3 font-mono text-[11px] text-slate-100">
            {JSON.stringify(siweMutation.data, null, 2)}
          </pre>
        ) : null}
      </div>

      <DataTable
        componentId="crypteolas-protocol-table"
        title="Tracked Web3 Stack (packages/codeolas/catalog/crypteolas.yaml)"
        columns={[
          { key: "name", label: "Protocol / Library" },
          { key: "locator", label: "Repository" },
          { key: "role", label: "Role in Crypteolas" },
        ]}
        rows={
          protocols.length > 0
            ? protocols
            : [
                {
                  name: "Foundry",
                  locator: "foundry-rs/foundry",
                  role: "Solidity test & verification toolchain",
                },
                {
                  name: "Coinbase x402",
                  locator: "coinbase/x402",
                  role: "HTTP 402 Payment Required micropayment protocol",
                },
              ]
        }
      />
    </section>
  );
}

export default CrypteolasHubPage;
