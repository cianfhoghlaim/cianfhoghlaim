/**
 * A2UI components barrel — re-exports the canonical A2UI v1.0 catalog
 * and OralStudyPlayer + rescued BIEP widgets.
 */

export {
  DEFAULT_BRITISH_ISLES_STAGES,
  ExamPaperCard,
  ExamPaperCardGrid,
  KCWeightsBar,
  MarksBreakdownTable,
  MilestoneBadge,
  StageOverview,
  StudyPlanCard,
  SubjectCard,
  SubjectCardGrid,
  WeekTimeline,
  type ExamPaperCardData,
  type ExamPaperCardGridProps,
  type ExamPaperCardProps,
  type KCCompetencySlug,
  type KCWeightsBarItem,
  type KCWeightsBarProps,
  type MarksBreakdownTableProps,
  type MarksBreakdownTableRow,
  type MilestoneAssessmentType,
  type MilestoneBadgeItem,
  type MilestoneBadgeProps,
  type StageOverviewProps,
  type StageOverviewStage,
  type StageSlug,
  type StudyPlanCardData,
  type StudyPlanCardProps,
  type SubjectCardData,
  type SubjectCardGridProps,
  type SubjectCardProps,
  type SubjectStage,
  type WeekTimelineProps,
  type WeekTimelineWeek,
} from "../index";

export {
  OralStudyPlayer,
  type OralStudyPlayerData,
  type OralStudyPlayerProps,
  type OralStudySegmentData,
} from "./OralStudyPlayer";

export {
  CiPdfLibraryPanel,
  DEFAULT_MATHEMATICS_ASSETS,
  MarimoEmbed,
  TranslationToggle,
  type CiPdfLibraryPanelProps,
  type MarimoEmbedProps,
  type PdfAssetRef,
  type PdfSignedUrl,
  type TranslationToggleProps,
} from "../rescued";
