import * as gcp from "@pulumi/gcp";
import * as pulumi from "@pulumi/pulumi";

/**
 * Cianfhoghlaim GCP IaC Stack (`bonneagar/iac/pulumi/gcp/`)
 *
 * Declaratively manages:
 *  1. Required Google Cloud APIs (`drive`, `docs`, `sheets`, `secretmanager`,
 *     `iam`, `iamcredentials`, `cloudresourcemanager`, `aiplatform`) so
 *     `SERVICE_DISABLED` errors cannot recur.
 *  2. Keyless GitHub Actions OIDC Workload Identity Federation (WIF) scoped
 *     strictly to `cianfhoghlaim/cianfhoghlaim` (zero static JSON keys).
 *  3. Least-privilege reconciler Service Account for CI/CD.
 *  4. GCP Secret Manager container shells (`google-workspace-oauth-client`)
 *     — secret payload versions are seeded out-of-band via
 *     `mise run secrets:google-oauth` so raw secrets never enter Git or Pulumi state.
 *
 * Note on External Desktop OAuth 2.0 Clients (`*.apps.googleusercontent.com`):
 *  Google Cloud intentionally gates External Desktop OAuth client creation
 *  behind the Cloud Console UI (`gcp.iap.Brand`/`Client` only support Internal
 *  Workspace orgs). Bootstrap once in Console -> seed to Infisical -> reconcile
 *  everything else here forever.
 */

const gcpConfig = new pulumi.Config("gcp");
const stackConfig = new pulumi.Config("gcp-infrastructure");

const projectId = gcpConfig.require("project");
const githubRepository =
  stackConfig.get("githubRepository") ?? "cianfhoghlaim/cianfhoghlaim";
const githubBranch = stackConfig.get("githubBranch") ?? "main";
const wifPoolId = stackConfig.get("wifPoolId") ?? "cianfhoghlaim-github-pool";
const wifProviderId = stackConfig.get("wifProviderId") ?? "github-oidc";
const enableSecretManager = stackConfig.getBoolean("enableSecretManager") ?? false;

const BASE_APIS = [
  "serviceusage.googleapis.com",
  "cloudresourcemanager.googleapis.com",
  "iam.googleapis.com",
  "iamcredentials.googleapis.com",
  "drive.googleapis.com",
  "docs.googleapis.com",
  "sheets.googleapis.com",
  "aiplatform.googleapis.com",
] as const;

const ENABLED_APIS: readonly string[] = enableSecretManager
  ? [...BASE_APIS, "secretmanager.googleapis.com"]
  : [...BASE_APIS];

const enabledServices = ENABLED_APIS.map(
  (api) =>
    new gcp.projects.Service(`api-${api.replace(/\./g, "-")}`, {
      project: projectId,
      service: api,
      disableDependentServices: false,
      disableOnDestroy: false,
    }),
);

// 1. Keyless GitHub Actions OIDC Workload Identity Pool + Provider
const wifPool = new gcp.iam.WorkloadIdentityPool(
  "github-actions-wif-pool",
  {
    project: projectId,
    workloadIdentityPoolId: wifPoolId,
    displayName: "Cianfhoghlaim GitHub Pool",
    description: "Keyless OIDC federation for Cianfhoghlaim GitOps workflows",
  },
  { dependsOn: enabledServices },
);

const wifProvider = new gcp.iam.WorkloadIdentityPoolProvider(
  "github-actions-wif-provider",
  {
    project: projectId,
    workloadIdentityPoolId: wifPool.workloadIdentityPoolId,
    workloadIdentityPoolProviderId: wifProviderId,
    displayName: "GitHub OIDC Provider",
    description: `Restricted to ${githubRepository}`,
    attributeMapping: {
      "google.subject": "assertion.sub",
      "attribute.actor": "assertion.actor",
      "attribute.repository": "assertion.repository",
      "attribute.ref": "assertion.ref",
    },
    attributeCondition: `assertion.repository == '${githubRepository}' && (assertion.ref == 'refs/heads/${githubBranch}' || assertion.ref.startsWith('refs/pull/'))`,
    oidc: {
      issuerUri: "https://token.actions.githubusercontent.com",
    },
  },
  { dependsOn: [wifPool] },
);

// 2. Least-Privilege Reconciler Service Account for GitHub Actions
const reconcilerSa = new gcp.serviceaccount.Account(
  "bonneagar-gcp-reconciler",
  {
    project: projectId,
    accountId: "bonneagar-gcp-reconciler",
    displayName: "Bonneagar GCP GitOps Reconciler",
    description:
      "Keyless GitHub Actions reconciler for GCP APIs and Secret Manager shells",
  },
  { dependsOn: enabledServices },
);

const projectNumber = gcp.organizations
  .getProjectOutput({ projectId })
  .number;

// Allow GitHub Actions from cianfhoghlaim/cianfhoghlaim to impersonate reconcilerSa
new gcp.serviceaccount.IAMMember(
  "github-actions-wif-binding",
  {
    serviceAccountId: reconcilerSa.name,
    role: "roles/iam.workloadIdentityUser",
    member: pulumi.interpolate`principalSet://iam.googleapis.com/projects/${projectNumber}/locations/global/workloadIdentityPools/${wifPool.workloadIdentityPoolId}/attribute.repository/${githubRepository}`,
  },
  { dependsOn: [wifProvider, reconcilerSa] },
);

// Grant reconcilerSa permission to manage enabled GCP APIs (prevents SERVICE_DISABLED)
new gcp.projects.IAMMember(
  "reconciler-service-usage-admin",
  {
    project: projectId,
    role: "roles/serviceusage.serviceUsageAdmin",
    member: pulumi.interpolate`serviceAccount:${reconcilerSa.email}`,
  },
  { dependsOn: [reconcilerSa] },
);

// 3. Optional GCP Secret Manager Shell (requires a linked GCP Billing Account;
//    disabled by default since Infisical is the canonical zero-cost vault).
let oauthClientSecretShell: gcp.secretmanager.Secret | undefined;
if (enableSecretManager) {
  oauthClientSecretShell = new gcp.secretmanager.Secret(
    "google-workspace-oauth-client",
    {
      project: projectId,
      secretId: "google-workspace-oauth-client",
      labels: {
        managed_by: "pulumi",
        repo: "cianfhoghlaim",
        vault_mirror: "infisical-google-workspace",
      },
      replication: {
        auto: {},
      },
    },
    { dependsOn: enabledServices },
  );

  new gcp.secretmanager.SecretIamMember(
    "reconciler-oauth-secret-accessor",
    {
      project: projectId,
      secretId: oauthClientSecretShell.secretId,
      role: "roles/secretmanager.secretAccessor",
      member: pulumi.interpolate`serviceAccount:${reconcilerSa.email}`,
    },
    { dependsOn: [oauthClientSecretShell, reconcilerSa] },
  );
}

export const gcpProjectId = projectId;
export const enabledApis = ENABLED_APIS;
export const workloadIdentityProvider = wifProvider.name;
export const reconcilerServiceAccountEmail = reconcilerSa.email;
export const oauthSecretResourceName = oauthClientSecretShell?.name ?? "disabled-using-infisical";
