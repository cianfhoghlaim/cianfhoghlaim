# Type-Safe Pipeline (Pydantic v2 `schemas_src/` → `dlt` → Zod v4 / oRPC → MCP)

The **type-safe pipeline** is the canonical Cianfhoghlaim architecture for end-to-end data ingestion with a single source of truth (`StructuredModel` in `schemas_src/types.py` + `@structured_extractor` in `schemas_src/extractors/*.py`) flowing directly into `dlt` (`columns=Model`), TypeScript / Zod v4 contracts (`pydantic-to-zod.ts` + oRPC), and MCP tools for agents.

## Architecture Layers

```
   ┌──────────────────────────────────────────┐
   │  schemas_src/types.py (StructuredModel)  │  ← PrimaryLearningOutcome
   │  schemas_src/extractors/*.py             │  ← @structured_extractor
   └────────────────────┬─────────────────────┘
                        │  direct Pydantic v2 columns=PrimaryLearningOutcome
                        ▼
   ┌──────────────────────────────────────────┐
   │  dlt (@dlt.resource -> DuckLake)         │  ← merge + _dlt_loads lineage
   └────────────────────┬─────────────────────┘
                        │  export_json_schemas.py -> pydantic-to-zod.ts
                        ▼
   ┌──────────────────────────────────────────┐
   │  Zod v4 + oRPC Contract (@cianfhoghlaim) │  ← listPrimaryOutcomes(stage)
   └────────────────────┬─────────────────────┘
                        │  MCP / ADK StructuredFunctionTool
                        ▼
   ┌──────────────────────────────────────────┐
   │  MCP / Agent Tool Surface                │  ← list_primary_outcomes
   └──────────────────────────────────────────┘
```

## Layer 1: Pydantic v2 Schema & `@structured_extractor`

```python
# schemas_src/types.py
from pydantic import Field
from cianfhoghlaim.structured_output import StructuredModel


class PrimaryLearningOutcome(StructuredModel):
    stage: str
    curriculum_area: str
    learning_outcome: str = Field(
        description="A single learning outcome from the NCCA Primary curriculum."
    )


class PrimaryLearningOutcomeBatch(StructuredModel):
    outcomes: list[PrimaryLearningOutcome]
```

```python
# schemas_src/extractors/british_isles.py
from cianfhoghlaim.structured_output import structured_extractor
from schemas_src.types import PrimaryLearningOutcomeBatch


@structured_extractor(client="Primary", output_model=PrimaryLearningOutcomeBatch)
def extract_primary_learning_outcomes(text: str) -> str:
    return f"Extract all NCCA Primary curriculum learning outcomes from:\n\n{text}"
```

## Layer 2: `dlt` Resource (`columns=PrimaryLearningOutcome`)

Because `PrimaryLearningOutcome` is already a Pydantic v2 `BaseModel`, `dlt` consumes it directly with **zero mirror boilerplate**:

```python
import dlt
from schemas_src.extractors.british_isles import extract_primary_learning_outcomes
from schemas_src.types import PrimaryLearningOutcome


@dlt.resource(
    name="primary_outcomes",
    columns=PrimaryLearningOutcome,
    write_disposition="merge",
    primary_key=["stage", "curriculum_area", "learning_outcome"],
)
def primary_outcomes(pdf_path: str):
    text = extract_pdf_text(pdf_path)
    batch = extract_primary_learning_outcomes(text)
    for outcome in batch.outcomes:
        yield outcome.model_dump()


pipeline = dlt.pipeline(
    pipeline_name="ireland_primary",
    destination="ducklake",
    dataset_name="cianfhoghlaim_education_ie",
)
load_info = pipeline.run(primary_outcomes("ncca_primary.pdf"))
```

## Layer 3: Zod v4 + oRPC Contract

```typescript
// web/packages/contracts/src/curriculum.ts
import { oc } from "@orpc/contract";
import { z } from "zod";

export const PrimaryLearningOutcomeSchema = z.object({
  stage: z.string(),
  curriculum_area: z.string(),
  learning_outcome: z.string(),
});

export const listPrimaryOutcomes = oc
  .input(z.object({ stage: z.string() }))
  .output(z.array(PrimaryLearningOutcomeSchema));
```

## Layer 4: MCP / ADK Tool

```python
from fastmcp import FastMCP

mcp = FastMCP("cianfhoghlaim-curriculum")


@mcp.tool
def list_primary_outcomes(stage: str) -> list[dict]:
    """List primary learning outcomes for a given stage."""
    return query_primary_outcomes(stage=stage)
```

## Related Skills

- [`structured-output`](../../structured-output/SKILL.md) — Python & WebGPU structured extraction runtime
- [`schema-codegen`](../../schema-codegen/SKILL.md) — `export_json_schemas.py` → `pydantic-to-zod.ts` codegen pipeline
- [`dlt`](../SKILL.md) — Cianfhoghlaim `dlt` 1.28+ conventions
