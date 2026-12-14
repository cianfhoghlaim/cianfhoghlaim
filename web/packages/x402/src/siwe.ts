/**
 * ERC-4361 Sign-In With Ethereum (SIWE) message formatter, parser, and verifier.
 */

export interface SiweMessage {
  domain: string;
  address: string;
  statement?: string;
  uri: string;
  version: string;
  chainId: number;
  nonce: string;
  issuedAt: string;
  expirationTime?: string;
  notBefore?: string;
  requestId?: string;
  resources?: string[];
}

export interface SiweVerifyOptions {
  expectedDomain?: string;
  expectedNonce?: string;
  expectedChainId?: number;
  now?: Date;
  signature?: string;
  verifySignature?: (
    message: string,
    signature: string,
    address: string,
  ) => boolean | Promise<boolean>;
}

export interface SiweVerifyResult {
  valid: boolean;
  message?: SiweMessage;
  errors: string[];
}

const ETH_ADDRESS_RE = /^0x[a-fA-F0-9]{40}$/;
const HEADER_SUFFIX = " wants you to sign in with your Ethereum account:";

/**
 * Format a structured `SiweMessage` into a canonical ERC-4361 plaintext string.
 */
export function formatSiweMessage(msg: SiweMessage): string {
  const lines: string[] = [
    `${msg.domain}${HEADER_SUFFIX}`,
    msg.address,
    "",
  ];

  if (msg.statement) {
    lines.push(msg.statement, "");
  }

  lines.push(
    `URI: ${msg.uri}`,
    `Version: ${msg.version}`,
    `Chain ID: ${msg.chainId}`,
    `Nonce: ${msg.nonce}`,
    `Issued At: ${msg.issuedAt}`,
  );

  if (msg.expirationTime) {
    lines.push(`Expiration Time: ${msg.expirationTime}`);
  }
  if (msg.notBefore) {
    lines.push(`Not Before: ${msg.notBefore}`);
  }
  if (msg.requestId) {
    lines.push(`Request ID: ${msg.requestId}`);
  }
  if (msg.resources && msg.resources.length > 0) {
    lines.push("Resources:");
    for (const resource of msg.resources) {
      lines.push(`- ${resource}`);
    }
  }

  return lines.join("\n");
}

/**
 * Parse an ERC-4361 Sign-In With Ethereum plaintext message.
 * Throws an `Error` if required structural fields are missing or malformed.
 */
export function parseSiweMessage(raw: string): SiweMessage {
  const normalized = raw.replace(/\r\n/g, "\n").trim();
  const lines = normalized.split("\n");
  if (lines.length < 7) {
    throw new Error("SIWE message is too short to satisfy ERC-4361");
  }

  const headerLine = lines[0] ?? "";
  if (!headerLine.endsWith(HEADER_SUFFIX)) {
    throw new Error(
      `Invalid SIWE header line: must end with "${HEADER_SUFFIX}"`,
    );
  }
  const domain = headerLine.slice(0, -HEADER_SUFFIX.length).trim();
  if (!domain) {
    throw new Error("SIWE domain is required");
  }

  const address = (lines[1] ?? "").trim();
  if (!ETH_ADDRESS_RE.test(address)) {
    throw new Error(`Invalid Ethereum address in SIWE message: ${address}`);
  }

  let cursor = 2;
  if (lines[cursor] === "") {
    cursor += 1;
  }

  let statement: string | undefined;
  if (cursor < lines.length && !lines[cursor].startsWith("URI: ")) {
    const stmtLines: string[] = [];
    while (cursor < lines.length && lines[cursor] !== "" && !lines[cursor].startsWith("URI: ")) {
      stmtLines.push(lines[cursor]);
      cursor += 1;
    }
    if (stmtLines.length > 0) {
      statement = stmtLines.join("\n");
    }
    while (cursor < lines.length && lines[cursor] === "") {
      cursor += 1;
    }
  }

  const fields: Record<string, string> = {};
  const resources: string[] = [];
  let inResources = false;

  for (; cursor < lines.length; cursor += 1) {
    const line = lines[cursor];
    if (inResources) {
      if (line.startsWith("- ")) {
        resources.push(line.slice(2).trim());
      } else if (line.trim() !== "") {
        throw new Error(`Unexpected line in SIWE Resources section: ${line}`);
      }
      continue;
    }

    if (line === "Resources:") {
      inResources = true;
      continue;
    }

    const sepIdx = line.indexOf(": ");
    if (sepIdx <= 0) {
      throw new Error(`Malformed SIWE field line: ${line}`);
    }
    const key = line.slice(0, sepIdx).trim();
    const value = line.slice(sepIdx + 2).trim();
    fields[key] = value;
  }

  const uri = fields.URI;
  const version = fields.Version;
  const chainIdRaw = fields["Chain ID"];
  const nonce = fields.Nonce;
  const issuedAt = fields["Issued At"];

  if (!uri) throw new Error("SIWE URI field is required");
  if (version !== "1") throw new Error(`Unsupported SIWE Version: ${version ?? "(missing)"}`);
  if (!chainIdRaw || !/^\d+$/.test(chainIdRaw)) {
    throw new Error(`Invalid SIWE Chain ID: ${chainIdRaw ?? "(missing)"}`);
  }
  if (!nonce || nonce.length < 8) {
    throw new Error("SIWE Nonce must be at least 8 alphanumeric characters");
  }
  if (!issuedAt || Number.isNaN(Date.parse(issuedAt))) {
    throw new Error(`Invalid SIWE Issued At timestamp: ${issuedAt ?? "(missing)"}`);
  }

  const parsed: SiweMessage = {
    domain,
    address,
    uri,
    version,
    chainId: Number.parseInt(chainIdRaw, 10),
    nonce,
    issuedAt,
  };

  if (statement) parsed.statement = statement;
  if (fields["Expiration Time"]) parsed.expirationTime = fields["Expiration Time"];
  if (fields["Not Before"]) parsed.notBefore = fields["Not Before"];
  if (fields["Request ID"]) parsed.requestId = fields["Request ID"];
  if (resources.length > 0) parsed.resources = resources;

  return parsed;
}

/**
 * Parse and validate an ERC-4361 SIWE message against domain, nonce, chainId,
 * time bounds, and an optional cryptographic signature verifier.
 */
export async function verifySiweMessage(
  rawMessage: string,
  options: SiweVerifyOptions = {},
): Promise<SiweVerifyResult> {
  const errors: string[] = [];
  let parsed: SiweMessage;
  try {
    parsed = parseSiweMessage(rawMessage);
  } catch (err) {
    return {
      valid: false,
      errors: [err instanceof Error ? err.message : String(err)],
    };
  }

  const nowMs = (options.now ?? new Date()).getTime();

  if (options.expectedDomain && parsed.domain !== options.expectedDomain) {
    errors.push(
      `Domain mismatch: expected ${options.expectedDomain}, got ${parsed.domain}`,
    );
  }
  if (options.expectedNonce && parsed.nonce !== options.expectedNonce) {
    errors.push(
      `Nonce mismatch: expected ${options.expectedNonce}, got ${parsed.nonce}`,
    );
  }
  if (
    options.expectedChainId !== undefined &&
    parsed.chainId !== options.expectedChainId
  ) {
    errors.push(
      `Chain ID mismatch: expected ${options.expectedChainId}, got ${parsed.chainId}`,
    );
  }

  if (parsed.expirationTime) {
    const expMs = Date.parse(parsed.expirationTime);
    if (Number.isNaN(expMs)) {
      errors.push(`Invalid Expiration Time: ${parsed.expirationTime}`);
    } else if (nowMs >= expMs) {
      errors.push("SIWE message has expired");
    }
  }

  if (parsed.notBefore) {
    const nbfMs = Date.parse(parsed.notBefore);
    if (Number.isNaN(nbfMs)) {
      errors.push(`Invalid Not Before: ${parsed.notBefore}`);
    } else if (nowMs < nbfMs) {
      errors.push("SIWE message is not yet valid (Not Before)");
    }
  }

  if (options.verifySignature) {
    if (!options.signature) {
      errors.push("Signature is required when verifySignature hook is provided");
    } else {
      const sigOk = await options.verifySignature(
        rawMessage,
        options.signature,
        parsed.address,
      );
      if (!sigOk) {
        errors.push("SIWE cryptographic signature verification failed");
      }
    }
  }

  return {
    valid: errors.length === 0,
    message: parsed,
    errors,
  };
}
