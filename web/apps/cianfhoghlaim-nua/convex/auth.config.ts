/**
 * Self-Hosted Convex OIDC Auth Configuration
 * Trusts both Pocket ID v3.0.0 (admin/researcher passkeys) and BetterAuth
 * (student/customer Layer-1 sessions).
 */
export default {
  providers: [
    {
      domain: "https://auth.cianfhoghlaim.ie",
      applicationID: process.env.POCKETID_CONVEX_CLIENT_ID ?? "convex",
    },
    {
      domain: "https://api.cianfhoghlaim.ie",
      applicationID: process.env.BETTER_AUTH_CONVEX_AUD ?? "cianfhoghlaim-web",
    },
  ],
};
