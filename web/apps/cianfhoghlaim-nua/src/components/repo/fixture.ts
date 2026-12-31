/**
 * Hand-made fallback fixture. Used ONLY in dev when `/repo-explorer/tree.v1.json`
 * has not been generated yet (see `scripts/generate-repo-explorer-snapshot.mjs`).
 * Never shipped as production data: `useRepoSnapshot` throws in production builds
 * when the real snapshot is missing so the UI shows an honest error state.
 */
import type { RepoNode, RepoTreeSnapshot } from "./model";

const dir = (
  path: string,
  fileCount: number,
  sizeKb: number,
  languages: Record<string, number>,
  extra: Partial<RepoNode> = {},
): RepoNode => ({
  path,
  name: path.split("/").pop() ?? path,
  kind: "dir",
  fileCount,
  sizeKb,
  languages,
  ...extra,
});

export const FIXTURE_SNAPSHOT: RepoTreeSnapshot = {
  schema_version: 1,
  generated_at: "2026-01-01T00:00:00.000Z",
  commit: "fixture",
  root: {
    path: "",
    name: "cianfhoghlaim",
    kind: "dir",
    fileCount: 6200,
    sizeKb: 98000,
    languages: { Python: 3100, TypeScript: 900, Markdown: 1300, YAML: 500 },
    readme: "/repo-explorer/readmes/ROOT.md",
    description: "Polyglot monorepo: self-hosted infra, data engineering and British Isles verticals.",
    children: [
      dir("dlt_sources", 640, 5200, { Python: 600, YAML: 40 }, {
        readme: "/repo-explorer/readmes/dlt_sources.md",
        description: "DLT ingestion sources and destinations.",
        feeds: ["pipeline", "education"],
        children: [
          dir("dlt_sources/british_isles", 210, 1800, { Python: 200, YAML: 10 }, {
            description: "Per-jurisdiction pipelines.",
            feeds: ["education", "research"],
          }),
          dir("dlt_sources/common", 40, 300, { Python: 40 }),
        ],
      }),
      dir("schemas_src", 24, 900, { Python: 24 }, {
        description: "Pydantic v2 extraction models (901 classes, 452 enums) & 556 @structured_extractor specs.",
        feeds: ["pipeline"],
      }),
      dir("orchestration", 300, 2100, { Python: 280, YAML: 20 }, {
        description: "Dagster definitions.",
        feeds: ["pipeline"],
      }),
      dir("bonneagar", 900, 14000, { YAML: 500, TypeScript: 120, Shell: 60 }, {
        readme: "/repo-explorer/readmes/bonneagar.md",
        description: "Infrastructure as code: Docker Compose stacks, Pangolin, Komodo.",
        feeds: ["infra"],
        children: [dir("bonneagar/stacks", 700, 9000, { YAML: 450 }, { feeds: ["infra"] })],
      }),
      dir("web", 500, 8000, { TypeScript: 400, CSS: 10 }, {
        description: "Web apps (this site lives in web/apps/cianfhoghlaim-nua).",
        feeds: ["atlas"],
      }),
      dir("sruth", 800, 6000, { Python: 500, TypeScript: 100 }, {
        description: "Bounded verticals.",
        feeds: ["cianchosaint", "atlas"],
      }),
      dir("notebooks", 120, 4000, { Python: 120 }, {
        description: "Marimo notebooks.",
        feeds: ["notebooks"],
      }),
    ],
  },
};

export const FIXTURE_READMES: Record<string, string> = {
  "/repo-explorer/readmes/ROOT.md": [
    "# Cianfhoghlaim (fixture)",
    "",
    "> This is a **development fixture**. Run `bun run repo:snapshot` to generate the real snapshot.",
    "",
    "## Layout",
    "",
    "| Directory | Purpose |",
    "| --- | --- |",
    "| [`dlt_sources/`](dlt_sources/) | DLT ingestion |",
    "| [`bonneagar/`](bonneagar/README.md) | Infrastructure as code |",
    "",
    "```bash",
    "uv run pytest",
    "```",
  ].join("\n"),
  "/repo-explorer/readmes/dlt_sources.md": "# dlt_sources\n\nIngestion layer. See [british_isles](british_isles/).\n",
  "/repo-explorer/readmes/bonneagar.md": "# bonneagar\n\n- Stacks in [`stacks/`](stacks/)\n- Back to [repo root](../README.md)\n",
};
