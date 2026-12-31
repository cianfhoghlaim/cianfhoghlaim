# Pydantic v2 + `cianfhoghlaim.structured_output` Extraction in CocoIndex v1.4

Use `cianfhoghlaim.structured_output` (pure Pydantic v2 `StructuredModel` + `@structured_extractor` routing across `google-genai` 3.x `response_json_schema`, OpenAI strict `json_schema` on Unsloth Gemma 4 `:8888/v1`, and HF `transformers` `llguidance` + `parse_chat_response`) as the structured-extraction layer inside a CocoIndex v1.4 flow. Wrap `@structured_extractor` calls inside `@coco.fn(memo=True)` and declare typed rows to a LanceDB / Postgres target.

## Minimal example

```python
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any, AsyncIterator
import cocoindex as coco
from cocoindex.connectors import lancedb, localfs
from cocoindex.resources.file import FileLike, PatternFilePathMatcher
from cianfhoghlaim.structured_output import StructuredModel, structured_extractor


# 1. Define the Pydantic v2 StructuredModel & @structured_extractor in schemas_src/
class ProductInfo(StructuredModel):
    name: str
    price: float
    category: str


@structured_extractor(client="Primary", output_model=ProductInfo)
def extract_product_info(text: str) -> str:
    return f"Extract the product info from this text:\n\n{text}"


EMBED_MODEL = "google/embeddinggemma-2"
EMBEDDER = coco.ContextKey[Any]("embedder", detect_change=True)
LANCE_DB = coco.ContextKey[Any]("lance_db")


@dataclass
class ProductRecord:
    id: int
    filename: str
    name: str
    price: float
    category: str
    embedding: Annotated[Any, EMBEDDER]


@coco.lifespan
async def lifespan(builder: coco.EnvironmentBuilder) -> AsyncIterator[None]:
    from cocoindex.ops.sentence_transformers import SentenceTransformerEmbedder
    builder.provide(EMBEDDER, SentenceTransformerEmbedder(EMBED_MODEL))
    import lancedb as ldb
    builder.provide(LANCE_DB, await ldb.connect_async("./lancedb_data"))
    yield


@coco.fn(memo=True)
async def process_file(file: FileLike, table: lancedb.TableTarget[ProductRecord]) -> None:
    text = await file.read_text()
    info: ProductInfo = extract_product_info(text)  # typed Pydantic v2 StructuredModel
    embedder = await coco.use_context(EMBEDDER)
    embedding = await embedder.embed(info.name)
    table.declare_row(row=ProductRecord(
        id=hash(info.name) & 0x7fffffff,
        filename=str(file.file_path.path),
        name=info.name,
        price=info.price,
        category=info.category,
        embedding=embedding,
    ))


@coco.fn
async def app_main(sourcedir: pathlib.Path) -> None:
    target = await lancedb.mount_table_target(
        LANCE_DB,
        table_name="products",
        table_schema=await lancedb.TableSchema.from_class(ProductRecord, primary_key=["id"]),
    )
    target.declare_vector_index(column="embedding")
    files = localfs.walk_dir(
        sourcedir,
        recursive=True,
        path_matcher=PatternFilePathMatcher(included_patterns=["**/*.txt"]),
        live=True,
    )
    await coco.mount_each(process_file, files.items(), target)


app = coco.App(
    coco.AppConfig(name="ProductExtractor"),
    app_main,
    sourcedir=pathlib.Path("./data"),
)
```

## Multimodal extraction (`ImageInput`, `PdfInput`, `AudioInput`)

```python
from cianfhoghlaim.structured_output import ImageInput, PdfInput
from schemas_src.extractors.processing import extract_receipt_transactions


@coco.fn(memo=True)
async def process_pdf(file: FileLike, target) -> None:
    pdf_bytes = await file.read_bytes()
    pdf_in = PdfInput.from_bytes(pdf_bytes)  # converts to google.genai.types.Part via .to_genai_part()
    receipt = extract_receipt_transactions(receipt_pdf=pdf_in)
    target.declare_row(row=MyRecord(text=str(receipt.grand_total)))
```

See the [`structured-output`](../../structured-output/SKILL.md) skill for full `ImageInput` / `PdfInput` / `AudioInput` multimodal and Zone-B `UnslothVaultOnly` usage.

## When to use `cianfhoghlaim.structured_output` vs DSPy

| Criterion | `cianfhoghlaim.structured_output` (Pydantic v2) | DSPy |
|:--|:--|:--|
| Schema stability | Pure Python Pydantic v2 (`schemas_src/types.py`) + Zod v4 codegen | Signatures evolve dynamically |
| Constrained decoding | Native `google-genai` `response_json_schema`, OpenAI strict `json_schema`, HF `llguidance` | Prompt / adapter driven |
| Multimodal (image / pdf / audio) | First-class (`ImageInput`, `PdfInput`, `AudioInput`) | `dspy.Image` vision support |
| Dynamic schemas | Native `DynamicSchemaBuilder` (`pydantic.create_model`) | Static signatures |
| Streaming | `pydantic_core.from_json(..., allow_partial="trailing-strings")` + AG-UI region events | `dspy.streamify` |
| Automatic prompt tuning | External evaluation via Logfire / RAGAS | `dspy.BootstrapFewShot`, `dspy.MIPROv2` |

## In-repo examples

- `cocoindex_flows/infrastructure/docs_skills_consolidation.py` — per-file Pydantic v2 structured extraction
- `cocoindex_flows/education/` — curriculum extraction flows writing to LanceDB (`google/embeddinggemma-2`, 768-d)
- `docs/research/cocoindex/patient_intake_extraction_dspy/` — comparative DSPy intake extraction example
