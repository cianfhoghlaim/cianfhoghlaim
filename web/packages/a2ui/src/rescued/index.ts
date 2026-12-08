/**
 * Rescued AG-UI & BIEP Generative UI Components Barrel.
 * Exports all compiling rescued components so apps can consume them directly.
 */

export {
  AgentComponent,
  getRegisteredComponents,
  isComponentRegistered,
  registerComponent,
  type AgentComponentProps,
  type GenerativeUIEvent,
  type RenderedComponent,
} from "./src/ComponentRegistry";

export {
  AgentSlots,
  AgentSlotsProvider,
  InlineAgentSlot,
  useAgentSlots,
} from "./src/AgentSlots";

export { default as Chart } from "./src/components/Chart";
export { default as CurriculumCard } from "./src/components/CurriculumCard";
export { default as CurriculumCompare } from "./src/components/CurriculumCompare";
export { default as DataTable } from "./src/components/DataTable";
export { default as LearningOutcome } from "./src/components/LearningOutcome";
export { default as ProgressIndicator } from "./src/components/ProgressIndicator";
export { default as SearchResults } from "./src/components/SearchResults";
export { default as StatusCard } from "./src/components/StatusCard";
export { default as TranslationResult } from "./src/components/TranslationResult";

export { MarimoEmbed, type MarimoEmbedProps } from "./web/MarimoEmbed";
export {
  CiPdfLibraryPanel,
  DEFAULT_MATHEMATICS_ASSETS,
  type CiPdfLibraryPanelProps,
  type PdfAssetRef,
  type PdfSignedUrl,
} from "./web/CiPdfLibraryPanel";
export {
  TranslationToggle,
  type TranslationToggleProps,
} from "./web/TranslationToggle";
