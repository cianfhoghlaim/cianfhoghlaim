/**
 * scripts/schema-codegen/pydantic-to-zod.ts
 *
 * Step 1 of the schema-driven codegen pipeline (Pydantic v2 -> JSON Schema -> Zod v4).
 *
 * Exports Pydantic v2 JSON Schemas from `schemas_src.types` via
 * `export_json_schemas.py`, emits a merged `codegen-manifest.json` (never
 * clobbering sibling subjects on single-subject runs), and prepares the
 * JSON-schema bundle consumed by `@cianfhoghlaim/structured-output`
 * (`StructuredOutputProcessor`) and `@cianfhoghlaim/contracts`.
 */

import * as crypto from "node:crypto";
import { execSync } from "node:child_process";
import * as fs from "node:fs/promises";
import * as path from "node:path";

import type { SubjectRow } from "./index";

export async function runPydanticToZod(
  repoRoot: string,
  subjects: ReadonlyArray<SubjectRow>,
  dryRun: boolean,
): Promise<ReadonlyArray<string>> {
  const schemasSrc = path.join(repoRoot, "schemas_src");
  const jsonBundleRel = "web/packages/contracts/src/generated/pydantic-schemas.json";
  const manifestRel = "web/apps/cianfhoghlaim-nua/convex/codegen-manifest.json";

  console.log(`\n[1/5] pydantic-to-zod (${subjects.length} subjects)`);

  try {
    await fs.access(schemasSrc);
  } catch {
    console.warn(`  schemas_src not found at ${schemasSrc}; skipping`);
    return [];
  }

  const emitted: string[] = [jsonBundleRel, manifestRel];
  if (dryRun) {
    console.log("  [dry-run] would run scripts/schema-codegen/export_json_schemas.py");
    return emitted;
  }

  execSync("uv run python scripts/schema-codegen/export_json_schemas.py", {
    cwd: repoRoot,
    stdio: "inherit",
    env: { ...process.env, CI: "true" },
  });

  const manifestPath = path.join(repoRoot, manifestRel);
  let existingSubjects: Array<Record<string, unknown>> = [];
  try {
    const prev = JSON.parse(await fs.readFile(manifestPath, "utf-8")) as {
      subjects?: Array<Record<string, unknown>>;
    };
    existingSubjects = prev.subjects ?? [];
  } catch {
    // First generation
  }

  const byKey = new Map<string, Record<string, unknown>>();
  for (const s of existingSubjects) {
    byKey.set(`${String(s.stage)}:${String(s.subject)}`, s);
  }
  for (const row of subjects) {
    const prefix =
      row.subject.charAt(0).toUpperCase() +
      row.subject.slice(1).replace(/_(\w)/g, (_, c: string) => c.toUpperCase());
    byKey.set(`${row.stage}:${row.subject}`, {
      stage: row.stage,
      subject: row.subject,
      ncca_code: row.ncca_code,
      languages: row.languages,
      expected_types: [
        `${prefix}Syllabus`,
        `${prefix}Paper`,
        `${prefix}MarkingScheme`,
        `${prefix}Topics`,
      ],
      structured_extractors: [
        "ExtractCurriculumSyllabus",
        "ExtractExamPaperLayout",
        "ExtractMarkingScheme",
        "ExtractCrossLinguistic",
        "ExtractSyllabusDiagram",
      ],
    });
  }

  const mergedSubjects = Array.from(byKey.values());
  const manifest = {
    generated_at: new Date().toISOString(),
    schema_runtime: "pydantic-v2+hf-transformers-4.4",
    schemas_src_root: "schemas_src",
    json_schema_bundle: jsonBundleRel,
    subjects: mergedSubjects,
    sha256_manifest: hashSubjectManifest(subjects),
  };

  await fs.mkdir(path.dirname(manifestPath), { recursive: true });
  await fs.writeFile(manifestPath, JSON.stringify(manifest, null, 2));
  console.log(`  emitted ${emitted.length} files (${mergedSubjects.length} subjects merged)`);
  return emitted;
}

function hashSubjectManifest(subjects: ReadonlyArray<SubjectRow>): string {
  const h = crypto.createHash("sha256");
  for (const row of subjects) {
    h.update(`${row.stage}|${row.subject}|${row.ncca_code}|${row.languages.join(",")}\n`);
  }
  return h.digest("hex");
}
