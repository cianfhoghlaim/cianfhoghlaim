// BAML schema: England 4-Path Ensemble Consensus Extraction (BIEP v3)
//
// Canonical 4-path OCR/VLM ensemble pipeline:
//   - Path 1 (BAML):     `BIEPV3Extract` (Google AI Ultra Neon -> Vertex -> Gemma 4)
//   - Path 2 (Unstract): `UnstractEnsembleClient` (Unstract workflow -> BIEPV3Extract)
//   - Path 3 (Docling):  `DoclingEnsembleClient` (Docling layout XML -> BIEPV3Vision)
//   - Path 4 (Gemma 4):  `BIEPV3Vision` (3-tier multimodal -> Gemma 4 26B-A4B Vision)

class EnsemblePathOutput {
  path string @description("One of: 'baml', 'unstract', 'docling', 'gemma4'")
  raw_response string @description("Raw structured output from this extraction path")
  confidence_score float @description("Self-reported confidence in [0.0, 1.0]; -1.0 if unavailable")
  schema_valid bool @description("Whether the output validates as the board-specific qualification spec")
  ragas_faithfulness float?
  ragas_answer_relevance float?
  ragas_context_precision float?
}

class EnsembleConsensus {
  paths EnsemblePathOutput[]
  ragas_voted_path string @description("Path that won the RAGAS vote (or 'noop' if all paths failed)")
  ragas_score float @description("Winner's RAGAS score in [0.0, 1.0]; -1.0 if no path succeeded")
  voted_output string @description("JSON-serialised AQAQualSpec / OCRQualSpec / EdexcelQualSpec")
  voted_canonical_id string @description("(subject, board, qualification_level, version, specification_code) tuple")
  baml_canonical_id string?
  unstract_canonical_id string?
  docling_canonical_id string?
  gemma4_canonical_id string?
  source_pdf string
  ingested_at string
  board string?
  qualification_level string?
  subject string?
  doc_confidence float? @description("Consensus confidence score in [0.0, 1.0]; -1.0 if unavailable")
}

function Run4PathEnsemble(
  pdf_text: string,
) -> EnsembleConsensus {
  let path1 = ExtractEnglandBAMLPath(pdf_text);
  let path2 = ExtractEnglandUnstractPath(pdf_text);
  let path3 = ExtractEnglandDoclingPath(pdf_text);
  let path4 = ExtractEnglandGemma4Path(pdf_text);

  EnsembleConsensus {
    paths: [path1, path2, path3, path4],
    ragas_voted_path: "noop",
    ragas_score: -1.0,
    voted_output: "",
    voted_canonical_id: "",
    baml_canonical_id: null,
    unstract_canonical_id: null,
    docling_canonical_id: null,
    gemma4_canonical_id: null,
    source_pdf: "",
    ingested_at: "",
    board: null,
    qualification_level: null,
    subject: null,
    doc_confidence: -1.0,
  }
}

function ExtractEnglandBAMLPath(
  pdf_text: string
) -> EnsemblePathOutput {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are Path 1 (BAML structured LLM path) of the 4-path OCR ensemble for an England qualification specification (AQA / OCR / Pearson Edexcel).

    Extract the qualification specification from the PDF text below and return an `EnsemblePathOutput` with:
    - path: "baml"
    - raw_response: JSON-serialised qualification specification
    - confidence_score: 0.0-1.0 (-1.0 if indeterminate)
    - schema_valid: true when all required specification fields are present

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}

function ExtractEnglandUnstractPath(
  pdf_text: string
) -> EnsemblePathOutput {
  client UnstractEnsembleClient
  prompt #"
    {{ _.role("user") }}
    You are Path 2 (Unstract document workflow path) of the 4-path OCR ensemble for an England qualification specification.

    Extract structured specification sections, assessment components, and topic weights from the PDF text below:
    - path: "unstract"
    - raw_response: JSON-serialised Unstract workflow output
    - confidence_score: 0.0-1.0
    - schema_valid: true when workflow extraction succeeds

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}

function ExtractEnglandDoclingPath(
  pdf_text: string
) -> EnsemblePathOutput {
  client DoclingEnsembleClient
  prompt #"
    {{ _.role("user") }}
    You are Path 3 (IBM Docling layout & table specialist path) of the 4-path OCR ensemble for an England qualification specification.

    Parse layout blocks, tables, assessment grids, and specification headings from the PDF text below:
    - path: "docling"
    - raw_response: JSON-serialised layout-grounded qualification specification
    - confidence_score: 0.0-1.0
    - schema_valid: true when table and section hierarchy are intact

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}

function ExtractEnglandGemma4Path(
  pdf_text: string
) -> EnsemblePathOutput {
  client BIEPV3Vision
  prompt #"
    {{ _.role("user") }}
    You are Path 4 (Gemma 4 26B-A4B Vision-LM specialist path) of the 4-path OCR ensemble for an England qualification specification.

    Extract the qualification metadata, strands, learning outcomes, and assessment weightings from the PDF text below:
    - path: "gemma4"
    - raw_response: JSON-serialised vision-LM specification output
    - confidence_score: 0.0-1.0
    - schema_valid: true when required fields validate cleanly

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}

function ExtractEnglandEnsembleConsensus(
  pdf_text: string,
  baml_output: string?,
  unstract_json: string?,
  docling_response: string?,
  gemma4_response: string?,
  subject: string?
) -> EnsembleConsensus {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are the consensus arbiter for the England 4-path OCR/VLM ensemble.

    Evaluate the 4 candidate extraction outputs against the source PDF text and select the highest-fidelity canonical `EnsembleConsensus`:
    - BAML output: {{ baml_output }}
    - Unstract JSON: {{ unstract_json }}
    - Docling response: {{ docling_response }}
    - Gemma 4 Vision response: {{ gemma4_response }}
    - Subject hint: {{ subject }}

    Populate `ragas_voted_path`, `ragas_score` (0.0-1.0), `voted_output` (canonical JSON), and `voted_canonical_id`.

    {{ ctx.output_format }}

    SOURCE PDF TEXT:
    {{ pdf_text }}
  "#
}
