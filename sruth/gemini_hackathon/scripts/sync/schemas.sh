#!/usr/bin/env bash
# sync/schemas.sh — validate the gemini-hackathon structured-output contracts
# against canonical `schemas_src` (Pydantic v2 + `@structured_extractor`).

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
MONOREPO_ROOT="$(cd "$REPO_ROOT/../.." && pwd)"
cd "$MONOREPO_ROOT"

echo "==> [sync:schemas] Validating schemas_src CLI"
uv run --no-sync python -m schemas_src.cli check

echo "==> [sync:schemas] Verifying canonical LC6 extraction functions"
uv run --no-sync python -c "
import inspect
from schemas_src import extractors
for fn_name in [
    'ExtractCurriculumSyllabus',
    'ExtractExamPaperLayout',
    'ExtractMarkingSchemeGuideline',
    'ExtractCrossLinguisticConcept',
    'ExtractSyllabusDiagram',
]:
    fn = getattr(extractors, fn_name, None)
    if fn is None:
        print(f'  - {fn_name}: MISSING')
    else:
        sig = inspect.signature(fn)
        print(f'  - {fn_name}{sig}')
"

echo "==> [sync:schemas] Verifying BIEP subject registry enums"
uv run --no-sync python -c "
from schemas_src.types import (
    Jurisdiction, EducationalStage, AwardingBody, Language,
    CrossJurisdictionConcept,
)
print(f'  - Jurisdiction: {len(list(Jurisdiction))} values')
print(f'  - EducationalStage: {len(list(EducationalStage))} values')
print(f'  - AwardingBody: {len(list(AwardingBody))} values')
print(f'  - Language: {len(list(Language))} values')
print(f'  - CrossJurisdictionConcept: {len(list(CrossJurisdictionConcept))} values')
"

echo "==> [sync:schemas] Done"
