import { passkey } from "@better-auth/passkey";
import { betterAuth } from "better-auth";
import { drizzleAdapter } from "better-auth/adapters/drizzle";
import {
  bearer,
  haveIBeenPwned,
  jwt,
  lastLoginMethod,
  oneTimeToken,
  openAPI as betterAuthOpenAPI,
} from "better-auth/plugins";
import { genericOAuth } from "better-auth/plugins/generic-oauth";
import { multiSession } from "better-auth/plugins/multi-session";
import { organization } from "better-auth/plugins/organization";
import { siwe } from "better-auth/plugins/siwe";
import { twoFactor } from "better-auth/plugins/two-factor";
import { db } from "./db/client";

const secret =
  process.env.BETTER_AUTH_SECRET ??
  (process.env.NODE_ENV === "production"
    ? undefined
    : "cianfhoghlaim-dev-better-auth-secret-key-2026");

if (!secret) {
  throw new Error("BETTER_AUTH_SECRET is required in production");
}

const issuerUrl = process.env.BETTER_AUTH_URL ?? "http://localhost:4010";
const webOrigin = process.env.PUBLIC_WEB_URL ?? "http://localhost:3087";
const siweDomain =
  process.env.SIWE_DOMAIN ?? new URL(issuerUrl).hostname ?? "cianfhoghlaim.ie";

/**
 * BetterAuth ^1.7.30 server-side config — used by the Hono API gateway.
 */
export const auth = betterAuth({
  database: drizzleAdapter(db, { provider: "pg" }),
  secret,
  baseURL: issuerUrl,
  trustedOrigins:
    process.env.NODE_ENV === "production"
      ? [
          webOrigin,
          "https://cianfhoghlaim.ie",
          "https://app.cianfhoghlaim.ie",
          "https://croilar.cianfhoghlaim.ie",
        ]
      : [
          webOrigin,
          "http://localhost:3087",
          "http://localhost:3080",
          "http://localhost:3082",
        ],
  emailAndPassword: {
    enabled: true,
    requireEmailVerification: process.env.NODE_ENV === "production",
  },
  rateLimit: {
    enabled: true,
    window: 60,
    max: 100,
    customRules: {
      "/sign-in/*": { window: 60, max: 10 },
      "/sign-up/*": { window: 60, max: 10 },
      "/two-factor/*": { window: 60, max: 8 },
      "/passkey/*": { window: 60, max: 15 },
      "/siwe/*": { window: 60, max: 15 },
    },
  },
  socialProviders: {
    github: {
      clientId: process.env.GITHUB_CLIENT_ID ?? "",
      clientSecret: process.env.GITHUB_CLIENT_SECRET ?? "",
    },
    google: {
      clientId: process.env.GOOGLE_CLIENT_ID ?? "",
      clientSecret: process.env.GOOGLE_CLIENT_SECRET ?? "",
    },
  },
  plugins: [
    jwt(),
    bearer(),
    oneTimeToken(),
    lastLoginMethod(),
    haveIBeenPwned({
      customPasswordCompromisedMessage:
        "This password appears in known credential-breach corpora. Please use a passkey or choose a unique passphrase.",
    }),
    betterAuthOpenAPI(),
    twoFactor({
      issuer: "Cianfhoghlaim",
    }),
    passkey({
      rpName: "Cianfhoghlaim",
      rpID: process.env.PASSKEY_RP_ID ?? "cianfhoghlaim.ie",
      origin: issuerUrl,
    }),
    siwe({
      domain: siweDomain,
      anonymous: false,
      getNonce: async () => crypto.randomUUID().replace(/-/g, ""),
      verifyMessage: async ({ message, signature, address }) => {
        if (!message || !signature || !address) {
          return false;
        }
        try {
          const viemModuleName: string = "viem";
          const viem = (await import(viemModuleName)) as {
            verifyMessage?: (args: {
              address: `0x${string}`;
              message: string;
              signature: `0x${string}`;
            }) => Promise<boolean>;
          };
          if (typeof viem?.verifyMessage !== "function") {
            console.warn(
              "[auth] SIWE verification rejected: viem.verifyMessage is unavailable.",
            );
            return false;
          }
          return await viem.verifyMessage({
            address: address as `0x${string}`,
            message,
            signature: signature as `0x${string}`,
          });
        } catch (err) {
          console.warn(
            "[auth] SIWE verification rejected (fail-closed): cryptographic verifier unavailable or signature invalid.",
            err instanceof Error ? err.message : String(err),
          );
          return false;
        }
      },
    }),
    organization({
      allowUserToCreateOrganization: false,
      organizationLimit: 4,
    }),
    multiSession({
      maximumSessions: 4,
    }),
    genericOAuth({
      config: [
        {
          providerId: "pocketid",
          clientId: process.env.POCKETID_CLIENT_ID ?? "cianfhoghlaim-web",
          clientSecret: process.env.POCKETID_CLIENT_SECRET ?? "",
          discoveryUrl:
            process.env.POCKETID_DISCOVERY_URL ??
            "https://auth.cianfhoghlaim.ie/.well-known/openid-configuration",
          pkce: true,
          scopes: ["openid", "profile", "email", "groups"],
        },
        {
          providerId: "apple",
          clientId: process.env.APPLE_CLIENT_ID ?? "",
          clientSecret: process.env.APPLE_CLIENT_SECRET ?? "",
          discoveryUrl:
            "https://appleid.apple.com/.well-known/openid-configuration",
        },
      ],
    }),
  ],
  advanced: {
    crossSubDomainCookies: { enabled: true },
    defaultCookieAttributes: {
      sameSite: "lax",
      secure: issuerUrl.startsWith("https://"),
      httpOnly: true,
    },
  },
});

export type Auth = typeof auth;
