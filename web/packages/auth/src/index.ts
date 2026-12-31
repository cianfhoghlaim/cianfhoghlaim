// @cianfhoghlaim/auth — Full-Feature BetterAuth ^1.7.30 React Client
//
// Wraps `web/hono-api/src/auth.ts` with complete client-side plugin parity across
// our Layer-1 security capabilities:
//   - WebAuthn hardware/platform passkeys (`passkeyClient`)
//   - TOTP 2FA (`twoFactorClient`)
//   - ERC-4361 Sign-In With Ethereum (`siweClient`)
//   - Multi-tenant RBAC (`organizationClient`)
//   - Bounded multi-account switching (`multiSessionClient`)
//   - Convex/OIDC JWT exchange (`jwtClient`) & cross-origin handoff (`oneTimeTokenClient`)
//   - Login method provenance (`lastLoginMethodClient`)

import { passkeyClient } from "@better-auth/passkey/client";
import {
  jwtClient,
  lastLoginMethodClient,
  multiSessionClient,
  oneTimeTokenClient,
  organizationClient,
  siweClient,
  twoFactorClient,
} from "better-auth/client/plugins";
import { createAuthClient } from "better-auth/react";

/** Resolve the auth API base URL.
 *  - In dev: PUBLIC_AUTH_URL is "http://localhost:4010"
 *  - In prod: PUBLIC_AUTH_URL is "https://api.cianfhoghlaim.ie" (or "https://auth.croilar.cianfhoghlaim.ie")
 */
const baseURL =
  (typeof process !== "undefined" && process.env?.PUBLIC_AUTH_URL) ||
  (typeof import.meta !== "undefined" &&
    (import.meta as { env?: { PUBLIC_AUTH_URL?: string } }).env
      ?.PUBLIC_AUTH_URL) ||
  "http://localhost:4010";

export const authClient = createAuthClient({
  baseURL,
  plugins: [
    organizationClient(),
    passkeyClient(),
    twoFactorClient(),
    siweClient(),
    multiSessionClient(),
    jwtClient(),
    oneTimeTokenClient(),
    lastLoginMethodClient(),
  ],
});

/** Re-export the typed hooks and actions for ergonomic use across web apps. */
export const { useSession, signIn, signOut, signUp, useListOrganizations } =
  authClient;

/** The 4 canonical org slugs. */
export const ORG_SLUGS = {
  aleyum: "aleyum",
  cianfhoghlaim: "cianfhoghlaim",
  croilarAdmin: "croilar-admin",
  croilarCollab: "croilar-collab",
} as const;

export type OrgSlug = (typeof ORG_SLUGS)[keyof typeof ORG_SLUGS];
