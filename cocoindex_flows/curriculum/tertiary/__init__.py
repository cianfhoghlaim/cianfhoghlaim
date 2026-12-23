"""Tertiary Education (University of Galway, NUI Federation & British Isles Universities) CocoIndex 1.4 Apps."""

from __future__ import annotations

from cocoindex_flows.british_isles.bi_universities import (
    BITertiaryAppConfig,
    BITertiaryDocPage,
    bitertiary_universities_app_factory,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.university.nui_federation import (
    NuiFederationApp,
    NuiMemberChunk,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.university.uog_courses import (
    SPEC as UOG_COURSES_SPEC,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.university.uog_courses import (
    app as uog_courses_app,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.university.uog_exam_papers import (
    UoGExamPapersApp,
    UoGExamQuestionChunk,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.university.uog_modules import (
    SPEC as UOG_MODULES_SPEC,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.university.uog_modules import (
    app as uog_modules_app,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.university.uog_official_docs import (
    UoGOfficialDocPage,
    UoGOfficialDocsApp,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.university.uog_personal_archive import (
    UoGPersonalArchiveArtefactsApp,
    UoGPersonalArchiveLectureNotesApp,
    UoGPersonalArchiveQuestionsApp,
    UoGPersonalArchiveTopicsApp,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.university.uog_students_union import (
    UoGStudentsUnionApp,
    UoGStudentsUnionPage,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.university.uog_university import (
    UniversityCoursesApp,
    UniversityModulesApp,
    search_university_courses,
    search_university_modules,
)

__all__ = [
    "UOG_COURSES_SPEC",
    "UOG_MODULES_SPEC",
    "BITertiaryAppConfig",
    "BITertiaryDocPage",
    "NuiFederationApp",
    "NuiMemberChunk",
    "UniversityCoursesApp",
    "UniversityModulesApp",
    "UoGExamPapersApp",
    "UoGExamQuestionChunk",
    "UoGOfficialDocPage",
    "UoGOfficialDocsApp",
    "UoGPersonalArchiveArtefactsApp",
    "UoGPersonalArchiveLectureNotesApp",
    "UoGPersonalArchiveQuestionsApp",
    "UoGPersonalArchiveTopicsApp",
    "UoGStudentsUnionApp",
    "UoGStudentsUnionPage",
    "bitertiary_universities_app_factory",
    "search_university_courses",
    "search_university_modules",
    "uog_courses_app",
    "uog_modules_app",
]
