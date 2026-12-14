import { InfisicalSDK } from "@infisical/sdk";
import * as fs from "fs";
import * as path from "path";

const IN_DOCKER = fs.existsSync("/.dockerenv") || process.env.IN_DOCKER === "1";

function normalizeHostInfisicalUrl(rawUrl: string): string {
    if (!IN_DOCKER && rawUrl.includes("host.docker.internal")) {
        return rawUrl.replace("host.docker.internal", "localhost");
    }
    return rawUrl;
}

const CONFIG = {
    infisicalClientId: process.env.INFISICAL_CLIENT_ID || "",
    infisicalClientSecret: process.env.INFISICAL_CLIENT_SECRET || "",
    infisicalProjectId: process.env.INFISICAL_PROJECT_ID || "",
    infisicalUrl: normalizeHostInfisicalUrl(process.env.INFISICAL_URL || "http://localhost:8081"),
};

const CANONICAL_PORT_OVERRIDES: Record<string, string> = {
    GRAPHITI_PORT: "8101",
    FALKORDB_PORT: "6379",
    UNSLOTH_BASE_URL: IN_DOCKER ? "http://host.docker.internal:8888/v1" : "http://localhost:8888/v1",
};

async function main() {
    let missing = [];
    if (!CONFIG.infisicalClientId) missing.push("INFISICAL_CLIENT_ID");
    if (!CONFIG.infisicalClientSecret) missing.push("INFISICAL_CLIENT_SECRET");
    if (!CONFIG.infisicalProjectId) missing.push("INFISICAL_PROJECT_ID");

    if (missing.length > 0) {
        console.error("Missing required Infisical environment variables:");
        missing.forEach(m => console.error(`  - ${m}`));
        console.error("\nPlease add them to your .env file.");
        process.exit(1);
    }

    console.log("Initializing Infisical Client...");
    const client = new InfisicalSDK({
        siteUrl: CONFIG.infisicalUrl
    });

    console.log("Authenticating...");
    try {
        await client.auth().universalAuth.login({
            clientId: CONFIG.infisicalClientId,
            clientSecret: CONFIG.infisicalClientSecret
        });
    } catch (e: any) {
        const msg = String(e?.message || e);
        console.error("\nInfisical authentication FAILED.\n");
        if (msg.includes("401") || msg.includes("Unauthorized") || msg.includes("Invalid credentials")) {
            console.error(
                "The INFISICAL_CLIENT_ID / INFISICAL_CLIENT_SECRET in .env are\n" +
                "stale or rotated. You need a new machine identity token from the\n" +
                "Infisical UI:\n\n" +
                "  1. Open " + CONFIG.infisicalUrl + "\n" +
                "  2. Organization Settings -> Machine Identities -> + New\n" +
                "  3. Grant: read+write on the dev-baile project\n" +
                "  4. Copy the client_id + client_secret to .env as\n" +
                "       INFISICAL_CLIENT_ID=<id>\n" +
                "       INFISICAL_CLIENT_SECRET=<secret>\n" +
                "  5. Re-run: mise run secrets:init\n"
            );
        } else if (msg.includes("405")) {
            console.error(
                "The Infisical SDK returned 405 (Method Not Allowed). This\n" +
                "usually means INFISICAL_URL points to a host that doesn't expose\n" +
                "/api/v1/auth/universal-auth/login. Set INFISICAL_URL in .env:\n\n" +
                "  INFISICAL_URL=https://infisical.cianfhoghlaim.ie\n"
            );
        } else if (msg.includes("ENOTFOUND") || msg.includes("ECONNREFUSED")) {
            console.error(
                "Couldn't reach " + CONFIG.infisicalUrl + ". The Infisical\n" +
                "service may be down, or INFISICAL_URL is wrong. Check:\n\n" +
                "  curl -sI " + CONFIG.infisicalUrl + "\n"
            );
        } else {
            console.error("Unknown error: " + msg);
        }
        process.exit(1);
    }

    const envLocalPath = path.join(process.cwd(), ".env");
    const infisicalEnvPath = path.join(process.cwd(), ".infisical.env");
    
    // Load local actual values
    let localEnv: Record<string, string> = {};
    if (fs.existsSync(envLocalPath)) {
        console.log(`Found .env at ${envLocalPath}, reading values...`);
        const envContent = fs.readFileSync(envLocalPath, "utf-8");
        envContent.split("\n").forEach(line => {
            if (line.trim() && !line.startsWith("#")) {
                const [key, ...valParts] = line.split("=");
                if (!valParts.length) return;
                localEnv[key.trim()] = valParts.join("=").replace(/['"]/g, "").trim();
            }
        });
    } else {
        console.log("No .env found, using process.env");
        localEnv = process.env as Record<string, string>;
    }

    // Load mappings from .infisical.env
    let secretsToSeed: Array<{env: string, path: string, name: string, value: string}> = [];
    const foldersToCreate: Set<string> = new Set();
    const envsFound: Set<string> = new Set();

    if (fs.existsSync(infisicalEnvPath)) {
        console.log(`Found .infisical.env at ${infisicalEnvPath}, parsing mappings...`);
        const templateContent = fs.readFileSync(infisicalEnvPath, "utf-8");
        templateContent.split("\n").forEach(line => {
            const match = line.match(/^([A-Z0-9_]+)=.*?infisical:\/\/([^\/]+)\/(.*?)\/([^\/]+)$/i);
            if (match) {
                const [_, envKey, targetEnv, targetPath, targetName] = match;
                if (localEnv[envKey]) {
                    const fullPath = "/" + targetPath;
                    secretsToSeed.push({
                        env: targetEnv,
                        path: fullPath,
                        name: targetName,
                        value: localEnv[envKey]
                    });
                    foldersToCreate.add(`${targetEnv}:${fullPath}`);
                    envsFound.add(targetEnv);
                }
            }
        });
    }

    const pullMode = process.argv.includes("--pull") || process.argv.includes("--rehydrate");

    if (pullMode) {
        console.log("Pulling secrets from Infisical into local .env (--pull)...");
        const mappings: Array<{ envKey: string; env: string; path: string; name: string }> = [];
        if (fs.existsSync(infisicalEnvPath)) {
            const templateContent = fs.readFileSync(infisicalEnvPath, "utf-8");
            templateContent.split("\n").forEach(line => {
                const match = line.match(/^([A-Z0-9_]+)=.*?infisical:\/\/([^\/]+)\/(.*?)\/([^\/]+)$/i);
                if (match) {
                    const [_, envKey, targetEnv, targetPath, targetName] = match;
                    mappings.push({ envKey, env: targetEnv, path: "/" + targetPath, name: targetName });
                }
            });
        }
        let pulled = 0;
        for (const m of mappings) {
            try {
                const sec = await client.secrets().getSecret({
                    secretName: m.name,
                    projectId: CONFIG.infisicalProjectId,
                    environment: m.env,
                    secretPath: m.path,
                });
                if (sec?.secretValue) {
                    localEnv[m.envKey] = sec.secretValue;
                    pulled++;
                }
            } catch {
                // Keep existing local value if not present in vault
            }
        }
        for (const [k, v] of Object.entries(CANONICAL_PORT_OVERRIDES)) {
            localEnv[k] = v;
        }
        if (fs.existsSync(envLocalPath)) {
            const lines = fs.readFileSync(envLocalPath, "utf-8").split("\n");
            const seen = new Set<string>();
            const updated = lines.map(line => {
                if (!line.trim() || line.startsWith("#") || !line.includes("=")) return line;
                const key = line.split("=")[0].trim();
                seen.add(key);
                return localEnv[key] !== undefined ? `${key}=${localEnv[key]}` : line;
            });
            for (const [k, v] of Object.entries(CANONICAL_PORT_OVERRIDES)) {
                if (!seen.has(k)) updated.push(`${k}=${v}`);
            }
            fs.writeFileSync(envLocalPath, updated.join("\n"), "utf-8");
        }
        console.log(`\nRehydrated ${pulled} secret(s) and aligned canonical local ports into .env!`);
        return;
    }

    console.log("Setting up folder structure...");
    for (const folderKey of Array.from(foldersToCreate)) {
        const [environment, p] = folderKey.split(":");
        try {
            await client.folders().create({
                environment: environment,
                projectId: CONFIG.infisicalProjectId,
                path: "/",
                name: p.replace("/", "")
            });
            console.log(`  Created folder: ${p} in ${environment}`);
        } catch (e: any) {
            if (e.message?.includes("already exists") || e.message?.includes("Folder already exists") || e.message?.includes("already") || e.message?.includes("400")) {
                console.log(`  Folder already exists: ${p} in ${environment}`);
            } else {
                console.log(`  Failed to create folder ${p} in ${environment}:`, e.message);
            }
        }
    }

    console.log(`Seeding ${secretsToSeed.length} secrets into Vault...`);
    for (const secret of secretsToSeed) {
        try {
            await client.secrets().createSecret(secret.name, {
                projectId: CONFIG.infisicalProjectId,
                environment: secret.env,
                secretPath: secret.path,
                secretValue: secret.value
            });
            console.log(`  Created: [${secret.env}] ${secret.path}/${secret.name}`);
        } catch (e: any) {
            try {
                await client.secrets().updateSecret(secret.name, {
                    projectId: CONFIG.infisicalProjectId,
                    environment: secret.env,
                    secretPath: secret.path,
                    secretValue: secret.value
                });
                console.log(`  Updated: [${secret.env}] ${secret.path}/${secret.name}`);
            } catch (err: any) {
                console.log(`  Failed to process [${secret.env}] ${secret.path}/${secret.name}:`, err.message);
            }
        }
    }

    console.log("\nVault successfully synchronized with local .env!");
}

main().catch(console.error);
