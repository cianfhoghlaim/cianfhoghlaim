/**
 * Hono HTTP 402 Payment Required (`x402`) challenge middleware.
 *
 * Implements the Coinbase x402 v1 challenge/receipt flow with an explicit
 * `devBypass` switch for local development and automated testing.
 */

import type { Context, MiddlewareHandler } from "hono";

export interface X402PaymentRequirement {
  scheme: "exact";
  network: string;
  maxAmountRequired: string;
  resource: string;
  description: string;
  mimeType: string;
  payTo: string;
  maxTimeoutSeconds: number;
  asset: string;
}

export interface X402ChallengeResponse {
  x402Version: 1;
  error: string;
  accepts: X402PaymentRequirement[];
}

export interface X402PaymentPayload {
  x402Version?: number;
  scheme?: string;
  network?: string;
  payer?: string;
  amount?: string;
  signature?: string;
  txHash?: string;
  raw: string;
}

export interface X402PaywallOptions {
  /** Recipient address on the configured network. */
  payTo: string;
  /** Human-readable USDC or token amount string (e.g. `"0.01"`). */
  amount: string;
  /** Network identifier (e.g. `"base-sepolia"`, `"base"`). */
  network?: string;
  /** Asset ticker or contract address (defaults to `"USDC"`). */
  asset?: string;
  /** Description shown in the HTTP 402 challenge payload. */
  description?: string;
  /** Response MIME type (defaults to `"application/json"`). */
  mimeType?: string;
  /** Payment validity window in seconds (defaults to `300`). */
  maxTimeoutSeconds?: number;
  /**
   * When `true`, allows requests carrying `X-X402-DEV-BYPASS: 1` (or when no
   * payment header is required in local dev mode) to bypass the 402 gate.
   */
  devBypass?: boolean;
  /** Optional custom payment verification hook. */
  verifyPayment?: (
    payment: X402PaymentPayload,
    c: Context,
  ) => boolean | Promise<boolean>;
}

/**
 * Decode an `X-PAYMENT` / `PAYMENT-SIGNATURE` header (JSON or base64-encoded JSON).
 */
export function parseX402PaymentHeader(raw: string): X402PaymentPayload | null {
  const trimmed = raw.trim();
  if (!trimmed) return null;

  const tryJson = (text: string): Record<string, unknown> | null => {
    try {
      const parsed = JSON.parse(text);
      return parsed && typeof parsed === "object"
        ? (parsed as Record<string, unknown>)
        : null;
    } catch {
      return null;
    }
  };

  let obj = tryJson(trimmed);
  if (!obj) {
    try {
      const decoded = atob(trimmed);
      obj = tryJson(decoded);
    } catch {
      obj = null;
    }
  }

  if (!obj) {
    return { raw: trimmed, signature: trimmed };
  }

  return {
    x402Version:
      typeof obj.x402Version === "number" ? obj.x402Version : undefined,
    scheme: typeof obj.scheme === "string" ? obj.scheme : undefined,
    network: typeof obj.network === "string" ? obj.network : undefined,
    payer: typeof obj.payer === "string" ? obj.payer : undefined,
    amount: typeof obj.amount === "string" ? obj.amount : undefined,
    signature: typeof obj.signature === "string" ? obj.signature : undefined,
    txHash: typeof obj.txHash === "string" ? obj.txHash : undefined,
    raw: trimmed,
  };
}

/**
 * Build a canonical x402 v1 HTTP 402 challenge object.
 */
export function buildX402Challenge(
  resource: string,
  options: X402PaywallOptions,
  error = "Payment Required",
): X402ChallengeResponse {
  return {
    x402Version: 1,
    error,
    accepts: [
      {
        scheme: "exact",
        network: options.network ?? "base-sepolia",
        maxAmountRequired: options.amount,
        resource,
        description:
          options.description ?? "x402 micropayment required for this resource",
        mimeType: options.mimeType ?? "application/json",
        payTo: options.payTo,
        maxTimeoutSeconds: options.maxTimeoutSeconds ?? 300,
        asset: options.asset ?? "USDC",
      },
    ],
  };
}

/**
 * Hono middleware enforcing an HTTP 402 (`x402`) payment challenge.
 */
export function x402Paywall(options: X402PaywallOptions): MiddlewareHandler {
  const network = options.network ?? "base-sepolia";
  const asset = options.asset ?? "USDC";

  return async (c, next) => {
    const bypassHeader = c.req.header("x-x402-dev-bypass");
    if (
      options.devBypass &&
      (bypassHeader === "1" || bypassHeader === "true")
    ) {
      c.header("X-X402-Mode", "dev-bypass");
      await next();
      return;
    }

    const rawPayment =
      c.req.header("x-payment") ?? c.req.header("payment-signature");

    if (!rawPayment) {
      const challenge = buildX402Challenge(c.req.path, options);
      c.header(
        "WWW-Authenticate",
        `x402 network="${network}", asset="${asset}", amount="${options.amount}", payTo="${options.payTo}"`,
      );
      c.header("X-X402-Version", "1");
      return c.json(challenge, 402);
    }

    const parsed = parseX402PaymentHeader(rawPayment);
    if (!parsed) {
      const challenge = buildX402Challenge(
        c.req.path,
        options,
        "Malformed X-PAYMENT header",
      );
      return c.json(challenge, 402);
    }

    const isValid = options.verifyPayment
      ? await options.verifyPayment(parsed, c)
      : Boolean(parsed.signature || parsed.txHash);

    if (!isValid) {
      const challenge = buildX402Challenge(
        c.req.path,
        options,
        "Payment verification failed",
      );
      return c.json(challenge, 402);
    }

    c.header("X-PAYMENT-RESPONSE", JSON.stringify({ verified: true, network }));
    await next();
  };
}
