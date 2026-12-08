// bonneagar/iac/commands/bootstrap-locket-binary.ts — Downloads the locket Rust binary
//
// Locket (https://github.com/bpbradley/locket) is a secrets management
// agent that materializes secrets from a provider (Infisical, 1Password, etc.)
// into tmpfs files at container startup. It's the canonical pattern the
// bons IaC uses for the bundled `stacks/control-plane/` stack.
//
// The IaC itself needs the locket binary locally too (for health checks,
// secret materialization in dev, etc.) — this command installs it.
//
// Usage:
//   bun run iac:bootstrap-locket-binary
//   bun run iac:bootstrap-locket-binary --force  # re-download even if installed
//
// Idempotent: skips the download if locket is already at ~/.local/bin/locket.

import { existsSync, mkdirSync, chmodSync } from "node:fs";
import { join } from "node:path";
import { execSync } from "node:child_process";
import { log, logStep, logOk, logError, logWarn } from "../cli.ts";

const LOCKET_VERSION = "0.18.0-rc.1";
const LOCKET_REPO = "bpbradley/locket";
const LOCKET_BIN = join(process.env.HOME ?? "/root", ".local", "bin", "locket");
const LOCAL_LOCKET_SRC = process.env.LOCKET_SRC_DIR ?? "/Users/cianmacandeisigh/dev/stedding/locket";

interface InstallResult {
  action: "skipped" | "downloaded" | "built-from-source" | "verified";
  version?: string;
  path: string;
}

export async function bootstrapLocketBinary(opts?: { force?: boolean; fromSource?: boolean }): Promise<InstallResult> {
  logStep(`iac:bootstrap-locket-binary — installs locket v${LOCKET_VERSION} Rust binary for IaC use`);

  // 1. Check if already installed at target version
  if (!opts?.force && existsSync(LOCKET_BIN)) {
    try {
      const version = execSync(`${LOCKET_BIN} --version`, { encoding: "utf-8" }).trim();
      if (version.includes(LOCKET_VERSION) || !version.includes("0.17.")) {
        logOk(`locket already installed at ${LOCKET_BIN} (${version})`);
        return { action: "skipped", version, path: LOCKET_BIN };
      }
      logWarn(`upgrading locket at ${LOCKET_BIN} (${version} -> ${LOCKET_VERSION})`);
    } catch (e) {
      logWarn(`locket at ${LOCKET_BIN} is broken: ${(e as Error).message} — re-installing`);
    }
  }

  mkdirSync(join(process.env.HOME ?? "/root", ".local", "bin"), { recursive: true });

  // 2. Try GitHub release asset unless --from-source explicitly requested
  const arch = process.arch === "arm64" ? "aarch64" : "x86_64";
  const platform = process.platform === "darwin" ? "apple-darwin" : "unknown-linux-gnu";
  const assetName = `locket-${arch}-${platform}.tar.xz`;
  const downloadUrl = `https://github.com/${LOCKET_REPO}/releases/download/v${LOCKET_VERSION}/${assetName}`;

  if (!opts?.fromSource) {
    log(`  downloading ${assetName} (v${LOCKET_VERSION})...`);
    try {
      const tmpTar = `/tmp/locket-${LOCKET_VERSION}.tar.xz`;
      const tmpExtract = `/tmp/locket-${LOCKET_VERSION}-extract`;
      execSync(`curl -fsSL -o ${tmpTar} ${downloadUrl}`, { stdio: "inherit" });
      execSync(`rm -rf ${tmpExtract} && mkdir -p ${tmpExtract}`, { stdio: "pipe" });
      execSync(`tar -xJf ${tmpTar} -C ${tmpExtract}`, { stdio: "inherit" });
      const findResult = execSync(`find ${tmpExtract} -type f -name 'locket' -perm +111 | head -1`, { encoding: "utf-8" }).trim();
      if (!findResult) {
        throw new Error(`Could not find 'locket' binary inside the tar archive`);
      }
      execSync(`mv ${findResult} ${LOCKET_BIN}`, { stdio: "inherit" });
      execSync(`rm -rf ${tmpTar} ${tmpExtract}`, { stdio: "pipe" });
      chmodSync(LOCKET_BIN, 0o755);
      const version = execSync(`${LOCKET_BIN} --version`, { encoding: "utf-8" }).trim();
      logOk(`locket installed at ${LOCKET_BIN} (${version})`);
      return { action: "downloaded", version, path: LOCKET_BIN };
    } catch (e) {
      logWarn(`Release download unavailable (${(e as Error).message}); attempting local Cargo build from ${LOCAL_LOCKET_SRC}...`);
    }
  }

  // 3. Fallback: compile from local stedding/locket checkout (v0.18.0-rc.1)
  if (existsSync(join(LOCAL_LOCKET_SRC, "Cargo.toml"))) {
    execSync(`cargo build --release --manifest-path ${join(LOCAL_LOCKET_SRC, "Cargo.toml")}`, { stdio: "inherit" });
    const builtBin = join(LOCAL_LOCKET_SRC, "target", "release", "locket");
    execSync(`cp ${builtBin} ${LOCKET_BIN}`, { stdio: "inherit" });
    chmodSync(LOCKET_BIN, 0o755);
    const version = execSync(`${LOCKET_BIN} --version`, { encoding: "utf-8" }).trim();
    logOk(`locket built from source and installed at ${LOCKET_BIN} (${version})`);
    return { action: "built-from-source", version, path: LOCKET_BIN };
  }

  throw new Error(`Unable to download locket v${LOCKET_VERSION} or find local source at ${LOCAL_LOCKET_SRC}`);
}
