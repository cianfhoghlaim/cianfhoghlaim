# `web/packages/a2ui/src/rescued/` — Historical Reference (Read-Only)

> **Status: Read-only historical context.** Do not add new application features here; build active UI components under `web/packages/a2ui/src/components/` or `web/apps/cianfhoghlaim-nua/`.

This directory preserves AG-UI and BIEP generative UI components rescued from pre-v6 web apps during consolidation:

- **`index.ts`**: Barrel exporting compiling rescued components (`AgentComponent` registry, `AgentSlots`, `Chart`, `CurriculumCard`, `CurriculumCompare`, `DataTable`, `LearningOutcome`, `ProgressIndicator`, `SearchResults`, `StatusCard`, `TranslationResult`, `MarimoEmbed`, `CiPdfLibraryPanel`, `TranslationToggle`).
- **`web/chat/{GlobalChat,SubjectChat}.tsx`**: Excluded from the barrel — these are the **sole CopilotKit `/v2` chat examples** remaining in `web/` (while `web/apps/cianfhoghlaim-nua/` and `web/packages/api-client/` pin `@copilotkit/*` at `^1.69.3` v1).

Consult these files as reference when aligning CopilotKit major versions or migrating legacy embeds; avoid importing unexported files directly into production routes.
