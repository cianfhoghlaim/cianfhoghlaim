"""Canonical BAML-backed typed schema bridge for ROI Leaving Certificate subjects.

Resolves real generated types from `baml_client.types` (`BilingualText`,
subject-specific `*Syllabus`, `*MarkingScheme`, `*QuestionType`, `AdaptiveQuestion`)
and exposes typed Pydantic models for legacy `<Prefix>*` QuestPack aliases so
every `dlt_sources.british_isles.republic_of_ireland.education.subjects.<subj>.schema`
module imports cleanly with zero unrendered template tokens.
"""
from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

try:
    import baml_client.types as _bt
except ImportError:
    _bt = None  # type: ignore[assignment]


class BilingualTextModel(BaseModel):
    """Bilingual EN + GA text container aligned with `baml_client.types.BilingualText`."""

    en: str = ""
    ga: str | None = None


class EvidenceLinkModel(BaseModel):
    """Evidence citation back to an NCCA syllabus or SEC paper/marking scheme."""

    source_url: str = ""
    document_id: str = ""
    page_number: int | None = None
    quote: str = ""


class NCCALevelEnum(StrEnum):
    HIGHER = "higher"
    ORDINARY = "ordinary"
    FOUNDATION = "foundation"
    COMMON = "common"


class FormativeItemType(StrEnum):
    NUMERICAL = "numerical"
    SHORT_ANSWER = "short_answer"
    EXTENDED_RESPONSE = "extended_response"
    MULTIPLE_CHOICE = "multiple_choice"


class FeedbackChannel(StrEnum):
    HINT = "hint"
    ELABORATION = "elaboration"
    MISCONCEPTION = "misconception"
    REINFORCEMENT = "reinforcement"


class NCCALearningOutcomeModel(BaseModel):
    code: str
    strand: str = ""
    text: BilingualTextModel = Field(default_factory=BilingualTextModel)
    level: NCCALevelEnum = NCCALevelEnum.HIGHER


class FormativeItemModel(BaseModel):
    item_id: str
    subject: str
    topic: str = ""
    item_type: FormativeItemType = FormativeItemType.SHORT_ANSWER
    prompt: BilingualTextModel = Field(default_factory=BilingualTextModel)
    max_marks: int = 10
    evidence: list[EvidenceLinkModel] = Field(default_factory=list)


class FormativeItemAttemptModel(BaseModel):
    attempt_id: str
    item_id: str
    student_response: str
    language: str = "en"


class ScoreBreakdownModel(BaseModel):
    awarded_marks: float = 0.0
    max_marks: float = 10.0
    feedback_channel: FeedbackChannel = FeedbackChannel.REINFORCEMENT
    feedback: BilingualTextModel = Field(default_factory=BilingualTextModel)


class QuestPackModel(BaseModel):
    pack_id: str
    subject: str
    level: NCCALevelEnum = NCCALevelEnum.HIGHER
    items: list[FormativeItemModel] = Field(default_factory=list)


class QuestPackValidationModel(BaseModel):
    pack_id: str
    valid: bool = True
    warnings: list[str] = Field(default_factory=list)


def build_subject_schema_exports(
    prefix: str,
    baml_subject_prefix: str,
) -> dict[str, Any]:
    """Build `<Prefix>*` symbol dictionary backed by `baml_client.types` where present."""
    bilingual_cls = getattr(_bt, "BilingualText", BilingualTextModel) if _bt else BilingualTextModel
    question_type_cls = (
        getattr(_bt, f"{baml_subject_prefix}QuestionType", None)
        or getattr(_bt, f"{prefix}QuestionType", None)
        or FormativeItemType
    )
    syllabus_cls = getattr(_bt, f"{baml_subject_prefix}Syllabus", None) if _bt else None
    marking_cls = getattr(_bt, f"{baml_subject_prefix}MarkingScheme", None) if _bt else None

    exports: dict[str, Any] = {
        "FormativeItemType": FormativeItemType,
        "FeedbackChannel": FeedbackChannel,
        f"{prefix}BilingualText": bilingual_cls,
        f"{prefix}EvidenceLink": EvidenceLinkModel,
        f"{prefix}NCCALevel": NCCALevelEnum,
        f"{prefix}TopicArea": StrEnum(f"{prefix}TopicArea", {"CORE": "core", "ELECTIVE": "elective"}),
        f"{prefix}ItemType": FormativeItemType,
        f"{prefix}QuestionType": question_type_cls,
        f"{prefix}FeedbackChannel": FeedbackChannel,
        f"{prefix}FormativeItem": FormativeItemModel,
        f"{prefix}FormativeItemAttempt": FormativeItemAttemptModel,
        f"{prefix}ScoreBreakdown": ScoreBreakdownModel,
        f"{prefix}QuestPack": QuestPackModel,
        f"{prefix}QuestPackValidation": QuestPackValidationModel,
        f"{prefix}NCCALearningOutcome": NCCALearningOutcomeModel,
    }
    if syllabus_cls is not None:
        exports[f"{baml_subject_prefix}Syllabus"] = syllabus_cls
    if marking_cls is not None:
        exports[f"{baml_subject_prefix}MarkingScheme"] = marking_cls
    return exports
