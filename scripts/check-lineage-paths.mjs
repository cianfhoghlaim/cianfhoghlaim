#!/usr/bin/env node
// Verifies every `path: "..."` / `learnMore: "..."` in the route lineage registry exists in the repo.
import { existsSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const file = join(root, "web/apps/cianfhoghlaim-nua/src/lib/route-lineage.ts");
const src = readFileSync(file, "utf8");

const APP = "web/apps/cianfhoghlaim-nua";
const found = new Set();
for (const m of src.matchAll(/(?:path|learnMore):\s*"([^"]+)"/g)) found.add(m[1]);
for (const m of src.matchAll(/path:\s*`\$\{APP\}([^`]+)`/g)) found.add(APP + m[1]);
for (const m of src.matchAll(/routeFile\("([^"]+)"/g)) found.add(`${APP}/src/routes/${m[1]}`);
for (const p of [...found]) if (p.includes("${")) found.delete(p);
for (const m of src.matchAll(/const APP = "([^"]+)"/g)) found.delete(m[1]);

const missing = [...found].filter((p) => !existsSync(join(root, p)));
console.log(`lineage paths checked: ${found.size}`);
if (missing.length) {
  console.error("MISSING:\n" + missing.map((p) => `  ${p}`).join("\n"));
  process.exit(1);
}
console.log("OK: all lineage paths exist");
